import unittest
from unified import UnifiedQuality, WEIGHTS
from diversity import DiversityArchive
from learning import LearningEngine

def fixture(locked=False):
    return {'level':{'rooms':[dict(id='a',geometry_valid=True,triangles=10,theme='a',challenge=.2,reward=.3),dict(id='b',geometry_valid=True,triangles=10,theme='b',challenge=.4,reward=.3)],'connections':[('a','b','key')] if locked else [('a','b')],'start':'a','goal':'b'},'image':dict(width=2,height=1,pixels=[(0,0,0),(255,255,255)]),'descriptor':{'x':.5}}
class UnifiedTests(unittest.TestCase):
    def setUp(self):
        self.archive=DiversityArchive('fps',['x']); self.q=UnifiedQuality('fps',self.archive)
    def test_valid(self): self.assertTrue(self.q.evaluate(fixture())['playable'])
    def test_locked(self): self.assertFalse(self.q.evaluate(fixture(True))['playable'])
    def test_frozen(self):
        self.archive.admit({'x':.5},playable=True,quality=1)
        self.assertEqual(self.q.evaluate(fixture())['novelty'],1)
    def test_bad_manifest(self): self.assertFalse(self.q.adapter(lambda p,s:{})({},1)['playable'])
    def test_optimizer(self):
        e=LearningEngine({'x':(0,1)},WEIGHTS,['playable'],profile='fps')
        r=e.optimize(self.q.adapter(lambda p,s:fixture()),[1],[2],[3],rounds=2,population=4)
        self.assertTrue(r['accepted'])
    def test_platform(self):
        m=fixture(); m['level']={'platforms':[dict(id='a',left=0,right=2,y=0,challenge=.2,reward=.3),dict(id='b',left=3,right=5,y=0,challenge=.4,reward=.3)],'gravity':10,'jump_speed':10,'horizontal_speed':5,'start':'a','goal':'b'}
        self.assertTrue(UnifiedQuality('platform',DiversityArchive('platform',['x'])).evaluate(m)['playable'])
    def test_mismatch(self):
        with self.assertRaises(ValueError): UnifiedQuality('platform',self.archive)
