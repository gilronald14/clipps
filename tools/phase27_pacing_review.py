"""Experimental post-render director for speech-aligned pacing review."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

STAMP = re.compile(r'(\d\d):(\d\d):(\d\d)[,.](\d{3})')
SILENCE = re.compile(r'silence_(start|end):\s*(-?\d+(?:\.\d+)?)')


def invoke(*argv):
    return subprocess.run(argv, check=True, capture_output=True, text=True)


def seconds(stamp):
    h, m, s, ms = map(int, stamp)
    return h * 3600 + m * 60 + s + ms / 1000


def cues(path):
    spans = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if '-->' in line:
            stamps = STAMP.findall(line)
            if len(stamps) != 2:
                raise ValueError('Unrecognized caption timing')
            spans.append(tuple(map(seconds, stamps)))
    if not spans or any(a < 0 or b <= a for a, b in spans):
        raise ValueError('Valid timed captions are required')
    return sorted(spans)


def silences(video, rule):
    log = invoke('ffmpeg', '-nostdin', '-hide_banner', '-i', str(video),
                 '-af', f"silencedetect=n={rule['noise_db']}dB:d={rule['minimum_gap']}",
                 '-vn', '-f', 'null', '-').stderr
    result = []
    start = None
    for kind, value in SILENCE.findall(log):
        if kind == 'start':
            start = float(value)
        elif start is not None:
            result.append((start, float(value)))
            start = None
    return result


def propose(silent, captions, duration, rule):
    """One bounded cut, entirely inside both a measured gap and a cue gap."""
    hold = rule['hold_each_side']
    options = []
    for left, right in zip(captions, captions[1:]):
        for quiet_start, quiet_end in silent:
            start = max(left[1], quiet_start) + hold
            end = min(right[0], quiet_end) - hold
            if (start >= rule['protect_ends'] and end <= duration - rule['protect_ends']
                    and rule['minimum_trim'] <= end - start <= rule['maximum_trim']
                    and not any(a < end and b > start for a, b in captions)):
                options.append((start, end))
    return max(options, key=lambda bounds: bounds[1] - bounds[0], default=None)


def duration(video):
    return float(invoke('ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', str(video)).stdout.strip())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def assess(source, captions, out, render=False):
    lessons = json.loads((Path(__file__).resolve().parents[1] / 'editorial_lessons.json').read_text(encoding='utf-8'))
    lesson = lessons['modules']['pacing_review']
    rule = lesson['thresholds']
    length = duration(source)
    spans = cues(captions)
    if any(end > length + .1 for _, end in spans):
        raise ValueError('Caption timestamps extend beyond the video')
    quiet = silences(source, rule)
    cut = propose(quiet, spans, length, rule)
    report = {'source_sha256': digest(source), 'duration': length, 'qualified_silence': quiet,
              'caption_spans': len(spans), 'proposed_cut': cut, 'lesson': lesson,
              'selection': 'original', 'independent_review': 'pending'}
    if render and cut:
        start, end = cut
        candidate = out / 'pacing-candidate.mp4'
        if candidate.exists():
            raise FileExistsError(candidate)
        graph = (
            f'[0:v]trim=end={start},setpts=PTS-STARTPTS[v0];'
            f'[0:a]atrim=end={start},asetpts=PTS-STARTPTS[a0];'
            f'[0:v]trim=start={end},setpts=PTS-STARTPTS[v1];'
            f'[0:a]atrim=start={end},asetpts=PTS-STARTPTS[a1];'
            '[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]'
        )
        invoke('ffmpeg', '-n', '-nostdin', '-v', 'error', '-i', str(source), '-filter_complex', graph,
               '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '19', '-c:a', 'aac', str(candidate))
        invoke('ffmpeg', '-v', 'error', '-xerror', '-i', str(candidate), '-f', 'null', '-')
        revised = duration(candidate)
        report['candidate'] = {'file': candidate.name, 'duration': revised,
                               'duration_delta_matches': abs((length - revised) - (end - start)) < .12,
                               'qualified_silence': silences(candidate, rule), 'sha256': digest(candidate)}
    if digest(source) != report['source_sha256']:
        raise ValueError('Original changed during review')
    (out / 'director-review.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('captions', type=Path, help='Matching SRT with verified timing')
    parser.add_argument('output', type=Path)
    parser.add_argument('--render', action='store_true', help='For a render with burned-in captions')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    print(json.dumps(assess(args.source, args.captions, args.output, args.render), indent=2))
