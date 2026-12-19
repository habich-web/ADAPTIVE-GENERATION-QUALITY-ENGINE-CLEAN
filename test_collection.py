import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
from collection import collect, verify

class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        Image.new('RGB',(8,8),(100,120,140)).save(self.root/'screenshot.png')
        (self.root/'frames.csv').write_text('frame_ms\n'+'16\n'*120)
        (self.root/'attempts.csv').write_text('attempt_id,completed,jumps,landings,falls,collisions\n'+''.join(f'{i},1,3,3,0,0\n' for i in range(10)))
    def run_collect(self, factory='fps', **kw):
        return collect(self.root, **dict(dict(run_id='r1',factory=factory,seed=1,context='test',fps_counts=dict(attempts=10,completed=10)),**kw))
    def test_fps(self): self.assertEqual(self.run_collect()['status'],'PASS')
    def test_platform(self): self.assertEqual(self.run_collect('platform')['status'],'PASS')
    def test_digest(self):
        r=self.run_collect(); self.assertTrue(verify(r)); r['seed']=2; self.assertFalse(verify(r))
    def test_missing(self):
        (self.root/'frames.csv').unlink()
        with self.assertRaises(ValueError): self.run_collect()
    def test_short(self):
        (self.root/'frames.csv').write_text('frame_ms\n16\n')
        self.assertEqual(self.run_collect()['status'],'NOT_VERIFIED')
    def test_identity(self):
        with self.assertRaises(ValueError): self.run_collect(seed=True)
    def test_symlink(self):
        p=self.root/'frames.csv'; p.rename(self.root/'other.csv'); p.symlink_to(self.root/'other.csv')
        with self.assertRaises(ValueError): self.run_collect()
