import unittest
from evidence_task_plan import plan_tasks
from test_evidence_report import fps

class TaskPlanTests(unittest.TestCase):
    def test_stable_and_review_only(self):
        rows=[fps(1,True,10),fps(42,False,12)]
        a=plan_tasks(rows)
        self.assertEqual(a,plan_tasks(list(reversed(rows))))
        self.assertEqual(len(a['tasks']),2)
        self.assertFalse(a['write_authorized'])
        self.assertTrue(all(not t['write_authorized'] for t in a['tasks']))
        self.assertEqual(a['tasks'][0]['evidence']['seed'],42)
        self.assertEqual(a['tasks'][0]['repository'],'habich-web/RETRO-FPS-FACTORY')
    def test_revision_changes_identity(self):
        a=fps(1,True,10)
        b=dict(a,revision='b'*40)
        self.assertNotEqual(plan_tasks([a])['tasks'][0]['task_id'],plan_tasks([b])['tasks'][0]['task_id'])
