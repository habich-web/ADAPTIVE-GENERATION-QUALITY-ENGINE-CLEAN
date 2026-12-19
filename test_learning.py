import unittest,tempfile
from pathlib import Path
from learning import LearningEngine

def adapter(p,s): return {'playable':True,'quality':1-abs(p['x']-.7)}
def engine(profile='fps'): return LearningEngine({'x':(0,1)},{'quality':1},['playable'],profile=profile)
class LearningTests(unittest.TestCase):
    def test_roundtrip(self):
        e=engine(); e.optimize(adapter,[1],[2],[3]);
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive.json'; e.save(p); other=engine(); other.load(p); self.assertEqual(e.history,other.history)
            self.assertTrue(other.optimize(adapter,[4],[5],[6])['accepted'])
    def test_holdout_failure(self):
        r=engine().optimize(lambda p,s:{'playable':s!=3,'quality':1},[1],[2],[3]); self.assertFalse(r['accepted'])
    def test_holdout_only_once(self):
        seen=[]
        def a(p,s): seen.append(s); return adapter(p,s)
        engine().optimize(a,[1],[2],[3]); self.assertEqual(seen.count(3),1)
    def test_overlap(self):
        with self.assertRaises(ValueError): engine().optimize(adapter,[1],[2],[1])
    def test_reuse(self):
        e=engine(); e.optimize(adapter,[1],[2],[3]);
        with self.assertRaises(ValueError): e.optimize(adapter,[4],[5],[3])
    def test_profile(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a'; engine().save(p)
            with self.assertRaises(ValueError): engine('platform').load(p)
    def test_threshold(self):
        self.assertFalse(engine().optimize(lambda p,s:{'playable':True,'quality':.2},[1],[2],[3])['accepted'])
