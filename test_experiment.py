import unittest
from agqe import Engine
from experiment import Experiment

class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.e=Experiment(Engine({'x':(0,1)},{'quality':1},['playable']))
        self.a={'x':.4}; self.b={'x':.8}
    def adapter(self,p,s): return {'playable':True,'quality':p['x']}
    def test_gain(self): self.assertTrue(self.e.compare(self.adapter,self.a,self.b,[1,2,3]).accepted)
    def test_equal(self): self.assertEqual(self.e.compare(self.adapter,self.a,self.a,[1,2,3]).reason,'insufficient_gain')
    def test_invalid(self):
        self.assertEqual(self.e.compare(lambda p,s:{'playable':p['x']<.7,'quality':p['x']},self.a,self.b,[1,2,3]).reason,'candidate_invalid')
    def test_regression(self):
        self.assertEqual(self.e.compare(lambda p,s:{'playable':True,'quality':1-p['x'] if s==3 else p['x']},self.a,self.b,[1,2,3]).reason,'seed_regression')
    def test_reuse(self):
        self.e.compare(self.adapter,self.a,self.b,[1,2,3])
        with self.assertRaises(ValueError): self.e.compare(self.adapter,self.a,self.b,[3,4,5])
    def test_overlap(self):
        with self.assertRaises(ValueError): self.e.run(self.adapter,self.a,[1],[1],[3,4,5])
    def test_run(self):
        d,p=self.e.run(self.adapter,self.a,[1,2],[3,4],[5,6,7]); self.assertTrue(d.accepted); self.assertGreater(p['x'],.4)
    def test_budget(self):
        with self.assertRaises(ValueError): self.e.run(self.adapter,self.a,[1],[2],[3,4,5],rounds=101)
