"""Create and optionally benchmark an original dialogue-first comparison bed."""
import argparse
import array
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import editorial_assets


def generate(root):
    root.mkdir(parents=True, exist_ok=True)
    wav = root / 'quiet-comparison-bed.wav'
    rate = 24000
    chords = ((130.81, 196, 261.63), (110, 164.81, 261.63),
              (146.83, 220, 293.66), (116.54, 174.61, 261.63))
    samples = array.array('h')
    for frame in range(rate * 32):
        time = frame / rate
        index, phase = divmod(time, 4)
        envelope = math.sin(math.pi * phase / 4) ** 2
        chord = chords[int(index) % len(chords)]
        tone = sum(math.sin(2 * math.pi * f * time) * gain
                   for f, gain in zip(chord, (1, .34, .16)))
        samples.append(round(2600 * envelope * tone))
    if sys.byteorder != 'little':
        samples.byteswap()
    with wave.open(str(wav), 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        out.writeframes(samples.tobytes())
    manifest = root / 'manifest.json'
    manifest.write_text(json.dumps({'version': 1, 'assets': [{
        'id': 'clp-original-comparison-v1', 'path': wav.name, 'kind': 'music',
        'license': 'Original procedural fixture, CC0-style dedication of any rights held',
        'provenance': 'CLIPPS tools/phase3_music.py, sine waves only, no recordings or samples',
        'license_evidence': 'Reproduce the WAV with tools/phase3_music.py; no third-party audio input.',
        'credit': 'CLIPPS procedural audio', 'approved': True, 'publish_allowed': True,
        'profiles': ['interview', 'podcast'], 'tags': ['product_comparison'],
        'instrumentation': 'instrumental',
    }]}, indent=2), encoding='utf-8')
    return manifest


def measure(video):
    process = subprocess.run(['ffmpeg', '-v', 'info', '-i', str(video), '-vn',
                              '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                             capture_output=True, text=True, check=True)
    return json.loads(re.findall(r'\{[\s\S]*?\}', process.stderr)[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--video', type=Path)
    parser.add_argument('--transcript', type=Path)
    parser.add_argument('--start', type=float)
    parser.add_argument('--end', type=float)
    args = parser.parse_args()
    manifest = generate(args.directory)
    if not args.video:
        print(manifest.resolve())
        return
    source = json.loads(args.transcript.read_text(encoding='utf-8'))
    enhancements = editorial_assets.select(dict(start=args.start, end=args.end), source['segments'],
                                           'interview', True, manifest_path=manifest)
    if not enhancements['music']:
        raise SystemExit('No eligible music decision for this passage')
    output = args.directory / 'CLIPPS_Quest_Pricing_Quiet_Music.mp4'
    editorial_assets.apply(args.video, output, enhancements, lambda cmd: subprocess.run(cmd, check=True),
                           duration=args.end-args.start, width=1080, height=1920)
    evidence = {
        'source': args.video.name, 'output': output.name,
        'source_start': args.start, 'source_end': args.end,
        'selection': enhancements, 'dialogue_only': measure(args.video),
        'mixed': measure(output), 'sha256': editorial_assets.file_hash(output),
    }
    (args.directory / 'mix-evidence.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print(json.dumps(evidence))


if __name__ == '__main__':
    main()
