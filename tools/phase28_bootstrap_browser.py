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


if __name__ == '__main__':
    source, development, out = map(lambda value: Path(value).resolve(), sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    url = 'http://127.0.0.1:8776'
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge')
        context = browser.new_context()
        context.route('**/*', lambda route: route.continue_()
                      if route.request.url.startswith(url + '/') else route.abort())
        page = context.new_page()
        page.goto(url)
        project, original = render(page, source, development / 'phase26-isolated-projects')
        file = Path(original['files'][0])
        saved = copy_video(file, out, 'original')
        page.get_by_role('button', name='Give feedback', exact=True).first.click()
        page.get_by_label('What would you change?').fill(
            'The washed-out sides pull my eye away. Can the space around the picture just be solid?'
        )
        dialogs = []
        def review(dialog):
            dialogs.append(dialog.message)
            if dialog.message.split('\n\n')[1:2] == ['Replace blurred padding with a solid background']:
                dialog.accept()
            else:
                dialog.dismiss()
        page.once('dialog', review)
        with page.expect_response(lambda response: '/api/workspace/feedback?' in response.url,
                                  timeout=120_000) as captured:
            page.get_by_role('button', name='Revise video').click()
        response = captured.value.json()
        print('Feedback response', json.dumps(response), flush=True)
        (out / 'feedback.json').write_text(json.dumps(response, indent=2), encoding='utf-8')
        page.screenshot(path=str(out / 'feedback.png'))
        assert response[-1]['semantic_proposal']['changes'] == {'background': 'neutral'}, response
        assert dialogs and dialogs[0].split('\n\n')[1:2] == ['Replace blurred padding with a solid background'], dialogs
        expect(page.get_by_label('Revised', exact=True)).to_be_visible(timeout=210_000)
        revised_job = json.loads((project / 'project.json').read_text(encoding='utf-8'))['jobs'][-1]
        revised = copy_video(revised_job['files'][0], out, 'revised')
        assert revised_job['options']['changes'] == {'background': 'neutral'}
        assert file.read_bytes() == saved.read_bytes() and file.read_bytes() != revised.read_bytes()
        def audio_hash(path):
            return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                '-map', '0:a:0', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-']).strip()
        assert audio_hash(saved) == audio_hash(revised)
        assert dialogs and dialogs[0].split('\n\n')[1:2] == ['Replace blurred padding with a solid background'], dialogs
        page.screenshot(path=str(out / 'revised.png'))
        print('Complete natural-language revision decoded; original and audio preserved.', flush=True)
        browser.close()
