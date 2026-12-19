import unittest
from platform_strategy_ingest import assess_strategies

def sample():
    return dict(schema=1,factory='platform',revision='a'*40,seed=1,profile='precision',method='simulatePlatformTransfer',status='NOT_VERIFIED',promotion_authorized=False,routeMethod='bounded independent simulated transfers',
        attempts=[dict(**{'from':0,'to':1},landed=False,frames=30,reason='Landed on another surface',landingSurface=dict(kind='sky',index=2))],
        routes=[dict(**{'from':0,'to':1},via=[2],reached=False,frames=60,reason='Landed on another surface')],
        trials=[dict(**{'from':0,'to':1},via=[2],reached=d in (4,8),frames=60,dashFrames=d) for d in (0,4,8,12)])

class StrategyTests(unittest.TestCase):
    def test_count_unique(self):
        r=assess_strategies(sample())
        self.assertEqual(r['candidate_routes'],1)
        self.assertFalse(r['promotion_authorized'])
    def test_missing(self):
        raw=sample();raw['trials'].pop()
        with self.assertRaises(ValueError): assess_strategies(raw)
    def test_duplicate(self):
        raw=sample();raw['trials'].append(raw['trials'][0])
        with self.assertRaises(ValueError): assess_strategies(raw)
