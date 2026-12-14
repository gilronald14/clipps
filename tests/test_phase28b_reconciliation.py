import json
import unittest
from pathlib import Path
from tools.phase28b_replay import evaluate

ROWS = json.loads((Path(__file__).resolve().parents[1] /
                   'tools/phase28b-development-replay.json').read_text(encoding='utf-8'))


def annotated(row):
    return dict(row, clauses=[dict(quote=item['quote'], intent=item['outcome'], force='request') for item in row['expected_clauses']])


class RecordedDiagnosticMisses(unittest.TestCase):
    def test_mixed(self):
        result = evaluate(annotated(ROWS[2]), reconciled=True)
        self.assertEqual(result['changes'], {'background': 'neutral'})
        self.assertFalse(result['annotated_omissions'])

    def test_unsupported_only(self):
        result = evaluate(annotated(ROWS[3]), reconciled=True)
        self.assertEqual(result['changes'], {})
        self.assertFalse(result['annotated_omissions'])

    def test_reconciler_discards_fabricated_evidence_and_withholds_action(self):
        row = dict(ROWS[0], clauses=[{'quote':'invented request', 'intent':'narrative','force':'request'}])
        result = evaluate(row, True)
        self.assertEqual(result['changes'], {})
        self.assertIn('clarification', result['notices'][0])

    def test_negative_conditional_and_comparative_do_not_authorize_edit(self):
        for force in ('negated', 'conditional', 'comparison'):
            with self.subTest(force=force):
                row = annotated(ROWS[0])
                row['clauses'][0]['force'] = force
                self.assertEqual(evaluate(row, True)['changes'], {})

    def test_genuine_contradiction_does_not_render(self):
        row = dict(ROWS[0], note='Make captions bigger. Make captions smaller.', clauses=[
            {'quote':'Make captions bigger.', 'intent':'larger_text','force':'request'},
            {'quote':'Make captions smaller.', 'intent':'smaller_text','force':'request'},
        ])
        self.assertEqual(evaluate(row, True)['changes'], {})
        self.assertIn('conflicting', evaluate(row, True)['notices'][0])

    def test_verified_existing_offer_cannot_add_an_action(self):
        row = dict(ROWS[0], note='Make captions bigger.', clauses=[
            {'quote':'Make captions bigger.', 'intent':'larger_text','force':'request'}])
        result = evaluate(row, True)
        self.assertEqual(result['changes'], {})
        self.assertTrue(result['notices'])

    def test_supported_single_and_multiple(self):
        self.assertEqual(evaluate(annotated(ROWS[0]), True)['notices'], [])
        row = annotated(ROWS[0])
        row['note'] += ' Make captions bigger.'
        row['raw'] = dict(row['raw'], outcomes=['solid_padding','larger_text'])
        row['clauses'].append({'quote':'Make captions bigger.', 'intent':'larger_text','force':'request'})
        self.assertEqual(evaluate(row, True)['changes'], {'background':'neutral','caption_scale':1.2})
        self.assertEqual(evaluate(row, True)['notices'], [])

    def test_ineligible_and_unresolved_are_distinct(self):
        row = annotated(ROWS[0])
        row['offers'] = []
        self.assertIn('Unavailable for this clip', evaluate(row, True)['notices'][0])
        row['raw'] = {'status':'conflict','outcomes':[],'unavailable':[]}
        row['clauses'] = []
        self.assertIn('could not tell', evaluate(row, True)['notices'][0])
