import unittest
from evidence_comparison import compare_reports

def report(completed=True, policy='route-sentinel-v3'):
    return {'validation':'PASS','expected_coverage_checked':True,'cases':{
        'stage':{'identity':{'seed':42},'profile':'precision','policy':policy,
                 'completed':completed,'frames':100,'deaths':0}}}

class EvidenceComparisonTests(unittest.TestCase):
    def test_regression(self):
        result=compare_reports(report(),report(False))
        self.assertEqual(result['regressions'],['stage'])
        self.assertFalse(result['promotion_authorized'])
    def test_improvement(self):
        self.assertEqual(compare_reports(report(False),report())['improvements'],['stage'])
    def test_policy_mismatch(self):
        with self.assertRaises(ValueError):
            compare_reports(report(),report(policy='route-sentinel-v4'))
    def test_missing_coverage(self):
        other=report()
        other['expected_coverage_checked']=False
        with self.assertRaises(ValueError):
            compare_reports(report(),other)
    def test_missing_stage(self):
        other=report()
        other['cases']={}
        with self.assertRaises(ValueError):
            compare_reports(report(),other)

    def test_invalid_metrics(self):
        for key, value in (('completed', 'false'), ('completed', 1),
                           ('frames', -1), ('frames', True),
                           ('deaths', 1.5), ('deaths', None)):
            with self.subTest(key=key, value=value):
                other=report()
                other['cases']['stage'][key]=value
                with self.assertRaises(ValueError):
                    compare_reports(report(),other)
