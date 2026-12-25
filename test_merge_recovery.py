import unittest
from merge_recovery import advise_merge_recovery, recovery_attempt_key, advise_with_recovery_history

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

    def test_recovery_attempt_identity(self):
        args = ("Owner/Repo", 42, "a" * 40, "b" * 40)
        key = recovery_attempt_key(*args)
        self.assertEqual(key, recovery_attempt_key("owner/repo", *args[1:]))
        self.assertNotEqual(key, recovery_attempt_key(*args[:2], "c" * 40, args[3]))
        self.assertNotEqual(key, recovery_attempt_key(*args[:3], "c" * 40))
        self.assertNotEqual(key, recovery_attempt_key(args[0], 43, *args[2:]))
        for bad in (("", 42, *args[2:]), (args[0], True, *args[2:]),
                    (*args[:2], "main", args[3]), (*args[:3], "b" * 39)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                recovery_attempt_key(*bad)

    def test_history_prevents_repeat(self):
        evidence = dict(repository="owner/repo", pr_number=42, base_sha="a"*40,
                        head_sha="b"*40, required_checks_passed=True,
                        merge_http_status=405, base_changed=True, changed_files_match=True)
        history = [["Owner/Repo", 42, "a"*40, "b"*40]]
        self.assertEqual(advise_with_recovery_history(history=history, **evidence)["action"],
                         "ESCALATE_NO_REPEAT")
        result = advise_with_recovery_history(history=history, **dict(evidence, head_sha="c"*40))
        self.assertEqual(result["action"], "PREPARE_FRESH_BRANCH_AND_RETEST")
        self.assertFalse(result["merge_authorized"])
        for bad in (None, {}, [["owner/repo", 42, "main", "b"*40]]):
            with self.assertRaises(ValueError):
                advise_with_recovery_history(history=bad, **evidence)


    def test_persisted_history(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from merge_recovery import load_recovery_history, save_recovery_history
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            with self.assertRaises(FileNotFoundError):
                load_recovery_history(path)
            record = ["owner/repo", 42, "a"*40, "b"*40]
            save_recovery_history(path, [record, record])
            self.assertEqual(load_recovery_history(path), [record])
            with self.assertRaises(ValueError):
                save_recovery_history(path, [["bad"]])
            self.assertEqual(load_recovery_history(path), [record])
            path.write_text("invalid", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_recovery_history(path)
