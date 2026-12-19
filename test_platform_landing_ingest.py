import unittest
from platform_transfer_ingest import assess_transfers

def evidence(surface):
    return dict(schema=1,factory='platform',method='simulatePlatformTransfer',status='NOT_VERIFIED',promotion_authorized=False,seed=1,profile='precision',revision='a'*40,attempts=[dict(landed=False,frames=30,reason='Landed on another surface',landingSurface=surface,**{'from':0,'to':1})])

class LandingIngestTests(unittest.TestCase):
    def test_interception(self):
        for kind in ('static','moving','sky'):
            surface=dict(kind=kind,index=2)
            self.assertEqual(assess_transfers(evidence(surface))['failed'][0]['landingSurface'],surface)
    def test_invalid(self):
        for surface in (None,dict(kind='target'),dict(kind='moving',index=-1),dict(kind='static',index=True),dict(kind='sky',index=-1)):
            with self.assertRaises(ValueError): assess_transfers(evidence(surface))
    def test_legacy(self):
        raw=evidence(None)
        del raw['attempts'][0]['landingSurface']
        self.assertEqual(assess_transfers(raw)['landed'],0)
