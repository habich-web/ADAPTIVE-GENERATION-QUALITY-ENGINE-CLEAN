import tempfile
import unittest
from pathlib import Path
from platform_telemetry import load

class PlatformTelemetryTests(unittest.TestCase):
    def read(self, rows, header='attempt_id,completed,jumps,landings,falls,collisions'):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.csv'; p.write_text(header+'\n'+rows,encoding='utf8'); return load(p)
    def test_metrics(self):
        r=self.read('a,1,4,3,1,2\nb,0,2,1,2,0'); self.assertEqual(r['completion'],.5); self.assertAlmostEqual(r['landing_rate'],4/6); self.assertEqual(r['falls_per_attempt'],1.5)
    def test_budget(self):
        self.assertEqual(self.read('\n'.join(f'{i},1,3,3,0,0' for i in range(10)))['status'],'PASS')
    def test_insufficient(self):
        self.assertEqual(self.read('a,1,1,1,0,0')['status'],'NOT_VERIFIED')
    def test_zero_jumps(self):
        self.assertIsNone(self.read('a,1,0,0,0,0')['landing_rate'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.read('a,1,1,1,0,0\na,1,1,1,0,0')
    def test_invalid_counters(self):
        for row in ['a,2,1,1,0,0','a,1,1,2,0,0','a,1,1,1,-1,0']:
            with self.subTest(row=row), self.assertRaises(ValueError): self.read(row)
    def test_missing_header(self):
        with self.assertRaises(ValueError): self.read('a,1','attempt_id,completed')
    def test_empty(self):
        with self.assertRaises(ValueError): self.read('')
