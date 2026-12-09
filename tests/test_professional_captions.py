from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from captions_professional import build


class ProfessionalCaptionsTest(unittest.TestCase):
    def setUp(self):
        self.words = 'Recovered memories connect 24 ideas through storytelling and conversation.'.split()
        self.transcript = [dict(
            text=' '.join(self.words), start=10, end=14,
            words=[dict(text=word, start=10 + i * .5, end=10.5 + i * .5)
                   for i, word in enumerate(self.words)],
        )]
        self.clip = dict(segments=[dict(start=10, end=14)], font_size=62)

    def test_preserves_word_timing_limits_lines_and_protects_readable_font(self):
        ass, report = build(dict(self.clip, font_size=12), self.transcript, 1080, 1920)
        self.assertIn('Dialogue: 0,0:00:00.00', ass)
        self.assertLessEqual(report['max_lines'], 2)
        self.assertGreaterEqual(report['font_phone_px'], 17)
        self.assertEqual(report['word_timed'], report['phrases'])
        self.assertGreater(report['keyword_emphases'], 0)
        self.assertLess(report['keyword_emphases'], len(self.words))

    def test_manual_transcript_fallback_and_face_avoidance(self):
        self.transcript[0]['text'] = r'This is corrected {text}\N.'
        ass, report = build(dict(self.clip, caption_avoid=[[.2, .64, .6, .84]]),
                            self.transcript, 1080, 1920)
        self.assertIn('corrected', ass)
        self.assertNotIn('Recovered', ass)
        self.assertNotIn('{text}', ass)
        self.assertTrue(report['estimated_timing'])
        self.assertLess(report['position_y_px'], 600)

    def test_cut_without_word_timing_does_not_display_unverified_words(self):
        clip = dict(self.clip, segments=[dict(start=11, end=14)])
        cue = dict(self.transcript[0], words=[])
        ass, report = build(clip, [cue], 1080, 1920)
        self.assertNotIn('Recovered', ass)
        self.assertEqual(report['untimed_clipped_cues'], 1)
        ass, report = build(clip, self.transcript, 1080, 1920)
        self.assertNotIn('Recovered', ass)
        self.assertIn('24', ass)
        self.assertEqual(report['untimed_clipped_cues'], 0)

    def test_long_ordinary_words_do_not_trigger_emphasis(self):
        words = [dict(word, text='conversation') if word['text'] == '24' else word
                 for word in self.transcript[0]['words']]
        cue = dict(self.transcript[0], words=words, text=' '.join(w['text'] for w in words))
        _, report = build(self.clip, [cue], 1080, 1920)
        self.assertEqual(report['keyword_emphases'], 0)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required to check rendered pixel bounds')
    def test_actual_render_at_phone_size(self):
        ass, _ = build(self.clip, self.transcript, 1080, 1920)
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'captions.ass').write_text(ass, encoding='utf-8')
            output = subprocess.run(
                ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                 'color=c=black:s=1080x1920:r=1',
                 '-vf', 'subtitles=captions.ass,scale=360:640,format=gray',
                 '-frames:v', '1', '-threads', '1', '-f', 'rawvideo', '-'],
                cwd=directory, check=True, capture_output=True,
            ).stdout
        visible = [(offset % 360, offset // 360) for offset, value in enumerate(output) if value > 170]
        self.assertTrue(visible, 'Rendered frame contains no visible caption')
        x, y = zip(*visible)
        self.assertGreater(min(x), 15)
        self.assertLess(max(x), 320)
        self.assertGreater(max(y) - min(y), 10)
        self.assertLess(max(y), 510)
