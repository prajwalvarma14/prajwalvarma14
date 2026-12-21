"""Refresh the two marked sections of the profile. Requires only Python 3.10+."""

import argparse
import json
import os
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "prajwalvarma14"
REPO = f"{OWNER}/{OWNER}"
README = Path(__file__).resolve().parents[1] / "README.md"
BALLOT = "Classroom vote: "
CONSENT = "Count my vote and close this issue automatically."
TESTS = {
    "Save offline": (
        "Cut the connection after question two. Can the group finish and submit "
        "exactly once when the signal returns?"
    ),
    "Translate": (
        "Switch from English to Kannada or Hindi mid-question. Can the next student "
        "explain the task without losing the group’s answer?"
    ),
    "Take turns": (
        "Pass the phone after each answer. After three questions, ask each student "
        "which choice they made and why."
    ),
}


def api(path, *, data=None):
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = Request(f"https://api.github.com/{path}", headers=headers)
    if data is not None:
        request.method = "PATCH"
        request.add_header("Content-Type", "application/json")
        request.data = json.dumps(data).encode()
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def clean_title(title):
    # Allow plain text only inside the Markdown link, including for future PRs.
    title = re.sub(r":[\w+-]+:", " ", title)
    title = re.sub(r"[^a-zA-Z0-9 .,'()/#:+-]", " ", title).strip()
    title = re.sub(r"^(?:[a-z]+(?:\([^)]+\))?:|\([^)]+\))\s*", "", title)
    title = re.sub(r"\s*\(#\d+\)$", "", title)
    title = " ".join(title.split()) or "View pull request"
    return title[0].upper() + title[1:79] + ("…" if len(title) > 79 else "")


def contributions():
    query = urlencode({
        "q": f"is:pr is:public author:{OWNER} -user:{OWNER}",
        "sort": "updated", "order": "desc", "per_page": 3,
    })
    results = api(f"search/issues?{query}")
    if results["incomplete_results"]:
        raise RuntimeError("Incomplete GitHub search. Keeping the previous log.")
    rows = []
    for pr in results["items"]:
        repo = pr["repository_url"].removeprefix("https://api.github.com/repos/")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or repo.split("/")[0].lower() == OWNER:
            continue
        number = int(pr["number"])
        url = f"https://github.com/{repo}/pull/{number}"
        status = pr["state"].upper()
        if pr["pull_request"].get("merged_at"):
            status = "MERGED"
        elif status == "OPEN" and pr.get("draft"):
            status = "DRAFT"
        updated = date.fromisoformat(pr["updated_at"][:10]).strftime("%d %b %Y")
        issue = re.search(r"(?im)^\s*(?:closes|fixes|resolves)\s+#(\d+)\b", pr["body"] or "")
        trace = f"[Diff]({url}/files)"
        if issue:
            trace = f"[Issue {issue[1]}](https://github.com/{repo}/issues/{issue[1]}) → {trace}"
        rows.append(
            f"| `{status}`<br><sub>{updated}</sub> | [{clean_title(pr['title'])}]({url})"
            f"<br>{repo} · PR {number} · {trace} |"
        )
    if not rows:
        return "No public external pull requests yet."
    return "| Status | Recent external contributions |\n| :--- | :--- |\n" + "\n".join(rows)


def ballots():
    # Include closed issues so reruns and closely spaced submissions converge.
    choices = {BALLOT + choice: choice for choice in TESTS}
    latest = {}
    pending = []
    page = 1
    while True:
        issues = api(f"repos/{REPO}/issues?state=all&per_page=100&page={page}")
        for issue in issues:
            user = issue.get("user") or {}
            choice = choices.get(issue["title"])
            if "pull_request" in issue or user.get("type") != "User":
                continue
            if not choice or (issue["body"] or "").strip() != CONSENT:
                continue
            number = int(issue["number"])
            voter = user["id"]
            if voter not in latest or number > latest[voter][0]:
                latest[voter] = number, choice
            if issue["state"] == "open":
                pending.append(number)
        if len(issues) < 100:
            return Counter(choice for _, choice in latest.values()), pending
        page += 1


def classroom(counts):
    links = []
    for choice in TESTS:
        params = urlencode({"title": BALLOT + choice, "body": CONSENT})
        links.append(f"[{choice}](https://github.com/{REPO}/issues/new?{params})&nbsp;`{counts[choice]}`")
    peak = max(counts.values(), default=0)
    leaders = [choice for choice in TESTS if counts[choice] == peak]
    label = "All three tests"
    if peak:
        label = "Leading test" if len(leaders) == 1 else "Tied tests"
    tests = "\n\n".join(f"**{choice}** · {TESTS[choice]}" for choice in leaders)
    return (
        " · ".join(links)
        + "\n\n<sub>Submit a prefilled public issue. It closes automatically. "
        "Your latest vote counts. The top choice sets the test below.</sub>\n\n"
        f"<details>\n<summary><strong>{label}</strong> · How to try this in class</summary>\n\n"
        f"{tests}\n\n</details>"
    )


def replace_section(text, name, content):
    start, end = (f"<!-- {name}:{side} -->" for side in ("start", "end"))
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Expected one pair of {name} markers")
    left = text.index(start) + len(start)
    right = text.index(end, left)
    newline = "\r\n" if text.startswith("\r\n", left) else "\n"
    return text[:left] + newline + content.replace("\n", newline) + newline + text[right:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--close-votes", action="store_true", help="Close matching ballot issues on GitHub")
    args = parser.parse_args()
    original = README.read_bytes().decode("utf-8")
    counts, pending = ballots()
    updated = replace_section(original, "classroom", classroom(counts))
    if os.getenv("GITHUB_EVENT_NAME") != "issues":
        updated = replace_section(updated, "contributions", contributions())
    if updated != original:
        README.write_bytes(updated.encode("utf-8"))
    if args.close_votes:
        for number in pending:
            api(f"repos/{REPO}/issues/{number}", data={"state": "closed"})


if __name__ == "__main__":
    main()
