import sys
import unittest
from automated_runs import evaluate
from test_platform_runner import SCRIPT

class AutomatedTests(unittest.TestCase):
    def run_pair(self, candidate=SCRIPT, baseline=SCRIPT):
        return evaluate('platform',sys.executable,sys.executable,range(3),'test',baseline_args=('-c',baseline),candidate_args=('-c',candidate))
    def test_pass(self):
        r=self.run_pair(); self.assertEqual(r['status'],'PASS'); self.assertFalse(r['promotion_authorized']); self.assertEqual(len(r['pairs']),3)
    def test_regression(self): self.assertEqual(self.run_pair(SCRIPT.replace('1,3,2,1,0','0,3,1,2,0'))['status'],'FAIL')
    def test_missing(self): self.assertEqual(self.run_pair('pass')['status'],'NOT_VERIFIED')
    def test_crash(self): self.assertEqual(self.run_pair('raise SystemExit(2)')['status'],'FAIL')
    def test_baseline_crash(self): self.assertEqual(self.run_pair(baseline='raise SystemExit(2)')['status'],'NOT_VERIFIED')
    def test_duplicate(self):
        with self.assertRaises(ValueError): evaluate('fps',sys.executable,sys.executable,[1,1,2],'test')
    def test_fps_missing(self):
        r=evaluate('fps',sys.executable,sys.executable,range(3),'test',baseline_args=('-c','pass'),candidate_args=('-c','pass')); self.assertEqual(r['status'],'NOT_VERIFIED')
