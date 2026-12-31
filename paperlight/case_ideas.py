"""How things work and why they happen: causes geared together, what lies beneath, who hangs from whom, a loop that feeds itself, a road that parts, a thing that spreads, two sides pulling, the front pages, two things held side by side."""
import functools
import math
import random

import numpy as np

import fit
import stock
from acts import clamp, ease, out
from case_kit import Desk, after, block, common, disc, drop, hash_of, held, landing, pop, spaced, swing, upright
from case_money import label
from case_scheme import TINTS, crowd_sheets
from lens import Item, tube
from tally import prism, texture

READ = 1.8


def plain(b, **tints): return {texture(b["id"], k): ("case-plain", {"tint": v}) for k, v in tints.items()}


def person(id, key, x, y, z, h, lean=0.0, back=.12):
    """A paper person on their feet at x, leaning to one side by `lean`."""
    return Item(texture(id, key), w=h * .484, h=h, basis=held(held(upright(x, y, z, back), rz=lean), y=h / 2), fibre=.4)


def sharpen(s, y, z):
    """Keep the camera focused on what stands at (y, z), wherever it is looked at from."""
    s.shots[:] = [(*q[:6], (z - getattr(s, "lift", 0.0)) * math.cos(q[4]) - (y - q[2]) * math.sin(q[4])) for q in s.shots]


def turned(cue_key, least): return lambda b, said, start, at: after(b, cue_key, said, start, at[-1] + least) if b[b["shot"]].get(cue_key) else None


# --- gears: each thing sets the next one going

TOOTH, WHEELS, SPEED = .115, (18, 12, 15, 10, 14), .95


@functools.lru_cache(None)
def gear(n):
    """A cog cut from board: a disc and its teeth, n of them, on a pitch that fits every other cog."""
    r = n * TOOTH; parts = [prism([((r - .13) * math.cos(a * math.tau / 60), (r - .13) * math.sin(a * math.tau / 60)) for a in range(60)], .22)]; pitch = math.tau / n
    for k in range(n):
        a = k * pitch; p = lambda q, f: (q * math.cos(a + f * pitch), q * math.sin(a + f * pitch)); parts.append(prism([p(r - .17, -.27), p(r + .13, -.13), p(r + .13, .13), p(r - .17, .27)], .22))
    return tuple(np.concatenate([q[i] for q in parts]) for i in range(3))


def gears_times(b, said, start): at = spaced(b["gears"]["wheels"], said, start, 1.3, .35); return at, turned("jam_cue", 1.2)(b, said, start, at)


def gears_hold(b, said, start): at, jam = gears_times(b, said, start); return (jam or at[-1]) + 1.2 + READ


def gears_sheets(b):
    jobs = common(b) | plain(b, hub="bone", knob="charcoal")
    for i, q in enumerate(b["gears"]["wheels"]): jobs |= label(b, f"wheel{i}", q) | plain(b, **{f"cog{i}": TINTS[(i + hash_of(b["id"])) % 6]})
    return jobs


def meshed(places, counts, first):
    """How far every cog is turned when the first is turned by `first`: a tooth of each always lies in a gap of the next."""
    made = [first]
    for (a, na), (b, nb) in zip(zip(places, counts), zip(places[1:], counts[1:])):
        f = math.atan2(b[1] - a[1], b[0] - a[0]); made.append(f + math.pi - math.tau / nb * (.5 - na * (f - made[-1]) / math.tau))
    return made


def gears(s):
    b, d = s.b, s.b["gears"]; rows = d["wheels"]; n = len(rows); at, jam = gears_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); counts = WHEELS[:n]; radius = [c * TOOTH for c in counts]; places = [(0.0, 0.0)]; way = 1 if hash_of(s.id) % 2 else -1
    for i in range(1, n): far = radius[i - 1] + radius[i]; a = .42 * way * (-1) ** i; a = a if not tall else -math.pi / 2 + a * 1.5; places.append((places[-1][0] + far * math.cos(a), places[-1][1] + far * math.sin(a)))
    mid = [(max(p[k] for p in places) + min(p[k] for p in places)) / 2 for k in (0, 1)]; places = [(x - mid[0], y - mid[1]) for x, y in places]; go = at[0] + .7
    def angle(t):
        v = lambda t: 0 if t < go else SPEED * ((t - go) - .5 * (1 - math.exp(-2 * (t - go))))   # it takes a moment to get going
        return v(t) if not jam or t < jam else v(jam) + .05 * math.exp(-5 * (t - jam)) * math.sin(38 * (t - jam))
    def items(t):
        made = []; all_ = meshed(places, counts, angle(t))
        for i, ((x, y), a) in enumerate(zip(places, all_)):
            if t < at[i] - .3: continue
            z = .17 + drop(t - at[i] + .3, 2.6); wob = .10 * swing(t - at[i] - .25, 1, 16, 6) if t > at[i] + .25 else .1
            if jam and t > jam: x += .03 * math.exp(-4 * (t - jam)) * math.sin(47 * t + i)
            m = held(np.eye(4), x, y, z, rx=wob); made += [Item(texture(s.id, f"cog{i}"), mesh=gear(counts[i]), basis=held(m, rz=a), fibre=.6), Item(texture(s.id, "hub"), mesh=disc(round(radius[i] * .62, 2), .06, 40), basis=held(m, z=.14), fibre=.5)]
            if i == 0: made.append(Item(texture(s.id, "knob"), mesh=disc(.20, .42, 20), basis=held(held(m, rz=a), x=radius[0] * .80, z=.28), fibre=.3))
        return made
    s.extra.append(items); names = [f"wheel{i}" for i in range(n)]; box = lambda i: (places[i][0] - radius[i], places[i][1] - radius[i], 0, places[i][0] + radius[i], places[i][1] + radius[i], .4)
    for i, (x, y) in enumerate(places): desk.tag(f"wheel{i}", x, y, max(1.75 * radius[i], 2.5), at[i] + .15, high=1.15, z=.45, tilt=.02); desk.boom(at[i] - .3 + landing(2.6), .5, "thud", .7)
    s.sounds += [(go + k * math.tau / SPEED / 9, "tap", .22) for k in range(int(((jam or s.end) - go) * SPEED * 9 / math.tau))]
    if jam: k = max(n - 2, 0); q = [(places[k][j] * radius[k + 1] + places[k + 1][j] * radius[k]) / (radius[k] + radius[k + 1]) for j in (0, 1)]; desk.burst(jam, *q, .7, 2.6); desk.bits(jam, *q, .4, 14, 3.4, 5.0, .20); desk.boom(jam, 1.0, "clack", 1.0)
    if d.get("label"): desk.tag("title", 0, min(p[1] - q for p, q in zip(places, radius)) - .9, 5.0, high=1.0)
    desk.look(s.start, [box(0), box(min(1, n - 1))], .30, -.10, .4, 7.0)
    for i in range(1, n): desk.look(max(at[i] - .1, s.shots[-1][0] + .35), [box(k) for k in range(max(0, i - 1), i + 1)] if i < n - 1 else [box(k) for k in range(n)], .30, .08 * (-1) ** i, .4)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), [*(box(k) for k in range(n)), *names, "title"], .24, .05, .4)


# --- layers: what lies beneath

def layers_times(b, said, start): return spaced(b["layers"]["sheets"], said, start, 1.7, .1)


def layers_hold(b, said, start): return layers_times(b, said, start)[-1] + 1.3 + READ


def layers_sheets(b):
    jobs = common(b); rows = b["layers"]["sheets"]; big = max(len(q["label"]) for q in rows)
    for i, q in enumerate(rows): jobs[texture(b["id"], f"sheet{i}")] = ("idea-sheet", {"name": q["label"], "amount": q.get("display"), "tint": ("bone", "sage", "mustard", "teal", "charcoal")[i if i < len(rows) - 1 else 4], "tall": bool(b.get("shape", 1.8) < .8), "deep": i, "big": big}); jobs[texture(b["id"], f"was{i}")] = ("caption", {"text": q["label"]})
    return jobs


def layer(a, seed):
    """One sheet of the pile: its name large across it, and the further down it lies the closer its ruled lines."""
    w, h = (1000, 1250) if a["tall"] else (1500, 850); pale = a["tint"] in ("teal", "charcoal"); c = stock.paper(w, h, a["tint"], seed, .7); step = 74 - 12 * a["deep"]; face = "AbrilFatface"; words = a["name"].split(); rows = [""]
    for q in words: rows = [*rows[:-1], (rows[-1] + " " + q).strip()] if len(rows[-1] + q) < (11 if a["tall"] else 17) or not rows[-1] else [*rows, q]
    size = min(stock.fit(q, face, w * .80, 190).size for q in rows); f = stock.font(face, size); lead = size * 1.12; top = h / 2 - lead * (len(rows) - 1) / 2 - (70 if a.get("amount") else 0)
    rules = stock.letters(w, h, lambda d: [d.line((0, y, w, y + 14 * math.sin(y)), fill=70, width=3) for y in range(30, h, step)])
    text = stock.letters(w, h, lambda d: ([d.text((w / 2, top + i * lead), q, fill=255, font=f, anchor="mm") for i, q in enumerate(rows)], a.get("amount") and d.text((w / 2, top + len(rows) * lead + 30), a["amount"], fill=235, font=stock.fit(a["amount"], "LibreCaslonText-Bold", w * .8, 110), anchor="mm")))
    ink = np.array((236, 226, 200) if pale else stock.INK, "f4") / 255
    for m, k in ((rules, .5), (text, .93)): c = c * (1 - k * m[..., None]) + ink * k * m[..., None] if pale else stock.mark(c, m, stock.INK, k, seed)
    return stock.tear(c, seed, "tblr", .8)


def layers(s):
    b, d = s.b, s.b["layers"]; rows = d["sheets"]; n = len(rows); at = layers_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); side = 1 if hash_of(s.id) % 2 else -1; r = random.Random(hash_of(s.id)); lean = [r.uniform(-.045, .045) for _ in rows]; W = 6.6 if tall else 9.4; cx = 0 if tall or n < 2 else 1.7; long = 1.15
    size = [(W, W / s.k.aspect[texture(s.id, f"sheet{i}")]) for i in range(n)]; H = max(h for _, h in size)
    def items(t):
        made = []
        for i in reversed(range(n)):
            u = clamp((t - at[i + 1] + .25) / long) if i + 1 < n else 0
            if u >= 1: continue
            w, h = size[i]; q = Item(texture(s.id, f"sheet{i}"), w=w, h=h, x=cx + .10 * math.sin(i * 2.1), y=.08 * math.cos(i * 1.7), z=.05 + .07 * (n - i), rz=lean[i], fibre=.7, grid=(70, 30))
            if u: e = ease(u) * .6 + u * .4; m = w / 2; q.curl = ((-side * (m - .1 - e * (w + 2.0)), 0, -side, 0, .42, 3.6),); q.x += side * ease((u - .72) / .28) * 7; q.z += .1
            elif i + 1 < n and t > at[i + 1] - .9: k = ease((t - at[i + 1] + .9) / .65); q.curl = ((-side * (w / 2 - .1 - .55 * k), 0, -side, 0, .30, 1.5),)   # an edge comes up first
            made.append(q)
        return made
    s.extra.append(items); s.sounds += [(a - .2, "unroll", .9) for a in at[1:]]; names = []
    for i in range(n - 1):   # what has been lifted away is not forgotten
        a = at[i + 1] + .75; names.append(f"was{i}")
        if tall: desk.tag(f"was{i}", (i % 2 - .5) * 3.4 if n > 2 else 0, -H / 2 - .9 - 1.15 * (i // 2), 3.1, a, high=.85)
        else: desk.tag(f"was{i}", cx - W / 2 - 2.2, H / 2 - .8 - 1.35 * i, 3.4, a, high=.95)
    if d.get("label"): desk.tag("title", cx, H / 2 + .8, 5.0, high=.95)
    box = (cx - W / 2, -H / 2, 0, cx + W / 2, H / 2, .3); desk.look(s.start, [box], .22, -.10 * side, .3, 8.0)
    for i in range(1, n): desk.look(max(at[i] - .3, s.shots[-1][0] + .35), [box, *names[:i]], .22 + .05 * (i % 2), .10 * side * (-1) ** i, .3, 8.0)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), [box, *names, "title"], .18, .05 * side, .3)


# --- the mobile: who hangs from whom

def mobile_times(b, said, start): at = spaced(b["mobile"]["parts"], said, start, .95, 1.0); return at, turned("cut_cue", 1.3)(b, said, start, at)


def mobile_hold(b, said, start): at, cut = mobile_times(b, said, start); return (cut + 1.6 if cut else at[-1] + 1.0) + READ


def mobile_sheets(b):
    d = b["mobile"]; jobs = common(b) | plain(b, bar="charcoal") | label(b, "top", d["top"])
    for i, q in enumerate(d["parts"]): jobs |= label(b, f"part{i}", q)
    return jobs


def mobile(s):
    b, d = s.b, s.b["mobile"]; rows = d["parts"]; n = len(rows); at, cut = mobile_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.0); gap = min(3.4 if n < 3 else 2.7, 14 / n) if not tall else min(2.6, 7.2 / n); y = 1.0; ladder = 2 if n > 2 else 1; ladder = 3 if tall and n > 4 else ladder; drops = [.8 + 1.8 * (i % ladder) for i in range(n)]
    top = 1.8 + 1.8 * (ladder - 1) + 2.0; spots = [(i - (n - 1) / 2) * gap for i in range(n)]; half = max(abs(spots[0]), .8) + .25; gone = next((i for i, q in enumerate(rows) if q["label"] == d.get("cut")), n - 1); order = sorted(range(n), key=lambda i: at[i]); cards = {}
    for key, wide, high in (("top", 6.0, 1.9), *((f"part{i}", (gap * ladder - .25) if ladder > 1 else gap - .25, 1.55) for i in range(n))):
        a = s.k.aspect[texture(s.id, key)]; w = min(wide, high * a, 4.6 if key != "top" else 9); cards[key] = (w, w / a)
    weigh = [q / half for q in spots]; settle = lambda u: 1 - math.exp(-1.7 * u) * math.cos(4.6 * u) if u > 0 else 0   # every new weight tips it, and it swings until it is level again with what it then holds
    def tilt(t): v = sum(.16 * weigh[i] * settle(t - at[i] - .25) for i in range(n)); return v - (.16 * weigh[gone] * settle(t - cut) if cut else 0) + .015 * math.sin(t * 1.1)
    up = top + .55 + cards["top"][1]
    def items(t):
        a = tilt(t); sway = .03 * math.sin(t * .8); m = held(upright(sway, y, top, 0), rz=-a); w, h = cards["top"]
        made = [Item("thread", mesh=tube([(0, y, up + 9), (sway * .7, y, up - .05)], .025), fibre=0), Item("thread", mesh=tube([(sway, y, top + .5), (sway, y, top)], .025), fibre=0), Item(texture(s.id, "top"), w=w, h=h, basis=held(upright(sway, y - .05, top + .5, 0), y=h / 2), fibre=.5), Item(texture(s.id, "bar"), mesh=block(round(2 * half, 2), .13, .13), basis=held(m), fibre=.4)]
        for i in range(n):
            if t < at[i]: continue
            u = t - at[i]; e = (m @ np.array([spots[i], 0, .06, 1]))[:3]; w, h = cards[f"part{i}"]; swung = .34 * math.exp(-1.5 * u) * math.sin(5.0 * u + 1.2) + .02 * math.sin(t * 1.3 + i); long = drops[i] * ease(u / .4); falls = cut and i == gone and t > cut
            if falls:
                v = t - cut; z = drop(v, max(e[2] - long - h, .1)); lay = ease((v - landing(max(e[2] - long - h, .1))) / .35) if v > landing(max(e[2] - long - h, .1)) else 0; g = np.linspace(0, 1, 8); made.append(Item("thread", mesh=tube(np.column_stack([e[0] + .10 * np.sin(g * 5 + 9 * v) * g, np.full(8, e[1]), e[2] - .5 * g]), .022), fibre=0))
                made.append(Item(texture(s.id, f"part{i}"), w=w, h=h, basis=held(upright(e[0], e[1] - .3 * lay, z + .04, 1.35 * lay), y=h / 2, rz=.12 * lay), fibre=.5)); continue
            p = (e[0] + long * math.sin(swung), e[1], e[2] - long * math.cos(swung)); made += [Item("thread", mesh=tube([tuple(e), p], .022), fibre=0), Item(texture(s.id, f"part{i}"), w=w, h=h, basis=held(upright(p[0], p[1] - .03, p[2], 0), y=-h / 2, rz=swung * .6), fibre=.5)]
        return made
    s.extra.append(items); s.sounds += [(a + .1, "flap", .5) for a in at]; low = min(top - drops[i] - cards[f"part{i}"][1] for i in range(n)); full = (-half - .9, y - .3, 0 if cut else max(low - .5, 0), half + .9, y, up + .3)
    if cut: s.sounds += [(cut, "flick", 1.0), (cut + landing(max(top - drops[gone] - 1, .1)), "slap", .9)]; s.jolts.append((cut + landing(max(top - drops[gone] - 1, .1)), .5))
    if d.get("label"): desk.tag("title", 0, y - 2.0, 5.0, high=.95)
    w = cards["top"][0]; desk.look(s.start, [(-w * .8, y, top - 1.5, w * .8, y, up + .2)], .98, -.14, 2.5, 7.0); desk.look(max(at[0] - .2, s.start + .4), [full], 1.0, .06, 2.5)
    if cut: desk.look(max(cut - .2, s.shots[-1][0] + .4), [full], .96, -.08, 2.0)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), [full, "title"], .94, .06, 2.0); sharpen(s, y, top - 1.2)


# --- the loop: each step feeds the next, faster every time round

def cycle_times(b, said, start): at = spaced(b["cycle"]["steps"], said, start, 1.05, .45); return at, turned("break_cue", 1.8)(b, said, start, at)


def cycle_hold(b, said, start): at, off = cycle_times(b, said, start); return (off + .9 if off else at[-1] + 2.4) + READ


def cycle_sheets(b):
    jobs = common(b) | plain(b, ball="oxblood")
    for i, q in enumerate(b["cycle"]["steps"]): jobs |= label(b, f"step{i}", q) | plain(b, **{f"pad{i}": TINTS[(i + 1 + hash_of(b["id"])) % 6]})
    return jobs


def cycle(s):
    b, d = s.b, s.b["cycle"]; rows = d["steps"]; n = len(rows); at, off = cycle_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); rx, ry = (2.7, 3.7) if tall else (4.3, 2.3); turn_ = lambda i: math.pi / 2 - math.tau * i / n; spot = lambda a: (rx * math.cos(a), ry * math.sin(a)); first = 1.15 if n < 5 else .95
    def along(t):
        """How many steps it has made: it waits for each to be named, then goes round and round by itself, quicker each time."""
        t = min(t, off) if off else t
        for i in range(1, n):
            if t < at[i]: return i - 1 + ease((t - at[i] + .75) / .75)
        u = t - at[-1] - .35; return n - 1 + (max(u, 0) / first + .22 * max(u, 0) ** 2 if u > 0 else 0)
    def items(t):
        made = []; k = along(t)
        for i in range(n):
            if t < at[i] - .1: continue
            x, y = spot(turn_(i)); near = min(abs((k - i + n / 2) % n - n / 2), 1); g = pop(t - at[i] + .1); made.append(Item(texture(s.id, f"pad{i}"), mesh=disc(1.12, .16, 40), basis=held(np.eye(4), x, y, .09 + .16 * near * 1.0, rx=0) @ np.diag([max(g, .02)] * 2 + [1, 1]), fibre=.6))
        if t < at[0] + .1: return made
        a = turn_(k); x, y = spot(a); z = .72
        if off and t > off:   # let go, it leaves along the way it was heading, clear over whatever is written there
            v = t - off; vx, vy = rx * math.sin(a), -ry * math.cos(a); q = math.hypot(vx, vy); x, y, z = x + vx / q * 9 * v, y + vy / q * 9 * v, max(.44, .72 + 6.4 * v - 8.5 * v * v)
        made.append(Item(texture(s.id, "ball"), mesh=marble(), basis=held(np.eye(4), x, y, z, rz=a, rx=-3.2 * k), gloss=.5, fibre=.1)); return made
    s.extra.append(items); names = [f"step{i}" for i in range(n)]; ring = [spot(math.pi / 2 - q) for q in np.linspace(0, math.tau, 90)]; m = 90 // n
    for i in range(n):
        x, y = spot(turn_(i)); hi = 1.0; put = 1.75 if y >= -.1 else -1.75
        desk.tag(f"step{i}", x + (0 if tall else math.copysign(min(abs(x), .9), x)), y + put, 3.1 if tall else 4.2 if n < 5 else 3.6, at[i] + .1, high=hi)
        part = ring[i * m:(i + 1) * m + 1] if i < n - 1 else ring[i * m:]; go = at[i + 1] - .75 if i + 1 < n else at[-1] + .35; desk.trace(part, go, go + (.75 if i + 1 < n else first)); s.sounds.append((at[i], "tap", .6))
    k = n; t = at[-1]
    while t < min(off or s.end, s.end) and k < n * 9:
        t += .02
        if along(t) >= k: s.sounds.append((t, "tap", .4)); k += 1
    if off: desk.boom(off, .7, "whoosh", 1.0); desk.burst(off, *spot(turn_(along(off))), .5, 2.2)
    if d.get("label"): desk.tag("title", 0, 0, 2 * rx - 3.4, high=1.1)
    body = (-rx - 1.2, -ry - 1.2, 0, rx + 1.2, ry + 1.2, .6); x, y = spot(turn_(0)); desk.look(s.start, [(x - 2.4, y - 1.4, 0, x + 2.4, y + 1.0, .6), "step0"], .30, -.08, .4, 7.0); desk.look(max(at[min(1, n - 1)] - .5, s.start + .5), [body, *names], .30, .06, .4); desk.look(max(s.end + .1, s.shots[-1][0] + .5), [body, *names, "title"], .22, -.04, .4)


@functools.lru_cache(None)
def marble():
    from lens import lathe
    return lathe([(max(math.cos(q) * .44, .001), math.sin(q) * .44) for q in np.linspace(-math.pi / 2, math.pi / 2, 16)], 24)


# --- the fork: one road becomes several, and only one can be taken

def fork_times(b, said, start): at = spaced(b["fork"]["roads"], said, start, .95, 1.1); return at, turned("cue", 1.0)(b, said, start, at)


def fork_hold(b, said, start): at, go = fork_times(b, said, start); return (go + 2.1 if go else at[-1] + 1.4) + READ


def fork_sheets(b):
    d = b["fork"]; jobs = common(b) | crowd_sheets(b, 1) | label(b, "who", d["who"]) | plain(b, post="kraft"); jobs[texture(b["id"], "road")] = ("idea-road", {})
    for i, q in enumerate(d["roads"]): jobs |= label(b, f"road{i}", q)
    return jobs


def road(a, seed):
    w, h = 1500, 260; c = stock.paper(w, h, "charcoal", seed, .6); m = stock.letters(w, h, lambda d: ([d.rounded_rectangle((x, h / 2 - 9, x + 74, h / 2 + 9), 6, fill=235) for x in range(30, w, 140)], d.line((0, 26, w, 26), fill=190, width=7), d.line((0, h - 26, w, h - 26), fill=190, width=7)))[..., None]; return stock.pack(c * (1 - .85 * m) + np.array([.93, .88, .76]) * .85 * m, np.ones((h, w), "f4"))


def fork(s):
    b, d = s.b, s.b["fork"]; rows = d["roads"]; n = len(rows); at, go = fork_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=8.5); wide = 1.25; H = 2.7 if not tall else 2.2; take = next((i for i, q in enumerate(rows) if q["label"] == d.get("take")), None); go = go if take is not None else None
    begin, part = ((0, -4.4), (0, -.9)) if tall else ((-5.4, -.4), (-1.6, .1)); ends = ([(-2.6, 4.6), (2.6, 4.6)] if n == 2 else [(-2.9, 3.8), (0, 5.6), (2.9, 3.8)]) if tall else ([(3.4, 3.6), (3.9, -2.4)] if n == 2 else [(3.0, 4.6), (4.6, .8), (3.4, -2.9)])
    def strip(a, c, t, on, rolled, z):
        long = math.dist(a, c); u = ease((t - on) / .55)
        if u <= 0: return []
        q = Item(texture(s.id, "road"), w=long + .5, h=wide, x=(a[0] + c[0]) / 2, y=(a[1] + c[1]) / 2, z=z, rz=math.atan2(c[1] - a[1], c[0] - a[0]), fibre=.6, grid=(90, 6))
        if u < 1: q.curl = (((u - .5) * long, 0, 1, 0, .26, 5.5),)
        if rolled is not None and t > rolled: v = ease((t - rolled) / 1.0) * .80; q.curl = (((.5 - v) * long, 0, 1, 0, .26, 5.5),)
        return [q]
    lead = s.start + .1; reach = lead + 1.0
    def walker(t):
        """Paper on two feet: it hops, leans the way it goes, and hesitates where the road parts."""
        if t < reach: a, c, u, on = begin, part, clamp((t - lead) / (reach - lead)), t > lead
        elif go is None or t < go: return *part, 0, .09 * math.sin((t - reach) * 2.6)
        else: a, c = part, ends[take]; far = .74 if not tall else .55; u = min((t - go) / 1.5, 1) * far; on = u < far
        k = u * math.dist(a, c) / .62; return a[0] + (c[0] - a[0]) * u, a[1] + (c[1] - a[1]) * u, .30 * abs(math.sin(math.pi * k)) * on, .10 * math.sin(math.pi * k) * on
    def items(t):
        made = strip(begin, part, t, s.start - 1, None, .06)
        for i, e in enumerate(ends): made += strip(part, e, t, at[i] - .35, go + .35 if go and i != take else None, .07 + .012 * i)
        x, y, z, lean = walker(t); return [*made, Item(texture(s.id, "post"), mesh=disc(.42, .05, 24), x=x, y=y, z=.13, fibre=.5), person(s.id, "person0", x, y, .14 + z, H, lean)]
    s.extra.append(items); hops = math.dist(begin, part) / .62; s.sounds += [(lead + (k + 1) * (reach - lead) / hops, "tap", .45) for k in range(int(hops))] + [(a - .3, "unroll", .6) for a in at]; names = [f"road{i}" for i in range(n)]
    for i, (x, y) in enumerate(ends): desk.sign(f"road{i}", x + .35, y, 4.4, at[i] + .15, high=1.6, left=True) if not tall else desk.sign(f"road{i}", x, y + .7, 3.0, at[i] + .15, high=1.35)
    if go: s.sounds += [(go + 1.5 * k / 7, "tap", .5) for k in range(1, 8)] + [(go + .4, "unroll", .7)]
    if texture(s.id, "who") in s.k.aspect: desk.tag("who", *((-4.0, -2.5) if not tall else (0, -6.0)), 4.0, s.start + .25, high=1.15)
    if d.get("label"): desk.tag("title", 0, -4.6 if not tall else -7.4, 5.0, high=.95)
    all_ = [(begin[0], begin[1], 0), (*part, H), *((x, y, 1.6) for x, y in ends), *names]; desk.look(s.start, [(begin[0], begin[1] - .4, 0, part[0] + .8, part[1], H), "who"], .72, -.16, .9, 8.0); desk.look(max(at[0] - .3, s.start + .6), [*all_, "who"], .66, .06, .8)
    if go: desk.look(max(go - .1, s.shots[-1][0] + .4), all_, .70, .12, .8)
    desk.look(max(s.end + .1, s.shots[-1][0] + .6), [*all_, "who", "title"], .60, -.05, .8)


# --- the spread: it begins in one spot, and reaches the others one by one

def spread_times(b, said, start): return max(said(b["spread"]["origin"]) if b["spread"]["origin"].get("cue") else start + .3, start + .3), spaced(b["spread"]["reached"], said, start, 1.05, 1.5)


def spread_hold(b, said, start): return spread_times(b, said, start)[1][-1] + 1.5 + READ


def spread_sheets(b):
    d = b["spread"]; jobs = common(b) | label(b, "origin", d["origin"]) | plain(b, clean=("cream", "sage", "bone")[hash_of(b["id"]) % 3], struck=("oxblood", "charcoal", "teal")[hash_of(b["id"]) % 3])
    for i, q in enumerate(d["reached"]): jobs |= label(b, f"at{i}", q)
    return jobs


def spread(s):
    b, d = s.b, s.b["spread"]; rows = d["reached"]; n = len(rows); on, at = spread_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); X, Y = (3.7, 6.2) if tall else (7.4, 4.1); r = random.Random(hash_of(s.id)); step = .78; base = r.uniform(-.25, .25)
    if tall: spots = [((-1) ** i * 1.9 if n > 1 else 0, 2.3 - (i * 6.8 / max(n - 1, 1) if n > 1 else 3)) for i in range(n)]; home = (0, 4.9)
    else: spots = [(-3.0 + 8.4 * (i + .4) / n, (1.9 if (i % 2 == 0) else -1.9) * (1 if n > 1 else 0)) for i in range(n)]; home = (-5.6, 0)
    nodes = [home, *spots]; ways = [min(range(i + 1), key=lambda k: math.dist(nodes[k], q)) for i, q in enumerate(spots)]; begun = [on, *at]; tokens = []
    for j in range(int(-Y / step), int(Y / step) + 1):
        for i in range(int(-X / step) - 1, int(X / step) + 2):
            x, y = (i + .5 * (j % 2)) * step, j * step * .9
            if abs(x) > X or abs(y) > Y: continue
            due = [begun[k] + math.dist((x, y), q) * .20 for k, q in enumerate(nodes) if math.dist((x, y), q) < (1.75 if k else 1.5) + r.uniform(-.35, .3)]
            for k, q in enumerate(spots):   # it creeps over from the nearest place that already has it
                a = nodes[ways[k]]; v = np.subtract(q, a); l = math.hypot(*v); u = float(np.dot(np.subtract((x, y), a), v)) / l
                if 0 < u < l and abs(v[0] * (y - a[1]) - v[1] * (x - a[0])) / l < .55 + r.uniform(-.15, .15): due.append(max(at[k] - 1.1 * (1 - u / l), begun[ways[k]]))
            tokens.append((x, y, min(due, default=None), r.uniform(0, math.tau)))
    def items(t):
        made = []
        for x, y, due, a in tokens:
            u = clamp((t - due) / .42) if due is not None else 0; m = held(np.eye(4), x, y, .07 + .75 * math.sin(math.pi * u), rz=a); m = held(m, rx=math.pi * ease(u)) if 0 < u < 1 else m; made.append(Item(texture(s.id, "struck" if u > .5 else "clean"), mesh=disc(.33, .07, 18), basis=m, fibre=.5))
        return made
    s.extra.append(items); flips = sorted(q[2] for q in tokens if q[2] is not None); s.sounds += [(t, "flick", .28) for t in flips[::4]]; names = ["origin", *(f"at{i}" for i in range(n))]
    for key, (x, y), t in zip(names, nodes, begun): desk.tag(key, min(max(x, -X + 1.2), X - 1.2), y, 3.2, t + .2, high=1.1, z=.62)
    if d.get("label"): desk.tag("title", 0, -Y - .9, 5.0, high=.95)
    box = lambda q: (q[0] - 2.0, q[1] - 1.7, 0, q[0] + 2.0, q[1] + 1.7, .4); full = (-X, -Y, 0, X, Y, .4); desk.look(s.start, [box(home)], .30, -.10, .4, 7.5)
    for i in range(n): desk.look(max(at[i] - .8, s.shots[-1][0] + .4), [box(q) for q in nodes[:i + 2]], .28, .06 * (-1) ** i, .4)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), [full, *names, "title"], .20, .04, .4)


# --- the tug: two sides on one rope

def tug_times(b, said, start): at = spaced(b["tug"]["sides"], said, start, .8, .2); return at, turned("cue", 1.2)(b, said, start, at)


def tug_hold(b, said, start): at, go = tug_times(b, said, start); return (go + 1.9 if go else at[-1] + 2.2) + READ


def tug_sheets(b):
    jobs = common(b) | crowd_sheets(b) | plain(b, flag="mustard", line="charcoal")
    for i, q in enumerate(b["tug"]["sides"]): jobs |= label(b, f"side{i}", q)
    return jobs


def tug(s):
    b, d = s.b, s.b["tug"]; rows = d["sides"]; at, go = tug_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.5); wins = next((i for i, q in enumerate(rows) if q["label"] == d.get("wins")), None); go = go if wins is not None else None; H = 3.3 if not tall else 2.2; gap = 1.55 if not tall else .92; near = 2.2 if not tall else 1.25; y = .9; many = 3; hand = H * .52; begin = max(at[-1] + .4, s.start + .8)
    def shift(t):
        """How far the rope has gone: it gives and takes, more each time, until one side has it."""
        u = max(t - begin, 0); v = min(.10 * u + .25, .75) * math.sin(1.9 * u + .6 * math.sin(1.1 * u)) if u else 0
        if go and t > go: w = -1 if wins == 0 else 1; e = clamp((t - go) / .9); v0 = shift(go - 1e-3); return v0 + (w * (2.6 if not tall else 1.6) - v0) * (e * e * (3 - 2 * e))
        return v
    def items(t):
        x = shift(t); strain = ease((t - begin + .3) / .5); pull = (shift(t + .03) - shift(t - .03)) / .06; made = []; lost = None if go is None else 1 - wins
        for i in (0, 1):
            w = -1 if i == 0 else 1
            for k in range(many):
                come = at[i] + .09 * k - .15
                if t < come: continue
                px = w * (near + k * gap) + x; lean = w * -1 * (.10 + .24 * strain + .10 * clamp(-w * pull * -.5) + .02 * math.sin(t * 9 + k * 2 + i)); f = pop(t - come, .35); z = .06 + .05 * abs(math.sin(t * 5 + k)) * strain * min(abs(pull), 1)
                if lost == i and t > go + .45 + .10 * k: u = clamp((t - go - .45 - .10 * k) / .45); lean = lean + (w * 1.42 - lean) * u * u; z = .06 + .05 * k + .10 * abs(math.sin(u * 6)) * (1 - u)   # pulled off their feet, towards those who pulled
                elif go and wins == i and t > go + 1.0: z += .34 * abs(math.sin((t - go) * 6 + k)); lean *= 1 - ease((t - go - 1.0) / .3)
                made.append(person(s.id, f"person{(k * 2 + i * 3) % 6}", px, y + .10 * k, z, H * max(f, .02), lean))
        if t > at[0]:
            a, c = -near - (many - .6) * gap, near + (many - .6) * gap if t > at[1] else -near + 1.2; q = np.linspace(0, 1, 40); slack = (.34 * (1 - strain) + .02) if not (go and t > go + .6) else .02 + .35 * ease((t - go - .6) / .5); z = hand - slack * 4 * q * (1 - q) * 1.5 + .025 * np.sin(q * 44 + t * 50) * strain * np.sin(math.pi * q); z = z * (1 - ease((t - go - .5) / .4) * (q if lost else 1 - q)) if go else z; made.append(Item("thread", mesh=tube(np.column_stack([a + x + (c - a) * q, np.full(40, y - .16), np.maximum(z, .1)]), .06), fibre=0))
            if t > at[1]: made.append(Item(texture(s.id, "flag"), mesh=prism([(-.26, 0), (0, -.72), (.26, 0)], .05), basis=held(upright(x, y - .22, max(float(z[20]), .75)), rz=.25 * math.sin(t * 3) - .3 * max(-1, min(pull, 1))), fibre=.5))
        return made if t < at[1] else [*made, Item(texture(s.id, "line"), w=.09, h=1.5, x=0, y=y - .5, z=.05, fibre=.5)]
    s.extra.append(items); s.sounds += [(a, "flap", .5) for a in at] + [(begin + k * 1.65, "slide", .35) for k in range(int(max((go or s.end) - begin, 0) / 1.65))]; far = near + (many - .5) * gap
    for i in (0, 1): desk.tag(f"side{i}", (-1 if i == 0 else 1) * (4.0 if not tall else 2.05), y - 2.1, 5.4 if not tall else 3.7, at[i] + .1, high=1.5)
    if go: desk.boom(go + .75, .9, "thud", 1.0); desk.bits(go + .7, (1 if wins == 0 else -1) * near * .5, y, .3, 16, 3.5, 4.0, .22); s.sounds.append((go, "whoosh", .8))
    if d.get("label"): desk.tag("title", 0, y - 3.9, 5.0, high=.95)
    full = (-far - .8, y - .6, 0, far + .8, y, H + .3); names = ["side0", "side1"]; desk.look(s.start, [(-far - .6, y - .6, 0, .4, y, H + .2), "side0"], .92, -.16, 1.0, 8.0); desk.look(max(at[1] - .1, s.start + .5), [full, *names], .90, .06, 1.0)
    if go: w = (-1 if wins == 0 else 1) * 1.6; desk.look(max(go - .2, s.shots[-1][0] + .4), [full, *names], .94, -.10, 1.0)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), [(full[0] + (w if go and w < 0 else 0), *full[1:3], full[3] + (w if go and w > 0 else 0), *full[4:]), *names, "title"], .84, .06, .9)


# --- the front pages

def press_times(b, said, start): return spaced(b["press"]["pages"], said, start, 1.55, .15)


def press_hold(b, said, start): return press_times(b, said, start)[-1] + 1.5 + READ


def press_sheets(b): return common(b) | {texture(b["id"], f"page{i}"): ("idea-page", {"text": q["text"], "from": q.get("from"), "n": i}) for i, q in enumerate(b["press"]["pages"])}


def front(a, seed):
    """A front page: the scene's own words across the top, and under them grey columns that say nothing."""
    w, h = 1000, 1240; c = stock.paper(w, h, "newsprint", seed, .9); r = random.Random(seed); head = a.get("from") or ("Extra", "Late Edition", "Special", "Final", "City Edition")[a["n"] % 5]; words = a["text"].split(); size = 170
    while True:
        f = stock.font("AbrilFatface", size); rows = [""]
        for q in words: rows = [*rows[:-1], (rows[-1] + " " + q).strip()] if f.getlength(rows[-1] + " " + q) < w - 110 or not rows[-1] else [*rows, q]
        if size < 50 or len(rows) * size * 1.08 < 560 and max(f.getlength(q) for q in rows) < w - 100: break
        size -= 6
    top = 236; low = top + len(rows) * size * 1.08 + 30
    def draw(d):
        d.text((w / 2, 96), head, fill=245, font=stock.fit(head, "UnifrakturCook", w - 160, 120), anchor="mm"); d.line((50, 172, w - 50, 172), fill=235, width=7); d.line((50, 186, w - 50, 186), fill=200, width=3)
        for i, q in enumerate(rows): d.text((w / 2, top + size * (.5 + 1.08 * i)), q, fill=255, font=f, anchor="mm")
        d.line((50, low, w - 50, low), fill=210, width=4); x0, y0 = 50, low + 28
        for k in range(3):
            x = x0 + k * 305; y = y0
            if k == a["n"] % 3 and h - y > 330:
                for u in range(0, 285, 11): [d.ellipse((x + u - q, y + v - q, x + u + q, y + v + q), fill=200) for v in range(0, 230, 11) for q in (max(.8, 4.6 * abs(math.sin(u / 71 + a["n"]) * math.cos(v / 83))),)]
                y += 256
            while y < h - 60: d.line((x, y, x + (285 if r.random() > .16 else r.uniform(80, 220)), y), fill=120, width=7); y += 21
    return stock.tear(stock.mark(c, stock.letters(w, h, draw), stock.INK, .93, seed), seed, "tblr", .25)


def press(s):
    b, d = s.b, s.b["press"]; rows = d["pages"]; n = len(rows); at = press_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); r = random.Random(hash_of(s.id)); w = 5.2; h = w / s.k.aspect[texture(s.id, "page0")]; long = .62
    spots = [((i - (n - 1) / 2) * min(3.9, 11.5 / max(n - 1, 1)) if not tall else .7 * (-1) ** i * (n > 1), (.35 * (-1) ** i if n > 1 else 0) if not tall else ((n - 1) / 2 - i) * 3.4, r.uniform(-.09, .09)) for i in range(n)]
    def items(t):
        made = []
        for i, (x, y, a) in enumerate(spots):
            u = clamp((t - at[i] + long) / long)
            if u <= 0: continue
            e = 1 - (1 - u) ** 1.7; f = 1 - e; made.append(Item(texture(s.id, f"page{i}"), w=w, h=h, x=x + 1.5 * f * (-1) ** i, y=y - 2.4 * f, z=.06 + .05 * i + 8.5 * f, rz=a + math.tau * 1.5 * f * (-1) ** i, rx=.35 * f, fibre=.7, grid=(20, 24), wave=(.012 + .16 * f + .05 * math.exp(-7 * max(t - at[i], 0)) * (u >= 1), 1.3, .5, t * 9)))
        return made
    s.extra.append(items); box = lambda i: (spots[i][0] - w / 2, spots[i][1] - h / 2, 0, spots[i][0] + w / 2, spots[i][1] + h / 2, .3); head = lambda i: (spots[i][0] - w / 2, spots[i][1] - h * .12, 0, spots[i][0] + w / 2, spots[i][1] + h / 2, .3)
    for a in at: desk.boom(a, .7, "slap", 1.0); s.sounds.append((a - .5, "whoosh", .6))
    if d.get("label"): desk.tag("title", 0, min(q[1] for q in spots) - h / 2 - .8, 5.0, high=.95)
    desk.look(s.start, [box(0)], .18, -.08, .3, 7.0)
    for i in range(n): desk.look(max(at[i] + .1, s.shots[-1][0] + .35), [head(i)], .16, .06 * (-1) ** i, .3, 6.4)
    desk.look(max(s.end + .1, s.shots[-1][0] + .6), [*(box(i) for i in range(n)), "title"], .16, .03, .3)


# --- side by side

def versus_times(b, said, start): d = b["versus"]; first = [max(said(d[k]) if d[k].get("cue") else start + .3 * n, start + .15 + .3 * n) for n, k in enumerate(("left", "right"))]; return first, spaced(d["rows"], said, start, 1.0, 1.0)


def versus_hold(b, said, start): return versus_times(b, said, start)[1][-1] + 1.2 + READ


def versus_sheets(b):
    d = b["versus"]; jobs = common(b) | label(b, "left", d["left"]) | label(b, "right", d["right"]); a, c = [("teal", "oxblood"), ("navy", "mustard"), ("oxblood", "sage")][hash_of(b["id"]) % 3]; jobs |= plain(b, back0=a, back1=c)
    for i, q in enumerate(d["rows"]):
        jobs |= {texture(b["id"], f"{k}{i}"): ("idea-cell", {"text": q[k]}) for k in ("left", "right")}
        if q.get("label"): jobs[texture(b["id"], f"name{i}")] = ("caption", {"text": q["label"]})
    return jobs


def cell(a, seed):
    """A card with one fact on it, its words as large as they go."""
    w, h = 900, 330; words = a["text"].split(); rows = [a["text"]]
    if len(a["text"]) > 13 and len(words) > 1: k = min(range(1, len(words)), key=lambda k: max(len(" ".join(words[:k])), len(" ".join(words[k:])))); rows = [" ".join(words[:k]), " ".join(words[k:])]
    f = stock.font("AbrilFatface", min(stock.fit(q, "AbrilFatface", w - 90, 150 if len(rows) == 1 else 116).size for q in rows)); lead = f.size * 1.14; m = stock.letters(w, h, lambda d: ([d.text((w / 2, h / 2 + (i - (len(rows) - 1) / 2) * lead), q, fill=255, font=f, anchor="mm") for i, q in enumerate(rows)], d.rounded_rectangle((16, 16, w - 16, h - 16), 18, outline=120, width=4))); return stock.pack(stock.mark(stock.paper(w, h, "cream", seed, .5), m, stock.INK, .95, seed), np.ones((h, w), "f4"))


def versus(s):
    b, d = s.b, s.b["versus"]; rows = d["rows"]; n = len(rows); first, at = versus_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); w = 4.3 if not tall else 3.5; h = w * 330 / 900; named = any(q.get("label") for q in rows); X = (w / 2 + (1.75 if named else .35)) if not tall else w / 2 + .2; pitch = h + (.35 if not tall else 1.15 if named else .35); top = (n - 1) / 2 * pitch - .5; y = lambda i: top - i * pitch
    def items(t):
        made = []
        for j, k in enumerate(("left", "right")):
            for i in range(n):
                here = first[j] + .10 + .07 * i; x = (-1 if j == 0 else 1) * X
                if t < here: continue
                u = clamp((t - at[i] - .16 * j) / .5); z = .06 + 1.6 * (1 - clamp((t - here) / .25) ** 2) + 1.25 * math.sin(math.pi * u); e = ease(u) * math.pi + (.10 * math.exp(-7 * (t - at[i] - .16 * j - .5)) * math.sin(24 * (t - at[i])) if u >= 1 else 0); m = held(np.eye(4), x, y(i), z, rz=.018 * math.sin(i * 5 + j * 2))
                m = held(m, rx=math.pi - e if u > 0 else math.pi); made.append(Item(texture(s.id, f"back{j}"), mesh=block(round(w, 2), round(h, 2), .06), basis=m, fibre=.5))
                if e > math.pi / 2: made.append(Item(texture(s.id, f"{k}{i}"), w=w * .965, h=h * .94, basis=held(m, z=.045), fibre=.4))
        return made
    s.extra.append(items); head = top + pitch / 2 + (.95 if not tall else 1.35 if named else .95)
    for j, k in enumerate(("left", "right")): desk.tag(k, (-1 if j == 0 else 1) * X, head, w * 1.05, first[j], high=1.35)
    for i, q in enumerate(rows):
        s.sounds += [(at[i] + .1, "flap", .6), (at[i] + .5, "slap", .6), (at[i] + .66, "slap", .5)]
        if q.get("label"): desk.tag(f"name{i}", 0, y(i) + (0 if not tall else h / 2 + .42), 3.1, at[i] - .1, high=.95 if not tall else .75)
    if d.get("label"): desk.tag("title", 0, y(n - 1) - h / 2 - .9, 5.0, high=.95)
    row = lambda i: (-X - w / 2, y(i) - h / 2, 0, X + w / 2, y(i) + h / 2, .2); desk.look(s.start, ["left", "right", row(0)], .24, -.08, .3, 7.5)
    for i in range(1, n): desk.look(max(at[i] - .2, s.shots[-1][0] + .4), ["left", "right", *(row(k) for k in range(i + 1))], .22, .06 * (-1) ** i, .3)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), ["left", "right", row(0), row(n - 1), "title"], .16, .03, .3)


SHOTS = {"gears": (gears, gears_sheets, gears_hold), "layers": (layers, layers_sheets, layers_hold), "mobile": (mobile, mobile_sheets, mobile_hold), "cycle": (cycle, cycle_sheets, cycle_hold), "fork": (fork, fork_sheets, fork_hold), "spread": (spread, spread_sheets, spread_hold), "tug": (tug, tug_sheets, tug_hold), "press": (press, press_sheets, press_hold), "versus": (versus, versus_sheets, versus_hold)}
PAPERS = {"idea-sheet": layer, "idea-road": road, "idea-page": front, "idea-cell": cell}
