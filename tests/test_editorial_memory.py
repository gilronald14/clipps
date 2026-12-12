import tempfile
import unittest
from pathlib import Path

import editorial
import editorial_memory as memory


def review(size=10, **overrides):
    return {
        'profile': 'interview', 'scope': 'project', 'status': 'approved',
        'technical_verification': 'completed', 'revision_changes': {'captions': 'progressive'},
        'source_group': [size, 120], 'rating_before': 2, 'rating': 5,
        **overrides,
    }


class EditorialMemoryTests(unittest.TestCase):
    def proposals(self, *rows, registry=None):
        return memory.proposals(rows, registry or {'profiles': {}})

    def test_two_recordings_not_duplicate_ratings(self):
        self.assertEqual(self.proposals(review(), review()), [])
        candidate, = self.proposals(review(), review(12))
        self.assertEqual((candidate['key'], candidate['value'], candidate['recordings']),
                         ('captions', 'progressive', 2))

    def test_ambiguous_clip_rejection_and_conflict(self):
        self.assertEqual(self.proposals(review(), review(11, revision_changes={})), [])
        self.assertEqual(self.proposals(review(), review(11, scope='clip')), [])
        self.assertEqual(self.proposals(review(), review(11, status='rejected')), [])
        self.assertEqual(self.proposals(review(), review(11, rating=1)), [])
        self.assertEqual(self.proposals(review(), review(11, profile='podcast')), [])
        self.assertEqual(self.proposals(review(), review(11, revision_changes={'captions': 'plain'})), [])
        self.assertEqual(self.proposals(review(), review(11, revision_changes={
            'captions': 'progressive', 'background': 'neutral'})), [])
        self.assertEqual(self.proposals(review(), review(11), review(11, status='rejected')), [])

    def test_dismissal_and_reset_preference(self):
        candidate, = self.proposals(review(), review(11))
        self.assertEqual(self.proposals(review(), review(11), registry={
            'profiles': {}, 'dismissed': [candidate['id']]}), [])
        self.assertEqual(self.proposals(review(), review(11), registry={
            'profiles': {'interview': {'changes': {'captions': 'plain'}}}}), [])

    def test_restore_disallows_arbitrary_options(self):
        document = {'schema': 1, 'registry': {'enabled': True, 'paused': True, 'profiles': {
            'interview': {'changes': {'captions': 'progressive'}}}}}
        self.assertTrue(memory.restore_registry(document)['paused'])
        document['registry']['profiles']['interview']['changes']['out_dir'] = '/tmp'
        with self.assertRaises(ValueError):
            memory.restore_registry(document)

    def test_unsupported_revision_is_retained_when_requested(self):
        with tempfile.TemporaryDirectory() as folder:
            note, = editorial.feedback(Path(folder) / 'feedback.json', {
                'clip': 0, 'verdict': 'revise', 'note': 'Rebuild the visual effects staging',
            }, retain_unresolved=True)
            self.assertEqual(note['status'], 'unresolved')
            self.assertEqual(note['changes'], {})
            self.assertTrue(note['unhandled'])

    def test_history_reads_legacy_feedback_without_rewrite(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'project'
            (p / 'old').mkdir(parents=True)
            (p / 'project.json').write_text(
                '{"jobs":[{"id":"old","action":"auto","options":{"profile":"interview"}}]}')
            path = p / 'old' / 'feedback.json'
            path.write_text('[{"id":"legacy","rating":2,"clip":0,"note":"Use less blur"}]')
            before = path.read_bytes()
            row, = memory.history(Path(folder))
            self.assertEqual(row['rating_meaning'], 'Needs significant improvement')
            self.assertEqual(row['note'], 'Use less blur')
            self.assertEqual(path.read_bytes(), before)
