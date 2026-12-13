import unittest
from unittest.mock import patch

import feedback_interpreter as adapter


class FeedbackProtocolTest(unittest.TestCase):
    def test_provider_alias_is_accepted_without_adding_actions(self):
        changes, _, status = adapter.decode({'edits': ['A'], 'status': 'actionable'}, adapter.ACTIONS)
        self.assertEqual((changes, status), ({'captions': 'active_word'}, 'action'))

    def test_unoffered_or_conflicting_actions_are_rejected(self):
        for ids, available in [(['A'], {}), (['A', 'C'], adapter.ACTIONS), (['H', 'I'], adapter.ACTIONS)]:
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                adapter.decode({'edits': ids, 'status': 'action'}, available)

    def test_offers_read_the_sealed_professional_caption_plan(self):
        event = {'render': {'caption_engine': 'professional'}, 'enhancements': {},
                 'start': 1, 'end': 2}
        transcript = [{'start': 1, 'end': 2, 'text': 'Hello',
                       'words': [{'start': 1, 'end': 2, 'text': 'Hello'}]}]
        self.assertEqual(set(adapter.offers(event, transcript)), set('ABCDE'))
        self.assertEqual(set(adapter.offers(event, [])), set('CDE'))

    def test_negative_verification_requires_confirmation(self):
        available = {'A': adapter.ACTIONS['A']}
        with patch.object(adapter, 'offers', return_value=available), patch.object(
            adapter, 'infer', side_effect=[{'edits':['A'], 'status':'action'}, {'supported': False}],
        ), patch.dict(adapter.os.environ, {'CLIPPS_EXPERIMENTAL_FEEDBACK_AUTO': '1'}):
            changes, _, _, auto = adapter.interpret('Feedback', {'render': {}}, [], {})
        self.assertEqual(changes, {'captions': 'active_word'})
        self.assertFalse(auto)

    def test_caption_conflict_review_can_find_a_different_caption_outcome(self):
        available = {key: adapter.ACTIONS[key] for key in 'ABCDE'}
        with patch.object(adapter, 'offers', return_value=available), patch.object(
            adapter, 'infer', side_effect=[{'edits': ['A', 'B'], 'status': 'action'},
                                           {'outcome': 'larger'}],
        ):
            changes, _, _, automatic = adapter.interpret('Feedback', {'render': {}}, [], {})
        self.assertEqual(changes, {'caption_scale': 1.2})
        self.assertFalse(automatic)
