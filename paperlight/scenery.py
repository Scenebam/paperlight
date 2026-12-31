"""Where a scene happens: printed sheets to lie on, or a place built from layers of torn paper that move."""
import math
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

import homes
import places
import stock

SHEETS = ("sea-chart", "case-file", "newsprint", "ledger", "blueprint", "field-notes", "corkboard", "cutting-mat", "world-map", "printout", "banknote-paper")
PLACES = {  # backdrop, light on it, then each layer back to front: shape, paper, height on the table, how far from the back, how much it moves
    "sky": ("sky", (1.02, 1.0, .96), ()),
    "night": ("night", (.74, .84, 1.06), (("tree", (30, 44, 50), -4.3, .10, 0), ("tree", (20, 26, 30), -5.7, 1.55, 0))),
    "sea": ("dawn", (1.0, 1.0, .98), (("wave", (112, 142, 138), -1.9, .10, .35), ("wave", (66, 112, 116), -3.3, .24, -.45), ("wave", (40, 82, 92), -4.9, 1.25, .55), ("wave", (30, 56, 72), -6.4, 1.62, -.65))),
    "hills": ("sky", (1.04, 1.0, .92), (("hill", (150, 156, 122), -2.3, .10, 0), ("hill", (112, 122, 84), -3.9, .22, 0), ("hill", (76, 88, 60), -6.3, 1.55, 0))),
    "forest": ("dawn", (.94, 1.0, .96), (("tree", (142, 154, 134), -2.0, .10, 0), ("tree", (78, 100, 84), -3.5, .24, 0), ("tree", (34, 54, 46), -6.3, 1.55, 0))),
    "city": ("dawn", (.98, .99, 1.0), (("roof", (160, 150, 136), -1.7, .10, 0), ("roof", (96, 92, 92), -3.5, .24, 0), ("roof", (46, 46, 52), -6.7, 1.55, 0))),
}
SETS = {
    "city-night": ("night", (.80, .90, 1.08), (("tower-night", (74, 79, 113), -1.2, .10, 0), ("tower-night", (51, 60, 82), -3.3, .27, 0), ("tower-night", (33, 38, 55), -6.5, 1.55, 0))),
    "trading-floor": ("hall", (1.12, .98, .84), (("tickers", (55, 72, 76), .45, .10, 0), ("trading-desks", (112, 78, 57), -2.8, .32, 0), ("rail", (64, 45, 38), -6.7, 1.55, 0))),
    "server-room": ("tech", (.85, .98, 1.12), (("racks", (71, 94, 105), 1.1, .10, 0), ("racks", (45, 61, 74), -2.1, .38, 0), ("tray", (33, 43, 55), -6.8, 1.55, 0))),
    "courtroom": ("hall", (1.12, 1.0, .85), (("gallery", (159, 124, 91), .7, .10, 0), ("benches", (110, 67, 46), -2.9, .32, 0), ("rail", (79, 48, 35), -6.7, 1.55, 0))),
    "vault": ("vault", (.97, 1.0, 1.06), (("lockboxes", (105, 105, 100), -.9, .10, 0), ("ribs", (80, 84, 84), -2.0, .36, 0), ("tray", (57, 61, 62), -6.8, 1.55, 0))),
    "office": ("office", (1.03, 1.01, .96), (("roof", (151, 170, 177), -1.1, .10, 0), ("partitions", (114, 119, 104), -2.8, .32, 0), ("table-edge", (109, 75, 52), -6.8, 1.55, 0))),
    "harbor": ("dawn", (1.02, 1.0, .94), (("cranes", (115, 107, 92), -1.4, .10, 0), ("pier", (77, 91, 92), -3.3, .32, 0), ("wave", (46, 91, 103), -6.5, 1.55, .50))),
    "warehouse": ("industrial", (1.03, .99, .91), (("pallets", (141, 107, 75), -.2, .10, 0), ("columns", (76, 80, 75), -1.8, .38, 0), ("dock", (67, 61, 53), -6.8, 1.55, 0))),
    "lab": ("lab", (.96, 1.06, 1.03), (("hoods", (151, 174, 159), .25, .10, 0), ("glassware", (82, 124, 117), -2.8, .32, 0), ("table-edge", (62, 93, 89), -6.8, 1.55, 0))),
    "desert": ("desert", (1.13, 1.01, .83), (("mesa", (181, 114, 76), -1.4, .10, 0), ("dune", (158, 91, 56), -3.4, .29, 0), ("dune", (107, 62, 45), -6.5, 1.55, 0))),
}
SETS |= places.MORE
PLACES.update(SETS)
BACKS = {"sky": (156, 182, 178), "dawn": (218, 196, 156), "night": (32, 46, 70),
         "hall": (188, 148, 106), "tech": (126, 158, 170), "vault": (107, 114, 117),
         "office": (212, 221, 213), "industrial": (166, 157, 133), "lab": (197, 217, 199),
         "desert": (226, 174, 110), "dusk": (206, 122, 92), **places.WALLS}
WIDE, TALL = 27.0, 7.6      # one layer on the table; it repeats sideways without a seam
STANDS = tuple(g for g, (_, _, layers) in PLACES.items() if any(q[3] > 1 for q in layers))
SHORE = {g: next(q[2] for q in PLACES[g][2] if q[3] > 1) + TALL / 2 + (.65 if g in SETS else -.85) for g in STANDS}
CLOUDS = {"sky": 13, "night": 4, "hills": 2, "city": 2, "sea": 2, "city-night": 4, "harbor": 3, "deck": 3, "desert": 2, "market": 2, "village": 3, "street": 2, "island": 3, "marina": 3, "penthouse": 3, "park": 3, "farm": 3, "mountains": 4, "snowfield": 3, "road": 3, "beach": 3, "lake": 2, "garden": 3}
DISCS = ("deck", "night", "sea", "hills", "city-night", "desert", "village", "island", "penthouse", "farm", "beach", "lake", "road")


def behind(g, hour=None):
    """The backdrop of a place at an hour. Only the open sky changes; a wall stays a wall."""
    own = PLACES[g][0]; return own if own not in ("sky", "dawn", "night", "desert") or not hour else {"dawn": "dawn", "day": "sky" if own == "night" else own, "dusk": "dusk", "night": "night"}[hour]


def known(b, plan=None):
    g = b.get("ground") or (plan or {}).get("ground")
    return g if g in SHEETS or g in PLACES else None


def cut(rgb, mask, seed, rough=1.0):
    """Tear a sheet along any outline, leaving the pale fibre at the edge."""
    m = (mask > .5).astype("u1"); d = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); h, w = m.shape
    d = d + stock.noise(h, w, 26, seed + 5, 4) * 2.6 * rough; rim = 5 * rough + 5 * rough * np.maximum(stock.noise(h, w, 34, seed + 6, 4) + .4, 0); k = np.clip((d - rim) / 1.6 + .5, 0, 1)[..., None]
    fibre = np.clip(.90 + .05 * stock.noise(h, w, 4, seed + 7, 2), 0, 1)[..., None] * np.array([1, .975, .93], "f4")
    return stock.pack(fibre * (1 - k) + rgb * k, np.clip(d + .5, 0, 1))


def layer(shape, tint, seed):
    """A strip of scenery, engraved along its own outline."""
    w, h = 2700, 760; r = random.Random(seed); x = np.arange(w); y = np.arange(h)[:, None]; dark = sum(tint) < 330; ink = tuple(min(255, int(c * 1.75 + 26)) for c in tint) if dark else tuple(int(c * .42) for c in tint); tau = 2 * math.pi / w; lines = np.zeros((h, w), "f4")
    if shape == "wave":
        n = r.choice((9, 10, 11)); top = 130 - 78 * (np.abs(np.sin(x * tau * n / 2 + .5 * np.sin(x * tau * 2 + r.random() * 6))) ** .75) + 20 * np.sin(x * tau * 3 + r.random() * 6)
        for i in range(1, 9): lines = np.maximum(lines, np.clip(2.2 - np.abs(y - top * (1 - i * .07) - i * (30 + 4 * i)), 0, 1) * (.95 - i * .08))
    elif shape == "hill":
        top = 150 + sum(a * np.sin(x * tau * k + r.random() * 6.28) for a, k in ((60, 2), (38, 3), (20, 5), (7, 11)))
        slope = np.gradient(top); hatch = np.mod((x * .8 + (y - top) * (1.2 + slope * 1.5)), 15); lines = np.clip(2.0 - np.abs(hatch - 7), 0, 1) * np.clip(1 - (y - top) / 330, 0, 1) * .75
    elif shape == "tree":
        top = np.full(w, 330.0)
        for _ in range(74):
            c, tall, broad = r.randrange(w), r.uniform(120, 290), r.uniform(.19, .27); d = np.abs((x - c + w / 2) % w - w / 2); step = tall / 7
            down = d / broad; tiers = np.floor(down / step) * step * .72 + np.mod(down, step) * .42 + (d > 4) * 4; top = np.minimum(top, np.where(down < tall, 330 - tall + tiers, 330))
        lines = np.clip(1.8 - np.abs(np.mod(y - top * .7 + 6 * np.sin(x / 9.0), 17) - 8), 0, 1) * np.clip(1 - (y - top) / 300, 0, 1) * .5
    elif shape == "dune":
        u = x * tau
        top = 105 + 54 * np.sin(u * 3 + r.random() * 6) + 24 * np.sin(u * 5 + r.random() * 6)
        ripples = y - top * .65 + 9 * np.sin(u * 12 + y / 230) + 4 * np.sin(u * 21)
        lines = np.clip(1.5 - np.abs(np.mod(ripples, 21) - 10), 0, 1) * np.clip(1 - (y - top) / 460, 0, 1) * .85
    elif shape == "mesa":
        top = np.full(w, 253.)
        for at in range(0, w, 540):
            crest, rise = at + r.randrange(160, 380), r.randrange(133, 225)
            slope = np.abs(x - crest)
            top = np.minimum(top, 253 - np.clip(rise - np.maximum(slope - 52, 0) * 1.45, 0, rise) // 19 * 19)
        lines = np.clip(1.6 - np.abs(np.mod(y + 6 * np.sin(x * tau * 9), 25) - 12), 0, 1) * .85
    elif shape in ("roof", "tower-night"):
        lit = shape == "tower-night"
        top = np.full(w, 330.0); at = 0
        while at < w:
            wide, tall = r.randrange(90, 210), r.uniform(70, 300); top[at:at + wide] = 330 - tall; mid = at + wide // 2
            if r.random() < .3: top[max(mid - 5, 0):mid + 5] = 330 - tall - r.uniform(20, 28)
            elif r.random() < .35: top[at:at + wide] += np.abs(np.arange(len(top[at:at + wide])) - wide / 2) * .5
            for wy in range(int(330 - tall + 46), h, 44):
                for wx in range(at + 20, min(at + wide - 26, w), 34):
                    if r.random() < (.44 if lit else .62): lines[wy:wy + 20, wx:wx + 13] = r.uniform(.45, .95)
            at += wide
        if lit: ink = (251, 199, 116)
    else:
        return built(shape, tint, seed, w, h)
    paper = stock.paper(w, h, tint, seed, .5); return cut(stock.mark(paper, np.broadcast_to(lines, (h, w)).astype("f4"), ink, .91 if shape == "tower-night" else .7, seed, .4), np.broadcast_to(y >= top, (h, w)).astype("f4"), seed, .55 if shape == "tree" else 1.0)


def built(shape, tint, seed, w, h):
    """Silhouettes, recessed ink and picked-out ink for cut architectural stock."""
    masks = [Image.new("L", (w, h)) for _ in range(3)]
    m, d, a = (ImageDraw.Draw(mask) for mask in masks)
    r = random.Random(seed)
    ink, accent = tuple(int(c * .43) for c in tint), (222, 191, 141)
    if shape in ("rail", "tray", "table-edge", "dock"):
        m.rectangle((0, 29, w, h), fill=255)
        d.rectangle((0, 49, w, 67), fill=195)
        a.line((0, 42, w, 42), fill=170, width=3)
        if shape == "rail":
            for x in range(30, w, 90):
                d.rounded_rectangle((x, 78, x + 59, 256), radius=16, outline=200, width=5)
        elif shape in ("tray", "dock"):
            for x in range(34, w, 135):
                d.rounded_rectangle((x, 81, x + 70, 96), radius=6, fill=222)
                a.ellipse((x + 83, 83, x + 92, 92), fill=210)
        else:
            for y in (82, 96, 122):
                d.line((0, y, w, y), fill=123, width=3)
    elif shape in ("tickers", "racks", "lockboxes", "hoods", "pallets"):
        m.rectangle((0, 489, w, h), fill=255)
        for x in range(16, w, 270):
            l, b = x + 12, x + 230
            floor = r.randrange(144, 225) if shape != "lockboxes" else 155
            m.rounded_rectangle((x, floor, x + 242, 709), radius=11, fill=255)
            d.rectangle((l, floor + 16, b, 710), outline=190, width=5)
            if shape == "tickers":
                accent = (149, 201, 171)
                for y in range(floor + 28, 620, 115):
                    d.rectangle((l + 8, y, b - 8, y + 91), fill=210, outline=255, width=3)
                    for row in (21, 43, 65):
                        a.line((l + 15, y + row, b - 14, y + row), 64, 2)
                    for j in range(11):
                        bx = l + 23 + 15 * j
                        a.rectangle((bx, y + 72 - r.randrange(12, 59), bx + 7, y + 72), fill=r.randrange(142, 255))
            elif shape == "racks":
                accent = (141, 230, 188)
                for y in range(floor + 33, 670, 56):
                    d.rectangle((l + 9, y, b - 9, y + 34), fill=185)
                    for vent in range(l + 19, b - 66, 8):
                        a.line((vent, y + 7, vent, y + 27), 88, 2)
                    for j in range(4):
                        u = b - 52 + 10 * j
                        a.ellipse((u, y + 13, u + 6, y + 19), fill=r.choice((100, 178, 255)))
            elif shape == "lockboxes":
                for y in range(floor + 28, 670, 78):
                    for u in (l + 8, l + 110):
                        d.rounded_rectangle((u, y, u + 94, y + 65), radius=5, outline=207, width=5)
                        d.rectangle((u + 33, y + 26, u + 63, y + 39), fill=187)
                        a.ellipse((u + 75, y + 28, u + 84, y + 37), fill=220)
            elif shape == "hoods":
                accent = (211, 233, 199)
                for y in range(floor + 27, 600, 148):
                    d.rectangle((l + 8, y, b - 8, y + 119), fill=157)
                    a.line((l + 18, y + 18, b - 19, y + 18), 236, 5)
                    for j in range(5):
                        u = l + 23 + j * 34; v = y + 107 - r.randrange(21, 57)
                        a.polygon(((u + 7, v), (u + 13, v), (u + 13, v + 12), (u + 20, y + 106), (u, y + 106), (u + 7, v + 12)), fill=174)
            else:
                for y in range(floor + 25, 670, 130):
                    d.line((l, y + 104, b, y + 104), fill=242, width=10)
                    for u in (l + 13, l + 112):
                        v = y + r.randrange(9, 31)
                        d.rectangle((u, v, u + 84, y + 98), outline=235, width=5)
                        d.line((u + 6, y + 92, u + 77, v + 7), 164, 6)
    elif shape in ("gallery", "ribs", "columns"):
        m.rectangle((0, 591, w, h), fill=255)
        for x in range(0, w, 540):
            if shape == "columns":
                m.rectangle((x + 37, 28, x + 82, h), fill=255)
                a.line((x + 48, 30, x + 48, h), fill=148, width=5)
                m.line((x + 347, 8, x + 347, 241), fill=255, width=9)
                m.polygon(((x + 318, 241), (x + 375, 241), (x + 400, 280), (x + 293, 280)), fill=255)
                a.ellipse((x + 303, 268, x + 389, 285), fill=242)
                continue
            arch = (x + 23, 36, x + 517, 473)
            heavy = 51 if shape == "ribs" else 34
            m.arc(arch, 180, 360, fill=255, width=heavy)
            d.arc((x + 34, 47, x + 506, 462), 180, 360, fill=215, width=6)
            for u in (x + 23, x + 517 - heavy):
                m.rectangle((u, 248, u + heavy, h), fill=255)
                a.line((u + 12, 258, u + 12, 580), fill=167, width=4)
                if shape == "ribs":
                    for y in range(266, 590, 47):
                        a.ellipse((u + 28, y, u + 35, y + 7), fill=220)
                else:
                    for y in (249, 280, 550, 572):
                        d.line((u, y, u + heavy, y), fill=210, width=6)
    elif shape == "cranes":
        m.rectangle((0, 384, w, h), fill=255)
        for x in range(0, w, 540):
            y = r.randrange(48, 127)
            m.polygon(((x + 39, y + 24), (x + 471, y), (x + 488, y + 27), (x + 39, y + 55)), fill=255)
            for u in (x + 91, x + 235):
                m.line((u, y + 45, u - 17, 420), fill=255, width=26)
                a.line((u + 4, y + 53, u - 13, 377), fill=175, width=4)
            m.line((x + 424, y + 30, x + 424, y + 177), fill=255, width=7)
            m.arc((x + 405, y + 158, x + 425, y + 188), 0, 270, fill=255, width=6)
            for u in (x + 25, x + 135, x + 255, x + 365):
                for v in range(r.randrange(274, 365), 390, 34):
                    m.rectangle((u, v, u + 102, v + 39), fill=255)
                    d.rectangle((u + 1, v + 2, u + 100, v + 34), outline=206, width=4)
                    for slat in range(u + 10, u + 99, 14):
                        a.line((slat, v + 7, slat, v + 30), fill=128, width=2)
    elif shape in ("trading-desks", "benches", "partitions", "glassware", "pier"):
        m.rectangle((0, 330, w, h), fill=255)
        for x in range(12, w, 270):
            y = r.randrange(146, 211)
            if shape == "trading-desks":
                for u, v in ((x + 11, y), (x + 123, y + 21)):
                    m.rounded_rectangle((u, v, u + 97, v + 66), radius=6, fill=255)
                    m.rectangle((u + 44, v + 63, u + 52, 306), fill=255)
                    d.rectangle((u + 8, v + 8, u + 89, v + 55), fill=228)
                    a.line((u + 16, v + 41, u + 37, v + 30, u + 53, v + 37, u + 80, v + 19), fill=221, width=3)
                m.polygon(((x, 277), (x + 240, 277), (x + 218, 347), (x + 12, 347)), fill=255)
                a.line((x + 11, 289, x + 227, 289), fill=187, width=5)
            elif shape == "benches":
                m.rounded_rectangle((x + 4, y, x + 245, 394), radius=12, fill=255)
                for v in (y + 15, 281, 320):
                    a.line((x + 11, v, x + 238, v), fill=166, width=5)
                for u in range(x + 21, x + 227, 48):
                    d.rectangle((u, y + 25, u + 37, 278), outline=208, width=4)
            elif shape == "partitions":
                m.rectangle((x + 4, y + 48, x + 160, 418), fill=255)
                for v in (y + 57, y + 105, y + 152):
                    d.line((x + 10, v, x + 149, v), fill=205, width=6)
                m.line((x + 211, y, x + 211, 347), fill=255, width=7)
                m.polygon(((x + 194, y - 23), (x + 228, y - 23), (x + 241, y + 17), (x + 180, y + 17)), fill=255)
                a.line((x + 183, y + 14, x + 238, y + 14), fill=225, width=5)
            elif shape == "glassware":
                accent = (190, 223, 181)
                m.rectangle((x + 2, 270, x + 248, 388), fill=255)
                a.line((x + 8, 284, x + 242, 284), fill=194, width=5)
                for u in range(x + 19, x + 218, 53):
                    v = y + r.randrange(0, 37)
                    m.polygon(((u + 14, v), (u + 28, v), (u + 28, v + 31), (u + 42, 260), (u + 41, 271),
                               (u, 271), (u, 259), (u + 14, v + 31)), fill=255)
                    a.polygon(((u + 10, 243), (u + 24, 248), (u + 34, 243), (u + 38, 263), (u + 4, 263)), fill=151)
                    d.line((u + 15, v + 8, u + 26, v + 8), fill=235, width=4)
            else:
                m.polygon(((x, y + 56), (x + 98, y), (x + 237, y + 49), (x + 237, 338), (x, 338)), fill=255)
                a.line((x + 6, y + 56, x + 98, y + 6, x + 229, y + 52), fill=168, width=5)
                for u in range(x + 21, x + 226, 56):
                    d.rectangle((u, y + 78, u + 28, 518), fill=181)
                a.line((x + 4, 315, x + 244, 315), fill=140, width=4)
    elif not places.draw(shape, m, d, a, r, w, h):
        raise ValueError(f"Unknown scenery layer: {shape}")
    mask, dark, light = (np.asarray(m, "f4") / 255 for m in masks)
    paper = stock.mark(stock.paper(w, h, tint, seed, .6), dark, ink, .88, seed)
    return cut(stock.mark(paper, light, accent, .82, seed + 2), mask, seed, .58)


def cloud(seed, night=False):
    r = random.Random(seed); w, h = 900, 430; m = np.zeros((h, w), "u1"); n = r.randrange(5, 8)
    for i in range(n): u = (i + .5) / n; cv2.circle(m, (int(130 + u * 640), int(290 - 95 * math.sin(math.pi * u) * r.uniform(.6, 1.2))), int(r.uniform(62, 104) * (.7 + .5 * math.sin(math.pi * u))), 1, -1)
    m[330:] = 0; y, x = np.mgrid[0:h, 0:w]; lines = np.clip(1.7 - np.abs(np.mod(y + 5 * np.sin(x / 60), 15) - 7), 0, 1) * np.clip((y - 190) / 140, 0, 1) * .7
    return cut(stock.mark(stock.paper(w, h, (70, 84, 106) if night else (238, 230, 210), seed, .4), lines.astype("f4"), (150, 164, 184) if night else (112, 122, 122), .6, seed, .4), m.astype("f4"), seed)


def disc(night=False):
    y, x = np.mgrid[0:460, 0:460]; d = np.hypot(x - 230, y - 230); seas = np.clip(stock.noise(460, 460, 90, 12, 4) - .2, 0, 1) * .5
    rings = np.clip(1.6 - np.abs(np.mod(d, 17) - 8), 0, 1) * .5; return cut(stock.mark(stock.paper(460, 460, (236, 226, 196) if night else (204, 120, 64), 5, .5), (seas if night else rings).astype("f4"), (120, 116, 108) if night else (120, 52, 30), .7, 4), (d < 206).astype("f4"), 9)


def back(kind, seed=0):
    """The sheet behind a place: engraved sky, invented stars, or interior walls."""
    w, h = 2300, 1500; r = random.Random(seed + 4); y = np.arange(h)[:, None]; x = np.arange(w)[None]; c = stock.paper(w, h, BACKS[kind], seed, .7)
    if kind in ("hall", "tech", "vault", "office", "industrial", "lab", *places.WALLS):
        return walls(kind, c, seed)
    if kind in ("sky", "dawn", "desert", "dusk"):
        gap = 15; hatch = np.clip(1.4 - np.abs(np.mod(y + 5 * np.sin(x / 210) + 3 * np.sin(x / 47), gap) - gap / 2), 0, 1) * np.clip(1.05 - y / h * 1.1, .05, 1) * .6
        if kind == "desert":
            haze = np.exp(-((y - h * .62 + 18 * np.sin(x / 319)) / 168) ** 2)
            return stock.mark(c, (hatch * .67 + .27 * haze).astype("f4"), (175, 101, 59), .65, seed)
        return stock.mark(c, hatch.astype("f4"), {"sky": (70, 104, 112), "dusk": (108, 44, 62)}.get(kind, (150, 104, 62)), .5, seed, .5)
    stars = [(r.randrange(w), r.randrange(h), r.random() ** 3) for _ in range(330)]
    def draw(d):
        for i in (420, 760, 1100, 1440): d.ellipse((w / 2 - i, h * .55 - i, w / 2 + i, h * .55 + i), outline=70, width=2)
        bright = [s for s in stars if s[2] > .42]
        for a in bright:
            near = sorted(bright, key=lambda b: math.hypot(a[0] - b[0], a[1] - b[1]))[1:2]
            for b in near: d.line((a[0], a[1], b[0], b[1]), fill=95, width=2)
        for sx, sy, m in stars: q = 1.5 + 6 * m; d.ellipse((sx - q, sy - q, sx + q, sy + q), fill=int(150 + 105 * m))
    return stock.mark(c, stock.letters(w, h, draw), (236, 228, 200), .95, seed, .2)


def walls(kind, paper, seed):
    h, w = paper.shape[:2]
    def draw(d):
        if places.wall(kind, d, w, h): return
        if kind == "vault":
            cx, cy = w // 2, h * .58
            for radius in (225, 260, 330, 406, 480):
                d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=188, width=7 if radius == 406 else 3)
            for i in range(32):
                theta = math.tau * i / 32
                u, v = cx + 446 * math.cos(theta), cy + 446 * math.sin(theta)
                d.ellipse((u - 7, v - 7, u + 7, v + 7), outline=245, width=3)
        elif kind == "industrial":
            for y in range(295, 737, 105):
                d.line((0, y, w, y), fill=162, width=6)
                for x in range(0, w, 204):
                    d.line((x, y, x + 102, y + 103, x + 204, y), fill=141, width=4)
        elif kind == "office":
            for y in range(229, 821, 23):
                d.line((0, y, w, y), fill=65, width=2)
            for x in range(174, w, 326):
                d.line((x, 0, x, h), fill=174, width=9)
                d.line((x + 11, 0, x + 11, h), fill=92, width=3)
        elif kind == "lab":
            for y in range(384, h, 109):
                d.line((0, y, w, y), fill=103, width=2)
                for x in range(45 + 86 * ((y // 109) % 2), w, 172):
                    d.line((x, y, x, y + 109), fill=87, width=2)
        elif kind == "tech":
            for x in range(80, w, 226):
                d.line((x, 0, x, h), fill=135, width=4)
                d.rectangle((x + 12, 305, x + 204, 870), outline=107, width=3)
            for y in (290, 359, 823):
                d.line((0, y, w, y), fill=161, width=5)
        else:
            for x in range(22, w, 326):
                d.arc((x, 356, x + 294, 619), 180, 360, fill=148, width=5)
                for u in (x, x + 294):
                    d.line((u, 488, u, h), fill=145, width=4)
            for y in (312, 333, 568):
                d.line((0, y, w, y), fill=133, width=4)
    ink = (108, 62, 46) if kind == "hall" else (60, 81, 88)
    return stock.mark(paper, stock.letters(w, h, draw), ink, .66, seed)


def sheet(kind, seed=0, words=""):
    """A printed sheet big enough to cover the table."""
    w, h = 2300, 1500; r = random.Random(seed); y, x = np.mgrid[0:h, 0:w].astype("f4"); L = lambda f: stock.letters(w, h, f)
    rule = lambda gap, thick=2, off=0, upright=False: np.clip(thick / 2 + .5 - np.abs(np.mod((x if upright else y) - off, gap) - gap / 2), 0, 1)
    if kind == "blueprint":
        c = stock.paper(w, h, (38, 74, 112), seed, .8); c = stock.mark(c, np.maximum(np.maximum(rule(46), rule(46, upright=True)) * .32, np.maximum(rule(230, 3), rule(230, 3, upright=True)) * .62), (206, 222, 226), .8, seed, .3)
        return stock.fold(stock.fold(c, .5, True, seed), .5, False, seed + 1)
    if kind == "corkboard":
        c = stock.paper(w, h, (176, 128, 82), seed, .5); n = stock.noise(h, w, 9, seed + 2, 3); c = c * (1 + .13 * np.clip(n, -1.6, 1.6))[..., None]; dark = np.clip(stock.noise(h, w, 13, seed + 9, 2) - 1.05, 0, 1) * 1.6; return stock.mark(c, np.clip(dark, 0, 1).astype("f4"), (74, 42, 24), .75, seed, .4)
    if kind == "cutting-mat":
        c = stock.paper(w, h, (46, 98, 84), seed, .35); c = stock.mark(c, np.maximum(np.maximum(rule(50), rule(50, upright=True)) * .30, np.maximum(rule(250, 3), rule(250, 3, upright=True)) * .70), (206, 226, 196), .8, seed, .2); cuts = lambda d: [d.line((u, v, u + 900 * math.cos(g), v + 900 * math.sin(g)), fill=80, width=2) for u, v, g in ((r.randrange(w), r.randrange(h), r.uniform(0, 6.3)) for _ in range(12))]
        return stock.mark(c, L(lambda d: ([d.line((0, h - 60 - 500 * i, w, h - 60 - 500 * i - w * .577), fill=120, width=3) for i in range(6)], [d.text((30 + 250 * i, 24), str(i), fill=210, font=stock.font("LibreCaslonText-Regular", 34)) for i in range(10)], cuts(d))), (206, 226, 196), .7, seed, .2)
    if kind == "world-map":
        land = cv2.GaussianBlur(cv2.resize(cv2.imread(str(stock.SCANS / "land.png"), 0), (w, w // 2), interpolation=cv2.INTER_AREA).astype("f4") / 255, (0, 0), 1.0); land = np.clip((cv2.copyMakeBorder(land, (h - w // 2) // 2, h - w // 2 - (h - w // 2) // 2, 0, 0, cv2.BORDER_REPLICATE) - .5) * 3 + .5, 0, 1); near = cv2.GaussianBlur(land, (0, 0), 16) * (1 - land); c = stock.paper(w, h, (150, 178, 170), seed, .9) * (1 - land[..., None]) + stock.paper(w, h, (222, 204, 162), seed + 1, .9) * land[..., None]
        c = stock.mark(c, np.clip(near * rule(9) * 1.5, 0, 1).astype("f4"), (48, 92, 98), .7, seed); edge = np.clip(np.abs(cv2.GaussianBlur(land, (0, 0), 2) - land) * 3, 0, 1); c = stock.mark(c, np.maximum(edge * .9, np.maximum(rule(w / 12, 2), rule(w / 12, 2, upright=True)) * .30).astype("f4"), (84, 62, 46), .8, seed, .3); return stock.fold(stock.fold(stock.fold(c, .25, True, seed), .75, True, seed + 1), .5, False, seed + 2)
    if kind == "printout":
        c = stock.paper(w, h, "bone", seed, .5); band = np.mod(y, 150) < 75; c = np.where(band[..., None], c * np.array([.84, .95, .86], "f4"), c); f = stock.font("SpecialElite", 30); hexed = "0123456789abcdef"
        c = stock.mark(c, L(lambda d: [d.text((130 + 356 * k, 21 + 37.5 * n), "".join(r.choice(hexed) for _ in range(16)), fill=110, font=f, anchor="lm") for n in range(h // 37) for k in range(6)]), stock.INK, .55, seed); return stock.mark(c, np.clip(17 - np.minimum(np.hypot(x - 50, np.mod(y, 75) - 37), np.hypot(x - w + 50, np.mod(y, 75) - 37)), 0, 1), (70, 62, 54), .7, seed, .1)
    if kind == "banknote-paper":
        c = stock.paper(w, h, (196, 206, 178), seed, .7); lines = np.zeros((h, w), "f4")
        for j, (cx, cy) in enumerate(((560, 430), (1720, 1060))):
            g = np.hypot(x - cx, y - cy); q = np.arctan2(y - cy, x - cx)
            for k in (9, 14): lines = np.maximum(lines, np.clip(1.5 - np.abs(np.mod(g + 26 * np.sin(q * k + j), 38) - 19), 0, 1) * np.clip(1.25 - g / 640, 0, 1))
        for k in (1, -1): lines = np.maximum(lines, np.clip(1.4 - np.abs(np.mod(y + 34 * k * np.sin(x / 96), 46) - 23), 0, 1) * .42)
        return stock.mark(c, lines, (52, 98, 78), .62, seed, .3)
    if kind == "sea-chart":
        c = stock.paper(w, h, (190, 204, 188), seed, 1.0); n = stock.noise(h, w, 620, seed + 3, 3) * 4; g = np.hypot(*np.gradient(n)) + 1e-4; iso = np.clip(1.6 - np.abs(np.mod(n, 1) - .5) / g, 0, 1); c = c * (1 - .06 * np.clip(np.floor(n), -2, 3)[..., None] * np.array([1, .5, .3], "f4")); c = stock.mark(c, iso * .75, (58, 100, 112), .8, seed, .4)
        cx, cy = 1700, 460
        def rose(d):
            for i in range(32): a = i * math.pi / 16; d.line((cx, cy, cx + 2600 * math.cos(a), cy + 2600 * math.sin(a)), fill=52 if i % 4 else 100, width=2)
            for q in (150, 162, 220): d.ellipse((cx - q, cy - q, cx + q, cy + q), outline=200, width=3)
            f = stock.font("LibreCaslonText-Regular", 27)
            for _ in range(240): u, v = r.randrange(w), r.randrange(h); d.text((u, v), str(r.randrange(4, 96)), fill=150, font=f)
        return stock.fold(stock.fold(stock.mark(c, L(rose), (76, 60, 52), .75, seed, .3), .33, True, seed), .66, True, seed + 1)
    if kind == "ledger":
        c = stock.paper(w, h, (206, 206, 176), seed, 1.0); c = stock.mark(c, rule(62) * .6, (62, 96, 120), .7, seed); return stock.mark(c, L(lambda d: [d.line((q, 0, q, h), fill=210, width=3) for q in (260, 272, 1010, 1300, 1312, 1980)]), stock.RED, .6, seed)
    if kind == "field-notes":
        c = stock.paper(w, h, "bone", seed, 1.3); c = stock.mark(c, np.maximum(rule(58), rule(58, upright=True)) * .38, (92, 112, 120), .7, seed); stain = np.exp(-((np.hypot(x - 1830, y - 1050) + 5 * stock.noise(h, w, 120, seed, 3) - 190) / 9) ** 2); return c * (1 - .30 * stain[..., None] * np.array([.4, .75, 1], "f4"))
    if kind == "case-file":
        c = stock.paper(w, h, (190, 152, 102), seed, 1.5); return stock.mark(stock.fold(c, .06, True, seed), L(lambda d: ([d.line((230, q, 980, q), fill=130, width=3) for q in (150, 220, 290)], d.rectangle((200, 90, 1010, 340), outline=190, width=5))), stock.INK, .7, seed)
    body = (words.split() or ["\u2014"]) * 40; f = stock.font("LibreCaslonText-Regular", 25)
    def print_news(d):
        n = 0
        for col in range(6):
            left = 60 + col * 370; top = 50
            while top < h - 30:
                line = []
                while f.getlength(" ".join([*line, body[n % len(body)]])) < 335: line.append(body[n % len(body)]); n += 1
                gap = (335 - sum(f.getlength(q) for q in line)) / max(len(line) - 1, 1); at = left
                for q in line: d.text((at, top), q, fill=150, font=f); at += f.getlength(q) + gap
                top += 34
            if col: d.line((left - 18, 50, left - 18, h - 50), fill=120, width=2)
    return stock.fold(stock.mark(stock.paper(w, h, "newsprint", seed, 1.3), L(print_news), seed=seed, bite=.55), .5, False, seed)


def floor(kind, seed=0):
    """What is underfoot in a place: boards, tiles, grass, sand, snow."""
    w, h = 2300, 1500; r = random.Random(seed); c = stock.paper(w, h, homes.FLOORS[kind], seed, .8); y, x = np.mgrid[0:h, 0:w].astype("f4"); dark = tuple(int(q * .5) for q in homes.FLOORS[kind])
    if kind in ("sand", "snow", "moon", "earth", "cloud", "water", "concrete"):
        n = 9 * np.sin(x / 210 + r.random() * 6) + 6 * np.sin(x / 83 + y / 160); gap = 44 if kind != "water" else 30; lines = np.clip(1.5 - np.abs(np.mod(y + n, gap) - gap / 2), 0, 1) * np.clip(stock.noise(h, w, 170, seed + 3, 3) + .35, 0, 1) * (.8 if kind != "snow" else .45); return stock.mark(c, lines.astype("f4"), dark, .5, seed, .3)
    def draw(d):
        if kind == "boards":
            for i, u in enumerate(range(0, h, 94)): d.line((0, u, w, u), fill=190, width=4); [d.line((q, u, q, u + 94), fill=170, width=4) for q in range((i * 431) % 700, w, 700)]; [d.line((q, u + 47 + r.randrange(-24, 25), q + r.randrange(90, 260), u + 47 + r.randrange(-24, 25)), fill=52, width=2) for q in range(0, w, 260)]
        elif kind == "parquet": [d.polygon(((q, u), (q + 100, u + 100), (q + 135, u + 65), (q + 35, u - 35)), outline=170) if j % 2 else d.polygon(((q, u), (q + 100, u - 100), (q + 135, u - 65), (q + 35, u + 35)), outline=170) for i, u in enumerate(range(-60, h + 140, 70)) for j, q in enumerate(range(-140, w, 135))]
        elif kind in ("tiles", "stone", "slate", "lino", "checker"):
            k = {"tiles": 150, "checker": 170, "slate": 190, "lino": 300}.get(kind, 210)
            for i, u in enumerate(range(0, h, k)): d.line((0, u, w, u), fill=140, width=4); [d.line((q, u, q, u + k), fill=140, width=4) for q in range((i % 2) * (k // 2 if kind == "stone" else 0), w, k)]
            if kind in ("tiles", "lino", "checker"): [d.rectangle((q + 4, u + 4, q + k - 4, u + k - 4), fill=48 if kind != "checker" else 215) for i, u in enumerate(range(0, h, k)) for j, q in enumerate(range(0, w, k)) if (i + j) % 2]
        elif kind == "grass":
            for _ in range(2600): q, u = r.randrange(w), r.randrange(h); d.line((q, u, q + r.randrange(-7, 8), u - r.randrange(14, 30)), fill=r.randrange(70, 170), width=3)
        elif kind == "asphalt":
            [d.ellipse((q, u, q + 3, u + 3), fill=110) for q, u in ((r.randrange(w), r.randrange(h)) for _ in range(2600))]
        elif kind in ("carpet", "blue-carpet"):
            for u in range(0, h, 120): [d.polygon(((q + 60, u), (q + 120, u + 60), (q + 60, u + 120), (q, u + 60)), outline=130) for q in range(0, w, 120)]
    c = stock.mark(c, stock.letters(w, h, draw), dark, .55, seed, .3)
    if kind == "asphalt": c = stock.mark(c, stock.letters(w, h, lambda d: [d.rectangle((q, h * .62, q + 170, h * .62 + 22), fill=235) for q in range(0, w, 330)]), (232, 222, 190), .85, seed)
    return c


def capped(img, seed):
    """The same outline in white, to rise behind it as the snow lies deeper."""
    h, w = img.shape[:2]; return stock.pack(stock.paper(w, h, (238, 242, 245), seed, .3), img[..., 3] / 255)


def bake(name, words=""):
    _, kind, *rest = name.split(":"); seed = 11 + sum(map(ord, name))
    if kind == "sheet": return stock.pack(sheet(rest[0], seed, words), np.ones((1500, 2300)))
    if kind == "back": return stock.pack(back(rest[0], seed), np.ones((1500, 2300)))
    if kind == "floor": return stock.pack(floor(rest[0], seed), np.ones((1500, 2300)))
    if kind == "cloud": return cloud(seed, rest[0] == "night")
    if kind == "cap": return capped(layer(PLACES[rest[0]][2][int(rest[1])][0], PLACES[rest[0]][2][int(rest[1])][1], 11 + sum(map(ord, name.replace(":cap:", ":layer:")))), seed)
    if kind == "disc": return disc(rest[0] == "night")
    return layer(PLACES[rest[0]][2][int(rest[1])][0], PLACES[rest[0]][2][int(rest[1])][1], seed)


def sheets(g, hour=None, floor=False):
    """What a ground needs made."""
    if g in SHEETS: return [f"place:sheet:{g}"]
    back, layers = behind(g, hour), PLACES[g][2]
    kind = "night" if back == "night" else "day"
    return [f"place:back:{back}", *([f"place:floor:{homes.UNDER[g]}"] if floor and g in homes.UNDER else []), *(f"place:layer:{g}:{i}" for i in range(len(layers))), *(f"place:cloud:{kind}:{i}" for i in range(min(3, CLOUDS.get(g, 0)))), *([f"place:disc:{kind}"] if g in DISCS else [])]
