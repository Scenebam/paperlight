"""What the investigation shots are built from: paper models of the places money goes, the things that carry it, scraps that fly, and a paper stage to stand them on."""
import functools
import math
import random

import numpy as np

import fit
import homes
import scenery
import settings
import stock
import weather
from acts import clamp, ease, out
from counters import Bench, turn_up
from lens import Item, lathe, look, perspective, tube, turn
from tally import circle, prism, slab, texture

G = 17.0   # how fast things fall
BY = ("plane", "coin", "bundle", "van", "boat")   # what carries the money
KINDS = ("wallet", "bank", "exchange", "mixer", "company", "person", "vault", "bridge", "house", "contract", "casino", "unknown")
TALL = {"wallet": 1.25, "bank": 1.75, "exchange": 1.5, "mixer": 1.75, "company": 2.35, "person": 1.95, "vault": 1.6, "bridge": 1.2, "house": 1.6, "contract": 1.75, "casino": 1.7, "unknown": 1.25}
TINT = {"wallet": "kraft", "bank": "bone", "exchange": "navy", "mixer": "teal", "company": "teal", "person": "newsprint", "vault": "charcoal", "bridge": "sage", "house": "mustard", "contract": "cream", "casino": "oxblood", "unknown": "charcoal"}
PALE = ("oxblood", "charcoal", "navy", "teal")


def hash_of(s):
    h = 2166136261
    for c in str(s): h = (h ^ ord(c)) * 16777619 & 0xffffffff
    return h


def pick(b, key, ways):
    """One of several ways to do the same thing: the one the plan asks for, or else one that follows from the scene itself, so that no two films settle on the same."""
    asked = b[b["shot"]].get(key); return asked if asked in ways else ways[hash_of(f"{b['id']}{b.get('narration')}{key}") // 7 % len(ways)]


def spaced(rows, said, start, gap=.9, lead=.45):
    """When each row happens: on its own words, never before the one ahead of it is done."""
    made, free = [], start + lead
    for q in rows:
        at = max(said(q), free) if isinstance(q, dict) and q.get("cue") else free
        if start == 0 and not made: at = min(at, .35)   # a film does not open on an empty table
        made.append(at); free = at + (gap if not callable(gap) else gap(q))
    return made


def after(b, key, said, start, least):
    """When a named turn of the scene comes: on its words, and never before what leads up to it."""
    cue = b[b["shot"]].get(key); return max(said({"cue": cue}) if cue else least, least)


def drop(t, height):
    """Free fall with two smaller bounces. How far above its rest a thing is, t seconds after it is let go."""
    land = math.sqrt(2 * height / G)
    if t < land: return height - G * t * t / 2 if t > 0 else height
    t -= land; v = G * land
    for _ in range(2):
        v *= .30; long = 2 * v / G
        if t < long: return t * (v - G * t / 2)
        t -= long
    return 0.0


def landing(height): return math.sqrt(2 * height / G)


def swing(t, a=1.0, rate=9.0, damp=3.2): return a * math.exp(-damp * t) * math.cos(rate * t) if t > 0 else a


def pop(t, long=.42):
    """From nothing to full size, a little past it and back."""
    u = clamp(t / long); return 0 if u <= 0 else 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2


def upright(x, y, z, a=0.0, ry=0.0, k=1.0):
    """A sheet or model stood on its foot at (x, y, z), leaning back by a, turned by ry."""
    m = np.eye(4); m[:3, :3] = turn_up(math.pi / 2 - a, ry) * k; m[:3, 3] = x, y, z; return m


def held(m, x=0.0, y=0.0, z=0.0, **angles):
    """A place in the thing's own measure, on whatever it is fixed to."""
    q = np.eye(4); q[:3, :3] = turn(**angles); q[:3, 3] = x, y, z; return m @ q


# --- models

@functools.lru_cache(None)
def block(w, d, h): return slab(w, d, h, .05)


@functools.lru_cache(None)
def disc(r, thick, n=30): return prism(circle(r, n), thick)


@functools.lru_cache(None)
def house(w, h, d, eaves=.62): return prism([(-w / 2, 0), (w / 2, 0), (w / 2, h * eaves), (0, h), (-w / 2, h * eaves)], d)


@functools.lru_cache(None)
def face(w, h, d): return prism([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], d)


def folded(tris):
    """Flat facets folded from one sheet."""
    p = np.array(tris, float).reshape(-1, 3); n = np.cross(p[1::3] - p[::3], p[2::3] - p[::3]); n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    n = np.where(n[:, 2:] < 0, -n, n); lo, hi = p[:, :2].min(0), p[:, :2].max(0); return p, np.repeat(n, 3, 0), (p[:, :2] - lo) / (hi - lo)


@functools.lru_cache(None)
def plane():
    nose, keel, dip = (0, .95, 0), (0, -.62, -.26), (0, -.62, .02)
    return folded([(nose, (-.62, -.62, .10), (-.07, -.62, .03)), (nose, (.07, -.62, .03), (.62, -.62, .10)), (nose, (-.07, -.62, .03), keel), (nose, keel, (.07, -.62, .03))])


@functools.lru_cache(None)
def boat():
    a, b, l, r = (0, 1.0, .42), (0, -1.0, .42), (-.42, 0, .34), (.42, 0, .34); k, top = (0, 0, -.02), (0, 0, .95)
    return folded([(a, l, k), (a, k, r), (b, k, l), (b, r, k), ((0, .52, .22), (-.12, 0, .22), top), ((0, .52, .22), top, (.12, 0, .22)), ((0, -.52, .22), top, (-.12, 0, .22)), ((0, -.52, .22), (.12, 0, .22), top)])


def carrier(id, by, m, turned=0.0):
    """The thing that carries the money, heading along its own y. `turned` is how far its wheels, or the coin itself, have rolled."""
    P = lambda key, mesh, basis, **k: Item(texture(id, key), mesh=mesh, basis=basis, **{"fibre": .5, "gloss": .06, **k})
    if by == "plane": return [P("wing", plane(), m)]
    if by == "boat": return [P("wing", boat(), m)]
    if by == "coin": return [P("coin", disc(.50, .12), held(held(m, z=.50, ry=math.pi / 2), rz=turned), gloss=.55, fibre=.1)]
    if by == "van":
        made = [P("van", block(.82, 1.10, .74), held(m, y=-.22, z=.62)), P("van", block(.78, .52, .50), held(m, y=.60, z=.48)), P("glass", block(.66, .06, .24), held(m, y=.86, z=.56), gloss=.4)]
        return made + [P("tyre", disc(.19, .12, 18), held(held(m, x=s * .42, y=y, z=.20, ry=math.pi / 2), rz=turned * 2.6)) for s in (-1, 1) for y in (-.45, .52)]
    return [Item("note", mesh=block(1.24, .56, .30), basis=held(m, z=.16, rz=math.pi / 2), fibre=.3), P("band", block(.60, .22, .32), held(m, z=.165))]


def model(id, i, kind, m, t=0.0, open_=0.0, stir=0.0):
    """A place money goes, standing on the table at m. `open_` lifts its lid or flap; `stir` turns whatever turns."""
    P = lambda key, mesh, basis, **k: Item(texture(id, key), mesh=mesh, basis=basis, **{"fibre": .5, **k}); up = lambda x=0, y=0, z=0, **a: held(held(m, x=x, y=y, z=z), rx=math.pi / 2) @ (held(np.eye(4), **a) if a else np.eye(4)); f = f"face-{kind}"
    if kind in ("wallet", "unknown"):
        lid = held(held(m, y=.09, z=1.10), rx=math.pi / 2 - (.30 + 2.2 * open_)); flap = prism([(-.86, 0), (0, -.72), (.86, 0)], .04)
        return [P(f, face(1.78, 1.12, .30), up()), P(f"flap-{kind}", flap, held(held(m, y=-.17, z=1.12), rx=math.pi / 2 - .06 + 2.5 * open_))]
    if kind == "bank": return [P(f, house(2.0, 1.72, .8, .60), up(z=.10)), P("stone", block(2.3, 1.2, .12), held(m, z=.06))]
    if kind == "house": return [P(f, house(1.7, 1.6, .9, .56), up())]
    if kind == "company": return [P(f, face(1.35, 2.3, .8), up()), P("stone", block(.5, .4, .3), held(m, x=.25, z=2.42))]
    if kind == "exchange": return [P(f, face(2.0, 1.25, .22), up(z=.2)), P("dark", block(1.1, .7, .10), held(m, z=.05)), P("dark", block(.24, .2, .3), held(m, z=.2))]
    if kind == "vault": return [P(f, face(1.6, 1.55, .9), up()), P("dial", disc(.56, .10, 32), up(y=-.49, z=.80, rz=-1.9 * open_ - stir))]
    if kind == "mixer": return [P(f, drum(), held(held(m, z=.98, ry=math.pi / 2), rz=stir), gloss=.12), *(P("dark", block(.14, .9, .95), held(m, x=s * .92, z=.47)) for s in (-1, 1)), P("pinned", disc(.17, .10, 18), held(held(m, x=1.03, z=.98), ry=math.pi / 2))]
    if kind == "bridge": return [P("stone", block(2.5, .75, .14), held(m, z=.86)), *(P(f, face(.30, 1.25, .8), up(x=s * .82)) for s in (-1, 1))]
    if kind == "casino": return [P(f, disc(.62, .20), held(m, x=.10 * math.sin(c * 2.4), y=.08 * math.cos(c * 1.7), z=.12 + .21 * c, rz=c)) for c in range(7)]
    if kind == "contract": return [P(f, face(1.35, 1.75, .05), up(y=.10)), P("dark", block(1.0, .6, .08), held(m, z=.04))]
    w = 1.95 * .484; return [Item(texture(id, f"face-person{i % 6}"), w=w, h=1.95, basis=held(held(m, z=.975), rx=math.pi / 2), fibre=.4), P("dark", block(.8, .5, .07), held(m, z=.035))]


@functools.lru_cache(None)
def drum(): return lathe([(.001, -.82), (.70, -.82), (.74, -.70), (.74, .70), (.70, .82), (.001, .82)], 28)


# --- the papers they are made of

def printed(a, seed):
    """The front of a model, engraved on its own paper."""
    kind = a["kind"]; tint = a.get("tint") or TINT[kind]; w, h = {"wallet": (712, 448), "unknown": (712, 448), "bank": (800, 690), "house": (680, 640), "company": (540, 920), "exchange": (800, 500), "vault": (640, 620), "mixer": (900, 640), "bridge": (240, 900), "contract": (540, 700), "casino": (500, 500)}[kind]
    c = stock.paper(w, h, tint, seed, .5); pale = tint in PALE; ink = (236, 226, 200) if pale else stock.INK; r = random.Random(seed)
    def draw(d):
        if kind in ("wallet", "unknown"):
            d.rounded_rectangle((22, 22, w - 22, h - 22), 26, outline=150, width=4); [d.line((x, 34, x + 16, 34), fill=190, width=4) for x in range(40, w - 50, 30)]; [d.line((x, h - 34, x + 16, h - 34), fill=190, width=4) for x in range(40, w - 50, 30)]
            if kind == "unknown": d.text((w / 2, h * .60), "?", fill=255, font=stock.font("AbrilFatface", 300), anchor="mm")
            else: d.rounded_rectangle((w - 190, h * .52, w - 22, h * .82), 30, outline=230, width=7); d.ellipse((w - 150, h * .62, w - 112, h * .62 + 38), fill=230)
        elif kind == "bank":
            d.line((0, h * .42, w, h * .42), fill=230, width=10); d.line((0, h * .46, w, h * .46), fill=180, width=5); d.ellipse((w / 2 - 52, h * .18, w / 2 + 52, h * .18 + 104), outline=230, width=8); d.text((w / 2, h * .18 + 54), "$", fill=255, font=stock.font("AbrilFatface", 84), anchor="mm")
            for i in range(5): x = 60 + i * (w - 200) / 4; d.rectangle((x, h * .52, x + 80, h * .95), outline=220, width=6); [d.line((x + u, h * .55, x + u, h * .92), fill=150, width=4) for u in (22, 40, 58)]
            d.rectangle((w / 2 - 40, h * .66, w / 2 + 40, h), fill=235)
        elif kind == "house":
            [d.line((0, y, w, y), fill=90, width=3) for y in range(20, int(h * .44), 26)]; d.rectangle((w * .42, h * .62, w * .60, h), fill=235); [d.rectangle((x, h * .56, x + 110, h * .56 + 110), outline=235, width=9) for x in (70, w - 180)]
        elif kind == "company":
            for y in range(40, h - 130, 62): [d.rectangle((x, y, x + 52, y + 38), fill=r.choice((90, 160, 235))) for x in range(40, w - 70, 80)]
            d.rectangle((w / 2 - 62, h - 110, w / 2 + 62, h), fill=235)
        elif kind == "exchange":
            d.rectangle((16, 16, w - 16, h - 16), outline=170, width=5); y = h * .62
            for i, x in enumerate(range(50, w - 60, 44)): n = min(max(y + r.uniform(-62, 50), 90), h - 90); d.line((x + 13, min(y, n) - 26, x + 13, max(y, n) + 26), fill=200, width=4); (d.rectangle((x, min(y, n), x + 26, max(y, n) + 6), fill=240) if n < y else d.rectangle((x, min(y, n), x + 26, max(y, n) + 6), outline=230, width=4)); y = n
        elif kind == "vault":
            d.rectangle((24, 24, w - 24, h - 24), outline=170, width=9); [d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=190) for x in (52, w - 52) for y in range(56, h - 30, 84)]
        elif kind == "mixer": [d.polygon([(x, 0), (x + 56, 0), (x + 56 + 130, h), (x + 130, h)], fill=225) for x in range(-150, w, 150)]
        elif kind == "bridge": [d.line((0, y, w, y), fill=170, width=5) for y in range(40, h, 74)]; [d.line((x + 60 * (i % 2), y, x + 60 * (i % 2), y + 74), fill=150, width=5) for i, y in enumerate(range(40, h, 74)) for x in (60, 180)]
        elif kind == "contract":
            d.line((60, 80, w - 60, 80), fill=255, width=15); [d.line((60, y, w - r.randrange(60, 190), y), fill=165, width=8) for y in range(140, h - 170, 42)]; d.line((60, h - 90, 250, h - 90), fill=230, width=5); d.ellipse((w - 190, h - 180, w - 70, h - 60), outline=235, width=12)
        elif kind == "casino":
            d.ellipse((120, 120, w - 120, h - 120), outline=255, width=9)
            for i in range(8): x = i * math.tau / 8; d.pieslice((4, 4, w - 4, h - 4), math.degrees(x) - 9, math.degrees(x) + 9, fill=245)
            d.ellipse((92, 92, w - 92, h - 92), fill=0); d.ellipse((120, 120, w - 120, h - 120), outline=245, width=9); d.text((w / 2, h / 2), "$", fill=255, font=stock.font("AbrilFatface", 170), anchor="mm")
    m = stock.letters(w, h, draw); c = c * (1 - .86 * m[..., None]) + np.array(ink, "f4") / 255 * .86 * m[..., None] if pale else stock.mark(c, m, ink, .9, seed); return stock.pack(c, np.ones((h, w), "f4"))


def dial(a, seed):
    w = 420; c = stock.paper(w, w, "bone", seed, .5); m = stock.letters(w, w, lambda d: ([d.line((w / 2 + q * math.cos(i * math.tau / 40), w / 2 + q * math.sin(i * math.tau / 40), w / 2 + 196 * math.cos(i * math.tau / 40), w / 2 + 196 * math.sin(i * math.tau / 40)), fill=235, width=5) for i in range(40) for q in ((150,) if i % 5 == 0 else (172,))], d.ellipse((150, 150, 270, 270), outline=240, width=12), [d.line((w / 2, w / 2, w / 2 + 128 * math.cos(q), w / 2 + 128 * math.sin(q)), fill=250, width=22) for q in (0, math.tau / 3, 2 * math.tau / 3)]))
    return stock.pack(stock.mark(c, m, stock.INK, .92, seed), np.ones((w, w), "f4"))


def star(a, seed):
    """A comic burst cut from two papers."""
    w = 700; y, x = np.mgrid[:w, :w].astype("f4") - w / 2; d = np.hypot(x, y); n = a.get("n", 13); an = np.arctan2(y, x) + .1 * seed; saw = np.abs(np.mod(an * n / math.tau, 1) - .5) * 2; odd = .86 + .14 * np.sin(np.floor(an * n / math.tau + .5) * 2.4)
    edge = lambda R: R * (.56 + .44 * saw * odd) - d + 2 * stock.noise(w, w, 12, seed, 2); out_, in_ = edge(w / 2 - 6), edge(w / 2 * .74); c = stock.paper(w, w, a["tint"], seed, .5); q = stock.paper(w, w, a["inner"], seed + 1, .4); k = np.clip(in_, 0, 1)[..., None]; shade = np.clip(1 - np.exp(-np.maximum(-in_, 0) / 9) * .35, 0, 1)[..., None]
    return stock.pack(c * shade * (1 - k) + q * k, np.clip(out_, 0, 1))


def dash(a, seed): return stock.pen(np.stack([np.linspace(20, 180, 90), 40 + 3 * np.sin(np.linspace(0, 5, 90))], 1), 200, 80, 26, a["ink"], seed)


def rim(a, seed): return stock.pack(stock.paper(300, 200, a["tint"], seed, .4), np.ones((200, 300), "f4"))


def named(a, seed):
    """A label that can be read from where the camera stands: what it is, and under it how much."""
    if a.get("note"):
        sheet = stock.account(a["name"], a.get("amount"), seed); return sheet
    return stock.account(a["name"], a.get("amount"), seed)


PAPERS = {"case-face": printed, "case-dial": dial, "case-star": star, "case-dash": dash, "case-plain": rim, "case-name": named}


def faces(b, kinds):
    """The sheets for the models a scene shows."""
    made = {texture(b["id"], k): ("case-plain", {"tint": c}) for k, c in (("stone", "bone"), ("dark", "charcoal"), ("pinned", "mustard"))}; made[texture(b["id"], "dial")] = ("case-dial", {})
    for i, k in enumerate(kinds):
        if k == "person": made[texture(b["id"], f"face-person{i % 6}")] = ("count-person", {"kind": i % 6, "tint": "newsprint" if i % 2 else "cream"})
        else: made[texture(b["id"], f"face-{k}")] = ("case-face", {"kind": k})
        if k in ("wallet", "unknown"): made[texture(b["id"], f"flap-{k}")] = ("case-plain", {"tint": (150, 112, 74) if k == "wallet" else (66, 62, 60)})
    return made


def carriers(b, by, unit):
    made = {texture(b["id"], "wing"): ("case-plain", {"tint": "bone"}), texture(b["id"], "band"): ("case-plain", {"tint": "oxblood"})}
    if by == "van": made |= {texture(b["id"], k): ("case-plain", {"tint": c}) for k, c in (("van", "oxblood"), ("glass", "navy"), ("tyre", "charcoal"))}
    return made | {texture(b["id"], "coin"): ("coin", {"unit": unit or "$"})}


def common(b):
    inner, outer = [("bone", "oxblood"), ("cream", "mustard"), ("mustard", "charcoal"), ("bone", "teal")][hash_of(b["id"]) % 4]
    made = {texture(b["id"], "burst"): ("case-star", {"tint": outer, "inner": inner}), texture(b["id"], "dash"): ("case-dash", {"ink": stock.RED}), "count:ink": ("count-glyphs", {"ink": stock.INK}), "count:red": ("count-glyphs", {"ink": stock.RED})}
    made |= {texture(b["id"], f"bit{i}"): ("case-plain", {"tint": c}) for i, c in enumerate(("bone", "oxblood", "mustard", "teal"))}; data = b[b["shot"]]
    if data.get("label"): made[texture(b["id"], "title")] = ("caption", {"text": data["label"]})
    return made


# --- the stage

class Desk(Bench):
    """The table seen low, with a sheet swept up behind it, or a whole place stood up in layers like a pop-up book."""
    def __init__(self, s, stand=True, back=6.4, floor=False):
        self.s, self.b, self.data = s, s.b, s.b[s.b["shot"]]; self.id = s.id; s.desk = self; s.aperture = .007; self.paper_z = .13; self.tall = s.stacked = fit.tall(s); self.narrow = fit.narrow(s); s.room = (0, 3.3); s.front = stand; self.r = random.Random(hash_of(s.id + str(s.b.get("narration")))); self.where = {}; self.stand, self.back, self.floor = stand, back, floor and s.b.get("ground") in homes.UNDER
        if stand: self.sweep(back)

    def look(self, t, what, tilt=.3, pan=0.0, z=.5, least=7.5, pad=.90, most=60.0, top=1.2):
        """Point the camera so that all of these are wholly in the picture, whatever its shape: labels by name, models by their box, bare points."""
        pan = pan * .5 if self.stand else pan; tilt = min(tilt + .13, top) if self.stand else tilt; pts = []
        for q in what:
            if isinstance(q, str): pts += self.where.get(q, [])
            elif len(q) == 6: x0, y0, z0, x1, y1, z1 = q; pts += [(x, y, h) for x in (x0, x1) for y in (y0, y1) for h in (z0, z1)]
            else: pts.append(q)
        p = np.column_stack([np.array(pts, float), np.ones(len(pts))]); lo, hi = p[:, :2].min(0), p[:, :2].max(0); x, y = (lo + hi) / 2; d = max(least, *(hi - lo)); a = fit.shape(self.s); k = math.tan(math.radians(16.5)); px, py = pad * (1 if a < 1 else .97), pad; lift = getattr(self.s, "lift", 0.0)
        for n in range(26):
            eye = (x + math.sin(pan) * d, y - math.sin(tilt) * d, math.cos(tilt) * math.cos(pan) * d + lift); q = p @ (perspective(33, a) @ look(eye, (x, y, lift))).T; w = np.maximum(q[:, 3], .4); u, v = q[:, 0] / w, q[:, 1] / w
            x += (u.max() + u.min()) / 2 * d * k * a * .8; y += (v.max() + v.min()) / 2 * d * k * .8 / max(math.cos(tilt), .45); d = min(max(least, d * (1 + .85 * (max((u.max() - u.min()) / 2 / px, (v.max() - v.min()) / 2 / py) - 1))), most)
        self.s.shots.append((t, float(x), float(y), float(d), tilt, pan, z)); return d

    def follow(self, times, names, tilt=.30, pan=.08, z=.3, least=7.6, lag=.15, always=(), gather=False):
        """Go from one thing to the next as they arrive. Those that come close together are taken in one look, so that the camera never darts. With `gather` it draws back to keep those already there."""
        i = 0
        while i < len(times):
            j = i
            while j + 1 < len(times) and times[j + 1] - times[i] < 1.9: j += 1
            t = max(times[i] + lag, self.s.shots[-1][0] + .35); self.look(t, [*always, *names[0 if gather else i:j + 1]], tilt, pan * (-1) ** i, z, least); i = j + 1

    def done(self):
        """Lay the table under it all, as wide as the camera ever sees."""
        s = self.s; s.shots.sort(); held_ = [s.shots[0]]
        for i, q in enumerate(s.shots[1:], 1):   # it looks at a thing for as long as the thing is what is being talked about, then goes; at the end it is there in time to be read
            t0, t1 = held_[-1][0], q[0]
            if i == len(s.shots) - 1 and t1 >= s.end: arrive = max(min(t0 + 1.7, s.end - .3), min(t0 + 1.1, t1)); held_ += [(arrive, *q[1:]), (max(t1, arrive + .1), q[1], q[2], q[3] * 1.02, q[4] - .02, q[5] * .5, q[6])]; continue
            if t1 - t0 > 1.5: p = held_[-1]; held_.append((t1 - 1.1, p[1], p[2], p[3] * 1.012, p[4] - .015, p[5] * .7, p[6]))
            held_.append(q)
        s.shots[:] = held_; far = max(d * (1 + tilt) for _, _, _, d, tilt, *_ in s.shots); xs = [q[1] for q in s.shots]; ys = [q[2] for q in s.shots]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; k = max(1.0, far / 17 + (max(xs) - min(xs)) / 26 + (max(ys) - min(ys)) / 26) * (1.25 if self.narrow else 1); g = self.b.get("ground"); sheet = g in scenery.SHEETS
        tex = f"place:sheet:{g}" if sheet else f"ground:{s.ground}:0"; h = (14.6 if sheet else 15.4) * k; w = h * s.k.aspect[tex]; y = cy + (0 if not self.stand else min(self.back + 1.2 - h / 2 - cy, 0)); under = f"panel:{s.panels[-1]}:0"
        if self.stand and g not in scenery.PLACES: w *= 1.5
        if self.floor: tex = f"place:floor:{homes.UNDER[g]}"; w = max(h * 2.4, 44)
        flat = [Item(under, w=90, h=90, x=cx, y=cy, z=-.05, fibre=.8, order=-6), Item(tex, w=w, h=h, x=cx, y=y, z=0, fibre=.9, order=-5)]; s.extra.insert(0, (lambda t: flat) if not getattr(s, "scroll", None) else lambda t: [flat[0], *(Item(tex, w=w + .02, h=h, x=cx + (j * w - self.past(t) + w) % (2 * w) - w, y=y, z=.001 * j, uv=(j, 0, 1 - 2 * j, 1), fibre=.9, order=-5) for j in (0, 1))])

    def sweep(self, y):
        """What stands behind: a place in its layers, each at its own distance so that they part as the camera moves, or a plain sheet curving up out of the table."""
        s, g = self.s, self.b.get("ground"); lean = .04; W = 40.0
        if g in scenery.PLACES:
            hour = s.set["hour"]; back = scenery.behind(g, hour); far = y + 2.6; wall = Item(f"place:back:{back}", w=W, h=W / 1.533, basis=upright(0, far, W / 1.533 / 2 - 7.5, .12), fibre=.8, order=-3); layers = []
            for i, (_, _, top, z, sway) in enumerate(scenery.PLACES[g][2][:2]):
                h = scenery.TALL * (.86, .66)[i]; w = scenery.WIDE * (.86, .66)[i]; at = far - 1.1 - 1.5 * i; low = (2.3, .5)[i]   # the far row shows over the near one
                for n in (-1, 0, 1): layers.append((f"place:layer:{g}:{i}", w, h, n * w + 3.1 * i, at, low, sway, i))
            snow = lambda t: s.settled(t) if f"place:cap:{g}:0" in s.k.aspect and hasattr(s, "settled") else 0
            def draw(t): return [wall] + [Item(k.replace(":layer:", ":cap:") if cap else k, w=w + .02, h=h, basis=upright((x - self.past(t) * (.35, .72)[i] + 1.5 * w) % (3 * w) - 1.5 * w + (.25 * math.sin(t * .8 + i * 2) if sway else 0), at + .04 * cap, low + .20 * cap, .10), fibre=.8, order=-2 + i * .1 - .02 * bool(cap)) for cap in ((0, snow(t)) if snow(t) > .02 else (0,)) for k, w, h, x, at, low, sway, i in layers]
            s.extra.append(draw)
            if self.floor: self.skies(g, far)
            if self.floor: self.dressed(g, far)
            if self.floor and weather.outside(self.b): weather.around(s, s.set["weather"], hash_of(self.id) % 9973, wide=1.5, far=far, floor=homes.UNDER[g])
            return
        r = 2.6; h = 26.0; tex = f"panel:{s.panels[hash_of(s.id) % 2]}:1"; q = Item(tex, w=W, h=h, x=0, y=y + h / 2 - 1.5, z=.03, fibre=.8, curl=((0, -h / 2 + 1.5, 0, 1, r, math.pi / 2 - lean),), grid=(4, 80), order=-3); s.extra.append(lambda t: [q])

    def dressed(self, g, far):
        import dressing
        s = self.s; first = (getattr(s, "plan", None) or {}).get("beats") or [self.b]; dressing.dress(self, g, far, hash_of(g + str(first[0].get("narration"))) % 9973)   # the same place is the same place all through a film

    def past(self, t): return self.s.scroll(t) if getattr(self.s, "scroll", None) else 0.0   # how far the world has gone by

    def skies(self, g, far):
        """The sun or the moon, and clouds that drift over."""
        s = self.s; hour = s.set["hour"]; kind = "night" if scenery.behind(g, hour) == "night" else "day"; r = random.Random(hash_of(self.id) + 5); side = r.choice((-1, 1)); lot = [(f"place:cloud:{kind}:{i % 3}", r.uniform(-12, 12), r.uniform(6.0, 8.6), r.uniform(1.7, 2.6), .10 + .12 * r.random()) for i in range(scenery.CLOUDS.get(g, 0))]
        def draw(t):
            made = [Item(f"place:disc:{kind}", w=2.5, h=2.5, basis=upright(side * 4.6, far - .3, 7.0, .12), fibre=.7, order=-2.9)] if g in scenery.DISCS else []
            return made + [Item(k, w=h * s.k.aspect[k], h=h, basis=upright((x + v * t + 15) % 30 - 15, far - .5 - .1 * i, z + .06 * math.sin(t * .6 + i), .10), fibre=.7, order=-2.8 + .02 * i) for i, (k, x, z, h, v) in enumerate(lot)]
        s.extra.append(draw)

    # paper that names things

    def tag(self, key, x, y, w, at=None, until=None, high=None, z=.12, tilt=.03, side=0):
        """A label laid on the table; it lands on its words. No taller than `high`. `side` says that x is its left edge (-1) or its right (1)."""
        a = self.s.k.aspect[texture(self.id, key)]; h = w / a
        if high and h > high: h = high; w = h * a
        x -= side * w / 2; at = self.s.start - 9 if at is None else at; rz = tilt * math.sin(x * 3 + y); self.where[key] = [(x + i * w / 2, y + j * h / 2, z) for i in (-1, 1) for j in (-1, 1)]
        prop = .55 if self.stand and z < .3 else 0
        if prop: self.where[key] = [(x + i * w / 2, y - h / 2 + j * h * math.cos(prop), j * h * math.sin(prop)) for i in (-1, 1) for j in (0, 1)]
        def show(t):
            if t < at or until is not None and t >= until: return []
            u = clamp((t - at) / .26)
            if prop: return [Item(texture(self.id, key), x=x, y=y - h / 2 * (1 - math.cos(prop)), z=.03 + h / 2 * math.sin(prop) + 1.6 * (1 - u * u), w=w, h=h, rz=rz * .5, rx=prop + .5 * (1 - u), fibre=.6)]
            return [Item(texture(self.id, key), x=x, y=y, z=z + 1.6 * (1 - u * u), w=w, h=h, rz=rz + .16 * (1 - u), rx=.3 * (1 - u), fibre=.6)]
        self.s.extra.append(show)
        if at > self.s.start: self.s.sounds.append((at + .24, "slap", .5))
        return h

    def sign(self, key, x, y, w, at, until=None, high=None, z=0.0, lean=.30, face_=0.0, left=False):
        """A label stood up on its foot like a place card, springing up as it is named."""
        a = self.s.k.aspect[texture(self.id, key)]; h = w / a
        if high and h > high: h = high; w = h * a
        if left: x += w / 2
        low = z(self.s.end) if callable(z) else z; self.where[key] = [(x + i * w / 2, y, low + j * h) for i in (-1, 1) for j in (0, 1)]
        def show(t):
            if t < at or until is not None and t >= until: return []
            u = t - at; a = lean + (math.pi / 2 - lean) * swing(u, 1, 8, 6) if u < 2 else lean; zz = z(t) if callable(z) else z
            m = upright(x, y + math.sin(a) * h / 2, zz + .02 + abs(math.cos(a)) * h / 2, a); m[:3, :3] = turn(rz=face_) @ m[:3, :3]; return [Item(texture(self.id, key), w=w, h=h, basis=m, fibre=.6)]
        self.s.extra.append(show)
        if at > self.s.start: self.s.sounds.append((at + .1, "flap", .5))
        return h

    # paper that flies

    def bits(self, at, x, y, z, n=14, speed=4.2, up=6.0, size=.26, spread=math.tau, toward=0.0, stay=True, keys=4):
        """Scraps thrown out by a blow. They tumble, land and stay where they fall."""
        r = random.Random(hash_of(f"{self.id}{at:.2f}{x:.2f}")); lot = []
        for i in range(n):
            a = toward + r.uniform(-.5, .5) * spread; v = speed * r.uniform(.35, 1); u = up * r.uniform(.45, 1); g = 13.0; land = (u + math.sqrt(u * u + 2 * g * max(z - .05, 0))) / g
            lot.append((v * math.cos(a), v * math.sin(a), u, g, land, r.uniform(.6, 1.3) * size, r.uniform(.5, 1), r.uniform(-9, 9), r.uniform(-7, 7), r.uniform(0, 6), i % keys))
        def show(t):
            if t < at or not stay and t > at + 2.2: return []
            made = []
            for vx, vy, u, g, land, w, k, sx, sy, a, c in lot:
                q = min(t - at, land); on = q >= land; slow = q * (1 - .22 * q / max(land, .1)); made.append(Item(texture(self.id, f"bit{c}"), w=w, h=w * k, x=x + vx * slow, y=y + vy * slow, z=.05 + .01 * c if on else max(z + u * q - g * q * q / 2, .05), rx=0 if on else sx * q, ry=0 if on else sy * q, rz=a + q * 3, fibre=.7))
            return made
        self.s.extra.append(show)

    def burst(self, at, x, y, z, size=2.4, long=.5, flat=True, lean=.35):
        """The jagged star behind a blow. Gone again before it can hide anything."""
        def show(t):
            u = (t - at) / long
            if not 0 <= u < 1: return []
            k = size * (pop(u * long, .16) if u < .5 else 1 - ease((u - .5) * 2)); a = hash_of(f"{at:.1f}") % 6 + u * .35
            if k < .03: return []
            return [Item(texture(self.id, "burst"), w=k, h=k, x=x, y=y, z=z, rz=a, fibre=.6) if flat else Item(texture(self.id, "burst"), w=k, h=k, basis=held(upright(x, y, z, lean), rz=a), fibre=.6)]
        self.s.extra.append(show)

    def trace(self, points, t0, t1, size=.34, step=.62, z=.06):
        """A dashed pen line that is drawn as the money passes, and stays."""
        p = np.asarray(points, float)[:, :2]; run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); whole = run[-1]; marks = []
        for d in np.arange(step * .6, whole - step * .3, step):
            x, y = (np.interp(d, run, p[:, k]) for k in (0, 1)); u, v = (np.interp(d + .1, run, p[:, k]) - np.interp(d - .1, run, p[:, k]) for k in (0, 1)); marks.append((x, y, math.atan2(v, u), d / whole))
        self.s.extra.append(lambda t: [Item(texture(self.id, "dash"), w=size * 1.25, h=size * .5, x=x, y=y, z=z, rz=a, ink=True, shadow=False, fibre=0) for x, y, a, u in marks if t >= t0 + (t1 - t0) * u])

    def clear(self, spots, taken):
        """Of several places, the one furthest from everything that is already there or will pass through."""
        return max(spots, key=lambda q: min(math.hypot(q[0] - o[0], q[1] - o[1]) for o in taken))

    def boom(self, at, k=.6, sound="thud", gain=.7): self.s.jolts.append((at, k)); self.s.sounds.append((at, sound, gain))


def heading(a, b): return math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2


def flight(a, b, u, high=1.6, bow=0.0):
    """Where a thing is on its way from a to b, thrown in an arc and bowed to one side; and which way it points, climbs and leans."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; long = math.hypot(d[0], d[1]) or 1; side = np.array([-d[1], d[0], 0]) / long * bow
    at = lambda v: a + d * v + side * math.sin(math.pi * v) + np.array([0, 0, 4 * high * v * (1 - v)])
    p, q = at(u), at(min(u + .02, 1.0)) if u < .98 else at(1.0) * 2 - at(.98); v = q - p; return p, math.atan2(v[1], v[0]) - math.pi / 2, math.atan2(v[2], math.hypot(v[0], v[1]) or 1e-6), -math.copysign(min(abs(bow) * .45, .6), bow) * math.sin(math.pi * u)


def riding(id, by, a, b, u, high=1.6, bow=0.0, size=1.0):
    """The carrier at a point of its way. Wings fly it, a coin and a van keep to the ground and roll, a bundle is thrown."""
    grounded = by in ("coin", "van", "boat"); e = ease(u) * .55 + u * .45; p, yaw, climb, lean = flight(a, b, e, (.05 if by != "coin" else .38) if grounded else high, bow); long = math.hypot(b[0] - a[0], b[1] - a[1])
    if by == "coin": p[2] = max(a[2], .06) * (1 - e) + max(b[2], .06) * e + .9 * abs(math.sin(math.pi * e * 2)) * (1 - e)
    m = np.eye(4); m[:3, :3] = turn(rz=yaw) @ turn(ry=lean if by == "plane" else -lean * .35 if grounded else 0) @ turn(rx=climb if by == "plane" else .12 * math.sin(e * long * 3) if by == "boat" else 5.6 * e if by == "bundle" else 0) * size; m[:3, 3] = p
    return carrier(id, by, m, -long * e / .5)


