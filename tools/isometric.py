#!/usr/bin/env python3
"""Generate assets/contributions.svg: isometric 3D contribution graph, purple.
Data: github.com/users/<user>/contributions (public) + GitHub API for totals.
"""
import hashlib, json, math, os, pathlib, re, urllib.request
from datetime import date

USER = "XVSVTsama"
ACCENT = "#8b5cf6"
MUTED = "#9a8fb5"
# level -> (top, left, right)
SHADES = {
    0: ("#3a3348", "#2c2638", "#241e30"),
    1: ("#6d4fc2", "#573da3", "#463284"),
    2: ("#8b5cf6", "#7148d6", "#5b3ab0"),
    3: ("#a78bfa", "#8b5cf6", "#7148d6"),
    4: ("#c4b5fd", "#a78bfa", "#8b5cf6"),
}

# seasonal themes: (month, day) ranges -> shade override + greeting
_today = date.today()
SEASON = None
if (_today.month, _today.day) in [(12, 24), (12, 25), (12, 26)]:
    SEASON = ("Merry Christmas", {1: ("#2f9e44", "#237032", "#1b5727"), 2: ("#40c057", "#2f9e44", "#237032"),
              3: ("#e03131", "#c92a2a", "#a61e1e"), 4: ("#ffd43b", "#fab005", "#e67700")})
elif (_today.month, _today.day) in [(10, 31), (11, 1)]:
    SEASON = ("Happy Halloween", {1: ("#e8590c", "#d9480f", "#a61e1e"), 2: ("#f76707", "#e8590c", "#d9480f"),
              3: ("#fd7e14", "#f76707", "#e8590c"), 4: ("#ffa94d", "#fd7e14", "#f76707")})
elif (_today.month, _today.day) in [(1, 1), (12, 31)]:
    SEASON = ("Happy New Year", {1: ("#fab005", "#f08c00", "#e67700"), 2: ("#ffd43b", "#fab005", "#f08c00"),
              3: ("#ffe066", "#ffd43b", "#fab005"), 4: ("#fff3bf", "#ffe066", "#ffd43b")})
if SEASON:
    SHADES.update(SEASON[1])

def fetch(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-card"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return json.loads(fetch(f"https://api.github.com{path}", headers))

html = fetch(f"https://github.com/users/{USER}/contributions")
cells = {}
for m in re.finditer(r'data-date="([\d-]+)" id="contribution-day-component-(\d+)-(\d+)" data-level="(\d)"', html):
    date, row, col, level = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
    cells[(row, col)] = {"date": date, "level": level, "count": 0}
for m in re.finditer(r'for="contribution-day-component-(\d+)-(\d+)"[^>]*>([^<]*)</tool-tip>', html):
    row, col, text = int(m.group(1)), int(m.group(2)), m.group(3)
    cm = re.match(r"(\d+) contribution", text)
    if (row, col) in cells and cm:
        cells[(row, col)]["count"] = int(cm.group(1))
assert len(cells) > 300, f"only {len(cells)} cells parsed"
total = sum(c["count"] for c in cells.values())
max_count = max(c["count"] for c in cells.values()) or 1

user = api(f"/users/{USER}")
repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
stars = sum(r["stargazers_count"] for r in repos if not r["fork"])

TW, TH = 15.0, 7.5          # tile width / height (2:1 isometric)
max_col = max(c for _, c in cells)
W = int((max_col + 7) * TW / 2 + 60)
base_y = 92
H = int(base_y + (max_col + 7) * TH / 2 + 56)
origin_x = 30 + 6 * TW / 2

DUR = 75  # snake loop seconds
PHASE = 0.45  # start mid-graph, in the dense cube area
_path = []
for _row in range(7):
    _cols = range(max_col + 1) if _row % 2 == 0 else range(max_col, -1, -1)
    _path += [(_row, c) for c in _cols if (_row, c) in cells]
_index = {p: i for i, p in enumerate(_path)}

def top_center(row, col):
    # smoothed hover height: average cube height of neighbours, halved
    hs = []
    for dr in (-1, 0, 1):
        for dc in (-2, -1, 0, 1, 2):
            n = cells.get((row + dr, col + dc))
            if n:
                hs.append(2 if n["level"] == 0 else 6 + 54 * math.sqrt(n["count"] / max_count))
    h = (sum(hs) / len(hs)) * 0.55 + 8
    return (origin_x + (col - row) * TW / 2,
            base_y + (col + row) * TH / 2 - h + TH / 2)

def cube(row, col, level, count):
    x = origin_x + (col - row) * TW / 2
    y = base_y + (col + row) * TH / 2
    h = 2 if level == 0 else 6 + 54 * math.sqrt(count / max_count)
    top_c, left_c, right_c = SHADES[level]
    top = f"{x},{y-h} {x+TW/2},{y-h+TH/2} {x},{y-h+TH} {x-TW/2},{y-h+TH/2}"
    left = f"{x-TW/2},{y-h+TH/2} {x},{y-h+TH} {x},{y+TH} {x-TW/2},{y+TH/2}"
    right = f"{x+TW/2},{y-h+TH/2} {x},{y-h+TH} {x},{y+TH} {x+TW/2},{y+TH/2}"
    base = (f'<polygon points="{x},{y} {x+TW/2},{y+TH/2} {x},{y+TH} {x-TW/2},{y+TH/2}" '
            f'fill="{SHADES[0][0]}"/>')
    if level == 0:
        return base
    t = _index[(row, col)] / len(_path)
    eat = (t - PHASE) % 1
    start = "0" if t < PHASE else "1"
    anim = (f'<animate attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
            f'keyTimes="0;{eat:.4f};{min(eat + 0.003, 1):.4f};0.99;1" '
            f'values="{start};{start};0;0;{start}"/>')
    return (base + f'<g>{anim}<polygon points="{left}" fill="{left_c}"/>'
            f'<polygon points="{right}" fill="{right_c}"/>'
            f'<polygon points="{top}" fill="{top_c}"/></g>')

def snake():
    motion = "M" + " L".join(f"{top_center(r, c)[0]:.1f},{top_center(r, c)[1] - 4:.1f}"
                              for r, c in _path)
    segs = ""
    # isometric cube segments: (top, left, right) purple shades, head lightest
    shades = [("#f5f0ff", "#a78bfa", "#6d28d9"), ("#e9d5ff", "#957ff2", "#5b21b6"),
              ("#ddd6fe", "#8b5cf6", "#4c1d95"), ("#c4b5fd", "#7c4dff", "#3b1478"),
              ("#b7a6fb", "#7148d6", "#2e1065"), ("#a78bfa", "#6538c4", "#240d52"),
              ("#957ff2", "#5b3ab0", "#1c0a40")]
    for i, (top_c, left_c, right_c) in reversed(list(enumerate(shades))):
        w = TW * 1.18
        th = w / 2
        ch = th  # true cube: vertical edge equals projected top edge
        begin = -PHASE * DUR - i * DUR / len(_path) * 1.7
        segs += (
            f'<g><animateMotion dur="{DUR}s" repeatCount="indefinite" begin="{begin:.2f}s" path="{motion}"/>'
            f'<polygon points="{-w/2:.1f},{-ch+th/2:.1f} 0,{-ch+th:.1f} 0,{th:.1f} {-w/2:.1f},{th/2:.1f}" fill="{left_c}"/>'
            f'<polygon points="{w/2:.1f},{-ch+th/2:.1f} 0,{-ch+th:.1f} 0,{th:.1f} {w/2:.1f},{th/2:.1f}" fill="{right_c}"/>'
            f'<polygon points="0,{-ch:.1f} {w/2:.1f},{-ch+th/2:.1f} 0,{-ch+th:.1f} {-w/2:.1f},{-ch+th/2:.1f}" fill="{top_c}"/>'
            f'</g>')
    # eyes on the head cube top face + tongue
    segs += (f'<g><animateMotion dur="{DUR}s" repeatCount="indefinite" begin="{-PHASE * DUR:.2f}s" path="{motion}"/>'
             f'<circle cx="-2.6" cy="-4.6" r="1.5" fill="#241b2e"/>'
             f'<circle cx="2.6" cy="-4.6" r="1.5" fill="#241b2e"/>'
             f'<path d="M0,-1 L0,3 M0,3 L-2,6 M0,3 L2,6" stroke="#e03131" stroke-width="1.3" fill="none"/>'
             f'</g>')
    return segs

# painter's order: back (small col+row) first
polys = "".join(cube(r, c, cells[(r, c)]["level"], cells[(r, c)]["count"])
                for r, c in sorted(cells, key=lambda k: (k[0] + k[1], k[1])))

legend = ""
for i, level in enumerate(range(5)):
    x = W - 150 + i * 24
    top_c, _, _ = SHADES[level]
    legend += f'<polygon points="{x},{H-24} {x+8},{H-20} {x},{H-16} {x-8},{H-20}" fill="{top_c}"/>'

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="'Segoe UI', Ubuntu, sans-serif">
<text x="28" y="36" fill="{ACCENT}" font-size="19" font-weight="700">{USER} Contributions</text>
<text x="28" y="60" fill="{MUTED}" font-size="13">{(SEASON[0] + " · ") if SEASON else ""}{total} contributions in the last year · {user["public_repos"]} public repos · {user["followers"]} followers · {stars} stars</text>
{polys}
{snake()}
<text x="{W-178}" y="{H-16}" fill="{MUTED}" font-size="11">Less</text>
{legend}
<text x="{W-24}" y="{H-16}" fill="{MUTED}" font-size="11">More</text>
</svg>
'''
root = pathlib.Path(__file__).resolve().parent.parent
digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
name = f"contributions-{digest}.svg"
for old_file in (root / "assets").glob("contributions-*.svg"):
    if old_file.name != name:
        old_file.unlink()
path = root / "assets" / name
path.write_text(svg, encoding="utf-8")
for readme in root.glob("README*.md"):
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"assets/contributions-[A-Za-z0-9-]+\.svg", f"assets/{name}", text)
    readme.write_text(text, encoding="utf-8")
print(f"wrote {path}: {W}x{H}, cells={len(cells)}, total={total}, max_day={max_count}")
