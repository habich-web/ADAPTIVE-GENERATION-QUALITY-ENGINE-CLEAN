import unittest
from partial_evidence import assess_partial

class PartialEvidenceTests(unittest.TestCase):
    def fixture(self):
        return dict(schema=1,factory='fps',seed=1,revision='a'*40,status='NOT_VERIFIED',promotion_authorized=False,topology=dict(cells=[[1,1],[2,1]],edges=[[[1,1],[2,1]]],start=[1,1],goal=[2,1],reachable_count=2,goal_reachable=True))
    def test_valid(self):
        self.assertEqual(assess_partial(self.fixture())['status'],'NOT_VERIFIED')
    def test_false_claim(self):
        r=self.fixture(); r['topology']['reachable_count']=3
        with self.assertRaises(ValueError): assess_partial(r)
    def test_promotion(self):
        r=self.fixture(); r['promotion_authorized']=True
        with self.assertRaises(ValueError): assess_partial(r)
    def test_platform(self):
        r=self.fixture(); r.update(factory='platform',moving_platform_count=2,geometry=dict(platforms=[dict(id=i,left=x,right=x+2,y=0,moving=False) for i,x in [('a',0),('b',4)]],start='a',goal='b',gravity=1,jump_speed=2,horizontal_speed=3))
        self.assertEqual(assess_partial(r)['metrics']['moving_platform_count'],2)
        r['geometry']['gravity']=0
        with self.assertRaises(ValueError): assess_partial(r)
