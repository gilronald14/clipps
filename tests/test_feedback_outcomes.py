import unittest

from feedback_interpreter import ACTIONS, resolve_outcomes


class OutcomeVerificationTest(unittest.TestCase):
    def test_supported_change_remains_separate_from_unavailable_domain(self):
        changes, _, limitations, auto = resolve_outcomes({
            'outcomes': ['lower_music'], 'unavailable': ['pacing'], 'status': 'action',
        }, {'L': ACTIONS['L']}, verified_domains=('pacing',))
        self.assertEqual(changes, {'music': 'quieter'})
        self.assertTrue(limitations)
        self.assertFalse(auto)

    def test_clip_capability_is_required(self):
        changes, _, limitations, _ = resolve_outcomes({
            'outcomes': ['remove_music'], 'unavailable': [], 'status': 'action',
        }, {})
        self.assertEqual(changes, {})
        self.assertTrue(limitations)

    def test_uncertainty_cannot_authorize_changes(self):
        with self.assertRaises(ValueError):
            resolve_outcomes({
                'outcomes': ['remove_music'], 'unavailable': [], 'status': 'ambiguous',
            }, ACTIONS)
