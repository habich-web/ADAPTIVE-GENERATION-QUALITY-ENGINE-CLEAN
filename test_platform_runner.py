import sys
import unittest
from platform_runner import run
from collection import verify

SCRIPT = '''from pathlib import Path
from PIL import Image
import sys
p=Path(sys.argv[sys.argv.index('--agqe-output')+1])
Image.new('RGB',(8,8),(100,120,140)).save(p/'screenshot.png')
(p/'attempts.csv').write_text('attempt_id,completed,jumps,landings,falls,collisions\\n'+''.join(f'{i},1,3,2,1,0\\n' for i in range(10)))
'''
class PlatformRunnerTests(unittest.TestCase):
    def execute(self,script,**kw):
        return run(sys.executable,seed=42,context='test',arguments=('-c',script),**kw)
    def test_valid(self):
        r=self.execute(SCRIPT); self.assertEqual(r['status'],'PASS'); self.assertTrue(verify(r)); self.assertEqual(r['seed'],42); self.assertAlmostEqual(r['gameplay']['landing_rate'],2/3)
    def test_short(self):
        self.assertEqual(self.execute(SCRIPT.replace('range(10)','range(1)'))['status'],'NOT_VERIFIED')
    def test_bad_counts(self):
        self.assertEqual(self.execute(SCRIPT.replace('1,3,2,1,0','1,3,4,1,0'))['status'],'NOT_VERIFIED')
    def test_missing(self):
        self.assertEqual(self.execute('pass')['status'],'NOT_VERIFIED')
    def test_crash(self):
        self.assertEqual(self.execute('raise SystemExit(7)')['exit_code'],7)
    def test_timeout(self):
        self.assertEqual(self.execute('import time; time.sleep(2)',timeout=.1)['reason'],'timeout')
    def test_invalid_identity(self):
        with self.assertRaises(ValueError): run(sys.executable,seed=True,context='test')
