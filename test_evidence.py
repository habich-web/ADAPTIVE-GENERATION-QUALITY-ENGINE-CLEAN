import unittest,tempfile
from pathlib import Path
from PIL import Image
from evidence import EvidenceQuality,EvidenceExperiment
from diversity import DiversityArchive
from agqe import Engine
from test_unified import fixture

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)
        self.image=self.path/'test.png'; Image.new('RGB',(4,4),'white').save(self.image)
        self.q=EvidenceQuality('fps',DiversityArchive('fps',['x']))
    def tearDown(self): self.tmp.cleanup()
    def manifest(self):
        return dict(fixture(),screenshot=self.image,measurement_context='hardware/workload',telemetry=dict(frames_ms=[16]*120,attempts=10,completed=10))
    def test_valid(self):
        r=self.q.adapter(lambda p,s:self.manifest())({},1); self.assertTrue(r['playable']); self.assertEqual(len(r['players']),6)
    def test_missing(self): self.assertFalse(self.q.adapter(lambda p,s:fixture())({},1)['playable'])
    def test_short(self):
        m=self.manifest(); m['telemetry']['frames_ms']=[16]; self.assertFalse(self.q.adapter(lambda p,s:m)({},1)['playable'])
    def test_bad_image(self):
        m=self.manifest(); m['screenshot']=self.path/'missing'; self.assertFalse(self.q.adapter(lambda p,s:m)({},1)['playable'])
    def decision(self,slow=False,mismatch=False):
        from telemetry import analyze
        e=EvidenceExperiment(Engine({'x':(0,1)},{'quality':1},['playable']),self.path/'db',profile='fps',revision='test')
        try:
            def adapter(p,s):
                x=p['x']; return dict(playable=True,quality=.3+.5*x,measurement_context=str(x) if mismatch else 'same',telemetry=analyze([32 if slow and x else 16]*120,attempts=10,completed=10))
            return e.compare(adapter,{'x':0},{'x':1},[1,2,3])
        finally: e.close()
    def test_regression(self): self.assertFalse(self.decision(slow=True).accepted)
    def test_context(self): self.assertFalse(self.decision(mismatch=True).accepted)
    def test_improved(self): self.assertTrue(self.decision().accepted)
