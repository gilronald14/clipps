"""Compare local runtimes on identical Phi weights and a frozen capability fixture."""
import json
import statistics
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feedback_interpreter as interpreter

event = {'start': 1, 'end': 4, 'render': {'fit': 'stack', 'caption_engine': 'professional',
         'caption_style': 'plain', 'font_size': 62},
         'enhancements': {'graphics': [{'kind': 'translation', 'layout': 'panel'}],
                          'b_roll': {'id': 'example'}, 'music': {'id': 'example'}}}
transcript = [{'start': 1, 'end': 3, 'text': 'Hello', 'words': [{'text': 'Hello', 'start': 1, 'end': 3}]}]
rows = json.loads(Path(__file__).with_name('feedback-nli-probe.json').read_text(encoding='utf-8'))
rows += [
    {'feedback': 'The print is hard to make out on my phone. Could you blow up the letters a little?',
     'expected_actions': {'caption_scale': 1.2}},
    {'feedback': 'The middle drags. Trim the pauses in that section.',
     'expected_actions': {}, 'kind': 'unsupported'},
    {'feedback': 'Put the explanation before the story so it makes more sense.',
     'expected_actions': {}, 'kind': 'unsupported'},
]
if len(sys.argv) > 1 and sys.argv[1] == 'heldout':
    rows = json.loads(Path(__file__).with_name('phase26-heldout.json').read_text(encoding='utf-8'))
stats = []
for row in rows:
    start = time.perf_counter()
    actions, _, limitations, _ = interpreter.interpret(row['feedback'], event, transcript, {})
    elapsed = (time.perf_counter() - start) * 1000
    expected = row['expected_actions']
    stats.append(dict(row, actual=actions, limitations=limitations, milliseconds=elapsed, exact=actions == expected,
                      wrong=any(expected.get(k) != v for k, v in actions.items())))
    print(json.dumps(stats[-1]))
print(json.dumps({'summary': {'cases': len(stats), 'exact': sum(r['exact'] for r in stats),
                              'wrong': sum(r['wrong'] for r in stats), 'no_action': sum(not r['actual'] for r in stats),
                              'unsupported_detected': sum(r.get('kind') == 'unsupported' and any('unavailable' in x for x in r['limitations']) for r in stats),
                              'confirmations': sum(bool(r['actual']) for r in stats),
                              'median_ms': statistics.median(r['milliseconds'] for r in stats)}}))
