"""Turns one beat of a scene plan into things that happen on a table: what lands where, when, and where the camera looks."""
import copy
import math
import random
import re

import numpy as np

import acts
import cases
import chart
import counters
import fit
import figure
import frame
import money
import riddle
import scenery
import settings
import space
import tally
import travel
import weather
from lens import Item, View, lathe, tube
from stock import TINTS, stacked

MOODS = {  # ground, panels, sun warmth
    "calm": ("cream", ("teal", "mustard", "sage"), (1.0, 1.0, 1.0)), "tense": ("newsprint", ("oxblood", "charcoal", "kraft"), (1.0, .97, .93)),
    "warm": ("bone", ("mustard", "rose", "kraft"), (1.04, 1.0, .92)), "cold": ("newsprint", ("navy", "teal", "charcoal"), (.95, 1.0, 1.05))}
SIDES = ("l", "r", "t", "b")
CROSS = 1.5   # money must arrive before it is paid on


def twin(plan, b, a):
    import art
    return art.twin(plan, b, a)


def looks(b):
    """The table, the papers laid on it and the warmth of the light: from the beat's own colours, or else its mood."""
    ground, panels, warm = MOODS.get(b.get("mood"), MOODS["calm"]); own = [c for c in b.get("colors") or [] if c in TINTS][:3]
    if own: ground = own[0]; panels = tuple((own[1:] or list(panels)) * 3)[:3]
    if b.get("ground") in scenery.PLACES: warm = tuple(np.multiply(warm, scenery.PLACES[b["ground"]][1]))
    chosen = b.get("set") or {}
    if chosen.get("hour") and not (chosen["hour"] == "night" and scenery.PLACES.get(b.get("ground"), ("",))[0] == "night"): warm = tuple(np.multiply(warm, settings.HOURS[chosen["hour"]]))
    if chosen.get("hour") == "night" and chosen.get("light") == "noir" and b.get("ground") in weather.ROOMS: warm = tuple(np.multiply(warm, (.46, .56, .80)))   # nobody has lit the lamp
    return ground, panels, warm


def clamp(x): return min(max(x, 0.0), 1.0)
def smooth(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def out(x, p=4): return 1 - (1 - clamp(x)) ** p
def spring(x, bounce=.22): x = max(x, 0); return 1 - math.exp(-6.5 * x) * (math.cos(11 * x * (1 - bounce)) + .35 * math.sin(9 * x))


class Thing:
    """Something on the table with a time it arrives and a way it gets there."""
    def __init__(self, tex, at, x=0, y=0, z=.1, h=4, how="slap", rz=0, rx=0, side="l", sound=None, **look):
        self.tex, self.at, self.x, self.y, self.z, self.h, self.how, self.rz, self.rx, self.side, self.look = tex, at, x, y, z, h, how, rz, rx, side, look
        self.sound = sound or {"slap": "slap", "slide": "slide", "stand": "flap", "unroll": "unroll", "drop": "thud", "there": None, "letter": "tap"}[how]
        self.phase = (hash_of(tex) % 100) / 9.0; self.turn = self.leave = self.gone = self.broken = None; self.acts = []; self.born_by_act = False

    def item(self, t, k):
        s = t - self.at
        if self.how != "there" and s < 0 or self.gone and t >= self.gone: return None
        w = self.h * k.aspect[self.tex]; look = dict(self.look); big = max(w, self.h)
        look.setdefault("grid", (min(int(w * 5) + 4, 90), min(int(self.h * 5) + 4, 60)) if self.how == "unroll" or look.get("curl") or look.get("wave") else (12, 12))
        i = Item(self.tex, w=w, h=self.h, x=self.x, y=self.y, z=self.z, rz=self.rz, rx=self.rx, **look)
        i.fibre_scale = look.get("fibre_scale", 1.0)
        if self.how in ("slap", "drop", "letter"):
            d = {"slap": .34, "drop": .42, "letter": .24}[self.how]; u = clamp(s / d); f = 1 - u * u
            i.z += f * (2.6 if self.how == "letter" else 4.2); i.rz += f * (.16 if self.phase % 2 > 1 else -.16); i.rx += f * .45; i.y += f * .5
            if s > d and not look.get("wave") and big > 1.6:
                e = math.exp(-(s - d) * 7) * .10; i.wave = (e, 1.4, 1.1, s * 26)
        elif self.how == "slide":
            u = out(s / .72); far = (1 - u) * 17; i.x += {"l": -far, "r": far}.get(self.side, 0); i.y += {"t": far * .7, "b": -far * .7}.get(self.side, 0)
            i.rz += (1 - u) * (.22 if self.side in "lt" else -.22); i.z += (1 - u) * .5
            i.wave = (.11 * (1 - out((s - .2) / .9)), .9, .5, s * 9)
        elif self.how == "stand":
            a = 1.45 * (1 - spring(s / .8)); foot = i.y - self.h / 2
            i.rx += a; i.y = foot + math.cos(a) * self.h / 2; i.z += abs(math.sin(a)) * self.h / 2
        elif self.how == "unroll":
            u = smooth(s / 1.0); c = -w / 2 + u * (w + 1.2); side = 1 if self.side != "r" else -1
            if u < 1: i.curl = ((side * c, 0, side, 0, .34 - .14 * u, 70.0),)
        if self.how != "there" and s > .5 and big > 1.5 and "curl" not in look:
            m = getattr(self, "motion", None)
            if m == "spin": i.rz -= (s - .5) * 1.1
            elif m == "buzz" and (s % 1.5) < .85: i.rz += math.sin(t * 88) * .012; i.x += math.sin(t * 71) * .025; i.z += .05
            elif m == "ride": i.x += -1.0 + 1.7 * out((s - .5) / 4.5, 2); i.y += .03 * math.sin(t * 13); i.rz += .008 * math.sin(t * 9)
            i.rz += math.sin(t * .9 + self.phase) * .0035; i.z += .02 * (1 + math.sin(t * 1.3 + self.phase * 2))
        if self.leave: u = smooth((t - self.leave[0]) / 1.15); i.x += self.leave[1] * 9 * u; i.z += 1.2 * u
        n = k.poses.get(self.tex)
        if n and getattr(self, "steps", None): i.tex += f"~{self.steps(t)}" if self.steps(t) else ""
        elif n and s > .3:
            if getattr(self, "marks", None): q = min(sum(t >= m for m in self.marks), n)
            elif getattr(self, "once", False): begun = getattr(self, "bare", None) or self.at; spare = self.by - begun; wait = min(.8, .35 * spare); u = t - begun - wait; q = 0 if u < 0 else min(1 + int(u / min(.31, max(.6 * (spare - wait) / n, .04))), n if t >= (getattr(self, "last", None) or 0) else n - 1)
            elif n == 1: q = int((s + self.phase) % 1.5 > .85)
            else: q = int(s * 4.6 + self.phase) % (2 * n); q = min(q, 2 * n - q)
            i.tex += f"~{q}" if q else ""
        if self.turn and f"{self.tex}~off" not in k.spots:  # nothing came away, so the whole thing is turned over to its new state
            u = smooth((t - self.turn + .35) / .7); a = math.pi * u; i.ry += a if u < .5 else a - math.pi; i.z += (.4 + .5 * i.w) * math.sin(a); i.tex = f"{self.tex}~after" if u >= .5 else i.tex
        elif self.turn and t >= self.turn: i.tex = f"{self.tex}~after"
        for f in self.acts: f(i, t)
        return i

    def torn(self, i, t):
        """The two halves of something that has been ripped through."""
        u = out((t - self.broken) / 1.0, 3); made = []
        for s, side in ((-1, "l"), (1, "r")):
            q = copy.copy(i); q.tex = f"{self.tex}~torn-{side}"; q.x += s * (.12 + .85 * u) * min(i.w / 4, 1.3); q.y -= .25 * u * (1 + .5 * s); q.rz -= s * .13 * u; q.z += .5 * math.sin(math.pi * min(u, 1)) + .03 * s; q.wave = (0, 0, 0, 0); made.append(q)
        return made

    def piece(self, t, k):
        """What a change took away: lifted off, carried across, laid down."""
        name = f"{self.tex}~off"
        if not self.turn or t < self.turn or name not in k.spots: return None
        s = t - self.turn; i = self.item(self.turn - .01, k); i.tex = name; up, go = out(s / .45, 3), smooth((s - .35) / 1.15); cx, cy = k.spots[name]; a = self.rz + go * 1.1 * (1 if self.x > 0 else -1); size = 1 + .35 * go
        x0, y0 = self.x + (cx - .5) * i.w, self.y + (.5 - cy) * i.h; x, y = x0 + (-self.x * 1.05 - x0) * go, y0 + (-.3 - y0) * go; i.w *= size; i.h *= size; ox, oy = (cx - .5) * i.w, (.5 - cy) * i.h
        i.x, i.y, i.rz = x - ox * math.cos(a) + oy * math.sin(a), y - ox * math.sin(a) - oy * math.cos(a), a; i.z = self.z + .12 + 1.5 * up * (1 - smooth((s - .95) / .55)); i.rx = i.ry = 0; i.wave = (0, 0, 0, 0); i.order = 2; return i


class Note:
    """A banknote, or the part of one from `left`, with everywhere it goes."""
    def __init__(self, home, born, left, part, torn=False): self.home, self.born, self.left, self.part, self.torn, self.legs, self.gone = home, born, left, part, torn, [], math.inf; self.k = 1.0
    def where(self, piles_at): return ([(self.home, self.k)] + [(g, k) for t, g, _, k, _ in self.legs if t < piles_at])[-1]


class Den:
    """Somewhere money goes in and comes out of: the shelves behind a vault's open door, the underside of a contract, the inside of a tank."""
    LEVELS = (.324, .506, .687, .868)
    def __init__(self, kind, thing, aspect, r):
        self.thing = thing; self.kind, self.r, self.x, self.y, self.z, self.h, self.w = kind, r, thing.x, thing.y, thing.z, thing.h, thing.h * aspect; self.open = kind == "vault"
        if kind == "vault": self.wide = self.w * .426; self.mid = (self.x + self.w * .172, self.y); self.door = (*self.mid, self.z + 1.5, 0); self.k = self.wide * .25 / 1.22; thing.marks = [thing.at + .55, thing.at + .9]; self.lit = thing.marks[1]
        elif kind == "contract": self.mid = (self.x, self.y); self.door = (self.x - .24 * self.w, self.y - self.h / 2 - .9, self.z + .3, 0); self.k = .85   # the label keeps the right-hand corner
        else: self.mid = (self.x, self.y); self.door = (self.x, self.y + self.h / 2 + .5, self.z + .9, 0); self.k = .75

    def slot(self, c, other=False):
        """Where the money at place `c` lies, the lowest shelf first."""
        r = self.r
        if self.kind == "vault": c = min(c, 31); c = 31 - c if other else c; d = 1.22 * self.k; return self.mid[0] + (c % 4 - 1.5) * self.wide * .235 + r.uniform(-.02, .02), self.y + (.5 - self.LEVELS[3 - c // 8]) * self.h + d * (.5 + .17 * (c % 8 // 4)), self.z + .05 + .02 * (c % 8 // 4), r.uniform(-.2, .2)
        if self.kind == "contract": return self.x + r.uniform(-.42, -.02) * self.w, self.y - self.h / 2 + r.uniform(-.15, .7), self.z - .22 + .004 * (c % 26), r.uniform(-.4, .4)
        return self.x + r.uniform(-.25, .25) * self.w, self.y + r.uniform(-.2, .1) * self.h, self.z - .25, 0


def across(flow):
    """How long money takes to arrive before it can be paid on: longer where it goes in at a door."""
    return 2.7 if any(q.get("kind") in money.DENS for q in (flow.get("board") or flow)["nodes"]) else CROSS


def payday(flow, when):
    """When the last payment in a beat has landed, so the page never turns on money in the air."""
    done = {}
    for j, e in enumerate(sorted(flow["edges"], key=when)): done[j, e["to"]] = max([when(e)] + [t + (across(flow) if k[1] == e["from"] else .7) for k, t in done.items()])
    return max(done.values()) + (2.2 + 1.1 * (across(flow) > CROSS) if flow.get("held") else 2.6)


def hash_of(s):
    h = 2166136261
    for c in str(s): h = (h ^ ord(c)) * 16777619 & 0xffffffff
    return h


class Scene:
    """One beat, laid out. `items(t)` and `view(t)` are pure, so any worker can film any frame."""
    def __init__(self, beat, clock, kit, seed, past=(), plan=None):
        self.plan, self.seed, self.Thing = plan, seed, Thing; self.b, self.k, self.r = beat, kit, random.Random(seed); self.set = {**settings.USUAL, **(beat.get("set") or {})}; self.aperture = .020; self.start, self.end, self.cue = clock["start"], clock["end"], clock["cue"]
        self.things, self.extra, self.shots, self.id = [], [], [], beat["id"]
        self.ground, self.panels, self.warm = looks(beat); self.place_name = beat.get("ground") if beat.get("ground") in scenery.PLACES and beat["shot"] not in (*tally.SHOTS, *counters.SHOTS, *cases.SHOTS) else None; self.streams, self.acted = [], []; self.jolts = []; self.sounds = []
        self.assets = {a["id"]: a for a in beat.get("assets") or []}
        self.focus_z = .3; self.past = past; board = (beat.get("flow") or {}).get("board"); self.place = board["id"] if board else self.id
        origin = self.returning(); self.stand = 1.0; self.laid = fit.narrow(self) and beat["shot"] in fit.LAID and not origin
        if origin: self.again(*origin)
        else: getattr(self, "case" if beat["shot"] in cases.SHOTS else beat["shot"])()
        if self.laid: self.shots = [(t, *fit.lay(self, x, y), *rest) for t, x, y, *rest in self.shots]; self.room = fit.lay(self, *getattr(self, "room", (0, 3.3)))
        elif origin and fit.narrow(self): self.stand = origin[1].stand
        self.joined = bool(past) and past[-1].place == self.place
        if self.joined:  # nothing was cleared away, so the camera simply carries on from where it was
            now = tuple(past[-1].base(past[-1].end)); self.shots = [(self.start, *now)] + [c for c in sorted(self.shots) if c[0] > self.start + .7]
        if beat["shot"] in ("hero", "collage", "document") and not origin: self.liven()
        verbs = acts.listed(beat); clear = not origin and not self.joined and not self.place_name
        if clear: space.settle(self, verbs)
        self.carried = self.carry(); acts.play(self)
        if clear: space.keep(self, verbs)
        if getattr(self, "air", None): weather.stir(self, self.air)
        if self.set.get("beyond"): weather.inside(self, self.set["beyond"], hash_of(self.id) % 9973)
        self.await_()
        self.headline(); self.heard()
        for a in self.assets.values():
            if a.get("cover"): riddle.cover(self, a, hash_of)
        riddle.slips(self, hash_of)
        for t in self.things:
            if t.how != "there":
                lag = {"slap": .32, "drop": .4, "letter": .22}.get(t.how, 0)
                if t.sound: self.sounds.append((t.at + lag, t.sound, min(1, .45 + t.h / 9)))
                if t.how in ("slap", "drop") and t.h > 3: self.jolts.append((t.at + lag, t.h / 9))
        self.sounds = [q for q in self.sounds if q[0] >= self.start - .5]
        if self.joined: self.stand = past[-1].stand
        elif not origin and beat["shot"] not in cases.SHOTS: self.stand = fit.back(self)
        self.hold = self.low = None   # an investigation shot frames itself, for whatever shape the film has
        if beat["shot"] not in cases.SHOTS: self.hold = frame.steady(self); self.low = frame.lowered(self)

    def returning(self):
        """The earlier scene to go back to: something shown before is about to change, so it changes where it lies."""
        for a in self.assets.values():
            if a.get("origin") and a.get("change_cue") and self.b["shot"] == "hero":
                for s in reversed(self.past):
                    if s.b["shot"] in ("hero", "collage", "document", "cluster"):
                        for q in s.things:
                            if q.tex in a["origin"]: return a, s, q
        return None

    def again(self, a, s, q):
        """The same table as before, everything still on it, and the change happening to the thing itself."""
        said = f"{s.id}/head"; self.place = s.place; self.ground, self.panels, self.warm = s.ground, s.panels, s.warm
        self.things = [copy.copy(o) for o in s.things if not o.tex.startswith(said)]; self.extra = list(s.extra); o = self.things[[k for k in s.things if not k.tex.startswith(said)].index(q)]; o.broken = None
        for k in self.things: k.acts, k.stayed = list(k.acts), True
        o.tex, o.once, o.by, o.motion = self.tex(a), False, self.end, None; o.turn = max(min(self.when({"cue": a["change_cue"]}, 1.5), self.end - 1.9), self.start + .9)
        self.sounds += [(o.turn, "slide", .8), (o.turn + 1.42, "thud", .8)]; side = -1 if o.x > 0 else 1; near = max(o.h * 1.6, o.h * self.k.aspect[o.tex] * 1.15, 7.5); self.room = (side * 3.6, 2.8)
        self.cam(self.start, *s.base(s.end)); self.cam(max(o.turn - .5, self.start + .8), o.x * .92, o.y * .8, near, .26, .10 * side, o.z); self.cam(o.turn + 1.7, o.x * .6, o.y * .5, max(near * 1.15, 10.5), .2, -.06 * side, o.z); self.settle(o.x * .4, 0, 12.6, .15, .05 * side)
        for i, k in enumerate(k for k in self.assets.values() if k is not a): self.put(k, side * (3.4 - 2.2 * i), -.6, 5.2, z=1.0 + .2 * i, wmax=5.5)

    def carry(self):
        """The thing this scene shares with the one before stays in view while the page goes from under it."""
        if self.b.get("transition") != "carry" or not self.past or self.joined: return None
        last = self.past[-1]
        for a in self.assets.values():
            names, b, q = set(), self.b, a
            while q.get("same_as"): b, q = twin(self.plan, b, q); names.add(f"{b['id']}/{q['id']}")
            mine = next((o for o in self.things if o.tex == self.tex(a)), None); old = next((o for o in last.things if o.tex in names), None)
            if mine and old and not old.gone and not old.broken and not mine.turn:
                mine.how, mine.at, mine.born, mine.sound = "there", self.start - 1, None, None; return mine, old
        return None

    def follow(self, t0, t1, x, y, d, pan=.06, tilt=.22):
        """The camera is there for the movement, and nothing else calls it away."""
        t0 = max(t0, self.start); self.shots = [c for c in self.shots if c[0] < t0 - .5 or c[0] > t1 + .5]; self.shots += [(t0, x, y, d, tilt, pan, .8), (t1, x * 1.02, y, d * .95, tilt * .85, pan * .4, .8)]; self.shots.sort()

    def stroke(self, q, tex, size, rz, t0, long):
        """A pen mark drawn over a thing, which then belongs to it."""
        m = Thing(tex, t0, h=size / self.k.aspect[tex], how="there", ink=True, order=4); m.stroke = (t0, long); m.born = t0
        def with_it(i, t): p = q.item(t, self.k) or i; i.x, i.y, i.z, i.rz = p.x, p.y, p.z + .05, p.rz + rz
        m.acts.append(with_it); self.things.append(m)

    def await_(self):
        """The camera does not set off for a thing before it has begun to land."""
        for q in space.cast(self) if self.b["shot"] == "collage" else ():
            t = q.at - .1; c = sorted(self.shots); i = max((n for n, k in enumerate(c) if k[0] < t), default=None)
            if q.how == "there" or i is None or i + 1 == len(c) or c[i + 1][0] < t + .25 or abs(c[i + 1][1] - c[i][1]) < 1: continue
            self.shots.append((t, *c[i][1:]))

    def stream(self, t0, vx=0.0, vy=0.0): self.streams.append((t0, vx, vy))

    def gone_by(self, t):
        """How far the scenery has slid past, gathering speed as something sets off through it."""
        x = y = 0.0
        for t0, vx, vy in self.streams: a = max(t - t0, 0); s = a * a / (a + .8); x += vx * s; y += vy * s
        return x, y

    def scenery(self):
        """A place in layers of torn paper: the far ones hardly move, the near ones rush past."""
        g = self.place_name; back, layers = scenery.behind(g, self.set["hour"]), scenery.PLACES[g][2]; r = random.Random(hash_of(self.id) + 1); W, H = scenery.WIDE, scenery.TALL; kind = "night" if back == "night" else "day"; self.panel_side = r.choice((-1, 1))
        self.things.append(Thing(f"place:back:{back}", 0, z=0, h=19.5 * (1.5 if fit.tall(self) else 1), how="there", fibre=.8)); phase = r.uniform(0, 6)
        clouds = [(f"place:cloud:{kind}:{i % 3}", r.uniform(-14, 14), (r.uniform(-1.0, 5.2) if g != "sky" else (-5.6 + 11.2 * ((i * .618) % 1))), (.35, .7, 1.7)[i % 3] if g == "sky" else .06, r.uniform(1.9, 2.7) * (1.25 if i % 3 == 2 and g == "sky" else 1)) for i in range(scenery.CLOUDS.get(g, 0))]
        if g in scenery.DISCS: d = f"place:disc:{kind}"; self.things.append(Thing(d, 0, x=-self.panel_side * r.uniform(3.2, 5.0), y=2.7, z=.05, h=2.7, how="there", fibre=.7))
        origin = 0 if g in scenery.SETS else W / 2; low = 3.6 if fit.tall(self) and not fit.stands(self) else 0   # things hang one above the other here, so the ground keeps below them
        def draw(t):
            sx, sy = self.gone_by(t); made = []
            for tex, x, y, z, h in clouds:
                near = .35 + .5 * z; x = (x - (sx + .22 * t) * near + 16) % 32 - 16; y = (y + sy * near + 8.5) % 17 - 8.5 if sy else y; made.append(Item(tex, h=h, w=h * self.k.aspect[tex], x=x, y=y + .08 * math.sin(t * .7 + x), z=z, rz=.02 * math.sin(t * .5 + h * 9), fibre=.7))
            for i, (shape, _, top, z, sway) in enumerate(layers):
                near = .25 + z * .75; x = (sway * 1.2 * math.sin(t * .9 + i * 1.9 + phase) - sx * near + origin) % W - W / 2; y = top + (.13 * math.sin(t * 1.15 + i * 2.1) if sway else 0) - (4.0 * (1 - smooth(sy / 5)) * (.4 + z / 2) if any(q[2] for q in self.streams) and g == "night" else 0)
                for cap, n in ((c, n) for c in ((0, self.settled(t)) if f"place:cap:{g}:{i}" in self.k.aspect and hasattr(self, "settled") else (0,)) for n in (-1, 0)): made.append(Item(f"place:{'cap' if cap else 'layer'}:{g}:{i}", w=W + .02, h=H, x=x + n * W + W / 2, y=y - .4 - low + .20 * cap, z=z + .004 * n - .012 * bool(cap), rz=.006 * math.sin(t * .8 + i) if sway else 0, fibre=.8))
            return made
        self.extra.append(draw)
        if weather.outside(self.b): weather.blow(self, self.set["weather"], hash_of(self.id) % 9973)

    # --- helpers
    def when(self, thing, fallback=0.0):
        if isinstance(thing, dict) and "past" in thing: return self.start - 60 + 3 * thing["past"]
        return self.cue.get(thing.get("cue"), self.start + fallback) if isinstance(thing, dict) else self.cue.get(thing, self.start + fallback)

    def tex(self, a): return a.get("sheet") or f"{self.id}/{a['id']}"

    def table(self, wide=1, panel=True, litter=3):
        if self.place_name and wide <= 2: self.scenery(); return
        r = self.r; grow = 1.9 if fit.shape(self) < .8 else 1.7 if fit.narrow(self) else 1   # a narrow frame sees more of the table above and below
        self.things.append(Thing(f"panel:{self.panels[-1]}:0", 0, z=-.03, h=36 * grow, how="there", fibre=.8))
        for i, j in ((i, j) for i in range(-2, wide + 2) for j in (-1, 1)) if wide > 2 else (): self.things.append(Thing(f"ground:{self.ground}:{i % 2}", 0, x=i * 15.0 + 6, y=j * 15.5, z=-.015 - .004 * (i % 2), h=18.0, how="there", fibre=.9))
        for i in range(*((-1, wide + 1) if wide > 2 else (0, wide))): self.things.append(Thing(f"ground:{self.ground}:{i % 2}", 0, x=i * 15.0, z=.01 * (i % 2), h=(18.0 if wide > 1 else 15.4) * grow, how="there", fibre=.9))
        if self.b.get("ground") in scenery.SHEETS:
            for i in range(*((-1, wide + 1) if wide > 2 else (0, wide))): self.things.append(Thing(f"place:sheet:{self.b['ground']}", 0, x=i * 21.0, z=.022 + .004 * (i % 2), h=14.6, how="there", fibre=.9, rz=.0))
        self.panel_side = s = r.choice((-1, 1)); told = self.b.get("ground") in scenery.SHEETS   # a printed table is there to be seen
        if told: litter = min(litter, 1)
        if panel:
            self.things.append(Thing(f"panel:{r.choice(self.panels[:2])}:{r.randrange(2)}", 0, x=s * r.uniform(4.6, 5.8) + s * 3.2 * told, y=r.uniform(-.4, .4), z=.06, h=12.2, how="there", rz=r.uniform(-.09, .09), fibre=.9, curl=((-s * 4.2, 0, -s, r.uniform(-.2, .2), 1.6, .42),)))
        kinds = [q for q in ("news", "ledger", "graph", "halftone", "relief") if f"litter:{q}" in self.k.aspect]; r.shuffle(kinds); spots = [(s * 1.4, 2.9), (-s * 6.0, -2.8), (-s * 2.6, 3.2), (s * 6.2, 3.0), (s * .6, -3.6)]
        for i in range(litter):
            x, y = spots[i]; turned = r.uniform(.05, .32) * r.choice((-1, 1)); away = r.uniform(-.5, .5)
            self.things.append(Thing(f"litter:{kinds[i]}", 0, x=x + away, y=y, z=.09 + .03 * i, h=r.uniform(5.0, 6.4), how="there", rz=turned, fibre=.9, curl=((0, -s * 2.0 if i % 2 else 2.0, .2, -1 if i % 2 else 1, 1.1, .5),)))

    def scraps(self, n=3, x=0):
        """Torn corners close to the lens, soft, so the eye reads depth. They cast nothing: most of the time only the shadow would be in the picture."""
        if self.place_name: return
        for i in range(n):
            a = [(-7.4, 4.0), (7.5, -3.9), (7.2, 4.2), (-7.4, -4.1)][(i + self.r.randrange(2)) % 4]
            self.things.append(Thing(f"scrap:{self.r.choice(self.panels + (self.ground,))}:{i}", 0, x=x + a[0] * .93, y=a[1] * .98, z=2.4 + .3 * i, h=2.7, how="there", rz=self.r.uniform(0, 6.28), fibre=.8, rx=self.r.uniform(-.3, .3), shadow=False))

    def put(self, a, x, y, h, z=.4, at=None, how=None, rz=None, **kw):
        photo = a.get("medium") == "photo"; name = self.tex(a); asp = self.k.aspect[name]
        x, y = fit.lay(self, x, y); h, most = fit.size(self, h, kw.pop("wmax", h * 2.2)); h = min(h, most / asp)
        if a.get("kind") in ("document", "print"): how = how or self.r.choice(("unroll", "slap", "slide"))
        if self.place_name in scenery.STANDS and a.get("kind", "cutout") == "cutout" and self.place_name != "night": y = min(scenery.SHORE[self.place_name] - .15 - .10 * h + h / 2, max(4.1 - h / 2, -.1)); z = min(z, 1.1)   # it stands in the place, its foot behind what is nearest
        how = how or ("drop" if photo else self.r.choice(("stand", "slide", "slap")))
        kw.setdefault("fibre", 0 if photo else .3); kw.setdefault("gloss", .3 if photo else .04)
        t = Thing(name, self.when(a) if at is None else at, x=x, y=y, z=z, h=h, how=how, rz=self.r.uniform(-.05, .05) if rz is None else rz, side="l" if x < 0 else "r", **kw)
        t.steps = (lambda now: 0) if a.get("vessel") else None   # a tank only changes when money moves
        t.motion = a.get("motion"); t.once, t.by = a.get("poses_play") == "once", self.end; t.last = min(self.when({"cue": a["poses_cue"]}), self.end - .7) if a.get("poses_cue") else None; self.things.append(t)
        if a.get("change_cue"): t.turn = max(min(self.when({"cue": a["change_cue"]}, 1.5), self.end - 1.9), t.at + .9); self.sounds += [(t.turn, "slide", .8), (t.turn + 1.42, "thud", .8)]
        if a.get("kind") in ("document", "print"):
            for q in (-1, 1):
                e = Thing("tape", 0, x=x + q * h * asp * .30, y=y + h * .485, z=z + .06, h=.62, how="there", rz=q * -.12 + self.r.uniform(-.1, .1), fibre=.3, gloss=.12); e.born = t.at + (1.0 if t.how == "unroll" else .45) + .12 * (q > 0); e.on = t; self.things.append(e); self.sounds.append((e.born, "tap", .5))
        if a.get("caption"):
            n = f"caption/{hash_of(a['caption'])}"; w = h * asp; c = Thing(n, 0, x=x, y=y - h / 2 + .24 * h, z=z + .06, h=min(1.1, max(w * .9, 3.2) / self.k.aspect[n]), how="there", rz=self.r.uniform(-.02, .02), fibre=.5); c.born = t.at + (1.0 if t.how == "unroll" else .45); c.on = t; self.things.append(c)
        return t

    def told_twice(self, text):
        """A figure that a money trail already writes beside the money is not written over it again."""
        same = lambda q: re.sub(r"[\s,]", "", (q or "").lower()).replace("us$", "$"); f = self.b.get("flow") or {}; ids = {q["id"] for q in f.get("nodes") or []}
        return self.b["shot"] == "flow" and any(c.isdigit() for c in text) and same(text) in {same(q.get("display")) for q in (f.get("board") or f).get("nodes") or [] if q["id"] in ids and (q.get("shown") or f.get("alone"))}

    def headline(self):
        h = self.b.get("headline")
        if not h or not h.get("text") or self.told_twice(h["text"]): return
        at = self.when(h, .4); x, y = getattr(self, "room", (0, 3.3)); words = h["text"]; name = f"{self.id}/head"; shrink = 1
        if self.b["shot"] in space.SHOTS and not self.joined:
            size = (2.5 * self.k.aspect[name], 2.5) if h.get("style") == "stamp" else (1.75 * self.k.aspect[name], 1.75) if h.get("style") == "torn" or len(words) > 11 else (sum(1.5 * self.k.aspect[f"{name}{i}"] if c != " " else .5 for i, c in enumerate(words)), 1.62); shrink = min(1, 2 * fit.room(self)[0] / size[0]) if self.laid else 1; x, y = space.spot(self, size[0] * shrink, size[1] * shrink, at, x, y)
        elif self.b["shot"] == "multiply" and fit.narrow(self) and name in self.k.aspect: shrink = min(1, (7.4 if fit.tall(self) else 10.0) / (1.75 * self.k.aspect[name]))
        if h.get("style") == "stamp":
            self.things.append(Thing(name, at + .16, x=x, y=y, z=.95, h=2.5 * shrink, how="there", rz=self.r.uniform(-.14, -.05), order=5, fibre=.3)); self.things[-1].born = at + .16
            self.sounds.append((at + .14, "stamp", 1)); self.jolts.append((at + .14, .8)); return
        if h.get("style") == "torn" or len(words) > 11:
            if self.b["shot"] in ("hero", "collage"): edge = 6.8 if not self.laid else fit.room(self)[0]; half = min(1.75 * shrink * self.k.aspect[name] / 2, edge); x = min(max(x, half - edge), edge - half)   # a long one is moved in from the edge
            self.things.append(Thing(name, at, x=x, y=y, z=1.2, h=1.75 * shrink, how="unroll", rz=self.r.uniform(-.05, .05), fibre=.6)); return
        size = (1.62 if len(words) < 8 else 1.3) * shrink; ws = [size * .9 * self.k.aspect[f"{name}{i}"] if c != " " else .5 * shrink for i, c in enumerate(words)]; cx = x - sum(ws) / 2
        for i, c in enumerate(words):
            if c != " ":
                self.things.append(Thing(f"{name}{i}", at + i * .065, x=cx + ws[i] / 2, y=y + self.r.uniform(-.1, .1), z=1.1 + .05 * (i % 3), h=size * self.r.uniform(.94, 1.08), how="letter", rz=self.r.uniform(-.09, .09), fibre=.45))
            cx += ws[i] * .97

    def heard(self):
        """While the headline is being said it is in the picture, whatever else the camera was after."""
        words = self.b.get("headline"); it = [q for q in self.things if q.tex.startswith(f"{self.id}/head")]
        if not it or self.b["shot"] not in ("hero", "collage") or self.joined: return
        at = self.when(words, .4); top = max(q.y + q.h / 2 for q in it) + .15; ends = [q.x + s * q.h * self.k.aspect[q.tex] / 2 for q in it for s in (-1, 1)]; seen = lambda p: p[1] + p[2] * .296 > top and p[0] - p[2] * .52 < min(ends) and p[0] + p[2] * .52 > max(ends)
        if words.get("style") == "stamp":   # a verdict is not cut off by a later move of the camera
            def both(c):
                t, x, y, d, *rest = c
                if t < at or seen(c[1:]): return c
                l, r = min(x - d * .3, min(ends) - .3), max(x + d * .3, max(ends) + .3); d = max(d, (r - l) / 1.04); return (t, (l + r) / 2, max(y, top - d * .285), d, *rest)
            self.shots = [both(c) for c in self.shots]
        there = [q for q in space.cast(self) if q.at < at + .4]
        if self.b["shot"] == "collage" and there and not self.place_name:   # by then the words and everything they are about fit together
            later = sorted({q.at for q in space.cast(self) if q.at >= at + .4}); marks = [max(at - .05, self.start), *(t - .1 for t in later if t < self.end)]; self.shots = [k for k in self.shots if k[0] < at - .5]
            for t, until in zip(marks, [*marks[1:], self.end + .1]):   # each thing that lands after the words widens the view to take it in
                box = np.array([(q.x - q.h * self.k.aspect[q.tex] / 2, q.y - q.h / 2, q.x + q.h * self.k.aspect[q.tex] / 2, q.y + q.h / 2) for q in (*(q for q in space.cast(self) if q.at < max(at + .4, t + .2)), *it)]); l, b = box[:, :2].min(0); r, u = box[:, 2:].max(0); d = float(np.clip(max((r - l) / .98, (u - b) / .55), 11.5, 16.2)); c = ((l + r) / 2, (b + u) / 2)
                self.shots += [(t, *c, d, .12, .02, .8), (max(until - .6, t + .1) if until < self.end else until, *c, d * .97, .10, 0, .8)]
            self.shots.sort(); return
        if all(seen(self.framing(t)) for t in np.linspace(at + .4, max(min(at + 1.7, self.end), at + .4), 5)): return
        d = 14.4; x = float(np.clip(self.framing(at)[0] * .4, max(ends) - d * .5, min(ends) + d * .5)) if max(ends) - min(ends) < d else sum((min(ends), max(ends))) / 2; y = max(top - d * .285, 0)
        self.shots = [c for c in self.shots if c[0] < at - .5 or c[0] > at + 1.9]; self.shots += [(max(at - .05, self.start), x, y, d, .16, .02, .8), (max(at + 1.8, self.start + .1), x, y, d * .98, .14, 0, .8)]; self.shots.sort()

    def pin(self, x, y, at, z=.3):
        body = self.k.pin; self.sounds.append((at + .16, "pin", .7))
        def draw(t):
            if t < at: return []
            u = clamp((t - at) / .18); lift = (1 - u * u) * 3
            m = np.eye(4); m[:3, :3] = Item("", rx=-.35, ry=.28).model()[:3, :3]; m[:3, 3] = x, y, z + lift
            return [Item("metal", mesh=self.k.needle, basis=m, fibre=0, gloss=.6, order=3), Item("pinhead", mesh=body, basis=m, fibre=0, gloss=1.0, order=3)]
        self.extra.append(draw)

    def string(self, a, b, t0, t1, z=.95, sag=.35, r=.034):
        self.sounds.append((t0, "string", .6))
        def draw(t):
            u = smooth((t - t0) / max(t1 - t0, .01))
            if u <= .01: return []
            s = np.linspace(0, u, 44); a3, b3 = np.array([*a, z]), np.array([*b, z]); p = a3 + (b3 - a3) * s[:, None]
            twang = math.exp(-max(t - t1, 0) * 5) * math.sin((t - t1) * 45) * .10 if t > t1 else 0
            p[:, 2] += -sag * 4 * s * (1 - s) + twang * np.sin(s * np.pi); p[:, 1] -= sag * .55 * 4 * s * (1 - s)
            return [Item("thread", mesh=tube(p, r), fibre=0, gloss=.03, order=3)]
        self.extra.append(draw)

    def cam(self, t, x=0, y=0, d=15.3, tilt=.10, pan=0.0, fz=.3, hold=True):
        """Rest on what matters, creeping in, then travel in one move just before the next thing lands."""
        if hold and self.shots and t - self.shots[-1][0] > 1.9:
            p = self.shots[-1]; self.shots.append((t - 1.25, p[1] * .97, p[2], p[3] * (.965 - .012 * min(t - p[0], 4)), p[4] * .85, p[5] * .4, p[6]))
        self.shots.append((t, x, y, d, tilt, pan, fz))

    def settle(self, x=0, y=0, d=14.4, tilt=.14, pan=0.0, fz=.6, after=1.35):
        """The whole picture, held long enough to read, still closing in slowly."""
        t = self.shots[-1][0] + after; t = min(max(t, self.shots[-1][0] + .8), max(self.end - .9, self.shots[-1][0] + .8)); self.cam(t, x, y, d, tilt, pan, fz)
        if self.end > t: self.shots.append((self.end + .1, x * .9, y, d * (1 - min(.028 * (self.end - t), .16)), tilt * .7, -pan - .03, fz))

    def liven(self):
        """Never rest for long: where nothing lands for a while, travel in to something already on the table."""
        look = [q for q in self.things if q.how != "there" and q.tex in {self.tex(a) for a in self.assets.values()}]; busy = sorted([q.at for q in self.things if q.how != "there"] + [q.turn for q in look if q.turn]); c = sorted(self.shots); made = []; n = 0
        for a, b in zip(c, c[1:]):
            still = max([a[0], *(q + .5 for q in busy if q < b[0])]); there = [q for q in look if q.at < still]
            while b[0] - still > 2.1 and there:
                q = max(there, key=lambda q: (q.turn or 0, bool(q.motion)) if n == 0 else (0, abs(q.x - made[-1][1]))); step = min(1.7, (b[0] - still) * .55); near = n % 2 == 0; s = -1 if q.x > 0 else 1
                still += step; made.append((still, q.x * .80, q.y * .7 + q.h * (.13 if near else .02), max(q.h * 1.02, q.h * self.k.aspect[q.tex] * 1.02, 6.4) if near else max(q.h * 1.75, 10.5), .30 if near else .18, (.20 if near else -.10) * s, q.z)); n += 1
        self.shots = sorted(c + made)

    # --- shots
    def hero(self):
        self.table(); a = list(self.assets.values()); s = self.panel_side if len(a) > 1 or self.b.get("headline") or not self.place_name else self.panel_side * .25; big = next((q for q in a if q.get("role") == "hero"), a[0]); rest = [q for q in a if q is not big]; words = self.b.get("headline")
        place = {big["id"]: (s * 3.1, -.15, 7.5, 8.6)}; tall = self.k.aspect[self.tex(big)] < .8
        spots = [(-s * 3.7, -1.5, 5.2), (-s * .6, -2.7, 3.2), (-s * 6.0, 2.3, 3.0)] if words else [(-s * (3.0 if tall else 4.2), -.3, 6.4), (-s * .4, -2.8, 3.2), (-s * 5.8, 2.9, 3.0)]
        for q, (x, y, h) in zip(rest, spots): place[q["id"]] = (x, y, h, 7.6)
        order = sorted((q for q in a if q["id"] in place), key=lambda q: self.when(q, .2 if q is big else 1.5)); first = order[0]; self.room = (-s * 3.7, 2.7); top = -9.0
        for i, q in enumerate(order):
            x, y, h, w = place[q["id"]]; at = self.start + .06 if i == 0 else self.when(q, 1.2 * i); laid = self.put(q, x, y, h, z=.55 + .2 * i, at=at, how=None if q is not big else "stand" if q.get("medium") != "photo" else "drop", wmax=w)
            if i == 0: self.cam(self.start, x * .78, y * .5, 11.4, .30, -s * .12, .6); self.cam(self.start + 1.3, x * .70, y * .5, 11.9, .26, -s * .08, .6)
            else: self.cam(max(at + .3, self.shots[-1][0] + .5), x * .30 + self.shots[-1][1] * .35, y * .2, 13.2, .20, .05 * s, .6)
            if words and i == 0:
                t = self.when(words, .8); later = [self.when(o, 9) for o in order[1:]]
                if all(abs(t - o) > .9 for o in later) and t > self.start + 1.4: self.cam(t - .1, self.room[0] * .35, .5, 13.6, .18, 0, .7)
            if self.place_name in scenery.STANDS and self.place_name != "night" and q.get("kind", "cutout") == "cutout": top = max(top, laid.y + laid.h / 2)
            if q.get("change_cue"): t = self.things[-1].turn or self.when({"cue": q["change_cue"]}); self.shots = [c for c in self.shots if c[0] < t - .4]; self.shots += [(t - .1, x * .85, y * .5, 11.0, .26, -s * .10, .7), (t + 1.6, 0, 0, 12.6, .22, s * .06, .7)]
        self.shots.sort(); self.scraps(2); self.settle(0, 0, 14.2 if len(order) > 1 or words else 12.8, .15, s * .05)
        if top > -9: self.shots = [(t, x, max(y, top + .3 - .284 * max(d, 12.9)), max(d, 12.9), *rest) for t, x, y, d, *rest in self.shots]   # whoever stands in a place keeps their head in the picture

    def collage(self):
        a = list(self.assets.values()); self.table(panel=True); n = len(a); s = -self.panel_side
        spots = {1: [(0, 0, 7)], 2: [(-3.5, -.2, 7.2), (3.4, -.3, 7.0)], 3: [(-4.4, -.1, 7.4), (.35, -1.5, 5.4), (4.7, .15, 7.0)], 4: [(-5.0, .1, 6.8), (-1.2, 1.7, 4.4), (.9, -2.0, 4.6), (4.9, .1, 6.6)]}.get(n, [(-5.6, 1.4, 4.4), (-4.4, -2.5, 3.7), (.1, .2, 5.4), (4.7, 2.0, 4.0), (5.0, -2.3, 3.8)])
        a.sort(key=lambda q: self.when(q, 9)); a = a[:5]; self.cam(self.start, spots[0][0] * .80, spots[0][1] * .5, 11.2, .28, -.10, .6)
        if n == 3: spots = [spots[0], spots[2], spots[1]] if self.k.aspect[self.tex(a[2])] > self.k.aspect[self.tex(a[1])] else spots
        for i, (q, (x, y, h)) in enumerate(zip(a, spots)):
            t = self.put(q, x, y, h, z=.4 + .22 * i, wmax=7.8 if n < 3 else 6.2, at=self.start + .06 if i == 0 else max(self.when(q, i * 1.1), self.start + .5 * i))
            if i: self.cam(max(t.at + .2, self.shots[-1][0] + .5), x * .5, y * .4, 12.4, .20, .03 * (-1) ** i, .6)
        self.room = (spots[min(1, n - 1)][0] * .2, .9 if (self.b.get("headline") or {}).get("style") == "stamp" and not any(c.isdigit() for c in self.b["headline"]["text"]) else 2.9)
        for q, (x, y, h) in zip(a, spots):   # over what is chased, clear of the one running
            if any(v["verb"] == "chase" and v.get("to") == q["id"] for v in acts.listed(self.b)): self.room = (x, 2.9)
        self.scraps(2); self.settle(0, -.1, 14.4, .15)

    def reveal(self):
        """The sheet we are looking at rips open and rolls back from what it was hiding."""
        a = sorted(self.assets.values(), key=lambda q: q.get("role") != "hero"); big = a[0]; dark = self.r.choice(self.panels); lead = 0
        self.things.append(Thing(f"panel:{dark}:0", 0, z=.0, h=13, how="there", fibre=.9, x=-4)); self.things.append(Thing(f"panel:{dark}:1", 0, z=.02, h=13, how="there", fibre=.9, x=5)); self.things.append(Thing(f"panel:{dark}:0", 0, z=-.03, h=30, how="there", fibre=.8))   # and on past where the halves lay
        t0 = max(min(self.when(big, .8) - .7, self.end - 1.6), self.start + .5); self.put(big, 0, -.1, 6.7, z=.35, at=t0 - 9, how="there", wmax=9).bare = t0 + .3
        for i, (n, x, y, rz) in enumerate((('news', -3.6, 1.6, .2), ('graph', 4.0, -1.6, -.18), ('ledger', 3.6, 3.4, .3))): self.things.append(Thing(f"litter:{n}", 0, x=x, y=y, z=.05 + .03 * i, h=6.2, how="there", rz=rz, fibre=.9))
        for q, (x, y, h) in zip(a[1:], [(-4.3, -1.6, 3.7), (4.3, -1.2, 3.9), (4.4, 2.4, 2.6)]): 
            at = self.when(q, t0 - self.start + .8); early = at < t0
            if early and t0 - at > 1.2: x, y, h = x * .80, -.1, 6.4; lead = lead or x
            p = self.put(q, x, y, h, z=.9, wmax=7 if h > 6 else 5, at=at if early else max(at, t0 + .8))
            if early: p.leave = (t0, 1 if x > 0 else -1)  # it lies on the sheet, so it goes with it
        if t0 - self.start > 1.6:  # a long wait is spent on a used sheet, not a blank one
            for n, x, y, rz in (("news", -5.4, 2.7, .12), ("ledger", 5.6, -2.6, -.16), ("graph", 5.0, 3.1, .2)):
                p = Thing(f"litter:{n}", 0, x=x, y=y, z=.70, h=4.6, how="there", rz=rz, fibre=.9); p.leave = (t0, 1 if x > 0 else -1); self.things.append(p)
        self.sounds.append((t0, "rip", 1)); self.room = (0, 3.6)
        def halves(t):
            ajar = .03 if lead else .6; u = ajar * (smooth((t - self.start - .3) / max(t0 - self.start - .5, .2)) if lead else .4 + .6 * clamp((t - self.start) / max(t0 - self.start, .2))) + (1 - ajar) * smooth((t - t0) / 1.15); away = 7 * smooth((t - t0 - .5) / 1.2); made = []  # it strains first, and what it hides shows through the gap
            for s in (-1, 1):
                w = 11.0; c = -w / 2 + .9 + u * 5.4
                i = Item(f"half:{self.ground}:{'l' if s < 0 else 'r'}", w=w, h=12.6, x=s * 4.58 + s * u * .5 + s * away, z=.62 + .02 * (s > 0), fibre=.85, grid=(80, 24), rz=s * u * .045)
                if u > 0: i.curl = ((-s * (-c), 0, -s, 0, .62, 2 * math.pi * min(1, .15 + u * 1.6)),) if s < 0 else ((c, 0, -1, 0, .62, 2 * math.pi * min(1, .15 + u * 1.6)),)
                made.append(i)
            return made
        self.extra.append(halves)
        self.cam(self.start, lead * .55 or .3, .2, 12.4 if lead else 14.8, .22 if lead else .16, .05, .6); self.cam(t0, lead * .3, 0, 12.8 if lead else 14.0, .2, 0, .6); self.shots.append((t0 + 1.5, 0, -.1, 12.9, .26, -.10, .5)); self.shots.append((self.end + .2, 0, .1, 10.6, .12, .09, .5))

    def document(self):
        self.table(); a = list(self.assets.values()); doc = next((q for q in a if q.get("kind") == "document"), a[0]); rest = [q for q in a if q is not doc]; s = -1 if rest else 0
        lines = len((doc.get("document") or {}).get("lines") or []); h = {True: 5.4, False: 8.4}[lines < 3]; x, y = s * -3.5, -.2; rz = self.r.uniform(-.05, .05); at = self.when(doc, .2) if rest else self.start + .2
        d = self.put(doc, x, y, h, z=.3 if doc.get("kind") == "document" else .62, at=at, how=self.r.choice(("slap", "unroll")), rz=rz, fibre=.55, wmax=8.6)
        for q, (px, py, ph) in zip(rest, [(-3.9, -.5, 6.8), (-.3, -2.5, 4.0), (-6.2, 2.8, 2.7)]): self.put(q, px, py, ph, z=.6, wmax=7.4, at=self.start + .06 if q is rest[0] else None)
        w = d.h * self.k.aspect[d.tex]; spot = self.k.spots.get(d.tex); ty = max(self.when(doc.get("document", {}).get("key_cue") or doc.get("cue"), 1.2) + .7, at + 1.1); self.room = (-3.8, 3.2)
        if spot:
            lx, ly = (spot[0] + spot[2] / 2 - .5) * w, (.5 - spot[1] - spot[3] * .5) * d.h; gx, gy = x + lx * math.cos(rz) - ly * math.sin(rz), y + lx * math.sin(rz) + ly * math.cos(rz)
            if self.laid: tx, ty_ = d.x + gx - x, d.y + gy - y; gx, gy = fit.unlay(self, tx, ty_)
            else: tx, ty_ = gx, gy
            rw = spot[2] * w + .9; m = Thing(f"{self.id}/ring", ty, x=tx, y=ty_, z=.42, h=rw / self.k.aspect[f"{self.id}/ring"], how="there", rz=rz, ink=True, order=4); m.stroke = (ty, .65); self.things.append(m)
            self.sounds.append((ty, "marker", .9))
            self.cam(self.start, -x * .7, 0, 11.8, .28, .08); self.cam(max(at, self.start + .6), -x * .3, 0, 12.8, .22, .03); self.cam(max(ty - .2, at + .7), gx * .70, gy * .6, 11.4, .24, -.06); self.cam(max(ty, at + .8) + 1.0, gx * .86, gy * .8, 9.6, .22, -.09); 
            late = [self.when(q, 9) for q in rest[1:]]
            if late and max(late) > ty + .4: self.shots = [q for q in self.shots if q[0] < max(late) - .2]; self.cam(max(late) + .1, -.2, -.3, 13.2, .2, .02, hold=False)
            self.cam(self.end + .3, 0, -.1, 13.0 if late else 14.0, .16, -.05, hold=False)
        else: k = .15 if rest else .55; self.cam(self.start, x * k, 0, 14.5, .22, .06); self.cam(self.end, x * k, 0, 13.4 if rest else 12.4, .14, -.05)
        self.scraps(1)

    def relay(self): travel.draw(self)

    def split(self): travel.draw(self)

    def gather(self): travel.draw(self)

    def loop(self): travel.draw(self)

    def flow(self):
        """People and places pinned along a thread; what moves between them really moves, in amounts you can count. Money may split and meet again."""
        f = self.b["flow"]
        if f.get("alone") and self.b["shot"] == "flow": return self.lone()
        board = f.get("board"); nodes, edges = (board["nodes"], board["edges"]) if board else (f["nodes"], f["edges"]); name = {q["id"]: q for q in nodes}; deep = {q["id"]: 0 for q in nodes}
        onward, after = [], {q["id"]: {q["id"]} for q in nodes}
        for e in board["whole"] if board else edges:   # money that comes back does not move the one who gets it
            if e["from"] in after[e["to"]]: continue
            onward.append(e)
            for k in after: after[k] |= after[e["to"]] if e["from"] in after[k] else set()
        for _ in nodes:
            for e in onward: deep[e["to"]] = min(max(deep[e["to"]], deep[e["from"]] + 1), len(nodes) - 1)
        cols = [[q["id"] for q in nodes if deep[q["id"]] == c] for c in range(max(deep.values()) + 1)]; cols = [c for c in cols if c]; n = max((c + 1 for c, ids in enumerate(cols) if any("later" not in name[i] for i in ids)), default=1)
        if board: self.r = random.Random(hash_of(board["id"])); self.ground, self.panels, self.warm = MOODS.get(board["mood"], MOODS["calm"])
        sheets = board["id"] if board else self.id; paid = bool(f.get("held")); gap = 6.7 if paid else 7.6; at, pos, size = {}, {}, {}
        self.table(max(2, math.ceil(n * gap / 15) + 1), False, 0); self.dens = {}; pieces = 0; base, tags = {}, {}
        for c, ids in enumerate(cols):
            m = len(ids); h = ({1: 6.3, 2: 3.8} if paid else {1: 6.2, 2: 3.7}).get(m, 2.6)
            for r, i in enumerate(ids):
                q = name[i]
                if "later" in q: pieces += 1; continue
                if board: self.r = random.Random(hash_of(board["id"] + i))
                x, y = c * gap + (self.r.uniform(-.25, .25) if m == 1 else .5 * (-1) ** r), (0 if m == 1 else ((m - 1) / 2 - r) * (4.3 if paid else 4.5)) + (.2 * (-1) ** c if m == 1 else 0); into = [self.when(e, 1.0 + c) for e in edges if e["to"] == i]; asset = q.get("picture") or self.assets.get(q.get("asset"))
                own = self.when(asset, 99) if asset else self.when(q, 99); at[i] = self.start - 90 if "past" in q else self.start + .06 if c == 0 and r == 0 else max(self.start + .5 + .4 * c, min([own, *into]) if into else own if own < self.end else self.start + .5); pos[i], size[i] = (x, y), h
                self.things.append(Thing(f"panel:{self.panels[(c + r) % 3]}:{(c + r) % 2}", 0, x=x, y=y, z=.05 + .012 * pieces, h=10.2 if m == 1 else 4.9 + (.8 if m == 2 else -.4), how="there", rz=self.r.uniform(-.05, .05) + (1.5708 if m > 1 else 0), fibre=.9)); pieces += 1
                if board and at[i] > self.start + .3: k = self.things[-1]; k.how, k.at, k.side, k.sound = "slide", max(at[i] - .6, self.start + .1), "r", "slide"
                side = (-.9 if m == 1 else -1.35) if paid else -.9 if m > 1 else 0
                spot = lambda a, t, how: self.put(a, x + side, y + (.6 if paid and m == 1 else .2 if paid else -.2), h, z=.55, at=t, how=how, wmax=5.6 if m == 1 else 3.6 if paid else 4.2, rz=self.r.uniform(-.03, .03)); new = q.get("next")
                if new and not asset: spot(new, max(self.when(new, .8), self.start + .4), "drop"); new = None
                if new and new.get("change_cue"): asset = new
                old = spot(asset, at[i], "stand" if asset.get("medium") != "photo" else "drop") if asset else None
                if paid and old and asset.get("den"): self.dens[i] = Den(asset["den"], old, self.k.aspect[old.tex], self.r)
                if new and asset is not new: k = spot(new, max(self.when(new, .8), self.start + .4), "slap"); k.z += .06; old.gone = k.at + .3
                base[i] = (x + (1.75 if m == 1 else 1.45), y - (2.2 if m == 1 else .5)); low = base[i][1] - (1.15 if m == 1 else 1.02); tall = 1.55 if q.get("name") and q.get("shown") else .95 if q.get("name") else 1.15; two = paid and len(stacked(q.get("name"))) > 1; tall += .5 * two; low -= .22 * two
                tag = f"{sheets}/tag{[k['id'] for k in nodes].index(i)}"; broad = 0
                known = q.get("name") or (q.get("shown") if paid else q.get("display") or q.get("label"))
                if paid and known: tall = min(tall, 4.5 / self.k.aspect[tag]); broad = tall * self.k.aspect[tag]
                if known: self.things.append(Thing(tag, at[i] + .5, x=base[i][0] - .2 - max(0, broad - 3) / 4 if paid else x + (.3 if m == 1 else 1.7), y=low if paid else y - (3.35 if m == 1 else .9), z=.95 if paid else 1.5, h=tall if paid else min(1.25, 5.8 / self.k.aspect[tag]), how="slap", rz=self.r.uniform(-.05, .05), fibre=.5)); pos[i] = (x, y); tags[i] = self.things[-1]; tags[i].drop = .24 * two; self.labels = [*getattr(self, "labels", ()), tags[i]]
        top_of = lambda i: (pos[i][0] + (-.6 if paid else 0), pos[i][1] + size[i] / 2 + ((.9 if size[i] > 5 else .3) if paid else .25 if size[i] > 5 else -.1))
        for i in pos: self.pin(*top_of(i), at[i] + .35, z=.95)
        nodes = [q for q in nodes if q["id"] in pos]; fresh = [e for e in edges if "past" not in e]
        top = max([abs(e.get("value") or 1) for e in edges] or [1]); told, paid_on = {}, {}
        in_turn = sorted(edges, key=lambda e: self.when(e, 1.2 + edges.index(e)))
        for j, e in enumerate(in_turn):
            a, b = top_of(e["from"]), top_of(e["to"]); t0 = max(min(self.when(e, 1.2 + j), at[e["to"]] + .1), at[e["from"]] + .45)
            if paid: t0 = max(self.when(e, 1.2 + j), at[e["to"]] + .15, at[e["from"]] + .6, at[e["from"]] + (1.3 if e["from"] in self.dens and self.dens[e["from"]].open else 0), *[told[k] + across(f) for k in told if k[1] == e["from"]], *[told[k] + .7 for k in told]); told[e["from"], e["to"], j] = t0; paid_on[e["pays"]] = max(t0, paid_on.get(e["pays"], t0)); e = {**e, "at": t0}
            self.string(a, b, t0, t0 + .7)
            if paid: continue
            car = self.assets.get(e.get("carrier")); tex = self.tex(car) if car else money.sheet(money.plain(e.get("unit") or name[e["from"]].get("unit"))); count = max(3, round(10 * abs(e.get("value") or top) / top)); big = 1.8 if self.k.aspect[tex] < 1 else 1.05
            def ride(t, a=a, b=b, t0=t0, tex=tex, count=count, big=big, apart=1.0 / count):
                made = []
                for c in range(count):
                    u = (t - t0 - .4 - c * apart) / 1.35
                    if not 0 < u < 1: continue
                    v = smooth(u) * .6 + u * .4; px, py = a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v - 1.0 - 1.4 * math.sin(math.pi * v); k = min(1, 5 * u, 5 * (1 - u))
                    made.append(Item(tex, h=big * k, w=big * k * self.k.aspect[tex], x=px, y=py, z=1.3 + 1.5 * math.sin(math.pi * v), rz=math.sin(t * 5 + c) * .22, rx=.25 * math.sin(t * 6 + c * 2), ry=.35 * math.cos(t * 5 + c), order=2, fibre=.1, gloss=.12, grid=(10, 6), wave=(.05, 2.2, 1.0, t * 9 + c)))
                return made
            self.extra.append(ride); self.sounds += [(t0 + .5 + c / count, "flick", .4) for c in range(0, count, 2)]
        self.extra += [s.crowd for s in self.past if board and s.place == self.place and hasattr(s, "crowd")]  # strangers' money stays where it was thrown in
        for i, den in self.dens.items():   # a tank fills when money comes to it empty, and runs dry whenever it has paid out all it had
            if den.kind != "pool" or not told: continue
            has = {k: v for k, v in (board or f)["held"].items() if money.node(k) == i}; most = {k: (board or f)["full"][k] for k in has}
            for k in has:   # what is paid out before anything comes back was there from the start
                run = np.cumsum([e["value"] * ((e["gets"] == k) - (e["pays"] == k)) for e in in_turn]); has[k] = max(has[k], -run.min())
            dry = not any(has.values()); turns = [(-math.inf, dry)]
            for (_, _, j), t in sorted(told.items(), key=lambda q: q[1]):
                e = in_turn[j]
                for k, way, late in ((e["pays"], -1, .2), (e["gets"], 1, 1.0)):
                    if k in has: has[k] += way * e["value"]; dry = all(v <= .01 * most[k] for k, v in has.items()); turns.append((t + late, dry))
            def level(t, turns=turns):
                n = max(n for n, q in enumerate(turns) if q[0] <= t); now, was = turns[n][1], turns[max(n - 1, 0)][1]; u = min(int((t - turns[n][0]) / .25), 4) if n else 4
                return 4 * now if now == was else u if now else 4 - u
            den.thing.steps = level
        for i in list(tags) if paid else ():   # an amount is written once the money it counts is in; until then only the name is there
            came = [t for k, t in told.items() if k[1] == i and t > self.start]
            if not came or not name[i].get("shown") or (board or f)["held"].get(i) or tags[i].at < self.start: continue
            g = tags[i]; begun, g.at = g.at, max(g.at, min(came) + 1.5)
            if g.at > begun + .3 and name[i].get("name") and f"{g.tex}/name" in self.k.aspect: h = min(.95 + .5 * (len(stacked(name[i]["name"])) > 1), 4.5 / self.k.aspect[f"{g.tex}/name"]); q = Thing(f"{g.tex}/name", begun, x=g.x, y=g.y, z=g.z, h=h, how="slap", rz=g.rz, fibre=.5); q.gone = g.at + .3; self.things.append(q); self.labels = [*self.labels, q]
        if self.b["shot"] in ("closer", "overview"):
            self.piles(nodes, sorted(told.items(), key=lambda q: q[1]), sorted(edges, key=lambda e: self.when(e, 1.2 + edges.index(e))), base, at)
            for i, w in f["was"].items():
                if i in tags: g, q = tags[i], name[i]; self.things.append(Thing(w, 0, x=g.x + .02, y=g.y - g.drop - (0 if not q.get("name") else .34 if q.get("shown") else .62), z=g.z + .10, h=1.05, how="there", rz=-g.rz, fibre=.5))
            for i in pos:
                g = tags.get(i); gone = sum(e["value"] for e in edges if e["pays"] == i)
                if g and (name[i].get("shown") or i in f["was"]) and gone and gone >= .99 * board["full"][i]: self.things.append(Thing("strike", 0, x=g.x, y=g.y - g.drop - (.62 if not name[i].get("shown") else .27 if name[i].get("name") else 0), z=g.z + .14, h=g.h * self.k.aspect[g.tex] * .92 / self.k.aspect["strike"], how="there", rz=g.rz + .03, ink=True, order=4))
            return pos, size, base, edges
        live = [pos[k][0] for e in fresh for k in (e["from"], e["to"])] if board else []; reach = (min(live) - 3.6, max(live) + 4.2) if live else (-3.6, (n - 1) * gap + 4.2); wide = lambda a, b: max((b - a) / 1.05, 14.4)
        self.cam(self.start, pos[min(fresh, key=self.when)["from"]][0] + .3 if board and fresh else -.2, -.25 if paid else 0, 13.6 if paid else 10.8, .26, -.12, .6)
        if paid:
            self.piles(nodes, sorted(told.items(), key=lambda q: q[1]), sorted(edges, key=lambda e: self.when(e, 1.2 + edges.index(e))), base, at)
            for i, q in enumerate(nodes):
                was = f.get("was", {}).get(q["id"])
                if was and q["id"] in tags: g = tags[q["id"]]; self.things.append(Thing(was, 0, x=g.x + .02, y=g.y - g.drop - (0 if not q.get("name") else .34 if q.get("shown") else .62), z=g.z + .10, h=1.05, how="there", rz=-g.rz, fibre=.5))
            for i, q in enumerate(nodes):  # what stays behind is written over what was there
                if q["id"] in f["left"] and q["id"] in tags and any(q["id"] in (e["pays"], e["gets"]) for e in fresh):
                    due = [t + .3 for k, t in told.items() if k[1] == q["id"] and f["left"][q["id"]] == f"+ {in_turn[k[2]].get('worth')}"]
                    if not due and q["id"] not in paid_on: continue
                    g = tags[q["id"]]; self.things.append(Thing(f"{self.id}/left-{q['id']}", (max(due) if due else paid_on[q["id"]]) + 1.2, x=g.x + .02, y=g.y - g.drop - (0 if not q.get("name") else .34 if q.get("shown") else .62), z=g.z + .12, h=1.05, how="slap", rz=-g.rz, fibre=.5))
            for q in nodes:  # an emptied account has its amount crossed out
                gone = [e["value"] for e in edges if e["pays"] == q["id"]]; g = tags.get(q["id"])
                if g and (q.get("shown") or f.get("was", {}).get(q["id"])) and gone and sum(gone) >= .99 * ((self.b["flow"].get("board") or self.b["flow"])["held"][q["id"]] + sum(e["value"] for e in edges if e["gets"] == q["id"])):
                    t = paid_on[q["id"]] + 1.3; broad = g.h * self.k.aspect[g.tex] * .92; m = Thing("strike", t, x=g.x, y=g.y - g.drop - (.62 if not q.get("shown") else .27 if q.get("name") else 0), z=g.z + .14, h=broad / self.k.aspect["strike"], how="there", rz=g.rz + .03, ink=True, order=4); m.stroke = (t, .3); self.things.append(m); self.sounds.append((t, "marker", .6))
            for (a, b, _), t in sorted(told.items(), key=lambda q: q[1]):
                if t < self.start or t < self.shots[-1][0] + .7: continue
                x0, x1 = sorted((pos[a][0], pos[b][0])); self.cam(t + .15, (x0 + x1) / 2 + .35, -.2, wide(x0 - 3.2, x1 + 4.3), .22, .06 * (-1) ** len(self.shots), .8, hold=False)
            t = max(min(max(told.values()) + 1.5, self.end - .9), self.shots[-1][0] + .6); d = wide(*reach); mid = sum(reach) / 2; self.cam(t, mid, -.15, d, .15, 0, .8, hold=False); last = [pos[k[1]] for k in sorted(told, key=told.get) if not any(e["from"] == k[1] for e in edges)]; fx, fy = np.mean(last, 0) if last else (mid, 0)
            if self.end - t > 1.4: self.shots.append((t + .8, mid, -.15, d * .97, .14, 0, .8)); self.shots.append((self.end + .3, mid * .35 + fx * .65, -.2, max(d * .76, 14.2), .20, .08, .8))
            else: self.shots.append((max(self.end, t) + .3, mid, -.15, d * .93, .10, -.04, .8))
        else:
            for c in range(1, n):
                t = min(at[i] for i in cols[c]); self.cam(max(t + .3, self.shots[-1][0] + .6), c * gap - gap * .30, 0, 11.8 if len(cols[c]) == 1 else 12.6, .20, .07 * (-1) ** c, .6)
            self.settle((n - 1) * gap / 2, .1, min(((n - 1) * gap + 6.6) / 1.05, 27), .12, after=1.5)
        self.room = ((reach[0] + reach[1]) / 2, 3.9)

    def closer(self):
        """Lean in on one account of the board, where its money lies. A crowd is other people's money thrown in with it."""
        c = self.b["closer"]; pos, size, base, _ = self.flow(); i = c["node"]; x, y = pos[i]; bx, by = self.dens[i].mid if i in self.dens else base[i]; t = max(self.when(c, 1.0), self.start + .7)
        self.cam(self.start, x + .4, y, 15.0, .2, .06, .6); self.cam(t, x + .75, y - .4, 9.6, .30, -.08, .8, hold=False); self.shots.append((self.end + .2, bx * .75 + x * .25, by * .6 + y * .4, 8.0 if not c.get("crowd") else 9.0, .34, .08, 1.0)); self.room = (x, y + 3.4)
        if not c.get("crowd"): return
        r = random.Random(hash_of(self.id)); high = .7 + .036 * 28; n = 22; w = self.k.aspect["note:other"]; stay = min(2.6, max(self.end - t - 1.2, 1.0)); way = [(r.uniform(0, 6.28), r.uniform(1.0, 2.3), r.uniform(0, .5), r.uniform(-.45, .45), r.uniform(-.7, .7), r.uniform(-.55, .55)) for _ in range(n)]
        self.sounds += [(t + .1 * k, "flick", .4) for k in range(0, 26, 2)]
        def draw(now):
            made = []
            for k, (a, far, late, rz, dx, dy) in enumerate(way):
                u = (now - t - late) / .7
                if u < 0: continue
                a += (now - t) * 2.4; come = 14 * (1 - out(u, 3)); down = smooth((now - t - late - stay) / .8); ox, oy = bx + math.cos(a) * (far + come), by + .9 + math.sin(a) * (far * .75 + come); f = 1 - down
                made.append(Item("note:other", h=1.12, w=1.12 * w, x=ox + (bx + dx - ox) * down, y=oy + (by + 1.1 + dy - oy) * down, z=high + .5 * f + .036 * k * (.4 + .6 * down) + .4 * f * math.sin(a * 2), rz=a * f + rz, rx=.3 * f * math.sin(a), ry=.3 * f * math.cos(a), fibre=.2, gloss=.06, grid=(12, 5), wave=(.012 + .07 * f, 1.7, .8, k + now * 7 * f), order=2))
            return made
        self.crowd = draw; self.extra.append(draw)

    def overview(self):
        """Pull back over everything that has been laid down so far."""
        if (self.b.get("flow") or {}).get("board"):
            pos, size, base, edges = self.flow(); last = pos[edges[-1]["to"]] if edges else (0, 0); xs = [p[0] for p in pos.values()]; x0, x1 = min(xs) - 3.6, max(xs) + 4.2; mid = (x0 + x1) / 2; d = max((x1 - x0) / 1.12, 15)
            self.cam(self.start, last[0] + .6, last[1] - .2, 13.0, .26, .08, .7); self.cam(self.start + min(3.4, (self.end - self.start) * .6), mid, -.2, d, .16, 0, .8, hold=False); self.shots.append((self.end + .2, mid, -.1, d * .95, .08, -.03, .8)); self.room = (mid, 4.6)
            if d > 26:  # too long a trail to read from that far, so it is walked back to where it began
                span = self.end - self.start; self.shots = self.shots[:1]; self.shots += [(self.start + .22 * span, x1 - 11, -.2, 21, .18, .05, .8), (self.start + .85 * span, x0 + 10.5, -.2, 21, .16, -.05, .8), (self.end + .2, x0 + 10, -.2, 19.5, .14, -.06, .8)]
            return
        cast = self.b["cast"]; n = len(cast); wide = 4 if n > 4 else max(n, 1); rows = math.ceil(n / wide); spots = []
        self.table(max(2, math.ceil(wide * 6.2 / 15) + 2), False, 0)
        for i, a in enumerate(cast):
            row, k = divmod(i, wide); held = min(wide, n - row * wide); k = k if row % 2 == 0 else held - 1 - k; x, y = (k + (wide - held) / 2) * 6.2 + self.r.uniform(-.3, .3), ((rows - 1) / 2 - row) * 6.0 + self.r.uniform(-.25, .25); spots.append((x, y))
            self.things.append(Thing(f"panel:{self.panels[i % 3]}:{i % 2}", 0, x=x, y=y, z=.05 + .012 * i, h=6.6, how="there", rz=self.r.uniform(-.09, .09), fibre=.9)); self.put(a, x, y, 4.6, z=.5, at=self.start - 9, how="there", wmax=5.0); self.pin(x, y + 2.7, self.start - 9, z=.95)
        for p, q in zip(spots, spots[1:]): self.string((p[0], p[1] + 2.7), (q[0], q[1] + 2.7), self.start - 8, self.start - 7)
        mid, d = (wide - 1) * 3.1, max((wide * 6.2 + 1.5) / 1.12, (rows * 6.0 + 2) / .62, 13); x, y = spots[-1]
        self.cam(self.start, x, y, 8.4, .28, .08, .6); self.cam(self.start + min(3.4, (self.end - self.start) * .6), mid, 0, d, .16, 0, .6, hold=False); self.shots.append((self.end + .2, mid, 0, d * .95, .08, -.03, .6)); self.room = (mid, rows * 3 + 1)

    def lone(self):
        """One stop and what it holds: coins go into it, or land beside it, on their word, or are taken away until none are left."""
        q = self.b["flow"]["nodes"][0]; had, v = self.b["flow"]["alone"]["had"], q["value"]; a = self.assets.get(q.get("asset")); tank = bool(a) and a.get("vessel") == "pool"; self.table(litter=1); s = self.panel_side
        inside = bool(a) and a.get("den") in ("vault", "contract", "mixer"); soon = self.start + (1.4 if inside else .9); told = min(max(self.when(q, 1.2), soon), max(self.end - 2.0, soon)); tex = money.sheet(q["unit"]); known = had is not None; had = had if known else 0 if v else 1; top = max(had, v, self.b["flow"]["alone"]["most"]) or 1; n0, n1 = (math.ceil(30 * k / top) for k in (had, v)); n0, n1 = (n0 + (had > v), n1 + (had < v)) if n0 == n1 and had != v else (n0, n1); r = random.Random(hash_of(self.id))
        px, sx = (0, 0) if tank or inside else (-s * 2.6, s * 3.2) if a else (0, 0); base = -2.3; name = lambda k: f"{self.id}/{k}"; h, w = (7.0, 9.6) if tank else (7.4, 8.0) if inside else (6.7, 6.6); den = None
        if a:
            t = self.put(a, px, .5 if tank else .1, h, z=.5, at=self.start + .06, how="stand" if a.get("medium") != "photo" else "drop", wmax=w); deep = t.h
            if tank: t.steps = None; t.marks = [told + .25 + .32 * k for k in range(4)]
            elif inside: den = Den(a["den"], t, self.k.aspect[t.tex], r)
        def spot(i): k, c = i % 3, i // 3; return (px + (k - 1) * 2.1 + r.uniform(-.3, .3), .3) if tank else (sx + (k - 1) * (1.45 if tex != "note" else 1.75) + r.uniform(-.06, .06), base + c * .17)
        lay = [(*spot(i), r.uniform(-.2, .2), r.uniform(-1, 1)) for i in range(max(n0, n1))]; slots = [den.slot(i) for i in range(len(lay))] if den else []; lit = den.lit if den and den.open else self.start + .06
        def through(t):
            """Coins that go in at the door and lie inside, and come out again the same way."""
            made = []; far = (s * 11.0, 3.4, 3.0)
            for i, home in enumerate(slots):
                in_ = home[:3]; door = (den.door[0] + .3 * lay[i][3], *den.door[1:3]); f = 0; at, k = in_, den.k
                if i >= n0 or i >= n1:
                    late = (i - n0 if i >= n0 else n0 - 1 - i) * .035; u = (t - told - late) / .95; u = u if i >= n0 else 1 - u
                    if u <= 0 or i < n0 and not (known or v): continue
                    if u < .62: e = u / .62; e = e * .5 + smooth(e) * .5; at, k, f = [p + (q - p) * e for p, q in zip(far, door)], 1.15, 1 - e * .6
                    elif u < 1: e = smooth((u - .62) / .38); at, k, f = [p + (q - p) * e for p, q in zip(door, in_)], 1.15 + (den.k - 1.15) * e, .4 * (1 - e)
                if t < lit and i < n0: continue
                look = dict(x=at[0], y=at[1], z=at[2], rz=home[3] + 3 * f * lay[i][3], rx=f * math.sin(i + t * 5), ry=1.1 * f * math.cos(i * 2 + t * 4), order=2 if f else 0); high = 1.22 * k
                made.append(Item(tex, w=high, h=high, fibre=0, gloss=.35, grid=(4, 4), **look) if tex != "note" else Item("note", w=high * .92 * self.k.aspect["note"], h=high * .92, fibre=.2, gloss=.06, grid=(12, 5), wave=(.02 + .08 * f, 1.7, .8, i), **look))
            return made
        def coins(t):
            made = []
            for i, (x, y, rz, odd) in enumerate(lay):
                z = .62 + (i // 3) * .06; f = 0
                if i >= n0:   # it comes
                    u = (t - told - (i - n0) * .035) / .55
                    if u <= 0 or tank and u >= 1: continue
                    u = min(u, 1); f = 1 - u * u; y += 5.5 * f; z += 3 * f; x += odd * f
                elif i >= n1 and (known or tank or v):   # it goes, the top ones first
                    u = (t - told - (n0 - 1 - i) * .035) / .8
                    if u >= 1 or tank and u <= 0: continue
                    u = max(u, 0); f = smooth(u); x += s * 12 * f; y += 2.4 * math.sin(math.pi * u * .6); z += 2.5 * f
                elif i >= n1 or tank: continue
                d = 1.42; turn = dict(rz=rz + 3 * f * odd, rx=1.0 * f * math.sin(i + t * 5), ry=1.1 * f * math.cos(i * 2 + t * 4)); order = 2 if f else 0
                made.append(Item(tex, w=d, h=d, x=x, y=y, z=z, fibre=0, gloss=.35, grid=(4, 4), order=order, **turn) if tex != "note" else Item("note", w=1.15 * self.k.aspect["note"], h=1.15, x=x, y=y, z=z, fibre=.2, gloss=.06, grid=(12, 5), wave=(.02 + .08 * f, 1.7, .8, i), order=order, **turn))
            return made
        self.extra.append(through if den else coins); self.sounds += [(told + .035 * i + .4, "flick", .4) for i in range(0, abs(n1 - n0), 3)]; low = -3.5
        def sheet(k, at, x, y, h, how="slap", z=1.0): t = Thing(name(k), at, x=x, y=y, z=z, h=min(h, 5.6 / self.k.aspect[name(k)]), how=how, rz=r.uniform(-.04, .04), fibre=.5); self.things.append(t); return t
        x = px + (2.2 if tank else 3.2) if tank or inside else sx; was = self.b["flow"]["alone"]["was"]; nx = px + (-3.0 if tank or inside else 0)
        if q.get("name") and nx == x:   # nothing stands beside the money, so its name lies to the left of what it comes to, both under the pile
            wide = lambda k, h: min(h * self.k.aspect[name(k)], 5.6) if name(k) in self.k.aspect else 0
            one, two = wide("name", .85), max(wide("sum", 1.25) + (.5 if was and n0 != n1 else 0), wide("was", 1.15)); nx, x = x - (two + .3) / 2, x + (one + .3) / 2
        if q.get("name"): sheet("name", self.start + .5, nx, low - .1, .85)
        if was and n0 != n1:
            g = sheet("was", 0, x, low, 1.15, "there"); m = Thing("strike", told + .5, x=x, y=low, z=1.15, h=g.h * self.k.aspect[g.tex] * .95 / self.k.aspect["strike"], how="there", ink=True, order=4); m.stroke = (told + .5, .3); self.things.append(m); self.sounds.append((told + .5, "marker", .6))
        if q.get("display"): sheet("sum", told + (1.3 if was and n0 != n1 else .7), x + (.5 if was and n0 != n1 else 0), low + (.75 if was and n0 != n1 else 0), 1.25, z=1.3)
        near = (px * .5 + sx * .5) if a else 0; self.cam(self.start, px * .3 + sx * .1, -.2, 14.6, .26, -s * .10, .5); self.cam(told - .2, near + sx * .06, -.3, 14.2, .22, s * .06, .6); self.settle(near, -.3, 14.8, .15, 0, .6, after=1.6); self.room = (0, 3.8)

    def piles(self, nodes, told, edges, base, at):
        """What each one holds is a pile of notes, all to one scale. Paying takes notes off one pile and lays them on another; none appear or vanish."""
        whole = self.b["flow"].get("board") or self.b["flow"]; seen = lambda i: max(at[money.node(i)], self.start + .1) if i in whole.get("fresh", ()) else at[money.node(i)]
        first = whole["held"]; kinds = self.b["flow"]["units"]; scale = {u: v / 26 for u, v in self.b["flow"]["most"].items()}; h = 1.12; w = h * self.k.aspect["note"]; r = random.Random(hash_of(self.id)); piles = {}; every = []
        beside = {i: [k for k in first if money.node(k) == money.node(i)].index(i) * -1.55 for i in first}
        def rest_at(i, c): den = self.dens.get(money.node(i)); return den.slot(c, bool(beside[i])) if den else lie(i, c)
        size = lambda i: self.dens[money.node(i)].k if money.node(i) in self.dens else 1.0
        def lie(i, c): i, off = money.node(i), beside[i]; return base[i][0] + off + r.uniform(-.07, .07), base[i][1] + c * .082, .62 + c * .036, r.uniform(-.06, .06)
        def there(i):
            """All of what a stop already holds is there the moment it can be seen: as a vault's door opens, or with the stop itself."""
            den = self.dens.get(money.node(i)); return den.lit if den and den.open else seen(i) + .06
        for i, v in first.items():
            piles[i] = []
            if money.node(i) not in at or i in whole.get("unseen", ()): continue  # not on the board yet
            n = v / scale[kinds[i]]; parts = [1.0] * int(n + .02) + ([n % 1] if .02 < n % 1 < .98 else []); parts = parts or [.12] * (v > 0)
            for c, k in enumerate(parts): q = Note(rest_at(i, c), there(i), 0, max(k, .12) if len(parts) == 1 else k); q.k = size(i); q.tex = money.sheet(kinds[i]); piles[i].append(q); every.append(q)
        for n, ((_, t0), e) in enumerate(zip(told, edges)):
            a, b = e["pays"], e["gets"]; due = e["value"] / scale[e["unit"]]; dt = min(.09, 1.0 / max(due, 1)); c = 0; last = not any(o["pays"] == a for o in edges[n + 1:]) and sum(o["value"] for o in edges if o["pays"] == a) >= .99 * (self.b["flow"].get("board") or self.b["flow"])["full"][a]
            while piles[a] and (last or due > .1 or c == 0):
                t = t0 + .25 + c * dt; q = piles[a].pop()
                if not last and q.part > due + .1:  # a note is torn to pay the exact amount, and the rest stays
                    k = min(max(due, .12), q.part); (home, grown) = q.where(piles_at=t); rest = Note(home, t, q.left, q.part - k, True); torn = Note(home, t, q.left + q.part - k, k, True); rest.k = torn.k = grown; rest.tex = torn.tex = q.tex; q.gone = t; every += [rest, torn]; q = torn
                    if rest.part > .01: piles[a].append(rest)
                due -= q.part; go, come = self.dens.get(money.node(a)), self.dens.get(money.node(b)); t1 = t   # out at one door, across, and in at the other
                if go: q.legs.append((t1, (go.door[0] + r.uniform(-.3, .3), *go.door[1:]), .38, 1.0, 0)); t1 += .32
                if come: q.legs.append((t1, (come.door[0] + r.uniform(-.3, .3), *come.door[1:]), .85, 1.0, 1)); t1 += .80
                q.legs.append((t1, rest_at(b, len(piles[b])), .45 if come else .85, size(b), 0 if come else 1)); piles[b].append(q)
                if c % 2 == 0: self.sounds.append((t + .75, "flick", .4))
                c += 1
        signs = {}; opens = whole.get("open", {})   # what a second kind of money comes to is written over its own pile, and again when some of it goes
        for i, (tex, *_) in opens.items():
            if money.node(i) in at: tall = first[i] / scale[kinds[i]]; x, y, z, _ = lie(i, tall); signs[i] = (Thing(tex, seen(i) + .8, x=x - .2, y=y + 1.05, z=z + .5, h=min(.8, 3.4 / self.k.aspect[tex]), how="slap", fibre=.5), tall); self.things.append(signs[i][0])
        for (_, t0), e in zip(told, edges):
            for i, tex in ((e["gets"], (e.get("said") or [None])[0]), (e["pays"], (e.get("rest") or [None])[0])):
                if "|" not in i: continue
                old = signs.get(i); t = t0 + 1.5
                if old: old[0].gone = t0 + .3 if i == e["pays"] else t + .3
                tall = (old[1] if old else first.get(i, 0) / scale[kinds[i]]) + e["value"] / scale[kinds[i]] * (1 if i == e["gets"] else -1); x, y, z, _ = lie(i, tall); m = Thing(tex or "", t, x=x - .2, y=y + 1.05, z=z + .5, h=min(.8, 3.4 / self.k.aspect[tex]) if tex else 0, how="slap" if t0 > self.start else "there", rz=r.uniform(-.05, .05), fibre=.5); signs[i] = (m, tall)
                if tex: self.things.append(m)
        def draw(t):
            made = []
            for c, q in enumerate(every):
                if not q.born <= t < q.gone: continue
                u = 1 if q.torn else clamp((t - q.born) / .25); (x, y, z, rz), part = q.home, q.part; big = q.k; struck = q.tex != "note"; x += 0 if struck else (q.left + part / 2 - .5) * w * big; z += 0 if big < 1 else (1 - u * u) * 2.5; f = 0
                for t0, goal, long, k, high in q.legs:
                    if t < t0: break
                    u = clamp((t - t0) / long); v = smooth(u) * .5 + u * .5; f = math.sin(math.pi * u) * high; big += (k - big) * v; was = (x, y, z, rz); x, y, z, rz = (a + (b - a) * v for a, b in zip(was, goal)); z += 2.0 * f; y += .5 * f; rz += .35 * f * math.sin(c)
                if struck: d = 1.22 * big * math.sqrt(part); made.append(Item(q.tex, w=d, h=d, x=x, y=y, z=z, rz=rz * 2 + c * .9 * (f > 0) * f, rx=.9 * f * math.sin(c + u * 5), ry=1.2 * f * math.cos(c * 2 + u * 4), fibre=0, gloss=.35, grid=(4, 4), order=2 if f else 0)); continue   # change from a coin is a smaller coin
                made.append(Item("note", w=w * part * big, h=h * big, uv=(q.left, 0, part, 1), x=x, y=y, z=z, rz=rz, rx=.35 * f, ry=.3 * f * math.cos(c), fibre=.2, gloss=.06, grid=(12, 5), wave=(.012 + .09 * f, 1.7, .8, c * 1.3 + t * 8 * f), order=2 if f else 0))
            return made
        self.extra.append(draw)

    def route(self):
        g = self.b["route"]; m = self.k.atlas[self.id]; H = 13.0; W = H * self.k.aspect[f"{self.id}/map"]; spot = [((x - .5) * W, (.5 - y) * H) for x, y in m]
        self.things.append(Thing("wood", 0, z=-.02, h=24 * (1.8 if fit.tall(self) else 1), how="there", fibre=0, gloss=.12)); self.things.append(Thing(f"{self.id}/map", self.start, z=.12, h=H, how="there", fibre=.95, grid=(70, 40), wave=(.05, .9, 1.2, .6), curl=((W / 2 - 1.5, -H / 2 + 1.5, .7, -.7, .6, 2.2),)))
        stops = g["stops"]; when = [self.when(s, .5 + i * 1.6) for i, s in enumerate(stops)]; said = list(when); when[0] = min(when[0], self.start + .1); car = self.assets.get(g.get("carrier"))
        for i, (s, p, t) in enumerate(zip(stops, spot, when)):
            self.pin(*p, t, z=.3); r = 1 if i == 0 or p[0] < spot[i - 1][0] else -1; up = 1 if i % 2 == 0 else -1
            self.things.append(Thing(f"{self.id}/place{i}", t + .2, x=p[0] - math.copysign(.9, p[0]), y=p[1] - up * 1.05, z=.55, h=.92, how="slap", rz=self.r.uniform(-.06, .06), fibre=.5))
        for i in range(1, len(stops)):
            a, b = np.array(spot[i - 1]), np.array(spot[i]); t1 = max(when[i], said[i - 1] + .7); t0 = max(said[i - 1] + .25, t1 - 2.4); far = np.hypot(*(b - a)); up = min(1.6, .3 + far * .16)
            path = lambda v, a=a, b=b, up=up, far=far: np.array([*(a + (b - a) * v), .5 + up * math.sin(math.pi * v)]) + np.array([0, far * .10 * math.sin(math.pi * v), 0])
            def fly(t, t0=t0, t1=t1, path=path, a=a, b=b, far=far):
                u = clamp((t - t0) / (t1 - t0)); 
                if t < t0: return []
                v = smooth(u) * .75 + u * .25; made = [Item("thread", mesh=tube(np.array([path(q) for q in np.linspace(0, max(v, .01), 50)]) - [0, 0, .12], .035), fibre=0, order=3)]
                fade = 1 - out((t - t1) / .35)
                if car and fade > .02:
                    p, q = path(v), path(min(v + .02, 1.0)); d = q - p if v < .98 else path(1) - path(.98); left = b[0] < a[0]; ang = math.atan2(d[1], d[0]) + (math.pi if left else 0); h = min(max(far * .15, 1.0), 1.7) * fade; tex = self.tex(car)
                    made.append(Item(tex, h=h, w=h * self.k.aspect[tex] * (-1 if left else 1), x=p[0], y=p[1] + .1, z=p[2] + .5, rz=ang + .03 * math.sin(t * 4), rx=.1 * math.sin(t * 3), fibre=0, gloss=.2, order=4))
                return made
            self.extra.append(fly); self.sounds += [(t0, "whoosh", .8), (t0, "string", .5)]
        cx, cy = max(((sx * 5.7, sy * 2.3) for sx in (-1, 1) for sy in (-1, 1)), key=lambda c: min(np.hypot((c[0] - q[0]) * .7, c[1] - q[1]) for q in spot)); pics = [q for q in self.assets.values() if q.get("kind") == "print" and self.tex(q) in self.k.aspect and self.k.aspect[self.tex(q)] != self.k.aspect[f"{self.id}/map"] and q["id"] != g.get("carrier")]
        for q in pics[:1]: self.put(q, cx, cy, 3.3, z=.5, wmax=4.4, rz=math.copysign(.07, -cx))
        p = np.array(spot); mid = (p.min(0) + p.max(0)) / 2; lim = lambda v, d: (float(np.clip(v[0], -5.6, 5.6)), float(np.clip(v[1], -2.4, 2.4)))
        self.cam(self.start, *lim(p[0] * .8, 0), 9.6, .34, -.10, .3)
        for i in range(1, len(p)): self.cam(when[i] + .1, *lim((p[i] * .74 + p[i - 1] * .26), 0), 10.6, .26, .08, .5, hold=False)
        self.settle(*lim(mid, 0), 15.6, .15, 0, .4, after=1.6); self.room = (0, 3.8)

    def cluster(self):
        """Every counted case put down where it happened, far ones first, so the crowding shows itself."""
        p = self.b["points"]; H = 13.0; W = H * self.k.aspect[f"{self.id}/map"]; near, *spot = [((x - .5) * W, (.5 - y) * H) for x, y in self.k.atlas[self.id]]; seen = bool(p.get("same_as")); r = random.Random(7)
        self.things.append(Thing("wood", 0, z=-.02, h=24 * (1.8 if fit.tall(self) else 1), how="there", fibre=0, gloss=.12)); self.things.append(Thing(f"{self.id}/map", self.start, z=.12, h=H, how="there", fibre=.95, grid=(70, 40), wave=(.03, .9, 1.2, .6)))
        lay = []
        for (x, y), d in zip(spot, p["places"]):
            for c in range(int(d[2]) if len(d) > 2 else 1): q = .098 * math.sqrt(c); lay.append((x + q * math.cos(c * 2.4), y + q * math.sin(c * 2.4)))
        lay = np.array([q for q in lay if abs(q[0]) < W / 2 and abs(q[1]) < H / 2]); far = np.hypot(*(lay - near).T); order = np.argsort(-far + np.array([r.uniform(-1, 1) for _ in far]) * 2.2); lay = lay[order]
        t0 = self.start - 9 if seen else min(self.when(p, .4), self.end - 3); told = self.when(p["near"], 2.5); t1 = max(told + .5, t0 + 2.2); at = t0 + (t1 - t0) * (np.arange(len(lay)) / len(lay)) ** .8; body, nrm, uv = self.k.bead
        def rain(t):
            on = at < t
            if not on.any(): return []
            f = np.clip((t - at[on]) / .34, 0, 1); where = np.column_stack([lay[on], .2 + (1 - f * f) * 5]); m = len(where)
            return [Item("bead", mesh=((body[None] + where[:, None]).reshape(-1, 3), np.tile(nrm, (m, 1)), np.tile(uv, (m, 1))), fibre=0, gloss=.5, order=2)]
        self.extra.append(rain)
        if not seen: self.sounds += [(float(q) + .32, "tap", .22 + .2 * r.random()) for q in at[::9]]
        s = -1 if near[0] > 0 else 1; pin_at = self.start - 1 if seen else told; self.pin(*near, pin_at, z=.3); a = [q for q in self.assets.values() if self.tex(q) in self.k.aspect]
        if self.b["points"]["near"].get("place"): self.things.append(Thing(f"{self.id}/place0", pin_at + .25, x=near[0] - s * 1.5, y=near[1] + 1.15, z=.6, h=.95, how="slap", rz=.04, fibre=.5))
        for q in a[:1]:
            t = self.put(q, s * 5.5, -.5, 6.0, z=.7, at=max(self.when(q, 2.6), self.start + .06), wmax=4.6); top = (s * 5.5 - s * .3, 1.9); self.pin(*top, t.at + .5, z=1.0); self.string(top, near, t.at + .6, t.at + 1.3, z=.9, sag=.2)
        x, y = near
        if seen: self.cam(self.start, x, y, 7.2, .42, -s * .22, .3); self.cam(self.start + (self.end - self.start) * .55, x * .8 + s * 1.2, y * .7, 11.5, .30, 0, .4, hold=False); self.shots.append((self.end + .3, s * .9, 0, 15.2, .16, s * .06, .4))
        else:
            self.cam(self.start, -s * 1.5, .4, 13.0, .34, -s * .10, .3); self.cam(told + .1, x * .9, y * .9, 8.6, .36, s * .10, .3, hold=False); self.cam(told + 1.8, x + s * 1.7, y, 10.4, .30, 0, .4, hold=False); self.shots.append((max(self.end, told + 3) + .2, s * .8, 0, 14.6, .16, -s * .08, .4))
        self.room = (0, 3.8)

    def trend(self): chart.draw(self)

    def figure(self): figure.draw(self)

    def share(self): tally.share(self)

    def rank(self): tally.rank(self)

    def ratio(self): tally.ratio(self)

    def ledger(self): tally.ledger(self)

    def balance(self): tally.balance(self)

    def tower(self): tally.tower(self)

    def gauge(self): tally.gauge(self)

    def measure(self): tally.measure(self)

    def counter(self): counters.counter(self)

    def flaps(self): counters.flaps(self)

    def jar(self): counters.jar(self)

    def strokes(self): counters.strokes(self)

    def abacus(self): counters.abacus(self)

    def tank(self): counters.tank(self)

    def dominoes(self): counters.dominoes(self)

    def receipt(self): counters.receipt(self)

    def people(self): counters.people(self)

    def case(self): cases.draw(self)

    def scale(self):
        """Two amounts as two piles. The eye does the arithmetic."""
        self.table(panel=False, litter=2); q = self.b["scale"]["items"][:2]; top = max(i["value"] for i in q); cap = 40
        self.things.append(Thing(f"panel:{self.panels[0]}:1", 0, x=5.4, z=.06, h=12.4, how="there", fibre=.85, rz=.02))
        for i, it in enumerate(q):
            x = -4.2 if i == 0 else 2.9; a = self.assets.get(it.get("asset_id")); said = self.when(it, .3 + 2 * i); t = min(said, max(self.when(a, 9) + .35, self.start + .8) if a else said, self.end - 2.5) if i else min(said, self.start + (1.0 if a and a.get("role") != "unit" else .1)); share = cap * it["value"] / top if top else 0; count = max(round(share), 1 if share > 0 else 0); unit = a if a and a.get("role") == "unit" else None; part = 1 if unit else min(1, max(share, .06))
            if a and not unit: self.put(a, x + (-2.3 if i == 0 else -2.0), -1.0, 5.6, z=.5, at=max(t - .7, self.start + .06) if i else self.start + .06, wmax=5.0, how="stand" if a.get("medium") != "photo" else "drop")
            tex = self.tex(unit) if unit else "note"; h = 1.5; w = h * self.k.aspect[tex]; r = random.Random(hash_of(self.id) + i); sx = x + (1.6 if a and not unit else 0)
            lay = [(sx + r.uniform(-.16, .16), -3.5 + c * 4.2 / cap, .3 + c * .036, r.uniform(-.07, .07)) for c in range(count)]; dt = min(.12, 1.5 / max(count, 1))
            def pile(t_, lay=lay, t=t, tex=tex, w=w * part, h=h, dt=dt, part=part):
                made = []
                for c, (px, py, pz, rz) in enumerate(lay):
                    s = t_ - t - c * dt
                    if s < 0: break
                    f = 1 - clamp(s / .26) ** 2; made.append(Item(tex, w=w, h=h, x=px + f * 1.2, y=py + f * 1.5, z=pz + f * 4, rz=rz + f * .7, rx=f * .8, fibre=.2, gloss=.06, grid=(12, 5), uv=(0, 0, part, 1), wave=(.015 + .1 * f, 1.7, .8, c * 1.3)))
                return made
            self.extra.append(pile); self.sounds += [(t + c * dt + .2, "flick", .45) for c in range(0, count, 3)]
            if it.get("display"): self.things.append(Thing(f"{self.id}/value{i}", max(t + count * dt + .1, min(said, self.end - 1.2)), x=sx + .1, y=-3.5 + count * 4.2 / cap + 1.35, z=.6 + count * .036, h=1.5, how="slap", rz=r.uniform(-.05, .05), fibre=.5))
        t1 = t; low = self.assets.get(q[0].get("asset_id"), {}).get("role") == "unit" and q[0]["value"] < top / 4; self.cam(self.start, *((-3.9, -2.9, 6.8) if low else (-3.0, -.9, 11.2)), .30, -.10, .6); self.cam(t1, 1.6, -.4, 12.6, .28, .06, .8); self.settle(.2, 0, 15.2, .18, .04, .9, after=1.5); self.room = (0, 3.9)

    def multiply(self):
        """One thing, then so many that they bury the table."""
        self.table(panel=True); a = list(self.assets.values()); tex = [self.tex(q) for q in a[:3]]; t0 = self.start + .25; m = self.b.get("multiply") or {}; r = random.Random(hash_of(self.id)); n = 170; span = min(max(self.end - t0 - 1.6, 1.4), 3.4); lay = []
        for c in range(n):
            ring = c / n; ang = c * 2.39996; wx, wy = (.62, 1.05) if fit.tall(self) else (.82, .82) if fit.narrow(self) else (1.0, .62); rad = 10.2 * math.sqrt(ring) if c else 0
            px, py = rad * math.cos(ang) * wx + r.uniform(-.5, .5) * (c > 0), rad * math.sin(ang) * wy + r.uniform(-.4, .4) * (c > 0); lay.append((px, py, .3 + .016 * c + r.uniform(0, .1), r.uniform(0, 6.28) if c else .06, t0 + (-2 if c == 0 else .35 + span * (c / n) ** .62), tex[r.randrange(len(tex))] if c else tex[0], r.uniform(.8, 1.1)))
        def rain(t):
            made = []
            for c, (px, py, pz, rz, at, tx, k) in enumerate(lay):
                s = t - at
                if s < 0: continue
                f = 1 - clamp(s / .5) ** 1.8; h = 2.7 * k; made.append(Item(tx, h=h, w=h * self.k.aspect[tx], x=px, y=py + f * 1.4, z=pz + f * 8, rz=rz + f * 2.2, rx=f * 1.3 + .05 * math.sin(c), ry=f * math.sin(c) + .06 * math.cos(c * 3), fibre=0, gloss=.35))
            return made
        self.extra.append(rain); self.sounds += [(at + .45, "clack", .35 + .3 * (c == 0)) for c, (*_, at, _, _) in enumerate(lay) if c and c % 6 == 0]
        self.cam(self.start, 0, 0, 7.4, .30, -.1, .4); self.cam(t0 + .8, 0, 0, 8.4, .30, 0, .5); self.cam(t0 + .8 + span * .8, 0, 0, 14.6, .22, .10, 3.6); self.cam(self.end + .3, 0, 0, 15.6, .12, .03, 4.0); self.room = (0, 0);

    # --- filming
    def items(self, t, without=None):
        made = []
        for q in self.things:
            if q is without: continue
            born = getattr(q, "born", None)
            if born is not None and t < born: continue
            i = q.item(t, self.k); on = getattr(q, "on", None)
            if not i or on and (on is without or on.gone and t >= on.gone or on.born_by_act and not q.tex.startswith("caption/") or on.broken and t >= on.broken): continue
            if on and on.acts:   # tape goes where its paper goes
                p, dx, dy = on.item(t, self.k), q.x - on.x, q.y - on.y; a = p.rz - on.rz; k = p.h / on.h; i.x, i.y, i.z, i.rz = p.x + k * (dx * math.cos(a) - dy * math.sin(a)), p.y + k * (dx * math.sin(a) + dy * math.cos(a)), p.z + .06, i.rz + a; i.w *= k; i.h *= k
            if on and q.tex.startswith("caption/"):   # clear of the crest when its paper ripples
                wave = on.item(t, self.k).wave
                if wave: i.z += 2 * abs(wave[0])
            if getattr(q, "stroke", None): i.wipe = clamp((t - q.stroke[0]) / q.stroke[1]); i.wipe_dir = (1, 0)
            if self.b["shot"] == "multiply" and "/head" in q.tex: i.z += 3.6
            if q.broken and t >= q.broken: made += q.torn(i, t); continue
            made.append(i); off = q.piece(t, self.k)
            if off: made.append(off)
        for f in self.extra: made += f(t)
        return made

    def framing(self, t):
        """Where the camera is, drawn back or let down where its own path would lose sight of the story."""
        p = self.base(t); strip = getattr(self, "strip", None); return riddle.lower(p, strip(t)) if strip else p

    def base(self, t):
        p = self.held(t); low = getattr(self, "low", None); return p + low(t) if low else p

    def held(self, t):
        """Where the camera is, drawn back to the story's own things wherever it would show bare paper or cut one off as it moves."""
        p = self.course(t); hold = getattr(self, "hold", None)
        if hold is None: return p
        u, home = hold(t); return p * (1 - u) + home * u

    def course(self, t):
        c = sorted(self.shots)
        if t <= c[0][0]: p = np.array(c[0][1:])
        elif t >= c[-1][0]: p = np.array(c[-1][1:])
        else:
            i = next(i for i in range(len(c) - 1) if c[i + 1][0] >= t); a, b = c[i], c[i + 1]; u = (t - a[0]) / max(b[0] - a[0], .01); u = smooth(u) * .72 + u * .28; p = np.array(a[1:]) * (1 - u) + np.array(b[1:]) * u
        return p

    def view(self, t):
        return self.lens(self.framing(t), t)

    def lens(self, p, t):
        x, y, d, tilt, pan, fz = p; sway = self.set["camera"]; x += sway * (.05 * math.sin(t * .7) + .03 * math.sin(t * 1.9)); y += sway * .04 * math.sin(t * .83 + 1)
        for at, k in self.jolts:
            if 0 < t - at < .5: e = math.exp(-(t - at) * 11) * k * .055 * sway; y -= e * math.cos((t - at) * 50); d -= e * 1.5
        d *= self.stand; wide = min(self.stand, fit.DEEP); d /= wide
        lift = getattr(self, "lift", 0.0); eye = (x + math.sin(pan) * d, y - math.sin(tilt) * d, math.cos(tilt) * math.cos(pan) * d + lift); v = View(eye=eye, target=(x, y, lift), focus=fz, aperture=self.aperture, pool=(x - 1.5, y + 1.0, 11 * d * wide / 15, 8.5 * d * wide / 15), fov=33.0 if wide == 1 else 2 * math.degrees(math.atan(math.tan(math.radians(16.5)) * wide)), aspect=fit.shape(self), roll=.006 * sway * math.sin(t * .5))
        light = settings.LIGHTS[self.set["light"]]; close = light.get("close", 1); v.pool = (*v.pool[:2], v.pool[2] * close, v.pool[3] * close)
        for key in light.keys() - {"close"}: setattr(v, key, light[key])
        if lift: v.reach = 17.0; v.softness *= .5
        if getattr(self, "front", False): v.sun = (v.sun[0], -.55 * abs(v.sun[1]) - .12, v.sun[2])   # things that stand up face the camera, so the light comes over its shoulder
        v.exposure *= 1 + 1.1 * weather.flash(getattr(self, "flashes", ()), t); v.grade = tuple(np.array(v.grade) * self.warm * weather.tint(self, t)); return v


def scenes(plan, clocks, kit):
    """Every beat in order, each knowing what was on the table before it."""
    made = []
    for b, c in zip(plan["beats"], clocks): made.append(Scene(b, c, kit, hash_of(b["id"] + b["narration"]), made[:], plan))
    return made
