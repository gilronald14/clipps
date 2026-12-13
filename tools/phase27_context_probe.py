"""Runtime comparison. Keep phrasing fixed while changing the clip context."""
import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feedback_interpreter as adapter

cases = [["Could we frame it with a plain solid surround instead of filling the edges with a blurred copy?",{"background":"neutral"}],["I'd prefer the full sentence, with the current word lit up when spoken.",{"captions":"active_word"}],["Take the backing track out so it's voice only.",{"music":"off"}]]
event = {'start': 0, 'end': 3, 'render': {'fit': 'blur', 'caption_engine': 'professional',
         'caption_style': 'plain', 'font_size': 62}, 'enhancements': {'music': {'id': 'fixture'}}}
transcript = [{'start': 0, 'end': 2, 'text': 'Hi', 'words': [{'text': 'Hi', 'start': 0, 'end': 2}]}]
rows = []
for mode in ('contextual', 'isolated'):
    os.environ['CLIPPS_FEEDBACK_INTENT_CONTEXT'] = mode
    for note, expected in cases:
        for variant in ('neutral', 'preference'):
            clip = copy.deepcopy(event)
            preferences = {}
            if variant == 'preference':
                clip['render']['font_size'] = 70
                preferences = {'captions': 'progressive'}
            actual, _, limitations, automatic = adapter.interpret(note, clip, transcript, preferences,
                quality={'caption_qc': {'font_phone_px': clip['render']['font_size'] / 3}})
            rows.append(dict(mode=mode, variant=variant, note=note, expected=expected, actual=actual,
                             limitations=limitations, automatic=automatic))
print(json.dumps(rows, indent=2))
