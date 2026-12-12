import unittest

import story_hooks


class StoryHookTests(unittest.TestCase):
    def test_restore_complete_named_setup_before_matching_analogy(self):
        hit = dict(start=4.4, end=28)
        cues = [dict(start=0, end=4, text='For example, you mentioned automatic real-time translation.'),
                dict(start=4.5, end=8, text='Basically the universal translator.')]
        expanded = story_hooks.refine(hit, cues, 18, 30)
        self.assertEqual((expanded['start'], expanded['end']), (0, 28))
        self.assertEqual(expanded['hook']['cue_ids'], [0, 1])
        self.assertEqual(story_hooks.refine(hit, cues, 18, 25), hit)
        cues[1]['text'] = 'Basically the universal recording studio.'
        self.assertEqual(story_hooks.refine(hit, cues, 18, 30), hit)

    def test_demo_hook_removes_general_intro_without_reordering(self):
        hit = dict(start=0, end=35)
        cues = [dict(start=0, end=7, text='Technology can make this feel convincing, right?'),
                dict(start=10, end=13, text='When I did that ping pong demo, I was surprised.'),
                dict(start=14, end=19, text='I dropped the paddle on the virtual table.'),
                dict(start=19, end=21, text='It shattered.')]
        adjusted = story_hooks.refine(hit, cues, 22)
        self.assertGreater(adjusted['start'], 9)
        self.assertEqual(adjusted['end'], hit['end'])
        cues[0]['text'] = 'This was not a real experiment.'
        self.assertEqual(story_hooks.refine(hit, cues, 22), hit)

    def test_restart_requires_exact_word_timing(self):
        hit = dict(start=0, end=32)
        cue = dict(start=0, end=4, text="We just shipped or now it's Headset7, the new model")
        next_cue = dict(start=5, end=10, text="Mixed reality has improved.")
        self.assertEqual(story_hooks.refine(hit, [cue, next_cue], 22), hit)
        cue['words'] = [dict(start=2, end=3, text='Headset7,')]
        self.assertEqual(story_hooks.refine(hit, [cue, next_cue], 22)['start'], 2)
