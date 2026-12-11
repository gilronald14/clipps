from pathlib import Path
import subprocess
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

import editorial
import workspace as w


class AutomaticJobTests(unittest.TestCase):
    def test_plain_language_cutaway_and_caption_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            history = editorial.feedback(Path(directory) / 'feedback.json', dict(
                verdict='revise', clip=0, scope='project', note='No cutaways and less caption emphasis.'))
        self.assertEqual(history[-1]['changes'], {'b_roll': 'off', 'captions': 'plain'})
        event = {'enhancements': {'b_roll': {'id': 'approved-cutaway'}}, 'render': {}}
        editorial.apply_creative_preferences(event, history[-1]['changes'])
        self.assertIsNone(event['enhancements']['b_roll'])
        self.assertEqual(history[-1]['status'], 'proposed')

    def test_trailer_is_not_selected_as_a_question_and_answer(self):
        transcript = [
            dict(start=0, end=2, text='How does the interview wrap up?'),
            dict(start=3, end=9, text="I'm about to interview our guest."),
            dict(start=10, end=12, text='How did the project get started?'),
            dict(start=14, end=20, text='We began with a small working prototype.'),
        ]
        hits = editorial.speech_candidates(transcript, 7, 11, 22)
        self.assertEqual(len(hits), 1)
        self.assertGreater(hits[0]['start'], 9)
        self.assertFalse(editorial.is_hook_question('We run this every morning, right?'))
        self.assertTrue(editorial.is_hook_question('How did the project get started?'))

    def wait(self, pid, jid):
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            with w.LOCK:
                if jid not in w.ACTIVE:
                    job = next(j for j in w.load(pid)['jobs'] if j['id'] == jid)
                    self.assertEqual(job['state'], 'completed', job['error'])
                    return job
            time.sleep(.05)
        self.fail('Automatic job did not finish')

    def test_browser_independent_export_and_verified_resume(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(w, 'DATA', Path(temp) / 'projects'):
            root = Path(temp)
            source = root / 'source.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                            'testsrc2=size=160x90:rate=10:duration=6',
                            str(source)], check=True)
            pid = w.create(source)['id']
            with w.LOCK:
                options = dict(count=1, min_sec=2, max_sec=4, profile='podcast', out_dir=root / 'outputs')
                jid = w.start(pid, 'auto', **options)['id']
                self.assertEqual(w.start(pid, 'auto', **options)['id'], jid)
            job = self.wait(pid, jid)
            dest, = map(Path, job['files'])
            self.assertEqual(w.probe(dest)['height'], 1280)
            self.assertTrue(Path(job['copied'][0]).is_file())
            self.assertEqual(len(w.load(pid)['clips']), 1)
            event, = editorial.load_checkpoint(dest.parent / 'plan.json', job)['clips']
            self.assertTrue(editorial.artifact_valid(dest, event))

            path = dest.parent / 'feedback.json'
            feedback = editorial.feedback(path, {'verdict': 'revise', 'clip': 0,
                                                  'note': 'The captions are too large.'})
            w.atomic(path, feedback)
            revised_id = w.start(pid, 'auto', revision_of=jid, feedback_id=feedback[0]['id'])['id']
            revised = self.wait(pid, revised_id)
            revision, = editorial.load_checkpoint(Path(revised['files'][0]).parent / 'plan.json', revised)['clips']
            self.assertEqual(revision['evidence'], event['evidence'])
            self.assertEqual(revision['start'], event['start'])
            self.assertLess(revision['render']['font_size'], event['render']['font_size'])

            class Approval:
                def _json_body(self):
                    return {'job': revised_id, 'clip': 0, 'verdict': 'keep', 'remember': True}

                def _send(self, status, body):
                    self.status = status

            reply = Approval()
            w.api(reply, 'POST', '/api/workspace/feedback', {'id': [pid]})
            self.assertEqual(reply.status, 200)
            learned_id = w.start(pid, 'auto', **options)['id']
            learned = self.wait(pid, learned_id)
            self.assertEqual(learned['options']['caption_scale'], .8)
            learned_event, = editorial.load_checkpoint(
                Path(learned['files'][0]).parent / 'plan.json', learned)['clips']
            self.assertEqual(learned_event['render']['font_size'], revision['render']['font_size'])

            class GlobalApproval(Approval):
                def _json_body(self):
                    return {'job': revised_id, 'clip': 0, 'verdict': 'keep', 'scope': 'global'}

            global_reply = GlobalApproval()
            w.api(global_reply, 'POST', '/api/workspace/feedback', {'id': [pid]})
            self.assertEqual(global_reply.status, 200)
            self.assertIn('podcast', w.global_preferences()['profiles'])
            second_source = root / 'second-podcast.mp4'
            shutil.copyfile(source, second_source)
            second_project = w.create(second_source)['id']
            another = w.start(second_project, 'auto', **options)['id']
            production = self.wait(second_project, another)
            self.assertEqual(production['options']['caption_scale'], .8)
            original_mtime = dest.stat().st_mtime_ns

            w.update_job(pid, jid, state='running')
            w.recover()
            self.assertEqual(w.load(pid)['jobs'][0]['state'], 'interrupted')
            w.resume(pid, jid)
            self.wait(pid, jid)
            self.assertEqual(dest.stat().st_mtime_ns, original_mtime)

            dest.with_suffix('.srt').write_text('damaged', encoding='utf-8')
            self.assertFalse(editorial.artifact_valid(dest, event))
            w.update_job(pid, jid, state='interrupted')
            w.resume(pid, jid)
            self.wait(pid, jid)
            self.assertTrue(editorial.artifact_valid(dest, event))

            with w.LOCK:
                cancelled = w.start(pid, 'auto', **options)['id']
                w.ACTIVE[cancelled]['cancel'].set()
            deadline = time.monotonic() + 5
            while cancelled in w.ACTIVE and time.monotonic() < deadline:
                time.sleep(.05)
            self.assertNotIn(cancelled, w.ACTIVE)
            job = next(j for j in w.load(pid)['jobs'] if j['id'] == cancelled)
            self.assertEqual(job['state'], 'cancelled')
            self.assertFalse((root / 'outputs' / f'CLIPPS-{cancelled}').exists())
