"""Compare a short source interval with two cached Whisper models."""
import argparse
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import subprocess


def verify(source, start, end, models, language):
    import numpy as np
    from faster_whisper import WhisperModel

    pcm = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-ss', str(start), '-i', str(source),
        '-t', str(end - start), '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-',
    ])
    audio = np.frombuffer(pcm, dtype='<f4')
    outputs = []
    for name in models:
        model = WhisperModel(name, device='cpu', compute_type='int8', local_files_only=True)
        segments, _ = model.transcribe(audio, language=language, beam_size=5, word_timestamps=True,
                                       condition_on_previous_text=False)
        words = [dict(text=word.word.strip(), start=round(start + word.start, 3),
                      end=round(start + word.end, 3), probability=round(word.probability, 3))
                 for segment in segments for word in segment.words or []]
        outputs.append(dict(model=name, words=words))
        del model
    tokens = [[re.sub(r'[^\w]', '', word['text'].casefold()) for word in output['words']]
              for output in outputs]
    matcher = SequenceMatcher(None, *tokens, autojunk=False)
    differences = [dict(operation=tag, first=[a, b], second=[c, d])
                   for tag, a, b, c, d in matcher.get_opcodes() if tag != 'equal']
    return dict(source_name=source.name, start=start, end=end, audio_sha256=hashlib.sha256(pcm).hexdigest(),
                agreement=round(matcher.ratio(), 3), outputs=outputs, differences=differences,
                status='review_required' if differences else 'model_agreement_only')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('start', type=float)
    parser.add_argument('end', type=float)
    parser.add_argument('--language', default='en')
    parser.add_argument('--models', nargs=2, default=('base', 'medium'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not 0 <= args.start < args.end <= args.start + 30:
        parser.error('Choose a positive source interval no longer than 30 seconds.')
    if args.models[0] == args.models[1]:
        parser.error('Choose two different cached models.')
    report = verify(args.source, args.start, args.end, args.models, args.language)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
