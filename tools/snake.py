#!/usr/bin/env python3
"""Generate assets/snake.svg: purple snake eating the contribution grid (animated)."""
import pathlib, re, urllib.request

USER = "XVSVTsama"
SHADES = ["#2c2638", "#573da3", "#7148d6", "#8b5cf6", "#c4b5fd"]
EMPTY = "#1d1826"
DUR = 28  # seconds per loop

req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                             headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
cells = {}
for m in re.finditer(r'id="contribution-day-component-(\d+)-(\d+)" data-level="(\d)"', html):
    cells[(int(m.group(1)), int(m.group(2)))] = int(m.group(3))
assert len(cells) > 300
max_col = max(c for _, c in cells)

# boustrophedon path: down one column, up the next
path = []
for col in range(max_col + 1):
    rows = range(7) if col % 2 == 0 else range(6, -1, -1)
    path += [(r, col) for r in rows]
path = [p for p in path if p in cells]
index = {p: i for i, p in enumerate(path)}
n = len(path)

CELL, GAP, X0, Y0 = 11, 3, 14, 14
W = X0 * 2 + (max_col + 1) * (CELL + GAP) - GAP
H = Y0 * 2 + 7 * (CELL + GAP) - GAP

def center(r, c):
    return X0 + c * (CELL + GAP) + CELL / 2, Y0 + r * (CELL + GAP) + CELL / 2

rects = ""
for (r, c), level in cells.items():
    x, y = X0 + c * (CELL + GAP), Y0 + r * (CELL + GAP)
    t = index[(r, c)] / n
    if level == 0:
        rects += f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{EMPTY}"/>'
    else:
        rects += (f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{SHADES[level]}">'
                  f'<animate attributeName="fill" dur="{DUR}s" repeatCount="indefinite" '
                  f'keyTimes="0;{t:.4f};{min(t + 0.004, 1):.4f};0.985;1" '
                  f'values="{SHADES[level]};{SHADES[level]};{EMPTY};{EMPTY};{SHADES[level]}"/></rect>')

motion = "M" + " L".join(f"{center(r, c)[0]:.0f},{center(r, c)[1]:.0f}" for r, c in path)
segments = ""
for i in range(6):
    r_seg = 6.5 - i * 0.7
    color = ["#e9d5ff", "#c4b5fd", "#a78bfa", "#8b5cf6", "#7148d6", "#573da3"][i]
    segments += (f'<circle r="{r_seg:.1f}" fill="{color}">'
                 f'<animateMotion dur="{DUR}s" repeatCount="indefinite" begin="{-i * DUR / n * 1.6:.2f}s" '
                 f'path="{motion}"/></circle>')
# eyes on head
segments += (f'<circle r="1.6" fill="#241b2e"><animateMotion dur="{DUR}s" repeatCount="indefinite" '
             f'path="{motion}"/></circle>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
{rects}
{segments}
</svg>
'''
path_out = pathlib.Path(__file__).resolve().parent.parent / "assets" / "snake.svg"
path_out.write_text(svg, encoding="utf-8")
print(f"wrote {path_out}: {W}x{H}, cells={len(cells)}")
