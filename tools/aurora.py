#!/usr/bin/env python3
"""Generate assets/aurora.svg: animated purple aurora banner."""
import pathlib, random

random.seed(20261226)
W, H = 900, 220
stars = ""
for _ in range(90):
    x, y = random.uniform(0, W), random.uniform(0, H * 0.75)
    r = random.uniform(0.6, 1.8)
    dur = random.uniform(2.2, 5.5)
    stars += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#e9d5ff">'
              f'<animate attributeName="opacity" values="0.15;0.95;0.15" dur="{dur:.1f}s" '
              f'begin="{-random.uniform(0, dur):.1f}s" repeatCount="indefinite"/></circle>')

def band(y, color, opacity, dur, amp):
    return (f'<path fill="{color}" opacity="{opacity}" d="M0,{y} C150,{y-amp} 300,{y+amp} 450,{y} '
            f'C600,{y-amp} 750,{y+amp} 900,{y} L900,0 L0,0 Z">'
            f'<animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="'
            f'M0,{y} C150,{y-amp} 300,{y+amp} 450,{y} C600,{y-amp} 750,{y+amp} 900,{y} L900,0 L0,0 Z;'
            f'M0,{y+amp//2} C150,{y+amp} 300,{y-amp} 450,{y-amp//2} C600,{y+amp} 750,{y-amp} 900,{y+amp//2} L900,0 L0,0 Z;'
            f'M0,{y} C150,{y-amp} 300,{y+amp} 450,{y} C600,{y-amp} 750,{y+amp} 900,{y} L900,0 L0,0 Z"/></path>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Georgia, 'Times New Roman', serif">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#120d1f"/><stop offset="0.7" stop-color="#241b2e"/><stop offset="1" stop-color="#2e2140"/>
</linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff" stop-opacity="0.9"/>
</linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#sky)"/>
{stars}
{band(86, "#8b5cf6", 0.30, 11, 34)}
{band(64, "#a78bfa", 0.22, 14, 26)}
{band(108, "#6d28d9", 0.20, 17, 40)}
<circle cx="792" cy="52" r="17" fill="#f5f0ff" opacity="0.92"/>
<circle cx="784" cy="46" r="15" fill="#1a1228" opacity="0.55"/>
<text x="{W//2}" y="128" text-anchor="middle" fill="#f5f0ff" font-size="52" font-weight="700" letter-spacing="10">XVSVT</text>
<text x="{W//2}" y="162" text-anchor="middle" fill="#c4b5fd" font-size="16" font-style="italic" letter-spacing="2">melancholy 🔹 violin 🔹 solo 💎 vol.Ø</text>
<rect y="{H-26}" width="{W}" height="26" fill="url(#fade)" opacity="0.12"/>
</svg>
'''
path = pathlib.Path(__file__).resolve().parent.parent / "assets" / "aurora.svg"
path.write_text(svg, encoding="utf-8")
print(f"wrote {path}")
