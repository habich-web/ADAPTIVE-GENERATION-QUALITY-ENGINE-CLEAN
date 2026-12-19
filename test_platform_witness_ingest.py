import unittest
from platform_witness_ingest import assess_witnesses

def sample():
    return dict(schema=1,factory='platform',revision='a'*40,seed=16,profile='precision',method='simulatePlatformTransfer',status='NOT_VERIFIED',promotion_authorized=False,attempts=[{'from':0,'to':1,'landed':False,'frames':32,'reason':'Landed on another surface'}],routeMethod='bounded continuous strategy witnesses',witnesses=[{'from':0,'to':1,'witness':{'skyHops':4,'landingAim':'far','dashFrames':10,'frames':78}}])

class WitnessTests(unittest.TestCase):
    def test_candidate(self):
        r=assess_witnesses(sample())
        self.assertEqual(r['candidate_routes'],1)
        self.assertFalse(r['promotion_authorized'])
    def test_unresolved(self):
        x=sample();x['witnesses'][0]['witness']=None
        self.assertEqual(assess_witnesses(x)['unresolved_routes'],[[0,1]])
    def test_invalid(self):
        for key,value in [('dashFrames',True),('frames',301),('skyHops',5),('landingAim','unknown')]:
            x=sample();x['witnesses'][0]['witness'][key]=value
            with self.assertRaises(ValueError): assess_witnesses(x)

    def test_offset_witness(self):
        x=sample();x['witnesses'][0]['witness']['startOffset']=48
        self.assertEqual(assess_witnesses(x)['candidate_routes'],1)
    def test_invalid_offsets(self):
        for offset in (True,-1,7,97,None):
            x=sample();x['witnesses'][0]['witness']['startOffset']=offset
            with self.assertRaises(ValueError): assess_witnesses(x)
        x=sample();x['witnesses'][0]['witness'].update(startOffset=48,skyHops=0)
        with self.assertRaises(ValueError): assess_witnesses(x)
