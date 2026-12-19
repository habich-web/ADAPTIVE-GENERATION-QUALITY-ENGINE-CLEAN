import unittest
from evaluation_cache import EvaluationCache
from agqe import Engine
from experiment import Experiment

class CacheTests(unittest.TestCase):
    def test_hit(self):
        c=EvaluationCache(lambda p,s: {'x':s},'r'); c({},1); self.assertEqual(c({},1),{'x':1}); self.assertEqual(c.hits,1)
    def test_seed(self):
        c=EvaluationCache(lambda p,s:s,'r'); self.assertNotEqual(c({},1),c({},2))
    def test_params(self):
        c=EvaluationCache(lambda p,s:p,'r'); self.assertNotEqual(c({'x':1},1),c({'x':2},1))
    def test_eviction(self):
        c=EvaluationCache(lambda p,s:s,'r',1); c({},1); c({},2); c({},1); self.assertEqual(c.misses,3)
    def test_mutation(self):
        c=EvaluationCache(lambda p,s:{'x':[]},'r'); c({},1)['x'].append(1); self.assertEqual(c({},1),{'x':[]})
    def test_error(self):
        with self.assertRaises(ValueError): EvaluationCache(None,'',0)
    def test_holdout_fresh(self):
        calls=[]
        def adapter(p,s):
            calls.append(s); return {'ok':True,'x':.5}
        e=Experiment(Engine({'p':(0,0)},{'x':1},['ok']))
        e.run(adapter,{'p':0},[1],[2],[3,4,5],rounds=3,population=4,cache_revision='r')
        self.assertLessEqual(calls.count(1),2)
        self.assertEqual([calls.count(s) for s in [3,4,5]],[2,2,2])
