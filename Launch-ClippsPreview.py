"""Windows shortcut entry point using only the installed preview environment."""
import json
import os
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    settings = json.loads((root / 'preview-settings.json').read_text(encoding='utf-8-sig'))
    port = int(settings['port'])
    if settings.get('status') != 'ready' or not 1024 <= port <= 65535:
        raise SystemExit('CLIPPS preview setup is incomplete or its port is invalid.')
    cache = root / 'hf-home'
    os.environ.update(
        PATH=str(root / 'bin') + os.pathsep + os.environ['PATH'],
        CLIPPS_PROJECTS=str(root / 'data'), SHORTSMITH_PORT=str(port), SHORTSMITH_DEVICE='cpu',
        TEMP=str(root / 'tmp'), TMP=str(root / 'tmp'), HF_HOME=str(cache),
        HF_HUB_CACHE=str(cache / 'hub'), HF_HUB_OFFLINE='1',
        TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
    )
    os.chdir(root)
    import webapp
    webapp.main()


if __name__ == '__main__':
    main()
