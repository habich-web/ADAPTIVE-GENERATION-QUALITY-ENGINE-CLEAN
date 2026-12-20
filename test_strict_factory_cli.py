import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from factory_evidence_cli import main

class StrictFactoryCLITests(unittest.TestCase):
    def invoke(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "event.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["--strict-event", str(path)])
            return code, json.loads(output.getvalue())

    def test_invalid_envelope(self):
        code, result = self.invoke({})
        self.assertEqual(code, 1)
        self.assertEqual(result["results"][0]["status"], "INVALID_EVIDENCE")
        self.assertFalse(result["promotion_authorized"])

    def test_stale_evidence(self):
        code, result = self.invoke(dict(factory="fps", head="a"*40, base="b"*40,
            evidence={"head":"c"*40}, required_checks=["build"]))
        self.assertEqual(code, 1)
        self.assertEqual(result["results"][0]["status"], "NOT_VERIFIED")

    def test_delegates_to_shared_validator(self):
        payload = dict(factory="fps", head="a"*40, base="b"*40,
            evidence={}, required_checks=["build"])
        with patch("factory_event_evidence.assess_event", return_value={"status":"PASS","promotion_authorized":False}) as validator:
            code, result = self.invoke(payload)
        validator.assert_called_once_with(**payload)
        self.assertEqual(code, 0)
        self.assertFalse(result["promotion_authorized"])
