import unittest
from seed_diversity import diversity_report

class DiversityTests(unittest.TestCase):
    def test_duplicates(self):
        samples = [{"seed": i, "signature": c * 64} for i, c in enumerate("aab")]
        report = diversity_report(samples)
        self.assertEqual(report["unique_count"], 2)
        self.assertEqual(report["duplicate_count"], 1)
        self.assertEqual(report["largest_group"], 2)
        self.assertFalse(report["promotion_authorized"])
        self.assertEqual(report, diversity_report(samples[::-1]))

    def test_group_distribution(self):
        samples = [{"seed": i, "signature": c * 64} for i, c in enumerate("aaabbc")]
        report = diversity_report(samples)
        self.assertEqual(report["duplicate_group_count"], 2)
        self.assertEqual(report["singleton_count"], 1)
        self.assertEqual(report["duplicate_count"], 3)
        self.assertEqual(report["largest_group"], 3)

    def test_invalid(self):
        valid = {"seed": 1, "signature": "a" * 64}
        for invalid in (valid, dict(valid, seed=True), dict(valid, seed=-1),
                        dict(valid, seed=2, signature="invalid"),
                        dict(valid, seed=2, extra="unexpected")):
            self.assertIsNone(diversity_report([valid, invalid]))
        self.assertIsNone(diversity_report([valid]))

    def test_normalized_distribution(self):
        for signatures, unique, dominant in (("aaaa", .25, 1.), ("aabc", .75, .5), ("abcd", 1., .25)):
            report = diversity_report([{"seed": i, "signature": c * 64} for i, c in enumerate(signatures)])
            self.assertEqual(report["unique_fraction"], unique)
            self.assertEqual(report["dominant_signature_fraction"], dominant)
