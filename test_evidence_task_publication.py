import unittest
from evidence_task_publication import preview_publication
from evidence_task_plan import REPOSITORIES
from test_evidence_report import fps

class PublicationPreviewTests(unittest.TestCase):
    def test_deduplication(self):
        inventory={r:[] for r in REPOSITORIES.values()}
        rows=[fps(1,False,10)]
        first=preview_publication(rows,inventory)
        self.assertEqual(len(first['drafts']),2)
        self.assertFalse(first['write_authorized'])
        for d in first['drafts']: inventory[d['repository']].append(d['body'])
        self.assertEqual(preview_publication(rows,inventory)['drafts'],[])
    def test_missing_inventory(self):
        with self.assertRaises(ValueError): preview_publication([fps(1,True,10)],{})
