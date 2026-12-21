import hashlib
import html
import json
import os
import re
from datetime import datetime, timezone

DATA_PATH = "data/signal_wall.json"
SVG_PATH = "assets/signal-wall.svg"
MAX_SIGNALS = 18


def load_signals():
    if not os.path.exists(DATA_PATH):
        return []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_signals(signals):
    os.makedirs("data", exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(signals[-MAX_SIGNALS:], f, indent=2)
        f.write("\n")


def sanitize_note(raw):
    raw = re.sub(r"^\s*signal\s*:\s*", "", raw or "", flags=re.IGNORECASE)
    raw = re.sub(r"[^A-Za-z0-9 .,!_+@/#-]", "", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    if not raw:
        return "pinged the radar"
    return raw[:32]


def deterministic_pos(seed_str, idx, width, height):
    h = hashlib.sha256(f"{seed_str}:{idx}".encode("utf-8")).hexdigest()
    x_norm = int(h[0:8], 16) / 0xFFFFFFFF
    y_norm = int(h[8:16], 16) / 0xFFFFFFFF
    x = 70 + int(x_norm * (width - 140))
    y = 74 + int(y_norm * (height - 118))
    return x, y


def render_svg(signals):
    width, height = 860, 210
    palette = ["#00f0ff", "#ff2e88", "#22c55e", "#38bdf8"]
    nodes = []
    for i, sig in enumerate(signals[-MAX_SIGNALS:]):
        user = str(sig.get("user", "guest"))[:24]
        note = str(sig.get("note", "ping"))[:32]
        x, y = deterministic_pos(user, i, width, height)
        color = palette[i % len(palette)]
        nodes.append((x, y, color, user, note))

    edges = []
    for i in range(len(nodes) - 1):
        x1, y1 = nodes[i][0], nodes[i][1]
        x2, y2 = nodes[i + 1][0], nodes[i + 1][1]
        edges.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            'stroke="#00f0ff" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="3 4" />'
        )

    dots = []
    for i, (x, y, color, user, note) in enumerate(nodes):
        safe_user = html.escape(user)
        safe_note = html.escape(note)
        anchor = "end" if x > width - 190 else "start"
        tx = x - 10 if anchor == "end" else x + 10
        dots.append(
            f'''
            <g>
              <circle cx="{x}" cy="{y}" r="8" fill="{color}" fill-opacity="0.16" />
              <circle class="node" cx="{x}" cy="{y}" r="3.5" fill="{color}" />
              <text x="{tx}" y="{y - 2}" text-anchor="{anchor}" fill="#f0f6fc" font-size="11" font-weight="600" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">@{safe_user}</text>
              <text x="{tx}" y="{y + 11}" text-anchor="{anchor}" fill="#8b949e" font-size="9.5" font-family="ui-sans-serif,system-ui,-apple-system,sans-serif">{safe_note}</text>
            </g>'''
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">
  <style>
    @keyframes glow {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
    .node {{ animation: glow 2.8s ease-in-out infinite; }}
  </style>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12" fill="#090e15" stroke="#00f0ff" stroke-opacity="0.25" stroke-width="1.2" />
  <path d="M1 18 V12 Q1 1 12 1 H28" stroke="#00f0ff" stroke-width="2" stroke-linecap="round" />
  <path d="M{width - 28} {height - 1} H{width - 12} Q{width - 1} {height - 1} {width - 1} {height - 12} V{height - 18}" stroke="#ff2e88" stroke-width="2" stroke-linecap="round" />
  <text x="26" y="30" fill="#f0f6fc" font-size="12" font-weight="700" letter-spacing="1.6" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">VISITOR SIGNAL WALL // {len(signals)} PING(S)</text>
  <text x="{width - 24}" y="30" text-anchor="end" fill="#00f0ff" font-size="10.5" font-weight="600" letter-spacing="0.8" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">CLICK BELOW TO ADD YOUR DOT ↗</text>
  <line x1="24" y1="44" x2="{width - 24}" y2="44" stroke="#00f0ff" stroke-opacity="0.18" stroke-width="1" />
  {''.join(edges)}
  {''.join(dots)}
</svg>
'''


def main():
    signals = load_signals()
    new_user = os.environ.get("SIGNAL_USER", "").strip()
    new_title = os.environ.get("SIGNAL_TITLE", "").strip()
    if new_user and new_title:
        note = sanitize_note(new_title)
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        signals.append({"user": new_user, "note": note, "date": date})
        save_signals(signals)

    os.makedirs("assets", exist_ok=True)
    with open(SVG_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_svg(signals))
    print(f"Rendered {SVG_PATH} with {len(signals)} signal(s).")


if __name__ == "__main__":
    main()
