"""Places where money is made, moved, hidden and argued over, cut in the same layers as all the others."""
import math

PLACES = {
    "boardroom": ("office", (1.05, 1.0, .94), (("panelling", (150, 112, 78), .3, .10, 0), ("boardtable", (92, 58, 42), -2.9, .32, 0), ("table-edge", (64, 42, 34), -6.8, 1.55, 0))),
    "stage": ("drape", (1.10, .94, .92), (("truss", (74, 60, 78), 1.2, .10, 0), ("crowd", (48, 40, 58), -2.8, .32, .12), ("rail", (34, 28, 42), -6.7, 1.55, 0))),
    "evidence-room": ("vault", (1.02, 1.0, .92), (("cabinets", (124, 122, 104), .2, .10, 0), ("desklamps", (82, 66, 52), -2.8, .32, 0), ("table-edge", (62, 48, 40), -6.8, 1.55, 0))),
    "mining-hall": ("tech", (.84, .98, 1.12), (("fans", (74, 92, 108), 1.0, .10, 0), ("fans", (44, 58, 76), -2.2, .38, 0), ("tray", (30, 40, 54), -6.8, 1.55, 0))),
    "island": ("sky", (1.06, 1.02, .92), (("wave", (104, 164, 160), -2.4, .10, .35), ("palms", (92, 112, 66), -2.7, .29, .10), ("dune", (214, 180, 124), -6.6, 1.55, 0))),
    "penthouse": ("night", (.86, .90, 1.06), (("tower-night", (58, 62, 98), -1.8, .10, 0), ("terrace", (84, 70, 88), -2.9, .32, 0), ("table-edge", (48, 38, 52), -6.8, 1.55, 0))),
    "newsroom": ("office", (.96, 1.0, 1.05), (("monitors", (64, 82, 98), .7, .10, 0), ("trading-desks", (126, 92, 70), -2.8, .32, 0), ("table-edge", (74, 56, 48), -6.8, 1.55, 0))),
    "interview-room": ("plaster", (.90, 1.0, .98), (("mirror", (112, 128, 124), .4, .10, 0), ("interview", (62, 68, 70), -3.0, .32, 0), ("tray", (46, 52, 54), -6.8, 1.55, 0))),
    "marina": ("dawn", (1.04, 1.0, .94), (("yachts", (222, 214, 194), -1.6, .10, .18), ("pier", (120, 92, 68), -4.3, .32, 0), ("wave", (52, 108, 118), -6.5, 1.55, .5))),
    "parliament": ("hall", (1.08, 1.0, .88), (("dome", (186, 168, 132), .8, .10, 0), ("chamber", (110, 48, 44), -2.6, .32, 0), ("rail", (72, 44, 34), -6.7, 1.55, 0))),
    "casino": ("drape", (1.12, .96, .84), (("slots", (150, 62, 52), .7, .10, 0), ("gaming", (44, 92, 72), -3.0, .32, 0), ("rail", (70, 42, 32), -6.7, 1.55, 0))),
    "subway": ("tiles", (.94, 1.0, 1.02), (("train", (140, 152, 154), .3, .10, 0), ("columns", (74, 90, 88), -1.8, .38, 0), ("dock", (58, 62, 62), -6.8, 1.55, 0))),
    "mailroom": ("plaster", (1.04, 1.0, .92), (("mailboxes", (150, 124, 82), .6, .10, 0), ("parcels", (176, 134, 90), -3.0, .32, 0), ("dock", (72, 58, 46), -6.8, 1.55, 0))),
}
WALLS = {"drape": (142, 66, 62), "plaster": (188, 196, 184), "tiles": (206, 212, 200)}
SHAPES = ("panelling", "boardtable", "truss", "crowd", "cabinets", "desklamps", "fans", "palms", "terrace", "monitors", "mirror", "interview", "yachts", "dome", "chamber", "slots", "gaming", "train", "mailboxes", "parcels")


def draw(shape, m, d, a, r, w, h):
    """m cuts the paper, d prints it dark, a picks things out in a pale ink. Everything repeats across the width."""
    def each(n): return [(i * w // n, w // n) for i in range(n)]
    def screen(l, t, q, b): m.rounded_rectangle((l, t, q, b), radius=9, fill=255); d.rectangle((l + 9, t + 9, q - 9, b - 9), fill=220)
    if shape == "panelling":
        m.rectangle((0, 90, w, h), fill=255); a.line((0, 104, w, 104), fill=190, width=5); d.line((0, 126, w, 126), fill=190, width=6)
        for i, (x, p) in enumerate(each(9)):
            d.rectangle((x + 22, 156, x + p - 22, 560), outline=190, width=6)
            if i % 3 == 1: a.rectangle((x + 60, 200, x + p - 60, 400), fill=205); [a.line((x + 60, y, x + p - 60, y), fill=120, width=3) for y in range(216, 400, 18)]; d.line((x + 74, 370, x + 120, 330, x + 150, 345, x + p - 78, 236), fill=235, width=7)
            else: d.rectangle((x + 44, 180, x + p - 44, 536), outline=110, width=4)
    elif shape == "boardtable":
        for x, p in each(2):
            for i in range(8): u = x + 90 + i * 146; m.rounded_rectangle((u, 150, u + 104, 420), radius=34, fill=255); d.rounded_rectangle((u + 13, 166, u + 91, 330), radius=26, outline=205, width=6); a.line((u + 52, 176, u + 52, 320), fill=110, width=4)
            m.rounded_rectangle((x + 20, 324, x + p - 40, 398), radius=34, fill=255); a.line((x + 60, 338, x + p - 80, 338), fill=225, width=7); [a.polygon(((u, 330), (u + 54, 330), (u + 46, 306), (u + 8, 306)), fill=235) for u in range(x + 130, x + p - 160, 146)]
        m.rectangle((0, 396, w, h), fill=255); d.line((0, 412, w, 412), fill=170, width=6)
    elif shape == "truss":
        for y in (40, 116): m.rectangle((0, y, w, y + 16), fill=255)
        for x, p in each(30): m.line((x, 50, x + p // 2, 124, x + p, 50), fill=255, width=9)
        for x, p in each(7):
            c = x + p // 2; m.rectangle((c - 6, 120, c + 6, 160), fill=255); m.polygon(((c - 32, 158), (c + 32, 158), (c + 48, 232), (c - 48, 232)), fill=255); a.ellipse((c - 42, 216, c + 42, 244), fill=255)
        for x, p in each(3):
            c = x + p // 2; m.rectangle((c - 300, 292, c + 300, h), fill=255); a.rectangle((c - 276, 314, c + 276, 520), fill=150); [d.rectangle((c - 240 + 62 * i, 500 - k, c - 200 + 62 * i, 506), fill=235) for i, k in enumerate((40, 58, 84, 104, 132, 158, 172, 180))]
        m.rectangle((0, 560, w, h), fill=255); a.line((0, 574, w, 574), fill=190, width=6)
    elif shape == "crowd":
        m.rectangle((0, 380, w, h), fill=255)
        for row, y in enumerate((250, 330)):
            for i in range(26):
                c = i * w / 26 + (52 if row else 0) + r.randrange(-12, 13); v = y + r.randrange(-18, 19); k = r.randrange(31, 38); m.ellipse((c - k, v - k * 1.2, c + k, v + k * 1.1), fill=255); m.rounded_rectangle((c - k * 1.9, v + k * 1.25, c + k * 1.9, v + 220), radius=38, fill=255); d.arc((c - k * 1.9, v + k * 1.25, c + k * 1.9, v + 150), 190, 350, fill=170, width=5)
                if r.random() < .22: g = c + r.choice((-1, 1)) * k * 1.6; m.rounded_rectangle((g - 9, v - 92, g + 9, v + 60), radius=8, fill=255); m.rounded_rectangle((g - 20, v - 128, g + 20, v - 66), radius=5, fill=255); a.rectangle((g - 14, v - 121, g + 14, v - 74), fill=245)
    elif shape == "cabinets":
        m.rectangle((0, 600, w, h), fill=255)
        for i, (x, p) in enumerate(each(9)):
            top = r.choice((130, 130, 206)); m.rectangle((x + 8, top, x + p - 8, 620), fill=255)
            for y in range(top + 14, 590, 116): d.rectangle((x + 22, y, x + p - 22, y + 102), outline=205, width=6); a.rectangle((x + p // 2 - 44, y + 18, x + p // 2 + 44, y + 46), fill=225); d.rounded_rectangle((x + p // 2 - 36, y + 62, x + p // 2 + 36, y + 76), radius=7, fill=225)
            if top > 150: [m.rounded_rectangle((x + 34 + 4 * k, top - 26 - 26 * k, x + p - 40 - 9 * k, top - 2 - 26 * k), radius=3, fill=255) or d.line((x + 44, top - 14 - 26 * k, x + p - 60, top - 14 - 26 * k), fill=170, width=4) for k in range(3)]
    elif shape == "desklamps":
        m.rectangle((0, 384, w, h), fill=255); a.line((0, 398, w, 398), fill=190, width=6)
        for x, p in each(5):
            c = x + 116; m.ellipse((c - 48, 366, c + 48, 392), fill=255); m.line((c, 376, c - 46, 262, c + 40, 186), fill=255, width=13); m.polygon(((c + 14, 150), (c + 66, 176), (c + 104, 262), (c - 18, 208)), fill=255); a.line((c - 14, 212, c + 98, 262), fill=255, width=11)
            for k in range(5): e = r.randrange(-12, 13); m.rectangle((x + 236 + e, 356 - 24 * k, x + 410 + e, 382 - 24 * k), fill=255); d.line((x + 250 + e, 370 - 24 * k, x + 398 + e, 370 - 24 * k), fill=190, width=4)
            m.rounded_rectangle((x + 452, 322, x + 500, 388), radius=8, fill=255); m.arc((x + 486, 336, x + 520, 372), 270, 90, fill=255, width=9)
    elif shape == "fans":
        m.rectangle((0, 600, w, h), fill=255)
        for x, p in each(6):
            m.rounded_rectangle((x + 14, 110, x + p - 14, 640), radius=8, fill=255)
            for y in range(130, 590, 152):
                for u in (x + 34, x + p // 2 + 8):
                    c, v = u + 88, y + 68; d.rectangle((u, y, u + 178, y + 138), outline=190, width=5); d.ellipse((c - 58, v - 58, c + 58, v + 58), fill=215); a.ellipse((c - 58, v - 58, c + 58, v + 58), outline=190, width=5); g0 = r.random()
                    for k in range(5): g = g0 + k * math.tau / 5; a.pieslice((c - 50, v - 50, c + 50, v + 50), math.degrees(g), math.degrees(g) + 34, fill=140)
                    a.ellipse((c - 12, v - 12, c + 12, v + 12), fill=240); a.ellipse((u + 158, y + 8, u + 170, y + 20), fill=r.choice((130, 255)))
    elif shape == "palms":
        for x, p in each(3):
            m.ellipse((x + 40, 356, x + p - 60, 620), fill=255)
            for c, top, lean in ((x + p * .36, 150, -60), (x + p * .60, 214, 74)):
                pts = [(c + lean * (k / 9) ** 1.6, 440 - (440 - top) * k / 9) for k in range(10)]; m.line(pts, fill=255, width=21); [d.line((q[0] - 9, q[1], q[0] + 9, q[1] + 5), fill=190, width=4) for q in pts[1:]]; hx, hy = pts[-1]
                for k in range(8):
                    g = math.pi * (k / 7) + .02; far = 132; leaf = [(hx + far * t * math.cos(g), hy - far * t * math.sin(g) * .72 + 96 * t * t) for t in (0, .25, .5, .75, 1)]
                    for i in range(4): m.line((leaf[i], leaf[i + 1]), fill=255, width=26 - 5 * i)
                    d.line(leaf, fill=150, width=4)
        m.rectangle((0, 520, w, h), fill=255); d.line((0, 540, w, 540), fill=120, width=4)
    elif shape == "terrace":
        m.rectangle((0, 470, w, h), fill=255); m.rectangle((0, 250, w, 264), fill=255); a.line((0, 256, w, 256), fill=220, width=5)
        for x, p in each(10): m.rectangle((x + 4, 250, x + 16, 480), fill=255)
        for x, p in each(3):
            m.rounded_rectangle((x + 90, 396, x + 440, 430), radius=16, fill=255); m.polygon(((x + 330, 402), (x + 452, 290), (x + 486, 306), (x + 400, 424)), fill=255); [m.rectangle((u, 420, u + 14, 476), fill=255) for u in (x + 120, x + 380)]; d.line((x + 104, 412, x + 350, 412), fill=180, width=5)
            c = x + 640; m.polygon(((c - 46, 380), (c + 46, 380), (c + 32, 476), (c - 32, 476)), fill=255); [m.polygon(((c - 9, 390), (c + 9, 390), (c + math.cos(g) * 104, 390 - math.sin(g) * 176)), fill=255) for g in (.5, .9, 1.25, 1.57, 1.9, 2.25, 2.65)]; d.line((c - 42, 396, c + 42, 396), fill=190, width=5)
            c = x + 800; m.line((c, 300, c, 476), fill=255, width=9); m.ellipse((c - 26, 254, c + 26, 312), fill=255); a.ellipse((c - 18, 262, c + 18, 304), fill=255)
    elif shape == "monitors":
        m.rectangle((0, 560, w, h), fill=255); m.rectangle((0, 330, w, 346), fill=255)
        for i, (x, p) in enumerate(each(9)):
            for y in (120, 356):
                screen(x + 8, y, x + p - 8, y + 200); l, q = x + 30, x + p - 30; k = r.randrange(4)
                if k == 0: a.ellipse((l + 70, y + 40, q - 70, y + 146), outline=220, width=7); a.arc((l + 94, y + 40, q - 94, y + 146), 0, 360, fill=190, width=4)
                elif k == 1: a.line([(l + (q - l) * j / 6, y + 150 - r.randrange(100)) for j in range(7)], fill=235, width=7)
                elif k == 2: a.ellipse((l + 84, y + 40, l + 144, y + 100), fill=200); a.pieslice((l + 56, y + 108, l + 172, y + 260), 180, 360, fill=200)
                else: [a.rectangle((l, y + 40 + 26 * j, l + r.randrange(80, 230), y + 52 + 26 * j), fill=180) for j in range(4)]
                a.rectangle((x + 20, y + 168, x + p - 20, y + 186), fill=150)
    elif shape == "mirror":
        m.rectangle((0, 40, w, h), fill=255); d.line((0, 590, w, 590), fill=170, width=7)
        for x, p in each(3):
            d.rectangle((x + 90, 170, x + 640, 430), fill=205); a.rectangle((x + 78, 158, x + 652, 442), outline=205, width=9); [a.line((x + 150 + k, 420, x + 330 + k, 182), fill=95, width=20) for k in (0, 70, 250)]
            a.ellipse((x + 736, 180, x + 846, 290), outline=220, width=7); a.line((x + 791, 235, x + 791, 196), fill=230, width=6); a.line((x + 791, 235, x + 820, 246), fill=230, width=6)
    elif shape == "interview":
        m.rectangle((0, 500, w, h), fill=255); d.line((0, 516, w, 516), fill=150, width=5)
        for x, p in each(3):
            c = x + p // 2; m.rectangle((c - 210, 336, c + 210, 364), fill=255); a.line((c - 206, 344, c + 206, 344), fill=220, width=5); [m.rectangle((u, 360, u + 16, 510), fill=255) for u in (c - 186, c + 170)]
            for s in (-1, 1): u = c + s * 288; m.rounded_rectangle((min(u, u + s * 22), 210, max(u, u + s * 22), 508), radius=8, fill=255); m.rounded_rectangle((min(u - s * 88, u + s * 20), 392, max(u - s * 88, u + s * 20), 416), radius=8, fill=255); m.rectangle((u - s * 80 - 7, 410, u - s * 80 + 7, 508), fill=255); d.line((u + s * 10, 226, u + s * 10, 380), fill=190, width=5)
            m.line((c, 0, c, 96), fill=255, width=7); m.polygon(((c - 26, 92), (c + 26, 92), (c + 84, 156), (c - 84, 156)), fill=255); a.ellipse((c - 60, 144, c + 60, 168), fill=255); m.rounded_rectangle((c - 44, 312, c + 24, 340), radius=5, fill=255); a.ellipse((c - 34, 318, c - 22, 330), fill=255)
    elif shape == "yachts":
        m.rectangle((0, 520, w, h), fill=255)
        for x, p in each(3):
            y = r.randrange(0, 26); m.polygon(((x + 50, 400 + y), (x + 800, 372 + y), (x + 690, 540), (x + 130, 540)), fill=255); m.polygon(((x + 170, 404 + y), (x + 236, 320 + y), (x + 610, 320 + y), (x + 690, 390 + y)), fill=255); m.polygon(((x + 262, 326 + y), (x + 310, 256 + y), (x + 500, 256 + y), (x + 560, 326 + y)), fill=255); m.line((x + 404, 262 + y, x + 404, 130 + y), fill=255, width=9); m.line((x + 372, 176 + y, x + 436, 176 + y), fill=255, width=7)
            [d.rounded_rectangle((u, 342 + y, u + 58, 374 + y), radius=9, fill=230) for u in range(x + 236, x + 600, 74)]; [d.rounded_rectangle((u, 278 + y, u + 48, 306 + y), radius=7, fill=230) for u in range(x + 322, x + 490, 62)]; [d.ellipse((u, 446 + y, u + 18, 464 + y), fill=220) for u in range(x + 210, x + 640, 58)]; d.line((x + 90, 424 + y, x + 760, 402 + y), fill=190, width=6)
        for k in range(12): d.arc((k * w / 12, 552, (k + 1) * w / 12, 592), 200, 340, fill=140, width=5)
    elif shape == "dome":
        m.rectangle((0, 330, w, h), fill=255); d.line((0, 350, w, 350), fill=200, width=8); a.line((0, 334, w, 334), fill=190, width=5)
        for x, p in each(3):
            c = x + p // 2; m.pieslice((c - 190, 60, c + 190, 440), 180, 360, fill=255); m.rectangle((c - 210, 236, c + 210, 340), fill=255); m.rectangle((c - 22, 22, c + 22, 76), fill=255); m.line((c, 4, c, 40), fill=255, width=7); [d.arc((c - k, 64, c + k, 436), 180, 360, fill=170, width=4) for k in (50, 110, 160)]; [d.rounded_rectangle((u, 258, u + 26, 322), radius=13, fill=205) for u in range(c - 180, c + 170, 48)]
            for u in range(x + 28, x + p - 30, 74): d.rectangle((u, 392, u + 34, 590), outline=185, width=5); a.line((u + 17, 400, u + 17, 584), fill=120, width=5)
    elif shape == "chamber":
        for row, y in enumerate((170, 270, 370)):
            m.rectangle((0, y + 62, w, h), fill=255); a.line((0, y + 70, w, y + 70), fill=200, width=6)
            for i in range(18):
                c = i * w / 18 + 75 * (row % 2) + 36; m.rounded_rectangle((c - 46, y - 20, c + 46, y + 80), radius=20, fill=255); d.rounded_rectangle((c - 34, y - 8, c + 34, y + 58), radius=14, outline=205, width=5)
                if r.random() < .5: m.ellipse((c - 22, y - 58, c + 22, y - 8), fill=255)
        [d.line((u, 470, u, h), fill=110, width=4) for u in range(20, w, 60)]
    elif shape == "slots":
        m.rectangle((0, 600, w, h), fill=255)
        for x, p in each(8):
            c = x + p // 2; m.rounded_rectangle((x + 34, 150, x + p - 60, 640), radius=44, fill=255); a.rounded_rectangle((x + 58, 176, x + p - 84, 236), radius=18, fill=230); d.rectangle((x + 58, 266, x + p - 84, 372), fill=235)
            for k in range(3): u = x + 68 + k * (p - 162) / 3; a.rectangle((u, 278, u + (p - 190) / 3, 360), fill=235); g = u + (p - 190) / 6; [lambda: d.ellipse((g - 15, 304, g + 15, 334), fill=235), lambda: d.polygon(((g, 298), (g + 18, 319), (g, 340), (g - 18, 319)), fill=235), lambda: d.line((g - 14, 302, g + 14, 302, g - 6, 340), fill=235, width=8)][r.randrange(3)]()
            m.line((x + p - 62, 420, x + p - 30, 420, x + p - 30, 292), fill=255, width=11); m.ellipse((x + p - 48, 256, x + p - 12, 292), fill=255); a.rounded_rectangle((x + 74, 420, x + p - 100, 446), radius=9, fill=190); d.rounded_rectangle((x + 70, 516, x + p - 96, 566), radius=16, fill=205)
    elif shape == "gaming":
        for x, p in each(3):
            c = x + p // 2; m.ellipse((c - 400, 270, c + 400, 420), fill=255); m.rectangle((c - 400, 340, c + 400, 372), fill=255); m.polygon(((c - 90, 400), (c + 90, 400), (c + 140, 540), (c - 140, 540)), fill=255); a.arc((c - 370, 284, c + 370, 400), 0, 360, fill=210, width=6)
            for u in range(-3, 4): g = c + u * 98; [a.rounded_rectangle((g - 22, 316 - 11 * k, g + 22, 325 - 11 * k), radius=4, fill=240 if k % 2 else 170) or m.rounded_rectangle((g - 25, 313 - 11 * k, g + 25, 327 - 11 * k), radius=4, fill=255) for k in range(r.randrange(2, 9))]
            [m.rounded_rectangle((u - 36, 430, u + 36, 456), radius=12, fill=255) or m.rectangle((u - 7, 450, u + 7, 520), fill=255) for u in (c - 260, c + 260)]
        m.rectangle((0, 512, w, h), fill=255); d.line((0, 528, w, 528), fill=150, width=5)
    elif shape == "train":
        m.rounded_rectangle((-60, 130, w + 60, 580), radius=40, fill=255); m.rectangle((0, 560, w, h), fill=255); d.line((0, 176, w, 176), fill=200, width=7); a.rectangle((0, 452, w, 486), fill=210); d.line((0, 578, w, 578), fill=230, width=12)
        for x, p in each(6):
            for u in (x + 26, x + 116): d.rounded_rectangle((u, 212, u + 82, 556), radius=12, outline=215, width=7); d.rounded_rectangle((u + 14, 232, u + 68, 380), radius=9, fill=215)
            d.rounded_rectangle((x + 232, 232, x + p - 24, 392), radius=16, fill=215); a.rounded_rectangle((x + 226, 226, x + p - 18, 398), radius=18, outline=200, width=5); a.line((x + 262, 372, x + 330, 250), fill=110, width=13)
    elif shape == "mailboxes":
        m.rectangle((0, 110, w, h), fill=255); a.line((0, 126, w, 126), fill=200, width=6); n = 0
        for y in range(146, 590, 74):
            for x, p in each(18):
                n += 1; d.rounded_rectangle((x + 6, y, x + p - 6, y + 62), radius=6, outline=205, width=5); d.rectangle((x + 26, y + 16, x + p - 60, y + 23), fill=225); a.ellipse((x + p - 40, y + 32, x + p - 24, y + 48), fill=235)
                if r.random() < .16: a.polygon(((x + 24, y + 19), (x + p - 62, y + 19), (x + p - 70, y + 50), (x + 30, y + 44)), fill=235)
    elif shape == "parcels":
        m.rectangle((0, 440, w, h), fill=255); d.line((0, 456, w, 456), fill=170, width=6)
        for x, p in each(7):
            y = 448
            for k in range(r.randrange(2, 4)): wide, tall = r.randrange(170, 300) - 40 * k, r.randrange(72, 120); l = x + 30 + r.randrange(0, 40) + 14 * k; y -= tall; m.rectangle((l, y, l + wide, y + tall + 2), fill=255); d.rectangle((l + 3, y + 3, l + wide - 3, y + tall - 1), outline=205, width=5); a.rectangle((l + wide * .42, y + 4, l + wide * .56, y + tall - 3), fill=150); d.rectangle((l + 16, y + tall - 42, l + 62, y + tall - 16), outline=190, width=4)
    else: return False
    return True


def wall(kind, d, w, h):
    if kind == "drape":
        for i, x in enumerate(range(0, w, 46)): d.line([(x + 9 * math.sin(y / 210 + i * 1.7), y) for y in range(0, h + 40, 40)], fill=(150, 80, 115)[i % 3], width=(9, 4, 6)[i % 3])
    elif kind == "plaster":
        for y in (760, 776): d.line((0, y, w, y), fill=150, width=5)
        for x in range(200, w, 520): d.line((x, 0, x, 760), fill=60, width=3)
    elif kind == "tiles":
        for y in range(0, h, 58):
            d.line((0, y, w, y), fill=105, width=3)
            for x in range(58 * ((y // 58) % 2), w, 116): d.line((x, y, x, y + 58), fill=100, width=3)
        for y in (348, 406): d.line((0, y, w, y), fill=230, width=10)
    else: return False
    return True
