import unittest
import subprocess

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

    def test_translation_panel_requires_the_spoken_mechanism(self):
        cues = [dict(start=1, end=3, text='We use a universal translator.'),
                dict(start=7, end=9, text='That means we can speak to'),
                dict(start=9, end=11, text='each other in real -time in different languages.')]
        card, = motion_graphics.plan(self.event, cues)
        self.assertEqual(card['cues'], [0, 1, 2])
        self.assertGreaterEqual(card['end'] - card['start'], 3)
        self.assertEqual(card['asset_id'], motion_graphics.TRANSLATION_ASSET)
        rendered = motion_graphics.build([card], 1080, 1920)
        self.assertIn('Another language', rendered)
        self.assertIn(r'\move(', rendered)
        cues[1]['text'] = "That means we can't speak to"
        self.assertEqual(motion_graphics.plan(self.event, cues), [])
        cues[1]['text'] = 'That means we can speak to'
        cues[2]['text'] = 'each other about different languages.'
        self.assertEqual(motion_graphics.plan(self.event, cues), [])

    def test_unverified_and_space_constrained(self):
        self.cues[2]['text'] = 'Last year we delivered Quest 30.'
        self.assertEqual(motion_graphics.plan(self.event, self.cues), [])
        self.cues[2]['text'] = 'Last year we delivered Quest 3.'
        self.event['render'] = {'shots': [dict(start=0, end=25, fit='follow', focus_fraction=.9)]}
        card, = motion_graphics.plan(self.event, self.cues)
        self.assertEqual(card['layout'], 'panel')
        self.assertIn('overlay', motion_graphics.layout_filter([card], 720, 1280))

    def test_illustration_requires_observed_outcome(self):
        cues = [dict(start=2, end=4, text='I dropped the ping pong paddle on the virtual table'),
                dict(start=4, end=5, text='and it shattered.')]
        card, = motion_graphics.plan(self.event, cues)
        self.assertEqual(card['impact'], 5)
        self.assertIn('Illustration of the story', motion_graphics.build([card], 720, 1280))
        cues[1]['words'] = [dict(start=4.65, end=5, text='shattered.')]
        self.assertEqual(motion_graphics.plan(self.event, cues)[0]['impact'], 4.65)
        cues[1]['text'] = 'and it looked fine.'
        self.assertEqual(motion_graphics.plan(self.event, cues), [])

    def test_named_historical_comparison_without_quest(self):
        cues = [dict(start=2, end=4, text='At launch, Alpha Kit cost $250.'),
                dict(start=8, end=11, text='Last year, Beta Kit was $175.')]
        card, = motion_graphics.plan(self.event, cues)
        self.assertEqual(card['rows'], ['Alpha Kit  $250', 'Beta Kit  $175'])
        self.assertEqual(card['difference'], '$75 difference')
        cues[1]['text'] = 'Beta Kit might cost $175.'
        self.assertEqual(motion_graphics.plan(self.event, cues), [])

    def test_wide_panel_only_recomposes_during_graphic(self):
        events = [dict(layout='panel', start=1, end=2)]
        clip = dict(segments=[dict(start=10, end=13)], shots=[dict(start=10, end=13, fit='blur')])
        graph = motion_graphics.layout_filter(events, 180, 320, clip=clip,
                                              source=dict(width=854, height=480))
        result = subprocess.run(
            ['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=180x320:r=2:d=3',
             '-vf', graph + ',crop=2:2:0:0,format=rgb24', '-threads', '1',
             '-f', 'rawvideo', '-'], check=True, capture_output=True).stdout
        self.assertGreater(result[0], 200)
        self.assertLess(result[2*12], 40)
        self.assertGreater(result[5*12], 200)
