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
                # Both requests are submitted through the normal browser form.
                # Request bodies and inferred actions are never modified here.
                for source, note, expected, label in (
                    (first_source, 'The washed-out sides pull my eye away. Can the space around the picture just be solid?',
                     {'background': 'neutral'}, 'Replace blurred padding with a solid background'),
                    (second_source, 'Can you use plain dark space around the image instead of stretching the fuzzy picture?',
                     {'background': 'neutral'}, 'Replace blurred padding with a solid background'),
                ):
                    project, job = render(page, source, projects)
                    original = Path(job['files'][0])
                    saved = copy_video(original, out, f'{source.stem}-original')
                    page.get_by_role('button', name='Give feedback', exact=True).first.click()
                    page.get_by_label('What would you change?').fill(note)
                    dialogs = []
                    def decide(dialog):
                        dialogs.append(dialog.message)
                        if dialog.message == f'Apply these changes?\n\n{label}':
                            dialog.accept()
                        else:
                            dialog.dismiss()
                    page.once('dialog', decide)
                    with page.expect_response(lambda response: '/api/workspace/feedback?' in response.url,
                                              timeout=90_000) as captured:
                        page.get_by_role('button', name='Revise video').click()
                    response = captured.value
                    payload = response.json()
                    snapshot = {'response': payload, 'dialogs': dialogs}
                    (out / f'{source.stem}-feedback.json').write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
                    print(source.stem, json.dumps(snapshot), flush=True)
                    assert response.ok and payload[-1]['semantic_proposal']['changes'] == expected, snapshot
                    expect(page.get_by_label('Revised', exact=True)).to_be_visible(timeout=150_000)
                    assert dialogs == [f'Apply these changes?\n\n{label}'], dialogs
                    changed = json.loads((project / 'project.json').read_text(encoding='utf-8'))['jobs'][-1]
                    assert changed['options']['changes'] == expected, changed
                    revised = copy_video(Path(changed['files'][0]), out, f'{source.stem}-revised')
                    assert saved.read_bytes() == original.read_bytes()
                    assert saved.read_bytes() != revised.read_bytes()
                    def audio_hash(video):
                        return subprocess.check_output([
                            'ffmpeg', '-v', 'error', '-i', str(video), '-map', '0:a:0', '-c', 'copy',
                            '-f', 'hash', '-hash', 'sha256', '-',
                        ])
                    assert audio_hash(saved) == audio_hash(revised)
                    for name, video in (('original', saved), ('revised', revised)):
                        subprocess.run(['ffmpeg', '-v', 'error', '-ss', '2', '-i', str(video),
                            '-vf', 'scale=360:640', '-frames:v', '1', str(out / f'{source.stem}-{name}.png')],
                            check=True)
                    page.get_by_role('button', name='Close', exact=True).click()
                    page.get_by_role('button', name='Create another project').click()
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    first, second, out = (Path(arg).resolve() for arg in sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        exercise(first, second, out, Path(directory))
