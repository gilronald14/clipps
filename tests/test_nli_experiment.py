import tempfile
import unittest

from nli_experiment import OfflineNLI, distribution, evaluate, label_order


class NliExperimentTests(unittest.TestCase):
    def test_explicit_label_mapping_and_stable_logits(self):
        labels = label_order({'id2label': {'0':'CONTRADICTION', '1':'ENTAILMENT', '2':'NEUTRAL'}})
        result = distribution([10000, 10002, 10001], labels)
        self.assertAlmostEqual(sum(result.values()), 1)
        self.assertEqual(max(result, key=result.get), 'entailment')
        with self.assertRaises(ValueError):
            label_order({'id2label': {'0': 'LABEL_0', '1': 'LABEL_1', '2': 'LABEL_2'}})

    def test_missing_model_errors_before_backend_import(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                OfflineNLI(root)

    def test_overlap_does_not_prove_entailment(self):
        rows = [dict(id='negation', premise='The pump failed after the seal cracked.',
                     hypothesis='The pump did not fail after the seal cracked.', label='contradiction')]
        report = evaluate(lambda premise, hypothesis: {'entailment':.1, 'contradiction':.8, 'neutral':.1}, rows)
        self.assertEqual(report['nli_accuracy'], 1)
        self.assertEqual(report['lexical_accuracy'], 0)
