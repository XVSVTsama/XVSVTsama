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

DUR = 180  # snakes + angel endgame loop seconds
PHASE = 0.0
# real-time greedy decision: each step scores the 3 non-reversing directions
# by target height + surrounding density, chooses the best; no fixed route
def _height(cell):
    c = cells.get(cell)
    return 0 if not c or c["level"] == 0 else 6 + 54 * math.sqrt(c["count"] / max_count)
def _score(cell, heading, eaten_at, step):
    if cell not in cells:
        return -1e9
    density = sum(_height((cell[0] + dr, cell[1] + dc))
                  for dr in (-1, 0, 1) for dc in (-2, -1, 0, 1, 2))
    fresh = 0 if step - eaten_at.get(cell, -999) > 90 else -400
    return _height(cell) ** 2 / 4 + _height(cell) * 8 + density * 0.4 + fresh
_start_cell = (0, max_col)  # first snake: top-right corner, deterministic fate
_cuboids = {c for c in cells if cells[c]["level"] > 0}
_present = set(_cuboids)
_restores_left = {c: 25 for c in _cuboids}
_restore_at = {}
_permanent = set()
_recent = []
_cube_events = {}
_eggs = []  # (cell, laid_step, hatch_step)
_snakes = [{"path": [_start_cell], "heading": (1, 0), "states": {(_start_cell, (1, 0))},
            "eaten_len": 0, "birth": 0, "last_eat": 0}]
from collections import deque
_total_steps = 0
for _step in range(1, 18000):
    _total_steps = _step
    for _c, _when in list(_restore_at.items()):
        if _when <= _step and _c not in [e[0] for e in _eggs if e[1] <= _step < e[2]]:
            _present.add(_c); del _restore_at[_c]
            _cube_events.setdefault(_c, []).append((_step, 1))
    if len(_permanent) >= len(_cuboids):
        break
    # hatch eggs (max 3 snakes)
    for _cell, _laid, _hatch in list(_eggs):
        if _hatch == _step and len(_snakes) < 3:
            _snakes.append({"path": [_cell], "heading": (1, 0),
                            "states": {(_cell, (1, 0))}, "eaten_len": 0,
                            "birth": _step, "last_eat": _step})
    _occupied = set()
    for _sn in _snakes:
        _occupied.update(_sn["path"][-5:])
    _occupied.update(e[0] for e in _eggs if e[1] <= _step < e[2])
    for _sn in _snakes:
        _path, _heading = _sn["path"], _sn["heading"]
        _target, _best = None, -1e18
        for _cell in _present:
            _penalty = 0.0
            for _past, _when in _recent[-160:]:
                _age = _step - _when
                if _age > 220:
                    continue
                _dist2 = (_cell[0] - _past[0]) ** 2 + (_cell[1] - _past[1]) ** 2
                if _dist2 <= 36:
                    _penalty += 120 * math.exp(-_age / 45) / (1 + _dist2)
            _density = sum(_height((_cell[0] + dr, _cell[1] + dc))
                           for dr in (-1, 0, 1) for dc in (-2, -1, 0, 1, 2))
            _value = _height(_cell) ** 2 / 4 + _height(_cell) * 8 + _density * 0.4
            _dist = abs(_cell[0] - _path[-1][0]) + abs(_cell[1] - _path[-1][1])
            _value -= _dist * (30 if _step - _sn["last_eat"] > 200 else 2) + _penalty
            if _value > _best:
                _best, _target = _value, _cell
        _queue = deque([(_path[-1], _heading, None)])
        _seen = {(_path[-1], _heading)}
        _first = None
        while _queue:
            _cell, _head, _fst = _queue.popleft()
            if _cell == _target and _fst is not None:
                _first = _fst; break
            for _d in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                if _d == (-_head[0], -_head[1]):
                    continue
                _nxt = (_cell[0] + _d[0], _cell[1] + _d[1])
                if _nxt not in cells or (_nxt, _d) in _seen:
                    continue
                if _fst is None and _nxt in _occupied:
                    continue
                _seen.add((_nxt, _d))
                _queue.append((_nxt, _d, _fst or _d))
        if _first is None:
            for _d in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                _nxt = (_path[-1][0] + _d[0], _path[-1][1] + _d[1])
                if _d != (-_heading[0], -_heading[1]) and _nxt in cells and _nxt not in _occupied:
                    _first = _d; break
        if _first is None:
            for _d in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                _nxt = (_path[-1][0] + _d[0], _path[-1][1] + _d[1])
                if _d != (-_heading[0], -_heading[1]) and _nxt in cells:
                    _first = _d; break
        if _first is None:
            continue
        _next = (_path[-1][0] + _first[0], _path[-1][1] + _first[1])
        if (_next, _first) in _sn["states"] and _next not in _present:
            for _d in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
                if _d == (-_heading[0], -_heading[1]) or _d == _first:
                    continue
                _alt = (_path[-1][0] + _d[0], _path[-1][1] + _d[1])
                if _alt in cells and (_alt, _d) not in _sn["states"] and _alt not in _occupied:
                    _first, _next = _d, _alt; break
        _sn["heading"] = _first
        _sn["states"].add((_next, _first))
        _path.append(_next)
        _occupied.add(_next)
        _recent.append((_next, _step))
        if _next in _present:
            _sn["last_eat"] = _step
            _sn["eaten_len"] += 1
            _present.discard(_next)
            _cube_events.setdefault(_next, []).append((_step, 0))
            if _restores_left[_next] > 0:
                _restores_left[_next] -= 1
                _restore_at[_next] = _step + 12
            else:
                _permanent.add(_next)
            # reproduction: eaten length threshold -> egg from tail
            if _sn["eaten_len"] in (450, 900) and len(_snakes) + sum(1 for e in _eggs if e[2] > _step) < 3:
                _tail = _path[max(len(_path) - 6, 0)]
                if _tail not in [e[0] for e in _eggs]:
                    _eggs.append((_tail, _step, _step + 26))
_path = _snakes[0]["path"]
_indices = {}
_next_dir = {}
for _sn in _snakes:
    for _i in range(len(_sn["path"]) - 1):
        _next_dir[(_sn["birth"] + _i, _sn["path"][_i])] = _sn["path"][_i + 1]
    for _i, _p in enumerate(_sn["path"]):
        _indices.setdefault(_p, []).append(_sn["birth"] + _i)
for _v in _indices.values():
    _v.sort()
_index = {p: v[0] for p, v in _indices.items()}
_layer = {}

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

SNAKE_SHADES = [("#c4b5fd", "#7c3aed", "#4c1d95"), ("#e9d5ff", "#957ff2", "#5b21b6"),
                ("#ddd6fe", "#8b5cf6", "#4c1d95"), ("#c4b5fd", "#7c4dff", "#3b1478"),
                ("#b7a6fb", "#7148d6", "#2e1065")]
BODY = len(SNAKE_SHADES)

def snake_overlay(row, col, x, y):
    """Snake segment cube for this cell, visible while the body passes.
    Drawn in painter order with the contribution cubes, so occlusion is real."""
    idxs = _indices[(row, col)]
    idx = idxs[0]
    n = _total_steps
    t_head = (idx / n - PHASE) % 1
    w = TW * 1.0
    th = w / 2
    ch = th
    cy = y
    top = f"{x},{cy-ch} {x+w/2},{cy-ch+th/2} {x},{cy-ch+th} {x-w/2},{cy-ch+th/2}"
    left = f"{x-w/2},{cy-ch+th/2} {x},{cy-ch+th} {x},{cy+th} {x-w/2},{cy+th/2}"
    right = f"{x+w/2},{cy-ch+th/2} {x},{cy-ch+th} {x},{cy+th} {x+w/2},{cy+th/2}"
    events = []
    for i in idxs:
        events.append(((i / n - PHASE) % 1 * 0.72, 1))
        events.append((((i + BODY) / n - PHASE) % 1 * 0.72, 0))
    events.sort()
    init = 0
    kt, vals = [0.0], [str(init)]
    for when, state in events:
        kt.append(when); vals.append(str(state))
    kt.append(1.0); vals.append(str(init))
    anim = (f'<animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{k:.6f}" for k in kt)}" values="{";".join(vals)}"/>')
    # shade cycles head->tail while visible
    faces = ""
    for face_i, points in enumerate([left, right, top]):
        order = [1, 2, 0][face_i]
        colors = ";".join(sh[order] for sh in SNAKE_SHADES)
        faces += f'<polygon points="{points}" fill="{SNAKE_SHADES[0][order]}"/>' 
    eyes = ""
    for _dir in ("se", "sw"):
        _times = []
        for i in idxs:
            nxt = _next_dir.get((i, (row, col)), (row, col))
            dc, dr = nxt[1] - col, nxt[0] - row
            if (_dir == "se") != (dc > 0) or (dc <= 0 and dr <= 0):
                continue
            _times.append((i / n - PHASE) % 1 * 0.72)
        if not _times:
            continue
        if _dir == "se":
            cx, cyy, px, py = x + w / 4, cy + th / 4, w / 8, th / 8
        else:
            cx, cyy, px, py = x - w / 4, cy + th / 4, w / 8, -th / 8
        _kt, _vals = [0.0], ["0"]
        for _t in sorted(_times):
            _kt += [_t, min(_t + 1.2 / n, 1)]
            _vals += ["1", "0"]
        _kt.append(1.0); _vals.append("0")
        eyes += (f'<g opacity="0"><animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
                 f'keyTimes="{";".join(f"{k:.6f}" for k in _kt)}" values="{";".join(_vals)}"/>'
                 f'<circle cx="{cx-px:.1f}" cy="{cyy-py:.1f}" r="2.1" fill="#ffffff"/>'
                 f'<circle cx="{cx+px:.1f}" cy="{cyy+py:.1f}" r="2.1" fill="#ffffff"/>'
                 f'<circle cx="{cx-px:.1f}" cy="{cyy-py:.1f}" r="1.1" fill="#241b2e"/>'
                 f'<circle cx="{cx+px:.1f}" cy="{cyy+py:.1f}" r="1.1" fill="#241b2e"/>'
                 f'<circle cx="{cx-px/2:.1f}" cy="{cyy+th/3:.1f}" r="0.6" fill="#241b2e"/>'
                 f'<circle cx="{cx+px/2:.1f}" cy="{cyy+th/3:.1f}" r="0.6" fill="#241b2e"/>'
                 f'<path d="M {cx-px:.1f} {cyy+th/2:.1f} Q {cx:.1f} {cyy+th/1.4:.1f} {cx+px:.1f} {cyy+th/2:.1f}" stroke="#241b2e" fill="none" stroke-width="0.8"/></g>')
    shadow = f'<ellipse cx="{x}" cy="{y+th}" rx="{w/2}" ry="{th/2}" fill="#000000" opacity="0.18"/>'
    return f'<g opacity="0">{anim}{shadow}{faces}</g>' + eyes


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
    if (row, col) not in _index:
        _extra = _layer.get((row, col), "")
        if level == 0:
            return base + _extra
        return (base + f'<polygon points="{left}" fill="{left_c}"/>'
                f'<polygon points="{right}" fill="{right_c}"/>'
                f'<polygon points="{top}" fill="{top_c}"/>' + _extra)
    snake_cube = snake_overlay(row, col, x, y) + _layer.get((row, col), "")
    if level == 0:
        return base + snake_cube
    events, restores = [], []
    for _step_ev, _state in _cube_events.get((row, col), []):
        _t = _step_ev / _total_steps * 0.72
        events.append((_t, _state))
        if _state == 1:
            restores.append(_t)
    events.sort()
    init = 1
    kt, vals = [0.0], [str(init)]
    for when, state in events:
        kt.append(when); vals.append(str(state))
    kt.append(1.0); vals.append(str(init))
    anim = (f'<animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{k:.6f}" for k in kt)}" values="{";".join(vals)}"/>')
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
    steps = [0, 0.35, 0.7, 1.0]
    def rise(face):
        pairs = [(0.0, points_at(1)[face])]
        for r0 in sorted(restores):
            pairs += [(min(r0 + RISE * t, 1), points_at(ease(t))[face]) for t in steps]
        pairs.append((1.0, points_at(1)[face]))
        pairs.sort(key=lambda kv: kv[0])
        kts = [k for k, _ in pairs]
        vals = [v for _, v in pairs]
        return (f'<animate attributeName="points" dur="{DUR}s" repeatCount="indefinite" '
                f'keyTimes="{";".join(f"{k:.6f}" for k in kts)}" values="{";".join(vals)}"/>')
    return (base + f'<g>{anim}'
            f'<polygon points="{left}" fill="{left_c}">{rise("left")}</polygon>'
            f'<polygon points="{right}" fill="{right_c}">{rise("right")}</polygon>'
            f'<polygon points="{top}" fill="{top_c}">{rise("top")}</polygon>'
            f'</g>' + snake_cube)


# --- reproduction: eggs at eaten-length thresholds, hatch into baby snakes (max 3) ---
def _cell_xy(cell):
    return (origin_x + (cell[1] - cell[0]) * TW / 2,
            base_y + (cell[1] + cell[0]) * TH / 2)
eggs = ""
_egg_cells = set()
_layer = {}  # cell -> svg, same 3D layer as cuboids
for _tail, _laid, _hatch in _eggs:
    if True:
        _birth = _laid
        _egg_cells.add(_tail)
        _ex, _ey = _cell_xy(_tail)
        _t0, _t1 = _laid / _total_steps * 0.72, _hatch / _total_steps * 0.72
        _tiny = f'<ellipse cx="{_ex}" cy="{_ey+4}" rx="7" ry="3" fill="#000000" opacity="0.22"/>'
        for _lvl, (_cnt, _sz, _col) in enumerate([(3, 3.2, "#f5d0fe"), (2, 2.8, "#f0abfc"), (1, 2.4, "#e879f9")]):
            for _j in range(_cnt):
                _ox = _ex + (_j - (_cnt - 1) / 2) * _sz * 1.7
                _oy = _ey - _lvl * _sz * 1.5
                _tiny += (f'<polygon points="{_ox},{_oy-_sz} {_ox+_sz},{_oy-_sz/2} {_ox},{_oy} {_ox-_sz},{_oy-_sz/2}" fill="{_col}"/>'
                          f'<polygon points="{_ox-_sz},{_oy-_sz/2} {_ox},{_oy} {_ox},{_oy+_sz} {_ox-_sz},{_oy+_sz/2}" fill="#d946ef"/>'
                          f'<polygon points="{_ox+_sz},{_oy-_sz/2} {_ox},{_oy} {_ox},{_oy+_sz} {_ox+_sz},{_oy+_sz/2}" fill="#a21caf"/>')
        _layer[_tail] = _layer.get(_tail, '') + (f'<g opacity="0"><animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
                 f'keyTimes="0;{_t0:.4f};{min(_t0+0.002,1):.4f};{_t1:.4f};{min(_t1+0.002,1):.4f};1" values="0;0;1;1;0;0"/>' + _tiny + '</g>')
polys = "".join(cube(r, c, cells[(r, c)]["level"], cells[(r, c)]["count"])
                for r, c in sorted(cells, key=lambda k: (k[0] + k[1], k[1])))
# --- endgame: freeze, fade, angel XVSVT descends, meteors, restore, angel leaves ---
endgame_template = """
<g opacity="0">
<animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite"
 keyTimes="0;0.72;0.74;0.97;0.99;1" values="0;0;1;1;0;0"/>
<rect x="0" y="0" width="{W_}" height="{H_}" fill="#ffffff" opacity="0.55"/>
<g>
<animateTransform attributeName="transform" type="translate" dur="{DUR}s" repeatCount="indefinite"
 keyTimes="0;0.74;0.80;0.93;0.97;1" values="0 -90;0 -90;0 0;0 0;0 -90;0 -90"/>
<ellipse cx="{W2}" cy="86" rx="34" ry="8" fill="none" stroke="#facc15" stroke-width="3"/>
<polygon points="{W2m52},150 {W2m8},112 {W2m2},150" fill="#e0e7ff"/>
<polygon points="{W2p52},150 {W2p8},112 {W2p2},150" fill="#e0e7ff"/>
<polygon points="{W2},104 {W2p20},168 {W2m20},168" fill="#f8fafc"/>
<circle cx="{W2}" cy="98" r="13" fill="#fde68a"/>
<text x="{W2}" y="80" text-anchor="middle" fill="#8b5cf6" font-size="15" font-weight="700">xvsvt</text>
</g>
<text x="{W2}" y="196" text-anchor="middle" fill="#241b2e" font-size="12.5">{angel_text}</text>
<text x="{W62}" y="{H58}" font-size="22">❗</text>
<text x="{W70}" y="{H64}" font-size="22">❗</text>
<text x="{W55}" y="{H66}" font-size="22">❗</text>
<defs>
<linearGradient id="meteorTrail" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#f97316" stop-opacity="0"/>
<stop offset="0.7" stop-color="#fb923c" stop-opacity="0.55"/>
<stop offset="1" stop-color="#fef3c7" stop-opacity="0.95"/>
</linearGradient>
<radialGradient id="meteorHead">
<stop offset="0" stop-color="#ffffff"/>
<stop offset="0.35" stop-color="#fde68a"/>
<stop offset="0.75" stop-color="#f97316"/>
<stop offset="1" stop-color="#991b1b" stop-opacity="0"/>
</radialGradient>
</defs>
<g opacity="0">
<animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite"
 keyTimes="0;0.86;0.875;0.92;0.94;1" values="0;0;1;1;0;0"/>
<animateTransform attributeName="transform" type="translate" dur="{DUR}s" repeatCount="indefinite"
 keyTimes="0;0.86;0.92;1" values="-220 -160;-220 -160;40 30;40 30"/>
<polygon points="{W62},{H60} {W62m90},{H60m70} {W62m18},{H60p4}" fill="url(#meteorTrail)"/>
<polygon points="{W72},{H66} {W72m80},{H66m62} {W72m14},{H66p4}" fill="url(#meteorTrail)"/>
<circle cx="{W62}" cy="{H60}" r="17" fill="url(#meteorHead)"/>
<circle cx="{W72}" cy="{H66}" r="14" fill="url(#meteorHead)"/>
<circle cx="{W62m24}" cy="{H60m18}" r="2.2" fill="#fdba74"/>
<circle cx="{W62m44}" cy="{H60m34}" r="1.6" fill="#fed7aa"/>
<circle cx="{W72m20}" cy="{H66m15}" r="1.8" fill="#fdba74"/>
</g>
<g opacity="0">
<animate calcMode="discrete" attributeName="opacity" dur="{DUR}s" repeatCount="indefinite"
 keyTimes="0;0.915;0.925;0.95;1" values="0;0;0.9;0;0"/>
<ellipse cx="{W62p40}" cy="{H60p30}" rx="70" ry="20" fill="#fef3c7"/>
<ellipse cx="{W72p40}" cy="{H66p30}" rx="54" ry="16" fill="#ffedd5"/>
</g>
</g>
"""

legend = ""
for i, level in enumerate(range(5)):
    x = W - 150 + i * 24
    top_c, _, _ = SHADES[level]
    legend += f'<polygon points="{x},{H-24} {x+8},{H-20} {x},{H-16} {x-8},{H-20}" fill="{top_c}"/>'

# export simulation for WebP recording (simulation itself uncompressed)
pathlib.Path(__file__).with_name("sim.json").write_text(json.dumps({
    "cells": [[r, c, v["level"], v["count"]] for (r, c), v in cells.items()],
    "max_count": max_count, "total_steps": _total_steps,
    "snakes": [{"birth": sn["birth"], "path": sn["path"]} for sn in _snakes],
    "eggs": _eggs,
    "cube_events": {f"{r},{c}": v for (r, c), v in _cube_events.items()},
    "shades": SHADES, "total": total,
}), encoding="utf-8")
ANGEL = {
    "README.md": "You ate all my contributions, so I will 'eat' you, then create cuboids",
    "README.zh-CN.md": "你们吃掉了我所有的贡献，那么我会‘吃掉’你们，然后创建长方体",
    "README.zh-TW.md": "你們吃掉了我所有的貢獻，那麼我會「吃掉」你們，然後創建長方體",
    "README.ja.md": "私の貢献を全部食べたね。なら私が君たちを「食べて」、直方体を作ろう",
    "README.ru.md": "Вы съели все мои вклады, так что я «съем» вас, а затем создам кубоиды",
    "README.fa.md": "همهٔ مشارکت‌هایم را خوردید، پس من شما را «می‌خورم» و بعد مکعب‌مستطیل می‌سازم",
    "README.ko.md": "내 기여를 전부 먹었으니, 내가 너희를 '먹고' 직육면체를 만들겠다",
    "README.fr.md": "Vous avez mangé toutes mes contributions, alors je vais vous « manger », puis créer des cuboïdes",
    "README.it.md": "Avete mangiato tutti i miei contributi, quindi vi «mangerò» e poi creerò cuboidi",
}
root = pathlib.Path(__file__).resolve().parent.parent
for _readme, angel_text in ANGEL.items():
    endgame = endgame_template.format(
        W_=W, H_=H, W2=W/2, W62=W*0.62, W70=W*0.70, W55=W*0.55, W72=W*0.72, W54=W*0.54,
        H58=H*0.58, H64=H*0.64, H66=H*0.66, H60=H*0.60, H68=H*0.68,
        W2m52=W/2-52, W2m8=W/2-8, W2m2=W/2-2, W2p52=W/2+52, W2p8=W/2+8, W2p2=W/2+2,
        W2p20=W/2+20, W2m20=W/2-20, DUR=DUR, angel_text=angel_text,
        W62m90=W*0.62-90, H60m70=H*0.60-70, W62m18=W*0.62-18, H60p4=H*0.60+4,
        W72m80=W*0.72-80, H66m62=H*0.66-62, W72m14=W*0.72-14, H66p4=H*0.66+4,
        W62m24=W*0.62-24, H60m18=H*0.60-18, W62m44=W*0.62-44, H60m34=H*0.60-34,
        W72m20=W*0.72-20, H66m15=H*0.66-15, W62p40=W*0.62+40, H60p30=H*0.60+30,
        W72p40=W*0.72+40, H66p30=H*0.66+30)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="'Segoe UI', Ubuntu, sans-serif">
<text x="28" y="36" fill="{ACCENT}" font-size="19" font-weight="700">{USER} Contributions</text>
<text x="28" y="60" fill="{MUTED}" font-size="13">{(SEASON[0] + " · ") if SEASON else ""}{total} contributions in the last year · {user["public_repos"]} public repos · {user["followers"]} followers · {stars} stars</text>
{polys}
{endgame}
<text x="{W-178}" y="{H-16}" fill="{MUTED}" font-size="11">Less</text>
{legend}
<text x="{W-24}" y="{H-16}" fill="{MUTED}" font-size="11">More</text>
</svg>
'''
    svg = re.sub(r">\s+<", "><", svg)
    svg = re.sub(r"(\d+\.\d{3,})", lambda m: f"{float(m.group(1)):.2f}", svg)
    digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
    lang = _readme.replace("README", "").replace(".md", "").strip(".") or "en"
    name = f"contributions-{lang}-{digest}.svg"
    path = root / "assets" / name
    path.write_text(svg, encoding="utf-8")
    text = (root / _readme).read_text(encoding="utf-8")
    text = re.sub(r"assets/contributions-[A-Za-z0-9-]+\.svg", f"assets/{name}", text)
    (root / _readme).write_text(text, encoding="utf-8")
    print(f"wrote {path}")
_keep = set()
for _readme in ANGEL:
    _keep.update(re.findall(r"assets/(contributions-[A-Za-z0-9-]+\.svg)",
                            (root / _readme).read_text(encoding="utf-8")))
for old_file in (root / "assets").glob("contributions-*.svg"):
    if old_file.name not in _keep:
        old_file.unlink()
print(f"steps={_total_steps} snakes={[len(s[chr(39)+chr(39)] ) if False else len(s["path"]) for s in _snakes]} eggs={_eggs} path={len(_path)} permanent={len(_permanent)}/{len(_cuboids)} left={sorted(_cuboids-_permanent)} present={sorted(_present)}")
print(f"wrote {path}: {W}x{H}, cells={len(cells)}, total={total}, max_day={max_count}")
