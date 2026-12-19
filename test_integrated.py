import unittest, tempfile
from pathlib import Path
from integrated import IntegratedFactory
from diversity import DiversityArchive
from test_unified import fixture

class IntegratedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.open()
    def open(self):
        def generate(p,s):
            m=fixture(); v=round(255*p['x']); m['image']=dict(width=4,height=1,pixels=[(0,0,0),(0,0,0),(v,v,v),(v,v,v)]); return m
        self.f=IntegratedFactory('fps',DiversityArchive('fps',['x']),{'x':(0,1)},{'x':0},self.path,'demo',generate)
    def tearDown(self): self.f.close(); self.tmp.cleanup()
    def enqueue(self): return self.f.enqueue([1],[2],[3,4,5],rounds=2,population=4)
    def test_promotes(self):
        self.enqueue(); self.assertEqual(self.f.run(22),22); self.assertEqual(self.f.history.current()[0],2)
    def test_budget(self):
        self.enqueue(); self.assertEqual(self.f.run(21),0); self.assertEqual(self.f.history.current()[0],1)
    def test_restart(self):
        self.enqueue(); self.f.close(); self.open(); self.f.run(22); self.assertEqual(self.f.history.current()[0],2)
    def test_reuse(self):
        self.enqueue(); self.enqueue(); self.f.run(44); self.assertEqual(self.f.queue.records()[1][2],'failed'); self.assertEqual(self.f.history.current()[0],2)
    def test_overlap(self):
        with self.assertRaises(ValueError): self.f.enqueue([1],[1],[3,4,5])
    def test_no_gain(self):
        self.f.adapter=lambda p,s: dict(playable=True,structure=.5,balance=.5,novelty=.5,visual=.5)
        self.enqueue(); self.f.run(22); self.assertEqual(self.f.history.current()[0],1)
