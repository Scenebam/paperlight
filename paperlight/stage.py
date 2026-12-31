"""The paper stage: a cast of people, animals and things, each with somewhere to be, and what they do there, moment by moment. Everyone keeps to a spot of their own; whoever crosses the stage does it in front of the others."""
import math

import numpy as np

import cutouts
import puppets
import stock
from acts import clamp, ease
from case_kit import drop, hash_of, held, pop, swing, upright
from cutouts import BEASTS, BUILD, FINS, LOFTY, RIDES, SEATS, SMALL, THINGS, WINGS, arch, size_of
from lens import Item
from tally import texture

LIVING = (*BUILD, *BEASTS, *WINGS, *FINS); LOOKS = (*LIVING, *THINGS)
GOES = {"enter": 0, "leave": 0, "walk": 0, "run": 1, "chase": 1, "follow": 0, "drive": .5, "fly": 0, "swim": 0}
STILL = tuple(q for q in puppets.POSES if q not in ("leap", "drop", "hands")) + ("dance", "wait", "eat", "listen", "smile", "laugh", "sing", "wonder", "sulk")
MEETS = ("hug", "give", "hands", "talk", "take", "pet")   # done beside somebody
MAKES = ("open", "break", "burn", "glow", "grow", "shrink", "appear", "vanish", "rise", "set", "shake", "fall", "drop", "jump", "spin", "turn")
DOES = tuple(dict.fromkeys((*GOES, *STILL, *MEETS, *MAKES, "ride")))
MOODS = {"cry": "sad", "sulk": "sad", "smile": "happy", "laugh": "happy", "sing": "happy", "hug": "happy", "dance": "happy", "cheer": "happy", "wave": "happy", "play": "happy", "sleep": "shut", "pray": "shut", "tremble": "wonder", "shout": "wonder", "wonder": "wonder", "look_up": "wonder", "fall": "wonder", "drop": "wonder"}
AS = {"wait": "stand", "listen": "stand", "smile": "stand", "laugh": "cheer", "sing": "wave", "wonder": "think", "sulk": "cry", "talk": "stand", "pet": "work", "take": "give", "hands": "hands"}
MARK = {"sleep": "Z", "wonder": "?", "think": "?", "sing": "♪", "dance": "♪", "play": None, "hug": "♥", "shout": "!", "tremble": "!", "laugh": "♥"}
INHAND = {"key": .55, "letter": .46, "book": .52, "phone": .50, "cup": .42, "bread": .40, "apple": .36, "flower": .95, "umbrella": 1.9, "balloon toy": 1.9, "kite": 1.0, "guitar": 1.45, "sword": 1.5, "suitcase": .95, "bag": .85, "net": 1.3, "candle": .75, "photo": .52, "map": .68, "gift": .70, "box": .78, "cake": .72, "bottle": .62, "camera": .50, "coin": .34, "ring": .38, "heart": .60, "star": .60, "trophy": .80, "bear toy": .66, "crown": .42, "radio": .60, "bowl": .36, "jar": .55, "ball": .60, "shoes": .40, "broom": 2.0, "shovel": 1.8, "hammer": .62, "axe": 1.3, "basket": .72, "bucket": .74, "lantern": .78, "hat": .42, "drum": .74, "violin": .98, "bell": .46, "brush": .52, "pen": .44, "scissors": .46, "rope": .50, "feather": .56, "leaf": -.42, "seed": .24, "egg": .32, "nest": .46, "newspaper": .60, "medicine": .40, "mask": .46}
GRIP = {"suitcase": .44, "bag": .42, "umbrella": -.40, "balloon toy": -.47, "flower": -.40, "sword": .40, "candle": -.36, "net": -.42, "guitar": .05, "key": -.25, "bottle": -.1, "kite": -.3, "broom": .02, "shovel": .02, "axe": -.15, "hammer": -.30, "basket": .42, "bucket": .44, "lantern": .44, "bell": .40, "brush": .15, "pen": .1, "violin": .3, "feather": -.42, "leaf": -.42, "scissors": -.36}   # where the hand takes it, from its middle


def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)


def run_of(u, soft):
    """How far along a way one is: a short start, an even pace, a short stop."""
    soft = min(soft, .5); v = 1 / (1 - soft)
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return v * u * u / (2 * soft) if u < soft else 1 - v * (1 - u) ** 2 / (2 * soft) if u > 1 - soft else v * (u - soft / 2)


def fits(look): return size_of(look)[0] / 2 if look not in BUILD else BUILD[look][0] * .27


DROP = 3.5   # how high a thing hangs before it is let go


def plunge(u, gravity):
    """Free fall from there, as long as this gravity makes it, and two small bounces."""
    g = 20 * gravity; land = math.sqrt(2 * DROP / g)
    if u < land: return DROP - g * u * u / 2
    u -= land; v = g * land
    for _ in range(2):
        v *= .3; long = 2 * v / g
        if u < long: return v * u - g * u * u / 2
        u -= long
    return 0.0


class Player:
    """One of the cast. What happens to it is written down as it is told, and read back for any moment."""
    def __init__(self, s, key, a, x=0.0, y=0.0, face=1, k=1.0):
        k *= .55 if a.get("young") and a["look"] not in BUILD else 1
        self.s, self.key, self.a, self.look, self.k = s, key, {"seed": hash_of(a.get("name") or a["look"]) // 11 % 9973, **{q: v for q, v in a.items() if v is not None}}, a["look"], k; self.home = (x, y); self.legs, self.poses, self.faces, self.holds, self.moods, self.does, self.shown = [], [(-99, "stand", None)], [(-99, face)], [(-99, None)], [(-99, "calm")], [], []
        self.over = []; self.card = 0; self.alive = self.look in LIVING; self.person = self.look in BUILD; self.free = -99; self.r = fits(self.look) * k; self.H = size_of(self.look)[1] * k; self.high = 3.0 if self.look in LOFTY and not a.get("low") else 0; self.on = None; self.table = 0; self.veil = None; self.where_ = None

    # what is written down

    def spot(self): return self.legs[-1][3] if self.legs else self.home
    def go(self, t, to, fast=0.0, pace=None, bow=0.0):
        """Set off for a place; returns when it is reached."""
        at = self.spot(); far = math.hypot(to[0] - at[0], to[1] - at[1])
        if far < .08: return t
        v = pace or (1.95 + 2.5 * fast) * (self.H / 3 if self.alive and self.person else max(min(self.H / 1.6, 1.6), .7)) ** .5; long = max(far / v + .25, .45); self.on = None; self.legs.append((t, t + long, at, to, fast, bow)); self.pose(t, "stand")
        if abs(to[0] - at[0]) > .05: self.turn(t - .12, 1 if to[0] > at[0] else -1)
        return t + long

    def pose(self, t, name, seat=None):
        if self.on and self.person and seat is None and self.poses[-1][2] is not None and not name.startswith("sit") and name not in ("lie", "sleep"): seat, name = self.poses[-1][2], puppets.seated(name)   # whoever sits does it sitting
        self.poses.append((t, name, seat))
    def turn(self, t, way):
        if self.faces[-1][1] != way: self.faces.append((t, way))
    def mood(self, t, q): self.moods.append((t, q))
    def hold(self, t, look): self.holds.append((t, look))

    # and read back

    @staticmethod
    def last(lot, t):
        i = 0
        for k, q in enumerate(lot):
            if q[0] <= t: i = k
        return i

    def at(self, t):
        """Where it is, how far it has come, how much it is moving, and how fast."""
        p, far = self.home, 0.0
        for t0, t1, a, b, fast, bow in self.legs:
            if t < t0: break
            long = math.hypot(b[0] - a[0], b[1] - a[1]); u = run_of((t - t0) / (t1 - t0), .22 / (t1 - t0)); p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + bow * math.sin(math.pi * u)); far += long * u
            if t < t1: return p, far, min(smooth((t - t0) / .24), smooth((t1 - t) / .24)), fast
        return p, far, 0.0, 0.0

    def facing(self, t):
        i = self.last(self.faces, t); t0, way = self.faces[i]
        return way if not i else self.faces[i - 1][1] + (way - self.faces[i - 1][1]) * ease((t - t0) / .28)

    def posed(self, t):
        i = self.last(self.poses, t); t0, name, seat = self.poses[i]; now = puppets.alive(name, t, self.a["seed"] % 7)
        if i and t - t0 < .5: u = ease((t - t0) / .5); _, was, old = self.poses[i - 1]; return puppets.between(puppets.alive(was, t, self.a["seed"] % 7), now, u), seat if seat is not None else old, name
        return now, seat, name

    def grown(self, t):
        """How large it is now, for what grows, shrinks, appears and goes."""
        k = 1.0
        for t0, what in self.does:
            u = (t - t0)
            if what == "appear": k *= pop(u, .5) if u > 0 else 0
            elif what == "vanish": k *= 1 - ease(u / .4)
            elif what == "grow": k *= .30 + .70 * ease(u / 2.2) + (.03 * math.sin(u * 7) if 0 < u < 2.2 else 0)
            elif what == "shrink": k *= 1 - .6 * ease(u / 1.8)
        return max(k, 0)

    def items(self, t):
        id = self.s.id; (x, y), far, go, fast = self.at(t); f = self.facing(t); k = self.grown(t)
        if k < .02 or self.shown and t < self.shown[0]: self.where_ = None; return []
        z = self.high + self.raised(t, x); rz = 0.0; key = self.key; dark = self.veil and t < self.veil + .16
        if self.veil and abs(t - self.veil - .16) < .16: f = f * abs(t - self.veil - .16) / .16   # it turns over, and is seen
        for t0, what in self.does:
            u = t - t0
            if u < 0: continue
            if what == "jump": h = .55 * self.H * self.k; z += drop_up(u, h)
            elif what == "shake" and u < 1.6: x += .06 * math.sin(u * 44) * (1 - u / 1.6); rz += .035 * math.sin(u * 51) * (1 - u / 1.6)
            elif what == "spin" and u < 1.6: f = f * math.cos(math.tau * 2 * ease(u / 1.6)) or .04
            elif what == "rise": z += -4.5 * (1 - ease(u / 2.4)) if u < 2.4 else 0
            elif what == "set": z -= 4.5 * ease(u / 2.4)
            elif what == "drop" and not self.person: z += plunge(u, (self.s.b.get("set") or {}).get("gravity", 1.0))
            elif what == "fall" and not self.person: rz += -math.pi / 2 * (min(1.45 * u * u, 1) if u < .83 else 1 - .10 * abs(math.sin((u - .83) * 9)) * math.exp(-4 * (u - .83))) * (1 if f >= 0 else -1)
        if not self.person and any(w == "drop" and t < q for q, w in self.does): z += DROP   # held up until it is let go
        if any(w == "rise" for _, w in self.does) and t < min(q for q, w in self.does if w == "rise"): self.where_ = None; return []
        m = upright(x, y, z, .06, k=self.k * k); key = f"{key}:dark" if dark else key; a = self.a
        if self.look in RIDES and go: m = held(m, y=.03 * abs(math.sin(far * 5)) if self.look not in ("boat", "ship") else 0, rz=(.02 * math.sin(far * 6) if self.look not in ("boat", "ship") else .05 * math.sin(t * 1.8)))
        elif self.look in ("boat", "ship"): m = held(m, y=.05 * math.sin(t * 1.4), rz=.035 * math.sin(t * 1.1))
        elif self.look in LOFTY and self.high: m = held(m, x=.10 * math.sin(t * .8), y=.12 * math.sin(t * 1.3), rz=.03 * math.sin(t * .9))
        if self.person:
            p, seat, name = self.posed(t)
            if go: w = puppets.walking(far / (self.k * k), BUILD[self.look][0], fast); h = self.holds[self.last(self.holds, t)][1]; w.update({q: .55 * p[q] + .45 * w[q] for q in ("sn", "en")} if h else {}); p = puppets.between(p, w, go)
            mood = self.moods[self.last(self.moods, t)][1]; blink = (t + self.a["seed"] % 5) % 3.7 < .13 and mood != "sad"; h = self.holds[self.last(self.holds, t)][1]; holding = None
            if h: hh = INHAND.get(h, .6); hw = size_of(h)[0] / size_of(h)[1] * hh; holding = (texture(id, f"held-{h}"), hw, hh, GRIP.get(h, -.12))
            made, tip = puppets.human(id, key, a, m, p, f, "shut" if blink else mood, holding, seat=seat); self.where_ = (x, y, z + tip[2] * k * self.k); self.hand = (x + tip[0] * k * self.k, y - .05, z + tip[1] * k * self.k); return made
        if self.look in BEASTS: made, top = puppets.beast(id, key, a, m, t, far / (self.k * k), go * (1 + fast), f, {"wait": "stand", "read": "stand"}.get(self.poses[self.last(self.poses, t)][1], self.poses[self.last(self.poses, t)][1]))
        elif self.look in WINGS:
            fly = max(go, 0) if self.look not in ("bee", "butterfly") else 1; up = self.flying(t); m = held(m, y=1.9 * up + .10 * math.sin(t * 3) * up + (1.3 if self.look in ("bee", "butterfly") else 0)); made, top = puppets.bird(id, key, a, m, t, max(up, fly if self.look in ("bee", "butterfly") else 0), far, go * (1 - up), f, self.poses[self.last(self.poses, t)][1]); z += 1.9 * up
        elif self.look in FINS: m = held(m, y=.9 + .14 * math.sin(t * 1.2)) if self.s.b.get("ground") in ("undersea", "sea", "lake") else m; made, top = puppets.fish(id, key, a, m, t, far, go, f)
        else: self.where_ = (x, y, z + self.H * k); return self.object(id, key, m, t, f, rz)
        self.where_ = (x, y, z + self.H * k * .8); self.hand = (x + top[0], y, z + top[1]); return made

    def raised(self, t, x):
        """How high the bridge underfoot is."""
        return next((q.H * q.k * .72 * arch((x - q.home[0]) / (2 * q.r) + .5) for t0, t1, q in self.over if t0 <= t <= t1), 0.0)

    def flying(self, t):
        u = 0.0
        for t0, what in self.does:
            if what == "fly": u = ease((t - t0) / .8)
            elif what == "land": u = 1 - ease((t - t0) / .8) if t > t0 else u
        return u

    def object(self, id, key, m, t, f, rz):
        """A thing, whole, opened, broken or on fire."""
        w, h = size_of(self.look); tex = texture(id, key); up = {q: t - t0 for t0, q in self.does if t >= t0 and q in ("open", "break", "burn", "glow")}; flip = (0, 0, 1, 1) if f >= 0 else (1, 0, -1, 1); made = []; whole = lambda **more: puppets.sheet(tex, m, w, h, (0, 0, 0), -h / 2, 0, rz, f, **more)
        if "glow" in up or "open" in up: made.append(Item(texture(id, "glow"), w=max(w, h) * 2.4, h=max(w, h) * 2.4, basis=held(m, y=h * .5, z=-.10), fibre=0, gloss=0, shadow=False, order=-1.5)); u = ease((up.get("glow", up.get("open", 0))) / .9); made[-1].w *= u * (1 + .04 * math.sin(t * 5)) + .001; made[-1].h = made[-1].w
        if "open" in up:
            a = 1.9 * ease(up["open"] / 1.1) - .08 * swing(up["open"] - 1.0, 1, 11, 4) * (up["open"] > 1.0)
            if self.look in ("door", "wardrobe", "window", "fridge"):   # swings on its left edge, and there is light behind it
                made.append(Item(texture(id, "lit"), w=w * .86, h=h * .93, basis=held(m, y=h * .465, z=-.03), fibre=.1, shadow=False)); hinge = held(held(m, x=-w * .43, y=h * .5, z=.02), ry=-a); return [*made, Item(tex, w=w * .86, h=h, basis=held(hinge, x=w * .43), uv=(.07, 0, .86, 1), fibre=.35)]
            if self.look in ("chest", "box", "gift", "suitcase", "book", "letter"):   # the lid goes back
                cut = {"chest": .46, "box": .27, "gift": .44, "suitcase": .22, "letter": .5, "book": .5}[self.look]; hinge = held(held(m, y=h * (1 - cut)), rx=-a * .9); return [*made, Item(tex, w=w, h=h * (1 - cut), basis=held(m, y=h * (1 - cut) / 2), uv=(0, cut, 1, 1 - cut), fibre=.35), Item(tex, w=w, h=h * cut, basis=held(hinge, y=h * cut / 2), uv=(0, 0, 1, cut), fibre=.35)]
        if "break" in up:
            u = up["break"]; v = min(u, .62); return [Item(tex, w=w / 2, h=h, basis=held(held(m, x=q * (w / 4 + .9 * v), y=h / 2 + 1.5 * v - 3.6 * v * v if u < .62 else h * .30, z=.02 * q), rz=-q * 1.35 * min(u / .62, 1)), uv=(0, 0, .5, 1) if q < 0 else (.5, 0, .5, 1), fibre=.5) for q in (-1, 1)]
        made.append(whole())
        if "burn" in up:
            for i, x in enumerate((-.3, .05, .34)): u = ease((up["burn"] - .25 * i) / 1.2) * (1 + .12 * math.sin(t * 11 + i * 2)); made.append(Item(texture(id, "flame"), w=h * .52 * u + .001, h=h * .62 * u + .001, basis=held(held(m, x=x * w, y=h * (.25 + .16 * (i % 2)) + h * .31 * u, z=.06 + .02 * i), rz=.10 * math.sin(t * 7 + i)), fibre=.2))
        return made

    def papers(self):
        id = self.s.id if not isinstance(self.s, dict) else self.s["id"]; made = {}
        for key, more in ((self.key, {}), (f"{self.key}:dark", {"shade": True})) if self.a.get("hidden") else ((self.key, {}),):
            a = {**self.a, **more}; got = puppets.wears(id, key, a) if self.alive else puppets.paper(id, key, self.look); made |= {k: (kind, {**q, **more}) for k, (kind, q) in got.items()}
        return made


def drop_up(u, h):
    """Off the ground and back: a leap to height h, and one small bounce."""
    v = math.sqrt(2 * 17 * h); long = 2 * v / 17
    if u < long: return u * (v - 17 * u / 2)
    return 0.0


# --- papers that go with them

def glow(a, seed):
    n = 520; y, x = np.mgrid[:n, :n].astype("f4") - n / 2 + .5; r = np.hypot(x, y) / (n / 2); q = np.arctan2(y, x); ray = .72 + .28 * np.clip(np.sin(q * 14 + .6 * np.sin(q * 3 + seed)) * 2, -1, 1); m = np.clip(1 - r, 0, 1) ** 1.5 * ray * .80; return stock.pack(np.ones((n, n, 3), "f4") * np.array(a.get("ink", (255, 226, 150)), "f4") / 255, m)


def mark(a, seed):
    """A sign over somebody's head, cut from paper: what they feel, or want to know."""
    w = 260; text = a["text"]
    if text == "♥":
        y, x = np.mgrid[:w, :w].astype("f4"); u, v = (x / w - .5) * 2.5, (.56 - y / w) * 2.5; cut = ((u * u + v * v - 1) ** 3 - u * u * v ** 3 < 0).astype("f4")
    elif text == "♪": cut = stock.letters(w, w, lambda d: (d.ellipse((50, 150, 126, 212), fill=255), d.rectangle((106, 40, 126, 180), fill=255), d.polygon(((106, 40), (200, 66), (196, 118), (126, 90)), fill=255)))
    else: cut = stock.letters(w, w, lambda d: d.text((w / 2, w / 2), text, fill=255, font=stock.font("AbrilFatface", 240), anchor="mm"))
    rim = np.clip(stock.cv2.dilate(cut, np.ones((19, 19), "u1")), 0, 1); rim = np.clip((stock.cv2.GaussianBlur(rim, (0, 0), 3) - .5) * 4 + .5, 0, 1); c = stock.paper(w, w, a["tint"], seed, .5) * cut[..., None] + stock.paper(w, w, "bone", seed + 1, .3) * (1 - cut[..., None]); return stock.pack(c, rim)


PAPERS = {"cut-glow": glow, "cut-mark": mark}


def extras(id, marks=()):
    made = {texture(id, "glow"): ("cut-glow", {}), texture(id, "lit"): ("case-plain", {"tint": (255, 232, 168)}), texture(id, "flame"): ("cut-thing", {"look": "fire"})}
    return made | {texture(id, f"mark-{q}"): ("cut-mark", {"text": q, "tint": {"♥": "oxblood", "!": "oxblood", "?": "navy", "Z": "teal"}.get(q, "charcoal")}) for q in marks}


def place(rows, half, gap=.34):
    """Give each its own piece of the floor, in the order given, and centre them. Returns x for each."""
    wide = sum(2 * r for r in rows) + gap * (len(rows) - 1); x = -wide / 2; made = []
    if wide < 2 * half and len(rows) > 1: gap += min((2 * half - wide) / (len(rows) + 1), 1.3); wide = sum(2 * r for r in rows) + gap * (len(rows) - 1); x = -wide / 2
    for r in rows: made.append(x + r); x += 2 * r + gap
    return made
