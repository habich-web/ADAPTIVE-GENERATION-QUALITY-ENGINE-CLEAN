import unittest
from evidence_report import summarize

def fps(seed,reachable,count):
    return dict(factory='fps',revision='a'*40,seed=seed,status='NOT_VERIFIED',promotion_authorized=False,
                metrics=dict(goal_reachable=reachable,reachable_count=count))

class EvidenceReportTests(unittest.TestCase):
    def test_summary(self):
        r=summarize([fps(42,False,382),fps(1,True,414)])
        self.assertFalse(r['promotion_authorized'])
        self.assertEqual(r['reports'][0]['unreachable_seeds'],[42])
        self.assertEqual(r['reports'][0]['reachable_cells_min'],382)
        self.assertEqual(r['reports'][0]['reachable_goals'],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): summarize([fps(1,True,10)]*2)
    def test_platform(self):
        r=dict(factory='platform',revision='b'*40,seed=1,status='NOT_VERIFIED',promotion_authorized=False,
               metrics=dict(static_platform_count=16,moving_platform_count=3))
        self.assertEqual(summarize([r])['reports'][0]['moving_platform_count_max'],3)
