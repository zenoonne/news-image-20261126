#!/usr/bin/env python3
"""Front page for Thursday 26 November 2026.

Draws one 1024x1024 newspaper page with 33 verified stories of the day: three
illustrated big features, ten illustrated medium features, a 20-item list, a
world map, a markets box, an hours timeline and a DATE CHECK box.

Pillow only. No network, no clocks, no randomness -> deterministic output.
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont
import worldmap

W = H = 1024
M = 10
PAPER = (250, 248, 242)
INK = (18, 18, 24)
GREY = (95, 95, 100)
LINE = (30, 30, 36)
RED = (170, 30, 35)

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
_cache = {}


def font(name, size):
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FONT_DIR + name, size)
    return _cache[key]


def bold(s):
    return font("DejaVuSans-Bold.ttf", s)


def reg(s):
    return font("DejaVuSans.ttf", s)


REGION_COLOR = {
    "NA": (33, 102, 172), "LA": (0, 150, 120), "EU": (118, 58, 160),
    "UK": (176, 40, 62), "ME": (204, 120, 18), "AF": (58, 140, 52),
    "AS": (200, 62, 30), "OC": (18, 122, 150),
}
REGION_NAME = {
    "NA": "N AMERICA", "LA": "LATIN AM", "EU": "EUROPE", "UK": "UK",
    "ME": "MID EAST", "AF": "AFRICA", "AS": "ASIA", "OC": "OCEANIA",
}
CONF_COLOR = {
    "REPORTED": (28, 104, 58), "FORECAST": (176, 122, 10),
    "CLAIM": (170, 44, 44),
}


# ---------------------------------------------------------------- text utils
def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(d, text, f, maxw):
    if d.textlength(text, font=f) <= maxw:
        return text
    while text and d.textlength(text + "\u2026", font=f) > maxw:
        text = text[:-1]
    return text + "\u2026"


def para(d, text, f, xy, maxw, fill, gap=0, maxlines=99):
    x, y = xy
    for ln in wrap(d, text, f, maxw)[:maxlines]:
        d.text((x, y), ln, font=f, fill=fill)
        y += f.size + gap
    return y


# ---------------------------------------------------------------- panels
def panel(d, box, fill=PAPER, border=LINE, width=2):
    x, y, w, h = box
    d.rectangle([x, y, x + w, y + h], fill=fill, outline=border, width=width)


def chip(d, x, y, text, f, bg, fg=(255, 255, 255), pad=4):
    tw = d.textlength(text, font=f)
    h = f.size + 3
    d.rectangle([x, y, x + tw + 2 * pad, y + h], fill=bg)
    d.text((x + pad, y - 1), text, font=f, fill=fg)
    return tw + 2 * pad, h


def with_right(d, x_left, y, text, f, bg, x_right):
    tw = d.textlength(text, font=f)
    return chip(d, x_right - tw - 8, y, text, f, bg)


# ---------------------------------------------------------------- story data
BIG = [
    dict(n=1, region="NA", place="WASHINGTON, USA", conf="REPORTED",
         head="US unveils sweeping new tariffs on trading partners",
         sub="Trump proposes fresh duties; China and Brazil hit back.",
         scene="tariffs"),
    dict(n=2, region="ME", place="KUWAIT", conf="CLAIM",
         head="Drone strike in Kuwait kills two Italian technicians",
         sub="Rheinmetall staff hit; Iran is blamed but denies it.",
         scene="kuwait"),
    dict(n=3, region="NA", place="NEW YORK, USA", conf="REPORTED",
         head="Thanksgiving storm batters the US East Coast",
         sub="900,000+ lose power; Macy's parade is put back.",
         scene="storm"),
]

MED = [
    dict(n=4, region="NA", place="WASHINGTON / MOSCOW", conf="REPORTED",
         head="Trump tells Putin to 'pull back' in Europe", src="Reuters",
         scene="talk"),
    dict(n=5, region="ME", place="GAZA", conf="REPORTED",
         head="Strikes kill Gaza deputy education chief", src="NBC / France 24",
         scene="gaza"),
    dict(n=6, region="EU", place="BRUSSELS", conf="REPORTED",
         head="EU leaders fail to agree budget", src="Euronews / SCMP",
         scene="eu"),
    dict(n=7, region="EU", place="FRANKFURT", conf="REPORTED",
         head="De Cos lined up as next ECB chief", src="Reuters / FT",
         scene="ecb"),
    dict(n=8, region="ME", place="SANAA, YEMEN", conf="CLAIM",
         head="Saudi says it hit 50 Houthi targets", src="AFP / Anadolu",
         scene="yemen"),
    dict(n=9, region="AS", place="PYONGYANG", conf="REPORTED",
         head="Kim vows to expand NK nuclear arsenal", src="CNBC / NPR",
         scene="dprk"),
    dict(n=10, region="EU", place="KYIV", conf="FORECAST",
         head="Zelensky warns of a big grid strike", src="PBS / Kyiv Post",
         scene="grid"),
    dict(n=11, region="UK", place="CAMBRIDGE, UK", conf="REPORTED",
         head="Guilty over 2025 train stabbings", src="AP", scene="court"),
    dict(n=12, region="OC", place="CANBERRA", conf="REPORTED",
         head="Australia to keep 20% of gas at home", src="Reuters / Bloomberg",
         scene="lng"),
    dict(n=13, region="AS", place="INDIA", conf="REPORTED",
         head="India bowl first in 2nd NZ Test", src="Reuters", scene="cricket"),
]

ALSO = [
    (14, "AS", "Beijing", "China, Brazil hit back at US tariff plans", "Time / AP"),
    (15, "NA", "Markets", "Bitcoin tops $60,000 in holiday trading", "Bloomberg"),
    (16, "ME", "Markets", "Oil rises as Iran claims ship mine strikes", "Reuters / WSJ"),
    (17, "NA", "Washington", "FCC clears SpaceX for 1m satellites", "AFP"),
    (18, "EU", "Deal", "Eldridge group to buy Lukoil's foreign assets", "AP"),
    (19, "AS", "Beijing", "China closes 18 golf courses", "AFP / France 24"),
    (20, "AF", "Bissau", "Guinea-Bissau junta delays polls to 2028", "Reuters"),
    (21, "AS", "Dhaka", "400 garment factories shut in wage protest", "Business Standard"),
    (22, "AS", "Bangkok", "Oil-facility blast injures nine", "AP"),
    (23, "EU", "Ibiza", "Tanker sinks off Ibiza; one crew member dies", "Reuters"),
    (24, "ME", "Beirut", "Minibus-driver shootout kills two", "L'Orient Today"),
    (25, "EU", "Belgrade", "Serbia sets election for 27 December", "AP"),
    (26, "LA", "Brazil", "Brazil and China trade in own currencies", "El Cronista"),
    (27, "EU", "Paris", "Depardieu ordered to stand trial for rape", "Deadline"),
    (28, "EU", "Europe", "Europa League: Bournemouth and Milan win", "Reuters / AP"),
    (29, "EU", "Madrid", "Davis Cup: Spain beat Austria 2-0", "ESPN"),
    (30, "AS", "Chess", "Gukesh and Sindarov draw title game 3", "FIDE / Guardian"),
    (31, "NA", "Dallas", "NFL Thanksgiving: Eagles edge Cowboys 39-38", "NBC Sports"),
    (32, "NA", "Washington", "FDA withdraws vaccine research findings", "ABC News"),
    (33, "AF", "Africa", "Steinmeier urges firms to invest in Africa", "DW"),
]

PINS = {
    1: (-80, 46), 2: (51, 33), 3: (-70, 37), 4: (44, 60), 5: (31, 32),
    6: (-2, 47), 7: (14, 57), 8: (47, 12), 9: (126, 39), 10: (31, 50),
    11: (-8, 57), 12: (149, -35), 13: (78, 21),
}

MARKETS = [
    ("Bitcoin", "tops $60,000", "Bloomberg"),
    ("Japan Tobacco", "+2% on bid talk", "Reuters"),
    ("Copper", "up toward $12,000/t", "Proactive"),
    ("Brent crude", "settles higher, supply risk", "Reuters"),
]

HOURS = [
    ("03:54", "China: right to 'necessary measures' on tariffs", "The Guardian"),
    ("11:43", "US proposes new tariffs on major partners", "NPR"),
    ("14:02", "Two Italians killed in Kuwait strike", "Reuters"),
    ("14:27", "De Cos lined up for the ECB top job", "Reuters"),
    ("21:25", "NFL: Cowboys host the Eagles", "kickoff"),
    ("23:35", "EU budget talks end without a deal", "SCMP"),
]

EXCLUDED = [
    ("Veruschka, first supermodel, dies at 87", "25 Nov"),
    ("Andy Taylor of Duran Duran dies at 65", "25 Nov"),
    ("Hera images of NASA's asteroid strike", "25 Nov"),
    ("First Pakistani astronaut reaches Tiangong", "25 Nov"),
    ("Netanyahu trial: judges mull dropping case", "25 Nov"),
    ("Cairo fuel-tanker fire kills 31", "25 Nov"),
    ("China October industrial profits +20.1%", "27 Nov"),
    ("NZ election: coalition loses its majority", "27 Nov"),
]


# ---------------------------------------------------------------- little art
def _flag(d, x, y, w, h, colors, vertical=True):
    n = len(colors)
    for i, c in enumerate(colors):
        if vertical:
            x0 = x + w * i / n
            d.rectangle([x0, y, x0 + w / n + 1, y + h], fill=c)
        else:
            y0 = y + h * i / n
            d.rectangle([x, y0, x + w, y0 + h / n + 1], fill=c)
    d.rectangle([x, y, x + w, y + h], outline=(40, 40, 40), width=1)


US_FLAG = [(180, 30, 40), (245, 245, 245), (180, 30, 40)]
RU_FLAG = [(245, 245, 245), (25, 60, 140), (190, 30, 40)]
IT_FLAG = [(30, 140, 70), (245, 245, 245), (200, 40, 40)]
EU_FLAG = [(20, 60, 150)]
BR_FLAG = [(30, 150, 70), (250, 220, 40), (30, 150, 70)]
AU_FLAG = [(20, 40, 120), (245, 245, 245), (200, 40, 40)]
YE_FLAG = [(200, 40, 40), (245, 245, 245), (20, 20, 20)]
CN_FLAG = [(200, 30, 30)]


def _stars(d, cx, cy, r, col, n=12):
    for i in range(n):
        a = -math.pi / 2 + i * 2 * math.pi / n
        d.ellipse([cx + r * math.cos(a) - 2, cy + r * math.sin(a) - 2,
                   cx + r * math.cos(a) + 2, cy + r * math.sin(a) + 2], fill=col)


def scene_tariffs(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(205, 226, 240))
    d.rectangle([x, y + h * 0.74, x + w, y + h], fill=(120, 160, 110))
    bx, by, bw, bh = x + w * 0.34, y + h * 0.36, w * 0.40, h * 0.36
    d.rectangle([bx, by, bx + bw, by + bh], fill=(240, 240, 235),
                outline=(120, 120, 120))
    d.polygon([(bx - 6, by), (bx + bw / 2, by - 14), (bx + bw + 6, by)],
              fill=(228, 228, 224), outline=(150, 150, 150))
    for i in range(4):
        cx = bx + bw * (0.16 + 0.24 * i)
        d.rectangle([cx - 3, by + 6, cx + 3, by + bh], fill=(225, 225, 220))
    px = bx + bw + 9
    d.line([px, by - 24, px, by], fill=(90, 90, 90), width=2)
    _flag(d, px + 2, by - 24, 22, 13, US_FLAG)
    sx = x + w * 0.12
    d.ellipse([sx - 6, y + h * 0.40, sx + 6, y + h * 0.52], fill=(235, 200, 170))
    d.rectangle([sx - 9, y + h * 0.52, sx + 9, y + h * 0.80], fill=(40, 45, 70))
    d.rectangle([sx + 9, y + h * 0.54, sx + 18, y + h * 0.62], fill=(200, 200, 205))
    chx, chy, chw, chh = x + w * 0.72, y + h * 0.16, w * 0.24, h * 0.50
    d.rectangle([chx, chy, chx + chw, chy + chh], fill=(255, 252, 245),
                outline=(90, 90, 90))
    for i, v in enumerate([0.3, 0.5, 0.8, 1.0]):
        bxr = chx + 5 + i * chw / 5
        d.rectangle([bxr, chy + chh - 5 - v * (chh - 18), bxr + chw / 7,
                     chy + chh - 5], fill=(200, 40, 40))
    d.line([chx + 4, chy + chh - 7, chx + chw - 4, chy + 10], fill=(30, 30, 30),
           width=2)
    fx = x + w * 0.03
    fy = y + h * 0.80
    for cols, lbl in ((CN_FLAG, "CN"), (BR_FLAG, "BR"), (EU_FLAG, "EU")):
        _flag(d, fx, fy, 17, 11, cols)
        d.text((fx + 20, fy - 2), lbl, font=bold(10), fill=(20, 20, 20))
        fx += 50


def scene_kuwait(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(70, 60, 80))
    d.rectangle([x, y, x + w, y + h * 0.30], fill=(150, 100, 90))
    d.rectangle([x, y + h * 0.80, x + w, y + h], fill=(30, 45, 60))
    for tx in (0.12, 0.30, 0.48):
        cx = x + w * tx
        d.rectangle([cx, y + h * 0.48, cx + w * 0.13, y + h * 0.80],
                    fill=(170, 170, 175), outline=(110, 110, 110))
        d.ellipse([cx, y + h * 0.46, cx + w * 0.13, y + h * 0.52], fill=(190, 190, 195))
    fx = x + w * 0.31
    d.polygon([(fx, y + h * 0.46), (fx + 6, y + h * 0.30), (fx + 12, y + h * 0.46)],
              fill=(250, 170, 30))
    d.polygon([(fx + 3, y + h * 0.46), (fx + 7, y + h * 0.20), (fx + 11, y + h * 0.46)],
              fill=(250, 90, 20))
    for i in range(3):
        d.ellipse([fx - 6 + i * 10, y + h * 0.04 - i * 3, fx + 8 + i * 12,
                   y + h * 0.18 - i * 3], fill=(90, 88, 92))
    dx, dy = x + w * 0.64, y + h * 0.26
    d.rectangle([dx, dy, dx + 38, dy + 8], fill=(60, 62, 70))
    d.polygon([(dx - 13, dy + 4), (dx, dy), (dx, dy + 8)], fill=(60, 62, 70))
    d.line([dx + 10, dy + 8, dx + 10, dy + 17], fill=(60, 62, 70), width=2)
    d.line([dx + 28, dy + 8, dx + 28, dy + 17], fill=(60, 62, 70), width=2)
    d.polygon([(dx + 10, dy + 17), (dx + 7, dy + 24), (dx + 13, dy + 24)], fill=(200, 60, 40))
    d.ellipse([dx - 4, dy - 15, dx + 42, dy + 32], outline=(230, 60, 60), width=2)
    d.line([dx + 19, dy - 15, dx + 19, dy + 32], fill=(230, 60, 60))
    d.line([dx - 4, dy + 8, dx + 42, dy + 8], fill=(230, 60, 60))
    _flag(d, x + w * 0.03, y + h * 0.05, 20, 13, IT_FLAG)


def scene_storm(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(120, 135, 150))
    for i in range(3):
        d.ellipse([x + w * (0.02 + 0.33 * i), y - 6, x + w * (0.36 + 0.33 * i),
                   y + h * 0.32], fill=(88, 98, 110))
    for i in range(20):
        rx = x + (i * 19 + 5) % w
        ry = y + h * 0.26 + (i % 5) * 6
        d.line([rx, ry, rx - 4, ry + 14], fill=(200, 215, 230), width=1)
    base = y + h * 0.88
    for i, (bw, bh) in enumerate([(26, 40), (20, 54), (30, 46), (18, 34), (24, 58), (28, 42)]):
        bx = x + 6 + i * (w - 12) / 6
        d.rectangle([bx, base - bh, bx + bw, base], fill=(58, 64, 76))
        for r2 in range(int(bh // 12)):
            for c2 in range(2):
                d.rectangle([bx + 4 + c2 * 10, base - bh + 6 + r2 * 12,
                             bx + 8 + c2 * 10, base - bh + 10 + r2 * 12],
                            fill=(250, 220, 130))
    px = x + w * 0.13
    d.line([px - 11, base, px, base - 38], fill=(70, 70, 70), width=2)
    d.line([px + 11, base, px, base - 38], fill=(70, 70, 70), width=2)
    d.line([px - 13, base - 28, px + 13, base - 28], fill=(70, 70, 70), width=2)
    for i in range(4):
        d.line([px + 9, base - 18, px + 17, base - 10 + i * 2], fill=(250, 235, 120), width=1)
    bx, by = x + w * 0.60, y + h * 0.40
    d.ellipse([bx, by, bx + 44, by + 52], fill=(240, 90, 70), outline=(160, 50, 40))
    d.ellipse([bx + 11, by + 16, bx + 21, by + 26], fill=(255, 255, 255))
    d.ellipse([bx + 25, by + 16, bx + 35, by + 26], fill=(255, 255, 255))
    d.ellipse([bx + 14, by + 19, bx + 17, by + 23], fill=(20, 20, 20))
    d.ellipse([bx + 29, by + 19, bx + 32, by + 23], fill=(20, 20, 20))
    d.line([bx + 22, by + 52, bx + 6, base], fill=(230, 230, 230), width=1)
    d.rectangle([x, base - 4, x + w, y + h], fill=(80, 110, 150))


def scene_talk(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(200, 214, 226))
    _flag(d, x + 6, y + 6, 26, 16, US_FLAG)
    _flag(d, x + w - 32, y + 6, 26, 16, RU_FLAG)
    cx = x + w / 2
    d.ellipse([cx - 8, y + h * 0.30, cx + 8, y + h * 0.50], fill=(235, 200, 170))
    d.rectangle([cx - 12, y + h * 0.50, cx + 12, y + h * 0.92], fill=(40, 45, 70))
    d.ellipse([cx - 26, y + h * 0.34, cx - 10, y + h * 0.54], fill=(235, 200, 170))
    d.rectangle([cx - 34, y + h * 0.54, cx - 14, y + h * 0.94], fill=(50, 40, 60))
    d.line([cx - 14, y + h * 0.62, cx + 6, y + h * 0.68], fill=(40, 40, 40), width=3)


def scene_gaza(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(215, 200, 175))
    base = y + h * 0.94
    for i, (bw, bhf) in enumerate([(24, 0.70), (18, 0.50), (28, 0.86), (20, 0.42)]):
        bh = h * bhf
        bx = x + 8 + i * (w - 16) / 4
        d.rectangle([bx, base - bh, bx + bw, base], fill=(180, 168, 148),
                    outline=(120, 110, 95))
        d.polygon([(bx, base - bh), (bx + bw * 0.4, base - bh - 8),
                   (bx + bw * 0.7, base - bh)], fill=(140, 130, 115))
    for i in range(3):
        d.ellipse([x + w * (0.1 + 0.3 * i), y + h * 0.06, x + w * (0.34 + 0.3 * i),
                   y + h * 0.36], fill=(150, 145, 140))
    d.rectangle([x + w - 22, y + 5, x + w - 6, y + 11], fill=(30, 30, 30))
    d.rectangle([x + w - 22, y + 11, x + w - 6, y + 17], fill=(245, 245, 245))
    d.rectangle([x + w - 22, y + 17, x + w - 6, y + 23], fill=(30, 120, 60))


def scene_eu(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(198, 208, 222))
    _flag(d, x + 6, y + 5, 30, 20, EU_FLAG)
    _stars(d, x + 21, y + 15, 8, (250, 220, 60))
    cx = x + w * 0.48
    d.rectangle([cx - 30, y + h * 0.42, cx + 30, y + h * 0.88],
                fill=(225, 225, 230), outline=(120, 120, 130))
    d.polygon([(cx - 36, y + h * 0.42), (cx, y + h * 0.22), (cx + 36, y + h * 0.42)],
              fill=(210, 210, 218))
    for i in range(3):
        d.rectangle([cx - 22 + i * 16, y + h * 0.50, cx - 18 + i * 16, y + h * 0.88],
                    fill=(180, 180, 188))
    d.text((cx + 34, y + h * 0.26), "?", font=bold(30), fill=(170, 60, 40))


def scene_ecb(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(206, 214, 226))
    cx = x + w * 0.40
    d.rectangle([cx - 22, y + h * 0.22, cx + 22, y + h * 0.94],
                fill=(150, 170, 200), outline=(90, 110, 140))
    for r2 in range(5):
        yy = y + h * (0.30 + r2 * 0.13)
        d.line([cx - 22, yy, cx + 22, yy], fill=(110, 130, 165), width=1)
    d.text((cx + 28, y + h * 0.32), "\u20ac", font=bold(32), fill=(40, 90, 170))
    d.line([x + 8, y + h * 0.82, x + w - 8, y + h * 0.40], fill=(30, 140, 70), width=3)


def scene_yemen(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(150, 175, 200))
    d.rectangle([x, y + h * 0.74, x + w, y + h], fill=(200, 180, 140))
    jx, jy = x + w * 0.10, y + h * 0.20
    d.polygon([(jx, jy + 6), (jx + 38, jy), (jx + 38, jy + 12), (jx, jy + 12)],
              fill=(90, 95, 105))
    d.polygon([(jx + 15, jy), (jx + 23, jy - 10), (jx + 29, jy)], fill=(90, 95, 105))
    d.polygon([(jx + 15, jy + 12), (jx + 23, jy + 22), (jx + 29, jy + 12)], fill=(80, 85, 95))
    ex, ey = x + w * 0.66, y + h * 0.54
    d.polygon([(ex, ey - 20), (ex + 8, ey - 6), (ex + 22, ey - 4), (ex + 10, ey + 4),
               (ex + 16, ey + 20), (ex, ey + 10), (ex - 16, ey + 20), (ex - 10, ey + 4),
               (ex - 22, ey - 4), (ex - 8, ey - 6)], fill=(250, 170, 30))
    d.polygon([(ex, ey - 10), (ex + 10, ey + 8), (ex - 10, ey + 8)], fill=(240, 80, 20))
    _flag(d, x + 6, y + h - 19, 20, 13, YE_FLAG)


def scene_dprk(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(180, 195, 215))
    d.rectangle([x, y + h * 0.66, x + w, y + h], fill=(120, 140, 120))
    mx, my = x + w * 0.26, y + h * 0.50
    d.polygon([(mx, my + 8), (mx + 38, my - 2), (mx + 38, my + 15), (mx, my + 12)],
              fill=(200, 90, 40))
    d.polygon([(mx + 38, my - 6), (mx + 54, my + 6), (mx + 38, my + 20)], fill=(220, 120, 60))
    d.polygon([(mx, my + 8), (mx - 10, my + 16), (mx, my + 16)], fill=(150, 60, 30))
    for i in range(3):
        d.ellipse([mx - 16 - i * 8, my + 8 - i, mx - 4 - i * 8, my + 16 + i],
                  fill=(230, 210, 160))
    d.rectangle([x + w - 32, y + h * 0.18, x + w - 6, y + h * 0.18 + 20],
                fill=(200, 30, 30))
    _stars(d, x + w - 19, y + h * 0.18 + 10, 7, (250, 220, 60), n=1)


def scene_grid(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(60, 70, 92))
    px = x + w * 0.32
    base = y + h * 0.94
    for s in (-1, 1):
        d.line([px + s * 15, base, px, base - h * 0.62], fill=(200, 205, 215), width=2)
    d.line([px - 19, base - h * 0.42, px + 19, base - h * 0.42], fill=(200, 205, 215), width=2)
    d.line([px - 13, base - h * 0.24, px + 13, base - h * 0.24], fill=(200, 205, 215), width=2)
    fx = x + w * 0.14
    d.polygon([(fx, base), (fx + 8, base - h * 0.52), (fx + 16, base)], fill=(250, 150, 40))
    d.polygon([(fx + 4, base), (fx + 8, base - h * 0.32), (fx + 12, base)], fill=(250, 80, 20))
    dx, dy = x + w * 0.60, y + h * 0.18
    d.rectangle([dx, dy, dx + 30, dy + 6], fill=(210, 210, 215))
    d.line([dx + 6, dy + 6, dx + 6, dy + 14], fill=(210, 210, 215), width=2)
    d.line([dx + 24, dy + 6, dx + 24, dy + 14], fill=(210, 210, 215), width=2)
    d.polygon([(dx + 6, dy + 14), (dx + 3, dy + 20), (dx + 9, dy + 20)], fill=(230, 80, 50))
    d.text((x + w - 20, y + h - 24), "!", font=bold(22), fill=(250, 200, 40))


def scene_court(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(214, 208, 198))
    bx, bw = x + w * 0.12, w * 0.56
    base = y + h * 0.90
    d.polygon([(bx - 6, y + h * 0.40), (bx + bw / 2, y + h * 0.16),
               (bx + bw + 6, y + h * 0.40)], fill=(228, 224, 216))
    d.rectangle([bx, y + h * 0.40, bx + bw, base], fill=(238, 234, 228),
                outline=(140, 135, 128))
    for i in range(4):
        cx = bx + bw * (0.14 + 0.24 * i)
        d.rectangle([cx - 3, y + h * 0.46, cx + 3, base], fill=(210, 205, 198))
    gx, gy = x + w * 0.76, y + h * 0.44
    d.rectangle([gx, gy, gx + 24, gy + 11], fill=(120, 80, 40))
    d.rectangle([gx + 8, gy - 8, gx + 17, gy], fill=(120, 80, 40))
    d.line([gx + 18, gy + 11, gx + 28, gy + 28], fill=(120, 80, 40), width=3)


def scene_lng(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(180, 205, 220))
    d.rectangle([x, y + h * 0.64, x + w, y + h], fill=(40, 90, 130))
    sx, sy = x + w * 0.14, y + h * 0.52
    d.polygon([(sx, sy + 16), (sx + 58, sy + 16), (sx + 50, sy + 28), (sx + 8, sy + 28)],
              fill=(70, 70, 78))
    d.rectangle([sx + 10, sy, sx + 52, sy + 16], fill=(200, 200, 205),
                outline=(120, 120, 125))
    d.rectangle([sx + 54, sy - 6, sx + 68, sy + 10], fill=(90, 95, 105))
    fx = x + w * 0.80
    d.polygon([(fx, y + h * 0.64), (fx + 9, y + h * 0.26), (fx + 18, y + h * 0.64)],
              fill=(250, 160, 40))
    d.polygon([(fx + 4, y + h * 0.64), (fx + 9, y + h * 0.42), (fx + 14, y + h * 0.64)],
              fill=(250, 80, 20))
    _flag(d, x + 6, y + 5, 20, 13, AU_FLAG)
    d.text((x + w - 34, y + 5), "20%", font=bold(13), fill=(20, 80, 40))


def scene_cricket(d, r):
    x, y, w, h = r
    d.rectangle([x, y, x + w, y + h], fill=(150, 195, 130))
    d.ellipse([x + w * 0.16, y + h * 0.60, x + w * 0.84, y + h * 0.98],
              fill=(200, 180, 130))
    sx = x + w * 0.72
    for i in range(3):
        d.rectangle([sx + i * 5, y + h * 0.40, sx + i * 5 + 3, y + h * 0.66],
                    fill=(240, 230, 200))
    bx, by = x + w * 0.30, y + h * 0.32
    d.ellipse([bx - 5, by - 14, bx + 5, by - 4], fill=(230, 190, 160))
    d.polygon([(bx - 6, by - 4), (bx + 6, by - 4), (bx + 4, by + 20), (bx - 4, by + 20)],
              fill=(240, 240, 245))
    d.line([bx + 4, by + 2, bx + 22, by - 8], fill=(150, 110, 60), width=3)
    d.rectangle([bx + 20, by - 12, bx + 26, by - 2], fill=(160, 120, 70))
    d.ellipse([x + w * 0.58, y + h * 0.42, x + w * 0.58 + 7, y + h * 0.42 + 7],
              fill=(200, 40, 40))


SCENES = {
    "tariffs": scene_tariffs, "kuwait": scene_kuwait, "storm": scene_storm,
    "talk": scene_talk, "gaza": scene_gaza, "eu": scene_eu, "ecb": scene_ecb,
    "yemen": scene_yemen, "dprk": scene_dprk, "grid": scene_grid,
    "court": scene_court, "lng": scene_lng, "cricket": scene_cricket,
}


def draw_scene(img, key, rect):
    """Draw a scene on its own tile, then paste it, so nothing can spill out."""
    x, y, w, h = rect
    tile = Image.new("RGB", (w, h), PAPER)
    SCENES[key](ImageDraw.Draw(tile), (0, 0, w, h))
    img.paste(tile, (x, y))


# ---------------------------------------------------------------- map panel
def draw_map(d, box):
    x, y, w, h = box
    panel(d, box, fill=(232, 240, 245), border=LINE, width=2)
    inner = (x + 6, y + 18, w - 12, h - 24)
    worldmap.draw_world(d, inner, (222, 230, 216), (150, 160, 150))
    f = bold(8)
    for n, (lon, lat) in PINS.items():
        px, py = worldmap._project(lon, lat, inner)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=RED,
                  outline=(255, 255, 255), width=1)
        tw = d.textlength(str(n), font=f)
        d.text((px - tw / 2, py - f.size / 2 - 1), str(n), font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- build page
def build(path):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # --- masthead
    d.rectangle([M, M, W - M, 72], fill=PAPER, outline=LINE, width=3)
    d.text((M + 12, 12), "THE WORLD", font=bold(28), fill=INK)
    d.text((M + 12 + d.textlength("THE WORLD", font=bold(28)) + 10, 15),
           "DAILY NEWS", font=bold(18), fill=RED)
    d.text((W - M - 12 - d.textlength("No. 33", font=reg(13)), 17), "No. 33",
           font=reg(13), fill=GREY)
    title = "THURSDAY 26 NOVEMBER 2026"
    tf = bold(45)
    while d.textlength(title, font=tf) > W - 2 * M - 250:
        tf = bold(tf.size - 1)
    d.text((M + 12, 42), title, font=tf, fill=RED)

    # --- numbers strip (two rows)
    sy = 76
    d.rectangle([M, sy, W - M, sy + 34], fill=(20, 20, 24))
    counts = {}
    for st in BIG + MED:
        counts[st["region"]] = counts.get(st["region"], 0) + 1
    for st in ALSO:
        counts[st[1]] = counts.get(st[1], 0) + 1
    order = ["NA", "LA", "EU", "UK", "ME", "AF", "AS", "OC"]
    f = bold(10)
    cx = M + 8
    for code in order:
        txt = "%s %d" % (REGION_NAME[code], counts.get(code, 0))
        wid = d.textlength(txt, font=f) + 8
        d.rectangle([cx, sy + 3, cx + wid, sy + 16], fill=REGION_COLOR[code])
        d.text((cx + 4, sy + 4), txt, font=f, fill=(255, 255, 255))
        cx += wid + 5
    stats = ("33 STORIES  \u00b7  2 KILLED IN KUWAIT  \u00b7  50 HOUTHI TARGETS (CLAIM)  "
             "\u00b7  1,000,000 SATELLITES  \u00b7  $60,000 BITCOIN  \u00b7  900,000+ WITHOUT POWER")
    sf = bold(11)
    d.text((M + 8, sy + 19), fit(d, stats, bold(11), W - 2 * M - 16), font=sf,
           fill=(255, 220, 90))

    # --- big features
    by = 116
    bh = 204
    gap = 8
    cw = (W - 2 * M - 2 * gap) // 3
    for i, st in enumerate(BIG):
        bx = M + i * (cw + gap)
        panel(d, (bx, by, cw, bh), fill=(252, 250, 246), border=LINE, width=2)
        draw_scene(img, st["scene"], (bx + 2, by + 2, cw - 4, 112))
        chip(d, bx + 6, by + 6, REGION_NAME[st["region"]], bold(10),
             REGION_COLOR[st["region"]])
        cf = bold(10)
        with_right(d, bx, by + 6, st["conf"], cf, CONF_COLOR[st["conf"]],
                   bx + cw - 6)
        d.ellipse([bx + 6, by + 118, bx + 30, by + 142], fill=RED)
        d.text((bx + 18 - d.textlength(str(st["n"]), font=bold(16)) / 2, by + 120),
               str(st["n"]), font=bold(16), fill=(255, 255, 255))
        d.text((bx + 35, by + 122), st["place"], font=bold(11),
               fill=REGION_COLOR[st["region"]])
        ty = para(d, st["head"], bold(17), (bx + 9, by + 144), cw - 18, INK,
                  maxlines=2)
        para(d, st["sub"], reg(10), (bx + 9, by + 180), cw - 18, (60, 60, 66),
             maxlines=2)

    # --- medium grid
    my = by + bh + 6
    rows, cols, g = 2, 5, 6
    mcw = (W - 2 * M - (cols - 1) * g) // cols
    mch = 130
    for i, st in enumerate(MED):
        r0, c0 = divmod(i, cols)
        mx = M + c0 * (mcw + g)
        myy = my + r0 * (mch + g)
        panel(d, (mx, myy, mcw, mch), fill=(252, 250, 246), border=LINE, width=2)
        draw_scene(img, st["scene"], (mx + 2, myy + 2, mcw - 4, 42))
        chip(d, mx + 4, myy + 4, REGION_NAME[st["region"]], bold(8),
             REGION_COLOR[st["region"]])
        with_right(d, mx, myy + 4, st["conf"], bold(8), CONF_COLOR[st["conf"]],
                   mx + mcw - 4)
        d.ellipse([mx + 4, myy + 48, mx + 19, myy + 63], fill=RED)
        d.text((mx + 11 - d.textlength(str(st["n"]), font=bold(10)) / 2, myy + 50),
               str(st["n"]), font=bold(10), fill=(255, 255, 255))
        d.text((mx + 23, myy + 50), fit(d, st["place"], bold(10), mcw - 27),
               font=bold(10), fill=REGION_COLOR[st["region"]])
        para(d, st["head"], bold(12), (mx + 5, myy + 66), mcw - 10, INK, maxlines=3)
        d.text((mx + 5, myy + mch - 13), fit(d, "Src: " + st["src"], reg(9), mcw - 10),
               font=reg(9), fill=GREY)

    # --- bottom band
    band_y = my + rows * mch + (rows - 1) * g + 4
    band_h = H - M - band_y
    lw = 366
    panel(d, (M, band_y, lw, band_h), fill=(252, 250, 246), border=LINE, width=2)
    d.rectangle([M + 1, band_y + 1, M + lw - 1, band_y + 19], fill=(20, 20, 24))
    d.text((M + 6, band_y + 4), "ALSO ON THURSDAY 26 NOVEMBER", font=bold(11),
           fill=(255, 220, 90))
    colw = (lw - 12) // 2
    per = (band_h - 24) // 10
    for idx, (n, rc, place, head, src) in enumerate(ALSO):
        col, row = divmod(idx, 10)
        ix = M + 6 + col * (colw + 2)
        iy = band_y + 22 + row * per
        d.rectangle([ix, iy, ix + 16, iy + 12], fill=REGION_COLOR[rc])
        d.text((ix + 2, iy - 1), str(n), font=bold(9), fill=(255, 255, 255))
        yy = iy
        for ln in wrap(d, "%s \u00b7 %s" % (head, place), bold(10), colw - 21)[:2]:
            d.text((ix + 19, yy - 1), ln, font=bold(10), fill=INK)
            yy += 11
        d.text((ix + 19, yy), src, font=reg(8), fill=GREY)

    rx = M + lw + 6
    rw = W - M - rx
    map_h = 148
    draw_map(d, (rx, band_y, rw, map_h))
    d.text((rx + 6, band_y + 3), "WHERE IT HAPPENED", font=bold(11), fill=INK)
    d.text((rx + 6, band_y + map_h - 20), "numbered pins = illustrated stories",
           font=reg(8), fill=GREY)

    sub_y = band_y + map_h + 6
    sub_h = 112
    half = (rw - 6) // 2
    panel(d, (rx, sub_y, half, sub_h), fill=(252, 250, 246), border=LINE, width=2)
    d.rectangle([rx + 1, sub_y + 1, rx + half - 1, sub_y + 16], fill=(20, 20, 24))
    d.text((rx + 6, sub_y + 2), "MARKETS & MONEY", font=bold(11), fill=(255, 220, 90))
    for i, (a, b, s) in enumerate(MARKETS):
        yy = sub_y + 20 + i * 23
        d.text((rx + 6, yy), a, font=bold(10), fill=INK)
        d.text((rx + 100, yy), fit(d, b, reg(10), half - 160), font=reg(10),
               fill=(30, 90, 40))
        d.text((rx + half - 8 - d.textlength(s, font=reg(8)), yy + 1), s, font=reg(8),
               fill=GREY)

    hx = rx + half + 6
    clock_w = rw - half - 6
    panel(d, (hx, sub_y, clock_w, sub_h), fill=(252, 250, 246), border=LINE, width=2)
    d.rectangle([hx + 1, sub_y + 1, hx + clock_w - 1, sub_y + 16], fill=(20, 20, 24))
    d.text((hx + 6, sub_y + 2), "THE DAY BY HOURS \u00b7 UTC, as reported", font=bold(11),
           fill=(255, 220, 90))
    for i, (t, txt, s) in enumerate(HOURS):
        yy = sub_y + 20 + i * 15
        d.text((hx + 6, yy), t, font=bold(10), fill=RED)
        d.text((hx + 42, yy), fit(d, txt, reg(10), clock_w - 48), font=reg(10), fill=INK)

    sure_y = sub_y + sub_h + 3
    d.text((rx, sure_y), "HOW SURE?  33 stories, each checked for its EVENT date; "
           "8 other-day stories left out.", font=bold(10), fill=INK)

    dc_y = sure_y + 13
    dc_h = H - M - dc_y
    panel(d, (rx, dc_y, rw, dc_h), fill=(250, 245, 240), border=RED, width=2)
    d.rectangle([rx + 1, dc_y + 1, rx + rw - 1, dc_y + 15], fill=RED)
    d.text((rx + 6, dc_y + 2), "DATE CHECK \u00b7 every story here happened, or was first "
           "reported, on THURSDAY 26 NOVEMBER 2026", font=bold(9), fill=(255, 255, 255))
    d.text((rx + 6, dc_y + 17), "LEFT OUT AS OTHER DAYS' NEWS:", font=bold(10), fill=RED)
    for i, (txt, date) in enumerate(EXCLUDED):
        yy = dc_y + 30 + i * 11
        d.ellipse([rx + 8, yy + 3, rx + 12, yy + 7], fill=RED)
        d.text((rx + 16, yy), fit(d, txt, reg(9), rw - 90), font=reg(9), fill=INK)
        d.text((rx + rw - 58, yy), date, font=bold(9), fill=RED)

    d.rectangle([M, H - 12, W - M, H - M], fill=(20, 20, 24))
    d.text((M + 6, H - 11), "SOURCES: BBC, Reuters, AP, AFP, NPR, FT, Bloomberg, WSJ, "
           "Al Jazeera, DW, CNBC, Time, PBS, ESPN, FIDE, SCMP, The Business Standard, "
           "L'Orient Today, Kyiv Post, Proactive", font=reg(8), fill=(255, 255, 255))

    img.save(path, "PNG", optimize=True)
    return path


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    build(os.path.join(here, "entry.png"))
    build(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
