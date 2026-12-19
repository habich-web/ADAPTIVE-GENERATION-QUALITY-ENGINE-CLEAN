import tempfile
import unittest
from pathlib import Path
from fps_benchmark import load

class BenchmarkTests(unittest.TestCase):
    def run_csv(self, content, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'benchmark.csv'
            p.write_text(content, encoding='utf-8')
            return load(p, attempts=1, completed=1, **kwargs)
    def test_constant(self):
        r=self.run_csv('frame_ms\n'+'20\n'*120)
        self.assertEqual(r['metrics']['fps'],50)
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(len(r['sha256']),64)
    def test_short(self):
        self.assertEqual(self.run_csv('frame_ms\n20\n')['status'],'NOT_VERIFIED')
    def test_aggregate_rejected(self):
        with self.assertRaises(ValueError): self.run_csv('sector,fps\n1,60\n')
    def test_nonfinite(self):
        with self.assertRaises(ValueError): self.run_csv('frame_ms\nNaN\n')
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_csv('frame_ms,frame_ms\n10,20\n')
    def test_extra_field(self):
        with self.assertRaises(ValueError): self.run_csv('frame_ms\n10,20\n')
    def test_custom_column(self):
        self.assertEqual(self.run_csv('duration\n10\n',frame_column='duration')['metrics']['fps'],100)
