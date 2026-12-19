import unittest,tempfile
from platform_export import convert,export,FEATURES
from adapters import ManifestAdapter
from unified import UnifiedQuality
from diversity import DiversityArchive

def fixture():
    return dict(platforms=[dict(id=i,left=x,right=x+2,y=0,challenge=.3,reward=.4,moving=False) for i,x in [('a',0),('b',4)]],obstacles=[],start='a',goal='b',gravity=10,jump_speed=10,horizontal_speed=5,image=dict(width=2,height=1,pixels=[[0,0,0],[255,255,255]]))
class PlatformExportTests(unittest.TestCase):
    def evaluate(self,r):
        with tempfile.TemporaryDirectory() as d:
            export(r,d,'abc',{'x':1},42)
            return ManifestAdapter(UnifiedQuality('platform',DiversityArchive('platform',FEATURES)),d,'abc')({'x':1},42)
    def test_roundtrip(self): self.assertTrue(self.evaluate(fixture())['playable'])
    def test_gap(self):
        r=fixture(); r['platforms'][1].update(left=100,right=102); self.assertFalse(self.evaluate(r)['playable'])
    def test_obstacle(self):
        r=fixture(); r['obstacles']=[dict(left=2,right=3,bottom=-1,top=100)]; self.assertFalse(self.evaluate(r)['playable'])
    def test_moving(self):
        r=fixture(); r['platforms'][0]['moving']=True
        with self.assertRaises(ValueError): convert(r)
    def test_duplicate(self):
        r=fixture(); r['platforms'].append(r['platforms'][0])
        with self.assertRaises(ValueError): convert(r)
    def test_physics(self):
        r=fixture(); r['gravity']=0
        with self.assertRaises(ValueError): convert(r)
    def test_descriptor(self): self.assertEqual(set(convert(fixture())['descriptor']),set(FEATURES))
