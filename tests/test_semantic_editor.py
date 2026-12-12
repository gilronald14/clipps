import os
import unittest
from unittest.mock import patch

from semantic_editor import SemanticAssessment, rerank


class SemanticEditorTests(unittest.TestCase):
    def test_opt_in_unavailable_preserves_baseline(self):
        hits = [{'score': .2}]
        with patch.dict(os.environ, {'CLIPPS_SEMANTIC_PROVIDER': 'unknown'}):
            result, status = rerank([], hits)
        self.assertEqual(result, hits)
        self.assertEqual(status['status'], 'unavailable')

    def test_provider_can_rerank_without_claiming_entailment(self):
        class Predictor:
            name = 'fixture'

            def assess(self, evidence):
                value = float('answer' in evidence.continuation)
                return SemanticAssessment(value, value, value, ())

        cues = [{'text': text, 'start': i, 'end': i+1}
                for i, text in enumerate(['Question?', 'Unrelated.', 'Question?', 'Specific answer.'])]
        candidates = [dict(start=0, end=2, score=.2), dict(start=2, end=4, score=.1)]
        hits, result = rerank(cues, candidates, Predictor())
        self.assertEqual(hits[0]['start'], 2)
        self.assertFalse(hits[0]['semantic']['entailment_verified'])
        self.assertEqual(result['scored'], 2)
