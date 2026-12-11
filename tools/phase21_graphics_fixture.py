"""Render a deterministic translation-card comparison using actual synthetic speech."""
import json
from pathlib import Path
import subprocess
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import editorial
import motion_graphics
import workspace


def build_source(root):
    sentences = (
        "A universal translator connects people who speak different languages.",
        "People can speak to each other",
        "in real time in different languages.",
        "Communication stays possible even when our languages differ.",
    )
    rows = []
    word_file = root / 'word.wav'
    recording = root / 'speech.wav'
    frames = 0
    with wave.open(str(recording), 'wb') as track:
        track.setparams((1, 2, 22050, 0, 'NONE', 'not compressed'))
        for sentence in sentences:
            words = []
            for token in sentence.split():
                subprocess.run(['espeak-ng', '-w', str(word_file), token], check=True)
                with wave.open(str(word_file), 'rb') as word:
                    assert (word.getnchannels(), word.getsampwidth(), word.getframerate()) == (1, 2, 22050)
                    count = word.getnframes()
                    track.writeframes(word.readframes(count))
                words.append(dict(text=token, start=frames / 22050, end=(frames + count) / 22050))
                frames += count
            rows.append(dict(start=words[0]['start'], end=words[-1]['end'], text=sentence, words=words))
    source = root / 'speech-source.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    'color=c=0x182238:s=640x360:r=30', '-i', str(recording), '-shortest',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(source)], check=True)
    return source, rows


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    source, transcript = build_source(out)
    duration = workspace.probe(source)['duration']
    event = dict(start=0, end=duration, render={'caption_style':'plain'},
                 enhancements={'graphics': motion_graphics.plan(dict(start=0, end=duration), transcript)})
    assert event['enhancements']['graphics'][0]['kind'] == 'translation', event
    feedback = editorial.feedback(out / 'absent.json', dict(
        clip=0, verdict='revise', scope='clip', note=(
            'The caption is stationary what I mean is it put all the captions instead '
            'follow what it says also the graphical output its so simple')),
        graphics_kinds=('translation',))[-1]
    assert not feedback['unhandled'], feedback
    project = dict(source=dict(workspace.probe(source), path=str(source)), transcript=transcript)
    for name in ('basic', 'detailed'):
        if name == 'detailed':
            editorial.apply_creative_preferences(event, feedback['changes'])
        clip = workspace.new_clip(0, duration, name)
        clip.update(caption_engine='professional', caption_style='progressive' if name == 'detailed' else 'plain',
                    resolution='1080p', suggestion=event, fit='fit')
        target = out / (name + '.mp4')
        with (out / 'process.log').open('wb') as log:
            workspace.render(project, clip, target, lambda args: subprocess.run(
                args, cwd=out, stdout=log, stderr=log, check=True))
        subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(target), '-f', 'null', '-'], check=True)
    approved = dict(enhancements={'graphics': motion_graphics.plan(dict(start=0, end=duration), transcript)},
                    render={})
    editorial.apply_creative_preferences(approved, {'graphics_style': feedback['changes']['graphics_style']})
    assert approved['enhancements']['graphics'][0]['style'] == 'detailed_translation'
    (out / 'fixture-summary.json').write_text(json.dumps({
        "scope": "Synthetic speech fixture. Word intervals measured from generated audio, not human speech.",
        "feedback": feedback, "detailed_card": event['enhancements']['graphics'][0],
        "style_reapplied_to_eligible_card": True,
    }, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
