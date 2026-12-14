"""Replay retained outcomes. Pipe separately labeled JSON rows via an input file."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feedback_interpreter as adapter


def evaluate(row, reconciled=False):
    available = {key: adapter.ACTIONS[key] for key in row['offers']}
    raw = row['raw']
    if reconciled:
        changes, labels, notices, automatic = adapter.apply_reconciliation(
            row['note'], raw, available, row.get('clauses', []))
    else:
        changes, labels, notices, automatic = adapter.resolve_outcomes(
            raw, available, verified_domains=row.get('verified_domains', ()))
    expected = row.get('expected_clauses', [])
    represented = {k for k, code in adapter.OUTCOMES.items()
                   if adapter.ACTIONS[code][0] in changes and
                   changes[adapter.ACTIONS[code][0]] == adapter.ACTIONS[code][1]}
    return {'note': row['note'], 'raw': raw, 'offers': row['offers'],
            'changes': changes, 'labels': labels, 'notices': notices,
            'automatic': automatic, 'annotated_clauses': expected,
            'annotated_omissions': [item for item in expected if item['outcome'] not in represented
                   and not any(item['outcome'] in notice for notice in notices)],
            'clauses_supplied': row.get('clauses', []),
            'previous_verifier': row.get('previous_verifier')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('--reconciled', action='store_true')
    args = parser.parse_args()
    print(json.dumps([evaluate(row, args.reconciled) for row in json.loads(
        args.input.read_text(encoding='utf-8'))], indent=2))
