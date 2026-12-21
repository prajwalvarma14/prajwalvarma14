import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USERNAME = "prajwalvarma14"
NEWS_README_URL = f"https://raw.githubusercontent.com/{USERNAME}/ai-daily-news-digest/main/README.md"
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def fetch_url(url, headers=None):
    req_headers = {"User-Agent": "prajwalvarma14-profile-hud"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def gh_json(url):
    headers = {"Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    return json.loads(fetch_url(url, headers=headers))


def truncate(text, max_len):
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def get_external_prs(limit=5):
    q = f"author:{USERNAME}+type:pr+is:public+-user:{USERNAME}"
    url = f"https://api.github.com/search/issues?q={q}&sort=updated&order=desc&per_page={limit}"
    data = gh_json(url)
    prs = []
    for item in data.get("items", []):
        repo_url = item.get("repository_url", "")
        repo_name = "/".join(repo_url.rstrip("/").split("/")[-2:])
        number = item.get("number", "")
        title = truncate(item.get("title", ""), 48)
        state = item.get("state", "open")
        merged_at = (item.get("pull_request") or {}).get("merged_at")
        status = "MERGED" if merged_at else ("OPEN" if state == "open" else "CLOSED")

        # Best-effort check for approved review on open PRs
        if status == "OPEN":
            try:
                reviews_url = f"https://api.github.com/repos/{repo_name}/pulls/{number}/reviews"
                reviews = gh_json(reviews_url)
                if any(r.get("state") == "APPROVED" for r in reviews):
                    status = "APPROVED"
            except Exception:
                pass

        prs.append({
            "repo": f"{repo_name}#{number}",
            "title": title,
            "status": status,
        })
    return prs


def render_pr_radar_svg(prs):
    row_h = 34
    top_pad = 58
    bottom_pad = 22
    count = max(len(prs), 1)
    height = top_pad + count * row_h + bottom_pad
    width = 860
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    color_map = {
        "MERGED": ("#a855f7", "rgba(168,85,247,0.14)"),
        "APPROVED": ("#22c55e", "rgba(34,197,94,0.14)"),
        "OPEN": ("#00f0ff", "rgba(0,240,255,0.12)"),
        "CLOSED": ("#94a3b8", "rgba(148,163,184,0.12)"),
    }

    rows_svg = []
    if not prs:
        rows_svg.append(
            f'<text x="28" y="{top_pad + 22}" fill="#8b949e" font-size="13" font-family="ui-monospace,monospace">'
            'Scanning external open-source PRs...</text>'
        )
    else:
        for i, pr in enumerate(prs):
            y = top_pad + i * row_h
            fg, bg = color_map.get(pr["status"], color_map["OPEN"])
            repo = html.escape(pr["repo"])
            title = html.escape(pr["title"])
            status = html.escape(pr["status"])
            line_y = y + row_h - 6
            divider = (
                f'<line x1="24" y1="{line_y}" x2="{width - 24}" y2="{line_y}" '
                'stroke="#1b2633" stroke-width="1" />'
                if i < len(prs) - 1
                else ""
            )
            rows_svg.append(
                f'''
                <g>
                  <circle cx="30" cy="{y + 13}" r="3" fill="{fg}" />
                  <text x="44" y="{y + 17}" fill="#00f0ff" font-size="12.5" font-weight="600" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">{repo}</text>
                  <text x="285" y="{y + 17}" fill="#c9d1d9" font-size="12.5" font-family="ui-sans-serif,system-ui,-apple-system,sans-serif">{title}</text>
                  <rect x="{width - 122}" y="{y + 2}" width="96" height="21" rx="10.5" fill="{bg}" stroke="{fg}" stroke-opacity="0.55" stroke-width="1" />
                  <text x="{width - 74}" y="{y + 16.5}" text-anchor="middle" fill="{fg}" font-size="10.5" font-weight="700" letter-spacing="0.6" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">{status}</text>
                  {divider}
                </g>'''
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  <style>
    @keyframes pulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    .live-dot {{ animation: pulse 2s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12" fill="#090e15" stroke="#00f0ff" stroke-opacity="0.28" stroke-width="1.2" />
  <path d="M1 18 V12 Q1 1 12 1 H28" stroke="#ff2e88" stroke-width="2" stroke-linecap="round" />
  <path d="M{width - 28} {height - 1} H{width - 12} Q{width - 1} {height - 1} {width - 1} {height - 12} V{height - 18}" stroke="#00f0ff" stroke-width="2" stroke-linecap="round" />
  <circle class="live-dot" cx="28" cy="28" r="4.5" fill="#00f0ff" />
  <text x="42" y="32" fill="#f0f6fc" font-size="12" font-weight="700" letter-spacing="1.6" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">OPEN SOURCE PR RADAR // LIVE</text>
  <text x="{width - 24}" y="32" text-anchor="end" fill="#6e7681" font-size="10.5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">UPDATED {html.escape(updated)}</text>
  <line x1="24" y1="45" x2="{width - 24}" y2="45" stroke="#00f0ff" stroke-opacity="0.18" stroke-width="1" />
  {''.join(rows_svg)}
</svg>
'''


def get_top_ai_headline():
    try:
        md = fetch_url(NEWS_README_URL)
        # Match markdown links or bold headlines in the digest README
        for line in md.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("![") or line.startswith("<"):
                continue
            m = re.search(r"\[([^\]]{18,120})\]\(https?://[^)]+\)", line)
            if m:
                candidate = m.group(1).strip()
                if not any(skip in candidate.lower() for skip in ("archive", "readme", "setup", "license")):
                    return truncate(candidate, 78)
    except Exception:
        pass
    return "Daily AI briefing automated via Python + Groq + GitHub Actions"


def render_news_ticker_svg(headline):
    width = 860
    height = 54
    safe_headline = html.escape(headline)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  <style>
    @keyframes blink {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
    .signal {{ animation: blink 1.8s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10" fill="#090e15" stroke="#ff2e88" stroke-opacity="0.32" stroke-width="1.2" />
  <circle class="signal" cx="24" cy="27" r="3.5" fill="#ff2e88" />
  <text x="36" y="31" fill="#ff2e88" font-size="11" font-weight="700" letter-spacing="1.2" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">AI SIGNAL</text>
  <line x1="122" y1="15" x2="122" y2="39" stroke="#243040" stroke-width="1" />
  <text x="138" y="31" fill="#e6edf3" font-size="12.5" font-family="ui-sans-serif,system-ui,-apple-system,sans-serif">{safe_headline}</text>
  <text x="{width - 22}" y="31" text-anchor="end" fill="#00f0ff" font-size="11" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">DIGEST ↗</text>
</svg>
'''


def main():
    os.makedirs("assets", exist_ok=True)
    prs = []
    try:
        prs = get_external_prs(limit=5)
    except Exception as exc:
        print(f"PR fetch warning: {exc}")

    headline = get_top_ai_headline()

    with open("assets/pr-radar.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(render_pr_radar_svg(prs))

    with open("assets/news-ticker.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(render_news_ticker_svg(headline))

    print(f"Generated assets/pr-radar.svg ({len(prs)} PRs) and assets/news-ticker.svg")


if __name__ == "__main__":
    main()
