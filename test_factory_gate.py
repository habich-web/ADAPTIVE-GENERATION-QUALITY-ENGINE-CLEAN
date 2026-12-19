import unittest
from unittest.mock import patch
from factory_gate import assess

class GateTests(unittest.TestCase):
    def setUp(self):
        self.config = {f:dict(root=f,seeds=[1,2,3],context='test') for f in ('fps','platform')}
    @patch('factory_gate.endurance')
    def test_pass(self, run):
        run.return_value = {'status':'PASS'}
        result=assess(self.config)
        self.assertEqual(result['status'],'PASS')
        self.assertFalse(result['promotion_authorized'])
        self.assertEqual(run.call_count,2)
    @patch('factory_gate.endurance')
    def test_fail(self, run):
        run.side_effect=[{'status':'NOT_VERIFIED'},{'status':'FAIL'}]
        self.assertEqual(assess(self.config)['status'],'FAIL')
    @patch('factory_gate.endurance')
    def test_exception(self, run):
        run.side_effect=[RuntimeError(),{'status':'PASS'}]
        self.assertEqual(assess(self.config)['status'],'NOT_VERIFIED')
    def test_missing(self):
        with self.assertRaises(ValueError): assess({'fps':{}})
    @patch('factory_gate.endurance')
    def test_unknown(self, run):
        run.return_value={'status':'UNKNOWN'}
        self.assertEqual(assess(self.config)['status'],'NOT_VERIFIED')
    def test_missing_evidence(self):
        self.assertEqual(assess(self.config)['status'],'NOT_VERIFIED')
