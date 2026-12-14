import json
import unittest
from pathlib import Path

from tools.phase28c_assess import assess


class ProposalIntegrityTest(unittest.TestCase):
    def test_frozen_non_holdout_cases(self):
        path = Path(__file__).resolve().parents[1] / 'tools/phase28c-contract.json'
        for case in json.loads(path.read_text(encoding='utf-8')):
            with self.subTest(case=case['id']):
                result = assess(case)
                self.assertEqual(result['edits'], case['expected'])
                self.assertEqual(result['omitted_diagnostics'], [])
                self.assertEqual(result['false_diagnostics'], [])
                self.assertFalse(result['automatic'])
