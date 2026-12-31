"""What things do to each other: every verb is a movement of real paper, worked out from where the things already lie."""
import math
import random

import numpy as np

import physics
from lens import Item

ALONE = ("fly", "drive", "walk", "fall", "sink", "rise", "shake", "spin", "rock", "tip", "open", "break", "drain", "pile", "cross_out", "drop", "drift", "topple")
BETWEEN = ("pass", "send", "take", "join", "part", "block", "wrap", "chase", "circle", "knock")
LASTS = {"fly": 2.6, "drive": 2.4, "walk": 2.6, "fall": 2.2, "sink": 2.4, "rise": 1.6, "shake": 1.0, "spin": 1.2, "rock": 2.4, "tip": 1.3, "open": 1.2, "break": 1.3, "drain": 2.6, "pile": 1.8, "cross_out": .9,
         "pass": 1.3, "send": 1.6, "take": 1.2, "join": 1.2, "part": 1.2, "block": .6, "wrap": 1.2, "chase": 2.8, "circle": 2.8, "drop": 1.5, "drift": 2.4, "topple": 2.4, "knock": 1.9}
ARRIVES = ("fly", "drive", "rise", "walk", "chase", "drop", "drift")      # the movement is how the thing comes in, unless it is already there


def clamp(x): return min(max(x, 0.0), 1.0)
def ease(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def out(x, p=3): return 1 - (1 - clamp(x)) ** p


def listed(b):
    """The beat's acts that can be filmed; anything unknown is left out."""
    a = b.get("act") or []; ids = {q["id"] for q in b.get("assets") or []}
    return [q for q in (a if isinstance(a, list) else [a]) if isinstance(q, dict) and q.get("from") in ids and (q.get("verb") in ALONE or q.get("verb") in BETWEEN and q.get("to") in ids)]


def ignored(b):
    a = b.get("act") or []; good = listed(b)
    return [q for q in (a if isinstance(a, list) else [a]) if not any(q is g for g in good)]


def play(scene):
    """Give the things on this table their movements, and follow them with the camera."""
    for a in sorted(listed(scene.b), key=lambda a: scene.when(a, 1.0)):
        find = lambda i: next((q for q in scene.things if i and q.tex == scene.tex(scene.assets[i])), None)
        q, to, what = find(a["from"]), find(a.get("to")) if a.get("to") in scene.assets else None, find(a.get("what")) if a.get("what") in scene.assets else None
        if not q or a["verb"] in BETWEEN and not to: continue
        Act(scene, a, q, to, what)


class Act:
    def __init__(self, scene, a, q, to, what):
        self.s, self.a, self.q, self.to, self.what = scene, a, q, to, what; v = a["verb"]; self.long = LASTS[v]; self.pull, self.lively = scene.set["gravity"], scene.set["bounce"]
        first = v in ARRIVES and not (scene.carried and q is scene.carried[0]) and not getattr(q, "stayed", False) and not (v in ("walk", "chase") and to) and abs(scene.when(a, 1.0) - scene.when(scene.assets[a["from"]], 9)) < 1.0 and not (len(scene.assets) == 1 and not scene.place_name and scene.when(a, 1.0) > scene.start + 1.6)
        if v in BETWEEN and to and not first:   # the one it happens to is there by then, even if its own word comes later
            due = max(scene.when(a, 1.0) - .55, scene.start + .3)
            if to.how != "there" and to.at > due:
                for o in scene.things:
                    if getattr(o, "on", None) is to:
                        tap = next((i for i, q in enumerate(scene.sounds) if o.tex == "tape" and q[:2] == (o.born, "tap")), None); o.born += due - to.at
                        if tap is not None: scene.sounds[tap] = (o.born, *scene.sounds[tap][1:])
                to.at = due
        self.t = scene.when(a, 1.0) if first else max(scene.when(a, 1.0), q.at + .55, *(o.at + .55 for o in (to, what) if o)); self.t = max(min(self.t, scene.end - self.long * .8), scene.start + .05)
        alone = not any(o is not q and o.how != "there" and o.at < scene.start + .8 for o in scene.things)
        if first and alone and self.t > scene.start + .4: end = self.t + self.long * .7; self.t = scene.start + (.05 if v == "rise" else .4); self.long = max(self.long, end - self.t)   # nothing else is there to look at, so it sets off early and is there by the word
        self.long = min(self.long, max(scene.end - self.t - .1, .5)); self.first = first; self.air = scene.place_name in ("sky", "night")
        for o in (q, to, what):
            if o and not hasattr(o, "now"): o.now = [o.x, o.y]
        scene.acted.append((self.t, self.t + self.long)); getattr(self, v)()

    # --- tools
    def u(self, t, k=1.0): return clamp((t - self.t) / (self.long * k))
    def wide(self, q): return q.h * self.s.k.aspect[q.tex]
    def sound(self, at, k, g=.8): self.s.sounds.append((self.t + at, k, g))
    def do(self, q, f): q.acts.append(f)

    def enter(self, how="slide"):
        """This movement brings the thing in, so nothing else does."""
        q = self.q
        for o in self.s.things:
            if getattr(o, "on", None) is q: o.born = self.t
        q.at = q.born = self.t; q.born_by_act = True; q.how, q.sound = "there", None; self.sound(.05, how, .8); q.comes = [(self.t, self.t + self.long)]

    def go(self, q, x, y, lift=0.0, turn=0.0, at=0.0, k=1.0, grow=1.0, stay=False):
        """Carry a thing to a new place on the table, over what lies between, and leave it there."""
        dx, dy = x - q.now[0], y - q.now[1]; q.now = [x, y]
        def f(i, t):
            u = clamp((t - self.t - at) / (self.long * k)); e = ease(u) * .85 + out(u) * .15; i.x += dx * e; i.y += dy * e; i.z += lift * math.sin(math.pi * u) + (.5 * e if stay else 0); i.rz += turn * e; i.w *= 1 + (grow - 1) * e; i.h *= 1 + (grow - 1) * e
            if 0 < u < 1 and lift: i.wave = (.05 * math.sin(math.pi * u), 1.3, .9, t * 9)
        self.do(q, f)

    def look(self, *spots, d=None, late=0.0):
        """Frame everything named, just as it starts to happen."""
        p = np.array(spots); mid = (p.min(0) + p.max(0)) / 2; reach = max(p[:, 0].max() - p[:, 0].min() + max(6.0, (self.wide(self.q) + (self.wide(self.to) if self.to else 0)) / 2 + 1.0), (p[:, 1].max() - p[:, 1].min() + 5.2) * 1.7, 8.0)
        after = self.t + self.long; more = [o.at for o in self.s.things if o.how != "there" and o.at > after]; rest = min([self.s.end, *more, *(self.s.when(a, 1.0) for a in listed(self.s.b) if self.s.when(a, 1.0) > self.t + .3)])   # and keep it there until something else happens
        self.s.follow(self.t - .15 + late, max(after, rest - .6), mid[0] * .92, mid[1] * .8, d or min(reach * 1.0 + 1.0, 15.4))

    def notes(self, a, b, n, big=1.05, fan=.5):
        """Money on its way, one note after another."""
        r = random.Random(int(self.t * 100)); jit = [(r.uniform(-fan, fan), r.uniform(-fan, fan), r.uniform(0, 6)) for _ in range(n)]; each = self.long * .55; gap = (self.long - each) / max(n - 1, 1); asp = self.s.k.aspect["note"]
        def f(t):
            made = []
            for c, (jx, jy, p) in enumerate(jit):
                u = (t - self.t - c * gap) / each
                if not 0 < u < 1: continue
                v = ease(u) * .6 + u * .4; k = min(1, 6 * u, 6 * (1 - u)); y = a[1] + (b[1] - a[1]) * v + jy * math.sin(math.pi * v) + 1.0 * math.sin(math.pi * v)
                made.append(Item("note", h=big * k, w=big * k * asp, x=a[0] + (b[0] - a[0]) * v + jx * math.sin(math.pi * v), y=y, z=1.4 + 1.8 * math.sin(math.pi * v), rz=.25 * math.sin(t * 5 + p), rx=.3 * math.sin(t * 6 + p), ry=.4 * math.cos(t * 5 + p), order=2, fibre=.2, grid=(12, 6), wave=(.06, 1.6, .8, t * 7 + p)))
            return made
        self.s.extra.append(f)
        for c in range(0, n, 2): self.sound(c * gap, "flick", .4)

    # --- alone
    def fly(self):
        q = self.q; x, y = q.now
        if self.to: self.go(q, self.to.now[0], self.to.now[1] + .6, lift=3.4, turn=-.12, stay=True); self.sound(0, "whoosh", .9); self.look((x, y), tuple(q.now)); return
        s = self.a.get("side") or 1; w = self.wide(q)
        if self.first: self.enter("whoosh")
        t0 = self.t; self.s.stream(t0, 2.6 * s)
        def f(i, t):
            u = out((t - t0) / max(1.9, self.long * .7)) if self.first else 1; a = t - t0; i.x -= s * (1 - u) * (11 + w); i.y += -(1 - u) * 2.4 + .16 * math.sin(a * 1.5) * min(max(a, 0), 1); i.z += 1.0 + .35 * math.sin(a * 1.1); i.rz += s * ((1 - u) * .22 + .022 * math.sin(a * 1.5 + 1)); i.rx += .05 * math.sin(a * 1.2)
        self.do(q, f); self.s.follow(t0 - .1, t0 + self.long, x * .5, y * .5, 13.0, pan=-.12 * s)

    def drive(self):
        q = self.q; x, y = q.now
        if self.to: self.go(q, self.to.now[0] - math.copysign(self.wide(self.to) * .5 + .4, self.to.now[0] - x), y); self.rattle(q); self.look((x, y), tuple(q.now)); return
        s = self.a.get("side") or 1; w = self.wide(q); t0 = self.t; self.s.stream(t0, 3.2 * s)
        if self.first: self.enter("slide")
        def f(i, t): u = out((t - t0) / 1.6) if self.first else 1; i.x -= s * (1 - u) * (11 + w); i.x += .10 * math.sin((t - t0) * 1.3)
        self.do(q, f); self.rattle(q, 99); self.s.follow(t0 - .1, t0 + self.long, x * .5, y * .4, 12.4, pan=-.14 * s)

    def rattle(self, q, long=None):
        def f(i, t):
            if 0 < t - self.t < (long or self.long): i.y += .035 * abs(math.sin(t * 12)); i.rz += .010 * math.sin(t * 9)
        self.do(q, f)

    def walk(self):
        q = self.q; x, y = q.now; s = 1 if (self.to.now[0] if self.to else 0) > x else -1
        if self.first and not self.to:
            self.enter("tap"); t0 = self.t
            def f(i, t): u = clamp((t - t0) / self.long); i.x += (1 if x > 0 else -1) * (1 - u) * (8.5 + self.wide(q) / 2)
            self.do(q, f); self.s.follow(t0 - .1, t0 + self.long, x * .6, 0, 13.0)
        else: end = (self.to.now[0] - s * (self.wide(self.to) * .5 + self.wide(q) * .47)) if self.to else x + s * 4; self.go(q, end, y); self.look((x, y), (end, y), *([tuple(self.to.now)] if self.to else []))
        steps = max(3, round(self.long * 2.3))
        def bob(i, t):
            u = clamp((t - self.t) / self.long)
            if 0 < u < 1: p = u * steps * math.pi; i.y += .20 * abs(math.sin(p)); i.rz += .045 * math.sin(p); i.z += .12 * abs(math.sin(p))
        self.do(q, bob)
        for c in range(steps): self.sound((c + 1) / steps * self.long, "tap", .55)

    def fall(self):
        q = self.q; x, y = q.now; t0 = self.t
        if self.to: self.go(q, self.to.now[0], self.to.now[1] + .3, lift=2.0, turn=.5, stay=True); self.sound(self.long * .8, "thud", .9); self.look((x, y), tuple(q.now)); return
        if self.air:   # the sky goes by instead, and it gets smaller below us
            self.s.stream(t0, 0, 3.6); side = -1 if x > 0 else 1
            def f(i, t): a = max(t - t0, 0); u = ease(a / max(self.s.end - t0, 1)); g = 1 - .52 * u; i.w *= g; i.h *= g; i.x += side * 1.4 * u + .5 * math.sin(a * 1.4) * min(a, 1); i.y += -.8 * u; i.z += .6; i.rz += .16 * math.sin(a * 1.4 + .6) * min(a, 1)
            self.do(q, f); self.sound(0, "whoosh", .9); self.s.follow(t0 - .1, t0 + self.long, x * .6, y * .4, 12.6); return
        def f(i, t): u = clamp((t - t0) / (self.long * .6)); i.y -= 11 * u * u; i.rz += (1.1 if x > 0 else -1.1) * u * u; i.z += .5 * math.sin(math.pi * u)
        self.do(q, f); q.now[1] -= 11; self.sound(0, "slide", .7); self.sound(self.long * .55, "thud", 1); self.s.follow(t0 - .1, t0 + self.long, x * .7, y * .5 - .6, 12.4)

    def sink(self):
        q = self.q; x, y = q.now; t0 = self.t; q.now[1] -= q.h
        def f(i, t): u = clamp((t - t0) / self.long); e = u * u * (3 - 2 * u); i.y -= (q.h + 2.2) * e; i.rz += (.34 if x > 0 else -.34) * out(u, 2); i.x += .10 * math.sin((t - t0) * 6) * (1 - u) * (u > 0)
        self.do(q, f); self.sound(.1, "unroll", .7); self.s.follow(t0 - .1, t0 + self.long, x * .7, y * .5, 11.8)

    def rise(self):
        q = self.q; x, y = q.now; t0 = self.t; deep = q.h + 2.2
        if self.first: self.enter("unroll")
        def f(i, t): u = clamp((t - t0) / self.long); i.y -= deep * (1 - out(u, 3)); i.rz += .10 * math.sin(u * 7) * (1 - u)
        if self.first: self.do(q, f)
        else: self.go(q, x, y + 1.4, lift=.8)
        self.s.follow(t0 - .1, t0 + self.long, x * .7, y * .5, 12.2)

    def shake(self):
        def f(i, t):
            s = t - self.t
            if s > 0: e = math.exp(-s * 2.4); i.rz += .055 * e * math.sin(s * 40); i.x += .10 * e * math.sin(s * 33)
        self.do(self.q, f); self.sound(0, "flap", .8); self.s.follow(self.t - .1, self.t + self.long, self.q.now[0] * .85, self.q.now[1] * .7, max(self.q.h * 1.5, 9))

    def spin(self):
        def f(i, t): u = clamp((t - self.t) / self.long); i.ry += math.pi * 2 * ease(u); i.z += .55 * i.w * abs(math.sin(2 * math.pi * ease(u))) * (0 < u < 1)
        self.do(self.q, f); self.sound(.1, "flap", .8)

    def lean(self, i, a):
        """Turn a thing about its foot, not its middle."""
        i.x -= math.sin(a) * i.h * .42; i.y -= (1 - math.cos(a)) * i.h * .42; i.rz += a

    def rock(self):
        q = self.q; big = self.s.r.choice((-1, 1)) * .20
        def f(i, t): u = (t - self.t) / self.long; self.lean(i, big * math.sin(u * 5 * math.pi) * math.sin(math.pi * min(u, 1)) ** .6 if 0 < u < 1 else 0)
        self.do(q, f); self.sound(.1, "flap", .7); self.sound(self.long * .5, "slide", .6); self.s.follow(self.t - .2, self.t + self.long, q.now[0] * .85, q.now[1] * .7, max(q.h * 1.5, self.wide(q) * 1.1, 9.5))

    def tip(self):
        q = self.q; s = -1 if q.now[0] < 0 else 1
        def f(i, t): u = clamp((t - self.t) / self.long); self.lean(i, s * .55 * (ease(u) + .10 * math.sin(3 * math.pi * u) * (1 - u)))
        self.do(q, f); self.sound(0, "whoosh", .9); self.sound(self.long * .7, "slide", .7); self.s.follow(self.t - .2, self.t + self.long, q.now[0] * .85, q.now[1] * .7, max(q.h * 1.6, self.wide(q) * 1.15, 10))

    def open(self):
        """A cover lay over it all along; now it rolls back."""
        q = self.q; w, h = self.wide(q) * 1.10, q.h * 1.08; tint = "place:cover"; t0 = self.t; s = 1 if q.x > 0 else -1; at = q.at
        def f(t):
            i = q.item(t, self.s.k)
            if not i or t > t0 + 1.6: return []
            u = ease((t - t0) / 1.25); c = Item(tint, w=w, h=h, x=i.x, y=i.y, z=i.z + .10, rz=i.rz, rx=i.rx, fibre=.8, grid=(60, 8)); m = w / 2
            if u > 0: c.curl = ((s * (m - .1 - u * (w + 1.6)), 0, s, 0, .32, 3.5),); c.x -= s * ease((u - .8) / .2) * 3
            return [c]
        self.s.extra.append(f); q.sealed = True; self.sound(.05, "unroll", .9); self.s.follow(t0 - .3, t0 + self.long, q.now[0] * .85, q.now[1] * .7, max(q.h * 1.45, 9))

    def break_(self):
        q = self.q
        if f"{q.tex}~torn-l" not in self.s.k.aspect: self.shake(); return   # a map shared with its own scene has no halves
        q.broken = self.t; self.sound(0, "rip", 1); self.s.follow(self.t - .3, self.t + self.long, q.now[0] * .85, q.now[1] * .7, max(q.h * 1.6, 10))

    def drain(self):
        a = tuple(self.q.now); b = tuple(self.to.now) if self.to else (a[0] + (13 if a[0] <= 0 else -13), a[1] - 1.5); self.notes(a, b, 13)
        def f(i, t): u = self.u(t); i.rz += .010 * math.sin(t * 30) * (0 < u < 1); i.w *= 1 - .07 * u; i.h *= 1 - .07 * u
        self.do(self.q, f); self.look(a, (b[0] * .7, b[1]))

    def thuds(self, track, weight, floor=.5):
        """A sound for each knock, and a jolt for the ones with weight behind them."""
        last = -1
        for at, hard, _ in track.hits:
            g = min(hard / 60, 1)
            if g > .08 and at - last > .06: self.s.sounds.append((at, "thud" if weight > 2 else "clack" if weight > .5 else "tap", max(g, .3))); last = at
            if g > floor and weight > .5: self.s.jolts.append((at, .8 * g * min(weight / 2, 1)))

    def open_floor(self, track, sizes):
        """No loose paper in front of where things fall and slide."""
        p = track.rows; far = np.array([math.hypot(*q) / 2 for q in sizes]); l, u = (p[..., :2] - far[None, :, None]).min((0, 1)), (p[..., :2] + far[None, :, None]).max((0, 1))
        self.s.things = [o for o in self.s.things if not (o.tex.startswith("scrap:") and l[0] < o.x + self.wide(o) / 2 and o.x - self.wide(o) / 2 < u[0] and l[1] < o.y + o.h / 2 and o.y - o.h / 2 < u[1])]

    def rest(self):
        """When something else needs the camera, or the scene is over."""
        t = self.t + self.long; return max(t, min([self.s.end + .2, *(o.at - .3 for o in self.s.things if o.how != "there" and o.at > t), *(self.s.when(a, 1.0) - .3 for a in listed(self.s.b) if self.s.when(a, 1.0) > t)]))

    def whole(self, track, size, *more):
        """Where the camera stands to see all of a heap once it has come to rest, and what else is there."""
        x, y, a = track.rows[-1].T; w, h = np.abs(size[0] * np.cos(a)) / 2 + np.abs(size[1] * np.sin(a)) / 2, np.abs(size[0] * np.sin(a)) / 2 + np.abs(size[1] * np.cos(a)) / 2
        l, r = min([*(x - w), *(m[0] - m[2] / 2 for m in more)]), max([*(x + w), *(m[0] + m[2] / 2 for m in more)]); b, u = min([*(y - h), *(m[1] - m[3] / 2 for m in more)]), max([*(y + h), *(m[1] + m[3] / 2 for m in more)])
        return (l + r) / 2, (b + u) / 2, float(max((r - l) * 1.04, (u - b) / .50, 9.5))

    def shaken(self, q, at, much):
        """Everything standing near a heavy landing hops with it, less the further off it is."""
        for o in self.s.things:
            if o is q or o.how == "there" and o.look.get("fibre", 0) > .8 or getattr(o, "on", None) or o.tex in ("tape",) or o.h > 9: continue
            far = math.hypot(o.x - q.x, o.y - q.y); k = much / (1 + far / 3); s = 1 if o.x > q.x else -1
            def f(i, t, at=at + far * .012, k=k, s=s):
                u = t - at
                if 0 < u < .5: i.y += k * abs(math.sin(u * 14)) * math.exp(-u * 7); i.rz -= s * k * .12 * math.sin(u * 20) * math.exp(-u * 7)
            self.do(o, f)

    def pile(self):
        q = self.q; r = random.Random(4); n = 11; x, y = self.to.now if self.to else q.now; h = min(q.h * .55, 2.4, 3.2 / self.s.k.aspect[q.tex]); w = h * self.s.k.aspect[q.tex]; weight = physics.heft(self.s.assets[self.a["from"]]); track = physics.heap(self.t, x, y - 1.2 - h * .4, w * .8, h * .62, n, self.long * .75, weight, r, 26 * self.pull, self.lively); go = [.001 + self.long * .75 * c / n for c in range(n)]
        def f(t):
            made = []
            for c in range(n):
                if t < self.t + go[c]: break
                px, py, rz = track(c, t); made.append(Item(q.tex, h=h, w=w, x=px, y=py, z=1.15 + .035 * c, rz=rz, order=2, fibre=.2, gloss=.06))
            return made
        self.s.extra.append(f); self.open_floor(track, [(w, h)] * n); self.thuds(track, weight, .7); self.s.follow(self.t - .1, self.rest(), *self.whole(track, (w, h), (q.now[0], q.now[1], self.wide(q), q.h)))

    def drop(self):
        """It falls, strikes the ground a corner first, and settles; what is near feels it."""
        q = self.q; x, y = q.now; w = self.wide(q); weight = physics.heft(self.s.assets[self.a["from"]]); s = self.s.r.choice((-1, 1))
        if self.first: self.enter("whoosh")
        high = 10.0 if self.first else 1.6; g = 34 * self.pull; fall = math.sqrt(2 * high / g); track = physics.run(self.t, 2.6, [{"x": x, "y": y + high, "w": w * .8, "h": q.h * .94, "rz": s * (.10 if w > q.h * .5 else .04), "weight": weight}], y - q.h * .47, g, lively=self.lively)
        def f(i, t):
            if t < self.t: return
            px, py, rz = track(0, t); i.x += px - x; i.y += py - y; i.rz += rz; i.z += .5 * clamp((py - y) / 6)
        self.do(q, f); self.thuds(track, weight); self.shaken(q, self.t + fall, .22 * min(weight, 2)); self.s.follow(self.t - .1, self.t + self.long, x * .7, y * .5, max(q.h * 1.7, 12)); q.comes = [(self.t, self.t + fall + .2)]

    def drift(self):
        """Paper let go in the air: it slides from side to side on the air under it, and lies down softly."""
        q = self.q; x, y = q.now; t0 = self.t; p = self.s.r.uniform(0, 1) * .6; big = min(8.5, 5 + q.h)
        if self.first: self.enter("flap")
        def f(i, t):
            u = clamp((t - t0) / self.long); left = (1 - u) ** 1.15 if self.first else math.sin(math.pi * u) * .3; a = 2 * math.pi * (2.2 * u + p); fade = min(1, 3.2 * (1 - u))
            i.x += 1.9 * math.sin(a) * left ** .5 * fade; i.y += big * left + .35 * math.cos(2 * a) * left; i.z += 2.2 * left; i.rz += .32 * math.cos(a) * fade * min(left * 3, 1); i.ry += .45 * math.cos(a) * fade * min(left * 3, 1); i.rx += .25 * math.sin(2 * a) * min(left * 3, 1)
            if u < 1: i.wave = (.10 * fade, 1.2, .8, t * 7)
        self.do(q, f); self.sound(self.long * .4, "flick", .4); self.sound(self.long * .95, "tap", .4); self.s.follow(t0 - .1, t0 + self.long, x * .7, y * .5, max(q.h * 1.7, 12)); q.comes = [(t0, t0 + self.long)]

    def topple(self):
        """It stands as a stack of itself, one is struck, and the stack comes down."""
        q = self.q; x, y = q.now; n = 5; h = min(q.h * .42, 1.9); w = h * self.s.k.aspect[q.tex]; weight = physics.heft(self.s.assets[self.a["from"]]); r = random.Random(7); s = -1 if x > 0 else 1; bw, bh = w * .84, h * .8; floor = y - 2.4 * bh
        lay = [{"x": x + r.uniform(-.06, .06) * bw, "y": floor + bh * (c + .5), "w": bw, "h": bh, "weight": weight, "vx": s * (0, .3, 1.4, 3.0, 4.8)[c] * bw ** .5, "spin": -s * .25 * c} for c in range(n)]; track = physics.run(self.t, 3.2, lay, floor, 26 * self.pull, lively=self.lively, walls=(-7.6, -20, 7.6, 40)); born = q.at; q.gone = min(q.at, self.t); self.s.heaped = [*getattr(self.s, "heaped", ()), q.tex]
        def f(t):
            made = []
            for c in range(n):
                at = born + .07 * c
                if t < at: break
                px, py, rz = track(c, t); g = 1 - clamp((t - at) / .3) ** 2; made.append(Item(q.tex, h=h, w=w, x=px, y=py + g * .5, z=1.15 + .03 * c + g * 4, rz=rz + .04 * g, order=2, fibre=.25, gloss=.06))
            return made
        self.s.extra.append(f); self.sound(-.1, "whoosh", .7); self.open_floor(track, [(w, h)] * n); self.thuds(track, weight, .4); self.s.follow(self.t - .2, self.t + self.long, x * .8 + s * bh, y + .1, min(max(5 * bh / .5, 10), 15.4))

    def cross_out(self):
        q = self.q; w = self.wide(q); size = min(math.hypot(w, q.h) * .86, 8.5); ang = min(math.atan2(q.h, w), .95)
        for n, s in enumerate((1, -1)): self.s.stroke(q, "strike", size, s * ang, self.t + n * .34, .28)
        self.sound(0, "marker", .9); self.sound(.34, "marker", .9); self.s.follow(self.t - .2, self.t + self.long, q.now[0] * .85, q.now[1] * .7, max(q.h * 1.5, 9.5))

    # --- between two
    def hand(self, lift):
        a, b = self.q.now[:], self.to.now[:]; self.look(tuple(a), tuple(b))
        if self.a.get("what") == "money": low = lambda q, p: (p[0], p[1] - q.h * .30); self.notes(low(self.q, a), low(self.to, b), 9 if lift > 2 else 5, 1.2, .3); return   # clear of faces
        q = self.what or self.q; s = 1 if b[0] > a[0] else -1
        if self.what:   # it waits in the giver's hands
            self.what.z = max(self.what.z, self.q.z, self.to.z) + .3; held = getattr(self.what, "handed", False); self.what.handed = True; near = (a[0] + s * min(self.wide(self.q) * .30, 1.8), a[1] - .9); dx, dy = near[0] - self.what.now[0], near[1] - self.what.now[1]; 
            if not held: self.what.x += dx; self.what.y += dy; self.what.now = list(near)   # handed on before, it already lies with the last one to get it
        x = b[0] - s * self.wide(self.to) * (.22 if self.what else .5); row = b[1] - (.9 if self.what else 0); beside = b[0] - s * (self.wide(self.to) * .5 + self.wide(q) * .42)
        if not self.what and self.wide(q) > .55 * self.wide(self.to):
            x = beside if (beside - a[0]) * s > 0 else a[0]; row = a[1] + (b[1] - a[1]) * .15 if x == a[0] and abs(a[1] - b[1]) > .3 * (q.h + self.to.h) / 2 else b[1]   # something as large as the one who gets it goes up to it, not over it
            if x == a[0] and row == b[1]: x += s * .35
        self.go(q, x, row, lift=lift, turn=-s * .10, stay=True); self.sound(0, "slide", .7); self.sound(self.long * .9, "tap", .8)

    def pass_(self): self.hand(1.4)
    def send(self): self.hand(3.4); self.sound(0, "whoosh", .8)

    def take(self):
        a, b = self.q.now, self.to.now; s = 1 if a[0] > b[0] else -1; self.look(tuple(a), tuple(b)); x, y = a[0] - s * self.wide(self.q) * .32, a[1] - .8
        if self.wide(self.to) > .55 * self.wide(self.q):   # something that would cover the one taking it is pulled up beside them
            gap = self.wide(self.q) * .5 + self.wide(self.to) * .42; x, y = a[0] - s * gap, b[1]
            if abs(a[1] - b[1]) > .3 * (self.q.h + self.to.h) / 2: y = a[1] + (b[1] - a[1]) * .15; x = x if abs(x) < 6 else a[0] + s * gap   # from another row it comes to theirs
            elif (x - b[0]) * s <= .35: x = b[0] + s * .35
        self.go(self.to, x, y, lift=.9, turn=s * .06, grow=.8, stay=True); self.sound(0, "slide", 1)

    def join(self):
        a, b = self.q.now[:], self.to.now[:]; m = (a[0] + b[0]) / 2; s = 1 if b[0] > a[0] else -1; self.look(tuple(a), tuple(b)); wa, wb = self.wide(self.q), self.wide(self.to); half = (wa + wb) * .25 + .04
        self.go(self.q, m - s * half, a[1]); self.go(self.to, m + s * half, b[1]); self.sound(0, "slide", .8); self.sound(self.long * .85, "thud", .8)

    def part(self):
        a, b = self.q.now[:], self.to.now[:]; s = 1 if b[0] > a[0] else -1; self.go(self.q, a[0] - s * 1.5, a[1], turn=s * .06); self.go(self.to, b[0] + s * 1.5, b[1], turn=-s * .06); self.sound(0, "rip", .7); self.look(tuple(self.q.now), tuple(self.to.now))

    def block(self):
        a, b = self.q.now[:], self.to.now[:]; s = 1 if b[0] > a[0] else -1; self.q.z = max(self.q.z, self.to.z + .35); self.look(tuple(a), tuple(b)); self.go(self.q, b[0] - s * self.wide(self.to) * .18, b[1] - .3, lift=1.6, stay=True); self.sound(self.long * .85, "thud", 1); self.s.jolts.append((self.t + self.long * .85, .9))

    def wrap(self):
        a, b = self.q.now[:], self.to.now[:]; self.q.z = max(self.q.z, self.to.z + .4); self.look(tuple(a), tuple(b)); need = max(self.to.h / self.q.h, self.wide(self.to) / self.wide(self.q)) * 1.08; self.go(self.q, *b, lift=1.2, k=.7, grow=min(max(need, 1), 1.8), stay=True); self.sound(0, "unroll", .9)
        def f(i, t): u = clamp((t - self.t - self.long * .5) / (self.long * .3)); i.wave = (.16 * math.sin(math.pi * u), 1.8, 1.2, t * 12)
        self.do(self.q, f)

    def chase(self):
        t0 = self.t; a, b = self.q, self.to; self.s.stream(t0, 3.4); self.sound(0, "whoosh", .9); gap = b.now[0] - a.now[0]; s = 1 if gap > 0 else -1; near = (self.wide(a) + self.wide(b)) * .48
        back = min(max(near + 2.2 - abs(gap), 0), 2.2) / 2   # room to run
        for q, d in ((a, -s * back), (b, s * back)):
            for o in [q, *(o for o in self.s.things if getattr(o, "on", None) is q)]: o.x += d
            q.now[0] += d
        gap += 2 * s * back
        close = max(abs(gap) - near, 0)
        def f(i, t): u = ease((t - t0) / self.long); i.x += s * close * u
        self.do(a, f); a.now[0] += s * close; self.rattle(a, 99); self.rattle(b, 99); self.look(tuple(a.now), tuple(b.now))

    def knock(self):
        """It slides into the other, which goes skidding off with what it was given; whatever lies in the way is moved too, and nothing passes through."""
        q, to = self.q, self.to; s = 1 if to.now[0] > q.now[0] else -1; lie = [q, to, *(o for o in self.s.things if o not in (q, to) and o.tex in {self.s.tex(a) for a in self.s.assets.values()} and not o.leave and not o.gone and (o.how == "there" or o.at < self.t))]
        for o in lie:
            if not hasattr(o, "now"): o.now = [o.x, o.y]
        kind = {self.s.tex(a): a for a in self.s.assets.values()}; from_ = [tuple(o.now) for o in lie]; dx, dy = to.now[0] - q.now[0], to.now[1] - q.now[1]; far = math.hypot(dx, dy) or 1; back = 1.6; v = 24 + 1.5 * far; off = .24 * to.h; bodies = [{"x": o.now[0], "y": o.now[1], "w": self.wide(o) * .88, "h": o.h * .88, "weight": physics.heft(kind[o.tex])} for o in lie]
        bodies[0]["weight"] = max(bodies[0]["weight"], bodies[1]["weight"]); bodies[0] |= {"x": bodies[0]["x"] - back * dx / far, "y": bodies[0]["y"] - back * dy / far + off, "vx": v * dx / far, "vy": v * dy / far}; reach = 7.4 + 3.6 * (s < 0), 7.4 + 3.6 * (s > 0)
        track = physics.run(self.t, 3.0, bodies, drag=13.0 * self.pull, lively=self.lively, walls=(-reach[0], -5.4, reach[1], 5.4))
        for n, o in enumerate(lie):
            end = track.rows[-1][n]; o.now = [float(end[0]), float(end[1])]
            def f(i, t, n=n, p=from_[n]):
                if n == 0 and t < self.t: u = ease((t - self.t + .55) / .45); i.x -= back * dx / far * u; i.y += (off - back * dy / far) * u   # it draws back before it goes, and strikes off the middle, so the other turns as it skids
                if t > self.t: px, py, rz = track(n, t); i.x += px - p[0]; i.y += py - p[1]; i.rz += rz
            self.do(o, f)
        self.sound(0, "slide", .9); self.open_floor(track, [(self.wide(o), o.h) for o in lie]); self.thuds(track, bodies[0]["weight"], .3); mid = [(q.now[k] + to.now[k]) / 2 for k in (0, 1)]; at = [(from_[0][k] + from_[1][k]) / 2 for k in (0, 1)]; d = min(max(max(q.h, to.h) / .5, abs(q.now[0] - to.now[0]) + (self.wide(q) + self.wide(to)) / 2 + 2.5, far + (self.wide(q) + self.wide(to)) / 2 + 2, 9), 15.8)
        hit = next((h for h, _, who in track.hits if set(who) == {0, 1}), self.t + .3); after = self.rest(); self.s.shots = [c for c in self.s.shots if not self.t - .8 <= c[0] <= after]
        self.s.shots += [(self.t - .8, at[0], at[1] * .6, d, .12, 0, .8), (hit + .18, at[0], at[1] * .6, d * .97, .12, 0, .8), (hit + 1.3, mid[0] * .9, mid[1] * .6, d, .12, 0, .8), (max(after, hit + 1.5), mid[0] * .9, mid[1] * .6, d * .95, .12, 0, .8)]; self.s.shots.sort()   # the camera stands still for the blow, then catches up

    def circle(self):
        q = self.q; t0 = self.t; cx, cy = self.to.now; dx, dy = q.now[0] - cx, q.now[1] - cy; ra = max(abs(dx), self.wide(self.to) * .5 + 1.4); a0 = math.atan2(dy, dx)
        q.z = max(q.z, self.to.z + .3)
        def f(i, t):
            u = ease((t - t0) / self.long); a = a0 + 2 * math.pi * u; far = math.hypot(dx, dy); i.x += far * (math.cos(a) - math.cos(a0)); i.y += far * .62 * (math.sin(a) - math.sin(a0)); i.z += .9 * math.sin(math.pi * u); i.rz += .12 * math.sin(2 * math.pi * u)
        self.do(q, f); self.sound(0, "whoosh", .7); self.look((cx - ra, cy), (cx + ra, cy))


setattr(Act, "break", Act.break_); setattr(Act, "pass", Act.pass_)
