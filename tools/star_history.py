#!/usr/bin/env python3
"""Star history for all public repos, one chart, purple lines."""
import hashlib, json, os, pathlib, re, subprocess, urllib.request
from datetime import datetime, timezone

ACCENT = "#8b5cf6"; MUTED = "#9a8fb5"
COLORS = ["#c4b5fd", "#a78bfa", "#8b5cf6", "#7c3aed", "#6d28d9",
          "#e879f9", "#67e8f9", "#f0abfc", "#818cf8", "#5b21b6"]

def graphql(query):
    helper = pathlib.Path.home() / "workspace/custom-connectors/custom.legacy-github/bin/gh-api"
    if not os.environ.get("GITHUB_TOKEN") and helper.exists():
        out = subprocess.run([str(helper), "POST", "/graphql", "--data",
                              json.dumps({"query": query})],
                             capture_output=True, text=True, check=True)
        return json.loads(out.stdout)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-card",
               "Content-Type": "application/json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

data = graphql('{ user(login:"XVSVTsama") { repositories(first:100, ownerAffiliations:OWNER, '
               'privacy:PUBLIC) { nodes { name isFork stargazerCount } } } }')
repos = [n for n in data["data"]["user"]["repositories"]["nodes"]
         if not n["isFork"]]
repos.sort(key=lambda n: -n["stargazerCount"])
series = {}
for repo in repos:
    times, cursor = [], None
    while True:
        after = f', after: "{cursor}"' if cursor else ""
        d = graphql('{ repository(owner:"XVSVTsama", name:"%s") { stargazers(first:100%s) '
                    '{ pageInfo { hasNextPage endCursor } edges { starredAt } } } }'
                    % (repo["name"], after))
        page = d["data"]["repository"]["stargazers"]
        times += [datetime.fromisoformat(e["starredAt"].replace("Z", "+00:00"))
                  for e in page["edges"]]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    series[repo["name"]] = sorted(times)
assert series
all_times = [t for v in series.values() for t in v]
t0, t1 = min(all_times), max(max(all_times), datetime.now(timezone.utc))
max_n = max(len(v) for v in series.values())
W, H, L, R, T, B = 640, 340, 44, 190, 52, 34
def X(t): return L + (t - t0) / (t1 - t0) * (W - L - R)
def Y(n): return H - B - n / max_n * (H - T - B)
grid = "".join(
    f'<line x1="{L}" y1="{Y(max_n*i/4):.1f}" x2="{W-R}" y2="{Y(max_n*i/4):.1f}" stroke="#3a3348"/>'
    f'<text x="{L-6}" y="{Y(max_n*i/4)+4:.1f}" text-anchor="end" fill="{MUTED}" font-size="10">{round(max_n*i/4)}</text>'
    for i in range(5))
lines, legend = "", ""
for i, (name, times) in enumerate(series.items()):
    color = COLORS[i % len(COLORS)]
    pts = [(X(t0), Y(0))]
    for j, t in enumerate(times, 1):
        pts.append((X(t), Y(j - 1))); pts.append((X(t), Y(j)))
    pts.append((X(t1), Y(len(times))))
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    lines += (f'<path d="{line}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round">'
              f'<animate attributeName="stroke-dasharray" dur="2s" fill="freeze" values="0 3000;3000 0"/></path>'
              f'<circle cx="{X(times[-1]) if times else X(t1):.1f}" cy="{Y(len(times)):.1f}" r="3.5" fill="{color}"/>')
    ly = T + 8 + i * 20
    legend += (f'<line x1="{W-R+14}" y1="{ly}" x2="{W-R+34}" y2="{ly}" stroke="{color}" stroke-width="3"/>'
               f'<text x="{W-R+40}" y="{ly+4}" fill="#e9d5ff" font-size="11">{name} {len(times)}★</text>')
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="'Segoe UI', Ubuntu, sans-serif">
<rect width="{W}" height="{H}" fill="#171221"/>
<text x="28" y="34" fill="{ACCENT}" font-size="17" font-weight="700">Star History · All Repositories</text>
{grid}{lines}{legend}
<text x="{L}" y="{H-10}" fill="{MUTED}" font-size="11">{t0:%Y-%m-%d}</text>
<text x="{W-R}" y="{H-10}" text-anchor="end" fill="{MUTED}" font-size="11">{t1:%Y-%m-%d}</text>
</svg>
'''
root = pathlib.Path(__file__).resolve().parent.parent
digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
name = f"star-history-{digest}.svg"
for old in (root / "assets").glob("star-history-*.svg"):
    if old.name != name:
        old.unlink()
(root / "assets" / name).write_text(svg, encoding="utf-8")
for readme in root.glob("README*.md"):
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"assets/star-history-[A-Za-z0-9-]+\.svg", f"assets/{name}", text)
    readme.write_text(text, encoding="utf-8")
print(f"wrote assets/{name}: {len(series)} repos")
