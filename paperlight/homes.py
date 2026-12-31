"""Places where ordinary life goes on, cut in the same layers as all the others."""
import math

PLACES = {
    "kitchen": ("wallpaper", (1.08, 1.02, .92), (("cupboards", (112, 144, 136), .3, .10, 0), ("counter", (178, 132, 86), -2.9, .32, 0), ("table-edge", (120, 78, 50), -6.8, 1.55, 0))),
    "bedroom": ("bedpaper", (1.02, .98, 1.0), (("curtained", (150, 118, 132), .4, .10, 0), ("dresser", (134, 92, 66), -3.0, .32, 0), ("table-edge", (104, 68, 58), -6.8, 1.55, 0))),
    "classroom": ("plaster", (1.05, 1.02, .94), (("blackboard", (56, 84, 74), .6, .10, 0), ("pupils", (170, 120, 74), -3.1, .32, 0), ("table-edge", (128, 86, 56), -6.8, 1.55, 0))),
    "park": ("sky", (1.06, 1.03, .92), (("round-trees", (120, 146, 104), -1.6, .10, 0), ("railings", (74, 98, 78), -3.2, .30, 0), ("grass", (92, 120, 64), -6.4, 1.55, 0))),
    "farm": ("sky", (1.08, 1.02, .88), (("fields", (188, 164, 92), -1.9, .10, 0), ("barns", (150, 62, 48), -2.6, .30, 0), ("grass", (140, 128, 62), -6.4, 1.55, 0))),
    "mountains": ("sky", (.98, 1.02, 1.05), (("peaks", (128, 150, 164), -.2, .10, 0), ("tree", (62, 90, 84), -3.5, .26, 0), ("hill", (72, 90, 72), -6.3, 1.55, 0))),
    "snowfield": ("dawn", (.94, 1.0, 1.08), (("peaks", (196, 208, 214), -.4, .10, 0), ("snowy-trees", (112, 138, 140), -3.2, .28, 0), ("dune", (226, 230, 228), -6.5, 1.55, 0))),
    "road": ("dawn", (1.04, 1.0, .92), (("hill", (156, 150, 116), -2.0, .10, 0), ("poles", (92, 80, 66), -2.6, .30, 0), ("dune", (112, 100, 72), -6.5, 1.55, 0))),
    "beach": ("sky", (1.08, 1.04, .94), (("wave", (92, 156, 164), -2.6, .10, .35), ("parasols", (210, 104, 72), -3.4, .32, 0), ("dune", (224, 192, 136), -6.5, 1.55, 0))),
    "lake": ("dawn", (1.0, 1.02, 1.0), (("tree", (96, 124, 110), -2.0, .10, 0), ("wave", (88, 136, 150), -4.0, .30, .25), ("grass", (74, 100, 74), -6.4, 1.55, 0))),
    "cafe": ("bedpaper", (1.10, 1.0, .88), (("shopfront", (96, 70, 58), .3, .10, 0), ("cafe-tables", (142, 82, 58), -3.0, .32, 0), ("table-edge", (92, 58, 42), -6.8, 1.55, 0))),
    "church": ("hall", (1.06, 1.0, .92), (("arches", (188, 174, 150), .6, .10, 0), ("pews", (120, 80, 54), -3.0, .32, 0), ("rail", (84, 54, 38), -6.7, 1.55, 0))),
    "attic": ("industrial", (1.06, .98, .84), (("rafters", (124, 92, 64), .8, .10, 0), ("clutter", (150, 112, 78), -2.9, .32, 0), ("table-edge", (96, 66, 46), -6.8, 1.55, 0))),
    "garden": ("sky", (1.07, 1.03, .92), (("round-trees", (134, 158, 110), -1.5, .10, 0), ("blooms", (92, 122, 70), -3.2, .30, .10), ("grass", (86, 112, 60), -6.4, 1.55, 0))),
    "theatre": ("drape", (1.08, .94, .88), (("swags", (154, 50, 46), 1.4, .10, 0), ("crowd", (62, 46, 56), -3.4, .32, .12), ("rail", (70, 40, 36), -6.7, 1.55, 0))),
    "space": ("night", (.86, .90, 1.10), (("craters", (150, 150, 158), -3.4, .10, 0), ("craters", (108, 110, 122), -4.8, .30, 0), ("craters", (74, 76, 90), -6.6, 1.55, 0))),
    "tower": ("dawn", (1.02, .98, .92), (("wave", (74, 122, 132), -3.0, .06, .3), ("lookout", (150, 142, 128), .5, .16, 0), ("ledge", (116, 100, 84), -3.1, .32, 0), ("table-edge", (84, 72, 62), -6.8, 1.55, 0))),
    "shop": ("wallpaper", (1.10, 1.02, .90), (("shelves", (138, 92, 60), .4, .10, 0), ("counter", (104, 132, 122), -2.9, .32, 0), ("table-edge", (104, 68, 46), -6.8, 1.55, 0))),
    "deck": ("dawn", (1.02, 1.0, .96), (("wave", (96, 140, 146), -2.0, .10, .35), ("wave", (54, 100, 112), -3.4, .22, -.45), ("shiprail", (150, 104, 68), -3.0, .32, 0), ("table-edge", (104, 72, 50), -6.8, 1.55, 0))),
    "undersea": ("deep", (.86, 1.04, 1.08), (("weeds", (54, 110, 108), -1.6, .10, .20), ("corals", (170, 96, 84), -3.4, .30, .12), ("dune", (120, 126, 98), -6.5, 1.55, 0))),
}
WALLS = {"bedpaper": (206, 184, 176), "deep": (58, 118, 132)}
SHAPES = ("cupboards", "counter", "curtained", "dresser", "blackboard", "pupils", "round-trees", "railings", "fields", "barns", "peaks", "snowy-trees", "poles", "parasols", "shopfront", "cafe-tables", "arches", "pews", "rafters", "clutter", "blooms", "swags", "craters", "weeds", "corals", "lookout", "ledge", "shelves", "shiprail")
# what is underfoot, and its colours
FLOORS = {"boards": (164, 118, 78), "tiles": (206, 200, 182), "grass": (124, 142, 84), "sand": (222, 194, 142), "snow": (228, 232, 230), "asphalt": (98, 96, 98), "water": (78, 128, 138), "earth": (150, 118, 84), "stone": (158, 152, 142), "carpet": (134, 60, 54), "blue-carpet": (62, 82, 104), "slate": (84, 92, 100), "lino": (150, 172, 158), "parquet": (168, 116, 72), "checker": (212, 200, 174), "concrete": (136, 136, 130), "moon": (146, 146, 152), "cloud": (206, 218, 218)}
UNDER = {"tower": "stone", "shop": "tiles", "deck": "boards", "trading-floor": "blue-carpet", "newsroom": "blue-carpet", "server-room": "slate", "mining-hall": "slate", "vault": "concrete", "evidence-room": "lino", "mailroom": "concrete", "interview-room": "concrete", "kitchen": "checker", "home": "boards", "bedroom": "boards", "classroom": "boards", "attic": "boards", "cafe": "boards", "office": "carpet", "theatre": "parquet", "stage": "boards", "church": "stone", "courtroom": "parquet", "hospital": "lino", "lab": "lino", "bank": "stone", "prison": "stone", "subway": "slate", "airport": "tiles", "park": "grass", "garden": "grass", "farm": "grass", "hills": "grass", "forest": "earth", "village": "earth", "market": "stone",
         "mountains": "grass", "snowfield": "snow", "road": "asphalt", "street": "asphalt", "city": "asphalt", "city-night": "asphalt", "beach": "sand", "island": "sand", "desert": "sand", "sea": "water", "lake": "grass", "harbor": "boards", "marina": "boards", "warehouse": "stone", "space": "moon", "undersea": "sand", "sky": "cloud", "night": "earth", "casino": "carpet", "parliament": "carpet", "boardroom": "carpet", "penthouse": "carpet"}


def draw(shape, m, d, a, r, w, h):
    """m cuts the paper, d prints it dark, a picks things out in a pale ink. Everything repeats across the width."""
    def each(n): return [(i * w // n, w // n) for i in range(n)]
    def blob(c, y, q, n=9):
        for i in range(n): u = i * math.tau / n; m.ellipse((c + q * .62 * math.cos(u) - q * .5, y + q * .55 * math.sin(u) - q * .5, c + q * .62 * math.cos(u) + q * .5, y + q * .55 * math.sin(u) + q * .5), fill=255)
        m.ellipse((c - q * .7, y - q * .7, c + q * .7, y + q * .7), fill=255)
    if shape == "cupboards":
        m.rectangle((0, 600, w, h), fill=255)
        for i, (x, p) in enumerate(each(9)):
            if i % 3 == 1:   # a window over the sink
                m.rectangle((x + 10, 90, x + p - 10, 400), fill=255); a.rectangle((x + 30, 112, x + p - 30, 380), fill=225); d.line((x + p // 2, 112, x + p // 2, 380), fill=230, width=9); d.line((x + 30, 246, x + p - 30, 246), fill=230, width=9)
            else: m.rectangle((x, 70, x + p, 390), fill=255); d.rectangle((x + 16, 90, x + p - 16, 370), outline=200, width=6); d.ellipse((x + p - 46, 300, x + p - 32, 314), fill=220)
        for i in range(24): u = i * w / 24; m.rectangle((u + 30, 540, u + 34 + r.randrange(20, 50), 610), fill=255)
        d.line((0, 606, w, 606), fill=200, width=8)
    elif shape == "counter":
        m.rectangle((0, 330, w, h), fill=255); a.line((0, 344, w, 344), fill=225, width=14)
        for i, (x, p) in enumerate(each(8)):
            d.rectangle((x + 12, 380, x + p - 12, 620), outline=190, width=6); c = x + p // 2
            if i % 4 == 0: m.rounded_rectangle((c - 60, 240, c + 60, 334), 16, fill=255); m.rectangle((c + 50, 262, c + 128, 280), fill=255); d.line((c - 60, 262, c + 60, 262), fill=180, width=5)
            elif i % 4 == 1: [m.rounded_rectangle((c - 70 + 48 * k, 276 - 16 * k, c - 30 + 48 * k, 334), 9, fill=255) for k in range(3)]; [a.rectangle((c - 66 + 48 * k, 300, c - 34 + 48 * k, 318), fill=200) for k in range(3)]
            elif i % 4 == 2: m.polygon(((c - 60, 334), (c - 80, 280), (c + 80, 280), (c + 60, 334)), fill=255); [m.ellipse((c - 66 + 34 * k, 246, c - 26 + 34 * k, 290), fill=255) for k in range(4)]
            else: m.rectangle((c - 6, 220, c + 6, 334), fill=255); m.arc((c - 6, 196, c + 64, 262), 180, 350, fill=255, width=12)
    elif shape == "curtained":
        m.rectangle((0, 620, w, h), fill=255); m.rectangle((0, 60, w, 78), fill=255)
        for x, p in each(4):
            m.rectangle((x + 70, 70, x + p - 150, 470), fill=255); a.rectangle((x + 150, 100, x + p - 230, 440), fill=215); c = (x + 70 + x + p - 150) // 2; d.line((c, 100, c, 440), fill=220, width=9); d.line((x + 150, 270, x + p - 230, 270), fill=220, width=9)
            for q in (x + 70, x + p - 230): [d.line((q + u, 90, q + u + r.randrange(-6, 7), 460), fill=170, width=5) for u in (16, 36, 56)]
            m.rectangle((x + p - 110, 170, x + p - 20, 290), fill=255); a.rectangle((x + p - 98, 182, x + p - 32, 278), fill=170)
    elif shape == "dresser":
        m.rectangle((0, 440, w, h), fill=255); d.line((0, 456, w, 456), fill=150, width=5)
        for x, p in each(4):
            m.rectangle((x + 30, 270, x + 270, 460), fill=255); [d.rectangle((x + 44, y, x + 256, y + 50), outline=200, width=6) for y in (290, 350, 410)]; m.rectangle((x + 140, 190, x + 150, 280), fill=255); m.polygon(((x + 110, 200), (x + 180, 200), (x + 206, 130), (x + 84, 130)), fill=255); a.polygon(((x + 116, 194), (x + 174, 194), (x + 194, 140), (x + 96, 140)), fill=230)
            m.rounded_rectangle((x + 330, 240, x + p - 20, 450), 22, fill=255); m.rounded_rectangle((x + 330, 170, x + 366, 450), 12, fill=255); a.rounded_rectangle((x + 376, 262, x + 500, 330), 24, fill=190); d.line((x + 376, 346, x + p - 30, 346), fill=170, width=6)
    elif shape == "blackboard":
        m.rectangle((0, 640, w, h), fill=255)
        for i, (x, p) in enumerate(each(3)):
            m.rectangle((x + 60, 110, x + p - 160, 500), fill=255); a.rectangle((x + 68, 118, x + p - 168, 492), outline=200, width=9); [a.line((x + 120, y, x + 120 + r.randrange(200, 420), y + r.randrange(-5, 6)), fill=190, width=7) for y in (180, 240, 300, 360)]; a.ellipse((x + p - 330, 330, x + p - 230, 430), outline=200, width=6)
            m.ellipse((x + p - 122, 120, x + p - 22, 220), fill=255); a.ellipse((x + p - 112, 130, x + p - 32, 210), fill=230); m.rectangle((x + p - 130, 280, x + p - 14, 440), fill=255); a.rectangle((x + p - 118, 292, x + p - 26, 428), fill=140)
    elif shape == "pupils":
        m.rectangle((0, 420, w, h), fill=255)
        for x, p in each(7): m.polygon(((x + 24, 300), (x + p - 60, 300), (x + p - 40, 336), (x + 6, 336)), fill=255); m.rectangle((x + 30, 330, x + 42, 430), fill=255); m.rectangle((x + p - 84, 330, x + p - 72, 430), fill=255); m.rounded_rectangle((x + p - 58, 230, x + p - 40, 430), 6, fill=255); m.rectangle((x + p - 130, 356, x + p - 44, 372), fill=255); m.rectangle((x + 80, 276, x + 150, 302), fill=255); a.rectangle((x + 86, 282, x + 144, 296), fill=200)
    elif shape == "round-trees":
        m.rectangle((0, 470, w, h), fill=255)
        for x, p in each(8): c = x + p // 2 + r.randrange(-40, 40); q = r.randrange(76, 116); y = r.randrange(190, 260); m.polygon(((c - 14, 500), (c - 8, y), (c + 8, y), (c + 16, 500)), fill=255); blob(c, y, q); [d.arc((c - k, y - k, c + k, y + k), 200, 320, fill=130, width=4) for k in (int(q * .4), int(q * .7), q)]
    elif shape == "railings":
        m.rectangle((0, 500, w, h), fill=255); m.rectangle((0, 330, w, 342), fill=255); m.rectangle((0, 460, w, 472), fill=255); [m.polygon(((x, 510), (x, 304), (x + 6, 288), (x + 12, 304), (x + 12, 510)), fill=255) for x in range(0, w - 10, 36)]
    elif shape == "fields":
        m.rectangle((0, 260, w, h), fill=255)
        for x, p in each(4): m.pieslice((x - 60, 170, x + p + 60, 460), 180, 360, fill=255); [d.line((x + p // 2, 190, x + p // 2 + u, 640), fill=130, width=5) for u in range(-420, 430, 70)]
    elif shape == "barns":
        m.rectangle((0, 520, w, h), fill=255)
        for i, (x, p) in enumerate(each(4)):
            c = x + 220; m.polygon(((c - 130, 530), (c - 130, 300), (c - 100, 220), (c, 160), (c + 100, 220), (c + 130, 300), (c + 130, 530)), fill=255); a.rectangle((c - 50, 380, c + 50, 530), outline=225, width=9); a.line((c - 50, 380, c + 50, 530), fill=225, width=8); a.line((c + 50, 380, c - 50, 530), fill=225, width=8); a.rectangle((c - 26, 250, c + 26, 300), fill=225)
            [m.rectangle((x + 380 + 62 * k, 420, x + 394 + 62 * k, 530), fill=255) for k in range(5)]; [m.rectangle((x + 370, y, x + p, y + 12), fill=255) for y in (440, 484)]
    elif shape == "peaks":
        m.rectangle((0, 560, w, h), fill=255)
        for i, (x, p) in enumerate(each(6)):
            c = x + p // 2 + r.randrange(-50, 50); y = r.randrange(60, 230); m.polygon(((c - 340, 600), (c - 130, y + 170), (c, y), (c + 110, y + 150), (c + 340, 600)), fill=255); a.polygon(((c, y), (c + 74, y + 100), (c + 40, y + 88), (c + 14, y + 124), (c - 22, y + 84), (c - 60, y + 110), (c - 86, y + 112)), fill=245); [d.line((c + 10 + 26 * k, y + 130 + 40 * k, c - 10 + 60 * k, y + 330 + 30 * k), fill=110, width=5) for k in range(4)]
    elif shape == "snowy-trees":
        m.rectangle((0, 540, w, h), fill=255)
        for i in range(16):
            c = i * w / 16 + r.randrange(20, 120); t = r.randrange(190, 330); y = 550 - t
            for k in range(3): e = (46 + 26 * k) * t / 260; v = y + k * t * .26; m.polygon(((c, v), (c + e, v + t * .42), (c - e, v + t * .42)), fill=255); a.polygon(((c, v), (c + e * .5, v + t * .20), (c + e * .1, v + t * .15), (c - e * .45, v + t * .2)), fill=250)
    elif shape == "poles":
        m.rectangle((0, 560, w, h), fill=255)
        for x, p in each(4):
            c = x + p // 2; m.rectangle((c - 8, 110, c + 8, 570), fill=255); m.rectangle((c - 80, 150, c + 80, 162), fill=255); m.rectangle((c - 60, 200, c + 60, 210), fill=255)
            for v, y in ((-70, 150), (70, 150), (-50, 200)): [m.line((c + v + p * k / 14, y + 60 * (1 - (k / 7 - 1) ** 2), c + v + p * (k + 1) / 14, y + 60 * (1 - ((k + 1) / 7 - 1) ** 2)), fill=255, width=5) for k in range(14)]
    elif shape == "parasols":
        m.rectangle((0, 560, w, h), fill=255)
        for i, (x, p) in enumerate(each(5)):
            c = x + p // 2; m.rectangle((c - 6, 260, c + 6, 570), fill=255); m.pieslice((c - 150, 170, c + 150, 430), 180, 360, fill=255); [a.pieslice((c - 150, 170, c + 150, 430), 180 + 36 * k, 198 + 36 * k, fill=235) for k in range(5)]; m.polygon(((c + 90, 520), (c + 200, 430), (c + 212, 442), (c + 130, 530), (c + 210, 560), (c + 80, 566)), fill=255)
    elif shape == "shopfront":
        m.rectangle((0, 560, w, h), fill=255); m.rectangle((0, 60, w, 110), fill=255)
        for i, (x, p) in enumerate(each(6)):
            m.rectangle((x, 100, x + 26, 580), fill=255); m.rectangle((x + 26, 380, x + p, 400), fill=255); m.rectangle((x + 26, 250, x + p, 266), fill=255)
            for y in (250, 380): [m.rounded_rectangle((x + 46 + 60 * k, y - r.randrange(44, 92), x + 84 + 60 * k, y + 4), 8, fill=255) for k in range(6)]
            c = x + p // 2; m.rectangle((c - 3, 100, c + 3, 150), fill=255); m.polygon(((c - 20, 150), (c + 20, 150), (c + 46, 196), (c - 46, 196)), fill=255); a.ellipse((c - 24, 184, c + 24, 212), fill=250)
    elif shape == "cafe-tables":
        m.rectangle((0, 500, w, h), fill=255)
        for x, p in each(5): c = x + p // 2; m.ellipse((c - 120, 300, c + 120, 334), fill=255); m.rectangle((c - 9, 320, c + 9, 510), fill=255); m.rounded_rectangle((c - 30, 264, c + 14, 306), 8, fill=255); m.arc((c + 4, 268, c + 34, 296), 270, 90, fill=255, width=8); [m.rounded_rectangle((c + s * 190 - 8, 230, c + s * 190 + 8, 510), 6, fill=255) or m.rectangle((min(c + s * 190, c + s * 120), 400, max(c + s * 190, c + s * 120), 414), fill=255) for s in (-1, 1)]
    elif shape == "lookout":   # a round room high up: thick stone, and a tall window in every bay
        m.rectangle((0, 10, w, h), fill=255)
        for y in range(40, 640, 62): d.line((0, y, w, y), fill=70, width=4); [d.line((q, y, q, y + 62), fill=70, width=4) for q in range((y // 62 % 2) * 60, w, 120)]
        for x, p in each(5):
            c = x + p // 2; d.rectangle((c - 122, 196, c + 122, 520), fill=120); d.pieslice((c - 122, 74, c + 122, 318), 180, 360, fill=120); m.rectangle((c - 98, 196, c + 98, 500), fill=0); m.pieslice((c - 98, 98, c + 98, 294), 180, 360, fill=0)
            m.rectangle((c - 6, 96, c + 6, 502), fill=255); m.rectangle((c - 100, 296, c + 100, 308), fill=255); d.line((0, 640, w, 640), fill=120, width=6)
    elif shape == "ledge":
        m.rectangle((0, 520, w, h), fill=255); a.line((0, 534, w, 534), fill=170, width=8)
        for i, (x, p) in enumerate(each(5)):
            c = x + p // 2
            if i % 2: m.ellipse((c - 70, 440, c + 70, 540), fill=255); [d.ellipse((c - 70 + 16 * k, 452 + 9 * k, c + 70 - 16 * k, 532 - 9 * k), outline=170, width=6) for k in range(3)]   # a coil of rope
            else: m.rectangle((c - 56, 400, c + 56, 530), fill=255); d.rectangle((c - 44, 412, c + 44, 520), outline=170, width=6); m.rounded_rectangle((c - 22, 330, c + 22, 402), 8, fill=255); a.rectangle((c - 13, 344, c + 13, 392), fill=235)
    elif shape == "shelves":
        m.rectangle((0, 580, w, h), fill=255); m.rectangle((0, 50, w, 84), fill=255)
        for i, (x, p) in enumerate(each(6)):
            m.rectangle((x, 70, x + 24, 600), fill=255)
            for n, y in enumerate((230, 390, 550)):
                m.rectangle((x + 24, y, x + p, y + 18), fill=255); k = (i + n) % 3; at = [x + 58 + (p - 80) * q / 5 for q in range(5)]
                for q in at:
                    if k == 0: m.ellipse((q - 34, y - 48, q + 34, y + 12), fill=255); [d.line((q - 14 + 14 * z, y - 40, q - 20 + 14 * z, y - 18), fill=190, width=5) for z in range(3)]   # loaves
                    elif k == 1: s = r.randrange(56, 96); m.rounded_rectangle((q - 22, y - s, q + 22, y + 4), 8, fill=255); a.rectangle((q - 17, y - s * .62, q + 17, y - s * .25), fill=215)   # jars
                    else: s = r.randrange(40, 80); m.rectangle((q - 30, y - s, q + 30, y + 4), fill=255); d.line((q, y - s, q, y), fill=170, width=5); d.line((q - 30, y - s / 2, q + 30, y - s / 2), fill=170, width=5)   # parcels
    elif shape == "shiprail":
        m.rectangle((0, 560, w, h), fill=255); m.rounded_rectangle((0, 300, w, 334), 6, fill=255); d.line((0, 332, w, 332), fill=170, width=5); m.rectangle((0, 440, w, 452), fill=255)
        for x in range(0, w - 20, 90): m.rounded_rectangle((x + 34, 320, x + 58, 575), 10, fill=255)
        for i, (x, p) in enumerate(each(3)):
            c = x + p // 2; m.rectangle((c - 15, 0, c + 15, 580), fill=255); [m.line((c, 20, c + q, 310), fill=255, width=6) for q in (-190, 190)]; [m.line((c - u * .62, u + 10, c + u * .62, u + 10), fill=255, width=4) for u in (90, 160, 230)]
    elif shape == "arches":
        m.rectangle((0, 20, w, h), fill=255)
        for x, p in each(6): c = x + p // 2; a.rectangle((c - 78, 220, c + 78, 560), fill=205); a.pieslice((c - 78, 130, c + 78, 320), 180, 360, fill=205); d.line((c, 140, c, 560), fill=220, width=7); [d.line((c - 78, y, c + 78, y), fill=210, width=6) for y in (240, 330, 420, 500)]; d.ellipse((c - 34, 176, c + 34, 244), outline=220, width=7); m.rectangle((x - 20, 20, x + 20, h), fill=255); d.line((x + 24, 40, x + 24, 640), fill=150, width=6)
    elif shape == "pews":
        m.rectangle((0, 480, w, h), fill=255)
        for x, p in each(4): m.rounded_rectangle((x + 20, 300, x + p - 40, 350), 10, fill=255); a.line((x + 40, 316, x + p - 60, 316), fill=190, width=5); m.rectangle((x + 40, 400, x + p - 60, 420), fill=255); [m.rounded_rectangle((q, 270, q + 30, 500), 10, fill=255) for q in (x + 16, x + p - 66)]; d.rectangle((x + 50, 352, x + p - 70, 398), fill=130)
    elif shape == "rafters":
        m.rectangle((0, 40, w, 84), fill=255); m.rectangle((0, 620, w, h), fill=255)
        for x, p in each(4): c = x + p // 2; m.line((x, 640, c, 40), fill=255, width=36); m.line((c, 40, x + p, 640), fill=255, width=36); m.rectangle((x + p * .2, 380, x + p * .8, 408), fill=255); m.ellipse((c - 74, 170, c + 74, 318), fill=255); a.ellipse((c - 58, 186, c + 58, 302), fill=235); d.line((c, 186, c, 302), fill=230, width=8); d.line((c - 58, 244, c + 58, 244), fill=230, width=8)
    elif shape == "clutter":
        m.rectangle((0, 520, w, h), fill=255)
        for i, (x, p) in enumerate(each(8)):
            k = i % 4
            if k == 0: m.rectangle((x + 20, 360, x + 260, 530), fill=255); m.rectangle((x + 70, 260, x + 220, 364), fill=255); d.rectangle((x + 34, 376, x + 246, 516), outline=190, width=5); d.line((x + 20, 410, x + 260, 410), fill=170, width=5)
            elif k == 1: m.polygon(((x + 60, 530), (x + 90, 210), (x + 230, 210), (x + 260, 530)), fill=255); a.polygon(((x + 88, 500), (x + 108, 236), (x + 212, 236), (x + 232, 500)), fill=150)
            elif k == 2: m.rounded_rectangle((x + 30, 400, x + 270, 530), 14, fill=255); m.pieslice((x + 30, 330, x + 270, 470), 180, 360, fill=255); a.rectangle((x + 136, 390, x + 164, 440), fill=220); d.line((x + 30, 402, x + 270, 402), fill=190, width=6)
            else: m.rectangle((x + 140, 200, x + 152, 530), fill=255); m.ellipse((x + 104, 150, x + 188, 240), fill=255); m.rounded_rectangle((x + 90, 240, x + 202, 440), 34, fill=255); m.rectangle((x + 100, 520, x + 192, 536), fill=255)
    elif shape == "blooms":
        m.rectangle((0, 520, w, h), fill=255)
        for i in range(34):
            c = i * w / 34 + r.randrange(0, 50); y = r.randrange(250, 440); m.rectangle((c - 4, y, c + 4, 540), fill=255); q = r.randrange(22, 38); [m.ellipse((c + q * .8 * math.cos(k) - q * .55, y + q * .8 * math.sin(k) - q * .55, c + q * .8 * math.cos(k) + q * .55, y + q * .8 * math.sin(k) + q * .55), fill=255) for k in (0, 1.26, 2.51, 3.77, 5.03)]; a.ellipse((c - q * .9, y - q * .9, c + q * .9, y + q * .9), fill=205); d.ellipse((c - q * .3, y - q * .3, c + q * .3, y + q * .3), fill=220)
            m.ellipse((c + 2, 470, c + 50, 492), fill=255)
    elif shape == "swags":
        for x, p in each(5): m.pieslice((x - 20, -160, x + p + 20, 250), 0, 180, fill=255); [d.arc((x - 20 + k, -160 + k, x + p + 20 - k, 250 - k), 10, 170, fill=170, width=6) for k in (30, 64, 100)]; a.arc((x - 14, -154, x + p + 14, 244), 8, 172, fill=235, width=10)
        for x, p in each(2): m.polygon(((x, 0), (x + 190, 0), (x + 130, 420), (x + 180, h), (x, h)), fill=255); m.polygon(((x + p, 0), (x + p - 190, 0), (x + p - 130, 420), (x + p - 180, h), (x + p, h)), fill=255); [d.line((q, 40, q + 6, h), fill=160, width=6) for q in (*range(x + 24, x + 130, 34), *range(x + p - 120, x + p - 10, 34))]
        m.rectangle((0, 700, w, h), fill=255)
    elif shape == "craters":
        top = lambda x: 210 + 34 * math.sin(x * math.tau * 3 / w) + 20 * math.sin(x * math.tau * 7 / w + 1); m.polygon([(0, h), *((x, top(x)) for x in range(0, w + 1, 30)), (w, h)], fill=255)
        for i in range(17): c, y, q = r.randrange(120, w - 120), r.randrange(320, 640), r.randrange(34, 100); d.ellipse((c - q, y - q * .34, c + q, y + q * .34), fill=150); a.arc((c - q, y - q * .34, c + q, y + q * .34), 10, 170, fill=200, width=6)
    elif shape == "weeds":
        m.rectangle((0, 640, w, h), fill=255)
        for i in range(26): c = i * w / 26 + 50; t = r.randrange(260, 560); f = r.random() * 6; pts = [(c + 22 * math.sin(k * .7 + f), 660 - t * k / 12) for k in range(13)]; m.line(pts, fill=255, width=24, joint="curve"); [m.ellipse((x + s * 26 - 26, y - 9, x + s * 26 + 26, y + 9), fill=255) for k, (x, y) in enumerate(pts[1:-1]) for s in ((-1) ** k,)]
    elif shape == "corals":
        m.rectangle((0, 560, w, h), fill=255)
        for i, (x, p) in enumerate(each(9)):
            c = x + p // 2
            if i % 2: [m.line([(c, 580), (c + v * .5, 460), (c + v, 330 + abs(v) * .5)], fill=255, width=26, joint="curve") or m.ellipse((c + v - 18, 312 + abs(v) * .5, c + v + 18, 348 + abs(v) * .5), fill=255) for v in (-90, -44, 0, 48, 94)]
            else: m.pieslice((c - 120, 400, c + 120, 700), 180, 360, fill=255); [d.arc((c - k, 420, c + k, 690), 180, 360, fill=170, width=6) for k in (30, 60, 90)]
