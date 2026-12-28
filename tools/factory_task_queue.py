#!/usr/bin/env python3
"""Read-only cross-factory queue ranking. Never assigns, edits, or merges work."""
from graphlib import TopologicalSorter, CycleError
import json
import os
import re
import urllib.request

REPOSITORIES = ("habich-web/RETRO-PLATFORM-FACTORY", "habich-web/RETRO-FPS-FACTORY",
                "habich-web/ADAPTIVE-GENERATION-QUALITY-ENGINE-CLEAN")
BLOCKING = {"blocked", "needs-human", "do-not-merge"}
READY = {"agent-ready", "good first issue"}
WRITER_PREFIXES = ("agent/issue-", "multi-agent/issue-", "gemini/issue-", "fps-cpp-agent/issue-", "fps-agent/issue-")

def github_json(url):
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)

def github_pages(url):
    """Fail closed if a bounded scan cannot establish completeness."""
    rows = []
    seen = set()
    for page in range(1, 21):
        batch = github_json(url + "&page=" + str(page))
        if not isinstance(batch, list) or len(batch) > 100:
            raise ValueError("Invalid GitHub page")
        for row in batch:
            number = row.get('number') if isinstance(row, dict) else None
            if type(number) is not int or number <= 0 or number in seen:
                raise ValueError('Invalid or repeated GitHub item; queue scan inconsistent')
            seen.add(number)
        rows.extend(batch)
        if len(batch) < 100:
            return rows
    raise ValueError("Queue scan exceeds page budget")

def issue_priority(issue):
    labels = {item["name"].lower() for item in issue.get("labels", [])}
    match = re.match(r"P([0-3]):", issue.get("title", "").upper())
    if match:
        return int(match.group(1))
    for label, value in (("priority:critical", 0), ("priority:high", 1),
                         ("priority:medium", 2), ("priority:low", 3)):
        if label in labels:
            return value
    return 4

def dependency_numbers(body):
    found = set()
    for line in (body or "").splitlines():
        if line.strip().lower().startswith(("dependencies:", "depends on:")):
            found.update(int(value) for value in re.findall(r"(?<![\w/])#([0-9]+)\b", line))
    return found

def has_external_dependency(body):
    """Do not treat an unverified external dependency as a closed local issue."""
    return any(re.search(r"[\w.-]+/[\w.-]+#[1-9][0-9]*|https?://", line)
               for line in (body or "").splitlines()
               if line.strip().lower().startswith(("dependencies:", "depends on:")))

def dependency_cycle(issues):
    """Report one cycle among open local issues, without changing eligibility."""
    graph = {i["number"]: dependency_numbers(i.get("body"))
             for i in issues if i.get("state") == "open" and "pull_request" not in i}
    graph = {n: sorted(deps & graph.keys()) for n, deps in sorted(graph.items())}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        return tuple(error.args[1])
    return ()

def cycle_blocked_tasks(issues):
    """Return all tasks blocked by cycles, including downstream dependents."""
    graph = {i["number"]: dependency_numbers(i.get("body"))
             for i in issues if i.get("state") == "open" and "pull_request" not in i}
    sorter = TopologicalSorter({n: sorted(deps & graph.keys()) for n, deps in sorted(graph.items())})
    try:
        sorter.prepare()
    except CycleError:
        pass
    remaining = set(graph)
    while sorter.is_active():
        ready = sorter.get_ready()
        remaining.difference_update(ready)
        sorter.done(*ready)
    return tuple(sorted(remaining))

def allowed_paths(body):
    line = next((row.partition(":")[2].strip() for row in (body or "").splitlines()
                 if row.startswith("Agent allowed files:")), "")
    return tuple(sorted({part.strip() for part in line.split(",") if part.strip()}))

def linked_open_tasks(pulls):
    """Recognize explicit local task references, including comma-separated lists."""
    linked = set()
    for pull in pulls:
        if pull.get("state") != "open":
            continue
        ref = (pull.get("head") or {}).get("ref") or ""
        linked.update(int(n) for n in re.findall(r"(?:^|/)issue-([1-9][0-9]*)(?=$|[-/])", ref))
        for match in re.finditer(r"(?im)^[ \t]*(?:refs|fixes|closes|resolves|addresses)[ \t]+(#[1-9][0-9]*(?:[ \t]*,[ \t]*#[1-9][0-9]*)*)\b", pull.get("body") or ""):
            linked.update(int(number) for number in re.findall(r"#([1-9][0-9]*)", match.group(1)))
    return linked

def shared_open_task_references(pulls):
    """Advisory: group distinct open PRs referencing the same local issue."""
    by_issue = {}
    for pull in pulls:
        number = pull.get("number")
        if type(number) is not int or number <= 0:
            continue
        for issue in linked_open_tasks([pull]):
            by_issue.setdefault(issue, set()).add(number)
    return tuple((issue, tuple(sorted(numbers))) for issue, numbers in sorted(by_issue.items())
                 if len(numbers) > 1)


def replacement_pr_pairs(pulls):
    """Report explicit replacement claims only; never authorize closure or merge."""
    active = {p["number"]: p for p in pulls if p.get("state") == "open"
              and type(p.get("number")) is int and p["number"] > 0}
    pairs = set()
    for number, pull in active.items():
        for match in re.finditer(r"(?im)^[ \t]*replaces[ \t]+(?:draft[ \t]+)?#([1-9][0-9]*)\b", pull.get("body") or ""):
            previous = int(match.group(1))
            if previous in active and previous != number:
                pairs.add((previous, number))
    return tuple(sorted(pairs))


def competing_replacement_claims(pulls):
    """Advisory: multiple open candidates claim to replace the same PR."""
    groups = {}
    for previous, replacement in replacement_pr_pairs(pulls):
        groups.setdefault(previous, set()).add(replacement)
    return tuple((previous, tuple(sorted(candidates)))
                 for previous, candidates in sorted(groups.items()) if len(candidates) > 1)


def shared_declared_paths(issues, pulls):
    """Advisory only: exact declared paths of tasks linked to distinct open PRs."""
    scopes = {i["number"]: allowed_paths(i.get("body")) for i in issues
              if i.get("state") == "open" and "pull_request" not in i}
    by_path = {}
    for pull in pulls:
        number = pull.get("number")
        if type(number) is not int or number <= 0:
            continue
        for task in linked_open_tasks([pull]):
            for path in scopes.get(task, ()):
                by_path.setdefault(path, set()).add(number)
    return tuple((path, tuple(sorted(numbers))) for path, numbers in sorted(by_path.items())
                 if len(numbers) > 1)


def scan_open_pr_paths(root, pulls, get=github_json):
    """Bounded exact-head/base changed-file scan; missing scope stays unknown."""
    paths_by_pr, incomplete = {}, []
    for pull in pulls:
        n = pull.get("number")
        if pull.get("state") != "open" or type(n) is not int or n <= 0:
            continue
        paths, filenames = set(), set()
        try:
            for page in range(1, 4):
                rows = get(f"{root}/pulls/{n}/files?per_page=100&page={page}")
                if not isinstance(rows, list) or len(rows) > 100:
                    raise ValueError("Invalid file page")
                for row in rows:
                    path = row["filename"]
                    if not isinstance(path, str) or not path or path in filenames:
                        raise ValueError("Invalid or repeated filename")
                    filenames.add(path)
                    paths.add(path)
                    if row.get("status") == "renamed":
                        previous = row.get("previous_filename")
                        if not isinstance(previous, str) or not previous or previous == path:
                            raise ValueError("Invalid rename source")
                        paths.add(previous)
                if len(rows) < 100:
                    break
            else:
                raise ValueError("File scan budget exceeded")
        except (OSError, ValueError, KeyError, TypeError):
            incomplete.append(n)
            continue
        # A PR may change during pagination; do not present stale paths as verified.
        try:
            current = get(f"{root}/pulls/{n}")
            if (not pull.get("head", {}).get("sha") or
                    current.get("head", {}).get("sha") != pull["head"]["sha"] or
                    current.get("base", {}).get("sha") != pull.get("base", {}).get("sha") or
                    not pull.get("base", {}).get("sha") or current.get("state") != "open"):
                raise ValueError("PR revision changed or missing")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            incomplete.append(n)
            continue
        if not paths:
            incomplete.append(n)
            continue
        paths_by_pr[n] = paths
    return paths_by_pr, tuple(sorted(set(incomplete)))


def overlaps_from_paths(paths_by_pr):
    """Reuse the same verified scan for advisory overlap reporting."""
    by_path = {}
    for number, paths in paths_by_pr.items():
        for path in paths:
            by_path.setdefault(path, set()).add(number)
    return tuple((p, tuple(sorted(ns))) for p, ns in sorted(by_path.items()) if len(ns) > 1)


def changed_path_overlap(root, pulls, get=github_json):
    """Compatibility wrapper for existing callers."""
    paths, incomplete = scan_open_pr_paths(root, pulls, get)
    return overlaps_from_paths(paths), incomplete


def external_blocked_tasks(issues):
    """Report external dependency blockers without assigning or modifying work."""
    return tuple(sorted(i["number"] for i in issues
                        if i.get("state") == "open" and "pull_request" not in i
                        and has_external_dependency(i.get("body"))))

def select_one(repo, issues, pulls, verified_paths=None):
    active = [p for p in pulls if p.get("state") == "open" and
              p.get("head", {}).get("ref", "").startswith(WRITER_PREFIXES)]
    if active:
        numbers = sorted({p["number"] for p in active
                          if type(p.get("number")) is int and p["number"] > 0})
        detail = f" ({len(active)} active)"
        if numbers:
            detail += ": " + ", ".join(f"#{n}" for n in numbers)
        return None, "paused: an agent PR is already open" + detail
    open_numbers = {i["number"] for i in issues
                    if i.get("state") == "open" and "pull_request" not in i}
    linked = linked_open_tasks(pulls)
    candidates = []
    for issue in issues:
        if issue.get("state") != "open" or "pull_request" in issue or issue["number"] in linked:
            continue
        labels = {item["name"].lower() for item in issue.get("labels", [])}
        if labels & BLOCKING or not labels & READY:
            continue
        paths = allowed_paths(issue.get("body"))
        if not paths or has_external_dependency(issue.get("body")) or dependency_numbers(issue.get("body")) & open_numbers:
            continue
        candidates.append((issue_priority(issue), 0 if "agent-ready" in labels else 1,
                           issue["number"], issue, paths))
    candidates.sort(key=lambda row: row[:3])
    if not candidates:
        return None, "no unblocked, scoped, approved task"
    # Manual/review branches are writers too. Unknown exact-head/base scope
    # cannot prove a disjoint task, and drafts are not exempt by default.
    verified_paths = verified_paths or {}
    open_pulls = [p for p in pulls if p.get("state") == "open"]
    unknown = [p.get("number") for p in open_pulls
               if type(p.get("number")) is not int or p["number"] <= 0
               or not verified_paths.get(p["number"])]
    if unknown:
        numbers = sorted({n for n in unknown if type(n) is int and n > 0})
        detail = ": " + ", ".join(f"#{n}" for n in numbers) if numbers else ""
        return None, "paused: open PR scope not verified" + detail
    occupied = {path for p in open_pulls for path in verified_paths[p["number"]]}
    for _, _, _, issue, paths in candidates:
        if not occupied.intersection(paths):
            return issue, "eligible"
    return None, "paused: approved tasks overlap open PR changed files"

def main():
    summary = ["## Cross-factory development queue", "",
               "Read-only ranking: this workflow does not start an AI coder, assign issues, edit code, or merge PRs.", ""]
    for repo in REPOSITORIES:
        root = "https://api.github.com/repos/" + repo
        issues = github_pages(root + "/issues?state=open&per_page=100")
        pulls = github_pages(root + "/pulls?state=open&per_page=100")
        paths_by_pr, incomplete = scan_open_pr_paths(root, pulls)
        issue, status = select_one(repo, issues, pulls, paths_by_pr)
        summary.extend(["### " + repo, ""])
        if issue:
            paths = ", ".join(allowed_paths(issue.get("body")))
            summary.append("- NEXT: [#" + str(issue["number"]) + "](" + issue["html_url"] + ") " +
                           issue["title"] + " — allowed paths: " + paths)
        else:
            summary.append("- WAIT: " + status)
        for previous, replacement in replacement_pr_pairs(pulls):
            summary.append(f"- REVIEW replacement claim: #{replacement} replaces #{previous}; verify before closure or merge")
        for previous, candidates in competing_replacement_claims(pulls):
            summary.append(f"- REVIEW competing replacements for #{previous}: " +
                           ", ".join(f"#{n}" for n in candidates) + " (no automatic winner)")
        for task, candidates in shared_open_task_references(pulls):
            summary.append(f"- REVIEW shared task #{task}: " +
                           ", ".join(f"#{n}" for n in candidates) +
                           " (advisory; verify whether changes overlap)")
        for path, candidates in shared_declared_paths(issues, pulls):
            summary.append("- REVIEW shared declared path " + path + ": " +
                           ", ".join(f"#{n}" for n in candidates) +
                           " (advisory; actual changed files not verified)")
        overlaps = overlaps_from_paths(paths_by_pr)
        for path, candidates in overlaps:
            summary.append("- REVIEW shared changed file " + path + ": " +
                           ", ".join(f"#{n}" for n in candidates))
        if incomplete:
            summary.append("- Changed-file scan NOT VERIFIED: " +
                           ", ".join(f"#{n}" for n in incomplete))
        external = external_blocked_tasks(issues)
        if external:
            summary.append("- External dependencies not verified: " + ", ".join("#" + str(n) for n in external))
        cycle = dependency_cycle(issues)
        if cycle:
            summary.append("- Dependency cycle: " + " -> ".join("#" + str(n) for n in cycle))
        blocked = cycle_blocked_tasks(issues)
        if blocked:
            summary.append("- Cycle-blocked tasks (including dependents): " + ", ".join("#" + str(n) for n in blocked))
        summary.append("")
    output = os.environ.get("GITHUB_STEP_SUMMARY")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write("\n".join(summary) + "\n")
    print("\n".join(summary))

if __name__ == "__main__":
    main()
