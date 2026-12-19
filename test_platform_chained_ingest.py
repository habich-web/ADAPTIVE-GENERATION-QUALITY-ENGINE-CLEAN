import unittest
from platform_chained_ingest import assess_chained

def fixture():
    return dict(schema=1,factory='platform',method='simulatePlatformTransfer',status='NOT_VERIFIED',promotion_authorized=False,seed=1,profile='precision',revision='a'*40,attempts=[dict(**{'from':0,'to':1},landed=True,frames=30,reason='Landed on target')],routeMethod='bounded chained horizontal state search',completed=True,steps=[dict(**{'from':0,'to':1},frames=40,landingState=dict(x=100,y=200,vx=2,vy=0,frame=40),options=dict(maxFrames=300,approachFrames=300,skyHops=4,landingAim='near',dashFrames=0,startOffset=0))])
class ChainedTests(unittest.TestCase):
    def test_valid(self):
        r=assess_chained(fixture())
        self.assertEqual(r['chained_frames'],40)
        self.assertFalse(r['promotion_authorized'])
    def test_clock(self):
        r=fixture();r['steps'][0]['landingState']['frame']=39
        with self.assertRaises(ValueError): assess_chained(r)
    def test_false_completion(self):
        r=fixture();r['steps']=[]
        with self.assertRaises(ValueError): assess_chained(r)
    def test_partial(self):
        r=fixture();r['steps']=[];r['completed']=False
        self.assertEqual(assess_chained(r)['chained_steps'],0)
