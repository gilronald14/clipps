import unittest

import story


class StandaloneOpeningTests(unittest.TestCase):
    def test_follow_up_fragments_do_not_become_openings(self):
        for text in (
            "You're kind of doing, they only need to script the companion characters.",
            'For them to be able to program companion characters takes a long time.',
            'Like, yeah, if they pull it off, it would change companion characters.',
        ):
            with self.subTest(text=text):
                cues = [
                    dict(start=0, end=4, text=text),
                    dict(start=4, end=15, text='The companion characters respond to game events because their dialogue uses different scripts in each level.'),
                ]
                self.assertEqual(story.select(cues, 10, 20, 20), [])
