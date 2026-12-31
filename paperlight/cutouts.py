"""A box of cut paper: jointed people and animals, and the things of everyday life. Everything is drawn here from a few shapes, each one its own piece of paper laid on the last, so nothing is bought and nobody real is shown."""
import functools
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

import folded
import stock

INKS = {**stock.TINTS, "white": (240, 234, 220), "black": (44, 42, 44), "grey": (142, 140, 132), "leaf": (104, 128, 74), "pine": (52, 84, 66), "brown": (104, 70, 46), "wood": (156, 108, 66), "gold": (210, 160, 62), "red": (172, 54, 44), "orange": (208, 122, 60),
        "blue": (70, 110, 140), "pale": (190, 208, 206), "lit": (252, 214, 122), "sand": (214, 184, 132), "lilac": (134, 112, 146), "sea": (62, 122, 128)}
SKINS = ((116, 76, 54), (150, 102, 72), (190, 140, 104), (222, 178, 142), (94, 62, 46), (206, 158, 120))
HAIRS = ("black", "brown", (74, 50, 36), (150, 92, 48), (44, 36, 34))
S = 5.0   # pixels to one unit of a drawing


def ink(c): return INKS[c] if isinstance(c, str) else c


def smooth(pts, n=3):
    """Corners cut off again and again until the outline is round."""
    p = np.array(pts, float)
    for _ in range(n): q = np.roll(p, -1, 0); p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p


def mask(shape, w, h, k):
    kind, _, c, *more = shape; im = Image.new("L", (int(w * k), int(h * k))); d = ImageDraw.Draw(im); at = lambda p: [(float(x) * k, float(y) * k) for x, y in p]
    if kind == "p": d.polygon(at(c), fill=255)
    elif kind == "s": d.polygon(at(smooth(c)), fill=255)
    elif kind == "e": x, y, rx, ry = c; d.ellipse(((x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k), fill=255)
    elif kind == "r": x0, y0, x1, y1 = c; d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), (more[0] if more else 1) * k, fill=255)
    elif kind == "l":
        q, wide = at(c), more[0] * k; d.line(q, fill=255, width=max(int(wide), 1), joint="curve"); [d.ellipse((x - wide / 2, y - wide / 2, x + wide / 2, y + wide / 2), fill=255) for x, y in (q[0], q[-1])]
    return np.asarray(im, "f4") / 255


def cut(size, shapes, seed=0, k=S, edge=True):
    """Shapes laid one on another: (kind, colour, where, ...). p polygon, s rounded polygon, e ellipse, r rectangle, l line. An "i" before the kind prints it in ink instead of cutting it out."""
    w, h = size; H, W = int(h * k), int(w * k); rgb = np.zeros((H, W, 3), "f4"); a = np.zeros((H, W), "f4")
    for n, q in enumerate(shapes):
        printed = q[0][0] == "i"; m = mask((q[0][1:], *q[1:]) if printed else q, w, h, k); c = np.array(ink(q[1]), "f4") / 255
        if printed: m = (cv2.GaussianBlur(m, (0, 0), .7) * .9)[..., None]; rgb = rgb * (1 - m) + c * m; continue
        ys, xs = np.where(m > .02)
        if not len(xs): continue
        x0, x1, y0, y1 = max(xs.min() - 12, 0), min(xs.max() + 13, W), max(ys.min() - 12, 0), min(ys.max() + 13, H); box = np.s_[y0:y1, x0:x1]; m = m[box]; near = cv2.GaussianBlur(np.roll(m, 3, 0), (0, 0), 4.0)   # its shadow on what is under it
        face = stock.paper(x1 - x0, y1 - y0, tuple(int(v) for v in np.array(c) * 255), seed + n * 7, .45); inner = cv2.GaussianBlur(m, (0, 0), 1.6); rim = np.clip((.93 - inner) * 2.4, 0, 1)[..., None] * (.42 if edge else 0); face = face * (1 - rim) + np.array([.97, .94, .87], "f4") * rim   # the pale core shows where the scissors went
        rgb[box] = rgb[box] * (1 - .42 * np.clip(near - m, 0, 1)[..., None]); rgb[box] = rgb[box] * (1 - m[..., None]) + face * m[..., None]; a[box] = np.maximum(a[box], m)
    return stock.pack(np.clip(rgb, 0, 1), a)


# --- people

BUILD = {   # height on the stage, then in parts of the height: head, trunk, thigh, shin, upper arm, forearm, breadth
    "man": (3.05, .100, .30, .235, .225, .160, .150, .185), "woman": (2.85, .100, .285, .24, .225, .150, .145, .165), "boy": (2.05, .150, .265, .19, .18, .135, .125, .18), "girl": (2.0, .150, .26, .19, .18, .135, .125, .17),
    "old man": (2.85, .104, .30, .225, .215, .155, .150, .19), "old woman": (2.55, .110, .295, .215, .205, .150, .145, .19), "baby": (1.1, .21, .28, .13, .12, .11, .10, .24)}
PEOPLE = tuple(BUILD); FACES = ("calm", "happy", "sad", "wonder", "shut"); PARTS = ("trunk", "arm", "fore", "thigh", "shin")
WEARS = {"chef": "white", "doctor": "white", "police": "navy", "soldier": "sage", "farmer": "wood", "sailor": "navy", "worker": "mustard", "king": "oxblood", "queen": "oxblood", "nurse": "pale", "wizard": "navy", "priest": "black", "pilot": "navy", "hood": "charcoal", "scarf": None, "cap": None, "hat": None, "suit": "charcoal", "bride": "white", "explorer": "sand", "astronaut": "white", "teacher": "teal"}
DRESS = ("woman", "girl", "old woman")


def dressed(a):
    """What somebody has on: it follows from who they are, so they wear the same in every scene."""
    s = int(a.get("seed", 0)); base = a["look"]; w = a.get("wears"); tops = ("teal", "oxblood", "mustard", "navy", "rose", "sage", "blue", "orange", "lilac"); top = WEARS.get(w) or tops[s % 9]
    return {"skin": SKINS[(s // 9) % 6], "hair": "white" if base.startswith("old") else HAIRS[(s // 54) % 5], "top": top, "low": ("charcoal", "navy", "brown", "kraft")[(s // 5) % 4] if w not in ("doctor", "chef", "sailor") else "white", "shoe": ("black", "brown", "oxblood")[(s // 7) % 3], "long": (s // 11) % 3, "wears": w}


def head(a, face):
    """In profile, looking right. 100 units is the head from chin to crown."""
    q = dressed(a); skin, hair, base = q["skin"], q["hair"], a["look"]; dark = tuple(int(c * .5) for c in skin); W, H = 170, 190; x, y = 85, 105; m = []; girl = base in DRESS; back = {0: 158, 1: 128, 2: 174}[q["long"]]
    if girl and q["wears"] not in ("chef", "astronaut", "hood"): m.append(("s", hair, [(40, 62), (88, 48), (96, 90), (72, 120), (64, back), (30, back - 4), (28, 100)]))
    m += [("s", skin, [(66, 126), (100, 126), (98, 188), (62, 188)]), ("s", skin, [(44, 66), (88, 48), (122, 62), (129, 92), (142, 108), (129, 116), (126, 134), (106, 148), (74, 142), (48, 118)]), ("e", tuple(int(c * .93) for c in skin), (70, 106, 8, 11))]
    if base == "baby": m.append(("s", hair, [(66, 58), (90, 46), (100, 58), (84, 62)]))
    elif girl: m.append(("s", hair, [(40, 100), (36, 66), (66, 38), (104, 40), (126, 66), (100, 72), (82, 88), (74, 104), (60, 116)])); m += [("e", hair, (34, 58, 18, 18))] if q["long"] == 1 else []
    elif base == "old man": m += [("s", hair, [(40, 112), (38, 78), (56, 66), (68, 84), (62, 116)]), ("s", hair, [(100, 120), (134, 118), (122, 156), (90, 156), (80, 132)])]
    else: m.append(("s", hair, [(42, 108), (38, 66), (62, 40), (102, 38), (128, 58), (120, 72), (88, 72), (72, 82), (66, 104)]))
    if base == "man" and q["long"] == 2: m.append(("s", hair, [(70, 116), (92, 126), (130, 122), (122, 154), (92, 156), (66, 138)]))
    e = (112, 94)
    if face == "shut": m.append(("il", dark, [(104, 95), (112, 99), (119, 95)], 3.2))
    else:
        r = 5.6 if face == "wonder" else 4.4; m += [("ie", (250, 246, 236), (*e, r + 3.4, r + 3.0)), ("ie", (30, 24, 24), (e[0] + 2, e[1], r, r))]; m.append(("il", dark, {"sad": [(102, 87), (120, 79)], "wonder": [(103, 77), (112, 73), (121, 77)], "happy": [(103, 82), (112, 78), (121, 82)]}.get(face, [(103, 82), (121, 81)]), 3.4))
    if face == "sad": m.append(("il", dark, [(112, 133), (120, 129), (127, 131)], 3.2))
    elif face == "happy": m.append(("ip", (120, 40, 40), [(108, 124), (128, 121), (118, 134)]))
    elif face == "wonder": m.append(("ie", (110, 40, 40), (121, 128, 4.5, 6.5)))
    else: m.append(("il", dark, [(112, 129), (126, 127)], 3.2))
    if base.startswith("old"): m.append(("il", dark, [(100, 104), (107, 110)], 1.8))
    w = q["wears"]
    if w == "chef": m += [("s", "white", [(42, 60), (24, 22), (60, 4), (104, 4), (138, 26), (122, 60)]), ("r", "white", (40, 48, 124, 70), 3)]
    elif w in ("police", "pilot", "sailor"): m += [("s", "navy" if w != "sailor" else "white", [(34, 58), (40, 26), (110, 22), (134, 44), (124, 62)]), ("p", "black", [(98, 58), (124, 56), (150, 68), (106, 70)]), ("e", "gold", (112, 46, 7, 7))]
    elif w == "soldier": m.append(("s", "sage", [(32, 78), (38, 36), (82, 22), (124, 38), (136, 76), (120, 70)]))
    elif w in ("farmer", "hat", "explorer"): c = {"farmer": "sand", "hat": "charcoal", "explorer": "kraft"}[w]; m += [("s", c, [(48, 58), (54, 16), (90, 22), (114, 14), (120, 58)]), ("s", c, [(8, 66), (40, 54), (126, 52), (162, 62), (126, 72), (40, 74)]), ("p", "oxblood", [(49, 48), (119, 48), (120, 58), (48, 60)])]
    elif w == "worker": m += [("s", "gold", [(34, 66), (42, 28), (88, 16), (124, 34), (130, 64)]), ("r", "gold", (32, 58, 148, 68), 3)]
    elif w in ("king", "queen"): m.append(("p", "gold", [(44, 62), (38, 18), (60, 42), (80, 10), (100, 42), (124, 18), (122, 62)]))
    elif w == "nurse": m += [("s", "white", [(48, 52), (56, 26), (104, 26), (112, 50)]), ("ip", "red", [(76, 32), (84, 32), (84, 46), (76, 46)]), ("ip", "red", [(72, 36), (88, 36), (88, 42), (72, 42)])]
    elif w == "wizard": m += [("p", "navy", [(36, 62), (58, 2), (124, 62)]), ("e", "gold", (70, 40, 5, 5))]
    elif w == "hood": m.append(("s", "charcoal", [(28, 180), (24, 80), (52, 34), (100, 28), (128, 56), (102, 62), (92, 92), (96, 130), (110, 180)]))
    elif w == "cap": m += [("s", "red", [(36, 72), (42, 38), (86, 28), (122, 46), (126, 66)]), ("p", "red", [(110, 58), (156, 66), (150, 74), (110, 70)])]
    elif w == "scarf": m.append(("s", "red", [(52, 146), (112, 142), (118, 166), (50, 172)]))
    elif w == "bride": m.append(("s", "white", [(44, 50), (86, 36), (66, 74), (52, 188), (6, 188), (18, 90)]))
    elif w == "astronaut": m = [("e", "white", (86, 98, 76, 76)), ("s", "navy", [(78, 58), (130, 54), (148, 90), (136, 132), (84, 136), (72, 96)]), ("s", skin, [(96, 74), (124, 72), (134, 98), (124, 124), (98, 124)]), ("ie", (30, 24, 24), (122, 94, 4, 4)), ("r", "grey", (44, 160, 128, 188), 5)]
    return (W, H), m


def piece(a, part):
    """A part of a body, hanging down from its joint, which is at the middle of its top less one tenth."""
    q = dressed(a); skin, top, low, w = q["skin"], q["top"], q["low"], q["wears"]; girl = a["look"] in DRESS; gown = girl and (q["long"] != 1 or w in ("bride", "queen")) and w not in ("doctor", "worker", "soldier", "astronaut", "police", "pilot")
    if part == "trunk":
        m = [("s", top, [(30, 14), (72, 12), (84, 40), (82, 100), (78, 150), (26, 150), (20, 100), (18, 40)])]
        if w == "chef": m.append(("s", "white", [(50, 40), (84, 44), (82, 150), (44, 150)]))
        elif w in ("doctor", "suit", "priest", "pilot", "police", "teacher"): m += [("p", "white", [(56, 12), (76, 12), (78, 54), (66, 44)]), ("ip", "red" if w == "suit" else "black", [(68, 20), (74, 20), (76, 54), (70, 60)])] if w != "doctor" else [("p", "blue", [(58, 12), (76, 12), (80, 62), (68, 46)]), ("il", "grey", [(64, 16), (70, 60), (78, 66)], 3)]
        elif w == "worker": m += [("r", "orange", (20, 70, 83, 82)), ("r", "orange", (22, 112, 81, 124))]
        elif w in ("king", "queen"): m.append(("s", "white", [(24, 14), (78, 12), (84, 34), (20, 38)]))
        elif w == "astronaut": m.append(("r", "blue", (58, 60, 84, 96), 3))
        elif (a.get("seed", 0) // 3) % 3 == 0: m += [("ir", tuple(int(c * .72) for c in ink(top)), (19, y, 84, y + 6)) for y in (50, 74, 98, 122)]
        m.append(("ir", "black", (24, 140, 80, 147))) if not gown and w not in ("doctor", "chef", "astronaut") else None
        return (104, 164), m
    if part == "gown": return (150, 150), [("s", top if w != "bride" else "white", [(48, 4), (102, 4), (118, 60), (138, 138), (96, 146), (50, 146), (12, 138), (32, 60)]), ("il", tuple(int(c * .75) for c in ink(top)), [(58, 20), (46, 138)], 2.4), ("il", tuple(int(c * .75) for c in ink(top)), [(88, 20), (100, 138)], 2.4)]
    if part == "arm": return (44, 100), [("s", top, [(8, 4), (36, 4), (38, 50), (33, 97), (11, 97), (6, 50)]), ("e", "gold", (22, 14, 3.2, 3.2))]
    if part == "fore":
        bare = a["look"] in ("boy", "girl") or q["long"] == 1 and w is None
        return (44, 116), [("s", skin, [(12, 4), (32, 4), (30, 74), (36, 96), (28, 112), (14, 110), (9, 94), (13, 74)])] + ([] if bare else [("s", top, [(10, 3), (34, 3), (33, 76), (11, 76)])])
    if part == "thigh": return (56, 110), [("s", low if not gown else skin, [(8, 4), (48, 4), (46, 60), (40, 107), (15, 107), (9, 60)])]
    shoe = "black" if w in ("police", "soldier", "worker") else q["shoe"]; short = a["look"] in ("boy", "girl") or gown
    return (92, 124), [("s", skin if short else low, [(14, 4), (40, 4), (38, 60), (36, 104), (18, 104), (13, 60)]), ("s", shoe, [(14, 96), (38, 96), (58, 106), (78, 112), (78, 122), (13, 122)])] + ([("ir", "white", (15, 84, 38, 97))] if a["look"] in ("boy", "girl") else [])


def shade(img, a):
    """Somebody not yet known is only their outline, in black paper."""
    return img if not a.get("shade") else np.dstack([(img[..., :3].mean(2, keepdims=True) * np.array([.10, .11, .13]) + np.array([20, 22, 28])).astype("u1"), img[..., 3]])


def person(a, seed):
    """One part of somebody, folded from paper."""
    p, w, q = a["part"], a.get("wears"), dressed(a); q = {**q, **{k: ink(q[k]) for k in ("skin", "hair", "top", "low")}}; gown = a["look"] in DRESS and (q["long"] != 1 or w in ("bride", "queen")) and w not in ("doctor", "worker", "soldier", "astronaut", "police", "pilot"); q["top"] = ink("white") if w == "bride" else q["top"]
    img = folded.head(a["look"], int(a.get("seed", 0)), w, p[5:], q["skin"], q["hair"], q["long"]).copy() if p.startswith("head-") else folded.piece(a, p, q, gown)
    if a.get("far"): img = np.dstack([(img[..., :3] * .76).astype("u1"), img[..., 3]])
    return shade(img, a)


# --- animals: a body on legs that swing, a head that nods, a tail that wags; or wings; or fins

BEASTS = {   # height at the back on the stage, colour, second colour, body length, leg length (parts of the height), neck, snout, ears, tail
    "dog": (.95, (176, 122, 74), "white", 1.35, .46, .26, .30, "flop", "up"), "cat": (.66, (92, 88, 92), "white", 1.35, .42, .12, .12, "point", "long"), "horse": (2.7, (122, 78, 50), "black", 1.12, .56, .62, .38, "point", "hair"), "donkey": (2.0, (142, 134, 124), "white", 1.15, .52, .45, .36, "tall", "tuft"),
    "cow": (2.1, "white", "black", 1.45, .42, .16, .30, "flop", "tuft"), "sheep": (1.25, "white", "black", 1.25, .36, .10, .22, "flop", "bob"), "goat": (1.35, "sand", "brown", 1.15, .46, .28, .26, "flop", "bob"), "pig": (1.15, "rose", (180, 100, 90), 1.45, .28, .02, .26, "point", "curl"),
    "fox": (1.05, "orange", "white", 1.45, .42, .14, .34, "point", "brush"), "wolf": (1.5, (112, 114, 118), "white", 1.35, .48, .20, .36, "point", "brush"), "bear": (2.3, (96, 66, 46), "brown", 1.25, .36, .10, .24, "round", "bob"), "lion": (1.9, "gold", (150, 84, 40), 1.35, .42, .12, .24, "round", "tuft"),
    "elephant": (3.4, (138, 136, 138), "white", 1.15, .40, .06, .10, "big", "tuft"), "deer": (2.2, (160, 104, 62), "white", 1.05, .56, .55, .30, "tall", "bob"), "rabbit": (.62, (170, 150, 130), "white", 1.15, .30, .06, .14, "tall", "bob"), "mouse": (.6, "grey", "rose", 1.35, .22, .02, .28, "round", "long"),
    "giraffe": (3.6, "gold", (150, 92, 48), .92, .58, 1.05, .30, "point", "tuft"), "zebra": (2.2, "white", "black", 1.12, .54, .50, .34, "point", "hair"), "squirrel": (.62, (176, 98, 52), "white", 1.05, .30, .10, .18, "point", "brush"), "panda": (1.9, "white", "black", 1.2, .34, .08, .18, "round", "bob"), "hippo": (1.9, (128, 116, 126), "rose", 1.5, .26, .04, .42, "round", "tuft"),
    "ant": (.55, (112, 52, 38), "black", 1.5, .42, .02, .02, "feelers", "none"),
    "tiger": (1.8, "orange", "black", 1.45, .42, .10, .22, "round", "long"), "monkey": (1.4, "brown", "sand", .95, .48, .14, .14, "round", "long"), "camel": (2.8, "sand", "brown", 1.15, .54, .60, .30, "round", "tuft")}
WINGS = {"bird": (.9, "blue", "white"), "crow": (.95, "black", "grey"), "dove": (.9, "white", "pale"), "eagle": (1.5, "brown", "white"), "owl": (1.1, "wood", "sand"), "chicken": (.95, "white", "red"), "duck": (.95, "white", "gold"), "seagull": (1.0, "white", "grey"), "butterfly": (.8, "orange", "black"), "bee": (.55, "gold", "black"), "penguin": (1.15, "black", "white")}
FINS = {"fish": (.8, "orange", "white"), "shark": (1.4, "grey", "white"), "whale": (2.6, "navy", "pale"), "dolphin": (1.4, "blue", "pale"), "turtle": (1.1, "leaf", "sand")}
ANIMALS = (*BEASTS, *WINGS, *FINS)


def beast(kind, part):
    H, c, c2, long, leg, neck, snout, ears, tail = BEASTS[kind]; deep = 100 * (1 - leg); L = 100 * long; dark = tuple(int(v * .62) for v in ink(c))
    if part == "body":
        W = L + 20; w, d = L + 10, deep; m = [("s", c, [(10, d * .30), (L * .2, 5), (L * .55, d * .14), (L * .85, 4), (w, d * .25), (w - 2, d * .75), (L * .72, d * .98), (L * .35, d * .84), (14, d * .95), (6, d * .62)])]
        if kind == "sheep": m = [("e", "white", (10 + L * (.5 + .36 * math.cos(q)), d * (.5 + .28 * math.sin(q)), L * .20, d * .27)) for q in np.linspace(0, 6.28, 9)[:-1]] + [("e", "white", (W / 2, d * .5, L * .38, d * .38))]
        if kind == "ant": m = [("e", c, (L * .26, d * .44, L * .26, d * .42)), ("e", c, (L * .62, d * .52, L * .16, d * .26)), ("e", c, (L * .84, d * .46, L * .14, d * .24)), ("il", c2, [(L * .16, d * .1), (L * .14, d * .8)], 3), ("il", c2, [(L * .30, d * .06), (L * .30, d * .84)], 3)]
        if kind == "cow": m += [("is", c2, [(L * .25, d * .1), (L * .5, d * .2), (L * .42, d * .6), (L * .2, d * .5)]), ("is", c2, [(L * .68, d * .3), (L * .9, d * .25), (L * .88, d * .7), (L * .7, d * .65)])]
        if kind == "zebra": m += [("il", c2, [(x, d * .06 + 4), (x + 6, d * .5), (x - 2, d * .92)], 5.5) for x in np.arange(L * .12, L, L * .1)]
        if kind == "giraffe": m += [("is", c2, [(x - 7, y - 6), (x + 6, y - 7), (x + 8, y + 5), (x - 4, y + 8)]) for x, y in [(L * (.14 + .15 * i), d * (.32 + .3 * ((i * 2 + j) % 3) / 2 + .1 * j)) for i in range(6) for j in range(2)]]
        if kind == "panda": m.append(("is", c2, [(L * .72, 4), (w, d * .22), (w - 2, d * .8), (L * .74, d * .98)]))
        if kind == "tiger": m += [("il", c2, [(x, d * .12), (x - 5, d * .62)], 3.5) for x in np.arange(L * .2, L, L * .12)]
        if kind == "camel": m.insert(0, ("s", c, [(L * .3, d * .3), (L * .5, -d * .02), (L * .72, d * .3)]))
        if kind in ("dog", "cat", "fox", "wolf"): m.append(("is", c2, [(L * .8, d * .55), (w - 2, d * .4), (w - 4, d * .8), (L * .8, d * .92)]))
        return (W, deep + 4), m
    if part == "leg":
        t = 100 * leg + 18; w = {"elephant": 34, "bear": 28, "panda": 28, "hippo": 30, "giraffe": 12, "ant": 7, "zebra": 15, "horse": 15, "deer": 11, "pig": 20, "cow": 19, "camel": 14}.get(kind, 17); return (w + 14, t + 2), [("s", c if kind != "panda" else c2, [(4, 2), (w + 4, 2), (w, t * .55), (w - 1, t - 3), (w + 7, t), (6, t), (6, t * .55)]), ("ip", dark if kind not in ("sheep", "zebra") else "black", [(5, t - 7), (w + 8, t - 7), (w + 8, t + 2), (5, t + 2)])]
    if part == "tail":
        q = {"none": [("l", c, [(18, 74), (20, 77)], 1)], "up": [("l", c, [(8, 56), (14, 30), (28, 10)], 8)], "long": [("l", c, [(6, 66), (22, 60), (30, 36), (26, 10)], 6)], "hair": [("s", c2, [(18, 4), (30, 10), (26, 66), (6, 74), (8, 30)])], "tuft": [("l", c, [(26, 6), (16, 30), (14, 56)], 4), ("s", c2 if kind != "elephant" else "charcoal", [(8, 52), (20, 52), (19, 72), (7, 72)])],
             "bob": [("e", c2 if kind in ("rabbit", "deer") else c, (22, 20, 12, 12))], "curl": [("l", c, [(30, 20), (18, 14), (12, 24), (20, 30), (26, 22)], 4)], "brush": [("s", c, [(36, 10), (22, 6), (2, 34), (4, 66), (16, 74), (30, 44)]), ("s", c2, [(4, 54), (18, 52), (17, 75), (5, 72)])]}[tail]
        return (40, 78), q
    n = 100 * neck; h = {"elephant": 52, "giraffe": 17, "zebra": 26, "panda": 44, "hippo": 44, "horse": 26, "deer": 24, "camel": 24, "mouse": 36, "rabbit": 40, "cat": 38, "bear": 38, "lion": 40, "tiger": 38, "cow": 32, "pig": 40, "sheep": 28}.get(kind, 33); s = 100 * snout; W, HH = 60 + n * .75 + h + s + 10, 60 + n + h * 1.6 + 30; bx, by = 24, HH - 16; cx, cy = bx + n * .62 + h * .55, by - n - h * .55; m = []   # the joint is at (24, HH - 16)
    if kind == "lion": m.append(("s", c2, [(cx + h * 1.05 * math.cos(q) * (1.12 if i % 2 else .94), cy + h * 1.05 * math.sin(q) * (1.12 if i % 2 else .94)) for i, q in enumerate(np.linspace(0, 6.28, 23)[:-1])]))
    if n > 8: m.append(("s", c, [(bx - 16, by - 8), (cx - h * .62, cy - h * .1), (cx + h * .1, cy + h * .45), (bx + 22, by + 10), (bx, by + 14)]))
    else: m.append(("s", c, [(bx - 14, by + 2), (cx - h * .4, cy - h * .3), (cx + h * .2, cy + h * .5), (bx + 14, by + 12)]))
    if kind == "horse": m.append(("s", c2, [(bx - 22, by - 14), (cx - h * .95, cy - h * .5), (cx - h * .1, cy - h * .85), (cx - h * .3, cy + h * .1), (bx - 2, by - 10)]))
    if ears == "tall": m.append(("s", c, [(cx - h * .5, cy), (cx - h * .75, cy - h * 1.5), (cx - h * .3, cy - h * 1.5), (cx, cy - h * .2)]))
    m.append(("s", "black" if kind == "sheep" else c, [(cx - h * .55, cy - h * .35), (cx, cy - h * .58), (cx + h * .4, cy - h * .30), (cx + h * .45 + s, cy + h * .02), (cx + h * .45 + s, cy + h * .34), (cx + h * .2, cy + h * .52), (cx - h * .4, cy + h * .42)]))
    if kind == "elephant": m += [("s", c, [(cx + h * .2, cy - h * .2), (cx + h * .62, cy), (cx + h * .66, cy + h * 1.0), (cx + h * .86, cy + h * 1.35), (cx + h * .6, cy + h * 1.5), (cx + h * .34, cy + h * 1.1), (cx + h * .26, cy + h * .4)]), ("s", "white", [(cx + h * .2, cy + h * .35), (cx + h * .9, cy + h * .75), (cx + h * .3, cy + h * .55)])]
    if kind in ("dog", "fox", "wolf", "cat", "monkey", "bear"): m.append(("is", c2, [(cx + h * .3, cy + h * .08), (cx + h * .45 + s, cy + h * .08), (cx + h * .4 + s, cy + h * .4), (cx + h * .1, cy + h * .5)]))
    if kind in ("deer", "goat", "cow"): m += [("l", "sand", [(cx - h * .2, cy - h * .5), (cx - h * .5, cy - h * 1.15), (cx - h * .1, cy - h * 1.5)], 4)] + ([("l", "sand", [(cx - h * .45, cy - h * 1.0), (cx + h * .1, cy - h * 1.15)], 3.4)] if kind == "deer" else [])
    if ears == "flop": m.append(("s", dark if kind != "sheep" else "black", [(cx - h * .5, cy - h * .45), (cx - h * .1, cy - h * .4), (cx - h * .25, cy + h * .4), (cx - h * .6, cy + h * .3)]))
    elif ears == "point": m.append(("p", c, [(cx - h * .5, cy - h * .3), (cx - h * .38, cy - h * 1.0), (cx + h * .02, cy - h * .45)]))
    elif ears == "round": m.append(("e", c, (cx - h * .38, cy - h * .5, h * .22, h * .22)))
    elif ears == "big": m.append(("s", dark, [(cx - h * .15, cy - h * .5), (cx - h * .95, cy - h * .55), (cx - h * 1.05, cy + h * .4), (cx - h * .5, cy + h * .75), (cx - h * .1, cy + h * .2)]))
    pale = kind == "sheep"; m += [("ie", "white", (cx + h * .16, cy - h * .12, 4.6, 4.6)), ("ie", "black", (cx + h * .18, cy - h * .12, 3.0, 3.0))]
    if ears == "feelers": m += [("l", c, [(cx, cy - h * .4), (cx + h * .3, cy - h * 1.2), (cx + h * .9, cy - h * 1.3)], 3), ("l", c, [(cx + h * .1, cy - h * .4), (cx + h * .6, cy - h * .95), (cx + h * 1.1, cy - h * .9)], 3)]
    if kind != "elephant": m.append(("ie", "black" if not pale else "rose", (cx + h * .42 + s, cy + h * .06, 3.6, 3.0)))
    return (W, HH), m


def winged(kind, part):
    _, c, c2 = WINGS[kind]
    if kind == "butterfly": return ((60, 100), [("s", c, [(4, 50), (20, 6), (56, 4), (52, 46), (8, 54)]), ("s", c, [(4, 52), (46, 56), (40, 94), (14, 90)]), ("ie", c2, (42, 20, 6, 6)), ("ie", c2, (32, 76, 5, 5))]) if part == "wing" else ((20, 100), [("s", c2, [(6, 14), (14, 14), (14, 86), (6, 86)]), ("l", c2, [(9, 16), (3, 3)], 1.6), ("l", c2, [(11, 16), (17, 3)], 1.6)])
    if kind == "bee": return ((50, 60), [("s", "pale", [(6, 56), (4, 16), (28, 4), (44, 24)])]) if part == "wing" else ((100, 70), [("s", c, [(12, 36), (34, 12), (74, 14), (92, 36), (74, 58), (34, 60)])] + [("il", c2, [(x, 12), (x, 60)], 8) for x in (38, 56)] + [("ie", "black", (82, 32, 3.5, 3.5))])
    if kind == "penguin" and part == "body": return (138, 90), [("s", c, [(48, 78), (42, 40), (52, 12), (68, 1), (84, 8), (88, 26), (94, 54), (86, 80), (66, 87)]), ("s", c2, [(66, 82), (64, 46), (74, 26), (86, 30), (90, 56), (84, 80)]), ("p", "orange", [(86, 11), (104, 18), (86, 20)]), ("ie", "white", (78, 13, 4, 4)), ("ie", "black", (79, 13, 2.4, 2.4))]
    if kind == "penguin" and part == "wing": return (110, 66), [("s", (44, 46, 54), [(88, 4), (100, 6), (100, 30), (88, 58), (80, 62), (80, 32)])]
    if part == "wing": return (110, 66), [("s", tuple(int(v * .86) for v in ink(c)), [(100, 10), (106, 30), (70, 40), (34, 56), (4, 62), (20, 36), (54, 10)]), ("il", tuple(int(v * .62) for v in ink(c)), [(90, 26), (40, 46)], 2), ("il", tuple(int(v * .62) for v in ink(c)), [(80, 18), (34, 36)], 2)]
    if part == "leg": return (24, 34), [("l", "orange", [(10, 2), (10, 28)], 3.4), ("l", "orange", [(8, 29), (20, 30)], 3.4)]
    owl = kind == "owl"; fat = kind in ("chicken", "duck", "owl"); m = [("s", c, [(4, 34), (30, 40), (62, 36), (92, 18), (106, 30), (100, 58), (76, 82 if fat else 74), (44, 78 if fat else 68), (20, 54)]), ("s", c2 if kind in ("bird", "eagle", "dove", "owl") else c, [(80, 14), (98, 4), (116, 12), (116, 32), (98, 40), (84, 32)]), ("p", "gold" if kind != "duck" else "orange", [(113, 14), (134, 22), (113, 28)])]
    if kind == "chicken": m += [("s", "red", [(88, 10), (90, -2), (98, 4), (106, -2), (108, 10)]), ("s", "red", [(112, 28), (120, 28), (116, 40)])]
    return (138, 90), m + [("ie", "white", (106, 17, 6 if owl else 4, 6 if owl else 4)), ("ie", "black", (107, 17, 2.8, 2.8))]


def finned(kind, part):
    _, c, c2 = FINS[kind]
    if kind == "turtle": return ((30, 46), [("s", c2, [(6, 2), (24, 2), (16, 42), (2, 40)])]) if part == "tail" else ((150, 80), [("s", c2, [(104, 40), (126, 22), (146, 32), (140, 50), (110, 58)]), ("s", c, [(8, 58), (24, 22), (62, 6), (98, 22), (114, 58)]), *(("ie", tuple(int(v * .7) for v in ink(c)), (x, y, 11, 9)) for x, y in ((40, 34), (64, 24), (84, 40), (58, 46))), ("ie", "black", (134, 34, 3, 3))])
    if part == "tail": return (56, 90), [("s", c, [(54, 40), (54, 50), (26, 60), (4, 86), (12, 46), (4, 6), (26, 32)])]
    whale = kind == "whale"; m = [("s", c, [(4, 46), (50, 14), (120, 8), (180, 26), (196, 50), (170, 78 if whale else 66), (100, 84 if whale else 72), (44, 62)]), ("is", c2, [(80, 74), (140, 60), (192, 56), (168, 80), (100, 86)])]
    if kind != "fish": m.insert(0, ("s", c, [(84, 14), (92, -2 if whale else -8), (106, 12)]) if whale else ("p", c, [(82, 22), (86, -4), (116, 16)]))
    else: m += [("il", c2, [(136, 16), (130, 40), (136, 66)], 5), ("s", tuple(int(v * .85) for v in ink(c)), [(70, 14), (96, -2), (118, 10)])]
    return (200, 92), m + [("s", tuple(int(v * .8) for v in ink(c)), [(112, 56), (132, 56), (104, 88), (92, 84)]), ("ie", "white", (164, 38, 5, 5)), ("ie", "black", (166, 38, 3.2, 3.2)), ("il", "black", [(172, 58), (190, 54)], 2)]


def animal(a, seed):
    k, p = a["look"], a["part"]; size, m = beast(k, p) if k in BEASTS else winged(k, p) if k in WINGS else finned(k, p); m = [(q[0], *q[1:]) for q in m]; img = cut(size, m, seed)
    if a.get("far"): img = np.dstack([(img[..., :3] * .78).astype("u1"), img[..., 3]])
    return shade(img, a)


# --- things. For each: how tall it stands on the stage, the size of the drawing, and its papers from the back to the front

def ring(x, y, r, n, s, c): return [("e", c, (x + r * math.cos(q), y + r * math.sin(q), s, s)) for q in np.linspace(0, math.tau, n + 1)[:-1]]


def panes(x0, y0, x1, y1, nx, ny, c="lit", g=.28): w, h = (x1 - x0) / nx, (y1 - y0) / ny; return [("r", c, (x0 + (i + g / 2) * w, y0 + (j + g / 2) * h, x0 + (i + 1 - g / 2) * w, y0 + (j + 1 - g / 2) * h), 1) for i in range(nx) for j in range(ny)]


def wheels(*at, r=11): return [q for x, y in at for q in (("e", "black", (x, y, r, r)), ("e", "grey", (x, y, r * .5, r * .5)))]



def arch(u):
    """How high the way over a bridge is, a part u of the way across: up from the ground, and down to it again."""
    u = min(max(u, 0.0), 1.0); return math.sin(math.pi * u) ** 1.25


THINGS = {
    "tree": (4.4, (100, 130), [("s", "brown", [(43, 128), (46, 70), (40, 50), (60, 50), (55, 70), (59, 128)]), ("s", "pine", [(8, 56), (20, 26), (50, 4), (84, 20), (94, 54), (74, 80), (28, 80)]), ("s", "leaf", [(20, 50), (32, 22), (62, 14), (82, 40), (70, 66), (36, 68)])]),
    "pine": (4.2, (80, 130), [("r", "brown", (35, 108, 45, 129)), ("p", "pine", [(40, 40), (76, 114), (4, 114)]), ("p", "pine", [(40, 22), (68, 80), (12, 80)]), ("p", "pine", [(40, 3), (60, 48), (20, 48)])]),
    "bush": (1.3, (120, 60), [("s", "pine", [(4, 58), (10, 26), (36, 8), (70, 6), (104, 22), (116, 58)]), ("s", "leaf", [(18, 58), (28, 30), (60, 18), (92, 34), (100, 58)])]),
    "flower": (1.7, (60, 110), [("l", "leaf", [(30, 108), (28, 70), (30, 36)], 4), ("s", "leaf", [(29, 84), (50, 62), (54, 74), (36, 92)]), *ring(30, 26, 14, 6, 10, "red"), ("e", "gold", (30, 26, 8, 8))]),
    "sprout": (1.0, (60, 60), [("l", "leaf", [(30, 58), (30, 28)], 4), ("s", "leaf", [(30, 32), (8, 22), (4, 6), (24, 10)]), ("s", "leaf", [(30, 30), (52, 20), (56, 4), (36, 8)])]),
    "house": (3.6, (120, 118), [("r", "wood", (86, 10, 98, 40)), ("r", "mustard", (14, 52, 106, 117), 1), ("p", "oxblood", [(4, 56), (60, 10), (116, 56)]), ("r", "brown", (50, 80, 70, 117), 1), ("e", "gold", (66, 100, 1.8, 1.8)), *panes(20, 66, 44, 92, 2, 2), *panes(76, 66, 100, 92, 2, 2)]),
    "shop": (3.4, (130, 112), [("r", "teal", (8, 14, 122, 111), 1), ("r", "cream", (18, 20, 112, 36), 2), ("p", "red", [(6, 40), (124, 40), (128, 58), (2, 58)]), *(("p", "white", [(6 + i * 23.6, 40), (17.8 + i * 23.6, 40), (15.4 + i * 25.2, 58), (2.8 + i * 25.2, 58)]) for i in range(5)), ("r", "lit", (16, 66, 76, 98)), ("r", "brown", (86, 64, 110, 111)), ("r", "lit", (91, 69, 105, 88))]),
    "school": (3.6, (170, 118), [("r", "oxblood", (8, 48, 162, 117)), ("p", "charcoal", [(2, 50), (18, 32), (152, 32), (168, 50)]), ("r", "oxblood", (68, 20, 102, 60)), ("p", "charcoal", [(62, 22), (85, 2), (108, 22)]), ("e", "white", (85, 36, 9, 9)), ("il", "black", [(85, 36), (85, 30)], 1.8), ("il", "black", [(85, 36), (90, 38)], 1.8), ("r", "brown", (74, 82, 96, 117)), *panes(14, 58, 66, 106, 3, 2, "pale"), *panes(104, 58, 156, 106, 3, 2, "pale")]),
    "church": (4.6, (110, 150), [("r", "bone", (34, 74, 104, 149)), ("p", "charcoal", [(28, 78), (70, 48), (110, 78)]), ("r", "bone", (10, 58, 42, 149)), ("p", "charcoal", [(6, 60), (26, 16), (46, 60)]), ("l", "gold", [(26, 2), (26, 18)], 2.6), ("l", "gold", [(20, 8), (32, 8)], 2.6), ("s", "lit", [(20, 92), (26, 76), (32, 92), (32, 110), (20, 110)]), ("s", "lit", [(54, 104), (61, 88), (68, 104), (68, 124), (54, 124)]), ("s", "brown", [(78, 149), (78, 118), (87, 108), (96, 118), (96, 149)])]),
    "building": (5.0, (80, 150), [("r", "blue", (8, 10, 72, 149)), ("r", "charcoal", (4, 4, 76, 14)), *panes(12, 20, 68, 128, 4, 7), ("r", "brown", (32, 130, 48, 149))]),
    "castle": (4.8, (160, 140), [("r", "grey", (20, 60, 140, 139)), *(("r", "grey", (20 + i * 17.4, 50, 31 + i * 17.4, 64)) for i in range(7)), *(q for x in (4, 122) for q in (("r", "grey", (x, 34, x + 34, 139)), ("p", "oxblood", [(x - 4, 36), (x + 17, 4), (x + 38, 36)]), ("r", "lit", (x + 12, 60, x + 22, 78), 4))), ("s", "brown", [(62, 139), (62, 104), (80, 88), (98, 104), (98, 139)])]),
    "hospital": (4.0, (130, 120), [("r", "white", (8, 12, 122, 119)), ("r", "red", (58, 20, 72, 54)), ("r", "red", (48, 30, 82, 44)), *panes(14, 58, 116, 98, 6, 2, "blue"), ("r", "blue", (52, 100, 78, 119))]),
    "lighthouse": (5.4, (80, 160), [("p", "white", [(26, 48), (54, 48), (64, 156), (16, 156)]), ("p", "red", [(24.4, 66), (55.6, 66), (57.6, 88), (22.4, 88)]), ("p", "red", [(20, 112), (60, 112), (62, 134), (18, 134)]), ("r", "charcoal", (20, 42, 60, 50)), ("r", "lit", (28, 20, 52, 43)), ("s", "oxblood", [(24, 22), (40, 2), (56, 22)]), ("s", "grey", [(2, 159), (14, 148), (66, 148), (78, 159)])]),
    "tent": (2.6, (130, 90), [("p", "mustard", [(4, 88), (56, 6), (74, 6), (126, 88)]), ("p", "charcoal", [(42, 88), (62, 30), (82, 88)]), ("p", "orange", [(62, 30), (82, 88), (92, 88)])]),
    "bridge": (1.75, (300, 90), [("s", "grey", [*[(3 + 294 * i / 24, 88 - 62 * arch(i / 24)) for i in range(25)], (297, 89), (246, 89), (240, 74), (222, 62), (204, 62), (188, 76), (186, 89), (176, 89), (172, 62), (160, 50), (140, 50), (128, 62), (124, 89), (114, 89), (112, 76), (96, 62), (78, 62), (60, 74), (54, 89), (3, 89)]), *(("il", "charcoal", [(3 + 294 * i / 24 - 5, 99 - 62 * arch(i / 24)), (3 + 294 * i / 24 + 6, 96 - 62 * arch(i / 24))], 1.4) for i in range(4, 21, 2)), *(("il", "bone", [(3 + 294 * i / 24, 91.5 - 62 * arch(i / 24)), (3 + 294 * (i + 1) / 24, 91.5 - 62 * arch((i + 1) / 24))], 1.6) for i in range(3, 21))]),
    "windmill": (4.6, (120, 140), [("p", "bone", [(44, 50), (76, 50), (86, 139), (34, 139)]), ("s", "oxblood", [(40, 52), (60, 32), (80, 52)]), *(("p", "white", [(60, 50), (60 + 52 * math.cos(q) - 7 * math.sin(q), 50 + 52 * math.sin(q) + 7 * math.cos(q)), (60 + 52 * math.cos(q) + 7 * math.sin(q), 50 + 52 * math.sin(q) - 7 * math.cos(q))]) for q in (.5, 2.07, 3.64, 5.21)), ("e", "brown", (60, 50, 5, 5)), ("r", "brown", (51, 110, 69, 139))]),
    "car": (1.75, (170, 74), [("s", "red", [(6, 60), (8, 36), (42, 30), (62, 8), (118, 8), (138, 32), (162, 38), (165, 60)]), ("p", "pale", [(52, 30), (68, 14), (88, 14), (88, 30)]), ("p", "pale", [(94, 14), (114, 14), (128, 30), (94, 30)]), ("e", "lit", (160, 44, 5, 5)), *wheels((40, 60), (132, 60), r=13)]),
    "van": (2.2, (170, 90), [("s", "teal", [(4, 76), (4, 10), (122, 8), (150, 40), (166, 48), (166, 76)]), ("p", "pale", [(112, 16), (124, 16), (144, 42), (112, 42)]), ("r", "bone", (4, 50, 164, 57)), ("e", "lit", (160, 60, 5, 5)), *wheels((40, 76), (132, 76), r=13)]),
    "bus": (2.7, (220, 100), [("r", "mustard", (4, 8, 216, 86), 8), *panes(12, 18, 182, 48, 6, 1, "pale", .16), ("r", "pale", (188, 18, 214, 62), 3), ("r", "charcoal", (4, 60, 184, 65)), ("e", "lit", (210, 74, 5, 5)), *wheels((46, 86), (172, 86), r=13)]),
    "truck": (2.7, (200, 100), [("r", "bone", (4, 10, 134, 78), 2), ("s", "blue", [(138, 80), (138, 28), (170, 28), (184, 52), (196, 58), (196, 80)]), ("p", "pale", [(146, 36), (166, 36), (178, 54), (146, 54)]), ("r", "charcoal", (4, 76, 196, 84)), *wheels((34, 86), (60, 86), (168, 86), r=13)]),
    "bicycle": (1.6, (130, 84), [("il", "black", [(0, 0), (0, 0)], .1), *(q for x in (28, 100) for q in (("e", "black", (x, 58, 25, 25)), ("e", "cream", (x, 58, 21, 21)), ("e", "black", (x, 58, 3, 3)))), ("l", "red", [(28, 58), (48, 26), (88, 26), (100, 58)], 4.4), ("l", "red", [(48, 26), (62, 60), (88, 26)], 4.4), ("l", "red", [(28, 58), (62, 60)], 4.4), ("l", "black", [(48, 26), (44, 14)], 4), ("l", "black", [(35, 13), (54, 13)], 6), ("l", "black", [(88, 26), (84, 8), (98, 6)], 4)]),
    "train": (2.8, (260, 100), [("r", "oxblood", (4, 20, 120, 84), 4), *panes(12, 30, 112, 54, 4, 1, "lit", .2), ("r", "oxblood", (132, 20, 190, 84), 4), *panes(140, 28, 182, 52, 1, 1, "lit", .1), ("s", "charcoal", [(188, 84), (188, 42), (244, 42), (250, 56), (250, 84)]), ("p", "charcoal", [(222, 44), (218, 12), (240, 12), (236, 44)]), ("e", "gold", (250, 56, 5, 5)), ("r", "black", (4, 78, 254, 86)), *wheels((28, 88), (58, 88), (92, 88), (146, 88), (176, 88), (212, 86), (238, 88), r=11)]),
    "boat": (3.0, (130, 120), [("l", "brown", [(64, 100), (64, 4)], 4), ("p", "white", [(68, 8), (118, 80), (68, 84)]), ("p", "rose", [(60, 18), (60, 84), (22, 80)]), ("s", "wood", [(6, 90), (124, 88), (106, 118), (24, 118)])]),
    "ship": (3.8, (240, 120), [("s", "charcoal", [(4, 72), (236, 62), (216, 118), (24, 118)]), ("r", "white", (50, 46, 186, 74)), ("r", "white", (72, 28, 160, 48)), *(q for x in (84, 112, 140) for q in (("p", "red", [(x, 30), (x + 3, 4), (x + 17, 4), (x + 15, 30)]), ("p", "black", [(x + 3, 4), (x + 17, 4), (x + 16.4, 12), (x + 2.2, 12)]))), *panes(54, 52, 182, 68, 10, 1, "lit", .5), ("il", "red", [(16, 100), (222, 98)], 4)]),
    "plane": (2.0, (200, 80), [("p", "blue", [(8, 40), (2, 6), (22, 6), (46, 38)]), ("s", "white", [(4, 42), (40, 32), (160, 28), (196, 44), (164, 56), (40, 54)]), ("p", "blue", [(76, 46), (116, 46), (72, 78), (54, 78)]), *(("ie", "navy", (x, 40, 3, 3.6)) for x in range(56, 158, 12)), ("s", "pale", [(170, 34), (186, 40), (176, 44)])]),
    "rocket": (4.0, (90, 150), [("s", "orange", [(34, 116), (45, 148), (56, 116)]), ("p", "red", [(24, 84), (4, 122), (28, 116)]), ("p", "red", [(66, 84), (86, 122), (62, 116)]), ("s", "white", [(45, 2), (66, 40), (66, 104), (58, 118), (32, 118), (24, 104), (24, 40)]), ("p", "red", [(45, 4), (61, 34), (29, 34)]), ("e", "blue", (45, 58, 11, 11)), ("e", "pale", (45, 58, 7, 7))]),
    "bed": (1.5, (200, 90), [("r", "wood", (4, 6, 16, 88), 3), ("r", "wood", (184, 40, 194, 88), 3), ("r", "wood", (10, 60, 190, 76)), ("r", "white", (14, 44, 188, 64), 6), ("s", "white", [(16, 46), (20, 28), (54, 28), (60, 46)]), ("s", "teal", [(66, 40), (186, 42), (188, 72), (64, 70)]), ("ir", "bone", (66, 52, 187, 56))]),
    "chair": (1.75, (70, 100), [("r", "wood", (10, 4, 18, 98), 2), ("r", "wood", (54, 54, 61, 98), 2), ("r", "wood", (10, 50, 64, 58), 2), ("r", "oxblood", (12, 44, 62, 51), 3), ("r", "wood", (10, 10, 16, 14))]),
    "table": (1.35, (170, 80), [("r", "wood", (18, 14, 27, 78), 1), ("r", "wood", (143, 14, 152, 78), 1), ("r", "brown", (4, 6, 166, 16), 2)]),
    "sofa": (1.6, (180, 84), [("s", "teal", [(16, 60), (18, 8), (162, 8), (164, 60)]), ("r", "teal", (20, 42, 160, 74), 5), ("s", "teal", [(4, 78), (4, 34), (26, 34), (28, 78)]), ("s", "teal", [(152, 78), (154, 34), (176, 34), (176, 78)]), ("s", "mustard", [(34, 42), (40, 20), (62, 24), (58, 46)]), ("r", "brown", (14, 76, 22, 83)), ("r", "brown", (158, 76, 166, 83))]),
    "bench": (1.4, (180, 76), [("r", "wood", (8, 6, 172, 14)), ("r", "wood", (8, 20, 172, 28)), ("r", "wood", (4, 42, 176, 50)), *(("r", "charcoal", (x, 6, x + 6, 75)) for x in (20, 154))]),
    "desk": (1.5, (170, 88), [("r", "wood", (6, 10, 164, 20), 1), ("r", "brown", (10, 20, 58, 87)), *(("r", "wood", (14, y, 54, y + 18)) for y in (24, 45, 66)), *(("e", "gold", (34, y, 2, 2)) for y in (33, 54, 75)), ("r", "wood", (150, 20, 158, 87))]),
    "door": (3.5, (80, 130), [("r", "wood", (4, 4, 76, 129), 1), ("r", "oxblood", (11, 11, 69, 129), 1), *(("r", (112, 34, 30), q) for q in ((18, 20, 37, 62), (43, 20, 62, 62), (18, 72, 37, 118), (43, 72, 62, 118))), ("e", "gold", (62, 68, 4, 4))]),
    "window": (2.8, (110, 120), [("r", "wood", (4, 4, 106, 116), 2), ("r", "pale", (13, 13, 97, 104)), ("r", "wood", (52, 12, 58, 105)), ("r", "wood", (12, 55, 98, 61)), ("s", "rose", [(6, 6), (34, 6), (28, 60), (6, 104)]), ("s", "rose", [(104, 6), (76, 6), (82, 60), (104, 104)]), ("r", "wood", (0, 104, 110, 114), 2)]),
    "wardrobe": (3.6, (110, 140), [("r", "brown", (4, 6, 106, 132), 3), ("r", "wood", (10, 16, 53, 124)), ("r", "wood", (57, 16, 100, 124)), ("e", "gold", (49, 72, 2.6, 2.6)), ("e", "gold", (61, 72, 2.6, 2.6)), ("r", "brown", (8, 130, 18, 139)), ("r", "brown", (92, 130, 102, 139))]),
    "fridge": (3.2, (74, 130), [("r", "pale", (4, 4, 70, 127), 7), ("il", "grey", [(6, 46), (68, 46)], 2.4), ("r", "grey", (58, 18, 63, 40), 2), ("r", "grey", (58, 54, 63, 88), 2), ("r", "red", (18, 60, 30, 72)), ("r", "gold", (34, 66, 44, 78))]),
    "stove": (2.0, (90, 90), [("r", "white", (4, 20, 86, 88), 3), ("r", "charcoal", (4, 16, 86, 24)), ("r", "charcoal", (14, 44, 76, 78), 3), ("r", "orange", (19, 50, 71, 72), 2), *(("e", "black", (x, 34, 4, 4)) for x in (20, 36, 54, 70)), ("s", "red", [(24, 16), (22, 2), (58, 2), (56, 16)]), ("l", "black", [(58, 6), (74, 4)], 3)]),
    "lamp": (3.2, (60, 130), [("l", "charcoal", [(30, 126), (30, 40)], 4), ("s", "charcoal", [(10, 129), (18, 120), (42, 120), (50, 129)]), ("p", "lit", [(16, 6), (44, 6), (57, 44), (3, 44)])]),
    "candle": (1.5, (50, 90), [("s", "orange", [(25, 2), (34, 22), (25, 32), (16, 22)]), ("s", "lit", [(25, 12), (30, 24), (25, 30), (20, 24)]), ("il", "black", [(25, 30), (25, 36)], 1.8), ("s", "white", [(17, 36), (33, 36), (34, 80), (16, 80)]), ("s", "gold", [(4, 78), (46, 78), (38, 88), (12, 88)])]),
    "clock": (2.7, (72, 170), [("s", "wood", [(10, 22), (22, 8), (36, 2), (50, 8), (62, 22), (62, 60), (54, 66), (54, 138), (64, 146), (64, 169), (8, 169), (8, 146), (18, 138), (18, 66), (10, 60)]), ("e", "white", (36, 34, 20, 20)), *(("ie", "black", (36 + 16.5 * math.cos(q), 34 + 16.5 * math.sin(q), 1.3, 1.3)) for q in np.linspace(0, math.tau, 13)[:-1]), ("il", "black", [(36, 34), (36, 21)], 2.0), ("il", "black", [(36, 34), (45, 39)], 2.6), ("r", "charcoal", (25, 74, 47, 130)), ("il", "gold", [(36, 76), (40, 112)], 1.6), ("ie", "gold", (40.5, 114, 5.5, 5.5))]),
    "mirror": (3.2, (76, 130), [("s", "gold", [(4, 128), (4, 30), (38, 2), (72, 30), (72, 128)]), ("s", "pale", [(12, 120), (12, 34), (38, 12), (64, 34), (64, 120)]), ("il", "white", [(22, 80), (46, 36)], 3), ("il", "white", [(26, 96), (54, 48)], 3)]),
    "television": (1.9, (120, 96), [("l", "charcoal", [(60, 20), (40, 2)], 2), ("l", "charcoal", [(60, 20), (82, 2)], 2), ("r", "wood", (4, 18, 116, 86), 8), ("r", "pale", (12, 26, 86, 78), 10), ("e", "gold", (101, 40, 6, 6)), ("e", "gold", (101, 58, 6, 6)), ("r", "brown", (18, 86, 26, 95)), ("r", "brown", (94, 86, 102, 95))]),
    "piano": (2.3, (150, 110), [("r", "brown", (6, 6, 144, 100), 3), ("r", "wood", (12, 14, 138, 44)), ("r", "brown", (2, 52, 148, 72), 2), ("r", "white", (8, 56, 142, 66)), *(("ir", "black", (x, 56, x + 4, 62)) for x in range(14, 138, 9)), ("r", "brown", (10, 70, 18, 109)), ("r", "brown", (132, 70, 140, 109))]),
    "guitar": (2.4, (60, 130), [("l", "brown", [(30, 72), (30, 14)], 7), ("s", "brown", [(22, 16), (24, 2), (36, 2), (38, 16)]), ("s", "orange", [(14, 74), (30, 64), (46, 74), (42, 90), (54, 108), (42, 128), (18, 128), (6, 108), (18, 90)]), ("e", "black", (30, 92, 7, 7)), ("r", "brown", (20, 110, 40, 114)), ("il", "white", [(28, 16), (28, 110)], .8), ("il", "white", [(32, 16), (32, 110)], .8)]),
    "radio": (1.4, (120, 80), [("l", "grey", [(96, 22), (112, 2)], 2.4), ("r", "wood", (4, 18, 116, 78), 8), ("e", "cream", (34, 48, 20, 20)), *(("ie", "brown", (34, 48, r, r)) for r in (14,)), ("e", "cream", (34, 48, 9, 9)), ("r", "lit", (64, 30, 108, 44), 2), ("e", "gold", (74, 60, 6, 6)), ("e", "gold", (98, 60, 6, 6))]),
    "phone": (1.7, (60, 104), [("r", "black", (6, 4, 54, 102), 8), ("r", "pale", (10, 14, 50, 88), 3), ("ie", "grey", (30, 95, 3, 3)), ("r", "blue", (15, 24, 40, 36), 4), ("r", "lit", (22, 42, 46, 54), 4)]),
    "computer": (1.8, (130, 90), [("r", "charcoal", (18, 4, 112, 66), 4), ("r", "pale", (24, 10, 106, 60)), *(("ir", "blue", (30, y, 30 + w, y + 4)) for y, w in ((18, 50), (28, 64), (38, 40), (48, 58))), ("p", "grey", [(12, 68), (118, 68), (128, 86), (2, 86)])]),
    "camera": (1.4, (110, 80), [("r", "charcoal", (4, 18, 106, 78), 6), ("r", "charcoal", (34, 6, 74, 24), 4), ("e", "grey", (54, 48, 24, 24)), ("e", "navy", (54, 48, 17, 17)), ("ie", "pale", (47, 41, 5, 5)), ("r", "lit", (84, 24, 98, 34))]),
    "key": (1.5, (60, 130), [("e", "gold", (30, 28, 25, 25)), ("e", "brown", (30, 28, 13, 13)), ("r", "gold", (25, 50, 35, 126), 2), ("r", "gold", (34, 96, 50, 104)), ("r", "gold", (34, 112, 54, 122))]),
    "letter": (1.4, (120, 80), [("r", "white", (4, 4, 116, 76), 2), ("p", "cream", [(4, 4), (60, 46), (116, 4)]), ("e", "red", (60, 46, 8, 8))]),
    "book": (1.4, (130, 80), [("s", "oxblood", [(4, 12), (65, 18), (126, 12), (126, 76), (65, 78), (4, 76)]), ("s", "white", [(10, 6), (40, 4), (64, 14), (64, 72), (40, 64), (10, 68)]), ("s", "white", [(120, 6), (90, 4), (66, 14), (66, 72), (90, 64), (120, 68)]), *(("il", "grey", [(18, y), (56, y + 5)], 1.6) for y in range(20, 60, 9)), *(("il", "grey", [(74, y + 5), (112, y)], 1.6) for y in range(20, 60, 9))]),
    "box": (1.5, (110, 90), [("r", "kraft", (8, 24, 102, 88), 1), ("r", "wood", (3, 10, 107, 30), 1), ("r", "sand", (49, 10, 61, 88))]),
    "chest": (1.7, (130, 96), [("s", "brown", [(6, 46), (10, 14), (36, 4), (94, 4), (120, 14), (124, 46)]), ("r", "wood", (6, 44, 124, 94), 2), *(("r", "gold", (x, 6, x + 9, 94)) for x in (22, 99)), ("r", "gold", (55, 38, 75, 60), 2), ("ie", "black", (65, 47, 3, 3)), ("ip", "black", [(63, 48), (67, 48), (68, 56), (62, 56)])]),
    "suitcase": (1.6, (120, 96), [("l", "brown", [(44, 18), (46, 4), (74, 4), (76, 18)], 5), ("r", "wood", (4, 16, 116, 92), 7), ("r", "brown", (24, 16, 32, 92)), ("r", "brown", (88, 16, 96, 92)), ("e", "red", (60, 60, 10, 10)), ("r", "gold", (38, 14, 46, 22))]),
    "bag": (1.5, (90, 100), [("l", "brown", [(28, 34), (30, 6), (60, 6), (62, 34)], 5), ("s", "red", [(10, 34), (80, 34), (86, 96), (4, 96)]), ("r", "gold", (38, 44, 52, 54))]),
    "gift": (1.5, (100, 100), [("r", "teal", (10, 40, 90, 98)), ("r", "teal", (4, 28, 96, 46)), ("r", "red", (43, 28, 57, 98)), ("s", "red", [(50, 28), (24, 22), (22, 4), (44, 10)]), ("s", "red", [(50, 28), (76, 22), (78, 4), (56, 10)])]),
    "cup": (1.2, (100, 80), [("l", "white", [(74, 34), (92, 36), (88, 56), (70, 60)], 6), ("s", "white", [(10, 22), (78, 22), (72, 66), (56, 78), (32, 78), (16, 66)]), ("e", "brown", (44, 24, 31, 5)), ("il", "blue", [(16, 46), (73, 46)], 4)]),
    "bowl": (1.1, (120, 70), [("s", "orange", [(24, 26), (40, 8), (62, 14), (84, 6), (98, 26)]), ("s", "blue", [(4, 24), (116, 24), (96, 62), (74, 68), (46, 68), (24, 62)]), ("il", "white", [(16, 38), (104, 38)], 3.4)]),
    "bread": (1.1, (130, 70), [("s", "wood", [(6, 62), (4, 32), (34, 8), (96, 8), (126, 32), (124, 62)]), *(("l", "sand", [(x, 20), (x + 12, 44)], 5) for x in (34, 58, 82))]),
    "cake": (1.7, (110, 100), [*(q for x in (34, 55, 76) for q in (("s", "orange", [(x, 2), (x + 4, 12), (x, 17), (x - 4, 12)]), ("r", "white", (x - 2.4, 16, x + 2.4, 36)))), ("r", "rose", (20, 34, 90, 62), 4), ("r", "white", (8, 58, 102, 92), 4), ("s", "red", [(8, 58), (102, 58), (102, 68), (86, 74), (70, 66), (54, 76), (38, 66), (22, 74), (8, 68)]), ("r", "grey", (2, 90, 108, 96), 2)]),
    "bottle": (1.6, (50, 110), [("r", "brown", (19, 2, 31, 14)), ("s", "pine", [(19, 12), (31, 12), (32, 36), (44, 52), (44, 108), (6, 108), (6, 52), (18, 36)]), ("r", "cream", (7, 62, 43, 90))]),
    "apple": (1.1, (80, 86), [("l", "brown", [(40, 22), (44, 4)], 3.4), ("s", "leaf", [(44, 12), (62, 2), (66, 12), (52, 18)]), ("s", "red", [(40, 22), (62, 16), (76, 38), (66, 74), (40, 82), (14, 74), (4, 38), (18, 16)])]),
    "jar": (1.5, (70, 96), [("s", "pale", [(12, 16), (58, 16), (64, 32), (64, 92), (6, 92), (6, 32)]), ("r", "gold", (12, 4, 58, 18), 3), ("il", "white", [(16, 36), (16, 80)], 4)]),
    "ball": (1.0, (80, 80), [("e", "red", (40, 40, 38, 38)), ("s", "white", [(3, 34), (40, 24), (77, 34), (77, 48), (40, 38), (3, 48)])]),
    "bear toy": (1.4, (90, 104), [("e", "wood", (24, 18, 11, 11)), ("e", "wood", (66, 18, 11, 11)), ("s", "wood", [(16, 60), (6, 78), (16, 88), (30, 70)]), ("s", "wood", [(74, 60), (84, 78), (74, 88), (60, 70)]), ("e", "wood", (45, 74, 27, 28)), ("e", "wood", (45, 34, 28, 26)), ("e", "sand", (45, 42, 12, 10)), ("ie", "black", (35, 30, 3.4, 3.4)), ("ie", "black", (55, 30, 3.4, 3.4)), ("ie", "black", (45, 38, 4, 3)), ("e", "sand", (45, 78, 14, 15))]),
    "kite": (2.2, (90, 120), [("l", "white", [(45, 88), (36, 100), (48, 108), (40, 118)], 2.4), ("p", "red", [(45, 2), (84, 38), (45, 90), (6, 38)]), ("p", "gold", [(45, 2), (84, 38), (45, 38)]), ("p", "teal", [(45, 38), (45, 90), (6, 38)])]),
    "balloon toy": (2.3, (80, 130), [("il", "black", [(0, 0), (0, 0)], .1), ("l", "charcoal", [(40, 78), (36, 100), (42, 128)], 1.6), ("s", "red", [(40, 2), (68, 12), (74, 42), (54, 72), (40, 78), (26, 72), (6, 42), (12, 12)]), ("ie", "white", (26, 26, 5, 9))]),
    "umbrella": (2.4, (120, 120), [("l", "brown", [(60, 20), (60, 104), (52, 112), (44, 104)], 4), ("s", "red", [(60, 4), (100, 18), (117, 58), (98, 52), (78, 60), (60, 52), (42, 60), (22, 52), (3, 58), (20, 18)])]),
    "snowman": (2.4, (90, 126), [("e", "white", (45, 96, 30, 29)), ("e", "white", (45, 56, 22, 21)), ("e", "white", (45, 26, 16, 16)), ("r", "charcoal", (28, 10, 62, 15)), ("r", "charcoal", (34, 0, 56, 13)), ("p", "orange", [(45, 26), (66, 30), (45, 31)]), ("ie", "black", (40, 22, 2, 2)), ("ie", "black", (50, 22, 2, 2)), ("r", "red", (30, 38, 60, 45), 3), ("ie", "black", (45, 54, 2.2, 2.2)), ("ie", "black", (45, 64, 2.2, 2.2)), ("l", "brown", [(24, 54), (6, 42)], 3), ("l", "brown", [(66, 54), (84, 40)], 3)]),
    "fire": (1.6, (100, 90), [("s", "red", [(20, 72), (18, 44), (34, 34), (40, 6), (58, 26), (66, 16), (84, 48), (80, 72)]), ("s", "orange", [(30, 74), (32, 50), (48, 26), (60, 46), (72, 54), (70, 74)]), ("s", "lit", [(40, 74), (42, 58), (52, 44), (62, 60), (60, 74)]), ("l", "brown", [(10, 86), (90, 72)], 8), ("l", "brown", [(10, 72), (90, 86)], 8)]),
    "ring": (1.3, (80, 100), [("e", "gold", (40, 64, 32, 32)), ("e", "cream", (40, 64, 23, 23)), ("p", "pale", [(24, 16), (56, 16), (64, 26), (40, 44), (16, 26)]), ("il", "blue", [(16, 26), (64, 26)], 1.6)]),
    "photo": (1.7, (90, 104), [("r", "white", (3, 3, 87, 101), 1), ("r", "pale", (10, 10, 80, 78)), ("s", "leaf", [(10, 78), (10, 60), (40, 50), (80, 62), (80, 78)]), ("e", "charcoal", (36, 40, 7, 8)), ("s", "charcoal", [(26, 76), (28, 52), (44, 52), (46, 76)]), ("e", "oxblood", (56, 46, 6, 7)), ("s", "oxblood", [(47, 76), (50, 56), (62, 56), (66, 76)])]),
    "map": (1.6, (130, 84), [("p", "sand", [(4, 10), (34, 4), (66, 12), (96, 4), (126, 10), (126, 76), (96, 82), (66, 74), (34, 82), (4, 76)]), ("is", "sea", [(10, 50), (30, 36), (50, 54), (40, 74), (12, 70)]), ("il", "red", [(48, 60), (64, 42), (84, 46), (104, 26)], 2.6), ("il", "red", [(99, 21), (109, 31)], 3), ("il", "red", [(109, 21), (99, 31)], 3)]),
    "heart": (1.6, (100, 92), [("s", "red", [(50, 90), (6, 48), (6, 14), (30, 2), (50, 22), (70, 2), (94, 14), (94, 48)])]),
    "crown": (1.3, (110, 80), [("p", "gold", [(8, 76), (2, 16), (30, 42), (55, 4), (80, 42), (108, 16), (102, 76)]), ("e", "red", (55, 58, 6, 6)), ("e", "teal", (28, 60, 4, 4)), ("e", "teal", (82, 60, 4, 4))]),
    "sword": (2.4, (50, 140), [("p", "pale", [(20, 40), (30, 40), (30, 128), (25, 138), (20, 128)]), ("r", "gold", (4, 32, 46, 41), 3), ("r", "brown", (20, 10, 30, 34)), ("e", "gold", (25, 8, 7, 7))]),
    "ladder": (3.6, (60, 150), [("r", "wood", (8, 2, 15, 148)), ("r", "wood", (45, 2, 52, 148)), *(("r", "wood", (10, y, 50, y + 6)) for y in range(16, 140, 20))]),
    "well": (2.4, (110, 120), [("r", "wood", (14, 20, 21, 80)), ("r", "wood", (89, 20, 96, 80)), ("p", "oxblood", [(2, 34), (55, 4), (108, 34)]), ("l", "sand", [(55, 34), (55, 62)], 2), ("r", "brown", (46, 58, 64, 74), 2), ("r", "grey", (8, 74, 102, 118), 3), *(("il", "charcoal", [(12, y), (98, y)], 1.4) for y in (88, 102))]),
    "fence": (1.3, (200, 70), [("r", "white", (2, 22, 198, 30)), ("r", "white", (2, 46, 198, 54)), *(("p", "white", [(x, 69), (x, 14), (x + 6, 5), (x + 12, 14), (x + 12, 69)]) for x in range(8, 190, 24))]),
    "rock": (1.2, (120, 70), [("s", "grey", [(4, 68), (10, 34), (40, 10), (78, 6), (110, 34), (117, 68)]), ("il", "charcoal", [(40, 18), (52, 40), (46, 58)], 2)]),
    "mountain": (6.0, (220, 140), [("p", "blue", [(2, 139), (74, 24), (120, 92), (146, 58), (218, 139)]), ("p", "white", [(74, 24), (96, 57), (82, 52), (74, 64), (62, 54), (53, 58)]), ("p", "white", [(146, 58), (160, 76), (148, 74), (138, 80), (134, 74)])]),
    "moon": (2.2, (100, 100), [("e", "cream", (50, 50, 47, 47)), ("ie", "sand", (36, 40, 9, 9)), ("ie", "sand", (62, 62, 12, 12)), ("ie", "sand", (60, 28, 5, 5))]),
    "sun": (2.6, (120, 120), [("p", "gold", [(60 + (57 if i % 2 else 42) * math.cos(i * math.tau / 32), 60 + (57 if i % 2 else 42) * math.sin(i * math.tau / 32)) for i in range(32)]), ("e", "lit", (60, 60, 36, 36))]),
    "star": (1.4, (100, 100), [("p", "gold", [(50 + (47 if i % 2 == 0 else 19) * math.sin(i * math.pi / 5), 52 - (47 if i % 2 == 0 else 19) * math.cos(i * math.pi / 5)) for i in range(10)])]),
    "cloud": (1.6, (150, 80), [("s", "white", [(6, 70), (10, 42), (36, 36), (48, 10), (86, 6), (104, 30), (136, 34), (146, 66), (130, 76), (20, 76)])]),
    "world": (2.6, (110, 110), [("e", "sea", (55, 55, 52, 52)), ("s", "leaf", [(20, 30), (44, 14), (58, 28), (48, 48), (54, 66), (40, 88), (28, 66), (16, 52)]), ("s", "leaf", [(68, 26), (90, 34), (100, 58), (84, 74), (72, 54)])]),
    "shoes": (1.0, (120, 60), [("s", "red", [(6, 54), (6, 24), (26, 22), (36, 34), (58, 42), (58, 54)]), ("s", "red", [(62, 54), (62, 24), (82, 22), (92, 34), (114, 42), (114, 54)]), ("ir", "white", (6, 50, 58, 55)), ("ir", "white", (62, 50, 114, 55))]),
    "coin": (1.2, (90, 90), [("e", "gold", (45, 45, 43, 43)), ("e", (228, 186, 90), (45, 45, 33, 33)), ("s", "gold", [(45, 24), (52, 38), (66, 40), (56, 51), (58, 66), (45, 58), (32, 66), (34, 51), (24, 40), (38, 38)])]),
    "net": (1.8, (130, 90), [("l", "brown", [(4, 86), (52, 40)], 5), ("s", "sand", [(44, 40), (56, 12), (104, 10), (126, 40), (110, 76), (70, 74)]), *(("il", "brown", [(x, 14), (x + 6, 74)], 1.4) for x in range(56, 118, 12)), *(("il", "brown", [(50, y), (120, y)], 1.4) for y in range(24, 70, 12))]),
    "grave": (1.5, (80, 90), [("s", "grey", [(8, 88), (8, 28), (40, 4), (72, 28), (72, 88)]), ("il", "charcoal", [(24, 34), (56, 34)], 3), ("il", "charcoal", [(28, 46), (52, 46)], 3)]),
    "trophy": (1.7, (90, 104), [("l", "gold", [(18, 16), (4, 20), (10, 42), (28, 46)], 5), ("l", "gold", [(72, 16), (86, 20), (80, 42), (62, 46)], 5), ("s", "gold", [(16, 6), (74, 6), (68, 42), (52, 58), (38, 58), (22, 42)]), ("r", "gold", (40, 54, 50, 78)), ("r", "brown", (22, 78, 68, 100), 2)]),
    "flag": (3.0, (90, 130), [("r", "brown", (8, 2, 14, 129)), ("s", "red", [(14, 8), (44, 2), (60, 12), (86, 6), (86, 48), (60, 56), (44, 46), (14, 52)])]),
    # what people in stories do their work with, live by and leave behind
    "broom": (2.1, (60, 140), [("l", "wood", [(30, 3), (30, 92)], 5), ("s", "gold", [(22, 90), (38, 90), (52, 134), (30, 139), (8, 134)]), ("il", "red", [(20, 98), (40, 98)], 4), *(("il", "brown", [(30 + d * .35, 104), (30 + d, 134)], 1.6) for d in (-15, -7, 0, 7, 15))]),
    "shovel": (1.9, (56, 130), [("l", "wood", [(28, 8), (28, 88)], 5), ("l", "brown", [(18, 7), (38, 7)], 6), ("s", "grey", [(14, 84), (42, 84), (44, 108), (28, 128), (12, 108)])]),
    "hammer": (.9, (90, 100), [("l", "wood", [(45, 30), (45, 96)], 9), ("s", "charcoal", [(18, 12), (64, 12), (80, 24), (64, 32), (18, 32)])]),
    "axe": (1.6, (84, 120), [("l", "wood", [(40, 8), (40, 116)], 7), ("s", "grey", [(38, 14), (66, 6), (78, 28), (66, 48), (38, 38)])]),
    "basket": (.9, (110, 100), [("l", "wood", [(18, 48), (30, 12), (80, 12), (92, 48)], 5), ("s", "sand", [(8, 46), (102, 46), (90, 96), (20, 96)]), *(("il", "wood", [(14 + i * 3, 58 + i * 12), (96 - i * 3, 58 + i * 12)], 2.4) for i in range(3)), *(("il", "wood", [(x, 48), (x + (55 - x) * .14, 94)], 2) for x in (28, 46, 64, 82))]),
    "bucket": (.9, (90, 96), [("l", "charcoal", [(12, 34), (24, 6), (66, 6), (78, 34)], 3), ("s", "grey", [(8, 32), (82, 32), (70, 94), (20, 94)]), ("e", "pale", (45, 32, 37, 8)), ("il", "charcoal", [(14, 56), (76, 56)], 2.4)]),
    "lantern": (1.0, (70, 110), [("l", "charcoal", [(18, 28), (24, 6), (46, 6), (52, 28)], 3), ("s", "charcoal", [(14, 30), (56, 30), (48, 18), (22, 18)]), ("r", "lit", (16, 30, 54, 90), 3), ("s", "orange", [(35, 44), (43, 66), (35, 80), (27, 66)]), ("r", "charcoal", (12, 88, 58, 104), 2), ("il", "charcoal", [(35, 30), (35, 42)], 2)]),
    "hat": (.6, (110, 62), [("s", "charcoal", [(28, 46), (30, 14), (52, 6), (80, 12), (84, 46)]), ("e", "charcoal", (55, 48, 52, 11)), ("ip", "oxblood", [(28, 34), (83, 34), (84, 43), (28, 43)])]),
    "drum": (1.0, (110, 96), [("s", "red", [(8, 26), (102, 26), (96, 84), (14, 84)]), ("e", "cream", (55, 26, 47, 14)), ("e", "red", (55, 84, 41, 10)), *(("il", "gold", [(12 + i * 21.5, 34), (22 + i * 21.5, 86), (33 + i * 21.5, 38)], 2.6) for i in range(4))]),
    "violin": (1.2, (60, 136), [("r", "black", (27, 4, 33, 70)), ("s", "brown", [(24, 2), (36, 2), (38, 14), (22, 14)]), ("s", "orange", [(30, 56), (48, 66), (42, 86), (54, 112), (30, 134), (6, 112), (18, 86), (12, 66)]), ("il", "black", [(28, 62), (28, 118)], 1.2), ("il", "black", [(32, 62), (32, 118)], 1.2), ("ir", "black", (22, 112, 38, 117))]),
    "bell": (.8, (90, 96), [("e", "gold", (45, 86, 9, 8)), ("s", "gold", [(36, 10), (54, 10), (68, 40), (72, 66), (86, 82), (4, 82), (18, 66), (22, 40)]), ("e", "wood", (45, 9, 9, 7)), ("il", "wood", [(16, 70), (74, 70)], 2.6)]),
    "telescope": (2.0, (120, 124), [("l", "wood", [(60, 60), (30, 122)], 5), ("l", "wood", [(60, 60), (92, 122)], 5), ("l", "brown", [(60, 60), (60, 122)], 5), ("p", "navy", [(12, 62), (98, 12), (108, 32), (22, 78)]), ("p", "gold", [(94, 8), (104, 4), (116, 30), (106, 36)]), ("p", "gold", [(6, 66), (14, 62), (24, 78), (16, 82)])]),
    "brush": (.8, (50, 110), [("l", "red", [(25, 4), (25, 66)], 7), ("r", "grey", (18, 62, 32, 80)), ("s", "blue", [(16, 78), (34, 78), (30, 96), (25, 108), (20, 96)])]),
    "pen": (.7, (44, 104), [("r", "navy", (15, 4, 29, 70), 5), ("p", "gold", [(15, 70), (29, 70), (22, 100)]), ("il", "gold", [(15, 24), (29, 24)], 3)]),
    "scissors": (.8, (80, 104), [("p", "grey", [(34, 4), (44, 56), (36, 60)]), ("p", "grey", [(48, 4), (44, 60), (36, 56)]), ("l", "red", [(38, 58), (20, 72), (16, 90), (32, 96), (38, 78), (40, 60)], 6), ("l", "red", [(42, 58), (60, 72), (64, 90), (48, 96), (42, 78), (40, 60)], 6)]),
    "rope": (.7, (110, 80), [("e", "sand", (52, 50, 46, 26)), ("e", "wood", (52, 48, 32, 17)), ("e", "sand", (52, 46, 28, 14)), ("e", "brown", (52, 45, 14, 6)), ("l", "sand", [(94, 52), (104, 66), (98, 78)], 7)]),
    "feather": (.8, (50, 116), [("s", "pale", [(28, 4), (42, 30), (38, 70), (26, 92), (12, 66), (12, 28)]), ("il", "grey", [(28, 8), (26, 60), (22, 114)], 2.4), *(("il", "grey", [(27, y), (15, y - 10)], 1.4) for y in (40, 56, 72)), *(("il", "grey", [(27, y), (39, y - 12)], 1.4) for y in (36, 52, 68))]),
    "leaf": (.6, (80, 90), [("s", "orange", [(40, 4), (70, 34), (60, 62), (40, 74), (20, 62), (10, 34)]), ("il", "wood", [(40, 10), (40, 88)], 3), *(("il", "wood", [(40, y), (40 + d, y - 14)], 1.8) for y in (36, 54) for d in (-18, 18))]),
    "seed": (.4, (60, 60), [("s", "wood", [(30, 4), (50, 30), (44, 54), (16, 54), (10, 30)]), ("il", "brown", [(30, 14), (34, 34), (30, 50)], 2.4)]),
    "egg": (.6, (70, 90), [("s", "cream", [(35, 3), (56, 28), (66, 58), (52, 84), (18, 84), (4, 58), (14, 28)]), *(("ie", "wood", (x, y, 3, 2.6)) for x, y in ((26, 40), (46, 52), (30, 66), (42, 30)))]),
    "nest": (.8, (130, 74), [("s", "pale", [(40, 38), (46, 12), (60, 12), (66, 38)]), ("s", "cream", [(62, 38), (68, 8), (84, 8), (90, 38)]), ("s", "wood", [(4, 34), (30, 26), (100, 26), (126, 34), (104, 70), (26, 70)]), *(("il", "brown", [(10 + i * 14, 38 + i % 3 * 7), (44 + i * 13, 42 + (i + 1) % 3 * 8)], 2.2) for i in range(6))]),
    "beehive": (1.9, (110, 118), [("r", "wood", (18, 100, 92, 112), 2), ("s", "gold", [(16, 102), (8, 76), (18, 44), (38, 14), (55, 4), (72, 14), (92, 44), (102, 76), (94, 102)]), *(("il", "wood", [(q, y), (110 - q, y)], 3) for q, y in ((36, 22), (22, 42), (14, 62), (11, 82))), ("e", "black", (55, 84, 10, 9))]),
    "cage": (1.6, (90, 116), [("e", "gold", (45, 8, 7, 6)), ("s", "cream", [(8, 104), (8, 46), (24, 18), (66, 18), (82, 46), (82, 104)]), *(("il", "gold", [(x, 104), (x, 46), (45 + (x - 45) * .5, 18)], 2.6) for x in (10, 24, 38, 52, 66, 80)), ("r", "wood", (4, 100, 86, 114), 2)]),
    "cradle": (1.3, (140, 100), [("s", "wood", [(6, 30), (28, 40), (112, 40), (134, 22), (122, 78), (18, 78)]), ("s", "pale", [(24, 42), (44, 26), (100, 28), (114, 42)]), ("l", "brown", [(10, 82), (40, 94), (100, 94), (130, 82)], 6), ("il", "gold", [(24, 58), (116, 58)], 3)]),
    "wheelchair": (2.0, (110, 116), [("l", "charcoal", [(22, 10), (32, 62), (78, 62), (86, 100), (102, 100)], 5), ("s", "navy", [(26, 18), (38, 18), (44, 64), (32, 64)]), ("r", "navy", (32, 56, 80, 66), 2), ("e", "black", (44, 82, 31, 31)), ("e", "pale", (44, 82, 25, 25)), *(("il", "charcoal", [(44 - 25 * math.cos(q), 82 - 25 * math.sin(q)), (44 + 25 * math.cos(q), 82 + 25 * math.sin(q))], 1.8) for q in (0, .79, 1.57, 2.36)), ("e", "black", (88, 104, 10, 10))]),
    "counter": (1.55, (170, 92), [("s", "wood", [(2, 6), (168, 6), (168, 20), (2, 20)]), ("r", "teal", (8, 18, 162, 90), 1), *(("ir", "navy", (18 + i * 48, 30, 54 + i * 48, 80)) for i in range(3))]),
    "stairs": (3.4, (150, 124), [("p", "wood", [(2, 123), (2, 104), (30, 104), (30, 84), (58, 84), (58, 64), (86, 64), (86, 44), (114, 44), (114, 24), (148, 24), (148, 123)]), *(("r", "brown", (2 + i * 28, 100 - i * 20, 33 + i * 28, 106 - i * 20)) for i in range(5)), ("l", "brown", [(12, 70), (134, 4)], 5), *(("l", "brown", [(16 + i * 28, 102 - i * 20), (16 + i * 28, 70 - i * 15)], 3) for i in range(5))]),
    "barn": (3.8, (140, 118), [("r", "red", (14, 48, 126, 117), 1), ("p", "charcoal", [(4, 54), (24, 20), (70, 3), (116, 20), (136, 54)]), ("p", "red", [(20, 52), (32, 27), (70, 13), (108, 27), (120, 52)]), ("r", "white", (46, 66, 94, 117)), ("r", "red", (49, 69, 91, 117)), ("il", "white", [(49, 69), (91, 117)], 3), ("il", "white", [(91, 69), (49, 117)], 3), ("r", "lit", (60, 32, 80, 50), 1)]),
    "tractor": (2.5, (150, 116), [("r", "charcoal", (104, 20, 110, 50)), ("r", "leaf", (66, 48, 136, 82), 4), ("p", "leaf", [(22, 8), (74, 8), (78, 52), (74, 84), (18, 84)]), ("p", "pale", [(30, 16), (66, 16), (69, 48), (28, 48)]), *wheels((42, 82), r=32), *wheels((120, 96), r=19)]),
    "cart": (1.9, (150, 92), [("l", "brown", [(112, 50), (148, 44)], 5), ("p", "wood", [(6, 18), (120, 18), (112, 60), (14, 60)]), ("il", "brown", [(9, 32), (117, 32)], 2.4), ("il", "brown", [(12, 46), (114, 46)], 2.4), *wheels((60, 66), r=24)]),
    "sledge": (.9, (150, 60), [("l", "oxblood", [(8, 54), (118, 54), (140, 40), (134, 20)], 5), ("r", "wood", (14, 24, 122, 34), 2), *(("l", "brown", [(x, 34), (x, 53)], 4) for x in (28, 66, 104))]),
    "swing": (3.4, (110, 126), [("l", "wood", [(16, 6), (4, 124)], 6), ("l", "wood", [(94, 6), (106, 124)], 6), ("l", "brown", [(8, 7), (102, 7)], 7), ("l", "charcoal", [(38, 9), (38, 92)], 2.4), ("l", "charcoal", [(72, 9), (72, 92)], 2.4), ("r", "red", (32, 90, 78, 97), 1)]),
    "fountain": (2.6, (140, 120), [("s", "pale", [(66, 44), (52, 14), (30, 30), (26, 60), (38, 30), (54, 22), (70, 6), (86, 22), (102, 30), (114, 60), (110, 30), (88, 14), (74, 44)]), ("r", "grey", (62, 40, 78, 100)), ("s", "grey", [(34, 56), (106, 56), (92, 72), (48, 72)]), ("e", "blue", (70, 56, 34, 6)), ("s", "grey", [(6, 92), (134, 92), (124, 118), (16, 118)]), ("e", "blue", (70, 92, 62, 9))]),
    "statue": (4.0, (80, 130), [("r", "grey", (10, 100, 70, 129), 1), ("s", "pale", [(26, 100), (28, 52), (24, 36), (40, 28), (56, 36), (52, 52), (56, 100)]), ("l", "pale", [(54, 38), (70, 12)], 7), ("e", "pale", (40, 18, 11, 13)), ("ir", "charcoal", (22, 110, 58, 120))]),
    "anchor": (1.9, (100, 116), [("e", "charcoal", (50, 14, 11, 11)), ("e", "pale", (50, 14, 5, 5)), ("r", "charcoal", (45, 22, 55, 106)), ("l", "charcoal", [(28, 38), (72, 38)], 7), ("l", "charcoal", [(10, 72), (20, 98), (50, 108), (80, 98), (90, 72)], 8), ("p", "charcoal", [(2, 78), (12, 62), (22, 80)]), ("p", "charcoal", [(78, 80), (88, 62), (98, 78)])]),
    "newspaper": (.8, (100, 84), [("p", "newsprint", [(4, 8), (92, 3), (96, 78), (8, 82)]), ("ir", "charcoal", (14, 14, 84, 24)), ("ir", "grey", (14, 32, 46, 56)), *(("il", "grey", [(52, 34 + i * 7), (84, 33 + i * 7)], 2) for i in range(4)), *(("il", "grey", [(14, 63 + i * 7), (84, 61 + i * 7)], 2) for i in range(2))]),
    "medicine": (.6, (60, 92), [("r", "white", (18, 4, 42, 22), 2), ("r", "orange", (10, 20, 50, 90), 6), ("r", "white", (10, 40, 50, 74)), ("ir", "red", (26, 46, 34, 68)), ("ir", "red", (19, 53, 41, 61))]),
    "mask": (.6, (90, 90), [("s", "white", [(8, 12), (45, 4), (82, 12), (76, 56), (45, 86), (14, 56)]), ("is", "black", [(20, 34), (30, 26), (40, 36), (30, 40)]), ("is", "black", [(50, 36), (60, 26), (70, 34), (60, 40)]), ("is", "red", [(28, 56), (45, 62), (62, 56), (45, 74)])]),
    "volcano": (4.4, (170, 124), [("s", "orange", [(66, 30), (60, 8), (76, 18), (86, 1), (94, 18), (112, 8), (104, 30)]), ("p", "brown", [(4, 123), (62, 28), (108, 28), (166, 123)]), ("s", "red", [(70, 28), (102, 28), (98, 58), (106, 88), (90, 70), (82, 98), (78, 64), (68, 76)])]),
    "cave": (3.4, (170, 112), [("s", "grey", [(4, 111), (10, 54), (44, 14), (96, 4), (142, 28), (166, 80), (166, 111)]), ("s", "black", [(50, 111), (54, 66), (84, 44), (114, 62), (122, 111)]), ("il", "charcoal", [(24, 66), (40, 44)], 3), ("il", "charcoal", [(134, 50), (146, 74)], 3)]),
}
SMALL = {"broom", "shovel", "hammer", "axe", "basket", "bucket", "lantern", "hat", "drum", "violin", "bell", "brush", "pen", "scissors", "rope", "feather", "leaf", "seed", "egg", "nest", "newspaper", "medicine", "mask", "key", "letter", "book", "cup", "bowl", "bread", "bottle", "apple", "jar", "ball", "bear toy", "phone", "ring", "photo", "map", "heart", "crown", "coin", "flower", "camera", "gift", "box", "cake", "shoes", "candle", "bag", "radio", "sword", "net", "star", "trophy", "balloon toy", "umbrella", "guitar", "suitcase"}   # can be held in a hand
RIDES = {"car", "van", "bus", "truck", "bicycle", "train", "boat", "ship", "plane", "rocket", "tractor"}; LOFTY = {"moon", "sun", "star", "cloud", "kite", "plane", "balloon toy", "world"}
SEATS = {"wheelchair": .47, "swing": .24, "chair": .50, "sofa": .52, "bench": .42, "bed": .50}   # where one sits, in parts of the height


def thing(a, seed):
    _, size, m = THINGS[a["look"]]; return shade(cut(size, m, seed, k=S if size[1] < 116 else 4.4), a)


PAPERS = {"cut-person": person, "cut-animal": animal, "cut-thing": thing}


@functools.lru_cache(None)
def size_of(look):
    """How wide and how tall a thing stands."""
    if look in THINGS: h, (w, t), _ = THINGS[look]; return h * w / t, h
    if look in BUILD: h = BUILD[look][0]; return h * .42, h
    if look in BEASTS: h = BEASTS[look][0]; return h * (BEASTS[look][3] + .75), h * (1.35 + BEASTS[look][5])
    if look in WINGS: h = WINGS[look][0]; return h * 1.5, h * 1.2
    h = FINS[look][0]; return h * 2.3, h
