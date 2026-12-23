import unittest
from development_session_metrics import summarize


def run(run_id="a", status="completed", start="2026-12-21T07:00:00+01:00",
        end="2026-12-21T06:00:09Z"):
    return dict(id=run_id, recorded_status=status, started_at=start, completed_at=end)


class DevelopmentSessionMetricsTests(unittest.TestCase):
    def test_registered_time_is_not_productivity(self):
        rows = [run(), run("b", "no_update", end="2026-12-21T06:00:01Z"),
                run("c", "failed", end="2026-12-21T06:00:02Z"),
                run("d", "in_progress", end=None)]
        result = summarize(rows)
        self.assertEqual(result["unique_runs"], 4)
        self.assertEqual(result["timed_terminal_runs"], 3)
        self.assertEqual(result["recorded_execution_seconds"], 12)
        self.assertEqual(result["status_counts"], dict(completed=1, failed=1,
                                                       no_update=1, in_progress=1))
        self.assertEqual(result["coding_productivity"], "NOT_VERIFIED")
        self.assertEqual(result["merge_productivity"], "NOT_VERIFIED")

    def test_duplicate_exports_are_not_double_counted(self):
        row = run()
        other = run(start="2026-12-21T06:00:00Z")
        self.assertEqual(summarize([row, other]), summarize([row]))

    def test_conflicting_duplicates_rejected(self):
        with self.assertRaisesRegex(ValueError, "conflicting duplicate"):
            summarize([run(), run(end="2026-12-21T06:00:10Z")])

    def test_invalid_records(self):
        for row in (run(status="unknown"), run(start="2026-12-21T06:00:00"),
                    run(end=None), run(end="2026-12-21T05:59:59Z"),
                    run(status="in_progress"), run(run_id="")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                summarize([row])

    def failed_run(self, run_id, **overrides):
        row = run(run_id, "failed")
        row["failure"] = dict(factory="fps", candidate=179, head_sha="a"*40,
                              base_sha="b"*40, check="windows-checkout",
                              reason="checkout_identity_mismatch")
        row["failure"].update(overrides)
        return row

    def test_repeat_failure_is_advisory_and_deduplicated(self):
        first = self.failed_run("a")
        second = self.failed_run("b")
        result = summarize([second, first, first, run("c", "failed")])
        self.assertEqual(result["unclassified_failed_runs"], 1)
        self.assertEqual(len(result["failure_groups"]), 1)
        self.assertEqual(result["failure_groups"][0]["failed_runs"], 2)
        self.assertEqual(result["failure_groups"][0]["advisory"], "REVIEW_BEFORE_RETRY")
        self.assertFalse(result["retry_policy_authorized"])
        self.assertEqual(result, summarize([first, second, run("c", "failed")]))

    def test_different_candidate_or_revision_is_not_same_failure(self):
        rows = [self.failed_run("a"), self.failed_run("b", base_sha="c"*40),
                self.failed_run("c", head_sha="d"*40),
                self.failed_run("d", candidate=180),
                self.failed_run("e", check="ctest"),
                self.failed_run("f", reason="artifact_missing"),
                self.failed_run("g", factory="platform")]
        groups = summarize(rows)["failure_groups"]
        self.assertEqual(len(groups), 7)
        self.assertTrue(all(x["advisory"] == "FIRST_FAILURE" for x in groups))

    def test_duplicate_run_with_conflicting_failure_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "conflicting duplicate"):
            summarize([self.failed_run("a"), self.failed_run("a", reason="timeout")])

    def test_invalid_failure_metadata(self):
        for fields in ({"head_sha":"abc"}, {"candidate":True}, {"factory":"unknown"},
                       {"check":"raw error log"}, {"reason":"unknown"}, {"log":"not allowed"}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                summarize([self.failed_run("a", **fields)])
        row = self.failed_run("a")
        row["recorded_status"] = "completed"
        with self.assertRaises(ValueError):
            summarize([row])

    def test_empty_proposal_is_distinct_from_build_failure(self):
        rows = [self.failed_run("a", reason="empty_proposal"),
                self.failed_run("b", reason="empty_proposal"),
                self.failed_run("c", reason="build_failed")]
        groups = {g["reason"]: g for g in summarize(rows)["failure_groups"]}
        self.assertEqual(groups["empty_proposal"]["advisory"], "REVIEW_BEFORE_RETRY")
        self.assertEqual(groups["build_failed"]["advisory"], "FIRST_FAILURE")
        self.assertFalse(summarize(rows)["retry_policy_authorized"])

    def test_failed_execution_time_deduplicates_and_excludes_other_statuses(self):
        first = self.failed_run("a")
        second = self.failed_run("b")
        result = summarize([first, first, second, run("c", "failed"),
                            run("d"), run("e", "no_update")])
        self.assertEqual(result["recorded_failed_execution_seconds"], 27)
        self.assertEqual(result["recorded_unclassified_failed_execution_seconds"], 9)
        self.assertEqual(result["failure_groups"][0]["recorded_execution_seconds"], 18)
        self.assertEqual(result["recorded_execution_seconds"], 45)

    def test_no_update_time_is_separate_and_deduplicated(self):
        row = run("a", "no_update")
        result = summarize([row, row, run("b", "failed"), run("c")])
        self.assertEqual(result["recorded_no_update_execution_seconds"], 9)
        self.assertEqual(result["recorded_failed_execution_seconds"], 9)
        self.assertEqual(result["recorded_execution_seconds"], 27)
        self.assertEqual(result["coding_productivity"], "NOT_VERIFIED")

    def test_empty_export(self):
        result = summarize([])
        self.assertEqual(result["unique_runs"], 0)
        self.assertEqual(result["recorded_execution_seconds"], 0)
        self.assertEqual(result["coding_productivity"], "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
