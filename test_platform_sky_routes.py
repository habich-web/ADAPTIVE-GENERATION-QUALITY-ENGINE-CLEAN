import unittest
from test_platform_landing_ingest import evidence
from platform_sky_routes import assess_sky_routes

def sample():
    raw=evidence(dict(kind='sky',index=2))
    raw.update(routeMethod='two independent simulated transfers',recoveries=[dict(viaSky=2,frames=60,reached=True,reason='Landed on target',**{'from':0,'to':1})])
    return raw

class SkyRouteTests(unittest.TestCase):
    def test_candidate(self):
        r=assess_sky_routes(sample())
        self.assertEqual(r['candidate_routes'],1)
        self.assertEqual(r['direct']['landed'],0)
        self.assertFalse(r['promotion_authorized'])
    def test_wrong_ledge(self):
        raw=sample()
        raw['recoveries'][0]['viaSky']=3
        with self.assertRaises(ValueError): assess_sky_routes(raw)
    def test_missing(self):
        raw=sample()
        raw['recoveries']=[]
        with self.assertRaises(ValueError): assess_sky_routes(raw)

    def test_unresolved_details(self):
        raw=sample()
        raw['recoveries'][0].update(reached=False,reason='Landed on another surface')
        report=assess_sky_routes(raw)
        self.assertEqual(report['candidate_routes'],0)
        self.assertEqual(report['unresolved_recoveries'],raw['recoveries'])
