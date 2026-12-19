import unittest,tempfile
from fps_export import convert,export,FEATURES
from adapters import ManifestAdapter
from unified import UnifiedQuality
from diversity import DiversityArchive

def fixture():
    return dict(sectors=[dict(id=i,triangles=20,challenge=.3,reward=.4,keys=[],theme=i,geometry_valid=True) for i in ('a','b')],portals=[{'from':'a','to':'b','key':None,'bidirectional':True}],start='a',goal='b',image=dict(width=2,height=1,pixels=[[0,0,0],[255,255,255]]))
class ExportTests(unittest.TestCase):
    def evaluate(self,r):
        with tempfile.TemporaryDirectory() as d:
            export(r,d,'abc',{'x':1},42)
            return ManifestAdapter(UnifiedQuality('fps',DiversityArchive('fps',FEATURES)),d,'abc')({'x':1},42)
    def test_roundtrip(self): self.assertTrue(self.evaluate(fixture())['playable'])
    def test_locked(self):
        r=fixture(); r['portals'][0]['key']='red'; self.assertFalse(self.evaluate(r)['playable'])
        r['sectors'][0]['keys']=['red']; self.assertTrue(self.evaluate(r)['playable'])
    def test_geometry(self):
        r=fixture(); r['sectors'][0]['geometry_valid']=False; self.assertFalse(self.evaluate(r)['playable'])
    def test_one_way(self):
        r=fixture(); r['portals'][0]['bidirectional']=False
        with self.assertRaises(ValueError): convert(r)
    def test_duplicate(self):
        r=fixture(); r['portals']*=2
        with self.assertRaises(ValueError): convert(r)
    def test_missing_geometry(self):
        r=fixture(); del r['sectors'][0]['geometry_valid']
        with self.assertRaises(KeyError): convert(r)
    def test_descriptor(self): self.assertEqual(set(convert(fixture())['descriptor']),set(FEATURES))
