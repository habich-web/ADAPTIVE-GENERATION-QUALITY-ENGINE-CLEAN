import unittest
from jump_search import search_jump,static_route_candidates

class JumpSearchTests(unittest.TestCase):
    def test_acceleration(self):
        t=dict(left=3,right=5,y=0,moving=False)
        self.assertTrue(search_jump(0,0,1,3,1,t,[],.2,1,1)['clear_candidate'])
        self.assertFalse(search_jump(0,0,1,3,1,t,[],.2,1,.01)['clear_candidate'])
    def test_blocked(self):
        t=dict(left=3,right=5,y=0,moving=False)
        self.assertFalse(search_jump(0,0,1,3,1,t,[dict(left=1,right=2,bottom=-1,top=10)],.2,1,1)['clear_candidate'])
    def test_route(self):
        p=[dict(id=str(i),left=x,right=x+1,y=0,moving=False) for i,x in enumerate((0,4,8))]
        r=static_route_candidates(p,'0','2',1,3,1,[],.2,1,1)
        self.assertEqual(r['candidate_route'],['0','1','2'])
        self.assertFalse(r['promotion_authorized'])
