import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from factory_evidence_cli import main
from test_partial_evidence import PartialEvidenceTests

class EvidenceCLITests(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as d:
            good=Path(d)/'good.json'
            bad=Path(d)/'bad.json'
            good.write_text(json.dumps(PartialEvidenceTests().fixture()))
            bad.write_text('{}')
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(good),str(bad)]),1)
            result=json.loads(out.getvalue())
            self.assertEqual([r['status'] for r in result['results']],['NOT_VERIFIED','INVALID_EVIDENCE'])
            self.assertFalse(result['promotion_authorized'])
