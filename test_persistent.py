import unittest,tempfile
from pathlib import Path
from agqe import Engine
from persistent import PersistentExperiment
class PersistentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'journal.db'
        self.e=self.open()
    def open(self,revision='1'):
        return PersistentExperiment(Engine({'x':(0,1)},{'a':1,'b':1},['playable']),self.path,profile='fps',revision=revision)
    def tearDown(self): self.e.close(); self.tmp.cleanup()
    def adapter(self,p,s): return {'playable':True,'a':p['x'],'b':p['x']}
    def test_persist(self):
        self.assertTrue(self.e.compare(self.adapter,{'x':.2},{'x':.8},[1,2,3]).accepted)
        self.e.close(); self.e=self.open(); self.assertEqual(len(self.e.reports()),1)
        with self.assertRaises(ValueError): self.e.compare(self.adapter,{'x':.2},{'x':.8},[3,4,5])
    def test_category(self):
        d=self.e.compare(lambda p,s:{'playable':True,'a':p['x'],'b':.8-.2*p['x']},{'x':.2},{'x':.8},[1,2,3]); self.assertEqual(d.reason,'category_regression')
    def test_revision(self):
        with self.assertRaises(ValueError): self.open('2')
    def test_run(self):
        self.assertTrue(self.e.run(self.adapter,{'x':.1},[1,2],[3,4],[5,6,7])[0].accepted)
        self.assertEqual(len(self.e.reports()),1)
    def test_failure_consumes_seeds(self):
        def fail(p,s): raise RuntimeError('crash')
        with self.assertRaises(RuntimeError): self.e.compare(fail,{'x':.2},{'x':.8},[1,2,3])
        self.e.close(); self.e=self.open()
        with self.assertRaises(ValueError): self.e.compare(self.adapter,{'x':.2},{'x':.8},[1,2,3])
