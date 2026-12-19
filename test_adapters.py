import unittest,tempfile,json,hashlib
from pathlib import Path
from adapters import ManifestAdapter
class Quality:
    factory='fps'
    def evaluate(self,m): return {'playable':m['ok']}
class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.a=ManifestAdapter(Quality(),self.tmp.name,'abc')
        self.p={'x':1}; self.d=dict(schema=1,factory='fps',revision='abc',seed=2,params=self.p,manifest={'ok':True})
    def write(self):
        k=hashlib.sha256(b'{"x":1}').hexdigest(); (Path(self.tmp.name)/f'2-{k}.json').write_text(json.dumps(self.d))
    def test_valid(self):
        self.write(); self.assertTrue(self.a(self.p,2)['playable'])
    def test_missing(self): self.assertFalse(self.a(self.p,2)['playable'])
    def test_revision(self):
        self.d['revision']='old'; self.write(); self.assertFalse(self.a(self.p,2)['playable'])
    def test_factory(self):
        self.d['factory']='platform'; self.write(); self.assertFalse(self.a(self.p,2)['playable'])
    def test_seed(self):
        self.d['seed']=3; self.write(); self.assertFalse(self.a(self.p,2)['playable'])
    def test_params(self):
        self.d['params']={'x':2}; self.write(); self.assertFalse(self.a(self.p,2)['playable'])
