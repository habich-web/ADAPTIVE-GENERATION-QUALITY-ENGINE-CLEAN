import unittest
from unittest.mock import patch
from endurance import endurance

class EnduranceTests(unittest.TestCase):
    def run_it(self, **kw): return endurance('.', 'fps', range(3), 'test', **kw)
    @patch('endurance.evaluate', return_value={'status':'PASS'})
    def test_repeat(self, mock):
        r=self.run_it(repeats=5); self.assertEqual(r['status'],'PASS'); self.assertEqual(mock.call_count,5); self.assertFalse(r['promotion_authorized'])
    @patch('endurance.evaluate', side_effect=[{'status':'PASS','x':1},{'status':'PASS','x':2}])
    def test_drift(self,mock): self.assertEqual(self.run_it()['status'],'FAIL')
    @patch('endurance.evaluate', return_value={'status':'FAIL'})
    def test_regression(self,mock): self.assertEqual(self.run_it()['status'],'FAIL')
    @patch('endurance.evaluate', side_effect=OSError())
    def test_error(self,mock): self.assertEqual(self.run_it()['status'],'NOT_VERIFIED')
    @patch('endurance.evaluate', return_value={'status':'PASS'})
    def test_memory(self,mock): self.assertEqual(self.run_it(memory_bytes=1)['status'],'NOT_VERIFIED')
    def test_invalid(self):
        with self.assertRaises(ValueError): self.run_it(repeats=1)
    @patch('endurance.evaluate', return_value={'status':'PASS'})
    def test_time(self,mock): self.assertEqual(self.run_it(seconds=1e-12)['status'],'NOT_VERIFIED')
