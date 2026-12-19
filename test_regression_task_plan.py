import unittest
from regression_task_plan import plan_regressions
from test_paired_regression import row

class RegressionTaskTests(unittest.TestCase):
    def test_lost_goal(self):
        a,b=[row(1,True,'a')],[row(1,False,'b')]
        result=plan_regressions(a,b)
        task=result['tasks'][0]
        self.assertEqual(task['evidence']['seed'],1)
        self.assertEqual(task['evidence']['baseline_revision'],'a')
        self.assertEqual(task['priority'],'high')
        self.assertFalse(task['write_authorized'])
        self.assertEqual(result,plan_regressions(a,b))
    def test_no_regression(self):
        self.assertEqual(plan_regressions([row(1,True,'a')],[row(1,True,'b')])['tasks'],[])
    def test_mismatched_seeds(self):
        with self.assertRaises(ValueError):
            plan_regressions([row(1,True,'a')],[row(2,False,'b')])
