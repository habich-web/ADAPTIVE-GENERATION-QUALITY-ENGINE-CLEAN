import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
from paired_runs import evaluate

class PairedTests(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.counts={s:{str(i):dict(attempts=10,completed=10) for i in range(3)} for s in ('baseline','candidate')}
        for s in self.counts:
            for i in range(3):
                p=self.root/s/str(i); p.mkdir(parents=True)
                Image.new('RGB',(8,8),(100,120,140)).save(p/'screenshot.png')
                (p/'frames.csv').write_text('frame_ms\n'+'16\n'*120)
                (p/'attempts.csv').write_text('attempt_id,completed,jumps,landings,falls,collisions\n'+''.join(f'{j},1,3,3,0,0\n' for j in range(10)))
    def run_pair(self,f='fps'): return evaluate(self.root,f,range(3),'same',self.counts)
    def test_fps(self): self.assertEqual(self.run_pair()['status'],'PASS')
    def test_platform(self): self.assertEqual(self.run_pair('platform')['status'],'PASS')
    def test_regression(self):
        (self.root/'candidate/1/frames.csv').write_text('frame_ms\n'+'32\n'*120)
        self.assertEqual(self.run_pair()['status'],'FAIL')
    def test_missing(self):
        (self.root/'candidate/1/frames.csv').unlink(); self.assertEqual(self.run_pair()['status'],'NOT_VERIFIED')
    def test_resolution(self):
        Image.new('RGB',(9,8)).save(self.root/'candidate/1/screenshot.png'); self.assertEqual(self.run_pair()['status'],'NOT_VERIFIED')
    def test_duplicate(self):
        with self.assertRaises(ValueError): evaluate(self.root,'fps',[1,1,2],'same',self.counts)
    def test_no_promotion(self): self.assertFalse(self.run_pair()['promotion_authorized'])
    def test_platform_regression(self):
        (self.root/'candidate/1/attempts.csv').write_text('attempt_id,completed,jumps,landings,falls,collisions\n'+''.join(f'{j},0,3,1,2,0\n' for j in range(10)))
        self.assertEqual(self.run_pair('platform')['status'],'FAIL')
