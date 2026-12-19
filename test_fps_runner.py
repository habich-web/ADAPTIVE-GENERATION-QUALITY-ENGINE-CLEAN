import sys
import unittest
from unittest.mock import patch
import subprocess
from fps_runner import run

class RunnerTests(unittest.TestCase):
    def test_missing(self):
        with self.assertRaises(FileNotFoundError): run('/nonexistent-agqe',seed=1,context='test')
    def test_invalid_seed(self):
        with self.assertRaises(ValueError): run(sys.executable,seed=True,context='test')
    def test_timeout(self):
        self.assertEqual(run(sys.executable,seed=1,context='test',arguments=('-c','import time; time.sleep(2)'),timeout=.1)['reason'],'timeout')
    def test_failure(self):
        self.assertEqual(run(sys.executable,seed=1,context='test',arguments=('-c','raise SystemExit(4)'))['exit_code'],4)
    def test_missing_evidence(self):
        self.assertEqual(run(sys.executable,seed=1,context='test',arguments=('-c','pass'))['status'],'NOT_VERIFIED')
    def test_launch_failure(self):
        with patch('fps_runner.subprocess.run',side_effect=OSError):
            self.assertEqual(run(sys.executable,seed=1,context='test')['reason'],'launch failed')
