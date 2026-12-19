import unittest
from github_publication_preview import live_preview
from test_evidence_report import fps

class LivePreviewTests(unittest.TestCase):
    def test_existing_marker(self):
        rows=[fps(1,False,10)]
        first=live_preview(rows,lambda url:[])
        self.assertEqual(len(first['drafts']),2)
        def fetch(url):
            return [{'body':d['body']} for d in first['drafts'] if d['repository'] in url]
        self.assertEqual(live_preview(rows,fetch)['drafts'],[])
    def test_failed_inventory(self):
        with self.assertRaises(ValueError): live_preview([fps(1,True,10)],lambda url:{})
