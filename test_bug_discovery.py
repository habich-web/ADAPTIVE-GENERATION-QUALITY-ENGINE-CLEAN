import unittest
from bug_discovery import discover

class DiscoveryTests(unittest.TestCase):
    def run_case(self,status='FAIL',reason='nonzero exit',repeats=3):
        return discover('fps','rev',[1,2,3],lambda f,c,s:dict(factory=f,context=c,pairs=[dict(seed=x,status=status if x==1 else 'PASS',reasons=['issue'],candidate={'reason':reason}) for x in s]),repeats=repeats)
    def test_crash(self):
        r=self.run_case(); self.assertEqual(r['findings'][0]['kind'],'process_failure'); self.assertTrue(r['findings'][0]['reproduced']); self.assertEqual(r['status'],'FAIL')
    def test_timeout(self): self.assertEqual(self.run_case('NOT_VERIFIED','timeout')['status'],'NOT_VERIFIED')
    def test_clean(self): self.assertEqual(self.run_case('PASS')['findings'],[])
    def test_regression(self): self.assertEqual(self.run_case('FAIL','other')['findings'][0]['kind'],'regression')
    def test_stable_id(self): self.assertEqual(self.run_case()['findings'][0]['id'],self.run_case()['findings'][0]['id'])
    def test_no_promotion(self): self.assertFalse(self.run_case()['promotion_authorized'])
    def test_budget(self):
        with self.assertRaises(ValueError): self.run_case(repeats=6)
    def test_identity(self):
        with self.assertRaises(ValueError): discover('fps','rev',[1,2,3],lambda *a:dict(factory='platform',context='rev',pairs=[]))
