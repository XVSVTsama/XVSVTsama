#!/usr/bin/env python3
"""Generate assets/star-history.svg: cumulative stars for XVSVT-Clash-Config."""
import hashlib, json, os, pathlib, re, urllib.request
from datetime import datetime, timezone

REPO = "XVSVTsama/XVSVT-Clash-Config"; ACCENT = "#8b5cf6"; MUTED = "#9a8fb5"
def graphql(query):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-card",
               "Content-Type": "application/json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    if not os.environ.get("GITHUB_TOKEN"):
        helper = pathlib.Path.home() / "workspace/custom-connectors/custom.legacy-github/bin/gh-api"
        if helper.exists():
            import subprocess
            out = subprocess.run([str(helper), "POST", "/graphql", "--data",
                                  json.dumps({"query": query})],
                                 capture_output=True, text=True, check=True)
            return json.loads(out.stdout)
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

times, cursor = [], None
while True:
    after = f', after: "{cursor}"' if cursor else ""
    data = graphql('{ repository(owner: "XVSVTsama", name: "XVSVT-Clash-Config") '
                   f'{{ stargazers(first: 100{after}) {{ pageInfo {{ hasNextPage endCursor }} '
                   'edges { starredAt } } } }')
    if "data" not in data or not data["data"].get("repository"):
        print("graphql error:", data.get("errors"))
        break
    page = data["data"]["repository"]["stargazers"]
    times += [datetime.fromisoformat(e["starredAt"].replace("Z", "+00:00")) for e in page["edges"]]
    if not page["pageInfo"]["hasNextPage"]:
        break
    cursor = page["pageInfo"]["endCursor"]
times.sort()
if not times:
    print("no star data (token scope?), keeping existing svg")
    raise SystemExit(0)
assert times
t0, t1 = times[0], max(times[-1], datetime.now(timezone.utc))
W, H, L, R, T, B = 640, 240, 44, 20, 52, 34
def X(t): return L + (t - t0) / (t1 - t0) * (W - L - R)
def Y(n): return H - B - n / len(times) * (H - T - B)
pts = [(X(t0), Y(0))]
for i, t in enumerate(times, 1):
    pts.append((X(t), Y(i - 1))); pts.append((X(t), Y(i)))
pts.append((X(t1), Y(len(times))))
line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
area = line + f" L{W-R},{H-B} L{L},{H-B} Z"
grid = "".join(f'<line x1="{L}" y1="{Y(len(times)*i/4):.1f}" x2="{W-R}" y2="{Y(len(times)*i/4):.1f}" stroke="#3a3348" stroke-width="1"/>'
               f'<text x="{L-6}" y="{Y(len(times)*i/4)+4:.1f}" text-anchor="end" fill="{MUTED}" font-size="10">{round(len(times)*i/4)}</text>'
               for i in range(5))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="'Segoe UI', Ubuntu, sans-serif">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#a78bfa" stop-opacity="0.55"/>
<stop offset="1" stop-color="#7c3aed" stop-opacity="0.03"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="#171221"/>
<text x="28" y="34" fill="{ACCENT}" font-size="17" font-weight="700">XVSVT-Clash-Config Star History</text>
{grid}
<path d="{area}" fill="url(#g)"/>
<path d="{line}" fill="none" stroke="#a78bfa" stroke-width="2.5" stroke-linejoin="round">
<animate attributeName="stroke-dasharray" dur="2s" fill="freeze" values="0 2000;2000 0"/></path>
<circle cx="{X(times[-1]):.1f}" cy="{Y(len(times)):.1f}" r="9" fill="#8b5cf6" opacity="0.35"/>
<circle cx="{X(times[-1]):.1f}" cy="{Y(len(times)):.1f}" r="4" fill="#c4b5fd"/>
<text x="{X(times[-1])-8:.1f}" y="{Y(len(times))-14:.1f}" text-anchor="end" fill="#c4b5fd" font-size="15" font-weight="700">{len(times)} ★</text>
<text x="{L}" y="{H-10}" fill="{MUTED}" font-size="11">{t0:%Y-%m-%d}</text>
<text x="{W-R}" y="{H-10}" text-anchor="end" fill="{MUTED}" font-size="11">{t1:%Y-%m-%d}</text>
</svg>
'''
root = pathlib.Path(__file__).resolve().parent.parent
digest = hashlib.sha256(svg.encode()).hexdigest()[:8]
name = f"star-history-{digest}.svg"
for old_file in (root / "assets").glob("star-history-*.svg"):
    if old_file.name != name:
        old_file.unlink()
path = root / "assets" / name
path.write_text(svg, encoding="utf-8")
for readme in root.glob("README*.md"):
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"assets/star-history-[A-Za-z0-9-]+\.svg", f"assets/{name}", text)
    text = text.replace("assets/star-history.svg", f"assets/{name}")
    readme.write_text(text, encoding="utf-8")
print(f"wrote {path}")
