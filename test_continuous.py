import unittest, sqlite3, tempfile
from contextlib import closing
from types import SimpleNamespace
from continuous import CycleQueue
class TestCycles(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=self.tmp.name+'/cycles.db'; self.db=sqlite3.connect(self.path); self.addCleanup(self.db.close)
        self.q=CycleQueue(SimpleNamespace(db=self.db))
    def test_budget(self):
        self.q.enqueue(1,2); self.q.enqueue(2,3)
        self.assertEqual(self.q.run(lambda x:x,4),2)
        self.assertEqual([r[2] for r in self.q.records()],['completed','pending'])
    def test_resume(self):
        self.q.enqueue(1,1); self.q.run(lambda x:x,1); self.q.enqueue(2,1)
        with closing(sqlite3.connect(self.path)) as db:
            q=CycleQueue(SimpleNamespace(db=db)); self.assertEqual(q.run(lambda x:x,1),1)
            self.assertEqual([r[2] for r in q.records()],['completed','completed'])
    def test_failure(self):
        self.q.enqueue(0,1); self.q.run(lambda x:1/x,1)
        self.assertEqual(self.q.records()[0][2],'failed')
    def test_interruption(self):
        self.q.enqueue(1,1)
        def stop(x): raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt): self.q.run(stop,1)
        self.assertEqual(self.q.recover(),1); self.assertEqual(self.q.run(lambda x:x,1),0)
        self.assertEqual(self.q.records()[0][2],'interrupted')
    def test_invalid(self):
        with self.assertRaises(ValueError): self.q.enqueue({},0)
        with self.assertRaises(ValueError): self.q.run(lambda x:x,-1)
    def test_zero_budget(self):
        self.q.enqueue({},1); self.assertEqual(self.q.run(lambda x:x,0),0)
        self.assertEqual(self.q.records()[0][2],'pending')
