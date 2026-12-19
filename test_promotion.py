import unittest,tempfile
from pathlib import Path
from agqe import Engine
from persistent import PersistentExperiment
from promotion import ParameterHistory

class PromotionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.open()
    def open(self):
        self.e=PersistentExperiment(Engine({'x':(0,1)},{'a':1},['playable']),self.path,profile='fps',revision='1'); self.h=ParameterHistory(self.e,{'x':.2})
    def tearDown(self): self.e.close(); self.tmp.cleanup()
    def report(self,a=.2,b=.8):
        return self.e.compare(lambda p,s:{'playable':True,'a':p['x']},{'x':a},{'x':b},[1,2,3])
    def test_promote(self):
        self.assertTrue(self.report().accepted); self.assertEqual(self.h.promote(1,expected_version=1),(2,{'x':.8}))
    def test_rejected(self):
        self.assertFalse(self.report(b=.1).accepted)
        with self.assertRaises(ValueError): self.h.promote(1,expected_version=1)
        self.assertEqual(self.h.current(),(1,{'x':.2}))
    def test_stale(self):
        self.report()
        with self.assertRaises(ValueError): self.h.promote(1,expected_version=2)
    def test_wrong_baseline(self):
        self.report(a=.1)
        with self.assertRaises(ValueError): self.h.promote(1,expected_version=1)
    def test_rollback(self):
        self.report(); self.h.promote(1,expected_version=1)
        self.assertEqual(self.h.rollback(1,expected_version=2),(3,{'x':.2}))
        with self.assertRaises(ValueError): self.h.promote(1,expected_version=3)
    def test_restart(self):
        self.report(); self.h.promote(1,expected_version=1); self.e.close(); self.open()
        self.assertEqual(self.h.current(),(2,{'x':.8}))
    def test_unknown(self):
        with self.assertRaises(ValueError): self.h.promote(99,expected_version=1)
    def test_initial_mismatch(self):
        with self.assertRaises(ValueError): ParameterHistory(self.e,{'x':.4})
