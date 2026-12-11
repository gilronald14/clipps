import tempfile
import unittest
from pathlib import Path

import composition
import editorial
import story


class ReleaseEditorialTests(unittest.TestCase):
    def test_repeated_question_topic_is_not_a_reason(self):
        cues = [
            dict(start=0, end=3, text='Why did the team replace the old engine?'),
            dict(start=3, end=10, text='The team replaced the old engine before its next road test and checked the replacement unit for defects.'),
            dict(start=10, end=17, text='The team replaced the old engine because an oil leak disabled the cooling system under heavy load.'),
        ]
        self.assertEqual(story.select(cues[:2], 9, 25, 25), [])
        hit = story.select(cues, 9, 25, 25)[0]
        self.assertEqual(hit['story']['causal_cue_matches'], [[2]])
        self.assertFalse(hit['story']['verified'])

    def test_less_blur_keeps_tracking_and_original_timeline(self):
        with tempfile.TemporaryDirectory() as folder:
            record, = editorial.feedback(Path(folder)/'feedback.json',
                                          dict(verdict='revise', note='Less blur', clip=0))
        event = dict(start=1, end=10, enhancements={}, render=dict(
            fit='blur', shots=[dict(fit='blur', start=1, end=4),
                              dict(fit='follow', start=4, end=10, focus_fraction=.67)]))
        editorial.apply_creative_preferences(event, record['changes'])
        wide, tight = event['render']['shots']
        self.assertEqual((event['start'], event['end']), (1, 10))
        self.assertEqual(wide['fit'], 'fit')
        self.assertEqual(tight['fit'], 'follow')
        self.assertIn('pad=', composition.graph(dict(tight, x=.5, y=.5), 4, 720, 1280))
        self.assertNotIn('boxblur', composition.graph(dict(tight, x=.5, y=.5), 4, 720, 1280))
