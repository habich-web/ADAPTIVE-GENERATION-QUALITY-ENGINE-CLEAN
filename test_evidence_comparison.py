import unittest
from evidence_comparison import compare_reports

def report(completed=True, policy='route-sentinel-v3'):
    return {'validation':'PASS','expected_coverage_checked':True,'cases':{
        'stage':{'identity':{'seed':42},'profile':'precision','policy':policy,
                 'completed':completed,'frames':100,'deaths':0}}}

class EvidenceComparisonTests(unittest.TestCase):
    def test_validation_must_be_exact_pass_for_both_reports(self):
        for value in (None, False, 'pass', 'WARN', 1):
            for position in ('before', 'after'):
                before, after = report(), report()
                (before if position == 'before' else after)['validation'] = value
                with self.subTest(value=value, position=position):
                    with self.assertRaisesRegex(ValueError, 'validated explicit coverage required'):
                        compare_reports(before, after)

    def test_coverage_must_be_literal_true_for_both_reports(self):
        for value in (None, False, 1, 'true', [], {}):
            for position in ('before', 'after'):
                before, after = report(), report()
                (before if position == 'before' else after)['expected_coverage_checked'] = value
                with self.subTest(value=value, position=position):
                    with self.assertRaisesRegex(ValueError, 'validated explicit coverage required'):
                        compare_reports(before, after)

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

    def test_summary_aggregates_matched_stages(self):
        before,after=report(),report(False)
        before['cases']['second']=dict(before['cases']['stage'], completed=False)
        after['cases']['second']=dict(after['cases']['stage'], completed=True, frames=120, deaths=2)
        result=compare_reports(before,after)
        self.assertEqual(result['summary'], {'stages':2,'completed_before':1,
            'completed_after':1,'frames_delta':20,'deaths_delta':2})
        self.assertEqual(result['regressions'],['stage'])
        self.assertEqual(result['improvements'],['second'])
        self.assertFalse(result['promotion_authorized'])

    def test_missing_stage_configuration(self):
        for key in ('identity','profile','policy'):
            for missing in (True,False):
                other=report()
                if missing:
                    del other['cases']['stage'][key]
                else:
                    other['cases']['stage'][key]=None
                with self.assertRaisesRegex(ValueError,'missing stage configuration'):
                    compare_reports(report(),other)

    def test_metric_trends_preserve_direction(self):
        before,after=report(),report()
        after['cases']['stage']['frames']=before['cases']['stage']['frames']+5
        after['cases']['stage']['deaths']=before['cases']['stage']['deaths']+1
        result=compare_reports(before,after)
        for metric in ('frames_delta','deaths_delta'):
            self.assertEqual(result['metric_trends'][metric],{'increased':['stage'],'decreased':[]})
        self.assertFalse(result['promotion_authorized'])

    def test_offsetting_trends_and_unchanged_stage(self):
        before,after=report(),report()
        for name in ('stage','second','unchanged'):
            before['cases'][name]=dict(before['cases']['stage'],frames=100,deaths=2)
            after['cases'][name]=dict(before['cases'][name])
        after['cases']['stage'].update(frames=110,deaths=3)
        after['cases']['second'].update(frames=90,deaths=1)
        result=compare_reports(before,after)
        for metric in ('frames_delta','deaths_delta'):
            self.assertEqual(result['summary'][metric],0)
            self.assertEqual(result['metric_trends'][metric],
                             {'increased':['stage'],'decreased':['second']})
        self.assertFalse(result['promotion_authorized'])

    def test_completed_cohort_excludes_failed_attempts(self):
        before,after=report(),report(False)
        after['cases']['stage']['frames']=10
        before['cases']['second']=dict(before['cases']['stage'])
        after['cases']['second']=dict(before['cases']['second'],frames=105,deaths=1)
        result=compare_reports(before,after)
        self.assertEqual(result['completed_cohort'],{'stages':['second'], 'comparable':True,
                         'frames_delta':5,'deaths_delta':1})
        self.assertFalse(result['promotion_authorized'])

    def test_empty_completed_cohort_is_not_reported_as_zero_change(self):
        before,after=report(False),report(False)
        result=compare_reports(before,after)
        self.assertEqual(result['completed_cohort'],{'stages':[], 'comparable':False,
                         'frames_delta':None,'deaths_delta':None})
        self.assertFalse(result['promotion_authorized'])

    def test_malformed_case_containers_fail_with_value_error(self):
        for malformed in (None, [], 'stage', 42):
            for position in ('before','after'):
                before,after=report(),report()
                (before if position=='before' else after)['cases']=malformed
                with self.subTest(value=malformed,position=position):
                    with self.assertRaisesRegex(ValueError,'stage cases must be mappings'):
                        compare_reports(before,after)

    def test_malformed_stage_entry_fails_with_value_error(self):
        for position in ('before','after'):
            before,after=report(),report()
            (before if position=='before' else after)['cases']['stage']=None
            with self.subTest(position=position):
                with self.assertRaisesRegex(ValueError,'stage entries must be mappings'):
                    compare_reports(before,after)

    def test_non_mapping_reports_fail_with_value_error(self):
        for malformed in (None, [], 'report', 7):
            for position in ('before','after'):
                before,after=report(),report()
                if position=='before': before=malformed
                else: after=malformed
                with self.subTest(value=malformed,position=position):
                    with self.assertRaisesRegex(ValueError,'reports must be mappings'):
                        compare_reports(before,after)
