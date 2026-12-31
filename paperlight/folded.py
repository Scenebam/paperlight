"""People folded from paper: every head, coat, sleeve and hand is a small solid of flat creased planes, turned a little towards us and lit from the upper left. It fills the same drawings, on the same joints, as cutouts.py asks for."""
import functools
import math

import cv2
import numpy as np

import stock

TURN = .60   # how far a body is turned from facing us to facing right
LIGHT = np.array([-.42, .62, .66]) / np.linalg.norm([-.42, .62, .66])


def tone(c, k): return tuple(min(max(v * k, 0), 255) for v in c)


class Sheet:
    """A drawing of w by h units, in which solids are laid one group on the last; each group casts a soft shadow on what it covers."""

    def __init__(self, w, h, seed=0, k=5.0, turn=TURN):
        self.w, self.h, self.k, self.seed, self.turn = int(w * k), int(h * k), k, seed, turn; self.rgb = np.zeros((self.h, self.w, 3), "f4"); self.a = np.zeros((self.h, self.w), "f4"); self.n = 0
        grain = stock.paper(self.w, self.h, "bone", seed % 97, .5); self.grain = np.clip(grain / np.maximum(grain.mean((0, 1)), .01), .75, 1.2)

    def see(self, p, at):
        """Where points of a solid (right, up, towards us) fall in the drawing, and how near they are."""
        p = np.atleast_2d(np.array(p, float)); c, s = math.cos(self.turn), math.sin(self.turn); x, z = p[:, 0] * c + p[:, 2] * s, -p[:, 0] * s + p[:, 2] * c; return np.stack([at[0] + x, at[1] - p[:, 1]], 1), np.stack([x, p[:, 1], z], 1)

    def lay(self, faces, at, shadow=.42, both=False, crease=1.0, jitter=.035, soft=1.0):
        """faces: (points, colour), each a flat plane whose corners run anticlockwise seen from outside."""
        self.n += 1; crease *= .75; rng = np.random.default_rng(self.seed * 31 + self.n * 7); ready = []
        for pts, c in faces:
            q, v = self.see(pts, at); n = np.cross(v[1] - v[0], v[2] - v[0]); size = np.linalg.norm(n)
            if size < 1e-6: continue
            n = n / size
            if n[2] < 0:
                if not both: continue
                n = -n
            ready.append((v[:, 2].mean(), q, c, float(np.clip(1 - .46 * soft + .58 * soft * max(n @ LIGHT, 0) - .06 * (1 - soft) + .05 * n[1] + rng.uniform(-jitter, jitter), .42, 1.13))))
        ready.sort(key=lambda f: f[0]); col = np.zeros_like(self.rgb); m = np.zeros((self.h, self.w), "u1"); line = np.zeros((self.h, self.w), "f4"); wide = max(int(self.k * .42), 1)
        for _, q, c, s in ready:
            p = np.round(q * self.k * 16).astype("i4"); one = tuple(float(v) / 255 * s for v in c); cv2.fillPoly(col, [p], one, cv2.LINE_8, 4); cv2.fillPoly(m, [p], 255, cv2.LINE_8, 4); cv2.fillPoly(line, [p], 0, cv2.LINE_8, 4); cv2.polylines(line, [p], True, 1.0, wide, cv2.LINE_AA, 4)
        if not m.any(): return self
        m = cv2.erode(m, np.ones((2, 2), "u1")); fm = cv2.GaussianBlur(m.astype("f4") / 255, (0, 0), .8); solid = (m > 0).astype("f4"); w = cv2.GaussianBlur(solid, (0, 0), 1.0)[..., None]; col = np.where(w > .02, cv2.GaussianBlur(col * solid[..., None], (0, 0), 1.0) / np.maximum(w, .02), col)
        ridge = cv2.GaussianBlur(line, (0, 0), .8)[..., None]; dip = cv2.GaussianBlur(np.roll(line, (2, 2), (0, 1)), (0, 0), 2.2)[..., None]; col = col * (1 - .16 * crease * np.clip(dip - ridge * .5, 0, 1)); col = col + (np.array([1, .97, .90]) - col) * .17 * crease * np.clip(ridge, 0, 1) * np.clip(col.mean(2, keepdims=True) * 1.5, .10, 1)
        under = cv2.GaussianBlur(np.roll(fm, (int(1.5 * self.k), int(.9 * self.k)), (0, 1)), (0, 0), 1.7 * self.k) * self.a; self.rgb *= 1 - shadow * np.clip(under * (1 - fm), 0, 1)[..., None]
        fm3 = fm[..., None]; self.rgb = self.rgb * (1 - fm3) + col * self.grain * fm3; self.a = np.maximum(self.a, fm); return self

    def ink(self, shapes, at=None):
        """Small flat things on a face or a coat: (colour, points) already in the drawing, or on the solid when `at` is given."""
        for c, pts in shapes:
            q = self.see(pts, at)[0] if at else np.array(pts, float); m = np.zeros((self.h, self.w), "u1"); cv2.fillPoly(m, [np.round(q * self.k * 16).astype("i4")], 255, cv2.LINE_AA, 4); m = (cv2.GaussianBlur(m, (0, 0), .7).astype("f4") / 255 * np.minimum(self.a, 1))[..., None]; self.rgb = self.rgb * (1 - m) + np.array(c, "f4") / 255 * self.grain * m
        return self

    def done(self): return stock.pack(np.clip(self.rgb, 0, 1), self.a)


def loft(rings, c, n=8, start=0.0, lid=True, wobble=0.0, seed=1):
    """A tube of planes through rings (up, half breadth, half depth, right, forward), the top one first. `c` is a colour, or gives one from (ring, side)."""
    rng = np.random.default_rng(seed); R = []; pick = c if callable(c) else (lambda i, j: c)
    for y, rx, rz, *o in rings: ox, oz = (*o, 0, 0)[:2]; R.append([(ox + rx * math.sin(q) + rng.uniform(-1, 1) * wobble, y + rng.uniform(-1, 1) * wobble, oz + rz * math.cos(q) + rng.uniform(-1, 1) * wobble) for q in np.linspace(0, math.tau, n, False) + start])
    out = []
    for i in range(len(R) - 1):
        for j in range(n):
            a, b, d, e = R[i][j], R[i][(j + 1) % n], R[i + 1][j], R[i + 1][(j + 1) % n]; k = pick(i, j); out += [((a, d, e), k), ((a, e, b), k)] if (i + j) % 2 else [((a, d, b), k), ((b, d, e), k)]
    if lid: out += [(tuple(R[0]), pick(0, 0)), (tuple(R[-1][::-1]), pick(len(R) - 2, 0))]
    return out


def lock(path, wide, c, lift=.35, side=(1, 0, 0)):
    """A strip folded down its middle: hair, a lapel, a strap. `wide` is its breadth at each point of the path."""
    P = np.array(path, float); s = np.array(side, float); out = []; W = [wide] * len(P) if np.isscalar(wide) else wide; o = P - P.mean(0); up = []
    for i in range(len(P)):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t = np.cross(s, d); t = t / max(np.linalg.norm(t), 1e-6); t = t if t[2] >= 0 or abs(t[2]) < .2 and t @ P[i] > 0 else -t; up.append(t)
    for i in range(len(P) - 1):
        L, M, R = ([P[j] - s * W[j] / 2 for j in (i, i + 1)], [P[j] + up[j] * W[j] * lift for j in (i, i + 1)], [P[j] + s * W[j] / 2 for j in (i, i + 1)]); out += [((L[0], L[1], M[0]), c), ((M[0], L[1], M[1]), c), ((M[0], M[1], R[0]), tone(c, .9)), ((R[0], M[1], R[1]), tone(c, .9))]
    return out


# --- a head: the chin is at 0 and the crown at 100, 0 in the middle, looking towards us before it is turned

MID = {"top": (100, -6), "line": (86, 32), "brow": (61, 43), "root": (53, 41), "tip": (36, 58), "base": (31.5, 48), "lip": (26, 48.5), "part": (21.5, 47), "low": (16, 47), "dent": (12.5, 43.5), "chin": (3, 45), "under": (1, 30), "crown": (92, -38), "back": (66, -50), "nape": (30, -36)}
SIDE = {"line2": (21, 83, 27), "temple": (33, 68, 14), "brow2": (14, 62, 40), "brow3": (28, 59, 28), "eyein": (6.5, 51, 37), "eyeup": (15, 56, 38), "eyeout": (26, 51.5, 29), "eyelow": (15.5, 46, 37), "wing": (7.6, 34, 45.5), "ridge": (4.5, 50, 40),
        "bone": (28, 43, 30), "cheek": (15, 37, 41.5), "ear": (36, 50, 4), "mouth": (12.5, 21.5, 41), "peak": (4, 26.8, 47.6), "jaw": (31, 19, 3), "jaw2": (16, 4.5, 36), "hollow": (24, 23, 28), "skull": (38, 74, -8), "side2": (24, 93, -10), "behind": (28, 74, -38), "behind2": (27, 44, -34), "neck": (16, 24, -26), "throat": (14, 5, 20)}
SKIN = (("top", "side2", "line"), ("line", "side2", "line2"), ("line2", "side2", "skull"), ("line2", "skull", "temple"), ("line", "line2", "brow2"), ("line", "brow2", "brow"), ("line2", "temple", "brow3"), ("line2", "brow3", "brow2"),
        ("brow", "brow2", "ridge"), ("brow", "ridge", "root"), ("brow2", "eyeup", "eyein"), ("brow2", "eyein", "ridge"), ("brow2", "brow3", "eyeup"), ("brow3", "eyeout", "eyeup"), ("eyein", "eyeup", "eyelow"), ("eyeup", "eyeout", "eyelow"), ("brow3", "temple", "eyeout"), ("temple", "ear", "eyeout"), ("eyeout", "ear", "bone"), ("eyeout", "bone", "eyelow"),
        ("root", "ridge", "tip"), ("ridge", "wing", "tip"), ("ridge", "eyein", "wing"), ("tip", "wing", "base"), ("eyein", "eyelow", "cheek"), ("eyein", "cheek", "wing"), ("eyelow", "bone", "cheek"), ("base", "wing", "peak"), ("base", "peak", "lip"), ("wing", "cheek", "mouth"), ("wing", "mouth", "peak"), ("cheek", "bone", "hollow"), ("cheek", "hollow", "mouth"),
        ("lip", "peak", "part"), ("peak", "mouth", "part"), ("part", "mouth", "low"), ("low", "mouth", "dent"), ("dent", "mouth", "jaw2"), ("dent", "jaw2", "chin"), ("mouth", "hollow", "jaw2"), ("bone", "ear", "jaw"), ("bone", "jaw", "hollow"), ("hollow", "jaw", "jaw2"), ("chin", "jaw2", "under"), ("jaw2", "throat", "under"), ("jaw2", "jaw", "throat"),
        ("temple", "skull", "ear"), ("skull", "behind", "behind2"), ("skull", "behind2", "ear"), ("ear", "behind2", "jaw"), ("jaw", "behind2", "neck"), ("side2", "behind", "skull"), ("top", "crown", "side2"), ("side2", "crown", "behind"), ("crown", "back", "behind"), ("behind", "back", "behind2"), ("back", "nape", "behind2"))
LIPS = {("lip", "peak", "part"), ("peak", "mouth", "part"), ("part", "mouth", "low")}


def features(look, seed, mood):
    """The corners of one face: whose it is, how old, and what it feels."""
    g = np.random.default_rng(seed * 13 + 5); u = lambda k: g.uniform(-k, k); mid = {k: np.array([0, *v], float) for k, v in MID.items()}; side = {k: np.array(v, float) for k, v in SIDE.items()}; child, she = look in ("boy", "girl", "baby"), look in ("woman", "girl", "old woman")
    nose, jaw, cheek, long = 1 + u(.16), 1 + u(.07), u(1.8), u(1.6)
    if she: jaw *= .87; nose *= .82
    if child: jaw *= .93; nose *= .62
    for d in (mid, side):
        for k, v in d.items():
            if k in ("tip", "base", "wing", "ridge"): v[2] = 43 + (v[2] - 43) * nose; v[1] += .6 * u(1)
            if k in ("jaw", "jaw2", "hollow", "chin", "throat"): v[0] *= jaw
            if k in ("jaw", "hollow") and she: v[1] += 2
            if k in ("chin", "under", "jaw2", "dent"): v[1] += long
            if k == "bone": v[0] += cheek; v[2] += 1.2 if she else 0
            if child: v[1] = v[1] if v[1] > 62 else 8 + v[1] * .87; v[0] *= 1.05 if k not in ("jaw2",) else 1.1
    if look.startswith("old"): side["hollow"] -= (2.5, 0, 2.5); side["bone"] += (1, 0, 1.5); side["cheek"] -= (0, 1, 1)
    drop = {"happy": 3.6, "sad": -2.8, "wonder": .3}.get(mood, .7); side["mouth"] += (1.8 if mood == "happy" else -1.0 if mood == "wonder" else 0, drop, 0)
    if mood == "happy": side["cheek"] += (1, 2.0, 1.4); side["eyelow"][1] += 1.0; mid["part"][1] -= .4
    if mood == "sad": side["brow2"] += (0, 1.6, 0); side["brow3"] -= (0, 1.6, 0)
    if mood == "wonder": side["brow2"][1] += 2.6; side["brow3"][1] += 2.2; mid["low"][1] -= 2.5; mid["dent"][1] -= 2.5; mid["chin"][1] -= 2; side["jaw2"][1] -= 2
    return mid, side


def skull(look, seed, mood, skin, lips):
    mid, side = features(look, seed, mood); out = []
    for f in SKIN:
        c = lips if f in LIPS else skin; a = [side[k] if k in side else mid[k] for k in f]; out.append((tuple(a[::-1]) if False else tuple(a), c)); out.append((tuple(v * (-1, 1, 1) for v in a[::-1]), c))
    fix = []
    middle = np.array([0, 48, -4.0])
    for a, c in out: a = [np.asarray(v) for v in a]; n = np.cross(a[1] - a[0], a[2] - a[0]); fix.append((tuple(a) if n @ (sum(a) / 3 - middle) > 0 else tuple(a[::-1]), c))
    return fix, mid, side


def eyes(sh, at, mid, side, look, mood, skin, hair):
    she, child = look in ("woman", "girl", "old woman"), look in ("boy", "girl", "baby"); dark = tone(skin, .34); big = 1.20 if child else 1.08 if she else 1.0; wide = {"wonder": 1.35, "happy": .80, "sad": .84, "calm": 1.07}.get(mood, 1.0) * big
    for s in (-1, 1):
        i, u, o, l = (side[k] * (s, 1, 1) for k in ("eyein", "eyeup", "eyeout", "eyelow")); c = (i + o) / 2 + (0, -.3, 2.2); a = (o - i) * .5 * min(big, 1.1); h = 2.9 * wide; P = lambda x, y, z=0.0: c + a * x + np.array([0, y, z + 1.6 * (1 - x * x)]); arc = lambda y, tilt=.5, n=7, r=1.0: [P(x, y * (1 - abs(x) ** 2.2) + tilt * x) for x in np.linspace(-r, r, n)]
        if mood == "shut": sh.ink([(tone(skin, .80), arc(h * .9) + arc(-h * .7)[::-1]), (dark, arc(-h * .55) + arc(-h * .55 - 1.3)[::-1])], at); 
        else:
            sh.ink([(tone(skin, .70), arc(h * 1.32, r=1.12) + arc(-h * 1.05, r=1.1)[::-1]), ((243, 236, 222), arc(h) + arc(-h * .82)[::-1])], at); ir = 3.3 * big * (.94 if mood == "wonder" else 1); ix = .30; ey = {"sad": -.7}.get(mood, 0)
            disc = lambda r, dx=0, dy=0: [P(ix + (r * math.cos(q) + dx) / max(np.linalg.norm(a), 1), float(np.clip(r * math.sin(q) + dy + ey, -h * .82, h * .92)), .1) for q in np.linspace(0, math.tau, 14, False)]
            sh.ink([((84, 56, 38), disc(ir)), ((26, 20, 20), disc(ir * .58)), ((250, 248, 240), disc(ir * .22, -1.1, 1.3)), (dark, arc(h + (1.7 if she else 1.2), r=1.08) + arc(h - .1)[::-1])] + ([(dark, [P(.86, h * .30), P(1.42, h * .95), P(1.0, h * .05)])] if she and not child else []), at)
        lift = {"wonder": 3.0, "happy": 1.0, "calm": .9}.get(mood, 0); inn, out_ = {"sad": (2.6, -2.2), "calm": (2.1, -.8), "happy": (1.0, -.6)}.get(mood, (.8, 0)); t = 1.5 if she or child else 2.3; b = c + (0, h + 4.6 + lift, 1.5)
        line = lambda y: [b + a * x * 1.18 + np.array([0, y * (1 - .55 * max(x, 0)) + inn * max(-x, 0) + out_ * max(x, 0) + 1.5 * (1 - x * x), 1.2 * (1 - x * x)]) for x in (-1, -.3, .35, 1.05)]
        sh.ink([(hair, line(t) + line(-t)[::-1])], at)


def ear(skin, x=-36.5):
    c = [(x - 1, 58, 0), (x - 4, 55, -8), (x - 3, 44, -8), (x, 38, -2), (x + 1, 48, 5)]; m = (x - 1.5, 48, -2); return [((m, c[i], c[(i + 1) % 5]), tone(skin, .97 if i % 2 else .86)) for i in range(5)]


def cap(c, seed, out=1.10, front=84, low=52, parting=0):
    """Hair that lies on the skull, from the forehead round to the nape: planes, no two alike."""
    g = np.random.default_rng(seed + 3); rows = []; n = 12
    for r, (hi, k) in enumerate(((1.0, .30), (.80, .80), (.42, 1.02), (0, .98))):
        row = []
        for j in range(n):
            q = j / n * math.tau; f = (1 + math.cos(q)) / 2; edge = low * (1 - f ** 1.4) + front * f ** 1.4; y = edge + (106 - edge) * hi + g.uniform(-1.6, 1.6); row.append((40 * out * k * math.sin(q) + g.uniform(-1, 1) - parting * hi, y, -5 + (44 * k * math.cos(q) if math.cos(q) < 0 else (38 if r < 3 else 36) * k * math.cos(q)) * out + g.uniform(-1, 1)))
        rows.append(row)
    top = (-parting, 107, -6); T = []
    for j in range(n):
        j2 = (j + 1) % n; T.append(((top, rows[0][j], rows[0][j2]), c))
        for a, b in zip(rows, rows[1:]): T += [((a[j], b[j], b[j2]), c), ((a[j], b[j2], a[j2]), tone(c, 1.08))] if j % 2 else [((a[j], b[j], a[j2]), c), ((a[j2], b[j], b[j2]), tone(c, .92))]
    return T


def tufts(c, seed, n=9, up=1.0):
    """A man's hair swept up and over: wedges folded along their ridge."""
    g = np.random.default_rng(seed + 9); out = []
    for i in range(n):
        x = -30 + 60 * ((i * 5) % n) / (n - 1); z = 30 - 9 * (i % 3); b = np.array([x * .82, 84 + 9 * (1 - (x / 34) ** 2) - (i % 3) * -3, z]); d = np.array([8 + g.uniform(-3, 6), (13 + g.uniform(-2, 4)) * up, 9 + g.uniform(-3, 5)]); w = 9 + g.uniform(0, 3); l, r, ridge, tip = b + (-w, -3, -6), b + (w, -5, 0), b + d * .5 + (-2, 6, 3), b + d; out += [((l, r, ridge), c), ((l, ridge, tip), tone(c, 1.12)), ((ridge, r, tip), tone(c, .86))]
    return out


def tresses(c, seed, end, front=True, curl=0.0, side=0):
    """Long hair: folded strips that fall from the parting, some before the shoulder, some behind."""
    g = np.random.default_rng(seed + 21); out = []; sides = ((-1, 7), (1, 4)) if front else ((-1, 5), (1, 5), (0, 3))
    for s, n in sides:
        if side and s != side: continue
        for i in range(n):
            f = i / max(n - 1, 1); wave = lambda k: curl * math.sin(k * 2.4 + i * 1.3) * 5
            if front: z0 = (4 if s < 0 else 14) - 30 * f; path = [(s * 7, 100 + g.uniform(-1, 2), z0 * .7), (s * (31 + 3 * f), 82, z0 + 6), (s * (41 + g.uniform(-1, 3)), 56, z0 - 2 + wave(1)), (s * (43 + g.uniform(-3, 3)) + wave(2), 26, z0 - 5), (s * (36 + g.uniform(-6, 4)), end + g.uniform(-9, 6), z0 + 2)]; w = [10, 17, 17, 16, 3]
            else: x = s * (12 + 28 * f) if s else -10 + 10 * i; path = [(x * .5, 96, -30), (x, 70, -44), (x * 1.08, 30, -42 + wave(1)), (x + g.uniform(-5, 5), end + g.uniform(-8, 6), -34)]; w = [16, 22, 22, 6]
            out += lock(path, w, tone(c, 1 + g.uniform(-.10, .12)), .30, (0, 0, -1) if front and s < 0 else (0, 0, 1) if front else (1, 0, 0))
    return out


def hat(sh, at, w):
    """What is worn on the head."""
    import cutouts
    ink = cutouts.ink; I = lambda c: ink(c); lay = lambda f, **k: sh.lay(f, at, **k)
    if w == "chef": lay(loft([(136, 28, 26, 0, -6), (128, 44, 42, 0, -6), (112, 46, 44, 0, -6), (99, 38, 40, 0, -4)], I("white"), 10, wobble=1.4)); lay(loft([(100, 39, 41, 0, -3), (82, 42, 43, 0, -2)], tone(I("white"), .95), 10))
    elif w in ("police", "pilot", "sailor"): c = I("white" if w == "sailor" else "navy"); lay(loft([(113, 44, 42, 0, -4), (104, 52, 50, 0, -2), (93, 41, 42, 0, -2)], c, 10)); lay(loft([(94, 41.5, 42.5, 0, -2), (83, 42, 43, 0, -2)], tone(c, .72), 10)); (lay(peak(I("black"), 84, 44)), lay([(((-5, 104, 47), (0, 96, 47), (5, 104, 47)), I("gold")), (((-5, 104, 47), (5, 104, 47), (0, 110, 47)), I("gold"))])) if w != "sailor" else None
    elif w == "soldier": lay(loft([(110, 26, 24, -6, -6), (103, 46, 42, -6, -4), (90, 42, 43, -1, -2), (83, 41, 43, 0, -2)], I("sage"), 9, wobble=1.6)); lay([(((-26, 96, 40), (-20, 89, 42), (-15, 96, 43)), I("gold"))])
    elif w in ("farmer", "hat", "explorer"): c = I({"farmer": "sand", "hat": "charcoal", "explorer": "kraft"}[w]); lay(loft([(86, 74, 72, 0, -2), (83, 73, 71, 0, -2)], c, 12, wobble=1.2)); lay(loft([(118, 24, 22, 0, -4), (113, 35, 33, 0, -4), (87, 41, 42, 0, -2)], c, 9, wobble=1.0)); lay(loft([(96, 40, 40.5, 0, -2.4), (87, 41.8, 42.6, 0, -2)], I("oxblood"), 9))
    elif w == "worker": lay(loft([(112, 18, 18, 0, -4), (106, 38, 38, 0, -4), (85, 45, 46, 0, -2)], I("gold"), 10)); lay(loft([(86, 50, 56, 0, 2), (83, 50, 56, 0, 2)], tone(I("gold"), .95), 10))
    elif w in ("king", "queen"): n = 9; pts = [(40 * math.sin(q), math.cos(q) * 41 - 3) for q in np.linspace(0, math.tau, n * 2, False)]; lay([(tuple((pts[k % (n * 2)][0] * m, y, pts[k % (n * 2)][1] * m) for k, y, m in ((i, 84, 1), (i + 1, 84, 1), (i + 2, 84, 1), (i + 2, 96, 1.04), (i + 1, 116, 1.12), (i, 96, 1.04))), I("gold")) for i in range(0, n * 2, 2)], both=True)
    elif w == "nurse": lay(loft([(108, 24, 14, 0, 4), (92, 30, 18, 0, 12)], I("white"), 6)); lay([(((-2, 105, 29), (-2, 95, 32), (2, 95, 32), (2, 105, 29)), I("red")), (((-6, 102, 30), (-6, 98, 31), (6, 98, 31), (6, 102, 30)), I("red"))])
    elif w == "wizard": lay(loft([(86, 64, 62, 0, -2), (83, 63, 61, 0, -2)], I("navy"), 10)); lay(loft([(142, 2, 2, -14, -10), (120, 17, 16, -4, -6), (87, 40, 41, 0, -2)], I("navy"), 8, wobble=1.2))
    elif w == "cap": lay(loft([(109, 16, 16, 0, -5), (102, 36, 36, 0, -4), (84, 41.5, 43, 0, -2)], I("red"), 9)); lay(peak(I("red"), 85, 56))


def peak(c, y, out):
    a = [(28 * math.sin(q), y, 32 * math.cos(q)) for q in (-1, -.5, 0, .5, 1)]; b = [(34 * math.sin(q), y - 5 - 2 * math.cos(q), 26 + out * .85 * math.cos(q)) for q in (-1, -.5, 0, .5, 1)]; return [((a[i], b[i], b[i + 1], a[i + 1]), tone(c, 1 + .1 * (i % 2))) for i in range(4)]


@functools.lru_cache(64)
def head(look, seed, wears, mood, skin, hair, long):
    import cutouts
    sh = Sheet(170, 190, seed * 5 + 1); at = (77, 148); she = look in ("woman", "girl", "old woman"); lay = lambda f, **k: sh.lay(f, at, **k); full = wears in ("chef", "astronaut", "hood"); tail = she and not full
    if wears == "astronaut": lay(loft([(118, 24, 24, 0, -4), (106, 50, 50, 0, -4), (50, 62, 60, 0, -4), (4, 48, 48, 0, -4), (-10, 32, 32, 0, -4)], cutouts.ink("white"), 10))
    if wears == "hood": lay(loft([(112, 14, 14, 0, -12), (92, 48, 46, 0, -8), (40, 52, 50, 0, -8), (-34, 52, 40, 0, -4)], cutouts.ink("charcoal"), 9, wobble=2))
    if tail and long != 1: lay(tresses(hair, seed, 2 if long == 0 else -24, False, .6 * (seed % 2)), both=True)
    lay(loft([(14, 17, 17, 0, -8), (-8, 16, 16, 0, -6), (-40, 20, 18, 0, -5)], tone(skin, .90), 8))
    if tail and long != 1: lay(tresses(hair, seed, 0 if long == 0 else -22, True, .7 * (seed % 2), 1), both=True)
    lips = tuple(np.array(tone(skin, .80)) * .55 + np.array((168, 74, 66)) * .45) if she else tone(skin, .80); f, mid, side = skull(look, seed, mood, skin, lips); lay(f, shadow=.5, crease=.55, jitter=.02, soft=.72); lay(ear(skin), shadow=.2)
    eyes(sh, at, mid, side, look, mood, skin, tone(hair, .8) if hair[0] < 200 else (196, 188, 174))
    dark = tone(skin, .36); b = mid["base"]; sh.ink([(tone(skin, .5), [b + (s * 1.6, .2, .4), b + (s * 5.0, 1.5, -1.2), b + (s * 4.6, .1, -1.2)]) for s in (-1, 1)], at)
    if look == "old man" or look == "man" and long == 2:   # a beard
        J = side; lower = mid["chin"] + (0, -9 if look == "old man" else -3, 1); B = lambda k, s, o=(1.5, 0, 2): (J[k] + o) * (s, 1, 1); u = mid["lip"] + (0, -.5, 2.0); under = mid["low"] + (0, -3, 2)
        for s in (-1, 1): e = B("ear", s, (1.0, -10, 2)); j = B("jaw", s, (2, -3, 2)); h = B("hollow", s); c = B("mouth", s, (2.5, 0, 2)); q = B("jaw2", s, (2, -5, 3)); fs = [(e, j, h), (h, j, q), (h, q, c), (c, q, under), (under, q, lower)]; lay([(a if s > 0 else a[::-1], tone(hair, 1.05 - .07 * i)) for i, a in enumerate(fs)], both=True, shadow=.15); lay([((c, u + (0, 2.2, 0), u - (0, .8, 0)), hair)], both=True, shadow=.1)
    m0, m1 = mid["part"], side["mouth"]; dark = tone(skin, .36); L, R = m1 * (-1, 1, 1), m1
    if mood == "happy": sh.ink([((112, 40, 40), [L, m0 + (-5, 1.2, .5), m0 + (5, 1.2, .5), R, m0 + (6, -5.0, 0), m0 + (-6, -5.0, 0)]), ((246, 240, 228), [L * .9 + m0 * .1, m0 + (-5, 1.0, .6), m0 + (5, 1.0, .6), R * .9 + m0 * .1, m0 + (5, -1.8, .4), m0 + (-5, -1.8, .4)])], at)
    elif mood == "wonder": sh.ink([((92, 36, 38), [m0 + (5.2 * math.cos(q), -2 + 4.6 * math.sin(q), .4) for q in np.linspace(0, math.tau, 9, False)])], at)
    else: sh.ink([(dark, [L, m0 + (0, .75, .4), R, m0 + (0, -.75, .4)])], at)
    if look.startswith("old"): sh.ink([(tone(skin, .76), [np.array(p) * (s, 1, 1) for p in ((10, 36, 46), (15, 27, 42), (15.8, 27, 42), (11, 36.5, 46))]) for s in (-1, 1)] + [(tone(skin, .80), [(-12, y, 38.5), (0, y + 1, 41), (12, y, 38.5), (0, y + .2, 41)]) for y in (70, 76)], at)
    if look == "baby": lay([(((-9, 98, 18), (0, 90, 32), (5, 104, 10)), hair), (((5, 104, 10), (0, 90, 32), (12, 97, 20)), tone(hair, .9))], both=True)
    elif full: pass
    elif look == "old man": lay([f for f in cap(hair, seed, 1.06, 100, 34) if np.mean([p[1] for p in f[0]]) < 70])
    else:
        lay(cap(hair, seed, 1.09 if she else 1.06, 88 if she else 86, 30 if she else 38, 8 if she else 0))
        if not she and wears in (None, "suit", "teacher", "priest", "doctor", "scarf"): lay(tufts(hair, seed, 9, (.45, .8, 1.05)[long]), both=True) if hair[0] < 200 else None
        if she: lay([(((30, 98, 14), (26, 82, 32), (37, 56, 20)), hair), (((30, 98, 14), (37, 56, 20), (46, 60, -8)), tone(hair, .85))], both=True, shadow=.2)
        if she and long == 1: lay(loft([(98, 8, 8, -4, -56), (90, 17, 16, -4, -58), (76, 17, 16, -4, -58), (68, 8, 8, -4, -54)], hair, 7, wobble=1.4)); lay([(((-2, 100, 26), (-30, 80, 26), (-22, 88, 34)), tone(hair, 1.1)), (((2, 100, 26), (24, 88, 34), (32, 76, 24)), tone(hair, .95))], both=True)
        elif she: lay(tresses(hair, seed, 0 if long == 0 else -22, True, .7 * (seed % 2), -1), both=True)
    if wears == "hood": lay([(tuple((x * s, y, z) for x, y, z in p)[::s], cutouts.ink("charcoal")) for s in (-1, 1) for p in (((0, 112, 14), (0, 96, 40), (34, 84, 30)), ((0, 112, 14), (34, 84, 30), (48, 88, 0)), ((48, 88, 0), (34, 84, 30), (37, 40, 22)), ((48, 88, 0), (37, 40, 22), (52, 36, -4)), ((52, 36, -4), (37, 40, 22), (22, -14, 30)), ((52, 36, -4), (22, -14, 30), (46, -36, 10)))], both=True)
    if wears == "scarf": r = cutouts.ink("red"); lay(loft([(6, 25, 25, 0, -4), (-4, 32, 32, 0, -3), (-18, 28, 28, 0, -3)], r, 9, wobble=2)); lay(lock([(8, -10, 28), (10, -26, 32), (8, -40, 32)], 13, tone(r, .92)), both=True)
    if wears == "astronaut": g = cutouts.ink("white"); n = 10; o, i = ([(m * math.sin(q), 50 + m2 * math.cos(q), z) for q in np.linspace(0, math.tau, n, False)] for m, m2, z in ((54, 56, 30), (40, 42, 44))); lay([((o[k], i[k], i[(k + 1) % n], o[(k + 1) % n]), tone(g, .9 + .1 * (k % 2))) for k in range(n)], both=True)
    if wears: hat(sh, at, wears)
    return sh.done()


# --- a body. The numbers are those of the drawings in cutouts.piece, so every joint stays where it was

def on(rings, q, y, out=1.03):
    """A point on a coat: q round from the front, y up."""
    R = sorted(rings, key=lambda r: r[0]); i = max(min(sum(r[0] < y for r in R), len(R) - 1), 1); a, b = R[i - 1], R[i]; u = (y - a[0]) / (b[0] - a[0]); rx, rz = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u; return (rx * out * math.sin(q), y, rz * out * math.cos(q))


def trunk(look, seed, wears, skin, top, low, gown):
    import cutouts
    ink = cutouts.ink; sh = Sheet(104, 164, seed * 5 + 2); at = (52, 152); she = look in ("woman", "girl", "old woman"); child = look in ("boy", "girl", "baby"); white = ink("white"); style = (seed // 3) % 4
    k = .86 if she else .94 if child else 1.0; waist = .74 if she else .98 if look.startswith("old") else .88; R = [(140, 13, 12), (130, 38 * k, 16), (104, 43 * k, 21), (48, 39 * k * waist, 18), (2, 38 * k, 20)]; c = lambda y, q, o=1.04: on(R, q, y, o)
    if wears == "worker": style = 2
    coat = wears in ("suit", "doctor", "teacher", "priest", "pilot", "police", "king", "queen", "soldier", "explorer") or wears is None and style in (0, 3) and not child; sh.lay(loft(R, top, 9, .35, wobble=1.6, seed=seed + 1), at)
    P = lambda *pts, col=top, o=1.04, **m: sh.lay([(tuple(on(R, q, y, o) for q, y in pts), col)], at, both=True, **m)
    if coat and wears not in ("king", "queen", "soldier", "explorer"):
        inner = white if wears else [white, ink("bone"), ink("grey")][seed % 3]; deep = 60 if wears else 4; V = [(-.42, 138), (0, deep), (.42, 138), (0, 141)] if wears else [(-.36, 139), (-.26, 70), (-.40, 4), (.40, 4), (.26, 70), (.36, 139), (0, 141)]
        P(*V, col=inner, o=1.03, shadow=.1)
        if not wears: [P((s * .36, 139), (s * .27, 72), (s * .1, 60), (0, 100), col=tone(inner, .94), o=1.032, shadow=0) for s in (-1,)]
        if wears and wears != "doctor": tie = ink("red") if wears == "suit" else ink("black"); P((-.07, 130), (.07, 130), (.13, 78), (0, 66), (-.13, 78), col=tie, o=1.07, shadow=.2); P((-.10, 134), (.10, 134), (.05, 126), (-.05, 126), col=tone(tie, 1.1), o=1.09, shadow=.2)
        for s in (-1, 1): a = .42 if wears else .36; P((s * a, 139), (s * (a + .42), 116), (s * (a + .24), 110), (s * (a + .36), 104), (s * .06 if wears else s * .30, deep + 6 if wears else 58), col=tone(top, 1.10 if s < 0 else .98), o=1.09, shadow=.35)
        for s in (-1, 1): P((s * .10, 142), (s * .60, 141), (s * .58, 126), (s * .30, 121), col=inner if wears else tone(top, 1.16), o=1.12, shadow=.3)
        if wears: [P((-.03, y), (.05, y), (.05, y - 4), (-.03, y - 4), col=tone(top, .5), o=1.06, shadow=.2) for y in (52, 32)]
        P((-.95, 44), (-.45, 44), (-.45, 38), (-.95, 38), col=tone(top, 1.08), o=1.05, shadow=.3)
    elif wears in ("soldier", "explorer") or wears is None and style == 1:   # a shirt with a collar, a pocket and buttons
        P((-.05, 134), (.05, 134), (.07, 4), (-.07, 4), col=tone(top, 1.1), o=1.04, shadow=.2); [P((s * .02, 142), (s * .62, 142), (s * .56, 124), (s * .24, 116), col=tone(top, 1.16), o=1.11, shadow=.35) for s in (-1, 1)]; P((-.85, 100), (-.36, 100), (-.36, 78), (-.60, 73), (-.85, 78), col=tone(top, 1.08), o=1.05, shadow=.3); P((-.87, 102), (-.34, 102), (-.34, 94), (-.60, 90), (-.87, 94), col=tone(top, .95), o=1.07, shadow=.25)
        [P((-.03, y), (.03, y), (.03, y - 3), (-.03, y - 3), col=tone(top, .5), o=1.06, shadow=.1) for y in (108, 84, 60, 36)]
        if wears == "soldier": [P((q, 98), (q + .13, 98), (q + .13, 90), (q, 90), col=ink(n), o=1.05, shadow=.2) for q, n in ((.38, "red"), (.51, "gold"), (.64, "blue"))]
    elif wears == "chef": P((-.55, 136), (.30, 136), (.42, 4), (-.42, 4), col=tone(white, 1.04), o=1.05, shadow=.3); [P((q, y), (q + .07, y), (q + .07, y - 4), (q, y - 4), col=ink("grey"), o=1.08, shadow=.15) for q in (-.36, .10) for y in (112, 90, 68)]
    elif wears == "worker": [P((-1.5, y), (-.75, y), (0, y), (.75, y), (1.5, y), (1.5, y - 9), (.75, y - 9), (0, y - 9), (-.75, y - 9), (-1.5, y - 9), col=ink("white"), o=1.04, shadow=.15) for y in (86, 48)]
    elif wears in ("king", "queen"): [sh.lay(lock([on(R, s * .75, 138, 1.05), on(R, s * .45, 90, 1.1), on(R, s * .35, 4, 1.1)], 14, white, .2), at, both=True) for s in (-1, 1)]
    elif wears == "astronaut": P((-.45, 100), (.45, 100), (.45, 70), (-.45, 70), col=ink("blue"), o=1.12, shadow=.4); [P((q, 92), (q + .16, 92), (q + .16, 84), (q, 84), col=ink(n), o=1.16, shadow=.2) for q, n in ((-.32, "red"), (-.06, "gold"), (.18, "white"))]
    else:   # a jumper: a rolled neck, ribs at the hem and one diagonal fold
        sh.lay(loft([(150, 14, 13), (138, 18, 16), (133, 20, 17)], tone(top, 1.08), 9, wobble=.6), at, shadow=.25); P((-.75, 118), (-.15, 80), (-.55, 52), col=tone(top, 1.07), o=1.03, shadow=.08); P((.55, 112), (.75, 60), (.05, 40), col=tone(top, .93), o=1.03, shadow=.08)
    if not gown and wears not in ("doctor", "chef", "astronaut") and not (coat and wears is None): sh.lay(loft([(9, 39.5 * k, 21), (1, 39.5 * k, 21)], tone(low, .72), 10, .31), at, shadow=.25)
    return sh.done()


def limb(w, h, rings, c, seed, more=(), at=None, turn=.25, n=6):
    sh = Sheet(w, h, seed, turn=turn); at = at or (w / 2, h); sh.lay(loft([(h - y, *r) for y, *r in rings], c, n, .2, wobble=1.5, seed=seed), at); [sh.lay(f, at, both=True, shadow=.35) for f in more]; return sh.done()


def hand(skin, y):
    """A closed, gently curled hand hanging from the wrist at y, thumb forward."""
    p = loft([(y, 6.5, 5.5), (y - 9, 10.5, 6, 1), (y - 19, 10, 6, 2), (y - 29, 6, 4.5, 4)], skin, 6, .2); t = [((((8, y - 5, 5)), (15, y - 14, 6), (10, y - 13, 9)), tone(skin, 1.05)), (((15, y - 14, 6), (14, y - 22, 6), (10, y - 13, 9)), tone(skin, .92))]; f = [(((x, y - 15, 7.5), (x - .2, y - 27 + abs(x - 2) * .4, 7), (x + .9, y - 27 + abs(x - 2) * .4, 7), (x + .9, y - 15, 7.5)), tone(skin, .74)) for x in (-2.5, 1.5, 5.5)]; return [p, t, f]


def piece(a, part, q, gown):
    """One part of a body, in the size cutouts.piece gives it."""
    skin, top, low, w, look, seed = q["skin"], q["top"], q["low"], q["wears"], a["look"], int(a.get("seed", 0)); she = look in ("woman", "girl", "old woman"); child = look in ("boy", "girl", "baby"); s = seed * 5 + 3; slim = .86 if she else .95 if child else 1.0
    if part == "trunk": return trunk(look, seed, w, skin, top, low, gown)
    if part == "gown":
        sh = Sheet(150, 150, s); c = top; g = np.random.default_rng(s); n = 14; R = [(146, 27, 19), (100, 43, 33), (6, 62, 48)]; pts = [[((rx + (3.0 if j % 2 else -3.0) * (i / 2)) * math.sin(u), y + (g.uniform(-2, 2) if i == 2 else 0), (rz + (3.0 if j % 2 else -3.0) * (i / 2)) * math.cos(u)) for j, u in enumerate(np.linspace(0, math.tau, n, False))] for i, (y, rx, rz) in enumerate(R)]
        sh.lay([(f, tone(c, 1.06 if j % 2 else .94)) for a_, b_ in zip(pts, pts[1:]) for j in range(n) for f in ((a_[j], b_[j], b_[(j + 1) % n]), (a_[j], b_[(j + 1) % n], a_[(j + 1) % n]))], (75, 150)); sh.lay(loft([(149, 28, 20), (140, 29.5, 21.5)], tone(c, .74), 10), (75, 150), shadow=.25); return sh.done()
    if part == "lap":   # the same dress on somebody who sits: over the thighs, over the knee, and down
        sh = Sheet(176, 130, s); c = top; g = np.random.default_rng(s); up = [(4, 124), (44, 126), (92, 125), (138, 121), (158, 108), (163, 78), (170, 38)]; lo = [(1, 80), (36, 77), (66, 76), (92, 74), (103, 65), (105, 52), (103, 34)]; rows = [[(a_[0] + (b_[0] - a_[0]) * k + g.uniform(-1.2, 1.2) * (0 < k < 1), a_[1] + (b_[1] - a_[1]) * k, 24 * math.sin(math.pi * (.18 + .72 * k)) + (4 if n % 2 else -4)) for a_, b_ in zip(up, lo)] for n, k in enumerate((0, .22, .46, .72, 1))]
        sh.lay([(f, tone(c, 1.06 if (i + j) % 2 else .95)) for i, (r, q_) in enumerate(zip(rows, rows[1:])) for j in range(len(r) - 1) for f in ((r[j], q_[j], q_[j + 1]), (r[j], q_[j + 1], r[j + 1]))], (0, 130), both=True); return sh.done()
    if part == "arm": m = slim; return limb(44, 100, [(1, 9 * m, 8), (12, 16.5 * m, 13), (58, 14 * m, 12, -1), (90, 13.5 * m, 11), (99, 9 * m, 7)], top, s)
    if part == "fore":
        bare = child or q["long"] == 1 and w is None; m = slim; more = hand(skin, 38); H = 116; F = [(1, 7 * m, 6), (9, 12.5 * m, 11), (40, 11.5 * m, 10), (74, 9 * m, 8)]
        if bare: return limb(44, H, [(1, 6 * m, 5), (9, 10.5 * m, 9), (38, 9.5 * m, 8), (78, 6.6, 5.6)], skin, s, [loft([(H - 3, 12.5 * m, 11), (H - 17, 13.5 * m, 12)], tone(top, 1.08), 7, .2), *more])
        cuff = [loft([(H - 68, 11.5 * m, 9.8), (H - 80, 11.8 * m, 10.2)], tone(top, 1.12) if w is None else ink_white(w, top), 7, .2)]; return limb(44, H, F, top, s, [*more, *cuff])
    if part == "thigh": c = skin if gown else low; m = .80 if gown else slim; return limb(56, 110, [(2, 13 * m, 12), (14, 19 * m, 17), (66, 16 * m, 15), (90, 14.4 * m, 13.6), (101, 13 * m, 12), (109, 7.5 * m, 8)], c, s, [] if gown else [lock([(1, 104, 17), (1, 60, 15.5), (0, 6, 12)], 4, tone(c, 1.10), .25)])
    shoe = "black" if w in ("police", "soldier", "worker") else q["shoe"]; import cutouts; shoe = cutouts.ink(shoe); short = child or gown; c = skin if short else low; m = .74 if short else slim; X = -19; H = 124; sh = Sheet(92, H, s, turn=.25); at = (46, H)
    foot = {k: v for k, v in dict(h0=(X - 12, 24, 6), h1=(X + 13, 26, 7), h2=(X - 13, 2, 7), t0=(X + 27, 15, 9), t1=(X + 48, 10, 6), t2=(X + 53, 2, 4), b=(X + 22, 2, 14), k=(X + 6, 14, 14)).items()}; f = [("h0", "k", "h1"), ("h0", "h2", "k"), ("h2", "b", "k"), ("k", "b", "t0"), ("h1", "k", "t0"), ("t0", "b", "t1"), ("t1", "b", "t2")]
    sh.lay(loft([(123, 8 * m, 8, X), (115, 13.6 * m, 12, X), (103, 14.6 * m, 13.4, X), (64, 13 * m, 12.5, X), (30, (10.5 if short else 12.5) * m, 10, X), (20, (8.5 if short else 12.5) * m, 9, X)], c, 7, .2, wobble=.7, seed=s), at)
    sh.lay([(tuple(foot[k] for k in t), tone(shoe, 1.0 + .06 * (i % 3))) for i, t in enumerate(f)], at, both=True, shadow=.3); sh.lay([(((X - 14, 3.5, 8), (X - 14, 0, 8), (X + 54, 0, 8), (X + 54, 3.0, 8)), tone(shoe, .6) if sum(shoe) > 200 else (120, 104, 84))], at, both=True, shadow=.2)
    if child: sh.lay(loft([(38, 9.4, 9.8, X), (22, 9.6, 10, X)], cutouts.ink("white"), 7, .2), at, shadow=.25)
    elif not short: sh.lay(loft([(27, 13.2 * m, 11, X), (19, 14 * m, 11.8, X)], tone(low, 1.12), 7, .2), at, shadow=.35)
    return sh.done()


def ink_white(w, top):
    import cutouts
    return cutouts.ink("white") if w in ("suit", "teacher", "police", "pilot", "priest") else tone(top, 1.12)
