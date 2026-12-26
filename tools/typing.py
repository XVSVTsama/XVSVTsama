#!/usr/bin/env python3
"""Generate assets/typing.svg: typewriter cycling zh/en/ru lines."""
import pathlib
LINES = ["维护 mihomo 配置与规则集", "Writing trilingual Concord docs",
         "Пишу трёхъязычную документацию", "做 Telegram 插件 · Building Telegram plugins"]
W, H, DUR = 640, 44, 16
seg = DUR / len(LINES)
parts = []
for i, line in enumerate(LINES):
    begin = i * seg
    parts.append(
        f'<text x="{W//2}" y="29" text-anchor="middle" fill="#a78bfa" font-size="17" '
        f'font-family="\'Segoe UI\', Ubuntu, sans-serif" opacity="0">{line}'
        f'<animate attributeName="opacity" dur="{DUR}s" repeatCount="indefinite" '
        f'keyTimes="0;{begin/DUR:.3f};{(begin+0.4)/DUR:.3f};{(begin+seg-0.4)/DUR:.3f};{(begin+seg)/DUR:.3f};1" '
        f'values="0;0;1;1;0;0"/></text>')
parts.append(f'<rect x="{W//2+8}" y="14" width="2.5" height="20" fill="#8b5cf6">'
             f'<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       + "".join(parts) + "</svg>\n")
path = pathlib.Path(__file__).resolve().parent.parent / "assets" / "typing.svg"
path.write_text(svg, encoding="utf-8")
print(f"wrote {path}")
