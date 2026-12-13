import unittest
from feedback_interpreter import ACTIONS, resolve_outcomes


class DiagnosticBoundaryTest(unittest.TestCase):
    def test_unverified_unavailable_label_does_not_warn(self):
        changes, _, notices, auto = resolve_outcomes({
            'outcomes': ['solid_padding'], 'unavailable': ['color'], 'status': 'action',
        }, {'G': ACTIONS['G']})
        self.assertEqual(changes, {'background': 'neutral'})
        self.assertEqual(notices, [])
        self.assertFalse(auto)

    def test_multiple_and_unrelated_claim(self):
        result = resolve_outcomes({'outcomes':['solid_padding','larger_text'],
            'unavailable':['narrative'], 'status':'action'}, ACTIONS)
        self.assertEqual(result[0], {'background':'neutral','caption_scale':1.2})
        self.assertEqual(result[2], [])

    def test_confirmed_unsupported_only(self):
        result = resolve_outcomes({'outcomes':[], 'unavailable':['pacing'], 'status':'action'},
                                  ACTIONS, verified_domains=('pacing',))
        self.assertEqual(result[0], {})
        self.assertIn('pacing', result[2][0])

    def test_ambiguous_conflict_and_rejected_candidates(self):
        for status in ('ambiguous','conflict'):
            self.assertEqual(resolve_outcomes({'outcomes':[], 'unavailable':['pacing'],
                'status':status}, ACTIONS)[0], {})
            with self.assertRaises(ValueError):
                resolve_outcomes({'outcomes':['larger_text'], 'unavailable':[], 'status':status}, ACTIONS)
        with self.assertRaises(ValueError):
            resolve_outcomes({'outcomes':['larger_text','smaller_text'], 'unavailable':[],
                              'status':'action'}, ACTIONS)

    def test_supported_edit_with_independently_found_missing_domain(self):
        result = resolve_outcomes({'outcomes':['solid_padding'], 'unavailable':['color'], 'status':'action'},
                                  ACTIONS, verified_domains=('narrative',))
        self.assertEqual(result[0], {'background':'neutral'})
        self.assertEqual(result[2], ['Unavailable editing capability: narrative.'])

    def test_verifier_requires_verbatim_evidence(self):
        from unittest.mock import patch
        from feedback_interpreter import verify_unavailable
        note = 'Make the captions bigger and trim the dead air.'
        with patch('feedback_interpreter.infer', return_value={'claims':[
            {'domain':'pacing', 'quote':'trim the dead air'},
            {'domain':'color', 'quote':'make it warmer'},
        ]}):
            self.assertEqual(verify_unavailable(note, ['pacing','color'], ['Make captions larger']), ('pacing',))
