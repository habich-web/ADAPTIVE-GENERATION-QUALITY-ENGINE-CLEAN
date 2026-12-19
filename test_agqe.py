import unittest, math
from agqe import Engine

def adapter(p,s): return {'playable':True,'quality':1-abs(p['x']-.7)}
class Tests(unittest.TestCase):
    def engine(self): return Engine({'x':(0,1)},{'quality':1},['playable'])
    def test_deterministic(self): self.assertEqual(self.engine().run(adapter,[1,2],[3,4]),self.engine().run(adapter,[1,2],[3,4]))
    def test_quality(self): self.assertGreater(self.engine().run(adapter,[1,2],[3,4])['score'],.95)
    def test_gate(self): self.assertIsNone(self.engine().run(lambda p,s:{'playable':False,'quality':1},[1],[2]))
    def test_nan(self): self.assertFalse(self.engine().evaluate({'x':.5},lambda p,s:{'playable':True,'quality':math.nan},[1]).valid)
    def test_overlap(self):
        with self.assertRaises(ValueError): self.engine().run(adapter,[1],[1])
    def test_mutation_bounds(self):
        e=self.engine()
        for _ in range(100): self.assertTrue(0<=e.mutate({'x':0})['x']<=1)
    def test_validation_gate(self): self.assertIsNone(self.engine().run(lambda p,s:{'playable':s==1,'quality':1},[1],[2]))
if __name__=='__main__': unittest.main()
