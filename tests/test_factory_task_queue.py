import unittest
from unittest.mock import patch
from tools.factory_task_queue import github_pages
from tools.factory_task_queue import dependency_cycle, cycle_blocked_tasks
from tools.factory_task_queue import allowed_paths, dependency_numbers, issue_priority, select_one

class QueueTests(unittest.TestCase):
    def issue(self, number, title="P1: task", labels=None, body="Agent allowed files: src/a.cpp"):
        return {"number": number, "title": title, "state": "open",
                "labels": [{"name": x} for x in (labels or ["agent-ready"])],
                "body": body, "html_url": "https://example.test/" + str(number)}

    def test_changed_path_overlap(self):
        from tools.factory_task_queue import changed_path_overlap
        pulls = [{"number": n, "state": "open", "head": {"sha": "head"},
                  "base": {"sha": "base"}} for n in (1, 2, 3)]
        def get(url):
            if "/3/" in url:
                raise OSError("unavailable")
            if "/files?" not in url:
                return {"state": "open", "head": {"sha": "head"}, "base": {"sha": "base"}}
            return [{"filename": "src/a.cpp"}]
        self.assertEqual(changed_path_overlap("https://example.test", pulls, get),
                         ((("src/a.cpp", (1, 2)),), (3,)))
        def changed(url):
            if "/files?" not in url:
                return {"state": "open", "head": {"sha": "new"}, "base": {"sha": "base"}}
            return get(url)
        self.assertEqual(changed_path_overlap("https://example.test", pulls, changed),
                         ((), (1, 2, 3)))
        def full(url):
            return [{"filename": str(i)} for i in range(100)]
        self.assertEqual(changed_path_overlap("https://example.test", pulls, full),
                         ((), (1, 2, 3)))

    def test_external_blocker_summary(self):
        from tools.factory_task_queue import external_blocked_tasks
        issues = [self.issue(3, body="Dependencies: owner/repo#7"),
                  self.issue(1, body="Dependencies: #7"),
                  self.issue(2, body="Depends on: owner/repo#8")]
        self.assertEqual(external_blocked_tasks(issues), (2, 3))
        issues[0]["state"] = "closed"
        self.assertEqual(external_blocked_tasks(issues), (2,))

    def test_priority_uses_title(self):
        self.assertEqual(issue_priority(self.issue(2, "P0: urgent")), 0)
        self.assertEqual(issue_priority(self.issue(3, "P2: later")), 2)

    def test_external_reference_does_not_create_local_cycle(self):
        issues = [self.issue(1, body="Dependencies: owner/other#1")]
        self.assertEqual(dependency_cycle(issues), ())
        self.assertEqual(cycle_blocked_tasks(issues), ())
        self.assertEqual(dependency_numbers("Dependencies: owner/other#1, #2"), {2})

    def test_dependency_parser(self):
        self.assertEqual(dependency_numbers("Dependencies: #12, #14\nother: #99"), {12, 14})

    def test_requires_explicit_scope_and_approval(self):
        issues = [self.issue(1, body="No scope"),
                  self.issue(2, labels=["bug"], body="Agent allowed files: src/b.cpp")]
        selected, status = select_one("repo", issues, [])
        self.assertIsNone(selected)
        self.assertEqual(status, "no unblocked, scoped, approved task")

    def test_open_dependency_blocks_candidate(self):
        issues = [self.issue(1, body="Dependencies: #2\nAgent allowed files: src/a.cpp"), self.issue(2)]
        selected, _ = select_one("repo", issues, [])
        self.assertEqual(selected["number"], 2)

    def test_unverified_external_dependency_blocks_candidate(self):
        for dependency in ("owner/other#99", "https://github.com/owner/other/issues/99"):
            issues = [self.issue(1, "P0: urgent", body=f"Dependencies: {dependency}\nAgent allowed files: src/a.cpp"), self.issue(2)]
            self.assertEqual(select_one("repo", issues, [])[0]["number"], 2)

    def test_open_linked_task_is_not_selected_again(self):
        issues = [self.issue(1, "P0: urgent"), self.issue(2)]
        pulls = [{"number": 12, "state": "open", "body": "Refs #1", "head": {"ref": "fix/manual"}}]
        self.assertEqual(select_one("repo", issues, pulls, {12: {"src/other.cpp"}})[0]["number"], 2)
        pulls[0]["state"] = "closed"
        self.assertEqual(select_one("repo", issues, pulls)[0]["number"], 1)

    def test_manual_branch_task_reference_prevents_duplicate_selection(self):
        issues = [self.issue(1, "P0: urgent"), self.issue(2)]
        pull = {"number": 12, "state": "open", "head": {"ref": "fix/issue-1-renderer"}}
        self.assertEqual(select_one("repo", issues, [pull], {12: {"src/other.cpp"}})[0]["number"], 2)
        pull["head"]["ref"] = "fix/notissue-1-renderer"
        self.assertEqual(select_one("repo", issues, [pull], {12: {"src/other.cpp"}})[0]["number"], 1)
        pull["head"]["ref"] = "fix/issue-1-renderer"
        pull["state"] = "closed"
        self.assertEqual(select_one("repo", issues, [pull], {12: {"src/other.cpp"}})[0]["number"], 1)

    def test_shared_declared_paths_advisory(self):
        from tools.factory_task_queue import shared_declared_paths
        issues = [self.issue(1, body="Agent allowed files: src/a.cpp, src/b.cpp"),
                  self.issue(2, body="Agent allowed files: src/a.cpp"),
                  self.issue(3, body="Agent allowed files: src/b.cpp")]
        pulls = [{"number": 12, "state": "open", "body": "Refs #1"},
                 {"number": 5, "state": "open", "head": {"ref": "fix/issue-2"}},
                 {"number": 9, "state": "closed", "body": "Refs #3"}]
        expected = (("src/a.cpp", (5, 12)),)
        self.assertEqual(shared_declared_paths(issues, pulls), expected)
        self.assertEqual(shared_declared_paths(issues, list(reversed(pulls))), expected)
        self.assertEqual(shared_declared_paths(issues, pulls[:1]), ())

    def test_multiple_local_links(self):
        issues = [self.issue(1), self.issue(2), self.issue(3)]
        pulls = [{"number": 12, "state": "open", "body": "Refs #1, #2", "head": {"ref": "fix/manual"}}]
        self.assertEqual(select_one("repo", issues, pulls, {12: {"src/other.cpp"}})[0]["number"], 3)

    def test_shared_task_reference_advisory_is_deterministic(self):
        from tools.factory_task_queue import shared_open_task_references
        pulls = [
            {"number": 12, "state": "open", "body": "Refs #4, #5\nRefs #4"},
            {"number": 3, "state": "open", "body": "Fixes #4"},
            {"number": 8, "state": "closed", "body": "Refs #4"},
            {"number": 6, "state": "open", "body": "Refs other/repo#4"},
            {"number": 7, "state": "open", "body": "Refs #5, #5"},
        ]
        expected = ((4, (3, 12)), (5, (7, 12)))
        self.assertEqual(shared_open_task_references(pulls), expected)
        self.assertEqual(shared_open_task_references(list(reversed(pulls))), expected)
        self.assertEqual(shared_open_task_references(pulls[:1]), ())

    def test_shared_task_reference_is_rendered_without_new_api_requests(self):
        from tools.factory_task_queue import main
        pulls = [{"number": n, "state": "open", "body": "Refs #4"} for n in (12, 3)]
        with patch("tools.factory_task_queue.REPOSITORIES", ("owner/repo",)), \
             patch("tools.factory_task_queue.github_pages", side_effect=[[], pulls]) as pages, \
             patch.dict("os.environ", {}, clear=True), patch("builtins.print") as output:
            main()
        self.assertEqual(pages.call_count, 2)
        self.assertIn("REVIEW shared task #4: #3, #12 (advisory; verify whether changes overlap)",
                      output.call_args.args[0])

    def test_active_writer_pauses_queue(self):
        issues = [self.issue(1)]
        pulls = [{"state": "open", "head": {"ref": "fps-cpp-agent/issue-1-123"}}]
        selected, status = select_one("repo", issues, pulls)
        self.assertIsNone(selected)
        self.assertTrue(status.startswith("paused"))

    def test_contract_named_agent_branch_pauses_until_closed(self):
        issues = [self.issue(1)]
        pulls = [{"number": 270, "state": "open", "head": {"ref": "agent/issue-57-chrome-pointer-cancellation"}}]
        selected, status = select_one("repo", issues, pulls)
        self.assertIsNone(selected)
        self.assertEqual(status, "paused: an agent PR is already open (1 active): #270")
        pulls[0]["state"] = "closed"
        self.assertEqual(select_one("repo", issues, pulls)[0]["number"], 1)

    def test_active_writer_diagnostic_is_sorted_and_preserves_pause(self):
        issues = [self.issue(1)]
        pulls = [
            {"number": 9, "state": "open", "head": {"ref": "fps-agent/issue-9"}},
            {"number": 3, "state": "open", "head": {"ref": "multi-agent/issue-3"}},
            {"number": 2, "state": "closed", "head": {"ref": "gemini/issue-2"}},
            {"number": 4, "state": "open", "head": {"ref": "fix/manual"}},
        ]
        for order in (pulls, list(reversed(pulls))):
            selected, status = select_one("repo", issues, order)
            self.assertIsNone(selected)
            self.assertEqual(status, "paused: an agent PR is already open (2 active): #3, #9")
        selected, status = select_one("repo", issues, pulls[2:], {4: {"src/other.cpp"}})
        self.assertEqual(selected["number"], 1)
        self.assertEqual(status, "eligible")

    def test_dependency_cycle_diagnostic(self):
        issues = [self.issue(1, body="Dependencies: #2"), self.issue(2, body="Dependencies: #1")]
        cycle = dependency_cycle(issues)
        self.assertEqual(set(cycle), {1, 2})
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(dependency_cycle(list(reversed(issues))), cycle)
        self.assertEqual(dependency_cycle([self.issue(3, body="Dependencies: #3")]), (3, 3))
        self.assertEqual(dependency_cycle([self.issue(1, body="Dependencies: #2"), self.issue(2)]), ())

    def test_all_cycle_blocked_tasks(self):
        issues = [self.issue(n, body=f"Dependencies: #{dep}") for n, dep in [(1,2),(2,1),(3,4),(4,3),(5,1),(6,5),(7,8)]]
        issues.append(self.issue(8))
        self.assertEqual(cycle_blocked_tasks(issues), (1,2,3,4,5,6))
        self.assertEqual(cycle_blocked_tasks(list(reversed(issues))), (1,2,3,4,5,6))
        self.assertEqual(cycle_blocked_tasks([self.issue(8)]), ())

    def test_pagination_includes_later_open_dependencies(self):
        with patch("tools.factory_task_queue.github_json", side_effect=[[self.issue(i) for i in range(1, 101)], [self.issue(101)]]) as fetch:
            rows = github_pages("https://example.test/issues?per_page=100")
            self.assertEqual(len(rows), 101)
            self.assertEqual(rows[-1]["number"], 101)
            self.assertEqual(fetch.call_count, 2)

    def test_pagination_budget_fails_closed(self):
        with patch("tools.factory_task_queue.github_json", side_effect=[[self.issue(i) for i in range(page*100+1, page*100+101)] for page in range(20)]):
            with self.assertRaises(ValueError):
                github_pages("https://example.test/issues?per_page=100")

    def test_repeated_item_across_pages_fails_closed(self):
        with patch("tools.factory_task_queue.github_json", side_effect=[[self.issue(i) for i in range(1, 101)], [self.issue(100)]]):
            with self.assertRaisesRegex(ValueError, "repeated"):
                github_pages("https://example.test/issues?per_page=100")

    def test_rename_source_overlap_and_missing_source(self):
        from tools.factory_task_queue import changed_path_overlap
        pulls = [{"number": n, "state": "open", "head": {"sha": "h"}, "base": {"sha": "b"}} for n in (1, 2)]
        def get(url):
            if "/files?" not in url:
                return pulls[int(url.rsplit("/", 1)[1])-1]
            if "/1/files?" in url:
                return [{"filename": "new.cpp", "status": "renamed", "previous_filename": "old.cpp"}]
            return [{"filename": "old.cpp", "status": "modified"}]
        self.assertEqual(changed_path_overlap("root", pulls, get), ((("old.cpp", (1, 2)),), ()))
        def malformed(url):
            if "/1/files?" in url:
                return [{"filename": "new.cpp", "status": "renamed"}]
            return get(url)
        self.assertEqual(changed_path_overlap("root", pulls, malformed), ((), (1,)))

class ReplacementClaimTests(__import__("unittest").TestCase):
    def test_explicit_open_replacements_only(self):
        from tools.factory_task_queue import replacement_pr_pairs
        pulls = [{"number": 201, "state": "open"},
                 {"number": 203, "state": "open", "body": "Replaces draft #201 after mismatch"},
                 {"number": 204, "state": "open", "body": "Replaces #204"},
                 {"number": 205, "state": "closed", "body": "Replaces #201"},
                 {"number": 206, "state": "open", "body": "Discusses replaces #201"}]
        self.assertEqual(replacement_pr_pairs(pulls), ((201, 203),))

    def test_competing_replacements_are_advisory(self):
        from tools.factory_task_queue import competing_replacement_claims
        pulls = [{"number": 201, "state": "open"},
                 {"number": 204, "state": "open", "body": "Replaces #201"},
                 {"number": 203, "state": "open", "body": "Replaces draft #201\nReplaces #201"},
                 {"number": 205, "state": "closed", "body": "Replaces #201"}]
        self.assertEqual(competing_replacement_claims(pulls), ((201, (203, 204)),))
        self.assertEqual(competing_replacement_claims(pulls[:2]), ())

class ManualWriterScopeTests(unittest.TestCase):
    def issue(self, number, path, title="P1: task"):
        return {"number": number, "state": "open", "title": title,
                "labels": [{"name": "agent-ready"}], "body": "Agent allowed files: " + path}

    def manual(self, number=307):
        return {"number": number, "state": "open", "head": {"ref": "review/issue-58-mobile-visibility-chrome",
                "sha": "a"}, "base": {"sha": "b"}}

    def test_unknown_manual_writer_scope_pauses_queue(self):
        selected, status = select_one("repo", [self.issue(1, "tests/chrome_smoke.py")], [self.manual()])
        self.assertIsNone(selected)
        self.assertIn("scope not verified", status)

    def test_overlapping_manual_writer_blocks_candidate_but_disjoint_one_can_continue(self):
        pulls = [self.manual()]
        issues = [self.issue(1, "tests/chrome_smoke.py", "P0: urgent"), self.issue(2, "generator.js")]
        selected, status = select_one("repo", issues, pulls, {307: {"tests/chrome_smoke.py"}})
        self.assertEqual(selected["number"], 2)
        self.assertEqual(status, "eligible")
        selected, status = select_one("repo", issues[:1], pulls, {307: {"tests/chrome_smoke.py"}})
        self.assertIsNone(selected)
        self.assertIn("overlap", status)

    def test_missing_one_pr_scope_blocks_even_with_other_verified_paths(self):
        selected, status = select_one("repo", [self.issue(1, "generator.js")],
                                      [self.manual(), self.manual(308)], {307: {"tests/chrome_smoke.py"}})
        self.assertIsNone(selected)
        self.assertIn("#308", status)

    def test_exact_head_base_scan_reused_for_selection_and_overlap(self):
        from tools.factory_task_queue import scan_open_pr_paths, overlaps_from_paths
        pull = self.manual()
        calls = []
        def get(url):
            calls.append(url)
            if "/files?" in url:
                return [{"filename": "new.js", "status": "renamed", "previous_filename": "old.js"}]
            return pull
        paths, incomplete = scan_open_pr_paths("root", [pull], get)
        self.assertEqual(paths, {307: {"new.js", "old.js"}})
        self.assertEqual(incomplete, ())
        self.assertEqual(overlaps_from_paths(paths), ())
        self.assertIsNone(select_one("repo", [self.issue(1, "old.js")], [pull], paths)[0])
        self.assertEqual(len(calls), 2)
        changed = dict(pull, head={"ref":"review/x", "sha":"moved"})
        paths, incomplete = scan_open_pr_paths("root", [pull], lambda url: get(url) if "/files?" in url else changed)
        self.assertEqual(incomplete, (307,))
        self.assertIsNone(select_one("repo", [self.issue(1, "other.js")], [pull], paths)[0])


if __name__ == "__main__":
    unittest.main()
