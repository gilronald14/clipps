"""Run a local acceptance replay in a new project directory."""
import argparse
import json
import os
from pathlib import Path
import time


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('media', type=Path)
    cli.add_argument('--project-root', type=Path, required=True)
    cli.add_argument('--transcript', type=Path)
    cli.add_argument('--count', type=int, default=3)
    cli.add_argument('--profile', default='podcast')
    cli.add_argument('--min-sec', type=float, default=20)
    cli.add_argument('--max-sec', type=float, default=58)
    cli.add_argument('--scan', action='store_true', help='Use signal-only analysis when there is no transcript')
    args = cli.parse_args()
    root = Path(__file__).resolve().parent
    media = args.media.resolve(strict=True)
    if args.min_sec <= 0 or args.max_sec < args.min_sec:
        cli.error('Set a positive clip duration range.')
    if (root / 'bin').is_dir():
        os.environ['PATH'] = str(root / 'bin') + os.pathsep + os.environ['PATH']
    if (root / 'hf-home').is_dir():
        os.environ['HF_HOME'] = str(root / 'hf-home')
        os.environ['HF_HUB_CACHE'] = str(root / 'hf-home' / 'hub')
    os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ['SHORTSMITH_DEVICE'] = 'cpu'
    os.environ.pop('CLIPPS_SEMANTIC_PROVIDER', None)
    os.environ['CLIPPS_PROJECTS'] = str(args.project_root.resolve())
    import workspace
    if args.transcript:
        saved = json.loads(args.transcript.read_text(encoding='utf-8-sig'))
        if saved.get('source_identity') != workspace.identity(media):
            cli.error('Cached transcript does not match this exact media path, size and timestamp.')
        if not isinstance(saved.get('segments'), list) or not saved['segments']:
            cli.error('Cached transcript contains no speech segments.')
    args.project_root.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    project = workspace.create(media)
    if args.transcript:
        project['transcript'] = saved['segments']
        project = workspace.save(project['id'], project)
    job = workspace.start(project['id'], 'auto', mode='scan' if args.scan else 'analyze',
                          count=args.count, profile=args.profile, min_sec=args.min_sec,
                          max_sec=args.max_sec, resolution='1080p')
    while job['id'] in workspace.ACTIVE:
        time.sleep(.25)
    result = next(row for row in workspace.load(project['id'])['jobs'] if row['id'] == job['id'])
    evidence = dict(elapsed_seconds=round(time.monotonic()-start, 2), result=result)
    workspace.atomic(args.project_root / 'replay-result.json', evidence)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0 if result['state'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
