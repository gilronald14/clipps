"""Exercise unmodified Studio text feedback on licensed human interviews."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


def render(page, source, projects):
    page.locator('#file').set_input_files(str(source))
    expect(page.get_by_text('Video ready')).to_be_visible(timeout=30_000)
    page.locator('#count').fill('1')
    page.get_by_role('button', name='Settings', exact=True).click()
    page.get_by_label('Content type').select_option('interview')
    page.get_by_role('button', name='Close', exact=True).click()
    page.get_by_role('button', name='Generate Shorts').click()
    expect(page.locator('#cards video').first).to_be_visible(timeout=300_000)
    project_id = page.evaluate("localStorage.getItem('clipps.studio')")
    project = projects / project_id
    job = json.loads((project / 'project.json').read_text(encoding='utf-8'))['jobs'][-1]
    assert job['state'] == 'completed' and job['files'], job
    return project, job


def copy_video(video, out, name):
    target = out / (name + '.mp4')
    shutil.copyfile(video, target)
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(target),
                    '-f', 'null', '-'], check=True)
    return target


def exercise(first_source, second_source, out, root):
    projects = root / 'projects'
    assert os.environ.get('CLIPPS_EXPERIMENTAL_FEEDBACK') == '1'
    with socket.socket() as server:
        server.bind(('127.0.0.1', 0))
        port = server.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    env = dict(os.environ, SHORTSMITH_PORT=str(port), CLIPPS_PROJECTS=str(projects),
               CLIPPS_SMOKE_UPLOADS=str(root / 'uploads'), HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', CLIPPS_DIRECTOR_OLLAMA_MODEL='')
    init = ('import os, webapp; webapp.UPLOAD_DIR = os.environ["CLIPPS_SMOKE_UPLOADS"]; '
            'webapp.ThreadingHTTPServer((webapp.HOST, webapp.PORT), webapp.Handler).serve_forever()')
    with (out / 'server.log').open('wb') as log:
        process = subprocess.Popen([sys.executable, '-c', init], env=env,
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                try:
                    with urlopen(url, timeout=.5):
                        break
                except OSError:
                    if process.poll() is not None:
                        raise RuntimeError('Server exited')
                    time.sleep(.1)
            else:
                raise RuntimeError('Server did not start')
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                context = browser.new_context(viewport={'width':1280,'height':980})
                context.route('**/*', lambda route: route.continue_()
                              if route.request.url.startswith(url + '/') else route.abort())
                page = context.new_page()
                page.goto(url)
                cases = (
                    ('original', first_source, 'The washed-out sides pull my eye away. Can the space around the picture just be solid?', 'supported'),
                    ('paraphrase', second_source, 'Instead of the blurry fill, give the picture a solid surround.', 'supported'),
                    ('mixed', first_source, 'Replace the blurred padding with a solid background, and reorder the story so the ending comes first.', 'mixed'),
                    ('unsupported', second_source, 'Please put the ending first and rearrange the story around it.', 'unsupported'),
                )
                manifests = []
                def audio_hash(path):
                    return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                        '-map', '0:a:0', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-']).decode().strip()
                import hashlib
                for name, source, note, expected in cases:
                    import hashlib
                    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
                    record = {'source_sha256_before': source_hash, 'name': name, 'feedback': note, 'expected': expected, 'dialogs': []}
                    manifests.append(record)
                    try:
                        started = time.perf_counter()
                        page = context.new_page()
                        page.goto(url)
                        page.evaluate("localStorage.removeItem('clipps.studio')")
                        page.reload()
                        project, job = render(page, source, projects)
                        uploaded = Path(json.loads((project / 'project.json').read_text(
                            encoding='utf-8'))['source']['path'])
                        record['uploaded_sha256_before'] = hashlib.sha256(uploaded.read_bytes()).hexdigest()
                        assert record['uploaded_sha256_before'] == source_hash
                        original = Path(job['files'][0])
                        saved = copy_video(original, out, name+'-original')
                        page.get_by_role('button', name='Give feedback', exact=True).first.click()
                        page.get_by_label('What would you change?').fill(note)
                        def handle_dialog(dialog):
                            record['dialogs'].append(dialog.message)
                            if expected != 'unsupported' and dialog.message.split('\n\n')[1:2] == [
                                'Replace blurred padding with a solid background'
                            ]:
                                dialog.accept()
                            else:
                                dialog.dismiss()
                        page.once('dialog', handle_dialog)
                        inference_started = time.perf_counter()
                        with page.expect_response(lambda response: '/api/workspace/feedback?' in response.url,
                                                  timeout=155_000) as captured:
                            page.get_by_role('button', name='Revise video').click()
                        record['feedback_latency_seconds'] = round(time.perf_counter() - inference_started, 3)
                        record['response'] = captured.value.json()[-1]
                        latest = record['response']
                        if expected == 'unsupported':
                            expect(page.locator('#feedbackStatus')).to_contain_text('No revision', timeout=8000)
                            assert latest['status'] == 'unresolved' and latest['unhandled'], latest
                            assert 'Unavailable editing capability' in ' '.join(latest['unhandled']), latest
                            assert not record['dialogs']
                            assert len(json.loads((project / 'project.json').read_text(encoding='utf-8'))['jobs']) == 1
                        else:
                            assert latest['semantic_proposal']['changes'] == {'background':'neutral'}, latest
                            expect(page.get_by_label('Revised', exact=True)).to_be_visible(timeout=160_000)
                            changed = json.loads((project / 'project.json').read_text(encoding='utf-8'))['jobs'][-1]
                            revised = copy_video(Path(changed['files'][0]), out, name+'-revised')
                            record['audio_sha256'] = audio_hash(saved)
                            assert record['audio_sha256'] == audio_hash(revised)
                            assert saved.read_bytes() == original.read_bytes() and saved.read_bytes() != revised.read_bytes()
                            record['original_sha256'] = hashlib.sha256(saved.read_bytes()).hexdigest()
                            for kind, media in (('original', saved), ('revised', revised)):
                                subprocess.run(['ffmpeg','-v','error','-ss','2','-i',str(media),
                                                '-vf','scale=360:640','-frames:v','1',
                                                str(out / f'{name}-{kind}.png')], check=True)
                            if expected == 'mixed':
                                assert any('Unavailable editing capability' in item for item in latest['unhandled']), latest
                                expect(page.locator('#feedbackStatus')).to_contain_text('Supported changes rendered')
                            else:
                                assert not latest['unhandled'], latest
                        record['source_sha256_after'] = hashlib.sha256(source.read_bytes()).hexdigest()
                        assert record['source_sha256_after'] == source_hash
                        record['uploaded_sha256_after'] = hashlib.sha256(uploaded.read_bytes()).hexdigest()
                        assert record['uploaded_sha256_before'] == record['uploaded_sha256_after']
                        assert not (projects / 'global-editorial-preferences.json').exists()
                        assert not (project / 'editorial-preferences.json').exists()
                        record['wall_seconds'] = round(time.perf_counter()-started, 3)
                        record['passed'] = True
                    except Exception as error:
                        record['passed'] = False
                        record['error'] = str(error)[:1400]
                    finally:
                        record['visible_status'] = page.locator('#feedbackStatus').text_content()
                        record['visible_notice'] = page.locator('#feedbackLimitations').text_content()
                        page.screenshot(path=str(out / (name+'-browser.png')))
                        page.close()
                        (out / 'cases.json').write_text(json.dumps(manifests, indent=2), encoding='utf-8')
                        print(json.dumps(record), flush=True)
                browser.close()
                assert all(row['passed'] for row in manifests), 'See cases.json for failed independently run cases'
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    first, second, out = (Path(arg).resolve() for arg in sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        exercise(first, second, out, Path(directory))
