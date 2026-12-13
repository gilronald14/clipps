"""Exercise local semantic feedback through the ordinary Studio form."""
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


NOTE = "fix the caption make it like every word that is talk about is being highlighted"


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
    registry = projects / 'global-editorial-preferences.json'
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
                project, original = render(page, first_source, projects)
                original_file = Path(original['files'][0])
                preserved = copy_video(original_file, out, '01-original')
                baseline = json.loads((project / original['id'] / 'plan.json').read_text(encoding='utf-8'))
                page.get_by_role('button', name='Give feedback', exact=True).first.click()
                page.get_by_label('What would you change?').fill(NOTE)
                page.get_by_label('Rating').select_option('2')
                page.get_by_label('Apply approved preference').select_option('global')
                confirmations = []
                def confirm(dialog):
                    confirmations.append(dialog.message)
                    dialog.accept()
                page.once('dialog', confirm)
                requested_at = time.perf_counter()
                with page.expect_response(lambda response: '/api/workspace/feedback?' in response.url,
                                          timeout=85_000) as answer:
                    page.get_by_role('button', name='Revise video').click()
                response = answer.value
                payload = response.json()
                print('Historical feedback response', json.dumps(payload[-1] if isinstance(payload, list) else payload),
                      flush=True)
                assert response.ok and payload[-1]['status'] != 'unresolved', payload
                expect(page.get_by_label('Revised', exact=True)).to_be_visible(timeout=150_000)
                revision_wall_seconds = time.perf_counter() - requested_at
                if not confirmations:
                    page.remove_listener('dialog', confirm)
                page.screenshot(path=str(out / '02-exact-feedback-result.png'))
                assert not registry.exists(), 'Unapproved feedback was persisted'
                changed = json.loads((project / 'project.json').read_text(encoding='utf-8'))['jobs'][-1]
                revised = Path(changed['files'][0])
                copy_video(revised, out, '02-revised')
                print('Revision decoded in seconds', revision_wall_seconds, flush=True)
                metadata = json.loads(revised.with_suffix('.json').read_text(encoding='utf-8'))
                assert metadata['caption_qc']['active_word_events'] > 0, metadata
                assert metadata['caption_qc']['active_word_fallback_phrases'] == 0, metadata
                audio_hash = lambda video: subprocess.check_output([
                    'ffmpeg', '-v', 'error', '-i', str(video), '-map', '0:a:0',
                    '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-',
                ]).decode().strip()
                assert audio_hash(original_file) == audio_hash(revised)
                (out / '02-revision-qc.json').write_text(json.dumps(metadata['caption_qc'], indent=2), encoding='utf-8')
                plan = json.loads((project / changed['id'] / 'plan.json').read_text(encoding='utf-8'))
                assert baseline['transcript'] == plan['transcript']
                assert [baseline['clips'][0][k] for k in ('start','end')] == [
                    plan['clips'][0][k] for k in ('start','end')]
                assert original_file.read_bytes() == preserved.read_bytes()
                page.get_by_label('Rating').select_option('5')
                page.get_by_role('button', name='Approve revision').click()
                expect(page.get_by_text('Revision approved.')).to_be_visible()
                preferences = json.loads(registry.read_text(encoding='utf-8'))
                assert preferences['profiles']['interview']['changes']['captions'] == 'active_word'
                page.get_by_role('button', name='Close', exact=True).click()
                page.get_by_role('button', name='Create another project').click()
                second, subsequent = render(page, second_source, projects)
                assert project != second
                later = Path(subsequent['files'][0])
                copy_video(later, out, '03-later-interview')
                later_qc = json.loads(later.with_suffix('.json').read_text(encoding='utf-8'))['caption_qc']
                assert later_qc['active_word_events'] > 0, later_qc
                report = {
                    'feedback_text': NOTE, 'decision_origin': 'local Phi through browser feedback', 'confirmations': confirmations, 'revision_wall_seconds': revision_wall_seconds, 'before_after_same_source_interval': True,
                    'original_preserved': True, 'audio_stream_hash': audio_hash(revised), 'revision_qc': metadata['caption_qc'],
                    'later_qc': later_qc, 'approved_preferences': preferences,
                }
                (out / 'summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
                print(json.dumps(report), flush=True)
                shutil.copyfile(revised.with_suffix('.srt'), out / '02-revised.srt')
                process.terminate()
                process.wait(timeout=10)
                process = subprocess.Popen([sys.executable, '-c', init], env=env, stdout=log,
                                           stderr=subprocess.STDOUT)
                for _ in range(100):
                    try:
                        with urlopen(url, timeout=.5):
                            break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError('Server did not restart')
                page.reload()
                page.get_by_role('button', name='Settings', exact=True).click()
                page.get_by_text('Editorial memory', exact=True).click()
                expect(page.get_by_text('Approved · interview · Caption style: active word')).to_be_visible()
                page.screenshot(path=str(out / '04-memory-after-restart.png'))
                export_state = json.loads(urlopen(url + '/api/workspace/editorial-memory').read())
                assert any(row.get('rating') == 5 and row.get('rating_before') == 2
                           for row in export_state['history'])
                backup = out / 'editorial-memory.json'
                backup.write_text(json.dumps(export_state), encoding='utf-8')
                page.get_by_role('button', name='Pause personalization').click()
                expect(page.get_by_role('button', name='Resume personalization')).to_be_visible()
                page.get_by_role('button', name='Reset preference').click()
                expect(page.get_by_text('No approved preferences or suggestions yet.')).to_be_visible()
                persisted = json.loads(registry.read_text(encoding='utf-8'))
                assert persisted['paused'] and not persisted['profiles']['interview']['changes']
                page.once('dialog', lambda prompt: prompt.accept())
                page.locator('#memoryFile').set_input_files(str(backup))
                expect(page.get_by_text('Approved · interview · Caption style: active word')).to_be_visible()
                assert json.loads(registry.read_text(encoding='utf-8'))['profiles']['interview']['changes']['captions'] == 'active_word'
                page.get_by_role('button', name='Close', exact=True).click()
                page.get_by_role('button', name='Give feedback', exact=True).first.click()
                page.get_by_label('What would you change?').fill(
                    'The print is hard to make out on my phone. Could you blow up the letters a little?'
                )
                page.get_by_label('Apply approved preference').select_option('clip')
                decisions = []
                def confirm_unseen(dialog):
                    decisions.append(dialog.message)
                    if dialog.message == 'Apply these changes?\n\nMake captions larger':
                        dialog.accept()
                    else:
                        dialog.dismiss()
                page.once('dialog', confirm_unseen)
                unseen_started = time.perf_counter()
                with page.expect_response(lambda response: '/api/workspace/feedback?' in response.url,
                                          timeout=85_000) as unseen_answer:
                    page.get_by_role('button', name='Revise video').click()
                response = unseen_answer.value
                payload = response.json()
                try:
                  expect(page.locator('#feedbackStatus')).not_to_have_text('', timeout=5000)
                except AssertionError:
                  pass
                snapshot = {'response': payload, 'dialogs': decisions,
                            'status': page.locator('#feedbackStatus').inner_text(),
                            'limitations': page.locator('#feedbackLimitations').text_content()}
                (out / 'unseen-diagnostics.json').write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
                page.screenshot(path=str(out / '05-unseen-state.png'))
                print('Unseen feedback diagnostics', json.dumps(snapshot), flush=True)
                assert response.ok and payload[-1]['status'] == 'confirmation', snapshot
                assert payload[-1]['semantic_proposal']['changes'] == {'caption_scale': 1.2}, snapshot
                expect(page.get_by_label('Revised', exact=True)).to_be_visible(timeout=120_000)
                assert decisions == ['Apply these changes?\n\nMake captions larger'], decisions
                unseen_job = json.loads((second / 'project.json').read_text(encoding='utf-8'))['jobs'][-1]
                unseen_file = Path(unseen_job['files'][0])
                unseen_qc = json.loads(unseen_file.with_suffix('.json').read_text(encoding='utf-8'))['caption_qc']
                assert unseen_job['options']['changes'] == {'caption_scale': 1.2}, unseen_job
                assert unseen_qc['font_px'] > later_qc['font_px'], unseen_qc
                assert audio_hash(later) == audio_hash(unseen_file)
                copy_video(unseen_file, out, '04-unseen-feedback-revision')
                (out / 'unseen-feedback.json').write_text(json.dumps({
                    'confirmation': decisions, 'previous_font': later_qc['font_px'],
                    'revised_font': unseen_qc['font_px'],
                    'revision_wall_seconds': time.perf_counter() - unseen_started,
                }, indent=2), encoding='utf-8')
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    first, second, out = (Path(arg).resolve() for arg in sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        exercise(first, second, out, Path(directory))
