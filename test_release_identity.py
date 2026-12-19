import unittest
from release_identity import assess, digest, REPOS

class ReleaseIdentityTests(unittest.TestCase):
    def setUp(self):
        self.head = 'a'*40
        report = {'factory':'fps','head':self.head,'status':'PASS'}
        self.e = {'repository':REPOS['fps'],'head':self.head,'report':report,'digest':digest(report),'checks':[{'name':'tests','head':self.head,'conclusion':'success'}]}
    def check(self):
        return assess('fps',self.head,self.e,['tests'])
    def test_pass_never_authorizes(self):
        self.assertEqual(self.check(),{'status':'PASS','promotion_authorized':False})
    def test_stale(self):
        self.e['head']='b'*40
        self.assertEqual(self.check()['status'],'NOT_VERIFIED')
    def test_tamper(self):
        self.e['report']['status']='FAIL'
        self.assertEqual(self.check()['status'],'NOT_VERIFIED')
    def test_missing(self):
        self.e['checks']=[]
        self.assertEqual(self.check()['status'],'NOT_VERIFIED')
    def test_failure(self):
        self.e['checks'][0]['conclusion']='failure'
        self.assertEqual(self.check()['status'],'FAIL')
    def test_duplicate(self):
        self.e['checks']*=2
        self.assertEqual(self.check()['status'],'NOT_VERIFIED')
    def test_wrong_repository(self):
        self.e['repository']=REPOS['platform']
        self.assertEqual(self.check()['status'],'NOT_VERIFIED')
