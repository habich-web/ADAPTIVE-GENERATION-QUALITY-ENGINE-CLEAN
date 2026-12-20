import unittest
from factory_event_evidence import assess_event
from release_identity import REPOS, digest


class FactoryEventEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.factory = "fps"
        self.head = "a" * 40
        self.base = "b" * 40
        self.report = {"factory": "fps", "head": self.head, "status": "PASS"}
        self.evidence = {
            "repository": REPOS["fps"], "head": self.head, "base": self.base,
            "base_ref": "main", "event": "pull_request", "pull_request": 159,
            "workflow_run": {
                "id": 5001, "path": ".github/workflows/windows.yml",
                "name": "Windows build and tests", "event": "pull_request",
                "head_sha": self.head, "status": "completed", "conclusion": "success",
                "pull_requests": [{
                    "number": 159,
                    "head": {"sha": self.head},
                    "base": {"sha": self.base, "ref": "main"},
                }],
            },
            "artifact": {
                "id": 7001, "name": "cathedral-evidence", "expired": False,
                "size_in_bytes": 2048, "workflow_run_id": 5001,
            },
            "report": self.report, "digest": digest(self.report),
            "checks": [{"name": "windows", "head": self.head, "conclusion": "success"}],
        }

    def assess(self):
        return assess_event(self.factory, self.head, self.base, self.evidence, ["windows"])

    def test_exact_event_evidence_passes_without_authorizing_promotion(self):
        self.assertEqual(self.assess(), {"status": "PASS", "promotion_authorized": False})

    def test_blank_check_identity_is_rejected(self):
        for name in ("", " ", "\t"):
            with self.subTest(name=name):
                self.evidence["checks"][0]["name"] = name
                self.assertEqual(assess_event(self.factory, self.head, self.base,
                                              self.evidence, [name])["status"], "NOT_VERIFIED")
                self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_stale_head_is_rejected(self):
        self.evidence["workflow_run"]["head_sha"] = "c" * 40
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_wrong_repository_is_rejected(self):
        self.evidence["repository"] = REPOS["platform"]
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_wrong_base_is_rejected(self):
        self.evidence["base"] = "c" * 40
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_wrong_workflow_is_rejected(self):
        self.evidence["workflow_run"]["path"] = ".github/workflows/verify.yml"
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_noninteger_association_identifiers_are_rejected(self):
        association = self.evidence["workflow_run"]["pull_requests"][0]
        association["number"] = 159.0
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")
        association["number"] = 159
        self.evidence["artifact"]["workflow_run_id"] = 5001.0
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_wrong_pull_request_association_is_rejected(self):
        self.evidence["workflow_run"]["pull_requests"][0]["number"] = 160
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_wrong_associated_base_sha_is_rejected(self):
        self.evidence["workflow_run"]["pull_requests"][0]["base"]["sha"] = "c" * 40
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_duplicate_matching_association_is_rejected(self):
        self.evidence["workflow_run"]["pull_requests"] *= 2
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_missing_pull_request_association_is_rejected(self):
        self.evidence["workflow_run"]["pull_requests"] = []
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_artifact_from_another_run_is_rejected(self):
        self.evidence["artifact"]["workflow_run_id"] = 5002
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_expired_or_empty_artifact_is_rejected(self):
        self.evidence["artifact"]["expired"] = True
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")
        self.evidence["artifact"]["expired"] = False
        self.evidence["artifact"]["size_in_bytes"] = 0
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_missing_required_check_is_not_verified(self):
        self.evidence["checks"] = []
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_failed_required_check_fails(self):
        self.evidence["checks"][0]["conclusion"] = "failure"
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_duplicate_check_is_rejected(self):
        self.evidence["checks"] *= 2
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_push_event_requires_main_ref(self):
        self.evidence["event"] = "push"
        self.evidence["workflow_run"]["event"] = "push"
        self.evidence["artifact"]["workflow_run_id"] = 5001
        self.evidence.pop("pull_request")
        self.evidence["ref"] = "refs/heads/feature"
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")
        self.evidence["ref"] = "refs/heads/main"
        self.assertEqual(self.assess()["status"], "PASS")



class PlatformFactoryEventEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.factory = "platform"
        self.head = "d" * 40
        self.base = "e" * 40
        self.report = {"factory": "platform", "head": self.head, "status": "PASS"}
        self.evidence = {
            "repository": REPOS["platform"], "head": self.head, "base": self.base,
            "base_ref": "main", "event": "pull_request", "pull_request": 232,
            "workflow_run": {
                "id": 6001, "path": ".github/workflows/verify.yml",
                "name": "Platform prototype checks", "event": "pull_request",
                "head_sha": self.head, "status": "completed", "conclusion": "success",
                "pull_requests": [{
                    "number": 232,
                    "head": {"sha": self.head},
                    "base": {"sha": self.base, "ref": "main"},
                }],
            },
            "artifact": {
                "id": 8001, "name": "platform-factory-browser-visual-evidence",
                "expired": False, "size_in_bytes": 4096, "workflow_run_id": 6001,
            },
            "report": self.report, "digest": digest(self.report),
            "checks": [{"name": "browser", "head": self.head, "conclusion": "success"}],
        }

    def assess(self):
        return assess_event(self.factory, self.head, self.base, self.evidence, ["browser"])

    def test_exact_platform_event_evidence_passes(self):
        self.assertEqual(self.assess(), {"status": "PASS", "promotion_authorized": False})

    def test_platform_wrong_artifact_is_not_verified(self):
        self.evidence["artifact"]["name"] = "cathedral-evidence"
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_platform_wrong_workflow_is_not_verified(self):
        self.evidence["workflow_run"]["path"] = ".github/workflows/windows.yml"
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")

    def test_platform_wrong_repository_is_not_verified(self):
        self.evidence["repository"] = REPOS["fps"]
        self.assertEqual(self.assess()["status"], "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
