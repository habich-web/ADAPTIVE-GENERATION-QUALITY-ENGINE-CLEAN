import unittest
import math
from moving_motion import motion_bounds,position_at

class MovingMotionTests(unittest.TestCase):
    def fixture(self):
        return dict(moving=True,origin_left=100,range=20,phase=0,speed=math.pi/2,left=100,right=110,y=5)
    def test_bounds(self):
        self.assertEqual(motion_bounds(self.fixture()),dict(left=80,right=130,y=5))
    def test_positions(self):
        for i,x in enumerate((100,120,100,80,100)):
            self.assertAlmostEqual(position_at(self.fixture(),i),x)
    def test_inconsistent(self):
        p=self.fixture();p['left']=99
        with self.assertRaises(ValueError): motion_bounds(p)
    def test_invalid(self):
        p=self.fixture();p['range']=-1
        with self.assertRaises(ValueError): motion_bounds(p)
        with self.assertRaises(ValueError): position_at(self.fixture(),-1)
