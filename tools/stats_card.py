#!/usr/bin/env python3
"""Generate assets/stats.svg from the GitHub API. No third-party services."""
import json, os, pathlib, urllib.request
from xml.sax.saxutils import escape

USER = "XVSVTsama"
ACCENT = "#8b5cf6"
MUTED = "#9a8fb5"
LANG_COLORS = {"JavaScript": "#f7df1e", "Python": "#ffd343", "Kotlin": "#7f52ff",
               "Go": "#00add8", "Java": "#ed8b00", "HTML": "#e34c26", "CSS": "#563d7c",
               "Shell": "#89e051", "TypeScript": "#3178c6"}

def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-card"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

user = api(f"/users/{USER}")
repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
own = [r for r in repos if not r["fork"]]
stars = sum(r["stargazers_count"] for r in own)
langs = {}
for r in own:
    if r["size"] == 0:
        continue
    for name, size in api(f"/repos/{USER}/{r['name']}/languages").items():
        langs[name] = langs.get(name, 0) + size
top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
total = sum(v for _, v in top) or 1

stats = [("Public repos", user["public_repos"]), ("Followers", user["followers"]),
         ("Total stars", stars)]
rows = ""
for i, (label, value) in enumerate(stats):
    y = 78 + i * 32
    rows += (f'<text x="28" y="{y}" fill="{MUTED}" font-size="14">{label}</text>'
             f'<text x="215" y="{y}" fill="{ACCENT}" font-size="15" font-weight="700" text-anchor="end">{value}</text>\n')
bars = ""
for i, (name, size) in enumerate(top):
    y = 66 + i * 27
    pct = size / total * 100
    width = max(4, pct / 100 * 150)
    color = LANG_COLORS.get(name, ACCENT)
    bars += (f'<text x="245" y="{y}" fill="{MUTED}" font-size="12">{escape(name)}</text>'
             f'<rect x="330" y="{y - 10}" width="150" height="8" rx="4" fill="{MUTED}" opacity="0.25"/>'
             f'<rect x="330" y="{y - 10}" width="{width:.1f}" height="8" rx="4" fill="{color}"/>'
             f'<text x="488" y="{y}" fill="{MUTED}" font-size="11" text-anchor="end">{pct:.0f}%</text>\n')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" font-family="'Segoe UI', Ubuntu, sans-serif">
<rect x="1" y="1" width="493" height="193" rx="10" fill="none" stroke="{ACCENT}" stroke-opacity="0.35"/>
<text x="28" y="40" fill="{ACCENT}" font-size="18" font-weight="700">{USER} GitHub Stats</text>
{rows}{bars}</svg>
'''
path = pathlib.Path(__file__).resolve().parent.parent / "assets" / "stats.svg"
path.parent.mkdir(exist_ok=True)
path.write_text(svg, encoding="utf-8")
print(f"wrote {path}: repos={user['public_repos']} followers={user['followers']} stars={stars} langs={[n for n, _ in top]}")
