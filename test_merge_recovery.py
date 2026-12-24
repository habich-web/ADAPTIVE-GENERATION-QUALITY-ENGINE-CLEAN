import unittest
from merge_recovery import advise_merge_recovery

class MergeRecoveryTests(unittest.TestCase):
    def test_advice(self):
        evidence = dict(required_checks_passed=True, merge_http_status=405,
                        base_changed=True, changed_files_match=True,
                        recovery_attempted=False)
        cases = [({}, "PREPARE_FRESH_BRANCH_AND_RETEST"),
                 ({"required_checks_passed": False}, "WAIT_FOR_REQUIRED_CHECKS"),
                 ({"recovery_attempted": True}, "ESCALATE_NO_REPEAT"),
                 ({"base_changed": False}, "INSPECT_REQUIRED_CHECK_CONTEXT"),
                 ({"changed_files_match": False}, "REVIEW_FILE_CONFLICTS"),
                 ({"merge_http_status": 409}, "INSPECT_MERGE_RESULT")]
        for changes, expected in cases:
            with self.subTest(changes=changes):
                result = advise_merge_recovery(**dict(evidence, **changes))
                self.assertEqual(result["action"], expected)
                self.assertFalse(result["merge_authorized"])
                self.assertTrue(result["preserve_branch_protection"])
        with self.assertRaises(ValueError):
            advise_merge_recovery(**dict(evidence, base_changed=1))

    def test_invalid_evidence_fails_closed(self):
        evidence = dict(required_checks_passed=True, merge_http_status=405,
                        base_changed=True, changed_files_match=True,
                        recovery_attempted=False)
        for key in ("required_checks_passed", "base_changed",
                    "changed_files_match", "recovery_attempted"):
            for value in (None, 0, 1, "false"):
                with self.subTest(key=key, value=value):
                    with self.assertRaises(ValueError):
                        advise_merge_recovery(**dict(evidence, **{key: value}))
        for status in (None, True, 99, 600, "405", 405.0):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    advise_merge_recovery(**dict(evidence, merge_http_status=status))
