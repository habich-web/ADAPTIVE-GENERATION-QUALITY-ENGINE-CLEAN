import unittest
from paired_regression import compare

def row(seed, reachable, revision):
    return dict(factory='fps',seed=seed,revision=revision,status='NOT_VERIFIED',promotion_authorized=False,metrics=dict(reachable_count=10,goal_reachable=reachable))

class PairedRegressionTests(unittest.TestCase):
    def test_lost_goal(self):
        result=compare([row(1,True,'a')],[row(1,False,'b')])
        self.assertTrue(result['observed_regression'])
        self.assertFalse(result['promotion_authorized'])
    def test_unmatched(self):
        with self.assertRaises(ValueError):
            compare([row(1,True,'a')],[row(2,True,'b')])
    def test_no_regression_not_promotion(self):
        result=compare([row(1,True,'a')],[row(1,True,'b')])
        self.assertFalse(result['observed_regression'])
        self.assertEqual(result['status'],'NOT_VERIFIED')
    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            compare([row(1,True,'a'),row(1,True,'b')],[row(1,True,'c')])
