import re
import unittest

from captions_professional import build


class ActiveWordTest(unittest.TestCase):
    def render(self, style, words):
        return build({
            'caption_style': style, 'segments': [{'start': 10.1, 'end': 12}],
        }, [{'text': 'Look look here', 'start': 10.1, 'end': 11.0, 'words': words}], 1080, 1920)

    def test_measured_intervals_and_fixed_layout(self):
        ass, qc = self.render('active_word', [
            {'text': 'Look', 'start': 10.0, 'end': 10.21},
            {'text': 'look', 'start': 10.30, 'end': 10.55},
            {'text': 'here', 'start': 10.57, 'end': 11.0},
        ])
        events = [line.split(',', 9) for line in ass.splitlines() if line.startswith('Dialogue:')]
        self.assertEqual(qc['active_word_events'], 3)
        self.assertEqual(qc['active_word_fallback_phrases'], 0)
        self.assertEqual([(event[1], event[2]) for event in events if '00D7F8' in event[9]], [
            ('0:00:00.00', '0:00:00.11'), ('0:00:00.20', '0:00:00.45'),
            ('0:00:00.47', '0:00:00.90'),
        ])
        self.assertEqual(len({re.sub(r'\{\\1c[^}]+\}', '', event[9]) for event in events}), 1)
        self.assertEqual(len([event for event in events if '00D7F8' not in event[9]]), 2)

    def test_no_highlight_without_measured_timing(self):
        ass, qc = self.render('active_word', [])
        self.assertNotIn('00D7F8', ass)
        self.assertEqual(qc['active_word_events'], 0)
        self.assertGreater(qc['active_word_fallback_phrases'], 0)
