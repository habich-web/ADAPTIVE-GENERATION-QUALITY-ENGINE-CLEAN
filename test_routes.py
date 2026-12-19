import unittest
from routes import fps_route, platform_route
class Routes(unittest.TestCase):
    def fps(self):
        return {'rooms':[{'id':'a'},{'id':'b','keys':['red']},{'id':'c'}],'connections':[('a','b'),('a','c','red')],'start':'a','goal':'c'}
    def platform(self):
        return {'platforms':[{'id':'a','left':0,'right':2,'y':0},{'id':'b','left':4,'right':6,'y':0}], 'gravity':10,'jump_speed':5,'horizontal_speed':5,'start':'a','goal':'b'}
    def test_key_backtrack(self): self.assertEqual(fps_route(self.fps())['route'],['a','b','a','c'])
    def test_missing_key(self):
        l=self.fps(); l['rooms'][1]['keys']=[]; self.assertEqual(fps_route(l)['status'],'unreachable')
    def test_budget(self): self.assertEqual(fps_route(self.fps(),1)['status'],'budget_exhausted')
    def test_jump(self): self.assertEqual(platform_route(self.platform())['route'],['a','b'])
    def test_obstacle(self):
        l=self.platform(); l['obstacles']=[{'left':2.9,'right':3.1,'bottom':0,'top':3}]; self.assertEqual(platform_route(l)['status'],'no_witness')
    def test_far(self):
        l=self.platform(); l['platforms'][1].update(left=20,right=22); self.assertEqual(platform_route(l)['status'],'no_witness')
    def test_invalid(self):
        l=self.platform(); l['gravity']=0
        with self.assertRaises(ValueError): platform_route(l)
