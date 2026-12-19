import unittest
from types import SimpleNamespace
from allocation import screen,screen_and_compare
from experiment import Experiment

class Fake:
    bounds={'x':(0,1)}
    def evaluate(self,p,adapter,seeds):
        return adapter(p,seeds[0])

def adapter(p,s): return SimpleNamespace(valid=p['x']>0,score=p['x'])

class AllocationTests(unittest.TestCase):
    def setUp(self):
        self.e=Fake(); self.c={str(i):{'x':i/8} for i in range(1,9)}
    def test_halving(self):
        r=screen(self.e,adapter,self.c,range(4),budget=15)
        self.assertEqual((r.winner,r.evaluations),('8',15))
    def test_budget(self):
        r=screen(self.e,adapter,self.c,range(4),budget=9)
        self.assertEqual(r.evaluations,8); self.assertIsNone(r.winner)
    def test_invalid(self):
        r=screen(self.e,adapter,{'a':{'x':0}},[1],budget=1)
        self.assertIsNone(r.winner)
    def test_tie(self):
        r=screen(self.e,adapter,{'b':{'x':1},'a':{'x':1}},[1],budget=2)
        self.assertEqual(r.winner,'a')
    def test_duplicate_seed(self):
        with self.assertRaises(ValueError): screen(self.e,adapter,self.c,[1,1],budget=20)
    def test_holdout(self):
        e=Experiment(self.e); r,d=screen_and_compare(e,adapter,{'x':.5},self.c,range(4),[5,6,7],budget=21)
        self.assertTrue(d.accepted); self.assertEqual(r.evaluations,15)
    def test_overlap(self):
        with self.assertRaises(ValueError): screen_and_compare(Experiment(self.e),adapter,{'x':.5},self.c,[1,2],[2,3,4],budget=21)
    def test_holdout_regression(self):
        def a(p,s): return SimpleNamespace(valid=True,score=p['x'] if s<5 else 1-p['x'])
        r,d=screen_and_compare(Experiment(self.e),a,{'x':.5},self.c,range(4),[5,6,7],budget=21)
        self.assertFalse(d.accepted)
