import unittest
from platform_strategy_batch import summarize
from platform_transfer_contract import run

class BatchTests(unittest.TestCase):
    def row(self,seed,n):
        return dict(direct=dict(seed=seed,revision='a'*40,attempted=15),candidate_routes=n,unresolved_routes=[[1,2]] if n<15 else [],status='NOT_VERIFIED',promotion_authorized=False)
    def test_summary(self):
        r=summarize([self.row(1,14),self.row(2,15)])
        self.assertEqual((r['levels'],r['attempted'],r['candidate_routes']),(2,30,29))
        self.assertEqual(r['unresolved_levels'][0]['seed'],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): summarize([self.row(1,14),self.row(1,15)])
    def test_bad_seeds(self):
        with self.assertRaises(ValueError): run('.', [1,1])
