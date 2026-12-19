import unittest
from jump_candidates import landing_candidates

class JumpCandidateTests(unittest.TestCase):
    def target(self):
        return dict(left=3,right=5,y=0,moving=False)
    def test_static(self):
        r=landing_candidates(0,0,1,3,1,self.target())
        self.assertEqual(r['step'],5)
        self.assertFalse(r['promotion_authorized'])
    def test_far(self):
        self.assertIsNone(landing_candidates(0,0,1,3,1,dict(left=100,right=105,y=0,moving=False)))
    def test_moving(self):
        t=dict(left=3,right=5,y=0,moving=True,origin_left=3,range=1,phase=0,speed=.1)
        self.assertEqual(landing_candidates(0,0,1,3,1,t)['status'],'CANDIDATE_ONLY')
    def test_invalid(self):
        with self.assertRaises(ValueError): landing_candidates(0,0,0,3,1,self.target())
