import unittest
from github_publication_gate import publish_approved
from github_publication_preview import live_preview
from test_evidence_report import fps

class PublicationGateTests(unittest.TestCase):
    def test_exact_approval(self):
        rows=[fps(1,False,10)]
        fetch=lambda url:[]
        drafts=live_preview(rows,fetch)['drafts']
        calls=[]
        result=publish_approved(rows,[drafts[0]['task_id']],fetch,lambda *args:calls.append(args) or 123)
        self.assertEqual(len(calls),1)
        self.assertEqual(result['published'][0]['receipt'],123)
        self.assertFalse(result['promotion_authorized'])
    def test_unknown_approval_no_write(self):
        with self.assertRaises(ValueError):
            publish_approved([fps(1,True,10)],['unknown'],lambda url:[],lambda *args:self.fail('unexpected write'))
    def test_empty_approval(self):
        self.assertEqual(publish_approved([fps(1,True,10)],[],lambda url:[],lambda *args:self.fail('unexpected write'))['published'],[])
