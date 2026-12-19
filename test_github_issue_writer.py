import unittest
import json
from github_issue_writer import issue_writer

class IssueWriterTests(unittest.TestCase):
    def test_request(self):
        def transport(req):
            self.assertEqual(req.get_method(),'POST')
            self.assertEqual(json.loads(req.data),{'title':'title','body':'body'})
            self.assertTrue(req.full_url.endswith('/RETRO-FPS-FACTORY/issues'))
            return {'number':123}
        self.assertEqual(issue_writer('test-token',transport)('habich-web/RETRO-FPS-FACTORY','title','body')['number'],123)
    def test_disallowed_repository(self):
        with self.assertRaises(ValueError):
            issue_writer('test-token',lambda req:self.fail('unexpected request'))('other/repo','title','body')
    def test_unconfirmed(self):
        with self.assertRaises(ValueError):
            issue_writer('test-token',lambda req:{})('habich-web/RETRO-FPS-FACTORY','title','body')
