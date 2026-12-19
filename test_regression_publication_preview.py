import unittest
from regression_publication_preview import preview_regressions
from test_paired_regression import row

class RegressionPublicationTests(unittest.TestCase):
    def test_draft_and_duplicate(self):
        a,b=[row(1,True,'a')],[row(1,False,'b')]
        result=preview_regressions(a,b,lambda url:[])
        draft=result['drafts'][0]
        self.assertIn('Baseline revision: a',draft['body'])
        self.assertIn('seed 1',draft['title'])
        self.assertFalse(result['write_authorized'])
        self.assertEqual(preview_regressions(a,b,lambda url:[{'body':draft['body']}])['drafts'],[])
    def test_no_regression(self):
        self.assertEqual(preview_regressions([row(1,True,'a')],[row(1,True,'b')],lambda url:[])['drafts'],[])
