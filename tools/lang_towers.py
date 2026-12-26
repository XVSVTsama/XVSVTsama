#!/usr/bin/env python3
"""Generate assets/lang-towers.svg: isometric language towers."""
import hashlib, json, math, os, pathlib, re, urllib.request
from xml.sax.saxutils import escape

USER = "XVSVTsama"; ACCENT = "#8b5cf6"; MUTED = "#9a8fb5"
COLORS = {"JavaScript": "#f7df1e", "Python": "#ffd343", "Kotlin": "#7f52ff", "Go": "#00add8",
          "Java": "#ed8b00", "HTML": "#e34c26", "CSS": "#8b5cf6", "Shell": "#89e051",
          "TypeScript": "#3178c6", "Rust": "#dea584"}

def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-card"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

repos = [r for r in api(f"/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]
langs = {}
for r in repos:
    if r["size"]:
        for name, size in api(f"/repos/{USER}/{r['name']}/languages").items():
            langs[name] = langs.get(name, 0) + size
top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
total = sum(v for _, v in top) or 1
max_v = top[0][1]

W, H, base_y = 640, 300, 238
slot = W / len(top)
parts = [f'<text x="28" y="36" fill="{ACCENT}" font-size="18" font-weight="700">Language Towers</text>']
for i, (name, size) in enumerate(top):
    cx = slot * i + slot / 2
    h = 26 + 150 * math.sqrt(size / max_v)
    tw, th = 46, 23
    y = base_y
    color = COLORS.get(name, ACCENT)
    parts.append(
        f'<polygon points="{cx-tw/2},{y-h+th/2} {cx},{y-h+th} {cx},{y+th} {cx-tw/2},{y+th/2}" fill="{color}" opacity="0.55"/>'
        f'<polygon points="{cx+tw/2},{y-h+th/2} {cx},{y-h+th} {cx},{y+th} {cx+tw/2},{y+th/2}" fill="{color}" opacity="0.8"/>'
        f'<polygon points="{cx},{y-h} {cx+tw/2},{y-h+th/2} {cx},{y-h+th} {cx-tw/2},{y-h+th/2}" fill="{color}"/>'
        f'<text x="{cx}" y="{y+th+22}" text-anchor="middle" fill="{MUTED}" font-size="12">{escape(name)}</text>'
        f'<text x="{cx}" y="{y-h-10}" text-anchor="middle" fill="{ACCENT}" font-size="12" font-weight="700">{size/total*100:.0f}%</text>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       f'font-family="\'Segoe UI\', Ubuntu, sans-serif">' + "".join(parts) + "</svg>\n")
root = pathlib.Path(__file__).resolve().parent.parent
digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
name = f"lang-towers-{digest}.svg"
for old_file in (root / "assets").glob("lang-towers-*.svg"):
    if old_file.name != name:
        old_file.unlink()
path = root / "assets" / name
path.write_text(svg, encoding="utf-8")
for readme in root.glob("README*.md"):
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"assets/lang-towers-[A-Za-z0-9-]+\.svg", f"assets/{name}", text)
    text = text.replace("assets/lang-towers.svg", f"assets/{name}")
    readme.write_text(text, encoding="utf-8")
print(f"wrote {path}")
