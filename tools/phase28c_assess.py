"""Evaluate proposal fidelity separately from diagnostics on supplied clause responses."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from feedback_interpreter import ACTIONS, apply_reconciliation


def assess(row):
    edits, _, notices, automatic = apply_reconciliation(
        row['note'], row['raw'], {key: ACTIONS[key] for key in row['offers']}, row['clauses'])
    expected = set(row['expected'].items())
    actual = set(edits.items())
    required = row['notice']
    return {'id': row['id'], 'edits': edits, 'notices': notices, 'automatic': automatic,
            'expected_edits': len(expected), 'recalled_edits': len(expected & actual),
            'stray_edits': sorted(actual - expected),
            'omitted_diagnostics': [item for item in required if not any(item in n for n in notices)],
            'false_diagnostics': [n for n in notices if not any(item in n for item in required)]}


if __name__ == '__main__':
    rows = [assess(row) for row in json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))]
    print(json.dumps(rows, indent=2))
    print(json.dumps({
        'recalled_edits': sum(row['recalled_edits'] for row in rows),
        'expected_edits': sum(row['expected_edits'] for row in rows),
        **{key: sum(len(row[key]) for row in rows)
           for key in ('stray_edits', 'omitted_diagnostics', 'false_diagnostics')},
    }))
