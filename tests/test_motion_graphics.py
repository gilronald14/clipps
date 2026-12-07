import unittest

import motion_graphics


class MotionGraphicsTests(unittest.TestCase):
    def setUp(self):
        self.cues = [
            dict(start=1, end=3, text='We launched Quest 3S.'),
            dict(start=4, end=6, text='It was $299.'),
            dict(start=10, end=12, text='Last year we delivered Quest 3.'),
            dict(start=16, end=19, text='That was $500.'),
        ]
        self.event = dict(start=0, end=25)

    def test_historical_comparison(self):
        cards = motion_graphics.plan(self.event, self.cues)
        first, comparison = cards
        self.assertLess(first['end'], comparison['start'])
        self.assertIn('$201 difference', comparison['detail'])
        self.assertEqual(set(comparison['cues']), {0, 1, 2, 3})
        self.assertIn('Prices cited in interview', motion_graphics.build(cards, 1080, 1920))

    def test_unverified_and_space_constrained(self):
        self.cues[2]['text'] = 'Last year we delivered Quest 30.'
        self.assertEqual(motion_graphics.plan(self.event, self.cues), [])
        self.cues[2]['text'] = 'Last year we delivered Quest 3.'
        self.event['render'] = {'shots': [dict(start=0, end=25, fit='follow', focus_fraction=.9)]}
        self.assertEqual(motion_graphics.plan(self.event, self.cues), [])
