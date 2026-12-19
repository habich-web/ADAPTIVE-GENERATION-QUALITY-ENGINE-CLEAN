import unittest
from github_issue_inventory import read_inventory

class InventoryTests(unittest.TestCase):
    def test_pagination_and_pull_requests(self):
        def fetch(url):
            self.assertIn('state=all',url)
            if url.endswith('page=1'):
                return [{'body':'existing'}]*99+[{'pull_request':{},'body':'ignore'}]
            return [{'body':None}]
        result=read_inventory(fetch)
        self.assertEqual(len(result),2)
        for bodies in result.values():
            self.assertEqual(len(bodies),100)
            self.assertNotIn('ignore',bodies)
    def test_invalid_page(self):
        with self.assertRaises(ValueError): read_inventory(lambda url:{'message':'rate limited'})
