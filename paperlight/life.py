"""Ordinary life on the paper stage: people, animals and things that come and go, meet, work, sleep, give, open, break and mend; the roads they take, the hills they climb, what they think of, and what time does to a place."""
import math
import types

import numpy as np

import cutouts
import fit
import puppets
import scenery
import stage
import stock
import weather
from acts import clamp, ease
from case_ideas import plain, sharpen
from case_kit import Desk, after, block, common, drop, hash_of, held, landing, pop, spaced, swing, upright
from case_money import label
from cutouts import BEASTS, BUILD, FINS, LOFTY, RIDES, SEATS, SMALL, THINGS, WINGS, size_of
from lens import Item
from stage import AS, INHAND, LIVING, MARK, MOODS, Player
from tally import texture

READ = 1.6
LIFT = 1.45   # the camera is set at the height of those it films
SETTLED = ("sleep", "sit", "read", "write", "work", "wait", "lie", "kneel", "pray", "dig", "ground", "stand", "play", "ride")
WITH = {"read": "book", "phone": "phone", "eat": "bread"}
FLOORED = ("ball", "suitcase", "bag", "shoes", "guitar", "umbrella", "net", "kite", "sword", "broom", "shovel", "axe", "basket", "bucket", "drum")   # stands on the floor however small
FAR = ("window", "mountain")   # always at the back, whatever its size


def rear(look): return look in THINGS and look not in ("door", "ladder", *RIDES) and (size_of(look)[1] >= 3.6 or look in FAR) or look in LOFTY and look not in SMALL and look != "plane"


def half(b): return 2.7 if fit.upright(b) else 4.0 if b.get("shape", 1.78) < 1.6 else 5.7


class Troupe:
    """Everyone and everything on the stage, set in their places, and then told what to do."""
    def __init__(self, s, rows, things=(), order=(), half=5.7):
        self.s, self.half = s, half; self.all, self.sounds, self.marks, self.says, self.shots = [], [], [], [], []; lot = [*rows, *things]; first = {}
        for i, k in enumerate(order): first.setdefault(k, i)
        folk = any(a["look"] in BUILD for a in lot)
        for i, a in enumerate(lot):
            small = folk and a["look"] in SMALL and a["look"] in stage.INHAND; table = small and a["look"] not in FLOORED and not any(q.get("do") == "drop" and str(q.get("who")).lower() == str(a.get("name") or a["look"]).lower() for q in ((getattr(s, "b", None) or {}).get("play") or {}).get("acts", ())) and (getattr(s, "b", None) or {}).get("ground") not in weather.OUTSIDE; p = Player(s, f"p{i}", a, k=stage.INHAND[a["look"]] * (1.7 if table else 1.5) / size_of(a["look"])[1] if small else 1.0)
            if table: p.high = p.table = 1.12; p.r = max(p.r, .72)
            if i < len(rows) and a.get("label"): p.card = 1.1
            p.name = (a.get("name") or a["look"]).lower(); p.row = i; self.all.append(p)
        rank = lambda p: first.get(p.name, 50 + p.row); front = sorted((p for p in self.all if not rear(p.look) and not (p.look in LOFTY and p.look != "plane")), key=rank); back = sorted((p for p in self.all if p not in front), key=rank)
        wide = sum(2 * (max(p.r, .80) if p.person else p.r) + .34 for p in front); self.half = half = max(min(half, wide * .62), half * .5)
        for p, x in zip(front, stage.place([max(p.r, .80) if p.person else p.r for p in front], half)): p.home = (x, .30 if not p.alive else 0.0)
        for p, x in zip(back, stage.place([p.r * .8 for p in back], half * 1.05)): p.home = (x if len(back) > 1 else (1 if hash_of(s.id) % 2 else -1) * half * .42, 2.1 + .25 * (p.row % 2))
        for p in front:
            if p.alive: others = [q for q in front if q is not p]; p.faces = [(-99, 1 if not others and p.home[0] <= 0 or others and sum(q.home[0] for q in others) / len(others) > p.home[0] else -1)]
        for p in front:
            if p.look == "bridge": p.home = (p.home[0], -.07)   # its near wall hides the feet of whoever is on it
        self.edge = max([half, *(abs(p.home[0]) + p.r for p in front)]) + 1.0

    def find(self, name): name = str(name or "").lower(); return next((p for p in self.all if p.name == name), None) or next((p for p in self.all if p.look == name), None)
    def off(self, side, p): return (side * (self.edge + p.r), p.home[1] if p.home[1] < 1 else .3)

    def crossed(self, p, to):
        """Whether anyone stands in the way, so that the way must bend round in front of them."""
        a, b = sorted((p.spot()[0], to[0])); return any(q is not p and q.look != "bridge" and q.high == 0 and q.spot()[1] < 1.2 and a + .1 < q.spot()[0] < b - .1 for q in self.all)

    def beside(self, p, q, close=False):
        """Where to stand next to somebody or something: near enough to touch, never inside it."""
        x, y = q.spot(); side = -1 if p.spot()[0] <= x else 1; gap = .30 * (p.H + q.H) / 2 * (.62 if close else 1.15) if p.person and q.person else q.r * (.82 if q.alive else .95) + p.r * .85 + ((q.on.r - abs(q.on.home[0] - x) * (1 if (x > q.on.home[0]) == (side > 0) else -1) if q.poses[-1][1] in ("sleep", "lie") else .95) if q.on else 0); free = lambda u, v: not any(o not in (p, q, q.on) and o.high == 0 and abs(o.spot()[0] - u) < (o.r + p.r) * .8 and abs(o.spot()[1] - v) < .5 for o in self.all)
        for v in (0.0 if y > -.4 else y,):
            for d in (side, -side):
                if free(x + d * gap, v): return x + d * gap, v
        return x + side * gap, -1.05

    def elsewhere(self, p):
        """Somewhere to walk to when nobody says where: a way off, where there is room."""
        x = p.spot()[0]; wide = max(self.half, p.r + 1.2); hit = lambda u: sum(max(o.r + p.r + .15 - abs(o.spot()[0] - u), 0) for o in self.all if o is not p and o.high == 0 and not rear(o.look)); u = min(np.linspace(-wide, wide, 25), key=lambda u: 1.5 * hit(u) + .35 * abs(abs(u - x) - 2.6)); return float(u), -1.05 if hit(u) > .1 else 0.0

    def reach(self, t, p, q, fast=0.0, close=False, gap=0.0):
        """Go up to it, and turn to it."""
        to = self.beside(p, q, close); to = (to[0] + (gap if to[0] > q.spot()[0] else -gap), *to[1:])
        if q.home[1] > 1: to = (q.spot()[0] + (-1 if p.spot()[0] <= q.spot()[0] else 1) * min(q.r * .5, 1.0), 0.0)
        if close: to = (to[0], to[1] - .22)   # a cheek lies beside the other, not through it
        if math.hypot(to[0] - p.spot()[0], to[1] - p.spot()[1]) > .25: t = self.go(t, p, to, fast)
        p.turn(t - .1, 1 if q.spot()[0] >= p.spot()[0] else -1); return t

    def go(self, t, p, to, fast=0.0, pace=None):
        span = next((q for q in self.all if q.look == "bridge" and p is not q and not p.table and p.look not in LOFTY and min(p.spot()[0], to[0]) < q.home[0] - q.r * .8 and max(p.spot()[0], to[0]) > q.home[0] + q.r * .8), None)
        far = abs(to[0] - p.spot()[0]); end = p.go(t, to, fast, pace, -1.0 * min(far / 2, 1) if self.crossed(p, to) and p.spot()[1] > -.6 and p.home[1] < 1 else 0)
        if span: p.over.append((t, end, span))   # the way over a bridge is over it
        if p.person or p.look in BEASTS:
            step = p.H / 3 * (.55 - .22 * fast) / (1 + .3 * fast); self.sounds += [(t + .2 + k * step, "tap", .16 + .10 * fast) for k in range(int((end - t) / step))]
        elif p.look in RIDES: self.sounds.append((t, "slide", .5))
        return end

    def act(self, a, t, opening=False):
        """One thing happens. Returns who is in it, when it is under way, and when it is done."""
        p, q, do = self.find(a["who"]), self.find(a.get("to")), a["do"]; t = max(t, p.free + .1 if p.free > 0 else t); with_ = a.get("with") or (WITH.get(do) if not p.holds[-1][1] else None); mood = a.get("mood") or MOODS.get(do) or ("calm" if p.moods[-1][1] in ("shut", "wonder") else p.moods[-1][1]); face = lambda o, t: o.turn(t, 1 if p.spot()[0] >= o.spot()[0] else -1); t0 = t; side = -1 if p.home[0] <= 0 else 1
        if do in ("cry", "cheer", "hug", "wave", "sleep", "dance", "laugh", "fall") and p.holds[-1][1] not in (None, "letter", "photo", "flower"): p.hold(t, None)
        if do == "take" and not q and with_ in INHAND: p.hold(t + .3, with_)
        if with_ in INHAND and do not in ("give", "take") and not (do in ("cry", "cheer", "wave", "dance", "laugh", "hug") and with_ not in ("letter", "photo", "flower")): p.hold(-9 if opening and do in SETTLED else t, with_)
        if p.person: p.mood(-9 if opening and do in SETTLED else t, mood)
        say = lambda at, what, gain=.6: self.sounds.append((at, what, gain))
        if do in ("enter", "walk", "run", "drive", "swim", "follow", "fly"):
            fast = stage.GOES.get(do, 0) if p.alive else .4
            if p.look in WINGS and do in ("fly", "enter", "leave"): p.does.append((t, "fly"))
            if q and q.look == "bridge": side = 1 if p.spot()[0] <= q.home[0] else -1; t = self.go(t, p, (q.home[0] + side * (q.r + p.r * .8 + .3), 0.0), fast)
            elif q: t = self.reach(t, p, q, fast)
            elif do == "enter" or not p.legs and abs(p.spot()[0]) > self.half + 1: t = self.go(t, p, p.home, fast)
            elif do == "fly" or not p.alive: t = self.go(t, p, self.off(1 if p.faces[-1][1] > 0 else -1, p), fast, None if p.alive else 3.4)
            else: to = self.elsewhere(p); t = self.go(t, p, to, fast)
            if p.look in WINGS and do in ("fly", "enter") and (q or do == "enter"): p.does.append((t - .5, "land"))
        elif do == "leave":
            if p.look in WINGS: p.does.append((t, "fly"))
            t = self.go(t, p, self.off(side if abs(p.spot()[0]) > .8 else p.faces[-1][1], p), .25 if p.alive else .4, None if p.alive else 3.4)
        elif do == "chase":
            way = (1 if q.spot()[0] >= p.spot()[0] else -1) if q else side
            if q: self.go(t, q, self.off(way, q), 1.0); q.free = t + 3
            t = self.go(t + .35, p, self.off(way, p), 1.0)
        elif do == "ride" and q:
            t = self.go(t, p, (q.spot()[0], q.spot()[1] - .04), 0) if not opening else t
            if opening: p.home = (q.home[0], q.home[1] - .04)
            way = q.faces[-1][1]
            if q.look in ("bicycle", "horse", "camel", "elephant"):
                p.turn(t, way); p.pose(t if not opening else -9, "ride", {"bicycle": .92, "horse": 2.35, "camel": 2.55, "elephant": 3.1}[q.look]); go = t + (.5 if not opening else .1); end = self.go(go, q, self.off(way, q), .5); p.legs.append((go, end, p.spot(), (self.off(way, q)[0], p.spot()[1]), .5, q.legs[-1][5])); t = end
            else: p.does.append((t, "vanish")); t = self.go(t + .5, q, self.off(way, q), .4, 3.4); q.free = t
        elif do in ("hug", "give", "hands", "talk", "pet", "take") and q:
            t = self.reach(t, p, q, 0, do == "hug", .6 if do == "talk" else 0)   # a talking hand needs room
            if q.alive and not (q.person and q.poses[-1][1] == "sleep"): face(q, t - .25)
            if do == "hug":
                for o in (p, q):
                    if o.person: o.pose(t, "hug"); o.mood(t + .2, "sad" if mood == "sad" else "happy")
            elif do == "give":
                gift = a.get("with") if a.get("with") in INHAND else p.holds[-1][1]; p.pose(t, "give"); p.hold(t0, gift); say(t + .8, "slide", .5)
                if q.person: q.pose(t + .35, "give"); q.hold(t + .85, gift); q.mood(t + .9, "happy" if mood != "sad" else "sad"); q.pose(t + 1.6, "read" if gift in ("letter", "book", "photo", "map") else "carry")
                p.hold(t + .85, None); p.pose(t + 1.25, "stand"); t += 1.0
            elif do == "take":
                what = q.look if q.look in INHAND else a.get("with"); p.pose(t, "reach"); say(t + .5, "flick", .8)
                if q.look in INHAND: q.does.append((t + .45, "vanish"))
                elif q.person: q.hold(t + .5, None)
                if what in INHAND: p.hold(t + .5, what)
                p.pose(t + .95, "carry"); t += .9
            elif do == "pet": p.pose(t, "crouch" if q.H < 1.8 else "work"); q.pose(t + .4, "sit" if q.look in BEASTS and q.H < 1.8 else "stand")
            else: p.pose(t, do)
            if do == "hands" and q.person: q.pose(t, "hands")
        elif do in ("open", "break", "burn", "glow", "shake", "grow", "shrink", "appear", "vanish", "rise", "set", "fall", "drop", "jump", "spin", "turn", "push", "pull"):
            what = q if q and do in ("open", "break", "burn", "shake", "push", "pull", "fall") else p
            if what is not p and p.alive: t = self.reach(t, p, q); p.pose(t, do if do in ("push", "pull") else "reach"); t += .35; p.pose(t + 1.0, "look_up" if do == "open" and q.H > 2.2 else "wait") if do not in ("push", "pull") else None; p.mood(t + .3, "wonder" if do == "open" else mood)
            if do in ("push", "pull"):
                way = p.faces[-1][1] * (1 if do == "push" else -1)
                if q: end = q.spot()[0] + way * 1.7; k = self.go(t, q, (end, q.spot()[1]), 0, .9); p.legs.append((t, k, p.spot(), (p.spot()[0] + way * 1.7, p.spot()[1]), 0, 0)); t = k
            elif do == "turn": p.turn(t, -p.faces[-1][1])
            elif do == "fall" and what.person: what.pose(t, "drop"); what.pose(t + .42, "lie"); say(t + .5, "thud", .9)
            elif do == "jump" and p.person: p.pose(t, "leap"); p.does.append((t + .1, "jump")); p.pose(t + .75, "stand"); say(t + .85, "thud", .5)
            else: what.does.append((t, do)); say(t + (.8 if do == "fall" else math.sqrt(2 * stage.DROP / (20 * (self.s.b.get("set") or {}).get("gravity", 1.0))) if do == "drop" else .05), {"drop": "thud", "open": "flap", "break": "rip", "burn": "unroll", "shake": "clack", "fall": "thud", "appear": "slap", "vanish": "slide", "grow": "unroll"}.get(do, "whoosh"), .8)
            what.free = t + .6
        else:   # something done where one is
            seat = q if q and q.look in SEATS else None; name = AS.get(do, do)
            if seat:
                low = SEATS[seat.look] * seat.H; busy = sum(o.on is seat for o in self.all); x = seat.home[0] + (0 if seat.look in ("chair",) else (-.5 + busy) * min(.95, seat.r * .9)); to = (x, seat.home[1] - .10); lie = do in ("sleep", "lie") and seat.look in ("bed", "sofa", "bench")
                if lie: to = (seat.home[0] + .15 * seat.r, to[1])
                if opening: p.home = to
                else: t = self.go(t, p, (to[0], -.35)) if abs(p.spot()[0] - to[0]) > .2 else t; p.legs.append((t, t + .35, p.spot(), to, 0, 0))
                at = -9 if opening else t + .1; p.on = seat; p.turn(at, -1 if lie else 1 if seat.look == "chair" or x <= seat.home[0] else -1); p.pose(at, name if lie else "sit", low - (0 if not lie else .02))
                if do not in ("sit", "sleep", "lie", "wait"): p.pose(at + .02, puppets.seated(name), low)
            else:
                if do == "crouch" and q and not q.alive and q.H > .9:   # hides behind it, with only the head showing
                    t = self.go(t, p, (q.home[0], q.home[1] + .55), 0); p.turn(t, -1 if q.home[0] > 0 else 1)
                elif q: t = self.reach(t, p, q) if not opening else t; p.turn(t, 1 if q.spot()[0] >= p.spot()[0] else -1)
                name = "ground" if do == "sit" and p.person else name; p.pose(-9 if opening and do in SETTLED else t, name)
                if p.look in BEASTS and do in ("sleep", "sit", "lie", "eat", "shout"): pass
            if do == "cry": say(t + .3, "slide", .3)
        if MARK.get(do) and p.alive: self.marks.append((p, t + .25, MARK[do]))
        if a.get("says"): self.says.append((p, t + .15, a["says"], a["n"])); p.pose(t, "talk") if do == "talk" else None
        p.free = t + .55
        if p.alive and do not in ("leave", "chase"):   # the others look
            for o in self.all:
                if o not in (p, q) and o.alive and o.free < t0 and o.legs[-1:] and abs(o.spot()[0]) < self.edge - .5 and o.poses[-1][1] in ("stand", "wait") : face(o, t0 + .35)
        return [o for o in (p, q) if o], t0, t

    def papers(self, b):
        made = {}; acts = b.get("play", {}).get("acts", [])
        for p in self.all: made |= p.papers()
        if any(p.table for p in self.all): made["dress:plinth"] = ("dress", {"look": "plinth"})
        for p in self.all: made |= {texture(b["id"], f"held-{h}"): ("cut-thing", {"look": h}) for _, h in p.holds if h}
        for p, _, text, n in self.says: made |= {texture(b["id"], f"says{n}"): ("case-bubble", {"text": text, "who": "", "side": 0 if p.home[0] <= 0 else 1, "tall": 1, "tint": "bone"})}
        return made | stage.extras(b["id"], dict.fromkeys(m for *_, m in self.marks))

    def play(self, s, desk):
        """Put it all on film."""
        def items(t): return [i for p in self.all for i in p.items(t)] + [Item("dress:plinth", w=1.42, h=1.16, basis=upright(p.home[0], p.home[1] + .02, .58, .04), fibre=.4) for p in self.all if p.table]
        s.extra.append(items); s.sounds += [q for q in self.sounds if q[0] > s.start]
        desk.rear = [(p.home[0], p.r) for p in self.all if p.home[1] > 1]
        def signs(t):
            made = []
            for p, t0, text in self.marks:
                u = t - t0
                if not 0 < u < 2.3 or not p.where_ and not p.items(t): continue
                x, y, z = p.where_; k = .72 * pop(u, .35) * (1 - ease((u - 1.95) / .3)); n = 3 if text == "Z" else 1
                for j in range(n): v = (u * .55 + j / 3) % 1 if n > 1 else 0; made.append(Item(texture(s.id, f"mark-{text}"), w=k * (1 if n == 1 else .4 + .5 * v) + .001, h=k * (1 if n == 1 else .4 + .5 * v) + .001, basis=held(upright(x + (.35 + .7 * v if n > 1 else 0), y - .12, z + .50 + .9 * v + .05 * math.sin(t * 4), .06), rz=.10 * math.sin(t * 3 + j)), fibre=.3))
            for p, t0, text, n in self.says:
                u = t - t0; tex = texture(s.id, f"says{n}")
                if u < 0 or any(q > t0 and t >= q - .1 for o, q, *_ in self.says if o is not p) and u > 1.2 or not (p.where_ or p.items(t)): continue
                a = s.k.aspect[tex]; h = min(1.5, 3.4 / a) * pop(u, .4) + .001; x, y, z = p.where_; side = -1 if p.home[0] > 0 else 1; made.append(Item(tex, w=h * a, h=h, basis=upright(x + side * (h * a / 2 - .15), y - .2, z + .22 + h / 2, .06), fibre=.4))
            return made
        s.extra.append(signs)

    def balloons(self, s, t):
        made = []
        for p, t0, text, n in self.says:
            if t0 <= t + .3: a = s.k.aspect[texture(s.id, f"says{n}")]; h = min(1.5, 3.4 / a); (x, _), *_ = p.at(t); side = -1 if p.home[0] > 0 else 1; made = [(min(x, x + side * h * a), -.2, p.H, max(x, x + side * h * a), 0, p.H + .35 + h)]
        return made

    def box(self, p, t, near=False):
        (x, y), *_ = p.at(t); x = float(np.clip(x, -self.half - .4, self.half + .4)); r = max(min(p.r, 2.6), .7); up = 3.2 if p.look == "bridge" and any(o.over for o in self.all) else 0; low = p.high + (.42 * p.H if near else 0); return (x - r, y - (p.card if not near and not p.high else 0), low, x + r, y + .1, p.high + p.H * p.k * 1.08 + (.4 if p.high else 0) + up)


def told(b): return b[b["shot"]]


# --- play: a scene acted out

def spare(q, acts, hands=None):
    """What somebody has in the hand does not also stand on the floor, unless something happens to the one on the floor."""
    name = {q["look"].lower(), str(q.get("name") or q["look"]).lower()}
    return q["look"] in SMALL and any(a.get("with") == q["look"] and (hands is None or str(a["who"] or "").lower() in hands) for a in acts) and not any(str(a.get(k) or "").lower() in name and not (k == "to" and a.get("with") == q["look"]) for a in acts for k in ("who", "to"))


def staged(b, said, start, s=None):
    """The whole scene written down before a frame of it is drawn."""
    d = told(b); lies = {q["look"]: q.get("name") or q["look"] for q in d.get("things") or ()}; d = {**d, "acts": [{**{k: v for k, v in a.items() if k != "with"}, "to": lies[a["with"]]} if a["do"] == "take" and a.get("with") in lies and not a.get("to") else a for a in d["acts"]]}   # what is picked up lay there
    d = {**d, "things": [q for q in d.get("things") or () if not spare(q, d["acts"], {n.lower() for c in d["cast"] if c["look"] in BUILD for n in (c.get("name") or c["look"], c["look"])})]}; s = s or types.SimpleNamespace(id=b["id"], b=b); acts = d["acts"]; names = [n for a in acts for n in ((a["who"] or "").lower(), (a.get("to") or "").lower()) if n]; tr = Troupe(s, d["cast"], d.get("things") or (), names, half(b)); at = spaced(acts, said, start, .75, .25); seen = set(); beats = []
    comes = {(a["who"] or "").lower() for a in reversed(acts) if a["do"] in ("enter", "appear", "rise", "drive")}
    if acts[0]["do"] in ("enter", "appear", "rise", "drive") and all((q.get("name") or q["look"]).lower() in comes for q in [*d["cast"], *(d.get("things") or [])]): at[0] = min(at[0], start + .3)   # nobody looks at an empty stage
    for a in acts:   # those who come in are not there yet
        p = tr.find(a["who"])
        if p.name in seen: continue
        seen.add(p.name)
        if a["do"] in ("enter", "drive", "follow") and (p.look not in LOFTY or p.look == "plane"): side = -1 if p.home[0] <= 0 else 1; to = p.home; p.legs = [(-99, -98, to, tr.off(side, p), 0, 0)]; p.faces = [(-99, -side)]
        elif a["do"] in ("appear", "rise"): pass
    for a in acts:   # what an animal minds lies at its feet
        p, q = tr.find(a["who"]), tr.find(a.get("minds"))
        if q and not p.person and q.look in SMALL: q.home = (p.home[0] + p.r * .30 * p.faces[-1][1], p.home[1] - .16)
    span = next((p for p in tr.all if p.look == "bridge"), None)
    if span and any(tr.find(a.get("to")) is span and a["do"] in ("walk", "run", "enter") for a in acts):   # everybody starts on this side of it
        x = -span.r - .35; span.home = (0.0, span.home[1])
        for p in tr.all:
            if p.alive and p.home[1] < 1 and not p.high: r = max(p.r, .8) if p.person else p.r; p.home = (x - r, p.home[1]); p.faces = [(-99, 1)]; p.legs = []; x -= 2 * r + .3
        tr.half = max(tr.half, -x); tr.edge = max(tr.edge, tr.half + 1)
    own = {}
    for a in acts: own.setdefault((a["who"] or "").lower(), a["do"])
    for p in tr.all:   # whoever is asleep when the scene opens has not just lain down
        was = p.a.get("was") or ("sleep" if own.get(p.name) == "sleep" and (acts[0]["who"] or "").lower() != p.name and not any(p.name == (a.get("to") or "").lower() and a["do"] in ("give", "talk") for a in acts) else None)
        if was and p.alive: p.poses = [(-99, "stand", None), (-9, was, None)]; p.moods.append((-9, "shut" if was == "sleep" else "calm"))
    first = set()
    for n, (a, t) in enumerate(zip(acts, at)):
        if n and a["do"] == "drop" == acts[n - 1]["do"] and a.get("cue") == acts[n - 1].get("cue"): t = at[n] = at[n - 1]   # let go in the same moment
        k = (a["who"] or "").lower(); beats.append((*tr.act({**a, "n": n}, t, k not in first), a)); first.add(k)
        if a.get("to"): first.add(a["to"].lower())
    for q in (b.get("set") or {}).get("feels") or ():   # a face changes on the word that changes everything
        t = said({"cue": q["cue"]})
        for p in tr.all:
            if p.person and not any(a.get("mood") and (a["who"] or "").lower() == p.name for a in acts) and p.moods[p.last(p.moods, t)][1] != "shut": p.moods.append((t, q["mood"])); p.moods.sort(key=lambda m: m[0])
    for p in tr.all:
        if p.a.get("hidden"): p.veil = max(said({"cue": p.a["cue"]}) if p.a.get("cue") else beats[-1][2] + .3, start + .9)
    return tr, beats


def play_hold(b, said, start): tr, beats = staged(b, said, start); return max([e for _, _, e, _ in beats] + [p.veil + .3 for p in tr.all if p.veil]) + (.6 if beats[-1][3]["do"] in ("leave", "chase") else 1.1) + READ * .7


def play_sheets(b):
    tr, _ = staged(b, lambda q: 0, 0); jobs = common(b) | tr.papers(b)
    for p in tr.all: jobs |= label(b, f"name{p.row}", {"label": p.a["label"]}) if p.a.get("label") else {}
    return jobs


def play(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); tr, beats = staged(b, s.when, s.start, s); tr.play(s, desk); here = [p for p in tr.all if not (p.legs and p.legs[0][0] == -99)]; tall = fit.tall(s)
    for p in tr.all:
        if p.a.get("label"): tag_on(s, p, f"name{p.row}", next((t for who, t, *_ in beats if p in who), s.start), p.r)
        if p.veil: s.sounds.append((p.veil, "flap", .9)); desk.boom(p.veil + .16, .5, "tap", .6)
    whole = lambda t: [tr.box(p, t) for p in tr.all if abs(p.at(t)[0][0]) < tr.half + 1.2 and not rear(p.look)] or [(-2, 0, 0, 2, .1, 3)]; way = 1 if hash_of(s.id) % 2 else -1; first = beats[0]; near_by = min(max(3.3 * max(p.H for p in tr.all if not rear(p.look) or len(tr.all) == 1), 4.0), 7.6) if tr.all else 7.6; near_by = 7.6 if not all(p.H < 2.3 for p in tr.all) else near_by   # what is small is looked at from close by
    desk.look(s.start, whole(s.start) if len(here) else [tr.box(p, first[2]) for p in first[0]], 1.06, .30 * way, 1.4, near_by, .88, top=1.27); last = s.start
    for i, (who, t0, t1, a) in enumerate(beats):
        go = a["do"] in ("enter", "walk", "run", "drive", "follow", "leave", "chase", "ride", "fly"); near = not go and who[0].person and a["do"] not in ("sit", "sleep", "lie", "fall", "jump", "dance", "dig", "crouch", "pet", "kneel", "open", "push", "pull"); at = max(t0 + (.5 if go else .1), last + 1.0)
        if at > s.end - 1.6: break
        if a["do"] == "drop": t0 = max(t0 - .8, s.start); at = max(t0, last + .4)
        boxes = [*whole(t1), *((*tr.box(p, t1)[:5], stage.DROP + p.H) for p in who)] if a["do"] == "drop" else whole(t1) if go else [tr.box(p, t1, near) for p in who if abs(p.at(t1)[0][0]) < tr.half + 1.5] or whole(t1); boxes = [*boxes, *tr.balloons(s, t1)] if a.get("says") else boxes; veiled = [p for p in who if p.veil and p.veil > at]
        desk.look(at, boxes, 1.13, .20 * way * (-1) ** i, 1.6, min(5.6 if near and not tall else 7.2, near_by), .74, top=1.30); last = at
        if veiled and veiled[0].veil < s.end - 1.4: desk.look(max(veiled[0].veil - .1, last + .5), [tr.box(veiled[0], veiled[0].veil, True)], 1.13, .1 * way, 1.6, 5.0, .7, top=1.30); last = s.shots[-1][0]
    if d.get("label"): desk.tag("title", 0, -2.35, 5.2 if not tall else 4.2, high=.95, tilt=.0)
    desk.look(s.end, [*whole(s.end), *(["title"] if d.get("label") else []), *tr.balloons(s, s.end)], 1.08, -.16 * way, 1.4, near_by, .88, top=1.27); sharpen(s, 0, 1.4)


def tag_on(s, p, key, at, r):
    """A name on a card that goes where its owner goes."""
    tex = texture(s.id, key)
    def show(t):
        if t < at + .15 or p.veil and t < p.veil or not p.items(t): return []
        a = s.k.aspect[tex]; w = min(2 * r + .5, 2.3); h = min(w / a, .62); w = h * a; (x, y), *_ = p.at(t); u = clamp((t - at - .15) / .3); return [Item(tex, w=w, h=h, basis=upright(x, y - .85, .02 + h / 2 + 1.2 * (1 - u * u), .42), fibre=.5)]
    s.extra.append(show)


# --- journey: a long way, with everything passed on it

RIDDEN = {"bicycle": .92, "horse": 2.35, "camel": 2.55, "elephant": 3.1}
BY = ("walk", "run", *RIDDEN, "car", "van", "bus", "truck", "train", "boat", "ship", "plane")
LEG, PACE = 7.6, {"walk": 3.2, "run": 5.0, "bicycle": 4.4, "plane": 6.0}


def journey_times(b, said, start): return spaced(b["journey"]["stops"], said, start, 1.55, 1.0)
def journey_hold(b, said, start): return journey_times(b, said, start)[-1] + 1.3 + READ


def lone(b, key, a, x=0.0, y=0.0, face=1, s=None): return Player(s or types.SimpleNamespace(id=b["id"], b=b), key, a, x, y, face)


def journey_sheets(b):
    d = b["journey"]; by = d.get("by") or "walk"; jobs = common(b) | lone(b, "who", d["who"]).papers() | stage.extras(b["id"]) | plain(b, post="kraft")
    if by in cut_all(): jobs |= lone(b, "ride", {"look": by}).papers()
    for i, q in enumerate(d["stops"]): jobs |= label(b, f"stop{i}", q) | (puppets.paper(b["id"], f"at{i}", q["look"]) if q.get("look") in THINGS else lone(b, f"at{i}", {"look": q["look"]}).papers() if q.get("look") else {})
    return jobs


def cut_all(): return stage.LOOKS


def journey(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); by = d.get("by") or "walk"; rows = d["stops"]; at = journey_times(b, s.when, s.start); n = len(rows); air = by == "plane"; v = PACE.get(by, 5.0 if by not in ("walk", "run") else 3.2); gap = LEG
    # it goes at one pace, slower only where there is something to see: each stop is abreast of the traveller as it is named
    ts = [s.start - 1.0, *[a + .35 for a in at], max(s.end + .4, at[-1] + 1.4)]; ds = [0.0]
    for i in range(1, n + 1): ds.append(ds[-1] + min(gap, v * 1.15 * (ts[i] - ts[i - 1])))
    ds.append(ds[-1] + min(1.0, .5 * (ts[-1] - ts[-2]))); fine = np.linspace(ts[0], ts[-1], 400); way = np.interp(fine, ts, ds); k = np.hanning(41); k /= k.sum(); way = np.convolve(np.pad(way, 20, mode="edge"), k, "valid"); far = lambda t: float(np.interp(t, fine, way)); fast = lambda t: (far(t + .05) - far(t - .05)) / .1; s.scroll = far
    who = lone(b, "who", d["who"], -1.4, 0, 1, s); ride = lone(b, "ride", {"look": by}, -1.4, .05, 1, s) if by in cut_all() else None; up = 2.6 if air else 0.0; spots = [ds[i + 1] + 1.7 for i in range(n)]; places = [lone(b, f"at{i}", {"look": q["look"]}, 0, 1.0, -1, s) if q.get("look") else None for i, q in enumerate(rows)]
    def items(t):
        go = clamp(fast(t) / 1.6); made = []; x = -1.4; m = upright(x, 0, up + (.18 * math.sin(t * 1.7) if air else 0), .06)
        if ride and by not in RIDDEN:
            bump = held(m, y=.035 * abs(math.sin(far(t) * 4)) * go if by not in ("boat", "ship", "plane") else 0, rz=.03 * math.sin(t * 1.5) if by in ("boat", "ship", "plane") else .012 * math.sin(far(t) * 5)); w, h = size_of(by); made.append(puppets.sheet(texture(s.id, "ride"), bump, w, h, (0, 0, 0), -h / 2, 0, 0, 1))
            if by == "boat": p = puppets.posed("sit"); made += puppets.human(s.id, "who", who.a, held(bump, x=-.35, z=-.04), p, 1, "calm", seat=.42)[0] if who.person else []
        else:
            if ride: made += (puppets.beast(s.id, "ride", ride.a, held(m, z=-.05), t, far(t), go * 1.4) if by in BEASTS else ([puppets.sheet(texture(s.id, "ride"), held(m, z=-.05), *size_of(by), (0, 0, 0), -size_of(by)[1] / 2, 0, 0, 1)], 0))[0]
            if who.person:
                p = puppets.alive("ride" if ride else "stand", t if go > .3 else 0, 1); p = p if ride else puppets.between(p, puppets.walking(far(t), who.H, 1.0 if by == "run" else 0.0), go); made += puppets.human(s.id, "who", who.a, m, p, 1, "calm" if t < at[-1] else "wonder", seat=RIDDEN[by] if ride else None)[0]
            elif who.look in BEASTS: made += puppets.beast(s.id, "who", who.a, m, t, far(t), go * (1.6 if by == "run" else 1))[0]
            elif who.look in WINGS: made += puppets.bird(s.id, "who", who.a, held(m, y=1.4), t, 1.0, far(t), 0)[0]
            elif who.look in FINS: made += puppets.fish(s.id, "who", who.a, held(m, y=.9), t, far(t), go)[0]
        for i, q in enumerate(rows):
            x = spots[i] - far(t)
            if abs(x) > 15: continue
            if places[i]: o = places[i]; o.home = (x + .3, 1.35); made += o.items(t)
            w, h = cards[i]; u = t - at[i] + .1; a = 1.45 * swing(u, 1, 9, 5) if u > 0 else 1.45; low = .95 if not places[i] else .06
            if not places[i]: made.append(Item(texture(s.id, "post"), w=.13, h=low + .25, basis=upright(x + .5, .32, (low + .25) / 2, .05), fibre=.6))
            if u > 0 or not places[i]: made.append(Item(texture(s.id, f"stop{i}"), w=w, h=h, basis=held(held(upright(x + .7, .28 if not places[i] else -1.35, low, .06 if not places[i] else .34), rx=-a if places[i] else 0), y=h / 2), fibre=.5))
        return made
    cards = []
    for i in range(n): r = s.k.aspect[texture(s.id, f"stop{i}")]; h = min(1.0, 3.5 / r); cards.append((h * r, h))
    s.extra.append(items); step = .62 if by == "walk" else .42; s.sounds += [(t, "tap", .16) for t in np.arange(s.start, s.end, step) if fast(t) > .8 and by in ("walk", "run")] + [(a, "flap", .5) for a in at]
    tall = fit.tall(s); high = max(who.H if not ride or by in RIDDEN else 0, (RIDDEN.get(by, 0) + who.H * .62) if ride and by in RIDDEN else 0, size_of(by)[1] if ride else 0) + up; tops = [min(size_of(q["look"])[1], 4.6) if q.get("look") else 2.1 for q in rows]; wide = (-3.0, -1, 0, 3.6, .3, max(high, 3.0))
    desk.look(s.start, [(-3.2, -.2, 0, 1.4, .1, high + .2)], 1.08, .26, 1.4, 6.6, .80, top=1.27)
    for i, a in enumerate(at): r = max(cards[i][0] / 2, size_of(q)[0] / 2 if (q := rows[i].get("look")) else 0); t = max(a - .5, s.shots[-1][0] + .6); desk.look(t, [wide, (1.9 - min(r, 2.4), -.9, 0, 2.1 + min(r, 2.8), 1, max(tops[i], high))], 1.10, .12 * (-1) ** i, 1.4, 7.4, .90, top=1.28)
    if d.get("label"): desk.tag("title", 0, -2.3, 4.6, high=.9, tilt=0); desk.look(s.end, ["title", (-3.0, -1, 0, 2.2 + max(cards[-1][0] / 2, 1.2), 1, max(tops[-1], high))], 1.06, 0, 1.4, 7.6, .88, top=1.26)
    sharpen(s, 0, 1.3)


# --- together: people gather, one by one, round something

def together_times(b, said, start): d = b["together"]; at = spaced(d["people"], said, start, .75, .3); return at, (after(b, "end_cue", said, start, at[-1] + 1.5) if d.get("end_cue") else at[-1] + 1.7)
def together_hold(b, said, start): return together_times(b, said, start)[1] + 1.1 + READ


def ring(d, half=5.2):
    """Where everybody stands: turned to the middle, near ones further out and nearer to us."""
    n = len(d["people"]); r = max(size_of(d["middle"]["look"])[0] / 2 + .3, .9) if (d.get("middle") or {}).get("look") else .55; made = []
    for i in range(n): side = -1 if i % 2 == 0 else 1; k = i // 2; made.append((side * (r + .55 + 1.45 * k), -.30 * k, -side))
    return made


def together_sheets(b):
    d = b["together"]; jobs = common(b) | stage.extras(b["id"], ("♥",))
    for i, (q, _) in enumerate(zip(d["people"], ring(d))): jobs |= lone(b, f"one{i}", {"seed": hash_of(q.get("label") or str(i)) % 9973, **q}).papers() | label(b, f"name{i}", q)
    m = d.get("middle") or {}; return jobs | (lone(b, "middle", {"look": m["look"]}).papers() if m.get("look") else {}) | (label(b, "midname", m) if m.get("label") else {})


def together(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); at, end = together_times(b, s.when, s.start); spots = ring(d); m = d.get("middle") or {}; do = d.get("do") or "cheer"; lot = []; edge = max(abs(q[0]) for q in spots) + 2.6; big = m.get("look") and size_of(m["look"])[1]
    if m.get("look"): o = lone(b, "middle", {"look": m["look"], "low": True}, 0, .35 if big < 3 else 1.3, 1, s); lot.append(o)
    for i, (q, (x, y, f)) in enumerate(zip(d["people"], spots)):
        p = lone(b, f"one{i}", {"seed": hash_of(q.get("label") or str(i)) % 9973, **q}, -f * (edge + .8 * (i // 2)), y - .35, f, s); lot.append(p); t = p.go(at[i] - .5, (x, y), .15); p.turn(t, f)
        if p.person: p.mood(t, "happy" if do != "mourn" else "sad"); p.pose(end + .12 * (i % 3), {"mourn": "look_down", "sit": "ground", "gather": "look_up"}.get(do, do)); p.mood(end, "sad" if do == "mourn" else "happy")
        if q.get("label"): tag_on(s, p, f"name{i}", t - .2, .62)
    if m.get("look") and do == "cheer": lot[0].does.append((end, "jump" if lot[0].alive else "glow"))
    s.extra.append(lambda t: [i for p in lot for i in p.items(t)]); s.sounds += [(a + .2, "tap", .4) for a in at] + ([(end + .1, "flap", .8)] if do != "mourn" else [])
    if do == "cheer":
        for q in (-1.4, 1.4): desk.bits(end + .1, q, .2, 2.6, 12, 2.6, 6.5, .17)
    if m.get("label"): desk.sign("midname", 0, -1.25, 3.0, s.start + .2, high=.75, lean=.34)
    if d.get("label"): desk.tag("title", 0, -2.45, 5.0, high=.9, tilt=0)
    body = lambda i: (spots[i][0] - .7, spots[i][1], 0, spots[i][0] + .7, spots[i][1] + .1, 3.2); mid = [(-1.3, 0, 0, 1.3, .4, min(big or 2.6, 4.6))]; desk.look(s.start, mid, 1.1, -.2, 1.4, 6.2, .8, top=1.28); last = s.start
    for i, a in enumerate(at):
        t = max(a + .1, last + .9)
        if t > end - .5: break
        desk.look(t, [*mid, *(body(j) for j in range(i + 1))], 1.12, .14 * (-1) ** i, 1.4, 6.6, .86, top=1.29); last = t
    desk.look(max(end, last + .6), [*mid, *(body(i) for i in range(len(at)))], 1.12, .10, 1.4, 6.8, .84, top=1.30); desk.look(max(s.end, end + 1), [*mid, *(body(i) for i in range(len(at))), *(["title"] if d.get("label") else [])], 1.07, 0, 1.4, 7.0, .90, top=1.27); sharpen(s, 0, 1.4)


# --- changed: the same place, then and now; what stood there folds down and what came after stands up

def changed_times(b, said, start): return after(b, "cue", said, start, start + 1.9)
def changed_hold(b, said, start): return changed_times(b, said, start) + 2.2 + READ


def changed_sheets(b):
    d = b["changed"]; jobs = common(b) | stage.extras(b["id"])
    for side in ("then", "now"):
        jobs |= label(b, side, d[side])
        for i, q in enumerate(d[side].get("things") or []): jobs |= lone(b, f"{side}{i}", {"look": q}).papers()
    return jobs


def changed(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); turn_ = changed_times(b, s.when, s.start); lot = {}; half_ = half(b)
    for side in ("then", "now"):
        looks = d[side].get("things") or []; xs = stage.place([stage.fits(q) for q in looks], half_); order = sorted(range(len(looks)), key=lambda i: not rear(looks[i])); xs = dict(zip(order, xs))   # side by side, so that nothing hides another; what is tall stands further back
        lot[side] = [lone(b, f"{side}{i}", {"look": q, "low": q not in ("sun", "moon", "cloud", "star")}, xs[i], 1.5 if rear(q) else 0.0, 1 if i % 2 == 0 else -1, s) for i, q in enumerate(looks)]
    def items(t):
        made = []
        for side in ("then", "now"):
            for i, p in enumerate(lot[side]):
                u = t - turn_ - .10 * i - (.55 if side == "now" else 0); a = (math.pi / 2 * min(1.6 * max(u, 0) ** 2 * 2, 1) if side == "then" else (math.pi / 2) * (1 if u < 0 else swing(u, 1, 8, 5)))
                if side == "then" and u > .7 or side == "now" and u < 0: continue
                (x, y) = p.home; m = upright(x, y, 0, 0); r = np.eye(4); c, k = math.cos(a), math.sin(a); r[1:3, 1:3] = [[c, -k], [k, c]]; T, B = np.eye(4), np.eye(4); T[:3, 3] = x, y, .02; B[:3, 3] = -x, -y, 0; fold = T @ np.linalg.inv(r) @ B
                for q in p.items(t): q.basis = fold @ q.model(); made.append(q)
        return made
    s.extra.append(items); desk.sign("then", 0, -1.55, 4.6, s.start + .3, until=turn_, high=1.0, lean=.34); desk.sign("now", 0, -1.55, 4.6, turn_ + .8, high=1.0, lean=.34); desk.boom(turn_ + .55, .9, "thud", .9); s.sounds += [(turn_, "whoosh", 1.0), (turn_ + .6, "flap", .9)]
    box = lambda side: [(p.home[0] - min(p.r, 2.6), p.home[1], 0, p.home[0] + min(p.r, 2.6), p.home[1] + .1, min(p.H, 5.2) + p.high) for p in lot[side]] or [(-2, 0, 0, 2, .1, 3)]
    if d.get("label"): desk.tag("title", 0, -2.6, 5.0, high=.85, tilt=0)
    desk.look(s.start, [*box("then"), "then"], 1.08, -.22, 1.4, 7.0, .84, top=1.27); desk.look(turn_ - .1, [*box("then"), "then"], 1.12, -.10, 1.4, 6.8, .92, top=1.28); desk.look(turn_ + .9, [*box("now"), "now"], 1.10, .12, 1.4, 7.0, .84, top=1.28); desk.look(max(s.end, turn_ + 2), [*box("now"), "now", *(["title"] if d.get("label") else [])], 1.08, .2, 1.4, 7.0, .85, top=1.27); sharpen(s, 0, 1.4)


# --- thoughts: what is in somebody's head

MINDS = {"dream": ("sleep", "shut"), "memory": ("think", "calm"), "wish": ("look_up", "happy"), "fear": ("tremble", "wonder")}


def thoughts_times(b, said, start): return spaced(b["thoughts"]["things"], said, start, 1.0, .7)
def thoughts_hold(b, said, start): return thoughts_times(b, said, start)[-1] + 1.1 + READ


def thoughts_sheets(b):
    d = b["thoughts"]; jobs = common(b) | lone(b, "who", d["who"]).papers() | puppets.paper(b["id"], "seat", "bed") | {texture(b["id"], "dark"): ("case-plain", {"tint": "charcoal"})} | stage.extras(b["id"]) | {texture(b["id"], "puff"): ("cut-puff", {"dark": d.get("mind") == "fear"})}
    for i, q in enumerate(d["things"]): jobs |= lone(b, f"th{i}", {"look": q["look"], **({"shade": True} if d.get("mind") == "fear" else {})}).papers() if q.get("look") else {}; jobs |= label(b, f"what{i}", q) if q.get("label") else {}
    if d.get("mind") == "fear": jobs = {k: (kind, {**a, "shade": True} if any(f"th{i}:" in k for i in range(4)) and kind.startswith("cut-") else a) for k, (kind, a) in jobs.items()}
    return jobs


def puff(a, seed):
    """A thought: a bank of cloud, paler in the middle."""
    w, h = 900, 640; y, x = np.mgrid[:h, :w].astype("f4"); m = np.zeros((h, w), "f4")
    for i in range(13): q = i * math.tau / 13; m = np.maximum(m, np.clip(118 - np.hypot(x - w / 2 - 310 * math.cos(q), y - h / 2 - 190 * math.sin(q)), 0, 1))
    m = np.maximum(m, (((x - w / 2) / 330) ** 2 + ((y - h / 2) / 215) ** 2 < 1).astype("f4")); tint = (92, 96, 112) if a.get("dark") else (240, 236, 222); d = stock.cv2.distanceTransform((m > .5).astype("u1"), stock.cv2.DIST_L2, 5); lines = np.clip(1.6 - np.abs(np.mod(d, 21) - 10), 0, 1) * np.clip(1 - d / 90, 0, 1) * .55; return scenery.cut(stock.mark(stock.paper(w, h, tint, seed, .4), lines.astype("f4"), (44, 48, 62) if a.get("dark") else (128, 140, 146), .6, seed, .4), m, seed)


def thoughts(s):
    b, d = s.b, told(s.b); s.lift = LIFT + .5; desk = Desk(s, floor=True); at = thoughts_times(b, s.when, s.start); kind = d.get("mind") or "memory"; pose, mood = MINDS[kind]; tall = fit.tall(s); n = len(at); bed = kind == "dream" and d["who"]["look"] in BUILD; X = -3.4 if not tall else -.6
    who = lone(b, "who", d["who"], X, 0, 1, s); lot = []
    if who.person: who.poses = [(-99, pose if pose != "think" else "sit", SEATS["bed"] * size_of("bed")[1] if bed else None)]; who.moods = [(-99, mood)]; who.faces = [(-99, -1 if bed else 1)]
    if who.person and kind == "memory": who.poses = [(-99, puppets.seated("think"), .62)]
    elif not who.person: who.poses = [(-99, "sleep" if kind == "dream" else "sit", None)]
    head = (X + (.1 if not bed else -1.0), 0, who.H * (.95 if kind in ("wish", "fear") else .62 if not bed else .45) + .3); cols = 1 if n == 1 else 2; W = (4.3 if n < 3 else 3.7) if not tall else 3.0; H = W * .71; base = (1.5 if n > 1 else 1.0) if not tall else 0.0; low = 3.0 if not tall else 4.4 + (n - 1) // 2 * .2; spots = []
    for i in range(n): r, c = divmod(i, cols); last = cols == 2 and i == n - 1 and n % 2; spots.append((base + (0 if cols == 1 or last else (c - .5) * (W + .15)), .9 + .1 * i, low + (r if tall else ((n - 1) // cols - r)) * (H + .1) * (1 if not tall else 1) - (.35 if not tall and n > 2 else 0)))
    if bed: seat = lone(b, "seat", {"look": "bed"}, X, .1, 1, s)
    elif kind == "memory" and who.person: seat = None
    else: seat = None
    guests = [lone(b, f"th{i}", {"look": q["look"], "low": True}, 0, 0, 1 if i % 2 == 0 else -1, s) if q.get("look") else None for i, q in enumerate(d["things"])]
    def items(t):
        made = (seat.items(t) if seat else []) + ([Item(texture(s.id, "dark"), mesh=stool(), basis=held(np.eye(4), X, .02, 0), fibre=.5)] if kind == "memory" and who.person else []) + who.items(t)
        for i, (x, y, z) in enumerate(spots):
            u = t - at[i] + .45
            if u < 0: continue
            for j in range(3):   # small puffs lead up to it
                v = (j + 1) / 4; k = (.24 + .16 * j) * pop(u - .10 * j, .3); made.append(Item(texture(s.id, "puff"), w=k + .001, h=k * .71 + .001, basis=upright(head[0] + (x - W * .3 - head[0]) * v, .2 + .2 * j, head[2] + (z - H * .25 - head[2]) * v + .05 * math.sin(t * 2 + j), .04), fibre=.4)) if i == 0 else None
            g = pop(u - .3, .55) + .001; bob = .07 * math.sin(t * .9 + i * 2); shake = .05 * math.sin(t * 37) * (kind == "fear") * (.4 + .6 * math.sin(t * 2) ** 2); m = held(upright(x + shake, y, z + bob, .04, k=g), rz=.02 * math.sin(t * .7 + i)); made.append(Item(texture(s.id, "puff"), w=W, h=H, basis=m, fibre=.4)); q = d["things"][i]; o = guests[i]; text = q.get("label")
            if o: w0, h0 = size_of(o.look); f = min(H * (.56 if text else .70) / h0, W * .55 / w0) * (1 + (.12 * ease(u / 3) if kind == "fear" else 0)); o.home = (0, 0); inner = held(m, y=-H * (.22 if text else .33), z=.05); inner[:3, :3] = inner[:3, :3] * f; e = np.linalg.inv(upright(0, 0, 0, .06)); made += [moved(p, inner @ e) for p in o.items(t)]
            if text: a = s.k.aspect[texture(s.id, f"what{i}")]; h = min(.74, W * .92 / a); made.append(Item(texture(s.id, f"what{i}"), w=h * a, h=h, basis=held(m, y=-H * .38 if o else 0, z=.12), fibre=.4))
        return made
    s.extra.append(items); s.sounds += [(a - .1, "whoosh", .8) for a in at]; me = (X - (1.7 if bed else 1.0), 0, 0, X + (1.7 if bed else 1.2), .1, who.H * (1.0 if kind != "dream" else .55)); cloud = lambda i: (spots[i][0] - W / 2, spots[i][1], spots[i][2] - H / 2, spots[i][0] + W / 2, spots[i][1] + .1, spots[i][2] + H / 2)
    desk.look(s.start, [me], 1.08, .2, 1.4, 5.6, .72, top=1.28)
    for i, a in enumerate(at): desk.look(max(a - .3, s.shots[-1][0] + .6), [me, *(cloud(j) for j in range(i + 1))], 1.12, -.06 * (-1) ** i, 1.6, 7.0, .90, top=1.30)
    if d.get("label"): desk.tag("title", 0, -2.2, 4.8, high=.9, tilt=0)
    desk.look(max(s.end, s.shots[-1][0] + .8), [me, *(cloud(j) for j in range(n)), *(["title"] if d.get("label") else [])], 1.08, 0, 1.6, 7.0, .92, top=1.29); sharpen(s, .4, 2.4)


def moved(q, m): q.basis = m @ q.model(); return q


def stool(): return block(.9, .6, .62 * 2)


# --- climb: step after step, and either the top or the fall

def climb_times(b, said, start): d = b["climb"]; at = spaced(d["steps"], said, start, 1.25, .5); return at, after(b, "fall_cue", said, start, at[-1] + 1.3) if d.get("fall_cue") else None
def climb_hold(b, said, start): at, fall = climb_times(b, said, start); return (fall + 1.9 if fall else at[-1] + 1.3) + READ


def climb_sheets(b):
    d = b["climb"]; jobs = common(b) | lone(b, "who", d["who"]).papers() | stage.extras(b["id"]) | puppets.paper(b["id"], "flag", "flag")
    for i, q in enumerate(d["steps"]): jobs |= label(b, f"step{i}", q) | plain(b, **{f"block{i}": ("kraft", "sage", "mustard", "teal", "rose", "oxblood")[(i + hash_of(b["id"])) % 6]})
    return jobs


def climb(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); at, fall = climb_times(b, s.when, s.start); rows = d["steps"]; n = len(rows); tall = fit.tall(s); wide = (2.8 if n < 4 else 2.35) if not tall else 1.75; up = .95 if not tall else 1.25; x = lambda i: (i - (n - 1) / 2) * wide; who = lone(b, "who", d["who"], x(0) - wide, 0, 1, s); cards = []
    for i in range(n): r = s.k.aspect[texture(s.id, f"step{i}")]; h = min(.70, (wide - .2) / r); cards.append((h * r, h))
    spots = [(x(-1), 0.0), *((x(i), up * (i + 1)) for i in range(n))]; when = [a - .25 for a in at]
    def body(t):
        i = sum(t >= a for a in when); (x1, z1) = spots[i]; y = -.05
        if fall and t > fall:
            u = t - fall; zz = z1; xx = x1; long = .30; k = min(u / (long * n), 1); j = k * n; low = max(n - j, 0); xx = spots[n][0] + (spots[0][0] - .9 - spots[n][0]) * k; zz = up * low + .35 * abs(math.sin(j * math.pi)) * (k < 1); p = puppets.between(puppets.posed("drop"), puppets.posed("lie"), ease((u - long * n) / .3)); return xx, -.5 * ease(k * 3), zz, p, "wonder" if k < 1 else "sad"
        if i:
            u = clamp((t - when[i - 1]) / .62); x0, z0 = spots[i - 1]; e = ease(u); xx = x0 + (x1 - x0) * e; zz = z0 + (z1 - z0) * min(e * 1.6, 1) + .55 * math.sin(math.pi * e) * (1 - .4 * e); p = puppets.between(puppets.alive("stand", t, 1), puppets.posed("leap"), math.sin(math.pi * u)); done_ = i == n and u >= 1 and not fall
            return xx, y, zz, puppets.between(p, puppets.alive("cheer", t, 1), ease((t - when[i - 1] - .7) / .4)) if done_ else p, "happy" if done_ else "calm"
        k = clamp((t - s.start) / .9); xx = x1 - 2.6 * (1 - k); return xx, y, 0, puppets.between(puppets.walking(2.6 * k, who.H), puppets.alive("stand", t, 1), ease((k - .85) / .15)), "calm"
    def items(t):
        made = []
        for i in range(n):
            h = up * (i + 1); rise = pop(t - s.start + .3 - .08 * i, .6) if t - s.start < 1.5 else 1.0; m = held(np.eye(4), x(i), .35, h / 2 - h * (1 - rise)); made.append(Item(texture(s.id, f"block{i}"), mesh=block(wide - .03, 1.5, h), basis=m, fibre=.6)); w, ch = cards[i]; u = t - at[i]
            if u > -.1: a = 1.5 * swing(u + .1, 1, 9, 6); made.append(Item(texture(s.id, f"step{i}"), w=w, h=ch, basis=held(held(upright(x(i), -.46, h - .12, 0), rx=a), y=-ch / 2), fibre=.5))
        if not fall and t > when[-1] + .6: u = t - when[-1] - .6; made.append(Item(texture(s.id, "flag"), w=1.5, h=2.2, basis=held(upright(x(n - 1) + wide * .62, .5, up * n - 2.2 * (1 - min(pop(u, .5), 1)), .04), y=1.1), fibre=.4, wave=(.05, 1.4, .4, t * 6), grid=(12, 6)))
        xx, y, z, p, mood = body(t); m = upright(xx, y, z, .05); return made + (puppets.human(s.id, "who", who.a, m, p, 1, mood)[0] if who.person else puppets.beast(s.id, "who", who.a, m, t, xx, 0, pose="leap" if p["kn"] > .5 else "stand")[0] if who.look in BEASTS else who.items(t))
    s.extra.append(items); s.sounds += [(a + .62, "tap", .8) for a in when]
    if fall: [desk.boom(fall + .30 * (k + 1), .35 + .1 * k, "thud", .7) for k in range(n)]
    spot = lambda i: (spots[i][0] - 1.0, -.4, max(spots[i][1] - up, 0), spots[i][0] + 1.0, 0, spots[i][1] + who.H + .1); stairs = (x(0) - wide / 2, -.4, 0, x(n - 1) + wide / 2, .4, up * n)
    desk.look(s.start, [spot(0), (x(0) - 1, -.4, 0, x(1) + 1, 0, up * 2)], 1.08, .22, 1.4, 6.6, .80, top=1.28)
    for i, a in enumerate(at): desk.look(max(a - .4, s.shots[-1][0] + .6), [spot(i + 1), spot(i)], 1.12, .10 * (-1) ** i, 1.5, 6.4, .80, top=1.30)
    if fall: desk.look(fall + .3, [stairs, spot(0)], 1.10, -.1, 1.5, 7, .86, top=1.3); s.shots[-1:] = s.shots[-1:] if s.shots[-1][0] > s.shots[-2][0] + .3 else [(s.shots[-2][0] + .5, *s.shots[-1][1:])]
    if d.get("label"): desk.tag("title", 0, -2.3, 4.8, high=.9, tilt=0)
    desk.look(max(s.end, s.shots[-1][0] + .8), [stairs, *([(spots[0][0] - 3.2, -.6, 0, spots[0][0], 0, 1.0)] if fall else [spot(n)]), *(["title"] if d.get("label") else [])], 1.07, .06, 1.5, 7.0, .90, top=1.28); sharpen(s, 0, 2.0)


SHOTS = {"play": (play, play_sheets, play_hold), "journey": (journey, journey_sheets, journey_hold), "together": (together, together_sheets, together_hold), "changed": (changed, changed_sheets, changed_hold), "thoughts": (thoughts, thoughts_sheets, thoughts_hold), "climb": (climb, climb_sheets, climb_hold)}
PAPERS = {**stage.PAPERS, **cutouts.PAPERS, "cut-puff": puff}
