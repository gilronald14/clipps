"""Hosted Windows UI smoke test using an isolated Edge profile and fixture."""
import base64
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def studio_acceptance(context, url, media, root, artifacts):
    page = context.new_page()
    page.goto(url)
    expect(page.get_by_role('heading', name='Turn a video into Shorts')).to_be_visible()
    expect(page.get_by_role('button', name='Generate Shorts')).to_be_disabled()
    page.screenshot(path=str(artifacts / '01-home.png'))
    page.locator('#file').set_input_files(str(media))
    expect(page.get_by_text('Video ready')).to_be_visible(timeout=25000)
    page.locator('#count').fill('1')
    page.screenshot(path=str(artifacts / '02-imported.png'))
    page.get_by_role('button', name='Settings', exact=True).click()
    page.get_by_label('Editing mode').select_option('scan')
    page.get_by_role('button', name='Close', exact=True).click()
    page.get_by_role('button', name='Generate Shorts').click()
    expect(page.get_by_role('heading', name='Creating your Shorts')).to_be_visible()
    page.screenshot(path=str(artifacts / '03-production.png'))
    page.close()
    page = context.new_page()
    page.goto(url)
    expect(page.get_by_role('heading', name='Your Shorts')).to_be_visible(timeout=90000)
    player = page.locator('#cards video').first
    player.evaluate('async video => { video.muted = true; await video.play(); }')
    page.wait_for_function("document.querySelector('#cards video')?.currentTime > .2")
    player.evaluate('video => video.pause()')
    page.screenshot(path=str(artifacts / '04-results.png'))
    for name in ('Download', 'Download all'):
        with page.expect_download() as event:
            page.get_by_role('link', name=name, exact=True).click()
        saved = root / event.value.suggested_filename
        event.value.save_as(saved)
        if name == 'Download all':
            with ZipFile(saved) as bundle:
                assert bundle.namelist() == ['CLIPPS-01.mp4']
                assert bundle.testzip() is None
        else:
            subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(saved),'-f','null','-'], check=True)
    page.get_by_role('button', name='Give feedback', exact=True).click()
    page.get_by_label('What would you change?').fill('Captions are too large.')
    page.get_by_label('Apply approved preference').select_option('project')
    page.screenshot(path=str(artifacts / '05-feedback.png'))
    page.get_by_role('button', name='Revise video').click()
    expect(page.get_by_label('Revised', exact=True)).to_be_visible(timeout=90000)
    page.screenshot(path=str(artifacts / '06-revised.png'))
    page.get_by_role('button', name='Approve revision').click()
    expect(page.get_by_text('Revision approved.')).to_be_visible()
    assert any(
        settings.get('caption_scale') == .8
        for path in (root / 'projects').glob('*/editorial-preferences.json')
        for settings in json.loads(path.read_text()).values()
    )
    page.get_by_role('button', name='Close', exact=True).click()
    page.get_by_role('button', name='Create another project').click()
    page.get_by_role('button', name='Project history').click()
    expect(page.locator('#historyList button').first).to_be_visible()
    page.close()


def exercise(root, artifacts):
    media = root / 'browser-test.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    'testsrc2=size=320x180:rate=24:duration=29', '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p', str(media)], check=True)
    with socket.socket() as server:
        server.bind(('127.0.0.1', 0))
        port = server.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    env = dict(os.environ, SHORTSMITH_PORT=str(port), CLIPPS_PROJECTS=str(root / 'projects'),
               CLIPPS_SMOKE_UPLOADS=str(root / 'uploads'), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    init = ('import os, webapp; webapp.UPLOAD_DIR = os.environ["CLIPPS_SMOKE_UPLOADS"]; '
            'webapp.ThreadingHTTPServer((webapp.HOST, webapp.PORT), webapp.Handler).serve_forever()')
    with (artifacts / 'server.log').open('wb') as log:
        process = subprocess.Popen([sys.executable, '-c', init], env=env, stdout=log,
                                   stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                try:
                    with urlopen(url + '/editor', timeout=.5):
                        break
                except OSError:
                    if process.poll() is not None:
                        raise RuntimeError('Preview server stopped during startup')
                    time.sleep(.1)
            else:
                raise RuntimeError('Preview server did not start')
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel='msedge')
                context = browser.new_context(accept_downloads=True, viewport={'width': 1280, 'height': 980})
                # The browser may contact only the real loopback application.
                context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(url + '/')
                              else route.abort())
                page = context.new_page()
                page.goto(url + '/editor')
                encoded = base64.b64encode(media.read_bytes()).decode()
                page.locator('#drop').evaluate("""(target, data) => {
                  const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
                  const transfer = new DataTransfer();
                  transfer.items.add(new File([bytes], 'browser-test.mp4',{type:'video/mp4'}));
                  target.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:transfer}));
                }""", encoded)
                expect(page.locator('#message')).to_contain_text('Recording imported', timeout=25_000)
                page.locator('#count').fill('1')
                page.locator('#autoCreate').click()
                player = page.locator('#jobs video').first
                expect(player).to_be_visible(timeout=90_000)
                player.evaluate('async video => { video.muted=true; await video.play(); }')
                page.wait_for_function("document.querySelector('#jobs video')?.currentTime > 0.2", timeout=15_000)
                player.evaluate('video => video.pause()')
                page.screenshot(path=str(artifacts / 'results.png'))
                with page.expect_download() as download:
                    page.locator('#jobs a[download$=".mp4"]').first.click()
                saved = root / 'download.mp4'
                download.value.save_as(saved)
                subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(saved), '-f', 'null', '-'], check=True)
                page.get_by_text('Give feedback or revise', exact=True).first.click()
                page.get_by_label('Editorial feedback').first.fill('Captions are too large.')
                page.get_by_role('button', name='Render revision').first.click()
                expect(page.locator('#jobs video')).to_have_count(2, timeout=90_000)
                page.get_by_text('Give feedback or revise', exact=True).first.click()
                page.get_by_label('Preference scope').first.select_option('project')
                page.get_by_role('button', name='Approve', exact=True).first.click()
                expect(page.locator('#message')).to_contain_text('Feedback saved.')
                files = list((root / 'projects').glob('*/editorial-preferences.json'))
                assert len(files) == 1 and any(
                    settings.get('caption_scale') == .8
                    for settings in json.loads(files[0].read_text()).values())
                page.screenshot(path=str(artifacts / 'revision.png'))
                studio_acceptance(context, url, media, root, artifacts)
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    artifacts = Path(sys.argv[1]).resolve()
    artifacts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        exercise(Path(directory), artifacts)
