import unittest,json,hashlib
from parameter_search import search
class SearchTests(unittest.TestCase):
    def run_search(self, mode='good', **kw):
        def evaluate(a,b,seeds):
            def report(seed,completion):
                r=dict(factory='platform',context='test',seed=seed,status='PASS',gameplay=dict(completion=completion,landing_rate=.8,falls_per_attempt=0,collisions_per_attempt=0))
                r['digest']=hashlib.sha256(json.dumps(r,sort_keys=True,allow_nan=False).encode()).hexdigest(); return r
            gain=.1 if b['x']>a['x'] else 0
            if mode=='holdout' and 4 in seeds: gain=0
            pairs=[dict(seed=s,status='PASS',baseline=report(s,.5),candidate=report(s,.5+gain)) for s in seeds]
            if mode=='tamper': pairs[0]['candidate']['gameplay']['completion']=1
            return dict(factory='platform',context='test',status='PASS',pairs=pairs)
        args=dict(factory='platform',context='test',initial={'x':.5},bounds={'x':(0,1)},train=[1,2,3],holdout=[4,5,6],evaluate=evaluate); args.update(kw); return search(**args)
    def test_improvement(self): self.assertEqual(self.run_search()['recommended'],{'x':.6})
    def test_holdout(self): self.assertEqual(self.run_search('holdout')['recommended'],{'x':.5})
    def test_tamper(self): self.assertEqual(self.run_search('tamper')['status'],'NOT_VERIFIED')
    def test_overlap(self):
        with self.assertRaises(ValueError): self.run_search(holdout=[1,4,5])
    def test_budget(self): self.assertEqual(len(self.run_search(budget=1)['trials']),1)
    def test_no_promotion(self): self.assertFalse(self.run_search()['promotion_authorized'])
    def test_bounds(self):
        with self.assertRaises(ValueError): self.run_search(initial={'x':2})
