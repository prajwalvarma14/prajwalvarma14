"""Update the public pull request line without touching the rest of the profile."""

import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "prajwalvarma14"
README = Path(__file__).resolve().parents[1] / "README.md"
START = "<!-- contributions:start -->"
END = "<!-- contributions:end -->"


def fetch_contributions():
    query = urlencode({
        "q": f"is:pr is:public author:{OWNER} -user:{OWNER}",
        "sort": "updated", "order": "desc", "per_page": 3,
    })
    request = Request(f"https://api.github.com/search/issues?{query}")
    if token := os.getenv("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=20) as response:
        result = json.load(response)
    if result["incomplete_results"]:
        raise RuntimeError("Incomplete GitHub search. Keeping the previous contributions.")
    return result["items"]


def render_contributions(items):
    entries = []
    for pr in items:
        repo = pr["repository_url"].removeprefix("https://api.github.com/repos/")
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo):
            continue
        if repo.split("/")[0].lower() == OWNER or pr["user"]["login"].lower() != OWNER:
            continue

        status = {"open": "OPEN", "closed": "CLOSED"}[pr["state"]]
        if pr["pull_request"].get("merged_at"):
            status = "MERGED"
        elif status == "OPEN" and pr.get("draft"):
            status = "DRAFT"

        entries.append(
            f'<img src="./assets/pull-request.svg" width="16" alt="PR" />&nbsp;'
            f"<strong>{repo}</strong>&nbsp;#{int(pr['number'])}&nbsp;<code>{status}</code>"
        )
    if not entries:
        return ""
    return "<br>\n".join(entries)


def main():
    original = README.read_bytes().decode("utf-8")
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("Expected one pair of contribution markers")
    left = original.index(START) + len(START)
    right = original.index(END, left)
    newline = "\r\n" if original.startswith("\r\n", left) else "\n"
    content = render_contributions(fetch_contributions())
    updated = original[:left] + newline + content + newline + original[right:]
    if updated != original:
        README.write_bytes(updated.encode("utf-8"))


if __name__ == "__main__":
    main()
