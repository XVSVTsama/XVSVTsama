#!/usr/bin/env python3
"""Isometric purple contribution graph with a rise-from-ground entrance."""
import hashlib, json, math, os, pathlib, re, urllib.request

USER = "XVSVTsama"
SHADES = {
    0: ("#3a3348", "#2c2638", "#241e30"),
    1: ("#7c3aed", "#6d28d9", "#5b21b6"),
    2: ("#8b5cf6", "#7c3aed", "#6d28d9"),
    3: ("#a78bfa", "#8b5cf6", "#7c3aed"),
    4: ("#c4b5fd", "#a78bfa", "#8b5cf6"),
}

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
    cells[(int(m.group(2)), int(m.group(3)))] = {"level": int(m.group(4)), "count": 0}
for m in re.finditer(r'for="contribution-day-component-(\d+)-(\d+)"[^>]*>([^<]*)</tool-tip>', html):
    row, col = int(m.group(1)), int(m.group(2))
    cm = re.match(r"(\d+) contribution", m.group(3))
    if (row, col) in cells and cm:
        cells[(row, col)]["count"] = int(cm.group(1))
assert len(cells) > 300
total = sum(c["count"] for c in cells.values())
max_count = max(c["count"] for c in cells.values()) or 1
user = api(f"/users/{USER}")
repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
stars = sum(r["stargazers_count"] for r in repos if not r["fork"])

TW, TH = 15.0, 7.5
max_col = max(c for _, c in cells)
W = int((max_col + 7) * TW / 2 + 60)
base_y = 92
H = int(base_y + (max_col + 7) * TH / 2 + 56)
origin_x = 30 + 6 * TW / 2

def ease(t):
    u = t - 1
    return 1 + 2.2 * u ** 3 + 1.2 * u ** 2

def cube(row, col, level, count):
    x = origin_x + (col - row) * TW / 2
    y = base_y + (col + row) * TH / 2
    base = (f'<polygon points="{x},{y} {x+TW/2},{y+TH/2} {x},{y+TH} {x-TW/2},{y+TH/2}" '
            f'fill="{SHADES[0][0]}"/>')
    if level == 0:
        return base
    h = 6 + 54 * math.sqrt(count / max_count)
    top_c, left_c, right_c = SHADES[level]
    def points_at(frac):
        hh = 2 + (h - 2) * frac
        return {
            "top": f"{x},{y-hh:.1f} {x+TW/2},{y-hh+TH/2:.1f} {x},{y-hh+TH:.1f} {x-TW/2},{y-hh+TH/2:.1f}",
            "left": f"{x-TW/2},{y-hh+TH/2:.1f} {x},{y-hh+TH:.1f} {x},{y+TH} {x-TW/2},{y+TH/2}",
            "right": f"{x+TW/2},{y-hh+TH/2:.1f} {x},{y-hh+TH:.1f} {x},{y+TH} {x+TW/2},{y+TH/2}",
        }
    # entrance: rise from ground, staggered left to right, easeOutBack, once
    begin = col * 0.03 + row * 0.01
    steps = [0, 0.35, 0.7, 1.0]
    def rise(face):
        vals = ";".join(points_at(max(ease(t), 0.01))[face] for t in steps)
        return (f'<animate attributeName="points" dur="1.2s" begin="{begin:.2f}s" '
                f'fill="freeze" keyTimes="0;0.35;0.7;1" values="{vals}"/>')
    return (base
            + f'<polygon points="{points_at(0.01)["left"]}" fill="{left_c}">{rise("left")}</polygon>'
            + f'<polygon points="{points_at(0.01)["right"]}" fill="{right_c}">{rise("right")}</polygon>'
            + f'<polygon points="{points_at(0.01)["top"]}" fill="{top_c}">{rise("top")}</polygon>')

polys = "".join(cube(r, c, cells[(r, c)]["level"], cells[(r, c)]["count"])
                for r, c in sorted(cells, key=lambda k: (k[0] + k[1], k[1])))
legend = "".join(
    f'<polygon points="{W-150+i*24},{H-24} {W-142+i*24},{H-20} {W-150+i*24},{H-16} {W-158+i*24},{H-20}" fill="{SHADES[i][0]}"/>'
    for i in range(5))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="'Segoe UI', Ubuntu, sans-serif">
<rect width="{W}" height="{H}" fill="#171221"/>
<text x="28" y="36" fill="#8b5cf6" font-size="19" font-weight="700">{USER} Contributions</text>
<text x="28" y="60" fill="#9a8fb5" font-size="13">{total} contributions in the last year · {user["public_repos"]} public repos · {user["followers"]} followers · {stars} stars</text>
{polys}
<text x="{W-178}" y="{H-16}" fill="#9a8fb5" font-size="11">Less</text>
{legend}
<text x="{W-24}" y="{H-16}" fill="#9a8fb5" font-size="11">More</text>
</svg>
'''
root = pathlib.Path(__file__).resolve().parent.parent
digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
name = f"contributions-{digest}.svg"
for old in (root / "assets").glob("contributions-*"):
    if old.name != name:
        old.unlink()
(root / "assets" / name).write_text(svg, encoding="utf-8")
for readme in root.glob("README*.md"):
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"assets/contributions-[A-Za-z0-9-]+\.svg", f"assets/{name}", text)
    readme.write_text(text, encoding="utf-8")
print(f"wrote assets/{name}: {W}x{H}, cells={len(cells)}, total={total}")
