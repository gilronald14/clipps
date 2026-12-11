"""Regression for the reported stationary-caption feedback failure."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import captions_professional
import editorial
import motion_graphics


REPORT = ("The caption is stationary what I mean is it put all the captions instead "
          "follow what it says also the graphical output its so simple")


def parse(note, *, graphics_kinds=()):
    with tempfile.TemporaryDirectory() as temp:
        return editorial.feedback(Path(temp) / 'feedback.json', dict(
            clip=0, verdict='revise', rating=2, scope='clip', note=note),
            graphics_kinds=graphics_kinds)[-1]


def source():
    return [dict(start=10.2, end=12, text='We can talk.', words=[
        dict(text='We', start=10.2, end=10.6),
        dict(text='can', start=10.8, end=11.2),
        dict(text='talk.', start=11.6, end=12),
    ])]


def clip():
    return dict(segments=[dict(start=10, end=13)], caption_style='progressive',
                caption_engine='professional', font_size=62)


class ProgressiveFeedbackTests(unittest.TestCase):
    def test_exact_report_accepted_with_explicit_graphics_limitation(self):
        result = parse(REPORT)
        self.assertEqual(result['changes'], {'captions': 'progressive'})
        self.assertEqual(result['scope'], 'clip')
        self.assertEqual(result['note'], REPORT)
        self.assertEqual(result['rating'], 2)
        self.assertEqual(result['status'], 'proposed')
        self.assertIn('graphics redesign', result['unhandled'][0])

    def test_paraphrases_and_negative(self):
        for note in ('Word by word captions', 'Captions should follow the speech',
                     'Reveal captions one word at a time'):
            with self.subTest(note=note):
                self.assertEqual(parse(note)['changes']['captions'], 'progressive')
        for note in ('No word-by-word captions', "Don't reveal captions word by word",
                     'Keep captions static', 'Plain captions'):
            with self.subTest(note=note):
                self.assertEqual(parse(note)['changes']['captions'], 'plain')

    def test_unsupported_graphics_only_not_silently_removed(self):
        with self.assertRaisesRegex(ValueError, 'graphics redesign'):
            parse('The graphical output is too simple')
        self.assertEqual(parse('Remove graphics')['changes'], {'graphics': 'off'})

    def test_graphics_upgrade_only_on_existing_translation(self):
        result = parse(REPORT, graphics_kinds=('translation',))
        self.assertEqual(result['changes'], {'captions': 'progressive',
                                           'graphics_style': 'detailed_translation'})
        self.assertEqual(result['unhandled'], [])
        event = dict(render={}, enhancements={'graphics': [dict(
            kind='translation', layout='panel', start=1, end=7, cues=[1, 2, 3])]})
        editorial.apply_creative_preferences(event, result['changes'])
        card = event['enhancements']['graphics'][0]
        self.assertEqual(card['cues'], [1, 2, 3])
        self.assertEqual(card['style'], 'detailed_translation')
        ass = motion_graphics.build([card], 1080, 1920)
        self.assertIn('Real-time translation', ass)
        self.assertIn('One language', ass)
        self.assertIn('Another language', ass)
        self.assertIn('Real time', ass)
        self.assertIn('Translation', ass)

    def test_revision_preserves_source_and_graphics(self):
        original = dict(transcript=source(), clips=[dict(start=10, end=13,
            render=dict(caption_style='plain', caption_engine='professional', font_size=62),
            enhancements=dict(graphics=[dict(kind='translation')]))])
        job = dict(source_identity='fixture', revision=1, options=dict(
            revision_clip=0, revision_of='original', feedback_id='feedback',
            changes=parse(REPORT)['changes']))
        result = editorial.revise(original, job)
        self.assertEqual(result['transcript'], original['transcript'])
        event = result['clips'][0]
        self.assertEqual((event['start'], event['end']), (10, 13))
        self.assertEqual(event['enhancements'], original['clips'][0]['enhancements'])
        self.assertEqual(event['render']['caption_style'], 'progressive')
        self.assertEqual(original['clips'][0]['render']['caption_style'], 'plain')

    def test_word_start_reveal_and_no_future_text_visible(self):
        ass, report = captions_professional.build(clip(), source(), 1080, 1920)
        rows = [line for line in ass.splitlines() if line.startswith('Dialogue:')]
        self.assertEqual(len(rows), 3)
        self.assertIn('0:00:00.20,0:00:00.80', rows[0])
        self.assertIn('0:00:00.80,0:00:01.60', rows[1])
        self.assertIn('0:00:01.60,0:00:02.00', rows[2])
        self.assertIn(r'{\alpha&HFF&}can', rows[0])
        self.assertIn(r'{\alpha&HFF&}talk.', rows[1])
        self.assertNotIn(r'\alpha&HFF&', rows[2])
        self.assertEqual(report['progressive_events'], 3)
        self.assertEqual(report['progressive_fallback_phrases'], 0)

    def test_untimed_cue_uses_phrase_fallback(self):
        untimed = [dict(start=10.2, end=12, text='We can talk.')]
        ass, report = captions_professional.build(clip(), untimed, 1080, 1920)
        self.assertEqual(report['progressive_events'], 0)
        self.assertGreater(report['progressive_fallback_phrases'], 0)
        self.assertNotIn(r'\alpha&HFF&', ass)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg unavailable')
    def test_detailed_translation_ass_decodes(self):
        card = dict(kind='translation', layout='panel', style='detailed_translation',
                    start=0, end=3, cues=[1, 2, 3])
        ass = motion_graphics.build([card], 360, 640)
        with tempfile.TemporaryDirectory() as temp:
            Path(temp, 'graphics.ass').write_text(ass, encoding='utf-8')
            subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi',
                '-i', 'color=c=black:s=360x640:r=10:d=3', '-vf', 'subtitles=graphics.ass',
                '-f', 'null', '-'], cwd=temp, check=True, timeout=45)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg unavailable')
    def test_ass_renders_changing_frames(self):
        ass, _ = captions_professional.build(clip(), source(), 360, 640)
        with tempfile.TemporaryDirectory() as temp:
            Path(temp, 'captions.ass').write_text(ass, encoding='utf-8')
            result = subprocess.run([
                'ffmpeg', '-v', 'error', '-nostdin', '-f', 'lavfi', '-i',
                'color=c=black:s=360x640:r=10:d=3', '-vf', 'subtitles=captions.ass',
                '-f', 'framemd5', '-'], cwd=temp, text=True, capture_output=True,
                check=True, timeout=45)
            hashes = [line.rsplit(',', 1)[-1].strip() for line in result.stdout.splitlines()
                      if line and not line.startswith('#')]
            self.assertEqual(len(hashes), 30)
            self.assertNotEqual(hashes[4], hashes[10])
            self.assertNotEqual(hashes[10], hashes[17])


if __name__ == '__main__':
    unittest.main()
