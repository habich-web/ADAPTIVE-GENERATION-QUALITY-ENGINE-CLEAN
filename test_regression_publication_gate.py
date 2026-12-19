import unittest
from regression_publication_gate import publish_regressions
from regression_publication_preview import preview_regressions
from test_paired_regression import row

class RegressionGateTests(unittest.TestCase):
    def test_approved(self):
        a,b=[row(1,True,'a')],[row(1,False,'b')]
        fetch=lambda url:[]
        key=preview_regressions(a,b,fetch)['drafts'][0]['task_id']
        calls=[]
        result=publish_regressions(a,b,[key],fetch,lambda *args:calls.append(args) or {'number':1})
        self.assertEqual(len(calls),1)
        self.assertEqual(result['published'][0]['task_id'],key)
    def test_unknown(self):
        with self.assertRaises(ValueError):
            publish_regressions([row(1,True,'a')],[row(1,False,'b')],['unknown'],lambda url:[],lambda *args:self.fail('unexpected write'))
