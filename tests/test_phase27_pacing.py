import unittest
from tools.phase27_pacing_review import propose


class PacingTest(unittest.TestCase):
    rule = {'hold_each_side': .2, 'protect_ends': 2, 'minimum_trim': .3, 'maximum_trim': .8}

    def test_cut_stays_inside_quiet_and_cue_gaps(self):
        a, b = propose([(3, 4)], [(0, 2.9), (4.1, 7)], 7, self.rule)
        self.assertAlmostEqual(a, 3.2)
        self.assertAlmostEqual(b, 3.8)

    def test_protects_overlapping_dialogue_and_clip_edges(self):
        self.assertIsNone(propose([(3, 4)], [(0, 3.6), (3.4, 7)], 7, self.rule))
        self.assertIsNone(propose([(1, 2.1)], [(0, 1), (2.1, 7)], 7, self.rule))
