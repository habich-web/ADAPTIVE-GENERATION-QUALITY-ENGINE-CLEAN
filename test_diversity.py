import unittest, tempfile
from pathlib import Path
from diversity import DiversityArchive
class TestDiversity(unittest.TestCase):
    def setUp(self): self.a=DiversityArchive('fps',['branching','verticality'],capacity=2)
    def add(self,x,y,**kw): return self.a.admit(dict(branching=x,verticality=y),**({'playable':True,'quality':.8}|kw))
    def test_duplicate(self):
        self.assertTrue(self.add(0,0)); self.assertFalse(self.add(0,0)); self.assertEqual(self.a.novelty(dict(branching=0,verticality=0)),0)
    def test_distance(self):
        self.add(0,0); self.assertEqual(self.a.novelty(dict(branching=1,verticality=1)),1)
    def test_quality_gate(self):
        self.assertFalse(self.add(1,1,playable=False)); self.assertFalse(self.add(1,1,quality=.1))
    def test_near_duplicate(self):
        self.add(0,0); self.assertFalse(self.add(.01,.01))
    def test_capacity(self):
        self.add(0,0); self.add(1,1); self.add(0,1); self.assertEqual(len(self.a.entries),2)
    def test_invalid(self):
        with self.assertRaises(ValueError): self.add(float('nan'),0)
    def test_persistence(self):
        self.add(0,0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive.json'; self.a.save(p); b=DiversityArchive('fps',self.a.features); b.load(p); self.assertEqual(b.entries,self.a.entries)
            with self.assertRaises(ValueError): DiversityArchive('platform',self.a.features).load(p)
