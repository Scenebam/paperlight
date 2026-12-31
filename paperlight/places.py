"""More places cut from paper, and the shapes they are built from."""
import math

import backlots
import homes

MORE = {
    "prison": ("brick", (.92, .97, 1.04), (("cells", (128, 122, 112), .2, .10, 0), ("bars", (66, 70, 74), 1.3, .36, 0), ("tray", (52, 54, 57), -6.8, 1.55, 0))),
    "bank": ("hall", (1.10, 1.0, .88), (("pillars", (196, 180, 148), 1.2, .10, 0), ("tellers", (112, 74, 50), -2.2, .32, 0), ("rail", (74, 48, 36), -6.7, 1.55, 0))),
    "hospital": ("ward", (.97, 1.03, 1.03), (("curtains", (142, 182, 184), .9, .10, 0), ("beds", (204, 206, 196), -3.1, .32, 0), ("table-edge", (96, 130, 130), -6.8, 1.55, 0))),
    "market": ("dawn", (1.06, 1.0, .90), (("roof", (178, 158, 130), -1.3, .10, 0), ("stalls", (176, 72, 50), -1.7, .32, 0), ("dock", (96, 70, 48), -6.8, 1.55, 0))),
    "home": ("wallpaper", (1.08, 1.0, .88), (("shelves", (148, 108, 76), .3, .10, 0), ("sofa", (84, 108, 104), -3.2, .32, 0), ("table-edge", (104, 68, 46), -6.8, 1.55, 0))),
    "airport": ("office", (.98, 1.01, 1.04), (("tails", (170, 192, 202), .4, .10, 0), ("seats", (72, 88, 106), -3.3, .32, 0), ("tray", (56, 64, 74), -6.8, 1.55, 0))),
    "village": ("sky", (1.08, 1.0, .88), (("hill", (150, 158, 118), -2.1, .10, 0), ("huts", (170, 114, 72), -2.6, .29, 0), ("grass", (92, 104, 56), -6.4, 1.55, 0))),
    "street": ("dawn", (1.0, .99, .97), (("roof", (170, 158, 142), -.6, .10, 0), ("shops", (142, 88, 68), -1.5, .32, 0), ("dock", (74, 72, 72), -6.8, 1.55, 0))),
}
MORE |= backlots.PLACES | homes.PLACES
WALLS = {**backlots.WALLS, **homes.WALLS, "brick": (164, 140, 122), "ward": (212, 226, 220), "wallpaper": (216, 192, 158)}
SHAPES = ("cells", "bars", "pillars", "tellers", "curtains", "beds", "stalls", "shelves", "sofa", "tails", "seats", "huts", "grass", "shops")


def draw(shape, m, d, a, r, w, h):
    """m cuts the paper, d prints it dark, a picks things out in a pale ink. Everything repeats across the width."""
    def each(n): return [(i * w // n, w // n) for i in range(n)]
    if shape == "cells":
        m.rectangle((0, 120, w, h), fill=255)
        for x, p in each(5):
            d.rectangle((x + 60, 200, x + p - 60, h), fill=205); a.rectangle((x + 50, 190, x + p - 50, h), outline=190, width=5)
            a.rectangle((x + p // 2 - 62, 262, x + p // 2 + 62, 336), outline=215, width=5); [a.line((x + p // 2 + u, 262, x + p // 2 + u, 336), fill=215, width=5) for u in (-31, 0, 31)]
            d.line((x, 158, x + p, 158), fill=190, width=5); [d.ellipse((x + u, 135, x + u + 9, 144), fill=200) for u in range(20, p, 74)]
    elif shape == "bars":
        for y in (60, 392): m.rectangle((0, y, w, y + 30), fill=255); a.line((0, y + 8, w, y + 8), fill=150, width=3)
        for x, p in each(30): m.rectangle((x + p // 2 - 11, 20, x + p // 2 + 11, h), fill=255); a.line((x + p // 2 - 4, 20, x + p // 2 - 4, h), fill=165, width=3); m.ellipse((x + p // 2 - 20, 366, x + p // 2 + 20, 448), fill=255)
    elif shape == "pillars":
        m.rectangle((0, 20, w, 132), fill=255); m.rectangle((0, 560, w, h), fill=255)
        for y in (48, 104): d.line((0, y, w, y), fill=190, width=6)
        for x, p in each(27): d.rectangle((x + p // 2 - 17, 64, x + p // 2 + 17, 92), outline=175, width=4)
        for x, p in each(6):
            c = x + p // 2; m.polygon(((c - 82, 128), (c + 82, 128), (c + 58, 172), (c - 58, 172)), fill=255); m.rectangle((c - 52, 160, c + 52, h), fill=255); m.rectangle((c - 78, 520, c + 78, h), fill=255)
            for u in range(-40, 45, 16): d.line((c + u, 180, c + u, 512), fill=190, width=5)
            d.line((c - 76, 536, c + 76, 536), fill=200, width=5)
    elif shape == "tellers":
        m.rectangle((0, 330, w, h), fill=255); a.line((0, 344, w, 344), fill=205, width=7)
        for x, p in each(8):
            m.rounded_rectangle((x + 40, 118, x + p - 40, 352), radius=70, fill=255); d.rounded_rectangle((x + 62, 142, x + p - 62, 330), radius=52, fill=215)
            for u in range(x + 84, x + p - 70, 24): a.line((u, 160, u, 326), fill=195, width=4)
            a.arc((x + p // 2 - 38, 262, x + p // 2 + 38, 338), 180, 360, fill=240, width=6); d.rectangle((x + 26, 378, x + p - 26, 560), outline=205, width=6)
    elif shape == "curtains":
        m.rectangle((0, 60, w, 78), fill=255); m.rectangle((0, 560, w, h), fill=255)
        for x, p in each(6):
            left, right = x + 28, x + p - 96; m.rectangle((left, 70, right, 585), fill=255)
            for u in range(left + 12, right, 26): d.line((u, 92, u + r.randrange(-5, 6), 575), fill=r.randrange(110, 200), width=5); a.ellipse((u - 6, 60, u + 6, 74), outline=230, width=3)
    elif shape == "beds":
        for x, p in each(5):
            m.rounded_rectangle((x + 34, 126, x + 62, 470), radius=12, fill=255); m.rounded_rectangle((x + p - 86, 196, x + p - 60, 470), radius=12, fill=255); m.rounded_rectangle((x + 48, 236, x + p - 70, 372), radius=26, fill=255); m.rounded_rectangle((x + 60, 196, x + 196, 268), radius=30, fill=255)
            d.line((x + 60, 288, x + p - 76, 288), fill=190, width=5); d.rectangle((x + 230, 288, x + p - 78, 366), fill=120); d.arc((x + 70, 206, x + 186, 262), 180, 350, fill=170, width=4)
            m.rectangle((x + p - 34, 60, x + p - 26, 470), fill=255); m.rounded_rectangle((x + p - 52, 66, x + p - 8, 140), radius=12, fill=255); d.rounded_rectangle((x + p - 44, 92, x + p - 16, 134), radius=8, fill=190)
        m.rectangle((0, 452, w, h), fill=255); d.line((0, 470, w, 470), fill=150, width=4)
    elif shape == "stalls":
        m.rectangle((0, 470, w, h), fill=255)
        for x, p in each(6):
            y = r.randrange(66, 128); l, q = x + 14, x + p - 22; m.polygon(((l + 34, y), (q - 34, y), (q, y + 112), (l, y + 112)), fill=255); n = 8; s = (q - l) / n
            for i in range(n):
                u = l + i * s; m.pieslice((u, y + 92, u + s, y + 136), 0, 180, fill=255)
                if i % 2: a.polygon(((l + 34 + (q - l - 68) * i / n, y), (l + 34 + (q - l - 68) * (i + 1) / n, y), (u + s, y + 112), (u, y + 112)), fill=250); a.pieslice((u, y + 92, u + s, y + 134), 0, 180, fill=250)
            for u in (l + 20, q - 32): m.rectangle((u, y + 100, u + 13, 480), fill=255)
            m.rectangle((l + 4, 372, q - 4, 480), fill=255); d.rectangle((l + 16, 408, q - 16, 470), outline=200, width=5)
            for i in range(7): c = l + 44 + i * (q - l - 88) / 6; e = r.randrange(24, 34); m.ellipse((c - e, 372 - e * 1.5, c + e, 372 + e * .5), fill=255); d.arc((c - e + 4, 376 - e * 1.5, c + e - 4, 368 + e * .5), 20, 200, fill=190, width=4)
    elif shape == "shelves":
        m.rectangle((0, 610, w, h), fill=255); d.line((0, 628, w, 628), fill=180, width=5)
        for x, p in each(5):
            l, q = x + 40, x + 330; m.rectangle((l, 90, q, 625), fill=255); d.rectangle((l + 14, 104, q - 14, 612), fill=165)
            for y in range(210, 620, 100):
                a.line((l + 14, y, q - 14, y), fill=230, width=9); u = l + 22
                while u < q - 40:
                    t = r.randrange(12, 26); k = r.randrange(48, 82); (a if r.random() < .55 else d).rectangle((u, y - k, u + t, y - 5), fill=r.randrange(130, 235)); u += t + r.choice((2, 3, 24))
            c = x + 435; m.rectangle((c - 62, 170, c + 62, 330), fill=255); d.rectangle((c - 48, 184, c + 48, 316), outline=210, width=6); a.polygon(((c - 40, 306), (c - 8, 236), (c + 12, 274), (c + 24, 252), (c + 42, 306)), fill=190)
    elif shape == "sofa":
        m.rectangle((0, 500, w, h), fill=255); d.line((0, 516, w, 516), fill=150, width=5)
        for x, p in each(4):
            l, q = x + 36, x + 470; m.rounded_rectangle((l + 30, 150, q - 30, 440), radius=46, fill=255); [m.rounded_rectangle((u, 238, u + 78, 480), radius=34, fill=255) for u in (l, q - 78)]; m.rectangle((l + 30, 400, q - 30, 480), fill=255); [m.rectangle((u, 470, u + 16, 512), fill=255) for u in (l + 26, q - 42)]
            mid = (l + q) // 2; [d.rounded_rectangle(b, radius=22, outline=195, width=6) for b in ((l + 82, 176, mid - 5, 352), (mid + 5, 176, q - 82, 352), (l + 82, 352, mid - 5, 418), (mid + 5, 352, q - 82, 418))]
            c = x + 575; m.rectangle((c - 5, 150, c + 5, 512), fill=255); m.polygon(((c - 34, 62), (c + 34, 62), (c + 60, 156), (c - 60, 156)), fill=255); a.polygon(((c - 27, 72), (c + 27, 72), (c + 49, 148), (c - 49, 148)), fill=235); m.ellipse((c - 42, 496, c + 42, 516), fill=255)
    elif shape == "tails":
        m.rectangle((0, 410, w, h), fill=255); d.line((0, 430, w, 430), fill=160, width=5)
        for x, p in each(3):
            m.polygon(((x + 96, 60), (x + 196, 60), (x + 330, 290), (x + 176, 290)), fill=255); a.polygon(((x + 118, 78), (x + 182, 78), (x + 236, 170), (x + 166, 170)), fill=225); m.rounded_rectangle((x + 120, 270, x + p - 60, 388), radius=58, fill=255); m.rectangle((x + 300, 376, x + 316, 420), fill=255); m.rectangle((x + 640, 376, x + 656, 420), fill=255)
            for u in range(x + 230, x + p - 130, 34): d.ellipse((u, 306, u + 16, 326), fill=215)
            d.line((x + 170, 346, x + p - 80, 346), fill=170, width=5); m.polygon(((x + 420, 340), (x + 520, 340), (x + 640, 420), (x + 590, 420)), fill=255)
    elif shape == "seats":
        m.rectangle((0, 470, w, h), fill=255); d.line((0, 486, w, 486), fill=140, width=5)
        for x, p in each(5):
            m.rectangle((x + 20, 372, x + p - 70, 390), fill=255); [m.polygon(((u, 386), (u + 14, 386), (u + 26, 474), (u - 12, 474)), fill=255) for u in (x + 70, x + p - 130)]
            for i in range(4): u = x + 26 + i * 108; m.rounded_rectangle((u, 172, u + 94, 334), radius=22, fill=255); m.rounded_rectangle((u - 3, 318, u + 98, 380), radius=16, fill=255); d.rounded_rectangle((u + 12, 188, u + 82, 316), radius=14, outline=190, width=5); a.line((u + 6, 330, u + 90, 330), fill=190, width=5)
    elif shape == "huts":
        m.rectangle((0, 420, w, h), fill=255)
        for x, p in each(5):
            y = r.randrange(80, 150); l, q = x + 30, x + p - r.randrange(70, 150); c = (l + q) // 2; m.rectangle((l + 44, y + 130, q - 44, 430), fill=255); m.polygon(((c, y), (q, y + 172), (l, y + 172)), fill=255)
            for i in range(17): u = l + 12 + i * (q - l - 24) / 16; d.line((c + (u - c) * .12, y + 18, u, y + 166), fill=195, width=4)
            d.rounded_rectangle((c - 36, y + 214, c + 36, 440), radius=30, fill=225); a.rectangle((l + 74, y + 214, l + 112, y + 254), outline=220, width=5)
    elif shape == "grass":
        m.rectangle((0, 120, w, h), fill=255)
        for i in range(380): u = i * w / 380; k = r.randrange(34, 110); s = r.randrange(-24, 25); m.polygon(((u - 7, 130), (u + 7, 130), (u + s, 130 - k)), fill=255)
        for i in range(260): u = r.randrange(w); v = r.randrange(120, 330); d.line((u, v, u + r.randrange(-8, 9), v - 34), fill=r.randrange(110, 200), width=3)
    elif shape == "shops":
        m.rectangle((0, 440, w, h), fill=255); d.line((0, 520, w, 520), fill=180, width=6)
        for x, p in each(6):
            y = r.randrange(50, 120); q = x + p - 1; m.rectangle((x + 8, y, q - 8, 530), fill=255); d.line((x + 8, y + 18, q - 8, y + 18), fill=200, width=7)
            for u in range(x + 54, q - 80, 116): d.rectangle((u, y + 48, u + 58, y + 124), fill=205); a.rectangle((u - 5, y + 43, u + 63, y + 129), outline=190, width=4)
            a.rectangle((x + 26, 238, q - 26, 272), fill=215); [d.rectangle((u, 247, u + r.randrange(16, 30), 263), fill=230) for u in range(x + 60, q - 90, 38)]
            d.rectangle((x + 32, 294, q - 150, 440), fill=195); a.rectangle((x + 26, 288, q - 144, 446), outline=205, width=5); a.line((x + 60, 410, x + 150, 306), fill=140, width=6); d.rectangle((q - 116, 294, q - 38, 522), outline=225, width=8); a.ellipse((q - 58, 404, q - 48, 414), fill=235)
    elif shape in homes.SHAPES: homes.draw(shape, m, d, a, r, w, h)
    else: return backlots.draw(shape, m, d, a, r, w, h)
    return True


def wall(kind, d, w, h):
    if kind == "brick":
        for y in range(0, h, 62):
            d.line((0, y, w, y), fill=105, width=3)
            for x in range(70 * ((y // 62) % 2), w, 140): d.line((x, y, x, y + 62), fill=100, width=3)
    elif kind == "ward":
        for y in (520, 536): d.line((0, y, w, y), fill=170, width=4)
        for x in range(120, w, 410): d.rectangle((x, 120, x + 230, 420), outline=130, width=6); d.line((x + 115, 120, x + 115, 420), fill=120, width=4)
    elif kind == "wallpaper":
        for x in range(0, w, 92):
            d.line((x, 0, x, h), fill=120, width=3); d.line((x + 12, 0, x + 12, h), fill=75, width=2)
            for y in range(60 + 60 * ((x // 92) % 2), h, 120): d.ellipse((x + 44, y, x + 58, y + 22), outline=130, width=3); d.line((x + 51, y + 22, x + 51, y + 44), fill=110, width=2)
    elif kind == "bedpaper":
        for x in range(0, w, 130):
            for y in range(40 + 65 * ((x // 130) % 2), h, 130): [d.ellipse((x + 40 + 15 * u - 9, y + 15 * v - 9, x + 40 + 15 * u + 9, y + 15 * v + 9), fill=105) for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))]; d.ellipse((x + 33, y - 7, x + 47, y + 7), fill=160)
    elif kind == "deep":
        for y in range(20, h, 34): d.line([(x, y + 7 * math.sin(x / 70 + y)) for x in range(0, w + 20, 20)], fill=int(60 + 60 * (1 - y / h)), width=3)
        for x in range(150, w, 520): d.polygon(((x, 0), (x + 120, 0), (x - 160, h), (x - 420, h)), fill=42)
    else: return backlots.wall(kind, d, w, h)
    return True
