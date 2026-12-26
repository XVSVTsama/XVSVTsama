#!/usr/bin/env python3
"""Record simulation to animated WebP per language (angel text)."""
import json, math, pathlib
from PIL import Image, ImageDraw, ImageFont
root = pathlib.Path(__file__).resolve().parent
sim = json.loads((root / "tools/sim.json").read_text())
cells = {(r, c): (lvl, cnt) for r, c, lvl, cnt in sim["cells"]}
max_col = max(c for _, c in cells)
TW, TH, SCALE = 15.0, 7.5, 2
W = int((max_col + 7) * TW / 2 + 60); base_y = 92
H = int(base_y + (max_col + 7) * TH / 2 + 56)
origin_x = 30 + 6 * TW / 2
SHADES = {int(k): tuple(v) for k, v in sim["shades"].items()}
SNAKE = ("#c4b5fd", "#7c3aed", "#4c1d95")
ANGEL = {
 "en": "You ate all my contributions, so I will 'eat' you, then create cuboids",
 "zh-CN": "你们吃掉了我所有的贡献，那么我会‘吃掉’你们，然后创建长方体",
 "zh-TW": "你們吃掉了我所有的貢獻，那麼我會「吃掉」你們，然後創建長方體",
 "ja": "私の貢献を全部食べたね。なら私が君たちを「食べて」、直方体を作ろう",
 "ru": "Вы съели все мои вклады, так что я «съем» вас, а затем создам кубоиды",
 "fa": "همهٔ مشارکت‌هایم را خوردید، پس من شما را «می‌خورم» و بعد مکعب‌مستطیل می‌سازم",
 "ko": "내 기여를 전부 먹었으니, 내가 너희를 '먹고' 직육면체를 만들겠다",
 "fr": "Vous avez mangé toutes mes contributions, alors je vais vous « manger », puis créer des cuboïdes",
 "it": "Avete mangiato tutti i miei contributi, quindi vi «mangerò» e poi creerò cuboidi",
}
README = {"en":"README.md","zh-CN":"README.zh-CN.md","zh-TW":"README.zh-TW.md","ja":"README.ja.md",
          "ru":"README.ru.md","fa":"README.fa.md","ko":"README.ko.md","fr":"README.fr.md","it":"README.it.md"}
def xy(r, c): return origin_x + (c - r) * TW / 2, base_y + (c + r) * TH / 2
def cube(d, r, c, h, shades, w=TW):
    x, y = xy(r, c); th = w / 2
    d.polygon([(x-w/2,y-h+th/2),(x,y-h+th),(x,y+th),(x-w/2,y+th/2)], fill=shades[1])
    d.polygon([(x+w/2,y-h+th/2),(x,y-h+th),(x,y+th),(x+w/2,y+th/2)], fill=shades[2])
    d.polygon([(x,y-h),(x+w/2,y-h+th/2),(x,y-h+th),(x-w/2,y-h+th/2)], fill=shades[0])
def present_at(step):
    present = {cell for cell,(lvl,_) in cells.items() if lvl > 0}
    for key, events in sim["cube_events"].items():
        r, c = map(int, key.split(","))
        state = 1
        for when, st in events:
            if when <= step: state = st
            else: break
        if state: present.add((r, c))
        else: present.discard((r, c))
    return present
FPS, SECONDS = 8, 60
frames_total = FPS * SECONDS
for lang, text in ANGEL.items():
    frames = []
    for f in range(frames_total):
        frac = f / frames_total
        img = Image.new("RGB", (W, H), "#171221")
        d = ImageDraw.Draw(img, "RGBA")
        d.text((28, 20), "XVSVTsama Contributions", fill="#8b5cf6")
        if frac < 0.78:
            step = int(frac / 0.78 * sim["total_steps"])
            present = present_at(step)
            snake_cells = {}
            for sn in sim["snakes"]:
                idx = step - sn["birth"]
                if 0 <= idx < len(sn["path"]):
                    for k in range(5):
                        if idx-k >= 0: snake_cells[tuple(sn["path"][idx-k])] = k
            egg_cells = {tuple(e[0]) for e in sim["eggs"] if e[1] <= step < e[2]}
            for r, c in sorted(cells, key=lambda k: (k[0]+k[1], k[1])):
                lvl, cnt = cells[(r, c)]
                x, y = xy(r, c)
                d.polygon([(x,y),(x+TW/2,y+TH/2),(x,y+TH),(x-TW/2,y+TH/2)], fill=SHADES[0][0])
                if (r, c) in present:
                    h = 6 + 54 * math.sqrt(cnt / sim["max_count"])
                    cube(d, r, c, h, SHADES[lvl])
                if (r, c) in egg_cells:
                    cube(d, r, c, 7, ("#fdf4ff", "#f0abfc", "#a21caf"), w=8)
                if (r, c) in snake_cells:
                    d.ellipse([x-7, y+2, x+7, y+7], fill=(0,0,0,60))
                    cube(d, r, c, 7.5, SNAKE, w=TW)
        else:
            # endgame: fade, angel, meteors, restore
            for r, c in sorted(cells, key=lambda k: (k[0]+k[1], k[1])):
                lvl, cnt = cells[(r, c)]
                if lvl and frac > 0.93:
                    cube(d, r, c, 6 + 54 * math.sqrt(cnt / sim["max_count"]), SHADES[lvl])
            d.rectangle([0,0,W,H], fill=(255,255,255,90))
            ay = 70 + min((frac-0.78)/0.06, 1) * 50
            d.ellipse([W/2-34, ay-24, W/2+34, ay-10], outline="#facc15", width=4)
            d.polygon([(W/2, ay), (W/2+24, ay+70), (W/2-24, ay+70)], fill="#f8fafc")
            d.ellipse([W/2-14, ay-16, W/2+14, ay+12], fill="#fde68a")
            d.text((W/2-24, ay-44), "xvsvt", fill="#8b5cf6")
            d.text((30, 200), text[:60], fill="#241b2e")
            if 0.86 < frac < 0.93:
                for mx, my in [(0.62,0.60),(0.72,0.66)]:
                    x, y = W*mx, H*my
                    d.polygon([(x,y),(x-120,y-90),(x-16,y+6)], fill=(249,115,22,160))
                    d.ellipse([x-16,y-16,x+16,y+16], fill="#fde68a")
            d.text((W*0.62, H*0.55), "!", fill="#dc2626")
        frames.append(img.resize((W*SCALE,H*SCALE), Image.NEAREST))
    name = f"contributions-{lang}.webp"
    frames[0].save(root/"assets"/name, save_all=True, append_images=frames[1:],
                   duration=int(1000/FPS), loop=0, quality=60, method=2)
    readme = root / README[lang]
    import re
    t = readme.read_text()
    t = re.sub(r"assets/contributions-[A-Za-z0-9-]+\.(svg|webp)", f"assets/{name}", t)
    readme.write_text(t)
    print("recorded", name)
