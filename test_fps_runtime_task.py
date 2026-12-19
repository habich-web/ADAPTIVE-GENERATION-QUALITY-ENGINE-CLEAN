import unittest
from test_fps_runtime_comparison import sample,CTX
from fps_runtime_task import plan_fps_runtime

class RuntimeTaskTests(unittest.TestCase):
    def plan(self,frames):
        return plan_fps_runtime(sample(),sample(frames),CTX,CTX,'a'*40,'b'*40)
    def test_drop_task(self):
        a=self.plan(1620)
        self.assertEqual(len(a['tasks']),1)
        self.assertEqual(a['tasks'][0]['task_id'],self.plan(1620)['tasks'][0]['task_id'])
        self.assertFalse(a['tasks'][0]['write_authorized'])
        self.assertFalse(a['promotion_authorized'])
    def test_no_drop(self):
        self.assertEqual(self.plan(1800)['tasks'],[])
    def test_same_revision(self):
        with self.assertRaises(ValueError):
            plan_fps_runtime(sample(),sample(),CTX,CTX,'a'*40,'a'*40)
