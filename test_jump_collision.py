import unittest
from jump_collision import path_clear

class JumpCollisionTests(unittest.TestCase):
    def setUp(self):
        self.wall=dict(left=4,right=5,bottom=0,top=3)
    def test_tunneling(self):
        self.assertFalse(path_clear([(0,1),(10,1)],[self.wall],.5,1))
    def test_clear(self):
        self.assertTrue(path_clear([(0,4),(10,4)],[self.wall],.5,1))
    def test_head(self):
        self.assertFalse(path_clear([(0,0),(10,0)],[dict(left=4,right=5,bottom=.8,top=2)],.5,1))
    def test_invalid(self):
        with self.assertRaises(ValueError): path_clear([(0,0),(1,1)],[self.wall],0,1)
