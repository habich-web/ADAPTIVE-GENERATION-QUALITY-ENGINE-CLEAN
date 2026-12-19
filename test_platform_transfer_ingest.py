import unittest
from platform_transfer_ingest import assess_transfers

def fixture():
    return dict(schema=1,factory='platform',revision='a'*40,seed=1,profile='test',
                method='simulatePlatformTransfer',status='NOT_VERIFIED',promotion_authorized=False,
                attempts=[{'from':0,'to':1,'landed':True,'frames':30,'reason':'Landed on target'},
                          {'from':1,'to':2,'landed':False,'frames':50,'reason':'Transfer timed out'}])
class TransferIngestTests(unittest.TestCase):
    def test_summary(self):
        r=assess_transfers(fixture())
        self.assertEqual((r['attempted'],r['landed'],r['total_frames']),(2,1,80))
        self.assertEqual(r['failed'][0]['to'],2)
        self.assertFalse(r['promotion_authorized'])
    def test_invalid(self):
        for key,value in [('from',4),('frames',0),('landed',False)]:
            raw=fixture()
            raw['attempts'][0][key]=value
            with self.assertRaises(ValueError): assess_transfers(raw)
