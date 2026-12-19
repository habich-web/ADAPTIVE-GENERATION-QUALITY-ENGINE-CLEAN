import unittest
from evidence_advice import recommend
from test_evidence_report import fps

class EvidenceAdviceTests(unittest.TestCase):
    def test_unreachable_seed(self):
        r=recommend([fps(1,True,10),fps(42,False,12)])
        self.assertEqual(r['advice'][0]['seed'],42)
        self.assertEqual(r['advice'][0]['code'],'GRID_EXIT_UNREACHABLE')
        self.assertFalse(r['promotion_authorized'])
    def test_reachable_not_certified(self):
        r=recommend([fps(1,True,10)])
        self.assertEqual([a['code'] for a in r['advice']],['FPS_RUNTIME_EVIDENCE_MISSING'])
    def test_platform(self):
        r=dict(factory='platform',revision='b'*40,seed=1,status='NOT_VERIFIED',promotion_authorized=False,
               metrics=dict(static_platform_count=16,moving_platform_count=3))
        self.assertEqual(recommend([r])['advice'][0]['code'],'PLATFORM_RUNTIME_EVIDENCE_MISSING')
