import tempfile
import unittest
from pathlib import Path
from github_publication_runner import publish_serialized
from github_publication_preview import live_preview
from test_evidence_report import fps

class PublicationRunnerTests(unittest.TestCase):
    def test_serialized_write(self):
        rows=[fps(1,True,10)]
        fetch=lambda url:[]
        key=live_preview(rows,fetch)['drafts'][0]['task_id']
        with tempfile.TemporaryDirectory() as d:
            result=publish_serialized(rows,[key],'test-token',d,fetch,lambda req:{'number':42})
            self.assertEqual(result['published'][0]['receipt']['number'],42)
            self.assertFalse((Path(d)/'agqe-issue-publication.lock').exists())
    def test_locked(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'agqe-issue-publication.lock').mkdir()
            with self.assertRaises(FileExistsError):
                publish_serialized([],[],'test-token',d,lambda url:self.fail('unexpected read'))
    def test_release_on_failure(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                publish_serialized([],[],'',d)
            self.assertFalse((Path(d)/'agqe-issue-publication.lock').exists())
