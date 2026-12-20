#!/usr/bin/env python3
"""Read-only cross-factory queue ranking. Never assigns, edits, or merges work."""
import json
import os
import re
import urllib.request

REPOSITORIES = ("habich-web/RETRO-PLATFORM-FACTORY", "habich-web/RETRO-FPS-FACTORY")
BLOCKING = {"blocked", "needs-human", "do-not-merge"}
READY = {"agent-ready", "good first issue"}
WRITER_PREFIXES = ("multi-agent/issue-", "gemini/issue-", "fps-cpp-agent/issue-", "fps-agent/issue-")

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
            found.update(int(value) for value in re.findall(r"#([0-9]+)", line))
    return found

def allowed_paths(body):
    line = next((row.partition(":")[2].strip() for row in (body or "").splitlines()
                 if row.startswith("Agent allowed files:")), "")
    return tuple(sorted({part.strip() for part in line.split(",") if part.strip()}))

def select_one(repo, issues, pulls):
    active = any(p.get("state") == "open" and
                 p.get("head", {}).get("ref", "").startswith(WRITER_PREFIXES) for p in pulls)
    if active:
        return None, "paused: an agent PR is already open"
    open_numbers = {i["number"] for i in issues
                    if i.get("state") == "open" and "pull_request" not in i}
    candidates = []
    for issue in issues:
        if issue.get("state") != "open" or "pull_request" in issue:
            continue
        labels = {item["name"].lower() for item in issue.get("labels", [])}
        if labels & BLOCKING or not labels & READY:
            continue
        paths = allowed_paths(issue.get("body"))
        if not paths or dependency_numbers(issue.get("body")) & open_numbers:
            continue
        candidates.append((issue_priority(issue), 0 if "agent-ready" in labels else 1,
                           issue["number"], issue, paths))
    candidates.sort(key=lambda row: row[:3])
    for _, _, _, issue, paths in candidates:
        return issue, "eligible"
    return None, "no unblocked, scoped, approved task"

def main():
    summary = ["## Cross-factory development queue", "",
               "Read-only ranking: this workflow does not start an AI coder, assign issues, edit code, or merge PRs.", ""]
    for repo in REPOSITORIES:
        root = "https://api.github.com/repos/" + repo
        issues = github_pages(root + "/issues?state=open&per_page=100")
        pulls = github_pages(root + "/pulls?state=open&per_page=100")
        issue, status = select_one(repo, issues, pulls)
        summary.extend(["### " + repo, ""])
        if issue:
            paths = ", ".join(allowed_paths(issue.get("body")))
            summary.append("- NEXT: [#" + str(issue["number"]) + "](" + issue["html_url"] + ") " +
                           issue["title"] + " — allowed paths: " + paths)
        else:
            summary.append("- WAIT: " + status)
        summary.append("")
    output = os.environ.get("GITHUB_STEP_SUMMARY")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write("\n".join(summary) + "\n")
    print("\n".join(summary))

if __name__ == "__main__":
    main()
