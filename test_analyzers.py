import unittest
from analyzers import fps,platform
class Tests(unittest.TestCase):
 def setUp(self):
  self.f={'rooms':[{'id':'a','geometry_valid':True,'triangles':10,'theme':'stone'},{'id':'b','geometry_valid':True,'triangles':20,'theme':'lava'}],'connections':[('a','b')],'start':'a','goal':'b'}
  self.p={'platforms':[{'id':'a','left':0,'right':2,'y':0},{'id':'b','left':4,'right':6,'y':0}],'start':'a','goal':'b','gravity':10,'jump_speed':5,'horizontal_speed':4}
 def test_fps_valid(self): self.assertTrue(fps(self.f)['playable'])
 def test_fps_disconnected(self):
  self.f['connections']=[]; self.assertFalse(fps(self.f)['playable'])
 def test_fps_geometry(self):
  self.f['rooms'][0]['geometry_valid']=False; self.assertIn('invalid_geometry',fps(self.f)['reasons'])
 def test_fps_budget(self): self.assertAlmostEqual(fps(self.f,15)['performance_proxy'],.5)
 def test_platform_valid(self): self.assertTrue(platform(self.p)['playable'])
 def test_platform_gap(self):
  self.p['platforms'][1].update(left=100,right=102); self.assertFalse(platform(self.p)['playable'])
 def test_platform_height(self):
  self.p['platforms'][1]['y']=10; self.assertFalse(platform(self.p)['playable'])
 def test_invalid_physics(self):
  self.p['gravity']=0
  with self.assertRaises(ValueError): platform(self.p)
