"""Makes the paper: scanned stocks, torn edges, die-cut pictures, typed records, maps and lettering."""
import math
import random
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
FONTS, SCANS = HERE / "assets/fonts", HERE / "assets/scans"
INK = (34, 29, 26)
RED = (168, 32, 26)
TINTS = {"cream": (226, 209, 174), "kraft": (183, 142, 98), "newsprint": (212, 198, 170), "oxblood": (132, 38, 34), "teal": (44, 92, 96),
         "mustard": (196, 140, 50), "navy": (38, 52, 78), "bone": (232, 221, 194), "sage": (128, 142, 112), "charcoal": (48, 46, 46), "rose": (206, 128, 112)}


SPARE = "₦₹₩₽"   # signs most of the faces lack, taken from one that has them


class Face(ImageFont.FreeTypeFont):
    def runs(self, text): return [(q, self.spare if q[0] in SPARE else self) for q in re.findall(f"[{SPARE}]+|[^{SPARE}]+", text)]
    def getlength(self, text, *a, **k):
        if self.spare is None or not any(c in SPARE for c in text): return super().getlength(text, *a, **k)
        return sum(f.getlength(q, *a, **k) for q, f in self.runs(text))


class Pen(ImageDraw.ImageDraw):
    def text(self, xy, text, fill=None, font=None, anchor=None, *more, **k):
        if more or not getattr(font, "spare", None) or "\n" in text or not any(c in SPARE for c in text): return super().text(xy, text, fill, font, anchor, *more, **k)
        anchor = anchor or "la"
        x, y = xy; up, down = font.getmetrics(); x -= font.getlength(text) * {"l": 0, "m": .5, "r": 1}[anchor[0]]; y += {"a": up, "t": up, "m": (up - down) / 2, "s": 0, "b": -down, "d": -down}[anchor[1]]
        for q, f in font.runs(text): super().text((x, y), q, fill=fill, font=f, anchor="ls", **k); x += f.getlength(q)


def font(name, size):
    face = lambda n, z: ImageFont.truetype(str(sorted(FONTS.glob(n + "*"))[0]), int(z)); f = face(name, size); f.__class__ = Face; f.spare = None if name in ("AlfaSlabOne", "Anton") else face("AlfaSlabOne", size * .84)
    return f


def noise(h, w, cell, seed, octaves=4):
    r = np.random.default_rng(seed); out = np.zeros((h, w), "f4"); a = 1.0
    for _ in range(octaves):
        g = r.normal(size=(max(2, int(h / cell) + 3), max(2, int(w / cell) + 3))).astype("f4")
        out += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); a *= .5; cell = max(cell / 2, 1.5)
    return out / 1.6


def scan(name, h, w, seed=0):
    img = cv2.imread(str(SCANS / (name + ".jpg")))[..., ::-1]
    k = max(h / img.shape[0], w / img.shape[1], .5)
    img = cv2.resize(img, None, fx=k * 1.02, fy=k * 1.02, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    if seed & 1: img = img[:, ::-1]
    if seed & 2: img = img[::-1]
    return img[:h, :w].astype("f4") / 255


def paper(w, h, tint="cream", seed=0, wear=1.0, surface="paper"):
    """Bare stock: scanned grain, uneven ageing, foxing and handling creases."""
    grain = scan(surface, h, w, seed); grain = grain / grain.mean((0, 1))
    c = np.array(TINTS.get(tint, tint), "f4") / 255 * grain ** .9
    age = noise(h, w, max(w, h) / 3, seed + 1); c *= 1 + .035 * wear * age[..., None]
    yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / min(w, h)
    burn = np.exp(-np.maximum(edge + .02 * noise(h, w, 90, seed + 2), 0) * 13) * .26 * wear
    c = c * (1 - burn[..., None] * np.array([.55, .85, 1.2], "f4"))
    r = random.Random(seed)
    for _ in range(int(26 * wear)):
        x, y, s = r.randrange(w), r.randrange(h), r.uniform(1.5, 7) * max(w, h) / 1600
        a = r.uniform(.05, .2); x0, x1, y0, y1 = int(max(x - 4 * s, 0)), int(x + 4 * s + 1), int(max(y - 4 * s, 0)), int(y + 4 * s + 1)
        g = np.exp(-((xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2) / (2 * s * s))[..., None] * a
        c[y0:y1, x0:x1] *= 1 - g * np.array([.4, .75, 1.0], "f4")
    for _ in range(int(3 * wear)):
        a = r.uniform(0, math.pi); d = (xx - r.uniform(.1, .9) * w) * math.sin(a) - (yy - r.uniform(.1, .9) * h) * math.cos(a) + 9 * noise(h, w, 160, r.randrange(9999), 2)
        c *= 1 + (.05 * np.exp(-((d - 1.6) / 1.5) ** 2) - .075 * np.exp(-((d + 1.2) / 1.7) ** 2))[..., None]
    return np.clip(c, 0, 1)


def tear(rgb, seed=0, sides="tblr", rough=1.0, art=None):
    """Rip the named sides: the coloured face stops short and shows the pale fibre underneath."""
    h, w = rgb.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype("f4"); s = max(w, h) / 1600 * rough
    d = np.full((h, w), 1e4, "f4")
    for k, v in (("t", yy), ("b", h - 1 - yy), ("l", xx), ("r", w - 1 - xx)):
        d = np.minimum(d, v - 30 * s if k in sides else v + 26 * s)
    n = noise(h, w, 130 * s + 8, seed + 5, 6) * 13 * s
    outer = d + n; inner = outer - 15 * s - 9 * s * np.maximum(noise(h, w, 60 * s + 4, seed + 6, 5) + .35, 0)
    fibre = np.clip(.90 + .05 * noise(h, w, 4, seed + 7, 2), 0, 1)[..., None] * np.array([1, .975, .93], "f4")
    k = np.clip(inner / (1.6 * s + .4) + .5, 0, 1)[..., None]
    rgb = fibre * (1 - k) + rgb * k
    return pack(rgb, np.clip(outer + .5, 0, 1))


def pack(rgb, a):
    return np.dstack([np.clip(rgb * 255, 0, 255), np.clip(a * 255, 0, 255)]).astype("u1")


def lift(path, most=1300, clear=False):
    """Take the green backing off a picture, leaving its whole frame. `clear` things let what is behind them show."""
    c = cv2.imread(str(path))[..., ::-1]; k = most / max(c.shape[:2])
    if k < 1: c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    c = c.astype("f4") / 255; raw = c.copy(); g = c[..., 1] - np.maximum(c[..., 0], c[..., 2]); back = float(np.clip(np.median(np.concatenate([g[:4].ravel(), g[-4:].ravel(), g[:, :4].ravel(), g[:, -4:].ravel()])), .2, 1))
    a = np.clip((.66 * back - g) / (.44 * back), 0, 1); lim = np.maximum(c[..., 0], c[..., 2]) + .02
    c[..., 1] = np.where((a < 1) | (cv2.erode(a, np.ones((5, 5))) < 1), np.minimum(c[..., 1], lim), c[..., 1])
    n, lab, st, _ = cv2.connectedComponentsWithStats((a < .7).astype("u1")); h, w = a.shape; tint = raw.max(2) - raw.min(2); ink = (tint[a > .95] > .3).mean() < .05 if (a > .95).any() else True   # an engraving has no green of its own
    for i in range(1, n):  # something green in the thing itself, such as a lamp or a button, is not the backing showing through
        x, y, wide, tall, size = st[i]
        if ink or clear or size < 60 or size > .05 * h * w or x == 0 or y == 0 or x + wide == w or y + tall == h: continue
        own = np.median(raw[lab == i], 0)
        if max(own[0], own[2]) > .15 and own[1] < .9: m = cv2.dilate((lab == i).astype("u1"), np.ones((7, 7))) > 0; a[m] = 1; c[m] = raw[m]
    a = a * islands(a > .5, 220)
    if not clear: return np.dstack([c, a])
    glass = seen_through(raw, back) * a; glass = cv2.GaussianBlur(glass * (islands(glass > .4, 1500) > 0), (0, 0), 1.5)[..., None]
    share = np.clip((raw[..., 1] - np.maximum(raw[..., 0], raw[..., 2])) / back, 0, .85)[..., None]; pane = np.clip((raw - share * np.array([0, back, 0], "f4")) / (1 - share), 0, 1); pane[..., 1] = np.minimum(pane[..., 1], np.maximum(pane[..., 0], pane[..., 2]) + .02)
    return np.dstack([c * (1 - glass) + pane * glass, a * (1 - .8 * share[..., 0] * glass[..., 0])]).astype("f4")


def seen_through(c, back=1.0):
    """How surely each part is green backing showing through glass or water: its own hue, only darker. Leaves and banknotes lean to red or blue."""
    top, low = np.maximum(c[..., 0], c[..., 2]), np.minimum(c[..., 0], c[..., 2]); e = (c[..., 1] - top) / back
    return np.clip((e - .07) / .07, 0, 1) * np.clip(1.6 - (top - low) / (c[..., 1] - top + .01) / .5, 0, 1)


def islands(m, least):
    """The connected parts of a mask that are big enough to matter, slightly grown."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype("u1"))
    return cv2.dilate(np.isin(lab, [i for i in range(1, n) if st[i, 4] > least]).astype("u1"), np.ones((3, 3)))


def within(img, w, h):
    """The whole of a cut-out at the largest size that fits, with nothing around it."""
    k = min(w / img.shape[1], h / img.shape[0]); q = cv2.resize(img, (max(round(img.shape[1] * k), 1), max(round(img.shape[0] * k), 1)), interpolation=cv2.INTER_AREA); y, x = h - q.shape[0], w - q.shape[1]
    return cv2.copyMakeBorder(q, y // 2, y - y // 2, x // 2, x - x // 2, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))


def around(*sheets):
    """Crop pictures that share a frame by the same amount, so they still line up."""
    ys, xs = np.where(np.max([q[..., 3] for q in sheets], 0) > .3)
    return [q[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for q in sheets]


def key(path, most=1300): return around(lift(path, most))[0]


def cover(img, w, h):
    """Scale a picture to fill w x h without stretching it, trimming what hangs over."""
    k = max(w / img.shape[1], h / img.shape[0]); img = cv2.resize(img, (max(w, round(img.shape[1] * k)), max(h, round(img.shape[0] * k))), interpolation=cv2.INTER_AREA); y, x = (img.shape[0] - h) // 2, (img.shape[1] - w) // 2
    return img[y:y + h, x:x + w]


def differs(a, b):
    """Where two versions of one picture really differ, ignoring line work that was merely redrawn. Second result: the other version, lined up."""
    b = cover(b, *a.shape[1::-1]); over = lambda q: (q[..., :3].mean(2) * q[..., 3] + .5 * (1 - q[..., 3])).astype("f4")
    try:
        _, m = cv2.findTransformECC(cv2.GaussianBlur(over(a), (0, 0), 3), cv2.GaussianBlur(over(b), (0, 0), 3), np.eye(2, 3, dtype="f4"), cv2.MOTION_AFFINE, (3, 40, 1e-5), None, 5)
        if np.abs(m - np.eye(2, 3)).max(0)[:2].max() < .06: b = cv2.warpAffine(b, m, a.shape[1::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    except cv2.error: pass
    w = a.shape[1] / 1250; soft = lambda q: cv2.GaussianBlur(q, (0, 0), 7 * w); flat = lambda q: np.dstack([q[..., :3] * q[..., 3:] + .5 * (1 - q[..., 3:]), q[..., 3]])
    d = np.abs(soft(flat(a)) - soft(flat(b))).max(2); m = islands(d > .085, 900 * w * w).astype("f4")
    return np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((int(25 * w) | 1,) * 2)), (0, 0), 5 * w), 0, 1)[..., None], b


def posed(first, others):
    """Poses of one picture. Only what moved is taken from each, so the rest holds perfectly still."""
    made = []
    for o in others:
        m, o = differs(first, o)
        if .0008 < m.mean() / max(first[..., 3].mean(), .01) < .75: made.append(first * (1 - m) + o * m)
    return made


def undone(before, after):
    """Split a change into what stayed and the piece that came away (None when nothing did)."""
    m, after = differs(before, after); after = before * (1 - m) + after * m; gone = islands((before[..., 3] - after[..., 3] > .5), 500)
    n, lab = cv2.connectedComponents((m[..., 0] > .5).astype("u1")); hit = [i for i in range(1, n) if (gone[lab == i] > 0).sum() > 400]
    if not hit: return after, None
    if gone.sum() > .22 * (before[..., 3] > .5).sum(): return after, None  # too much is different for one piece to have come away
    d = np.abs(cv2.GaussianBlur(before, (0, 0), 1.5) - cv2.GaussianBlur(after, (0, 0), 1.5)).max(2); part = islands(np.isin(lab, hit) & (d > .10) & (before[..., 3] > .5), 300); part = cv2.morphologyEx(part, cv2.MORPH_CLOSE, np.ones((9, 9), "u1")).astype("f4")
    if part.sum() > .30 * (before[..., 3] > .5).sum(): return after, None
    piece = before.copy(); piece[..., 3] *= np.clip(cv2.GaussianBlur(part, (0, 0), 1), 0, 1); return after, piece


def trimmed(rgba, seed=0, medium="engraving", border=None):
    """Scissor a picture out of its sheet, leaving the pale paper margin a hand leaves. Photographed props keep no margin."""
    h, w = rgba.shape[:2]; b = int((.017 if medium == "engraving" else .009 if border is None else border) * max(w, h)) + 1
    if border == 0: return pack(rgba[..., :3], rgba[..., 3])
    p = b * 3; c = cv2.copyMakeBorder(rgba, p, p, p, p, cv2.BORDER_CONSTANT); h, w = c.shape[:2]
    solid = (c[..., 3] > .4).astype("u1"); solid = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (b * 2 + 1,) * 2))
    d = cv2.GaussianBlur(cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5), (0, 0), b * .45)
    out = np.clip(b * (1 + .22 * noise(h, w, 70, seed, 2)) - d + .5, 0, 1)
    stock = paper(w, h, "bone", seed, .3); a = c[..., 3:4]
    art = c[..., :3]
    if medium == "engraving":
        art = art * (.45 + .55 * stock / stock.mean((0, 1)))
    return pack(art * a + stock * (1 - a), out)


def mark(rgb, mask, ink=INK, strength=.93, seed=0, bite=.35):
    """Press ink into paper: uneven, broken where the fibre is high."""
    h, w = mask.shape; grit = np.clip(1 + bite * noise(h, w, 3, seed, 2) + bite * .6 * noise(h, w, 50, seed + 1, 2), .25, 1.05)
    a = np.clip(mask * strength * grit, 0, 1)[..., None]
    return rgb * (1 - a) + rgb * (np.array(ink, "f4") / 255 * .9 + .03) * a * .55 + np.array(ink, "f4") / 255 * a * .45


def letters(w, h, draw):
    im = Image.new("L", (w, h)); draw(Pen(im)); return np.asarray(im, "f4") / 255


def fit(text, name, width, size):
    while size > 12 and font(name, size).getlength(text) > width: size -= 2
    return font(name, size)


def wrapped(lines, key=""):
    """A sentence is typed over several lines, never shrunk to fit one; the words to be ringed stay together."""
    if max(map(len, lines), default=0) <= 34: return lines
    made = []; long = max(26 if sum(map(len, lines)) < 190 else 40, min(len(key), 48))
    for line in lines:
        hit = re.search(re.escape(key), line, re.I) if key else None; i = hit.start() if hit else -1; words = [(q.start(), q[0]) for q in re.finditer(r"\S+", line)]; row = ""
        if i >= 0 and len(key) <= long: ringed = [q for at, q in words if at < i + len(key) and at + len(q) > i]; first = next(n for n, (at, q) in enumerate(words) if at + len(q) > i); words[first:first + len(ringed)] = [(i, " ".join(ringed))]
        for _, q in words:
            if row and len(row) + 1 + len(q) > long: made.append(row); row = q
            else: row = f"{row} {q}".strip()
        made.append(row)
    return made


def record(title, lines, key_line="", seed=0, w=1150, h=None):
    """A typed record with a letterhead rule. Returns the sheet and where the key line sits (x, y, w, h as fractions)."""
    lines = wrapped([*lines][:8], key_line); r = random.Random(seed); size = 118 if len(lines) < 3 else 74 if len(lines) < 5 else 54 if len(lines) < 9 else 42; h = h or int(max(400 + len(lines) * size * 1.85, w * .62)); c = paper(w, h, "cream", seed, 1.1); spot = None; m = int(w * .10)
    f = fit(title.upper(), "LibreCaslonText-Bold", w - 2 * m, 66)
    c = mark(c, letters(w, h, lambda d: (d.text((m, 96), title.upper(), fill=255, font=f), title and d.rectangle((m, 196, w - m, 200), fill=255), title and d.rectangle((m, 206, w - m, 208), fill=255))), seed=seed)
    im = Image.new("L", (w, h)); d = Pen(im); y = (200 if title else 90) + size * .9
    for line in lines:
        g = fit(line, "SpecialElite", w - 2 * m, size); x = m
        for ch in line:
            d.text((x, y + r.uniform(-1.4, 1.4)), ch, fill=r.randrange(185, 256), font=g); x += g.getlength(ch)
        if key_line and (key_line.lower() in line.lower() or line.lower() in key_line.lower()):
            spot = (m / w, y / h, (x - m) / w, g.size / h)
        y += size * 1.85
    c = mark(c, np.asarray(im, "f4") / 255, seed=seed + 3, bite=.2)   # worn, but every letter is there
    return c, spot


def press(text, ink=RED, seed=0, face="Anton", w=1100):
    """A rubber stamp impression, on nothing."""
    f = font(face, 190); tw = int(f.getlength(text.upper())); W, H = tw + 150, 330
    a = letters(W, H, lambda d: (d.text((W / 2, H / 2), text.upper(), fill=255, font=f, anchor="mm"), d.rounded_rectangle((12, 12, W - 12, H - 12), 22, outline=255, width=13), d.rounded_rectangle((34, 34, W - 34, H - 34), 12, outline=255, width=4)))
    a = a * np.clip(.92 + .5 * noise(H, W, 5, seed, 3) + .35 * noise(H, W, 120, seed + 1, 2), 0, 1)
    return pack(np.ones((H, W, 3), "f4") * np.array(ink) / 255, a * .9)


FACES = ("AbrilFatface", "Anton", "AlfaSlabOne", "LibreCaslonText-Bold", "Rye", "UnifrakturCook", "OldStandard-Bold", "SpecialElite")
CLIPS = (("bone", INK), ("oxblood", (240, 230, 208)), ("charcoal", (238, 230, 212)), ("mustard", INK), ("newsprint", RED), ("newsprint", INK), ("teal", (238, 230, 212)), ("bone", RED))


def clipping(ch, seed):
    """One letter cut out of some magazine."""
    r = random.Random(seed); tint, ink = CLIPS[r.randrange(len(CLIPS))]; f = font(FACES[r.randrange(len(FACES) - (1 if ch.isdigit() else 0))] if not ch.isdigit() else r.choice(FACES[:4]), 250)
    b = f.getbbox(ch); w, h = b[2] - b[0] + r.randrange(56, 96), b[3] - b[1] + r.randrange(60, 104)
    c = mark(paper(w, h, tint, seed, .7), letters(w, h, lambda d: d.text(((w - b[2] - b[0]) / 2, (h - b[3] - b[1]) / 2), ch, fill=255, font=f)), ink, .97, seed, .2)
    j = lambda: r.uniform(0, 15); q = np.array([[j(), j()], [w - j(), j()], [w - j(), h - j()], [j(), h - j()]], "f4")
    m = np.zeros((h, w), "u1"); cv2.fillConvexPoly(m, (q * 16).astype("i4"), 255, cv2.LINE_AA, 4)
    return pack(c, m / 255.0)


def strip(text, seed=0, face="AbrilFatface", tint="bone", ink=INK, size=170, over=None):
    """Words printed on a ripped strip, long enough to hide the amount it is laid `over` on an account."""
    f = font(face, size); w, h = max(int(f.getlength(text) + .5 * size + 90), int(font("AbrilFatface", 132).getlength(over or "") * 1.44) + 95 if over else 0), int(size * 1.2 + 100)   # the tear takes as much from small words as from large ones
    c = mark(paper(w, h, tint, seed, .6), letters(w, h, lambda d: d.text((w / 2, h / 2), text, fill=255, font=f, anchor="mm")), ink, .96, seed)
    return tear(c, seed, "tblr", 1.0)


def hiding(kind, seed=0):
    """What a thing is hidden under: a plain sheet, the back of a sealed envelope, or a censor's bar."""
    if kind == "black bar": return tear(paper(1000, 230, (22, 21, 20), seed, .5), seed, "tblr", .5)
    w, h = 1150, 900; c = paper(w, h, "bone" if kind == "paper" else "kraft", seed, 1.0)
    if kind == "envelope":
        m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m); d.line([(0, 0), (w / 2, h * .56), (w, 0)], fill=255, width=9, joint="curve"); d.line([(0, h), (w * .42, h * .48)], fill=120, width=5); d.line([(w, h), (w * .58, h * .48)], fill=120, width=5)
        k = cv2.GaussianBlur(np.asarray(m, "f4") / 255, (0, 0), 4)[..., None]; low = np.roll(k, 9, 0); c = c * (1 - .42 * k) + .05 * low
    return tear(c, seed, "tblr", .5)


def caption(text, seed=0, face="LibreCaslonText-Bold", tint="bone"):
    """A small label, on two lines when it is long, so that it stays large enough to read."""
    words = text.split(); rows = [text]
    if len(text) > 16 and len(words) > 1: k = min(range(1, len(words)), key=lambda k: max(len(" ".join(words[:k])), len(" ".join(words[k:])))); rows = [" ".join(words[:k]), " ".join(words[k:])]
    f = font(face, 96); w, h = int(max(f.getlength(r) for r in rows)) + 90, 112 * len(rows) + 50
    c = mark(paper(w, h, tint, seed, .6), letters(w, h, lambda d: [d.text((w / 2, 25 + 112 * (i + .5)), r, fill=255, font=f, anchor="mm") for i, r in enumerate(rows)]), INK, .96, seed)
    return tear(c, seed, "tblr", 1.0)


def docket(text, seed=0):
    """A figure stamped on a slip of its own, so that it reads on top of anything."""
    ink = press(text, seed=seed).astype("f4") / 255; h, w = ink.shape[:2]; a = ink[..., 3:]; sheet = paper(w + 80, h + 80, "bone", seed, .6); sheet[40:40 + h, 40:40 + w] = sheet[40:40 + h, 40:40 + w] * (1 - a) + ink[..., :3] * a
    return tear(sheet, seed, "tblr", 1.0)


def stacked(name):
    """A long name on two lines, so that it stays large enough to read."""
    name = name or ""; cuts = [i for i, c in enumerate(name) if c == " "]
    if len(name) <= 16 or not cuts: return [name]
    i = min(cuts, key=lambda i: abs(i - len(name) / 2)); return [name[:i], name[i + 1:]]


def account(name, amount, seed=0):
    """Who holds the money, and under it how much."""
    rows = stacked(name); small, big = font("LibreCaslonText-Bold", 74 if amount else 92), font("AbrilFatface", 132); w = int(max(*(small.getlength(q) for q in rows), big.getlength(amount or ""))) + 110
    _, top, _, low = ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox((0, 0), "\n".join(rows) if name else "", spacing=10, font=small, anchor="la"); tall = low - top   # as tall as its ink, tails and all
    edge = 42; h = int(edge + (tall + 28 if name else 0) + 100 + edge + 4) if amount else int(max(tall, 66) + 2 * edge)
    def words(d):
        if name: d.multiline_text((w / 2, edge - top), "\n".join(rows), align="center", spacing=10, fill=255, font=small, anchor="ma")
        if amount: d.text((w / 2, h - edge - 50), amount, fill=255, font=big, anchor="mm")
    return tear(mark(paper(w, h, "bone", seed, .6), letters(w, h, words), INK, .96, seed), seed, "tblr", 1.0)


def pen(points, w, h, width=15, ink=RED, seed=0):
    """A felt-tip stroke that swells with speed; u runs along the stroke so it can be drawn on."""
    im = Image.new("L", (w, h)); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); n = len(points)
    wob = cv2.GaussianBlur(r.normal(size=(1, n)).astype("f4"), (0, 0), 6)[0] * 5
    for i in range(n):
        q = width * (.72 + .28 * math.sin(math.pi * min(i / n * 1.15, 1))) / 2; x, y = points[i][0], points[i][1] + wob[i]
        d.ellipse((x - q, y - q, x + q, y + q), fill=255)
    a = np.asarray(im, "f4") / 255 * np.clip(.86 + .25 * noise(h, w, 6, seed, 2), 0, 1)
    return pack(np.ones((h, w, 3), "f4") * np.array(ink) / 255, a * .9)


class Atlas:
    """A printed relief map of just the area a story needs."""
    def __init__(self, stops, w=2600, h=1500, pad=.24):
        lon = np.unwrap(np.radians([s["lon"] for s in stops])); lat = np.radians([s["lat"] for s in stops]); my = np.log(np.tan(np.pi / 4 + lat / 2))
        cx, cy = (lon.min() + lon.max()) / 2, (my.min() + my.max()) / 2
        self.close = len(stops) > 1 and max(np.ptp(lon), np.ptp(my)) < .012; span = max(.00022 if self.close else .32, np.ptp(lon) / (1 - 2 * pad), np.ptp(my) / (1 - 2 * pad) * w / h)
        span = min(span, 2 * np.pi); cy = float(np.clip(cy, -1.7 + span * h / w / 2, 2.4 - span * h / w / 2)) if span * h / w < 4.1 else .35
        self.w, self.h, self.x0, self.y0, self.k = w, h, cx - span / 2, cy + span * h / w / 2, w / span; self.span = span
        self.at = [((a - self.x0) * self.k / w, (self.y0 - b) * self.k / h) for a, b in zip(lon, my)]

    def spot(self, lat, lon): return (math.radians(lon) - self.x0) * self.k / self.w, (self.y0 - math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))) * self.k / self.h

    def draw(self, raster, land, seed=0):
        w, h = self.w, self.h; x = self.x0 + (np.arange(w) + .5) / self.k; y = self.y0 - (np.arange(h) + .5) / self.k; lat = np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2); lon = np.degrees(x)
        def take(img, inter):
            H, W = img.shape[:2]; mx = np.mod((lon + 180) / 360 * W - .5, W - 1).astype("f4"); my = ((90 - lat) / 180 * H - .5).astype("f4")
            return cv2.remap(img, np.broadcast_to(mx, (h, w)).copy(), np.broadcast_to(my[:, None], (h, w)).copy(), inter, borderMode=cv2.BORDER_REPLICATE)
        rel = take(raster, cv2.INTER_CUBIC).astype("f4") / 255; ground = cv2.GaussianBlur(take(land, cv2.INTER_LINEAR).astype("f4") / 255, (0, 0), 1.2)
        ground = np.clip((ground - .5) * 3 + .5, 0, 1)[..., None]
        grey = rel.mean(2, keepdims=True); soil = np.clip((rel * .18 + grey * .82 - .55) * 1.3 + .72, 0, 1) * np.array([1.0, .86, .68], "f4") * .93
        sea = np.clip(.55 + (grey - grey.mean()) * .5, 0, 1) * np.array([.80, .98, 1.02], "f4") * 1.0
        out = cv2.distanceTransform((ground[..., 0] < .5).astype("u1"), cv2.DIST_L2, 5)
        ring = sum(np.exp(-((out - q) / 1.1) ** 2) * a for q, a in ((7, .34), (15, .26), (25, .19), (37, .13), (51, .08)))
        c = sea * (1 - ring[..., None]) * (1 - ground) + soil * ground
        coast = np.exp(-((out - 1) / 1.5) ** 2)[..., None] * (1 - ground); c = c * (1 - .72 * coast) + np.array([.16, .12, .10], "f4") * .72 * coast
        for v, ax in ((lon, 1), (lat, 0)):
            step = next(s for s in (30, 20, 10, 5, 2, 1, .5, .25) if (v.max() - v.min()) / s >= 4 or s == .25); q = np.abs(np.mod(v / step + .5, 1) - .5) * step / (abs(v[1] - v[0]) + 1e-9)
            line = np.clip(1.3 - q, 0, 1) * .2; c *= 1 - (line[None, :, None] if ax else line[:, None, None])
        c = c * (paper(w, h, "bone", seed, 1.0) / .86)
        for i in range(1, 5): c = fold(c, i / 5, True, seed + i)
        for i in range(1, 3): c = fold(c, i / 3, False, seed + 9 + i)
        return np.clip(c, 0, 1)


def street_plan(m, ways, seed=0):
    """An engraved town plan from surveyed streets and buildings: hatched blocks, pale streets with inked edges."""
    w, h, z = m.w, m.h, 8; at = lambda q: np.int32([((math.radians(p["lon"]) - m.x0) * m.k * z, (m.y0 - math.log(math.tan(math.pi / 4 + math.radians(p["lat"]) / 2))) * m.k * z) for p in q["geometry"]])
    metre = m.k / 6371000 / math.cos(2 * math.atan(math.exp(m.y0)) - math.pi / 2); roads = [(q["tags"]["highway"], at(q)) for q in ways if "highway" in q.get("tags", {})]; blocks = [at(q) for q in ways if "building" in q.get("tags", {})]
    broad = {"primary": 17, "trunk": 19, "secondary": 15, "tertiary": 13, "motorway": 22, "footway": 3, "service": 5}; street = np.zeros((h, w), "u1"); built = street.copy(); edge = street.copy()
    for kind, p in roads: cv2.polylines(street, [p], False, 255, max(2, int(broad.get(kind, 10) * metre)), cv2.LINE_AA, 3)
    if blocks: cv2.fillPoly(built, blocks, 255, cv2.LINE_AA, 3); cv2.polylines(edge, blocks, True, 255, 2, cv2.LINE_AA, 3)
    y, x = np.mgrid[0:h, 0:w]; hatch = np.clip(1.5 - np.abs(np.mod((x + y) / 1.414, 7) - 3.5), 0, 1); built, edge, street = (q.astype("f4") / 255 for q in (built, edge, street))
    c = paper(w, h, "cream", seed, 1.2); c = c * (1 - .10 * (1 - street)[..., None]) ; c = mark(c, np.clip(built * (.26 + .55 * hatch), 0, 1), (70, 52, 42), .8, seed, .3); c = mark(c, edge, INK, .85, seed + 1); rim = np.clip(cv2.dilate(street, np.ones((3, 3))) - street, 0, 1) * (1 - built); c = mark(c, rim, INK, .55, seed + 2)
    d = letters(w, h, lambda d: d.text((w - 46, h - 40), "Map data \u00a9 OpenStreetMap contributors", fill=230, font=font("LibreCaslonText-Regular", 25), anchor="rs")); c = mark(c, d, INK, .8, seed)
    for i in range(1, 4): c = fold(c, i / 4, True, seed + i)
    return np.clip(fold(c, .5, False, seed + 9), 0, 1)


def fold(c, at, upright, seed=0):
    """A crease worn white where the ink has cracked."""
    n = c.shape[1 if upright else 0]; m = c.shape[0 if upright else 1]
    d = np.arange(n)[None] - at * n + 1.5 * noise(m, 2, 90, seed, 2)[:, :1]; worn = np.clip(.45 + .6 * noise(m, n, 9, seed + 1, 2), 0, 1) * np.exp(-(d / 2.0) ** 2) * .5
    sh = .10 * np.exp(-np.maximum(d, 0) / 45) * (d > 0) - .06 * np.exp(-np.maximum(-d, 0) / 45) * (d < 0)
    if not upright: worn, sh = worn.T, sh.T
    c = c * (1 - sh[..., None]); return c * (1 - worn[..., None]) + np.array([.93, .90, .83], "f4") * worn[..., None]


def ephemera(kind, seed=0, words="", stops=()):
    """The things that lie around on a researcher's table: ruled ledgers, graph paper, dot screens, relief maps, a column of newsprint."""
    r = random.Random(seed); w, h = 1000, 1200
    if kind == "ledger":
        c = paper(w, h, "sage", seed, .9) * .45 + paper(w, h, "bone", seed, .9) * .55
        c = mark(c, letters(w, h, lambda d: [d.line((0, y, w, y), fill=150, width=2) for y in range(150, h, 44)]), (62, 96, 120), .7, seed); c = mark(c, letters(w, h, lambda d: [d.line((x, 0, x, h), fill=210, width=3) for x in (130, 138, 620, 780, 788)]), RED, .6, seed)
    elif kind == "graph":
        c = mark(paper(w, h, "bone", seed, .8), letters(w, h, lambda d: ([d.line((0, y, w, y), fill=120 if y % 150 else 230, width=2) for y in range(0, h, 30)], [d.line((x, 0, x, h), fill=120 if x % 150 else 230, width=2) for x in range(0, w, 30)])), (48, 104, 122), .85, seed)
    elif kind == "halftone":
        y, x = np.mgrid[0:h, 0:w].astype("f4"); a = .35; u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a); q = 20.0; d = np.hypot(np.mod(u, q) - q / 2, np.mod(v, q) - q / 2); k = np.clip(1.25 - y / h * .7 - x / w * .3, .15, 1)
        c = mark(paper(w, h, r.choice(("cream", "mustard")), seed, .8), np.clip(k * q * .62 - d + .5, 0, 1), r.choice((RED, INK, (38, 74, 84))), .85, seed)
    elif kind == "relief":
        s = Atlas(stops[:1], w, h)
        c = s.draw(cv2.imread(str(SCANS / "relief.jpg"))[..., ::-1], cv2.imread(str(SCANS / "land.png"), 0), seed)
    else:
        body = (words.split() or ["—"]) * 9; f = font("LibreCaslonText-Regular", 23); im = Image.new("L", (w, h)); d = ImageDraw.Draw(im); n = 0
        for col in range(3):
            y = 60; x0 = 50 + col * 308
            while y < h - 50:
                line = []
                while f.getlength(" ".join([*line, body[n % len(body)]])) < 284: line.append(body[n % len(body)]); n += 1
                gap = (284 - sum(f.getlength(q) for q in line)) / max(len(line) - 1, 1); x = x0
                for q in line: d.text((x, y), q, fill=205, font=f); x += f.getlength(q) + gap
                y += 31
            if col: d.line((x0 - 13, 60, x0 - 13, h - 60), fill=150, width=2)
        c = mark(paper(w, h, "newsprint", seed, 1.2), np.asarray(im, "f4") / 255, seed=seed, bite=.55)
    return tear(c, seed, "tblr", 1.25)


def tape(seed=0):
    w, h = 420, 120; n = noise(h, w, 40, seed, 4); y, x = np.mgrid[0:h, 0:w]
    teeth = 7 * np.abs(np.mod(y / 11.0, 1) - .5); a = np.clip(np.minimum(x - 6 - teeth, w - 7 - teeth - x), 0, 1) * np.clip(.78 + .06 * n, 0, .92)
    return pack((np.array([.86, .78, .58], "f4") * (1 + .05 * n + .05 * np.sin(x / 3.1) * .4)[..., None]), a)
