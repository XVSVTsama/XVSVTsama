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
# true in-grid cycle: serpentine over columns 1..max, return up column 0
_path = []
for _row in range(7):
    _cols = range(1, max_col + 1) if _row % 2 == 0 else range(max_col, 0, -1)
    _path += [(_row, c) for c in _cols if (_row, c) in cells]
_path += [(r, 0) for r in range(6, -1, -1) if (r, 0) in cells]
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

SNAKE_SHADES = [("#f5f0ff", "#a78bfa", "#6d28d9"), ("#e9d5ff", "#957ff2", "#5b21b6"),
                ("#ddd6fe", "#8b5cf6", "#4c1d95"), ("#c4b5fd", "#7c4dff", "#3b1478"),
                ("#b7a6fb", "#7148d6", "#2e1065")]
BODY = len(SNAKE_SHADES)

def snake_overlay(row, col, x, y):
    """Snake segment cube for this cell, visible while the body passes.
    Drawn in painter order with the contribution cubes, so occlusion is real."""
    idx = _index[(row, col)]
    n = len(_path)
    # body occupies cells idx..idx+BODY-1 as head passes; in loop time:
    t_head = (idx / n - PHASE) % 1
    t_tail = ((idx + BODY) / n - PHASE) % 1
    w = TW * 0.92
    th = w / 2
    ch = th
    cy = y
    top = f"{x},{cy-ch} {x+w/2},{cy-ch+th/2} {x},{cy-ch+th} {x-w/2},{cy-ch+th/2}"
    left = f"{x-w/2},{cy-ch+th/2} {x},{cy-ch+th} {x},{cy+th} {x-w/2},{cy+th/2}"
    right = f"{x+w/2},{cy-ch+th/2} {x},{cy-ch+th} {x},{cy+th} {x+w/2},{cy+th/2}"
    # opacity window [t_head, t_tail], handling wrap
    if t_head < t_tail:
        kt = f"0;{t_head:.4f};{min(t_head+0.002,1):.4f};{t_tail:.4f};{min(t_tail+0.002,1):.4f};1"
        vals = "0;0;1;1;0;0"
    else:
        kt = f"0;{t_tail:.4f};{min(t_tail+0.002,1):.4f};{t_head:.4f};{min(t_head+0.002,1):.4f};1"
        vals = "1;1;0;0;1;1"
    anim = (f'<animate attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="{vals}"/>')
    # shade cycles head->tail while visible
    faces = ""
    for face_i, points in enumerate([left, right, top]):
        order = [1, 2, 0][face_i]
        colors = ";".join(sh[order] for sh in SNAKE_SHADES)
        faces += (f'<polygon points="{points}" fill="{SNAKE_SHADES[0][order]}">'
                  f'<animate attributeName="fill" dur="{DUR}s" repeatCount="indefinite" '
                  f'begin="{-t_head * DUR:.2f}s" keyTimes="0;0.2;0.4;0.6;0.8;1" '
                  f'values="{colors};{SNAKE_SHADES[-1][order]}"/></polygon>')
    # eyes on the front side face, oriented by movement direction;
    # visible only while this cell is the head (one cell-time)
    nxt = _path[(idx + 1) % n]
    dc, dr = nxt[1] - col, nxt[0] - row
    if dc > 0:      # moving southeast: right face is front
        cx, cyy, px, py = x + w / 4, cy + th / 4, w / 8, th / 8
    elif dr > 0:    # moving southwest: left face is front
        cx, cyy, px, py = x - w / 4, cy + th / 4, w / 8, -th / 8
    else:           # moving away (northwest/northeast): face hidden, no eyes
        cx = None
    t_eye_start = min(t_head + 0.45 / n, 1)
    t_eye_end = min(t_head + 1.45 / n, 1)
    eyes = "" if cx is None else (f'<g opacity="0"><animate attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
            f'keyTimes="0;{t_eye_start:.4f};{min(t_eye_start+0.001,1):.4f};{t_eye_end:.4f};{min(t_eye_end+0.001,1):.4f};1" '
            f'values="0;0;1;1;0;0"/>'
            f'<circle cx="{cx-px:.1f}" cy="{cyy-py:.1f}" r="1.4" fill="#241b2e"/>'
            f'<circle cx="{cx+px:.1f}" cy="{cyy+py:.1f}" r="1.4" fill="#241b2e"/></g>')
    # motion function: position offset follows easeInOutCubic between cells
    def cell_xy(cell):
        return (origin_x + (cell[1] - cell[0]) * TW / 2,
                base_y + (cell[1] + cell[0]) * TH / 2)
    prev = _path[(idx - 1) % n]
    nxt2 = _path[(idx + 1) % n]
    px0, py0 = cell_xy(prev); px1, py1 = cell_xy(nxt2)
    off_in = (x - px0, y - py0)
    off_out = (px1 - x, py1 - y)
    def ease_io(t):
        return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
    samples = [0, 0.25, 0.5, 0.75, 1.0]
    # segment life: enters during first cell-time, leaves during last
    t0 = (idx / n - PHASE) % 1
    span = BODY / n
    kts, vals = [0.0], ["0 0"]
    for st in samples:
        e = ease_io(st)
        kts.append(min(t0 + span * st, 1))
        vals.append(f"{-off_in[0] * (1 - e) + off_out[0] * e * 0:.1f} {-off_in[1] * (1 - e):.1f}")
    kts.append(1.0); vals.append("0 0")
    pairs = sorted(zip(kts, vals))
    motion = (f'<animateTransform attributeName="transform" type="translate" dur="{DUR}s" '
              f'repeatCount="indefinite" keyTimes="{";".join(f"{k:.4f}" for k, _ in pairs)}" '
              f'values="{";".join(v for _, v in pairs)}"/>')
    return f'<g opacity="0">{anim}{motion}{faces}</g>' + eyes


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
    snake_cube = snake_overlay(row, col, x, y)
    if level == 0:
        return base + snake_cube
    t = _index[(row, col)] / len(_path)
    # eaten when head passes; regrows RESTORE_FRAC of a loop later, one by one
    RESTORE_FRAC = 0.35
    eat = (t - PHASE) % 1
    restore = (eat + RESTORE_FRAC) % 1
    init = 0 if (PHASE - t) % 1 < RESTORE_FRAC else 1
    events = sorted([(eat, 0), (restore, 1)])
    kt, vals = [0.0], [str(init)]
    for when, state in events:
        kt += [when, min(when + 0.002, 1)]
        vals += [str(1 - state), str(state)]
    kt.append(1.0); vals.append(str(init))
    anim = (f'<animate attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{k:.4f}" for k in kt)}" values="{";".join(vals)}"/>')
    # regrow: rise from ground following easeOutBack curve
    # f(t) = 1 + (s+1)(t-1)^3 + s(t-1)^2, s=1.2: fast start, slight overshoot, settle
    RISE = 1.8 / DUR
    def ease(t):
        u = t - 1
        return 1 + 2.2 * u ** 3 + 1.2 * u ** 2
    def points_at(frac):
        hh = 2 + (h - 2) * frac
        return {
            "top": f"{x},{y-hh:.1f} {x+TW/2},{y-hh+TH/2:.1f} {x},{y-hh+TH:.1f} {x-TW/2},{y-hh+TH/2:.1f}",
            "left": f"{x-TW/2},{y-hh+TH/2:.1f} {x},{y-hh+TH:.1f} {x},{y+TH} {x-TW/2},{y+TH/2}",
            "right": f"{x+TW/2},{y-hh+TH/2:.1f} {x},{y-hh+TH:.1f} {x},{y+TH} {x+TW/2},{y+TH/2}",
        }
    steps = [0, 0.12, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0]
    r0 = restore
    def rise(face):
        kts = [0.0] + [min(r0 + RISE * t, 1) for t in steps] + [1.0]
        vals = [points_at(1)[face]] + [points_at(ease(t))[face] for t in steps] + [points_at(1)[face]]
        return (f'<animate attributeName="points" dur="{DUR}s" repeatCount="indefinite" '
                f'keyTimes="{";".join(f"{k:.4f}" for k in kts)}" values="{";".join(vals)}"/>')
    return (base + f'<g>{anim}'
            f'<polygon points="{left}" fill="{left_c}">{rise("left")}</polygon>'
            f'<polygon points="{right}" fill="{right_c}">{rise("right")}</polygon>'
            f'<polygon points="{top}" fill="{top_c}">{rise("top")}</polygon>'
            f'</g>' + snake_cube)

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
