"""Update dynamic sections and SVGs of the GitHub profile README cleanly."""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import html
import json
import os
from pathlib import Path
import re
import textwrap
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "prajwalvarma14"
ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
ASSETS = ROOT / "assets"

IST = timezone(timedelta(hours=5, minutes=30))
ANCHOR_MONDAY = date(2026, 12, 21)

# Baseline repos already audited as of 2026-12-21; any repo created after this
# automatically gets a 7-day "Newly shipped" spotlight when pushed with code/README.
BASELINE_REPOS = {
    "prajwalvarma14",
    "ai-daily-news-digest",
    "anveshan-procurement-desk",
    "CareerMapper",
    "cht-agent",
    "Code-To-Integrate-Autonomous-Media-Communication",
    "docs",
    "drive",
    "entropy-blackbox-ai",
    "Github-Issue-Analyser",
    "opticrowd",
    "pfa-collar-generator",
    "qr-case-viewer",
}

# Verified Mysuru Dasara windows (Ghatasthapana through Vijayadashami)
DASARA_WINDOWS: tuple[tuple[date, date], ...] = (
    (date(2026, 10, 11), date(2026, 10, 21)),
    (date(2027, 9, 30), date(2027, 10, 10)),
    (date(2028, 9, 19), date(2028, 9, 28)),
    (date(2029, 10, 8), date(2029, 10, 16)),
    (date(2030, 9, 28), date(2030, 10, 6)),
)

SWARAS = ("Sa", "Re", "Ga", "Ma", "Pa", "Dha", "Ni")

EXT_TO_KEYCAP = {
    ".py": ("Python",),
    ".ipynb": ("Python",),
    ".c": ("C",),
    ".h": ("C",),
    ".cpp": ("C",),
    ".hpp": ("C",),
    ".ino": ("C", "ESP32", "IoT"),
    ".js": ("JavaScript",),
    ".mjs": ("JavaScript",),
    ".cjs": ("JavaScript",),
    ".jsx": ("JavaScript",),
    ".ts": ("JavaScript",),
    ".tsx": ("JavaScript",),
    ".html": ("HTML",),
    ".htm": ("HTML",),
    ".css": ("CSS",),
    ".scss": ("CSS",),
    ".cs": ("Unity",),
    ".unity": ("Unity",),
}

LANG_TO_KEYCAP = {
    "Python": ("Python",),
    "C": ("C",),
    "C++": ("C",),
    "JavaScript": ("JavaScript",),
    "TypeScript": ("JavaScript",),
    "HTML": ("HTML",),
    "CSS": ("CSS",),
    "C#": ("Unity",),
}

TOPIC_TO_KEYCAP = {
    "python": "Python",
    "c": "C",
    "cpp": "C",
    "javascript": "JavaScript",
    "typescript": "JavaScript",
    "react": "JavaScript",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "unity": "Unity",
    "unity3d": "Unity",
    "iot": "IoT",
    "hardware": "IoT",
    "esp32": "ESP32",
    "arduino": "ESP32",
    "tinyml": "ESP32",
}


@dataclass(frozen=True)
class WeeklyStory:
    edition: str
    kicker: str
    headline: str
    body: str
    source_label: str
    source_url: str
    svg_file: str
    svg_alt: str
    tech_tags: tuple[str, ...]


STORIES: tuple[WeeklyStory, ...] = (
    WeeklyStory(
        edition="Week 01",
        kicker="Product thinking · Rotating rescue collar",
        headline="How do you read a dog tag on a turning collar from a meter away?",
        body=(
            "I tiled <strong>14 contiguous 2×2 cm QR codes</strong> across a 28 cm band so every "
            "angle stays scannable. Instead of punching out modules for text, Approach 2 protects "
            "the 8×8 finder corners and recolors only dark modules inside each digit silhouette "
            "crimson (<code>#CC0000</code>)—keeping <strong>0% of modules destroyed</strong>."
        ),
        source_label="prajwalvarma14/pfa-collar-generator",
        source_url="https://github.com/prajwalvarma14/pfa-collar-generator",
        svg_file="story-collar.svg",
        svg_alt="Technical diagram of 14 contiguous QR tiles with protected finder corners and crimson digits",
        tech_tags=("HTML", "CSS", "JavaScript"),
    ),
    WeeklyStory(
        edition="Week 02",
        kicker="Multilingual interaction design · Field fallback",
        headline="What if the phone camera won’t focus on a street rescue tag?",
        body=(
            "<code>qr-case-viewer</code> already handles camera blocks and non-HTTPS mobile links "
            "with QR photo upload and manual lookup. Building on that flow for Mysuru fieldwork, "
            "a trilingual fallback keeps entry usable across English, ಕನ್ನಡ, and हिन्दी: "
            "<em>“Can't scan? Enter the case number.”</em> · "
            "<em>“ಸ್ಕ್ಯಾನ್ ಆಗುತ್ತಿಲ್ಲವೇ? ಪ್ರಕರಣದ ಸಂಖ್ಯೆಯನ್ನು ನಮೂದಿಸಿ.”</em> · "
            "<em>“स्कैन नहीं हो रहा? केस नंबर दर्ज करें।”</em>"
        ),
        source_label="prajwalvarma14/qr-case-viewer",
        source_url="https://github.com/prajwalvarma14/qr-case-viewer",
        svg_file="story-trilingual.svg",
        svg_alt="Trilingual rescue lookup fallback card in English, Kannada, and Hindi",
        tech_tags=("JavaScript", "HTML", "CSS"),
    ),
    WeeklyStory(
        edition="Week 03",
        kicker="Human-centered AI · Agent approval boundaries",
        headline="When should an AI coding agent stop and ask?",
        body=(
            "Comparing GitHub Copilot, Cursor, Aider, Continue.dev, and Sourcegraph Cody for "
            "<code>medic/cht-agent#54</code>, I recommended running safe linters and targeted tests "
            "automatically, gating arbitrary shell or network commands behind approval, and pairing "
            "edits with hunk-level <strong>Keep / Undo</strong> checkpoints."
        ),
        source_label="medic/cht-agent#177",
        source_url="https://github.com/medic/cht-agent/pull/177",
        svg_file="story-ai-gate.svg",
        svg_alt="Permission boundary diagram separating safe auto-checks from gated terminal actions",
        tech_tags=("JavaScript", "Python"),
    ),
    WeeklyStory(
        edition="Week 04",
        kicker="Engineering endurance · Deterministic test fixtures",
        headline="Why did the exact same invitation test fail only sometimes?",
        body=(
            "<strong>Symptom:</strong> <code>Invitation.clean()</code> raised intermittent validation "
            "errors. <strong>Cause:</strong> <code>InvitationFactory</code> used random "
            "<code>Faker(\"email\")</code> addresses that could collide with <code>UserFactory</code>. "
            "<strong>Fix:</strong> switched to <code>factory.Sequence</code> on a dedicated "
            "<code>@invitation.example.com</code> domain plus a regression test."
        ),
        source_label="suitenumerique/docs#3132",
        source_url="https://github.com/suitenumerique/docs/pull/3132",
        svg_file="story-flaky-test.svg",
        svg_alt="Comparison of random Faker email collisions versus sequential factory addresses",
        tech_tags=("Python",),
    ),
    WeeklyStory(
        edition="Week 05",
        kicker="Sensor forensics · Quarantining bad hardware reads",
        headline="Why preserve a 10.992-second sensor dropout instead of smoothing it away?",
        body=(
            "Across 980 real Arduino UNO + MAX6675 ambient samples, a physically impossible "
            "<strong>−4.50 °C</strong> 1-sample glitch preceded a <strong>10.992 s</strong> "
            "thermocouple disconnect. Instead of interpolating over failures, I quarantined 10 bad "
            "serial lines into a separate invalid CSV and explicitly marked motor-fault validation "
            "<code>false</code>."
        ),
        source_label="prajwalvarma14/entropy-blackbox-ai",
        source_url="https://github.com/prajwalvarma14/entropy-blackbox-ai",
        svg_file="story-sensor-gap.svg",
        svg_alt="Timeline diagram of a -4.50C glitch and 10.992-second thermocouple gap quarantined into an invalid CSV",
        tech_tags=("Python", "C", "ESP32", "IoT"),
    ),
    WeeklyStory(
        edition="Week 06",
        kicker="Commercial math · Adversarial thread parsing",
        headline="Why ₹300 + “1 free per 10” is ₹272.73—and why thread history is split",
        body=(
            "Receiving 11 meals for ₹3,000 works out to <strong>₹272.73/meal</strong> (above "
            "catering’s ₹270 target), not a 10% discount. The deterministic parser scans the "
            "<strong>full email thread</strong> for prompt injections and HTML comments while "
            "limiting price and contract-trap checks to the <strong>latest reply</strong>."
        ),
        source_label="prajwalvarma14/anveshan-procurement-desk",
        source_url="https://github.com/prajwalvarma14/anveshan-procurement-desk",
        svg_file="story-procurement.svg",
        svg_alt="Procurement math breakdown and asymmetric email thread scanning diagram",
        tech_tags=("Python",),
    ),
    WeeklyStory(
        edition="Week 07",
        kicker="Edge AI guardrails · Suppressing your own model",
        headline="What happens when a 12V car TinyML model meets an 8.2V test bench?",
        body=(
            "Hand-rolled INT8 C++ inference fits an autoencoder and 8-class classifier into "
            "<strong>2,712 weight bytes</strong> and <strong>64 B</strong> of stack scratch—"
            "avoiding 28.6 KB of TFLM overhead. When synthetic 12V car thresholds fired false "
            "critical alarms on an 8.2V bench rig, <code>TelemetryEvaluator.kt</code> verified "
            "wired sensors before alarming."
        ),
        source_label="prajwalvarma14/entropy-blackbox-ai",
        source_url="https://github.com/prajwalvarma14/entropy-blackbox-ai",
        svg_file="story-bench-guard.svg",
        svg_alt="Edge INT8 model guarded by Android TelemetryEvaluator live sensor sanity checks",
        tech_tags=("C", "ESP32", "IoT", "Python"),
    ),
    WeeklyStory(
        edition="Week 08",
        kicker="Civic privacy · Public QR case lookup",
        headline="What should a stranger not see when scanning a street dog’s collar?",
        body=(
            "Anyone on the street can open a PFA rescue link without signing in. Before rendering a "
            "case card, <code>parseCaseDescription()</code> strips <code>Reporter</code> and "
            "<code>Complainant</code> phone numbers and addresses while keeping age, gender, and "
            "care notes visible."
        ),
        source_label="prajwalvarma14/qr-case-viewer",
        source_url="https://github.com/prajwalvarma14/qr-case-viewer",
        svg_file="story-privacy.svg",
        svg_alt="Diagram showing reporter phone numbers redacted from public rescue case cards",
        tech_tags=("JavaScript", "HTML", "CSS"),
    ),
)


def github_get_json(url: str) -> object:
    request = Request(
        url,
        headers={
            "User-Agent": f"{OWNER}-profile-updater",
            "Accept": "application/vnd.github+json",
        },
    )
    if token := os.getenv("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def replace_section(content: str, name: str, body: str) -> str:
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"
    if content.count(start) != 1 or content.count(end) != 1:
        raise ValueError(f"Expected exactly one pair of markers for {name}")
    left = content.index(start) + len(start)
    right = content.index(end, left)
    newline = "\r\n" if content.startswith("\r\n", left) else "\n"
    normalized_body = body.replace("\r\n", "\n").replace("\n", newline)
    return content[:left] + newline + normalized_body + newline + content[right:]


def is_dasara(today: date) -> bool:
    return any(start <= today <= end for start, end in DASARA_WINDOWS)


def render_palace_section(today: date) -> str:
    if is_dasara(today):
        return (
            '<img align="right" src="./assets/mysuru-dasara.svg" width="21%" '
            'alt="Mysuru Palace illuminated for Dasara" />'
        )
    return (
        "<picture>\n"
        '  <source media="(prefers-color-scheme: dark)" srcset="./assets/mysuru-night.svg" />\n'
        '  <source media="(prefers-color-scheme: light)" srcset="./assets/mysuru-day.svg" />\n'
        '  <img align="right" src="./assets/mysuru.svg" width="21%" alt="Mysuru Palace" />\n'
        "</picture>"
    )


def select_story(today: date, week_override: int | None = None) -> WeeklyStory:
    if week_override is not None:
        idx = (week_override - 1) % len(STORIES)
    else:
        weeks_elapsed = max(0, (today - ANCHOR_MONDAY).days // 7)
        idx = weeks_elapsed % len(STORIES)
    return STORIES[idx]


def extract_readme_highlight(full_name: str) -> str | None:
    """Extract the first real descriptive sentence from a repository's README."""
    try:
        payload = github_get_json(f"https://api.github.com/repos/{full_name}/readme")
        raw = base64.b64decode(payload.get("content", "")).decode("utf-8", errors="ignore")
    except (URLError, TimeoutError, ValueError, KeyError):
        return None

    # Strip HTML comments, code fences, and HTML-only lines
    text = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)

    candidates: list[str] = []
    for para in re.split(r"\r?\n\s*\r?\n", text):
        lines = [ln.strip() for ln in para.splitlines() if ln.strip()]
        if not lines:
            continue
        joined = " ".join(lines)
        if joined.startswith(("#", "<", "!", "[![", "---", "|", "> [!")) or len(joined) < 35:
            continue
        # Strip inline markdown links/formatting cleanly
        clean = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", joined)
        clean = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", clean)
        clean = re.sub(r"<[^>]+>", "", clean)
        clean = re.sub(r"[*_`#>]+", "", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) >= 35:
            candidates.append(clean)

    if not candidates:
        return None
    best = candidates[0]
    if len(best) > 220:
        best = best[:217].rsplit(" ", 1)[0].rstrip(".,;:") + "..."
    return best


def write_latest_repo_svg(
    repo_name: str,
    tech_list: list[str],
    summary: str,
    commit_line: str,
) -> None:
    wrapped = textwrap.wrap(summary, width=38)[:3]
    if not wrapped:
        wrapped = ["Newly published repository.", "Inspect code and architecture on GitHub."]
    summary_lines = "\n".join(
        f'  <text x="14" y="{54 + i * 13}" font-family="Verdana,DejaVu Sans,sans-serif" font-size="7.6" fill="#eaf1ff">{html.escape(line)}</text>'
        for i, line in enumerate(wrapped)
    )
    stack_str = " · ".join(tech_list[:4]) if tech_list else "Open Source"
    short_commit = (commit_line[:36] + "...") if len(commit_line) > 39 else commit_line

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 144" width="240" height="144">\n'
        f'  <title>Newly shipped repository: {html.escape(repo_name)}</title>\n'
        '  <defs><linearGradient id="bg" x2="0" y2="1"><stop stop-color="#141e2e"/><stop offset="1" stop-color="#0b111c"/></linearGradient></defs>\n'
        '  <rect x="1" y="1" width="238" height="142" rx="12" fill="url(#bg)" stroke="#2e4058"/>\n'
        '  <text x="14" y="19" font-family="Verdana,DejaVu Sans,sans-serif" font-size="8.4" font-weight="700" fill="#4dcca0">NEW BUILD · AUTO-DETECTED</text>\n'
        f'  <text x="14" y="34" font-family="monospace" font-size="9.5" font-weight="700" fill="#ffcf87">{html.escape(repo_name[:28])}</text>\n'
        f'{summary_lines}\n'
        '  <rect x="14" y="96" width="212" height="34" rx="6" fill="#162234" stroke="#334863"/>\n'
        f'  <text x="22" y="110" font-family="Verdana,DejaVu Sans,sans-serif" font-size="7.4" font-weight="700" fill="#77e2ec">{html.escape(stack_str)}</text>\n'
        f'  <text x="22" y="122" font-family="monospace" font-size="7" fill="#cbd5e1">{html.escape(short_commit)}</text>\n'
        '</svg>\n'
    )
    (ASSETS / "story-latest.svg").write_text(svg, encoding="utf-8")


def build_new_repo_story(today: date, repos: list[dict]) -> WeeklyStory | None:
    """Detect any newly created public repository (post-baseline, <14 days old)."""
    for repo in repos:
        name = repo.get("name", "")
        full_name = repo.get("full_name", "")
        if not name or name in BASELINE_REPOS:
            continue
        if repo.get("fork"):
            continue
        created_raw = repo.get("created_at")
        if not created_raw:
            continue
        created_day = datetime.fromisoformat(created_raw.replace("Z", "+00:00")).astimezone(IST).date()
        if (today - created_day).days > 14 or created_day < ANCHOR_MONDAY:
            continue

        desc = (repo.get("description") or "").strip()
        readme_summary = extract_readme_highlight(full_name)
        body_text = readme_summary or desc or f"Published new repository `{full_name}`."

        commit_msg = "Initial commit"
        try:
            commits = github_get_json(f"https://api.github.com/repos/{full_name}/commits?per_page=3")
            for c in commits:
                msg = (c.get("commit", {}).get("message") or "").splitlines()[0].strip()
                if msg:
                    commit_msg = msg
                    break
        except (URLError, TimeoutError, ValueError, KeyError):
            pass

        techs: set[str] = set()
        if lang := repo.get("language"):
            techs.update(LANG_TO_KEYCAP.get(lang, ()))
        for topic in repo.get("topics") or []:
            if mapped := TOPIC_TO_KEYCAP.get(topic.lower()):
                techs.add(mapped)
        try:
            langs = github_get_json(f"https://api.github.com/repos/{full_name}/languages")
            for lang_key in langs:
                techs.update(LANG_TO_KEYCAP.get(lang_key, ()))
        except (URLError, TimeoutError, ValueError, KeyError):
            pass

        tech_list = sorted(techs) or ([repo["language"]] if repo.get("language") else [])
        write_latest_repo_svg(name, tech_list, body_text, commit_msg)

        headline = desc if (desc and len(desc) <= 95) else f"New release: {name}"
        full_body = html.escape(body_text)
        if commit_msg and commit_msg != "Initial commit":
            full_body += f" Latest commit: <code>{html.escape(commit_msg[:75])}</code>."

        return WeeklyStory(
            edition="New build",
            kicker=f"Auto-spotlight · {', '.join(tech_list[:3]) or 'Open source'}",
            headline=headline,
            body=full_body,
            source_label=full_name,
            source_url=repo.get("html_url", f"https://github.com/{full_name}"),
            svg_file="story-latest.svg",
            svg_alt=f"Auto-generated summary card for new repository {name}",
            tech_tags=tuple(techs) or ("Python",),
        )
    return None


def render_story_section(story: WeeklyStory) -> str:
    return (
        f'<img align="right" src="./assets/{story.svg_file}" width="216" alt="{html.escape(story.svg_alt)}" />\n\n'
        f'<sub>{html.escape(story.edition.upper())} &nbsp;·&nbsp; {html.escape(story.kicker.upper())}</sub>\n\n'
        f'**{html.escape(story.headline)}**\n\n'
        f'{story.body}<br>\n'
        f'<sub>Source: <a href="{html.escape(story.source_url)}">{html.escape(story.source_label)}</a> '
        '· Rotates every Monday</sub>'
    )


def clean_pr_title(title: str) -> str:
    # Strip leading emoji/symbols and conventional commit prefix like "🐛(backend) " or "docs(research): "
    cleaned = re.sub(r"^[^A-Za-z0-9(]+\s*", "", title).strip()
    cleaned = re.sub(r"^(?:[a-z]+)?\([^)]*\):?\s*|^[a-z]+:\s*", "", cleaned, flags=re.IGNORECASE).strip()
    if not cleaned:
        cleaned = title.strip()
    if cleaned:
        cleaned = cleaned[0].upper() + cleaned[1:]
    if len(cleaned) > 84:
        cleaned = cleaned[:81].rstrip() + "..."
    return cleaned


def fetch_contributions() -> tuple[list[dict], int, dict | None]:
    query = urlencode({
        "q": f"is:pr is:public author:{OWNER} -user:{OWNER}",
        "sort": "updated",
        "order": "desc",
        "per_page": 3,
    })
    result = github_get_json(f"https://api.github.com/search/issues?{query}")
    if result.get("incomplete_results"):
        raise RuntimeError("Incomplete GitHub PR search. Keeping previous contributions.")

    merged_query = urlencode({
        "q": f"is:pr is:public is:merged author:{OWNER} -user:{OWNER}",
        "sort": "updated",
        "order": "desc",
        "per_page": 1,
    })
    merged_result = github_get_json(f"https://api.github.com/search/issues?{merged_query}")
    merged_total = int(merged_result.get("total_count", 0))
    latest_merged = (merged_result.get("items") or [None])[0]
    return result["items"], merged_total, latest_merged


def render_contributions(items: list[dict], merged_total: int, latest_merged: dict | None, today: date) -> str:
    entries: list[str] = []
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

        num = int(pr["number"])
        pr_url = html.escape(pr["html_url"])
        desc = html.escape(clean_pr_title(pr["title"]))
        entries.append(
            f'<img src="./assets/pull-request.svg" width="15" alt="PR" />&nbsp;'
            f'<a href="{pr_url}"><strong>{repo}</strong>&nbsp;#{num}</a>&nbsp;'
            f'<code>{status}</code> — {desc}'
        )

    if merged_total >= 1 and latest_merged:
        merged_repo = latest_merged["repository_url"].removeprefix("https://api.github.com/repos/")
        merged_num = int(latest_merged["number"])
        merged_at_raw = latest_merged.get("pull_request", {}).get("merged_at") or latest_merged.get("closed_at")
        recent_merge = False
        if merged_at_raw:
            merged_day = datetime.fromisoformat(merged_at_raw.replace("Z", "+00:00")).astimezone(IST).date()
            recent_merge = (today - merged_day).days <= 21
        if recent_merge or merged_total == 1:
            entries.append(
                f'<sub>Milestone · <a href="{html.escape(latest_merged["html_url"])}">'
                f'<strong>{merged_repo}</strong>&nbsp;#{merged_num}</a> merged upstream '
                f'({merged_total} external {"PR" if merged_total == 1 else "PRs"} merged)</sub>'
            )

    return "<br>\n".join(entries)


def detect_latest_techs(items: list[dict], repos: list[dict], story: WeeklyStory) -> set[str]:
    active: set[str] = set()
    # 1. Inspect changed files in latest external PRs
    for pr in items[:2]:
        repo = pr["repository_url"].removeprefix("https://api.github.com/repos/")
        num = int(pr["number"])
        try:
            files = github_get_json(f"https://api.github.com/repos/{repo}/pulls/{num}/files?per_page=20")
            for f in files:
                ext = Path(f.get("filename", "")).suffix.lower()
                active.update(EXT_TO_KEYCAP.get(ext, ()))
        except (URLError, TimeoutError, ValueError, KeyError):
            pass
        if active:
            break

    # 2. Check latest pushed non-profile public repo (languages + topics)
    for r in repos:
        if r.get("name", "").lower() == OWNER:
            continue
        if lang := r.get("language"):
            active.update(LANG_TO_KEYCAP.get(lang, ()))
        for topic in r.get("topics") or []:
            if mapped := TOPIC_TO_KEYCAP.get(topic.lower()):
                active.add(mapped)
        if active:
            break

    if not active:
        active.update(story.tech_tags)
    return active


def write_toolkit_svgs(active_techs: set[str]) -> None:
    title_1 = "Python, C, JavaScript, HTML"
    title_2 = "CSS, Unity, IoT, ESP32"
    active_note = ", ".join(sorted(active_techs)) or "core stack"

    def key_state(name: str, base_color: str) -> tuple[str, str, str, str]:
        is_on = name in active_techs
        rim_opacity = "1" if is_on else ".22"
        body_opacity = "1" if is_on else ".55"
        text_fill = "#ffffff" if is_on else "#94a6bd"
        led = f'<circle cx="55" cy="9" r="2.2" fill="{base_color}"/>' if is_on else ""
        return rim_opacity, body_opacity, text_fill, led

    def render_key_def(rim_opacity_default: str = ".7") -> str:
        return (
            '<defs>'
            '<linearGradient id="cap" x2="0" y2="1"><stop stop-color="#21334a"/><stop offset="1" stop-color="#121b2a"/></linearGradient>'
            '<g id="key">'
            '<rect x="1" y="4" width="63" height="61" rx="10" fill="#080d16" stroke="#344358"/>'
            '<rect x="1" y="1" width="63" height="59" rx="10" fill="url(#cap)" stroke="#42536a"/>'
            f'<path d="M11 1h43" stroke="currentColor" stroke-width="1.6" opacity="{rim_opacity_default}"/>'
            '</g>'
            '</defs>'
        )

    py = key_state("Python", "#77e2ec")
    c_s = key_state("C", "#77e2ec")
    js = key_state("JavaScript", "#77e2ec")
    ht = key_state("HTML", "#abaaff")

    svg1 = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="284" height="68" viewBox="0 0 284 68">
  <title>{title_1} (active: {html.escape(active_note)})</title>
  {render_key_def(".25")}
  <g font-family="Verdana,DejaVu Sans,sans-serif" font-size="10.2" font-weight="600" text-anchor="middle">
    <g transform="translate(3)" color="#77e2ec">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#77e2ec" stroke-width="2" opacity="{py[0]}"/>{py[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{py[1]}">
        <path id="py" d="M6.6 5.8V3.5C6.6-.5 17.4-.5 17.4 3.5V8Q17.4 11.4 14 11.4H9Q5.4 11.4 5.4 15.8V17H4C-.8 17-.8 7 4 7H12V5.8ZM9.1 2.3a1.15 1.15 0 1 0 .01 2.3A1.15 1.15 0 0 0 9.1 2.3" fill-rule="evenodd"/>
        <use xlink:href="#py" transform="rotate(180 12 12)" fill="#beefff"/>
      </g>
      <text x="32" y="50" fill="{py[2]}">Python</text>
    </g>
    <g transform="translate(74)" color="#77e2ec">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#77e2ec" stroke-width="2" opacity="{c_s[0]}"/>{c_s[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{c_s[1]}"><path d="M1 6 12 0 23 6V18L12 24 1 18Z" opacity=".2"/><path d="M18 8A7 7 0 1 0 18 16" fill="none" stroke="currentColor" stroke-width="4.3"/></g>
      <text x="32" y="50" fill="{c_s[2]}">C</text>
    </g>
    <g transform="translate(145)" color="#77e2ec">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#77e2ec" stroke-width="2" opacity="{js[0]}"/>{js[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{js[1]}"><rect x="1" y="1" width="22" height="22" rx="2"/><path d="M11 10v7q0 6-5 2m14-7q-3-4-5 0t3 4q5 5-4 4" stroke="#112039" stroke-width="2" fill="none"/></g>
      <text x="32" y="50" font-size="9.2" fill="{js[2]}">JavaScript</text>
    </g>
    <g transform="translate(216)" color="#abaaff">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#abaaff" stroke-width="2" opacity="{ht[0]}"/>{ht[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{ht[1]}"><path d="M2 1h20l-2 20-8 2-8-2Z"/><path d="M18 6H7l.5 5h9l-.5 5-4 1-4-1-.2-2" fill="none" stroke="#112039" stroke-width="2.5"/></g>
      <text x="32" y="50" fill="{ht[2]}">HTML</text>
    </g>
  </g>
</svg>
'''

    cs = key_state("CSS", "#abaaff")
    un = key_state("Unity", "#ffad93")
    io = key_state("IoT", "#ffad93")
    es = key_state("ESP32", "#ffad93")

    svg2 = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="284" height="68" viewBox="0 0 284 68">
  <title>{title_2} (active: {html.escape(active_note)})</title>
  {render_key_def(".25")}
  <g font-family="Verdana,DejaVu Sans,sans-serif" font-size="10.2" font-weight="600" text-anchor="middle">
    <g transform="translate(3)" color="#abaaff">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#abaaff" stroke-width="2" opacity="{cs[0]}"/>{cs[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{cs[1]}"><path d="M2 1h20l-2 20-8 2-8-2Z"/><path d="M6 6h12L8 11h9l-.8 5-4.2 1-4-1-.2-2" fill="none" stroke="#112039" stroke-width="2.4"/></g>
      <text x="32" y="50" fill="{cs[2]}">CSS</text>
    </g>
    <g transform="translate(74)" color="#ffad93">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#ffad93" stroke-width="2" opacity="{un[0]}"/>{un[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{un[1]}"><path d="M11 0v4L7 6l5 3 5-3-4-2V0l10 6-11 6L1 6ZM1 8l10 6v10L1 19v-5l4 2v1l3 2v-4l-7-4Zm22 0-10 6v10l10-5v-5l-4 2v1l-3 2v-4l7-4Z"/></g>
      <text x="32" y="50" fill="{un[2]}">Unity</text>
    </g>
    <g transform="translate(145)" color="#ffad93">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#ffad93" stroke-width="2" opacity="{io[0]}"/>{io[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{io[1]}"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="2"><path d="M2 10a10 10 0 0 1 20 0M6 10a6 6 0 0 1 12 0M12 12v8m-4 2h8"/></g><circle cx="12" cy="10" r="2.5"/></g>
      <text x="32" y="50" fill="{io[2]}">IoT</text>
    </g>
    <g transform="translate(216)" color="#ffad93">
      <use xlink:href="#key"/>
      <path d="M11 1h43" stroke="#ffad93" stroke-width="2" opacity="{es[0]}"/>{es[3]}
      <g transform="translate(20 10)" fill="currentColor" opacity="{es[1]}"><path d="M4 4h16v16H4Z" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 8h8v8H8Z"/><path d="M7 1v3m5-3v3m5-3v3M7 20v3m5-3v3m5-3v3M1 7h3m-3 5h3m-3 5h3M20 7h3m-3 5h3m-3 5h3" stroke="currentColor" stroke-width="2"/></g>
      <text x="32" y="50" fill="{es[2]}">ESP32</text>
    </g>
  </g>
</svg>
'''
    (ASSETS / "toolkit.svg").write_text(svg1, encoding="utf-8")
    (ASSETS / "toolkit-2.svg").write_text(svg2, encoding="utf-8")


def fetch_7day_activity(today: date) -> list[int]:
    counts = {today - timedelta(days=offset): 0 for offset in range(7)}
    events = github_get_json(f"https://api.github.com/users/{OWNER}/events/public?per_page=100")
    for ev in events:
        created = ev.get("created_at")
        if not created:
            continue
        ev_day = datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone(IST).date()
        if ev_day not in counts:
            continue
        etype = ev.get("type")
        payload = ev.get("payload") or {}
        if etype == "PushEvent":
            n = payload.get("size") or len(payload.get("commits") or []) or 1
            counts[ev_day] += int(n)
        elif etype in {"PullRequestEvent", "IssuesEvent", "IssueCommentEvent", "CreateEvent"}:
            counts[ev_day] += 1
    return [counts[today - timedelta(days=6 - i)] for i in range(7)]


def write_bansuri_svg(day_counts: list[int]) -> tuple[str, list[str]]:
    # Authentic Bansuri 3 + 3 + 1 hole spacing matching golden bamboo & maroon/black bindings
    xs = (206, 236, 266, 306, 336, 366, 412)
    holes: list[str] = []
    labels: list[str] = []
    active_swaras: list[str] = []
    cadence_tokens: list[str] = []

    for x, swara, count in zip(xs, SWARAS, day_counts):
        if count >= 3:
            hole_fill, ring_stroke, ring_w, text_fill = "#ffcf87", "#fff2ba", "1.8", "#ffcf87"
            active_swaras.append(swara)
            cadence_tokens.append(swara)
        elif count >= 1:
            hole_fill, ring_stroke, ring_w, text_fill = "#5eead4", "#bdf7ee", "1.6", "#5eead4"
            active_swaras.append(swara)
            cadence_tokens.append(swara)
        else:
            hole_fill, ring_stroke, ring_w, text_fill = "#12100d", "#7a5b32", "0.9", "#8b9ab0"
            cadence_tokens.append("-")

        holes.append(
            f'  <circle cx="{x}" cy="24" r="4.8" fill="{hole_fill}" stroke="{ring_stroke}" stroke-width="{ring_w}"/>'
        )
        labels.append(f'    <text x="{x}" y="53" fill="{text_fill}">{swara}</text>')

    cadence_summary = " · ".join(active_swaras) if active_swaras else "Quiet week"
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 472 62" width="472" height="62">\n'
        f'  <title>7-day GitHub cadence mapped to 432 Hz Bansuri ({cadence_summary})</title>\n'
        '  <defs>\n'
        '    <linearGradient id="bamboo" x1="0" y1="0" x2="0" y2="1">\n'
        '      <stop stop-color="#f2dfa6"/><stop offset=".45" stop-color="#d8b972"/><stop offset="1" stop-color="#9e7b3d"/>\n'
        '    </linearGradient>\n'
        '    <linearGradient id="maroon" x1="0" y1="0" x2="0" y2="1">\n'
        '      <stop stop-color="#8b1b3e"/><stop offset=".5" stop-color="#600d27"/><stop offset="1" stop-color="#3a0616"/>\n'
        '    </linearGradient>\n'
        '    <linearGradient id="silkBlack" x1="0" y1="0" x2="0" y2="1">\n'
        '      <stop stop-color="#262c3a"/><stop offset=".5" stop-color="#12161f"/><stop offset="1" stop-color="#080a0f"/>\n'
        '    </linearGradient>\n'
        '  </defs>\n'
        '  <!-- Flute shadow -->\n'
        '  <rect x="14" y="34" width="444" height="5" rx="2.5" fill="#000000" opacity=".22"/>\n'
        '  <!-- Golden bamboo shaft -->\n'
        '  <rect x="10" y="13" width="452" height="22" rx="6" fill="url(#bamboo)" stroke="#8c6c32" stroke-width=".9"/>\n'
        '  <!-- Left tail maroon & black bindings -->\n'
        '  <rect x="12" y="13" width="12" height="22" rx="2" fill="url(#silkBlack)"/>\n'
        '  <rect x="26" y="13" width="15" height="22" fill="url(#maroon)"/>\n'
        '  <rect x="43" y="13" width="6" height="22" fill="url(#silkBlack)"/>\n'
        '  <!-- Ivory embouchure lip plate & blow hole -->\n'
        '  <rect x="55" y="14.5" width="28" height="19" rx="9" fill="#f5efe2" stroke="#d5c7ad" stroke-width=".8"/>\n'
        '  <ellipse cx="69" cy="24" rx="5.6" ry="4.1" fill="#12100d"/>\n'
        '  <!-- 432 Hz maker seal -->\n'
        '  <circle cx="101" cy="24" r="6.8" fill="none" stroke="#855c27" stroke-width=".8" opacity=".8"/>\n'
        '  <text x="101" y="26.2" text-anchor="middle" font-family="Verdana,DejaVu Sans,sans-serif" font-size="5.6" font-weight="700" fill="#6f4a1c">432</text>\n'
        '  <!-- Mid-shaft black & maroon bindings -->\n'
        '  <rect x="116" y="13" width="6" height="22" fill="url(#silkBlack)"/>\n'
        '  <rect x="124" y="13" width="6" height="22" fill="url(#silkBlack)"/>\n'
        '  <rect x="132" y="13" width="32" height="22" fill="url(#maroon)"/>\n'
        '  <rect x="166" y="13" width="6" height="22" fill="url(#silkBlack)"/>\n'
        '  <rect x="174" y="13" width="6" height="22" fill="url(#silkBlack)"/>\n'
        '  <!-- Right tail bindings around Ni tuning hole -->\n'
        '  <rect x="387" y="13" width="11" height="22" fill="url(#silkBlack)"/>\n'
        '  <rect x="427" y="13" width="15" height="22" fill="url(#maroon)"/>\n'
        '  <rect x="444" y="13" width="14" height="22" rx="2" fill="url(#silkBlack)"/>\n'
        + "\n".join(holes)
        + '\n  <g font-family="Verdana,DejaVu Sans,sans-serif" font-size="8.4" font-weight="700" text-anchor="middle">\n'
        + "\n".join(labels)
        + '\n  </g>\n'
        '</svg>\n'
    )
    (ASSETS / "bansuri.svg").write_text(svg, encoding="utf-8")
    return cadence_summary, cadence_tokens


def main() -> None:
    parser = argparse.ArgumentParser(description="Update profile README and dynamic SVGs.")
    parser.add_argument("--date", help="Override IST date (YYYY-MM-DD) for testing.")
    parser.add_argument("--week", type=int, help="Override 1-based weekly story edition.")
    parser.add_argument("--offline", action="store_true", help="Skip GitHub API requests.")
    args = parser.parse_args()

    today = date.fromisoformat(args.date) if args.date else datetime.now(IST).date()
    story = select_story(today, args.week)

    original = README.read_bytes().decode("utf-8")
    updated = replace_section(original, "palace", render_palace_section(today))

    if not args.offline:
        repos: list[dict] = []
        try:
            repos = github_get_json(f"https://api.github.com/users/{OWNER}/repos?sort=pushed&per_page=15&type=all")
        except (URLError, TimeoutError, ValueError) as exc:
            print(f"Skipping repo fetch: {exc}")

        if args.week is None and repos:
            if new_repo_story := build_new_repo_story(today, repos):
                story = new_repo_story

        updated = replace_section(updated, "story", render_story_section(story))

        try:
            items, merged_total, latest_merged = fetch_contributions()
            contrib_md = render_contributions(items, merged_total, latest_merged, today)
            if contrib_md:
                updated = replace_section(updated, "contributions", contrib_md)
            active_techs = detect_latest_techs(items, repos, story)
            write_toolkit_svgs(active_techs)
        except (URLError, TimeoutError, RuntimeError, ValueError) as exc:
            print(f"Skipping contribution refresh: {exc}")
            write_toolkit_svgs(set(story.tech_tags))

        try:
            day_counts = fetch_7day_activity(today)
            cadence_summary, cadence_tokens = write_bansuri_svg(day_counts)
            cadence_q = ",".join(cadence_tokens)
            base_url = f"https://{OWNER}.github.io/{OWNER}/?game=bansuri"
            bansuri_md = (
                f'<a href="{base_url}&amp;cadence={cadence_q}">'
                f'<img src="./assets/bansuri.svg" width="460" alt="7-day GitHub cadence mapped to 432 Hz bansuri notes" /></a><br>\n'
                f'<sub>7-day cadence: <strong>{html.escape(cadence_summary)}</strong> &nbsp;·&nbsp; '
                f'<a href="{base_url}&amp;cadence={cadence_q}">Play 432 Hz bansuri &amp; listen to recordings ↗</a></sub>'
            )
            updated = replace_section(updated, "bansuri", bansuri_md)
        except (URLError, TimeoutError, ValueError) as exc:
            print(f"Skipping bansuri refresh: {exc}")
    else:
        updated = replace_section(updated, "story", render_story_section(story))
        write_toolkit_svgs(set(story.tech_tags))

    if updated != original:
        README.write_bytes(updated.encode("utf-8"))


if __name__ == "__main__":
    main()
