import unittest
from live_players import Observation, run
class Fake:
    def __init__(self, end=2): self.end=end; self.actions=[]; self.stopped=False
    def reset(self, seed): return Observation(0,2,True,True)
    def step(self,a):
        self.actions.append(a); n=len(self.actions)
        return Observation(n,2,True,False,n==self.end)
    def stop(self): self.stopped=True
class Tests(unittest.TestCase):
    def test_platform(self):
        e=Fake(); self.assertEqual(run(e,'platform',1)['status'],'completed'); self.assertTrue(e.actions[0].jump); self.assertTrue(e.stopped)
    def test_fps(self):
        e=Fake(); run(e,'fps',1); self.assertTrue(e.actions[0].interact); self.assertFalse(e.actions[0].jump)
    def test_budget(self):
        e=Fake(10); self.assertEqual(run(e,'fps',1,1)['status'],'budget_exhausted'); self.assertEqual(len(e.actions),1)
    def test_bad_observation(self):
        e=Fake(); e.reset=lambda seed: Observation(float('nan'),2,True,False)
        with self.assertRaises(ValueError): run(e,'fps',1)
        self.assertTrue(e.stopped)
    def test_exception_cleanup(self):
        e=Fake(); e.step=lambda a: (_ for _ in ()).throw(RuntimeError())
        with self.assertRaises(RuntimeError): run(e,'fps',1)
        self.assertTrue(e.stopped)
    def test_bad_budget(self):
        with self.assertRaises(ValueError): run(Fake(),'fps',1,0)
