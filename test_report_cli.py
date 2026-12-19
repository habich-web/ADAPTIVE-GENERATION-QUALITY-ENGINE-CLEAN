import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from factory_evidence_cli import main

class ReportCliTests(unittest.TestCase):
    def test_report_and_duplicate(self):
        raw=dict(schema=1,factory='fps',revision='a'*40,seed=1,status='NOT_VERIFIED',promotion_authorized=False,
                 topology=dict(cells=[[1,1],[2,1]],edges=[[[1,1],[2,1]]],start=[1,1],goal=[2,1],reachable_count=2,goal_reachable=True))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'snapshot.json'
            p.write_text(json.dumps(raw))
            for paths,expected in [([str(p)],0),([str(p),str(p)],1)]:
                out=io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(main(['--report',*paths]),expected)
                data=json.loads(out.getvalue())
                self.assertFalse(data['promotion_authorized'])
                if expected==0:
                    self.assertFalse(data['task_plan']['write_authorized'])
                    self.assertEqual(data['task_plan']['tasks'][0]['repository'],'habich-web/RETRO-FPS-FACTORY')
                    self.assertEqual(data['summary']['reports'][0]['reachable_goals'],1)
                    self.assertEqual(data['recommendations']['advice'][0]['code'],'FPS_RUNTIME_EVIDENCE_MISSING')
                else:
                    self.assertEqual(data['report_status'],'INVALID_EVIDENCE')
