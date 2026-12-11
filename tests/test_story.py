import unittest
import story


class StoryTests(unittest.TestCase):
    def test_rejects_article_restart_and_dangling_payoff(self):
        clean = 'A photorealistic avatar preserves the gestures of a speaker.'
        payoff = 'An avatar can make a conversation feel more natural with clear eye contact and gestures that match the speaker.'
        cues = [dict(start=0, end=4, text=clean),
                dict(start=4.2, end=14, text=payoff)]
        self.assertTrue(story.select(cues, 10, 20, 20))
        cues[0]['text'] = 'You can have the, a photorealistic avatar that preserves gestures.'
        self.assertFalse(story.select(cues, 10, 20, 20))
        cues[0]['text'] = clean
        cues[1]['text'] = 'An avatar can make conversations feel more natural because.'
        self.assertFalse(story.select(cues, 10, 20, 20))

    def test_does_not_cross_discarded_speech_or_pad_into_next_cue(self):
        cues = [
            dict(start=0, end=4, text='The pump keeps the cooling system running at night.'),
            dict(start=4.2, end=12, text='The pump circulates coolant because the metal holds heat after shutdown and can damage the seals.'),
            dict(start=12.04, end=13, text='If the'),
            dict(start=16, end=24, text='The pump was replaced during the next maintenance visit.'),
        ]
        hit, = story.select(cues, 10, 30, 30)
        self.assertAlmostEqual(hit['end'], 12.04)

    def test_reject_follow_up_even_when_it_contains_specific_nouns(self):
        for text in (
            'So basically if you sign up for the companion characters program, you get a voucher.',
            'So like, one example of that is the arcade with companion characters.',
            'Or this issue affects the production of companion characters.',
            'It was like 90 videos about the companion characters.',
            'And from one release to another to there were companion characters.',
            "I mean, there's a couple of games with programmable companion characters.",
            'Then you can visit the arcade and test the companion characters together.',
            'I just mean I can only think of two games with programmable companion characters.',
            'But one of those games has complex, programmable companion characters.',
            'Talking about being able to program companion characters dynamically.',
            'But given that these games are very different from older ones.',
            "You're kind of doing, they only need to script the companion characters.",
            'For them to be able to program companion characters takes a long time.',
            'Like, yeah, if they pull it off, it would change companion characters.',
            "Oh yeah, I mean, it's exponentially more complicated to script companion characters.",
            "I'm curious to see how interesting it'll be to play with companion characters.",
        ):
            cues = [dict(start=0, end=4, text=text),
                    dict(start=4, end=15, text='The companion characters can respond to game events because their dialogue uses different scripts for each level.')]
            self.assertEqual(story.select(cues, 10, 20, 20), [])

    def test_discard_deictic_openers_and_subordinate_endings(self):
        cues = [
            dict(start=0, end=3, text="So it's not an ordinary camera anymore."),
            dict(start=3, end=12, text='The camera records movement because the floor has reflective markers.'),
            dict(start=12, end=20, text="And even if there are no markers, if it's a different camera."),
        ]
        self.assertEqual(story.select(cues, 7, 20, 20), [])

    def test_rejects_a_garbled_restart_as_payoff(self):
        cues = [
            dict(start=0, end=4, text='The companion characters use scripts that can change between levels.'),
            dict(start=4, end=15, text='And from one release to another to there were companion character scripts that could continue between levels.'),
        ]
        self.assertEqual(story.select(cues, 10, 20, 20), [])

    def test_multipart_answer_requires_every_part_and_extends_to_payoff(self):
        cues = [
            dict(start=0, end=3, text='How did the repair reduce noise and why did testing take weeks?'),
            dict(start=3, end=11, text='The repair reduced noise because a rubber mount isolated the motor from the cabinet.'),
            dict(start=11, end=16, text='Testing took weeks because the adhesive needed time to cure at several different temperatures.'),
        ]
        self.assertEqual(story.select(cues[:2], 10, 20, 20), [])
        best = story.select(cues, 10, 20, 20)[0]
        self.assertGreaterEqual(best['end'], 16)
        self.assertEqual(len(best['story']['answer_topic_matches']), 2)
        self.assertEqual(best['story']['closing_cues'], [2])
        self.assertFalse(best['story']['verified'])

    def test_does_not_cross_turn_into_unrelated_answer(self):
        cues = [
            dict(start=0, end=2, text='Why was the engine replaced before the test?'),
            dict(start=2, end=5, text='I cannot remember much about that.'),
            dict(start=5, end=7, text='How did the new engine produce more power?'),
            dict(start=7, end=13, text='The engine produced more power because the valve timing improved under load and torque increased substantially.'),
        ]
        hits = story.select(cues, 6, 18, 18)
        self.assertEqual([hit['story']['opening_cues'] for hit in hits], [[2]])

    def test_story_does_not_require_a_question(self):
        cues = [
            dict(start=1, end=4, text='Our company nearly collapsed over a failed battery prototype.'),
            dict(start=4, end=8, text='I remember thinking the whole project was finished'),
            dict(start=8, end=12, text='but the battery recovered after we isolated a faulty controller.'),
        ]
        hit, = story.select(cues, 7, 15, 15)
        self.assertEqual(hit['story']['closing_cues'], [1, 2])
        self.assertEqual(hit['story']['question_parts'], [])
        self.assertTrue(hit['story']['emotional_signal'])
