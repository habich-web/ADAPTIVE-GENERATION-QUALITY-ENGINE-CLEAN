import unittest
from telemetry import analyze, compare
class TelemetryTests(unittest.TestCase):
    def sample(self, frames, completed=10): return analyze(frames,attempts=10,completed=completed)
    def test_fps(self): self.assertEqual(self.sample([20]*120)['fps'],50)
    def test_p99(self): self.assertEqual(self.sample([10]*117+[100]*3)['p99_ms'],100)
    def test_slow(self): self.assertEqual(self.sample([10,100])['slow_fraction'],.5)
    def test_invalid(self):
        for frames in ([],[0],[float('nan')],[-1]):
            with self.assertRaises(ValueError): self.sample(frames)
    def test_counters(self):
        with self.assertRaises(ValueError): self.sample([10],11)
    def test_insufficient(self): self.assertEqual(compare(self.sample([10]),self.sample([10]))['status'],'NOT_VERIFIED')
    def test_regression(self): self.assertEqual(compare(self.sample([10]*120),self.sample([20]*120))['status'],'FAIL')
    def test_completion(self): self.assertIn('completion',compare(self.sample([10]*120),self.sample([10]*120,8))['reasons'])
    def test_pass(self): self.assertEqual(compare(self.sample([20]*120),self.sample([10]*120))['status'],'PASS')
