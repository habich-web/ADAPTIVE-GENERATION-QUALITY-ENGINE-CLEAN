import unittest
from collision_aware_jump import assess_jump

class CollisionAwareJumpTests(unittest.TestCase):
    def run_jump(self, obstacles):
        return assess_jump(0,0,1,3,1,dict(left=3,right=5,y=0,moving=False),obstacles,.2,1)
    def test_clear(self):
        r=self.run_jump([])
        self.assertTrue(r['clear_candidate'])
        self.assertFalse(r['promotion_authorized'])
        self.assertEqual(r['status'],'NOT_VERIFIED')
    def test_blocked(self):
        self.assertFalse(self.run_jump([dict(left=1,right=2,bottom=-1,top=10)])['clear_candidate'])
    def test_unreachable(self):
        self.assertFalse(assess_jump(0,0,1,3,1,dict(left=30,right=35,y=0,moving=False),[],.2,1)['clear_candidate'])
