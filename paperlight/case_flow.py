"""Things that move because of other things: money that parts in streams as wide as the sums, one event setting off the next, many sifted down to a few, who is tied to whom, two groups counted alike, evidence on a beam, a needle against its limit, hours laid out to scale, what was claimed and what was there, what grows as it rolls, what is ruled out."""
import functools
import math
import random

import numpy as np

import fit
import stock
from acts import clamp, ease
from case_ideas import marble, plain, sharpen, turned
from case_kit import KINDS, Desk, after, block, common, disc, drop, faces, hash_of, held, landing, model, pop, spaced, upright
from case_money import label
from case_scheme import TINTS
from lens import Item, lathe, tube
from tally import prism, texture

READ = 1.8


def step(u, rate=9.0, damp=3.0):
    """Where a sprung thing is, u seconds after it is let go: past its mark, back, and then at rest on it."""
    return 0.0 if u <= 0 else 1 - math.exp(-damp * u) * (math.cos(rate * u) + damp / rate * math.sin(rate * u))


def tint(b, i): return TINTS[(i + hash_of(b["id"])) % 6]


def last(s, t=.5): return max(s.end + .1, s.shots[-1][0] + t)


def then(s, t): return max(t, s.shots[-1][0] + .4)


@functools.lru_cache(None)
def rod(w, d, h): return block(w, d, h)


def strip(points, wide, thick=.10):
    """A paper ribbon laid along points (x, y), `wide` across, with its cut edges."""
    p = np.asarray(points, float); n = len(p); top = np.column_stack([p, np.full(n, thick)]); a, b = top + (0, wide / 2, 0), top - (0, wide / 2, 0); pts, ns, uv = [], [], []
    def quad(q, normal, u):
        for k in (0, 1, 2, 0, 2, 3): pts.append(q[k]); ns.append(normal); uv.append(u[k])
    down = np.array((0, 0, thick))
    for i in range(n - 1):
        u0, u1 = i / (n - 1), (i + 1) / (n - 1); quad((b[i], b[i + 1], a[i + 1], a[i]), (0, 0, 1), ((u0, 0), (u1, 0), (u1, 1), (u0, 1)))
        quad((b[i] - down, b[i + 1] - down, b[i + 1], b[i]), (0, -1, 0), ((u0, 0), (u1, 0), (u1, .1), (u0, .1))); quad((a[i], a[i + 1], a[i + 1] - down, a[i] - down), (0, 1, 0), ((u0, .9), (u1, .9), (u1, 1), (u0, 1)))
    return np.array(pts), np.array(ns, float), np.array(uv, float)


# --- streams: one sum parts, or many come together, every stream as wide as its share

def streams_times(b, said, start): return spaced(b["streams"]["parts"], said, start, 1.0, .7)


def streams_hold(b, said, start): return streams_times(b, said, start)[-1] + 2.2 + READ


def streams_sheets(b):
    d = b["streams"]; jobs = common(b) | plain(b, rest="kraft", bead="mustard") | label(b, "source", d["from"])
    for i, q in enumerate(d["parts"]): jobs |= label(b, f"part{i}", q) | plain(b, **{f"run{i}": tint(b, i)})
    return jobs


def streams(s):
    b, d = s.b, s.b["streams"]; rows = d["parts"]; n = len(rows); at = streams_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); inward = d.get("way") == "in"; f = -1 if inward else 1
    W = 7.0 if tall else 4.6; whole = max(d["from"].get("value") or 0, sum(q["value"] for q in rows)) or 1; x0, x1 = (-2.4, .5) if tall else (-3.9, 2.6); wide = [max(W * q["value"] / whole, .07) for q in rows]; room = [max(w, 1.25) + .22 for w in wide]; span = sum(room); ends, starts = [], []; y, z = span / 2, W / 2
    for w, r, q in zip(wide, room, rows): ends.append(y - r / 2); y -= r; share = W * q["value"] / whole; starts.append(z - share / 2); z -= share
    rest = z + W / 2; g = np.linspace(0, 1, 34)
    def path(i, upto=1.0): u = g * upto; e = u * u * (3 - 2 * u); return np.column_stack([f * (x0 + (x1 - x0) * u), starts[i] + (ends[i] - starts[i]) * e])
    done = [strip(path(i)[::f], wide[i]) for i in range(n)]; long = .95; lanes = [max(1, min(int(w / .34), 9)) for w in wide]; speed = .42
    def items(t):
        came = pop(t - s.start + .2, .5); bar = lambda key, y, w, h, x: Item(texture(s.id, key), mesh=rod(.62, round(w, 3), .7), basis=held(np.eye(4), x, y, .35 * h) @ np.diag([1, 1, max(h, .02), 1]), fibre=.5); made = []
        for i in range(n):
            u = (t - at[i]) / long; stay = 1 - .72 * ease(u) if not inward else .15 + .85 * ease(u - .7); made.append(bar(f"run{i}", starts[i], max(wide[i] - .02, .05), came * stay, f * (x0 - .3)))
            if u <= 0: continue
            made.append(Item(texture(s.id, f"run{i}"), mesh=done[i] if u >= 1 else strip((path(i, clamp(u)) if not inward else path(i)[34 - max(2, int(34 * clamp(u))):])[::f], wide[i]), basis=held(np.eye(4), z=.012 * i), fibre=.6))
            if not inward or u > 0: made.append(bar(f"run{i}", ends[i], max(wide[i], .3), (.15 + .85 * ease(u - .8)) if not inward else 1 - .5 * ease(u - .5), f * (x1 + .3)))
            for k in range(lanes[i]):   # what moves in it never stops moving
                for j in range(7):
                    v = (t - at[i]) * speed - (j + .37 * k % 1) / 7 - .06
                    if v < 0 or v < math.floor(v) - 1: continue
                    v %= 1
                    if v > min(u, 1) and not inward or inward and 1 - v < 1 - u: continue
                    v = 1 - v if inward else v; e = v * v * (3 - 2 * v); y = starts[i] + (ends[i] - starts[i]) * e + ((k + .5) / lanes[i] - .5) * wide[i] * .9; made.append(Item(texture(s.id, "bead"), mesh=disc(min(.13, wide[i] * .55 + .03), .08, 14), basis=held(np.eye(4), f * (x0 + (x1 - x0) * v), y, .17 + .012 * i), gloss=.4, fibre=.1))
        if rest > .04: made.append(bar("rest", -W / 2 + rest / 2, rest, came, f * (x0 - .3)))
        return made
    s.extra.append(items); names = [f"part{i}" for i in range(n)]; wl = 2.9 if tall else 4.3
    for i in range(n): desk.tag(f"part{i}", f * (x1 + .75), ends[i], wl, at[i] + long * (.8 if not inward else -.1), high=1.15, side=-f, tilt=.01); s.sounds += [(at[i], "unroll", .5), (at[i] + long, "tap", .7)]
    top = max(W, span) / 2; put = min(-W / 2 - .95, -.95 - W / 2) if not tall else W / 2 + .95
    desk.tag("source", f * (x0 + .9), put, 4.2, s.start + .1 if s.start else None, high=1.25, tilt=.01); src = (f * (x0 - .7) - .1, -W / 2, 0, f * (x0 + .2) + .1, W / 2, .8); src = (min(src[0], src[3]), *src[1:3], max(src[0], src[3]), *src[4:])
    if d.get("label"): desk.tag("title", 0, top + (2.1 if tall else .95), 5.0, high=.95)
    desk.look(s.start, [src, "source"], .42, -.08 * f, .4, 7.5)
    for i in range(n): desk.look(then(s, at[i] - .1), [src, "source", *names[:i + 1]], .40, .05 * (-1) ** i, .4)
    desk.look(last(s), [src, "source", *names, "title"], .30, .03, .4)


# --- the reaction: one thing knocks on into the next

DEVICES = ("dominoes", "wheel", "hammer"); OUT = {"start": .35, "dominoes": 1.45, "wheel": 1.2, "hammer": .45}; WAIT = {"start": .0, "dominoes": .52, "wheel": .16, "hammer": .30}; IN = {"dominoes": -1.45, "wheel": -1.25, "hammer": -1.25, "end": -1.25}; BALL = .30


def reaction_times(b, said, start): return spaced(b["reaction"]["steps"], said, start, 1.75, .5)


def reaction_hold(b, said, start): return reaction_times(b, said, start)[-1] + 1.4 + READ


def reaction_sheets(b):
    jobs = common(b) | plain(b, ball="oxblood", wood="kraft", post="charcoal", head="oxblood", flag="mustard", box="teal")
    for i, q in enumerate(b["reaction"]["steps"]): jobs |= label(b, f"step{i}", q) | plain(b, **{f"way{i}": tint(b, i)})
    return jobs


def reaction(s):
    b, d = s.b, s.b["reaction"]; rows = d["steps"]; n = len(rows); at = reaction_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); far = 4.7 if not tall else 3.9; turn_ = hash_of(s.id) % 3; kinds = ["start", *(DEVICES[(i + turn_) % 3] for i in range(n - 2)), "end"]; T = lambda k: texture(s.id, k)
    fold = -(-n // 2) if n > 3 else n   # a long one turns round and comes back, so that all of it can be seen at once
    spots = [((i - (fold - 1) / 2) * far if i < fold else ((n - 1 - i) - (n - fold - 1) / 2) * far, (1.75 if i < fold else -1.75) if n > 3 else 0.0) if not tall else (-1.5 + .35 * (-1) ** i, ((n - 1) / 2 - i) * far) for i in range(n)]; aims = [-math.pi / 2 if tall else math.pi if i >= fold else 0.0 for i in range(n)]; frames = [held(np.eye(4), x, y, 0, rz=a) for (x, y), a in zip(spots, aims)]; go = [at[i] + WAIT.get(kinds[i], 0) for i in range(n)]; P = lambda i, x, y=0.0, z=0.0: (frames[i] @ np.array([x, y, z, 1]))[:3]
    def ball(i, t):
        """The marble that leaves station i: it waits, is struck, rolls, strikes, and gives back a little."""
        a, c = P(i, OUT[kinds[i]]), P(i + 1, IN[kinds[i + 1]]); u = clamp((t - go[i]) / (at[i + 1] - go[i])); v = u * u * .35 + u * .65 if kinds[i] == "start" else 1 - (1 - u) ** 1.25; gone = t - at[i + 1]; way = c - a; long = np.hypot(*way[:2]); back = .32 * (1 - math.exp(-5 * gone)) if gone > 0 else 0; q = a + way * (v - back / long); q[2] = BALL + (.62 * (1 - clamp(u / .28)) ** 1.2 if kinds[i] == "start" else 0)
        return Item(T("ball"), mesh=marble(), basis=held(np.eye(4), *q, rz=math.atan2(way[1], way[0]) - math.pi / 2, rx=-(v * long - back) / BALL) @ np.diag([BALL / .44] * 3 + [1]), gloss=.5, fibre=.1)
    def device(i, t):
        k, m, u = kinds[i], frames[i], t - at[i]; w = T(f"way{i}")
        if k == "start":
            open_ = ease(u / .22); return [Item(T("wood"), mesh=prism([(-1.2, 0), (.95, 0), (.95, .02), (-.1, .62), (-1.2, .62)], .9), basis=held(held(m, y=0), rx=math.pi / 2), fibre=.5), Item(w, mesh=rod(.08, .8, .62), basis=held(held(m, x=.72, z=.62 + .02), ry=1.5 * open_) @ held(np.eye(4), z=.31), fibre=.5)]
        if k == "dominoes":
            made = []
            for j in range(8):
                v = max(u - j * .055, 0); a = min((v / .30) ** 2 * 1.3, 1.24 if j < 7 else math.pi / 2 - .06); made.append(Item(w if j % 2 else T("wood"), mesh=rod(.13, .72, 1.05), basis=held(held(m, x=-1.1 + j * .29, z=.02), ry=a) @ held(np.eye(4), x=-.065, z=.53), fibre=.5))
            return made
        if k == "wheel":
            a = 9.5 * (1 - math.exp(-1.5 * u)) if u > 0 else 0; return [Item(T("post"), mesh=disc(.16, 1.3, 18), basis=held(m, y=.55, z=.65), fibre=.3), *(Item(w if j else T("wood"), mesh=rod(2.0, .10, .74), basis=held(m, y=.55, z=.55 + .001 * j, rz=.62 - a + j * math.pi / 2), fibre=.5) for j in (0, 1))]
        if k == "hammer":
            a = 1.15 * math.exp(-.9 * max(u, 0)) * math.cos(5.2 * max(u, 0)); pivot = held(m, z=2.25); arm = held(pivot, ry=a); return [*(Item(T("post"), mesh=rod(.14, .14, 2.4), basis=held(m, y=y, z=1.2), fibre=.4) for y in (-.85, .85)), Item(T("post"), mesh=rod(.16, 1.9, .14), basis=held(m, z=2.36), fibre=.4), Item(T("wood"), mesh=rod(.10, .10, 1.7), basis=held(arm, z=-.85), fibre=.4), Item(w, mesh=rod(.62, .5, .46), basis=held(arm, z=-1.80), fibre=.5)]
        jump = pop(u, .45); lid = 2.0 * step(u, 11, 4); made = [Item(T("box"), mesh=rod(1.5, 1.5, .9), basis=held(m, z=.45), fibre=.5), Item(T("flag"), mesh=rod(1.56, 1.56, .10), basis=held(held(m, x=.78, z=.95), ry=lid) @ held(np.eye(4), x=-.78), fibre=.5)]
        if jump > .02: g = np.linspace(0, 1, 40); H = (1.5 + .12 * math.sin(9 * u) * math.exp(-u)) * jump; made += [Item(T("post"), mesh=tube(np.column_stack([.26 * np.cos(g * 26), .26 * np.sin(g * 26), g * H]), .035), basis=held(m, z=.9), fibre=.1), Item(T("burst"), w=1.9 * jump, h=1.9 * jump, basis=held(held(held(m, z=.9 + H), rz=-aims[i]), rx=.75, rz=.12 * math.sin(3 * u)), fibre=.6)]
        return made
    s.extra.append(lambda t: [x for i in range(n) for x in device(i, t)] + [ball(i, t) for i in range(n - 1)]); names = [f"step{i}" for i in range(n)]; box = lambda i: (spots[i][0] - 1.5, spots[i][1] - 1.1, 0, spots[i][0] + 1.5, spots[i][1] + 1.1, 1.6)
    for i, (x, y) in enumerate(spots):
        desk.tag(f"step{i}", x if not tall else x + 1.65, (y - 1.95 if n < 4 or i >= fold else y + (3.35 if kinds[i] == "hammer" else 2.6)) if not tall else y - .1, 4.3 if not tall else 3.3, at[i], high=1.15, side=0 if not tall else -1, tilt=.015); s.jolts.append((at[i], .35 if i else .1)); s.sounds.append((at[i], "clack" if i else "tap", .8))
        if kinds[i] == "dominoes": s.sounds += [(at[i] + j * .055, "tap", .4) for j in range(8)]
        if kinds[i] == "hammer": s.sounds.append((at[i] + .30, "thud", .8))
    x, y = spots[-1]; desk.bits(at[-1] + .05, x, y, 1.2, 22, 3.2, 7.0, .20); desk.boom(at[-1], .7, "flap", .9)
    if d.get("label"): desk.tag("title", 0, (max(p[1] for p in spots) + 2.4), 5.0, high=.95)
    desk.look(s.start, [box(0), box(1)], .72, -.12, .5, 7.0)
    for i in range(1, n): desk.look(then(s, at[i] - .55), [box(i - 1), box(i), f"step{i}"], .70, .06 * (-1) ** i, .5, 7.0); 
    desk.look(last(s), [*(box(i) for i in range(n)), *names, "title"], .52, .03, .5)


# --- sifting: of so many, so few are left

def sift_times(b, said, start): return spaced(b["sift"]["stages"], said, start, 1.5, .3)


def sift_hold(b, said, start): return sift_times(b, said, start)[-1] + 1.9 + READ


def sift_sheets(b):
    jobs = common(b) | plain(b, on="teal", off="newsprint", won="oxblood", gate="charcoal")
    for i, q in enumerate(b["sift"]["stages"]): jobs |= label(b, f"stage{i}", q)
    one = each(max(b["sift"]["stages"][0]["value"], 1)); return jobs | ({texture(b["id"], "one"): ("caption", {"text": f"1 disc = {one:,}"})} if one > 1 else {})


def each(first, most=60):
    """How much one piece stands for: 1, 2, 5, 10 and so on, so that no more than `most` are needed."""
    if first <= most: return 1
    k = 10 ** math.floor(math.log10(first / most)); return next(int(k * m) if k * m >= 1 else k * m for m in (1, 2, 5, 10, 20) if first / (k * m) <= most)


def counts(rows):
    """How many pieces stand for each number."""
    first = max(rows[0]["value"], 1); one = each(first); made = []
    for q in rows: v = min(q["value"], first); k = max(int(round(v / one)), 1 if v > 0 else 0); made.append(min(k, made[-1]) if made else max(k, 1))
    return made


def sift(s):
    b, d = s.b, s.b["sift"]; rows = d["stages"]; n = len(rows); at = sift_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); many = counts(rows); r = random.Random(hash_of(s.id) + 3); order = list(range(many[0])); r.shuffle(order); rank = {k: i for i, k in enumerate(order)}; p = .50; far = 4.4 if not tall else 3.75; across, along_ = (10, 6) if not tall else (9, 7)
    slots = sorted(((u - (along_ - 1) / 2, v - (across - 1) / 2) for u in range(along_) for v in range(across)), key=lambda q: math.hypot(q[0] * (1.7 if not tall else 1.3), q[1])); shift = 0 if not tall else -1.7
    def place(u, v): return (u, v) if not tall else (v + shift, -u)
    reach = [max(max(abs(slots[k % len(slots)][0]) for k in range(max(m, 1))) * p + .3, 1.15 if not tall else .75) for m in many]; mid = [0.0]
    for i in range(1, n): mid.append(mid[-1] + reach[i - 1] + reach[i] + .75)
    half = (mid[-1] + reach[-1] - reach[0]) / 2; mid = [q - half for q in mid]; gates = [None, *((mid[i - 1] + reach[i - 1] + mid[i] - reach[i]) / 2 for i in range(1, n))]
    def spot(k, i):   # where piece k lies among those of stage i
        q = slots[(rank[k] if i else k) % len(slots)]; return mid[i] + q[0] * p, q[1] * p
    ends = {k: max(i for i in range(n) if i == 0 or rank[k] < many[i]) for k in range(many[0])}; late = {k: r.uniform(0, .45) for k in range(many[0])}
    def items(t):
        made = []
        for k in range(many[0]):
            came = min(at[0], s.start + .25) - .3 + .5 * late[k]; u, v = spot(k, 0); h = drop(t - came, 3.0) if t > came else None
            if h is None: continue
            key = "on"; z = .07 + h; roll = 0.0
            for i in range(1, n):
                w = t - at[i] - late[k]
                if w <= 0 or i > ends[k] + 1: break
                gate = gates[i]; hole = round(v / .56 - .5) * .56 + .28
                if i <= ends[k]:
                    u1, v1 = spot(k, i); e = clamp(w / .95); e = e * e * (3 - 2 * e); u, v = ((u + (gate - u) * e * 2), v + (hole - v) * ease(e * 2.4)) if e < .5 else (gate + (u1 - gate) * (e - .5) * 2, hole + (v1 - hole) * (e - .5) * 2); z = .07 + .10 * math.sin(math.pi * e)
                    if i == n - 1 and e >= .5: key = "won"
                else:   # it comes up against the bar and falls back
                    e = clamp(w / .45); back = 1 - math.exp(-4 * max(w - .45, 0)); stop = gate - .30; u = u + (stop - u) * e * e if w < .45 else stop - (stop - u) * back * .92; key = "off" if w > .45 else "on"
            x, y = place(u, v); made.append(Item(texture(s.id, key), mesh=disc(.205, .13, 20), basis=held(np.eye(4), x, y, z), fibre=.5, gloss=.1))
        for i in range(1, n):
            up = step(t - at[i] + .75, 10, 5) if t > at[i] - .75 else 0
            if up <= .01: continue
            for j in range(-5, 6):
                if abs(j) * .56 > across * p / 2 + .5: continue
                x, y = place(gates[i], j * .56); made.append(Item(texture(s.id, "gate"), mesh=rod(.12, .12, .85), basis=held(np.eye(4), x, y, .85 * up - .42), fibre=.3))
            x, y = place(gates[i], 0); w = across * p + .7; made.append(Item(texture(s.id, "gate"), mesh=rod(.14, round(w, 2), .12) if not tall else rod(round(w, 2), .14, .12), basis=held(np.eye(4), x, y, .85 * up), fibre=.3))
        return made
    s.extra.append(items); names = [f"stage{i}" for i in range(n)]; hy = across * p / 2 + .1
    def box(i): x, y = place(mid[i], 0); hx = reach[i]; a, c = (hx, hy) if not tall else (hy, hx); return x - a, y - c, 0, x + a, y + c, .8
    for i in range(n):
        x, y = place(mid[i], 0); hx = reach[i]; (desk.tag(f"stage{i}", x, y - hy - .95, 2 * reach[i] + .6, at[i] + (.05 if not i else .75), high=1.3, tilt=.015) if not tall else desk.tag(f"stage{i}", x + hy + .25, y, 3.0, at[i] + (.05 if not i else .75), high=1.2, side=-1, tilt=.015)); s.sounds += [(at[i] - .5, "slide", .5), (at[i] + .45, "clack", .7)] if i else [(at[0] + .3 + .06 * k, "tap", .35) for k in range(8)]
    if 0 < many[-1] <= 4: x, y = place(mid[-1], 0); desk.burst(at[-1] + 1.05, x, y, .03, 3.2, .7)
    ceil = place(mid[0], 0)[1] + (hy if not tall else reach[0]); desk.tag("one", place(mid[0], 0)[0], ceil + .6, 2.6, at[0] + .5, high=.6, tilt=.01) if each(max(rows[0]["value"], 1)) > 1 else None
    if d.get("label"): desk.tag("title", 0 if not tall else 1.6, ceil + (.8 if not tall else 1.6), 5.0, high=.95)
    desk.look(s.start, [box(0), "stage0"], .42, -.08, .3, 7.0)
    for i in range(1, n): desk.look(then(s, at[i] - .5), [box(i - 1), box(i), f"stage{i - 1}", f"stage{i}"], .40, .06 * (-1) ** i, .3, 7.0)
    desk.look(last(s), [*(box(i) for i in range(n)), *names, "title", "one"], .30, .03, .3)


# --- the web: who is tied to whom, and what runs between them

def tied(d):
    """The names in a web, in the order they are said, and its ties as pairs of them."""
    names = list(dict.fromkeys(q[k] for q in d["links"] for k in ("from", "to"))); return names, [(names.index(q["from"]), names.index(q["to"])) for q in d["links"]]


def web_times(b, said, start): at = spaced(b["web"]["links"], said, start, 1.05, .35); return at, after(b, "center_cue", said, start, at[-1] + 1.2) if b["web"].get("center") else None


def web_hold(b, said, start): at, end = web_times(b, said, start); return (end or at[-1]) + 1.6 + READ


def web_sheets(b):
    d = b["web"]; names, _ = tied(d); kinds = d.get("kinds") or {}; jobs = common(b) | plain(b, pad="bone", hot="oxblood", bead="mustard", knob="charcoal") | faces(b, []); drawn = [kinds.get(q) for q in names]
    for i, (q, k) in enumerate(zip(names, drawn)):
        jobs |= label(b, f"node{i}", {"label": q})
        if k: jobs |= faces(b, [k]) if k != "person" else {texture(b["id"], f"person{i}"): ("count-person", {"kind": i % 6, "tint": ("teal", "mustard", "rose", "sage", "navy", "kraft")[(i + hash_of(b["id"])) % 6]})}
    return jobs


def spread_out(n, ties, tall, seed):
    """Places for the names in which as few ties as can be cross, the best tied in the middle."""
    deg = [sum(i in q for q in ties) for i in range(n)]; hub = deg.index(max(deg)) if max(deg) >= 3 and n >= 4 else None; ring = [i for i in range(n) if i != hub]; rx, ry = (4.9 + .25 * max(n - 6, 0), 2.7) if not tall else (2.35, 4.4 + .3 * max(n - 5, 0)); r = random.Random(seed); m = len(ring); base = math.pi / 2 + (math.pi / m if m in (2, 4) and not tall else 0); best = None
    if m == 2 and not tall: base = math.pi
    for _ in range(500 if m > 3 else 1):
        p = [None] * n
        if hub is not None: p[hub] = (0.0, 0.0)
        for k, i in enumerate(ring): a = base - math.tau * k / m; p[i] = (rx * math.cos(a), ry * math.sin(a))
        cross = 0; long = sum(math.hypot(p[a][0] - p[c][0], p[a][1] - p[c][1]) for a, c in ties)
        for k, (a, c) in enumerate(ties):
            for e, f in ties[k + 1:]:
                if len({a, c, e, f}) < 4: continue
                side = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0]); cross += side(p[a], p[c], p[e]) * side(p[a], p[c], p[f]) < 0 and side(p[e], p[f], p[a]) * side(p[e], p[f], p[c]) < 0
        if best is None or (cross, long) < best[0]: best = ((cross, long), p)
        r.shuffle(ring)
    return best[1], hub


def web(s):
    b, d = s.b, s.b["web"]; names, ties = tied(d); n = len(names); at, end = web_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); home, hub = spread_out(n, ties, tall, hash_of(s.id)); kinds = d.get("kinds") or {}; T = lambda k: texture(s.id, k)
    born = [min(at[k] + (.0 if a == i else .45) for k, (a, c) in enumerate(ties) if i in (a, c)) - .35 for i in range(n)]; star = names.index(d["center"]["label"]) if d.get("center") and d["center"].get("label") in names else None
    def where(i, t):
        """Every tie that is made tugs at what it is tied to; when it is clear who is in the middle of it, all are drawn that way."""
        x, y = home[i]
        for k, q in enumerate(ties):
            u = t - at[k] - .5
            if i in q and 0 < u < 2.5: o = home[q[1] if q[0] == i else q[0]]; e = .16 * math.exp(-3 * u) * math.sin(13 * u); g = math.hypot(o[0] - x, o[1] - y) or 1; x += (o[0] - x) / g * e; y += (o[1] - y) / g * e
        if end and star is not None and i != star: e = .10 * step(t - end, 8, 3); x += (home[star][0] - x) * e; y += (home[star][1] - y) * e
        return x, y
    def items(t):
        made = []; p = [where(i, t) for i in range(n)]
        for i in range(n):
            u = pop(t - born[i])
            if u <= .02: continue
            hot = end and i == star and t > end; up = .5 * step(t - end, 8, 3) if hot else 0; m = held(np.eye(4), *p[i], 0) @ np.diag([u, u, u, 1]); made.append(Item(T("hot" if hot else "pad"), mesh=disc(.80, .14, 36), basis=held(m, z=.07 + up), fibre=.6)); k = kinds.get(names[i])
            if k == "person": made.append(Item(T(f"person{i}"), w=1.8 * .484 * u, h=1.8 * u, basis=held(upright(*p[i], .16 + up, .55), y=.9 * u, rz=.04 * math.sin(2 * t + i)), fibre=.4))
            elif k in KINDS: made += model(s.id, i, k, held(m, z=.14 + up) @ np.diag([.62, .62, .62, 1]), t)
            else: made.append(Item(T("knob"), mesh=disc(.26, .30, 24), basis=held(m, z=.28 + up), fibre=.3))
        for k, (a, c) in enumerate(ties):
            u = clamp((t - at[k]) / .5)
            if u <= 0: continue
            A, C = np.array([*p[a], .30]), np.array([*p[c], .30]); w = C - A; g = math.hypot(*w[:2]) or 1; A, C = A + w * .85 / g, C - w * .85 / g; C = A + (C - A) * ease(u); ring = .20 * math.exp(-2.6 * (t - at[k] - .5)) * math.sin(24 * (t - at[k])) if t > at[k] + .5 else 0; v = np.linspace(0, 1, 14); side = np.array([-w[1], w[0], 0]) / g; q = A + (C - A) * v[:, None] + side * (ring * np.sin(math.pi * v))[:, None] + np.array([0, 0, .16]) * np.sin(math.pi * v)[:, None]; made.append(Item(T("hot"), mesh=tube(q, .045), fibre=.1))
            if u >= 1:
                e = 1 - ((t - at[k] - .5) * .55 % 1.0) if end and t > end and a == star else (t - at[k] - .5) * .55 % 1.0; j = e * 13; i0 = min(int(j), 12); o = q[i0] + (q[i0 + 1] - q[i0]) * (j - i0); made.append(Item(T("bead"), mesh=disc(.17, .12, 18), basis=held(np.eye(4), *(o + (0, 0, .10))), gloss=.4, fibre=.1))
        return made
    s.extra.append(items); keys = [f"node{i}" for i in range(n)]; box = lambda i: (home[i][0] - .9, home[i][1] - .9, 0, home[i][0] + .9, home[i][1] + .9, 1.0)
    for i in range(n): desk.tag(f"node{i}", home[i][0], home[i][1] + ((2.45 if kinds.get(names[i]) == "person" else 1.75) if home[i][1] > .8 and i != hub else -1.28), 2.9 if not tall else 2.7, born[i] + .15, high=.78, tilt=.01, z=.34); s.sounds.append((born[i] + .1, "tap", .6))
    s.sounds += [(t + .45, "flick", .6) for t in at]
    if end and star is not None: desk.burst(end, *home[star], .05, 3.4, .7); desk.boom(end, .6, "thud", .9)
    if d.get("label"): desk.tag("title", 0, max(p[1] for p in home) + 3.3, 5.0, high=.95)
    seen = set(ties[0]); desk.look(s.start, [box(i) for i in seen], .50, -.10, .4, 7.0)
    for k in range(1, len(ties)): seen |= set(ties[k]); desk.look(then(s, at[k] - .2), [x for i in seen for x in (box(i), f"node{i}")], .46, .06 * (-1) ** k, .4, 7.0)
    if end and star is not None: desk.look(then(s, end - .1), [box(star), f"node{star}"], .44, .05, .4, 9.0)
    desk.look(last(s), [*(box(i) for i in range(n)), *keys, "title"], .34, .03, .4)


# --- the trial: two groups counted in the same way

def trial_times(b, said, start): at = spaced(b["trial"]["groups"], said, start, 2.1, .25); return at, max(at[-1] + 2.0, start + 2.2)


def trial_hold(b, said, start): return trial_times(b, said, start)[1] + 1.3 + READ


def trial_sheets(b):
    jobs = common(b) | plain(b, off="bone", on="oxblood", tray="charcoal")
    for i, q in enumerate(b["trial"]["groups"]): jobs |= label(b, f"group{i}", {"label": q["label"]}) | label(b, f"found{i}", {"display": q.get("display") or f"{q['hit']:g} of {q['total']:g}"})
    if not alike(b["trial"]["groups"]): jobs[texture(b["id"], "one")] = ("caption", {"text": "1 disc = 2%"})
    return jobs


def alike(rows): return max(q["total"] for q in rows) <= 50 and len({q["total"] for q in rows}) == 1 and all(q["hit"] == int(q["hit"]) and q["total"] == int(q["total"]) for q in rows)


def trial(s):
    b, d = s.b, s.b["trial"]; rows = d["groups"]; at, sort = trial_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); same = alike(rows); whole = [int(q["total"]) if same else 50 for q in rows]; hits = [min(int(round(q["hit"])) if same else max(int(round(50 * q["hit"] / q["total"])), 1 if q["hit"] else 0), w) for q, w in zip(rows, whole)]; cols = 10 if whole[0] > 12 else 5; lines = -(-whole[0] // cols); p = .54; spots = [(-3.35, .3), (3.35, .3)] if not tall else [(0, 4.0), (0, -3.0)]; lots = []
    for i in range(2):
        r = random.Random(hash_of(s.id) + i); hit = set(r.sample(range(whole[i]), hits[i])); first, rest = iter(range(hits[i])), iter(range(hits[i], whole[i])); lots.append([(k in hit, next(first) if k in hit else next(rest), r.uniform(0, .5)) for k in range(whole[i])])
    def cell(i, k): x, y = spots[i]; return x + (k % cols - (cols - 1) / 2) * p, y - (lines - 1) / 2 * p + (k // cols) * p
    size = (cols * p + .35, lines * p + .35)
    def items(t):
        made = []
        for i in range(2):
            x, y = spots[i]; u = pop(t - s.start + .3 - .12 * i)
            if u <= .02: continue
            made.append(Item(texture(s.id, "tray"), mesh=rod(round(size[0], 2), round(size[1], 2), .10), basis=held(np.eye(4), x, y, .05) @ np.diag([u, u, 1, 1]), fibre=.5)); turn_ = at[i] + 1.05; e = ease((t - sort) / .9)
            for k, (hit, to, late) in enumerate(lots[i]):
                v = t - at[i] + .15 - late
                if v <= 0: continue
                a, c = cell(i, k), cell(i, to); f = clamp((t - turn_ - .5 * k / whole[i]) / .38) if hit else 0; z = .17 + drop(v, 2.8) + .55 * math.sin(math.pi * f) + (.22 if hit else .0) * math.sin(math.pi * e); made.append(Item(texture(s.id, "on" if f > .5 else "off"), mesh=disc(.22, .12, 20), basis=held(np.eye(4), a[0] + (c[0] - a[0]) * e, a[1] + (c[1] - a[1]) * e, z, rx=math.pi * f), fibre=.5, gloss=.08))
        return made
    s.extra.append(items); box = lambda i: (spots[i][0] - size[0] / 2, spots[i][1] - size[1] / 2, 0, spots[i][0] + size[0] / 2, spots[i][1] + size[1] / 2, .4)
    for i in range(2): x, y = spots[i]; desk.tag(f"group{i}", x, y + size[1] / 2 + .75, 5.4, at[i] - .1, high=.95, tilt=.01); desk.tag(f"found{i}", x, y - size[1] / 2 - .85, 5.0, at[i] + 1.5, high=1.05, tilt=.015); s.sounds += [(at[i] + .3 + .07 * k, "tap", .3) for k in range(7)] + [(at[i] + 1.1, "flap", .7)]
    s.sounds.append((sort, "slide", .9))
    if not same: desk.tag("one", 0, spots[1][1] - size[1] / 2 - (.85 if not tall else 2.0), 1.7 if not tall else 2.4, at[0] + 1.2, high=.6, tilt=.01)
    if d.get("label"): desk.tag("title", 0, spots[0][1] + size[1] / 2 + 2.0, 5.0, high=.95)
    desk.look(s.start, [box(0), "group0"], .40, -.08, .3, 6.5); desk.look(then(s, at[1] - .3), [box(0), box(1), "group0", "group1", "found1"], .40, .08, .3, 6.5); desk.look(then(s, sort - .3), [box(0), box(1), "group0", "group1", "found0", "found1"], .34, .04, .3); desk.look(last(s), [box(0), box(1), "group0", "group1", "found0", "found1", "one", "title"], .28, .02, .3)


# --- weighing: what speaks for a thing and what speaks against it

def weigh_times(b, said, start): return spaced(b["weigh"]["points"], said, start, 1.2, .7)


def weigh_hold(b, said, start): return weigh_times(b, said, start)[-1] + 1.8 + READ


def weigh_sheets(b):
    d = b["weigh"]; jobs = common(b) | plain(b, beam="charcoal", foot="mustard", back0="kraft", back1="kraft") | label(b, "left", d["left"]) | label(b, "right", d["right"])
    for i, q in enumerate(d["points"]): jobs |= label(b, f"point{i}", q)
    return jobs


def weigh(s):
    b, d = s.b, s.b["weigh"]; rows = d["points"]; at = weigh_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.0); half = 3.3 if not tall else 2.05; y = .8; Z = 1.35; high = .82 if not tall else .74; most = 3.9 if not tall else 2.5; side = [-1 if q.get("side") != "right" else 1 for q in rows]; level = []; seen = {-1: 0, 1: 0}
    for v in side: level.append(seen[v]); seen[v] += 1
    lean = lambda k: math.copysign(min(.085 * abs(k), .24), k) if k else 0.0; fall = landing(4.0); hit = [t - .1 for t in at]
    def tilt(t):
        a, k = 0.0, 0
        for h, v in sorted(zip(hit, side)): new = k + v; a += (lean(new) - lean(k)) * step(t - h, 6.0, 2.0); k = new
        return a + .006 * math.sin(1.3 * t)
    def items(t):
        a = tilt(t); m = held(upright(0, y, Z, 0), rz=-a); up = pop(t - s.start + .3, .5); made = [Item(texture(s.id, "foot"), mesh=prism([(-.95, 0), (.95, 0), (.10, Z), (-.10, Z)], .8), basis=upright(0, y, 0, 0) @ np.diag([1, up, 1, 1]), fibre=.5), Item(texture(s.id, "beam"), mesh=rod(round(2 * half + (most if not tall else 2.2) * .8, 2), .18, .95), basis=m, fibre=.5)]
        for i, v in enumerate(side):
            u = t - hit[i] + fall
            if u <= 0: continue
            w = min(most, high * s.k.aspect[texture(s.id, f"point{i}")]); h = w / s.k.aspect[texture(s.id, f"point{i}")]; g = drop(u, 4.0); q = held(m, v * half, .10 + level[i] * (high + .05) + h / 2 + g, .28, rz=.10 * math.exp(-3 * max(u - fall, 0)) * math.sin(11 * u) if u > fall else .10 * math.sin(3 * u)); made += [Item(texture(s.id, "back0"), mesh=rod(round(w * .96, 2), round(h * .92, 2), .30), basis=held(q, z=-.17), fibre=.5), Item(texture(s.id, f"point{i}"), w=w, h=h, basis=q, fibre=.5)]
        return made
    s.extra.append(items); s.sounds += [(h, "thud", .8) for h in hit]; s.jolts += [(h, .4) for h in hit]; wide = (3.6 if not tall else 2.5)
    for v, key in ((-1, "left"), (1, "right")): desk.tag(key, v * (half if not tall else half + .15), y - 2.35, wide, s.start + .15 * (v > 0), high=1.1, tilt=.01)
    top = Z + max(seen.values()) * (high + .05) + .9; reach = half + most / 2; full = (-reach, y, 0, reach, y, top)
    if d.get("label"): desk.tag("title", 0, y - 3.7, 5.0, high=.95)
    desk.look(s.start, [(-half - 1, y, 0, half + 1, y, Z + 1.6), "left", "right"], .92, -.10, 1.4, 7.0)
    for i in range(len(rows)): 
        if i % 2 == 0: desk.look(then(s, at[i] - .3), [(-reach, y, 0, reach, y, min(Z + (max(level[:i + 1]) + 1) * .87 + 1.2, top)), "left", "right"], .94, .07 * (-1) ** (i // 2), 1.5)
    desk.look(last(s), [full, "left", "right", "title"], .90, .04, 1.4); sharpen(s, y, 1.8)


# --- the needle: how high it went, and where it should have stopped

def needle_times(b, said, start): return spaced(b["needle"]["readings"], said, start, 1.6, .7)


def needle_hold(b, said, start): return needle_times(b, said, start)[-1] + 1.9 + READ


def scale_top(d): return 1.12 * max([q["value"] for q in d["readings"]] + [(d.get("limit") or {}).get("value") or 0]) or 1


def needle_sheets(b):
    d = b["needle"]; top = scale_top(d); lim = d.get("limit"); jobs = common(b) | plain(b, hand="oxblood", hub="charcoal", mark="oxblood"); jobs[texture(b["id"], "dial")] = ("flow-dial", {"limit": lim["value"] / top if lim else None})
    if lim: jobs |= label(b, "limit", lim)
    for i, q in enumerate(d["readings"]): jobs |= label(b, f"read{i}", q) | plain(b, **{f"pin{i}": ("teal", "mustard", "navy", "sage")[i]})
    return jobs


def dial_face(a, seed):
    """Half a clock face: even marks all along it, and red from the limit on."""
    w, h = 1400, 760; c = stock.paper(w, h, "cream", seed, .5); cx, cy, R = w / 2, h - 60, 640; at = lambda u, q: (cx - q * math.cos(math.pi * u), cy - q * math.sin(math.pi * u))
    if a.get("limit") is not None: zone = stock.letters(w, h, lambda d: d.polygon([at(u, 600) for u in np.linspace(a["limit"], 1, 60)] + [at(u, 470) for u in np.linspace(1, a["limit"], 60)], fill=235)); c = stock.mark(c, zone, stock.RED, .92, seed)
    m = stock.letters(w, h, lambda d: ([d.line((*at(k / 40, 455 if k % 5 else 415), *at(k / 40, 600)), fill=240, width=4 if k % 5 else 10) for k in range(41)], d.line([at(u, 612) for u in np.linspace(0, 1, 120)], fill=245, width=9), d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), outline=230, width=8)))
    c = stock.mark(c, m, stock.INK, .92, seed); y, x = np.mgrid[:h, :w].astype("f4"); return stock.pack(c, np.clip(R + 18 - np.hypot(x - cx, np.minimum(y - cy, 0)) + stock.noise(h, w, 10, seed, 2), 0, 1))


def needle(s):
    b, d = s.b, s.b["needle"]; rows = d["readings"]; n = len(rows); at = needle_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); top = scale_top(d); lim = d.get("limit"); W = 8.0; H = W * 760 / 1400; cx, cy = (-2.4, 0) if not tall else (0, 2.6); hx, hy = cx, cy - H / 2 + 60 / 1400 * W; R = 640 / 1400 * W; ang = lambda v: math.pi * (1 - v / top); hand = prism([(-.55, -.11), (0, -.16), (R * .86, -.02), (R * .86, .02), (0, .16), (-.55, .11)], .10); over = next((i for i, q in enumerate(rows) if lim and q["value"] > lim["value"]), None)
    def angle(t):
        v = 0.0; was = 0.0
        for q, h in zip(rows, at): v += (q["value"] - was) * step(t - h, 7.5, 2.6); was = q["value"]
        a = math.pi * (1 - min(max(v / top, -.02), 1.03))
        if over is not None and t > at[over] + .25: a += .022 * math.sin(41 * t) * (.35 + .65 * math.exp(-1.2 * (t - at[over] - .25)))   # past what it was made for, it does not hold still
        return a
    def items(t):
        a = angle(t); shake = .035 * math.exp(-2.5 * (t - at[over] - .2)) * math.sin(47 * t) if over is not None and t > at[over] + .2 else 0; made = [Item(texture(s.id, "dial"), w=W, h=H, x=cx + shake, y=cy, z=.12, fibre=.5), Item(texture(s.id, "hand"), mesh=hand, basis=held(np.eye(4), hx + shake, hy, .34, rz=a), fibre=.3), Item(texture(s.id, "hub"), mesh=disc(.36, .30, 32), basis=held(np.eye(4), hx + shake, hy, .36), fibre=.3)]
        for i, q in enumerate(rows):   # where it stood stays marked
            u = pop(t - at[i] - .55)
            if u > .02: v = ang(q["value"]); made.append(Item(texture(s.id, f"pin{i}"), mesh=disc(.20, .22, 22), basis=held(np.eye(4), hx + shake + (R - .02) * math.cos(v), hy + (R - .02) * math.sin(v), .22) @ np.diag([u, u, 1, 1]), fibre=.3))
        for i, (x, y, born, key) in enumerate(knobs):
            u = pop(t - born)
            if u > .02: made.append(Item(texture(s.id, key), mesh=disc(.20, .16, 22), basis=held(np.eye(4), x, y, .10) @ np.diag([u, u, 1, 1]), fibre=.3))
        return made
    knobs = []; list_ = [*([("limit", "mark", s.start + .2)] if lim else []), *((f"read{i}", f"pin{i}", at[i] + .35) for i in range(n))]; gap = 1.42; x = 2.45 if not tall else -2.6; y0 = (len(list_) - 1) * gap / 2 - .1 if not tall else cy - H / 2 - 1.3
    for k, (key, pin, born) in enumerate(list_): y = y0 - k * gap; knobs.append((x, y, born, pin)); desk.tag(key, x + .42, y, 4.3 if not tall else 5.0, born, high=1.16, side=-1, tilt=.01)
    s.extra.append(items); s.sounds += [(t, "slide", .6) for t in at]; box = (cx - W / 2, cy - H / 2, 0, cx + W / 2, cy + H / 2 + .2, .4)
    if over is not None: v = ang(rows[over]["value"]); px, py = hx + R * math.cos(v), hy + R * math.sin(v); desk.burst(at[over] + .3, px, py, .10, 2.4, .6); desk.bits(at[over] + .3, px, py, .4, 14, 3.2, 5, .18); desk.boom(at[over] + .3, .9, "clack", 1.0)
    if d.get("label"): desk.tag("title", cx, cy + H / 2 + .85, 5.0, high=.95)
    keys = [q[0] for q in list_]; desk.look(s.start, [box], .42, -.10, .3, 7.5)
    for i in range(n): desk.look(then(s, at[i] - .3), [box, *keys[:len(keys) - n + i + 1]], .38, .06 * (-1) ** i, .3)
    desk.look(last(s), [box, *keys, "title"], .28, .02, .3)


# --- the tape: hours, days or years laid out to scale, so that a long wait looks long

def tape_times(b, said, start): return spaced(b["tape"]["marks"], said, start, 1.25, .35)


def tape_hold(b, said, start): return tape_times(b, said, start)[-1] + 1.0 + READ


def tape_sheets(b):
    jobs = common(b) | plain(b, tape="mustard", roll="mustard", core="charcoal", tick="charcoal", pin="oxblood")
    for i, q in enumerate(b["tape"]["marks"]): jobs |= label(b, f"mark{i}", {"label": q["what"], "display": q["label"]} if q.get("what") else {"display": q["label"]})
    return jobs


def apart(want, wide, lo, hi):
    """The same order and as near as can be to where they belong, but no two on each other."""
    p = list(want)
    for _ in range(300):
        for i in range(len(p) - 1):
            o = (wide[i] + wide[i + 1]) / 2 - (p[i + 1] - p[i])
            if o > 0: p[i] -= o / 2; p[i + 1] += o / 2
        if p and wide: p = [min(max(q, lo + w / 2), hi - w / 2) if sum(wide) < hi - lo else q for q, w in zip(p, wide)]
    return p


def tape(s):
    b, d = s.b, s.b["tape"]; rows = d["marks"]; n = len(rows); at = tape_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); v = [q["at"] for q in rows]; v = [max(v[:i + 1]) for i in range(n)]; lo, hi = v[0], v[-1]; L = 6.4 if not tall else 6.0; pos = [-L + 2 * L * (q - lo) / (hi - lo) if hi > lo else -L + 2 * L * i / max(n - 1, 1) for i, q in enumerate(v)]; way = lambda p, o=0.0: (p, o) if not tall else (o, -p); a0 = -L - .8
    def head(t):
        p = pos[0]
        for i in range(1, n):
            long = min(max(.5, .16 * (pos[i] - pos[i - 1]) + .4), at[i] - at[i - 1] - .1); p += (pos[i] - pos[i - 1]) * ease((t - at[i] + long) / long)
        return p + .7 if t > at[-1] or n == 1 else p + .45
    aspect = [s.k.aspect[texture(s.id, f"mark{i}")] for i in range(n)]; sizes = [min(4.4 if not tall else 3.3, 1.75 * a) for a in aspect]; sizes = [(w, w / a) for w, a in zip(sizes, aspect)]; spot = [None] * n
    for lane in (0, 1):
        mine = list(range(lane, n, 2)); side = 1 if lane == 0 else -1; put = apart([pos[i] for i in mine], [(sizes[i][0] if not tall else sizes[i][1]) + .35 for i in mine], -99, 99); [spot.__setitem__(i, (q, side * (2.05 if not tall else .95))) for i, q in zip(mine, put)]
    step_ = 2 * L / 40
    def items(t):
        h = head(t); u = pop(t - s.start + .25, .4); w = max(h - a0, .1); x, y = way((h + a0) / 2); made = [Item(texture(s.id, "tape"), mesh=rod(1, .84, .06), basis=held(np.eye(4), x, y, .05, rz=0 if not tall else -math.pi / 2) @ np.diag([w, 1, 1, 1]), fibre=.6)]
        left = clamp((L + .7 - h) / (2 * L)); r = .26 + .42 * math.sqrt(left); x, y = way(h); made += [Item(texture(s.id, k), mesh=disc(1, .84 + e, 36), basis=held(held(np.eye(4), x, y, r + .05, rz=0 if not tall else -math.pi / 2), rx=math.pi / 2, rz=-h / r) @ np.diag([q, q, 1, 1]), fibre=.5) for k, q, e in (("roll", r, 0), ("core", r * .45, .06))]
        for k in range(41):
            p = -L + k * step_
            if p < h - .1: x, y = way(p, .28 if k % 5 else .20); made.append(Item(texture(s.id, "tick"), w=.05 if not tall else (.22 if k % 5 else .40), h=(.22 if k % 5 else .40) if not tall else .05, x=x, y=y, z=.09, ink=True, shadow=False, fibre=0))
        for i in range(n):
            q = t - at[i]
            if q <= 0: continue
            x, y = way(pos[i]); z = drop(q, 2.0); e = ease(q / .4); c = way(spot[i][0], spot[i][1] - math.copysign(sizes[i][1] / 2 - .06 if not tall else .0, spot[i][1])); made.append(Item(texture(s.id, "pin"), mesh=disc(.19, .26, 22), basis=held(np.eye(4), x, y, .20 + z), gloss=.3, fibre=.1)); made.append(Item(texture(s.id, "pin"), mesh=tube([(x, y, .22), (x + (c[0] - x) * e, y + (c[1] - y) * e, .09)], .028), fibre=.1))
        return made
    s.extra.append(items); names = [f"mark{i}" for i in range(n)]; pt = lambda i: (way(pos[i], -.5)[0] - .5, way(pos[i], .0)[1] - .5, 0, way(pos[i])[0] + .5, way(pos[i])[1] + .5, .8)
    for i in range(n):
        w, h = sizes[i]; p, o = spot[i]
        if not tall: desk.tag(f"mark{i}", p, o, w, at[i] + .2, tilt=.01)
        else: desk.tag(f"mark{i}", o, -p, w, at[i] + .2, side=-1 if o > 0 else 1, tilt=.01)
        s.sounds.append((at[i] + landing(2.0), "tap", .8))
        if i: s.sounds.append((max(at[i] - .6, at[i - 1] + .3), "unroll", .6))
    if d.get("label"): desk.tag("title", *((0, 3.9) if not tall else (0, L + 2.4)), 5.0, high=.95)
    desk.look(s.start, [pt(0), "mark0"], .42, -.10, .3, 7.0)
    for i in range(1, n): desk.look(then(s, at[i] - .35), [pt(i - 1), pt(i), names[i], names[i - 1]], .40, .05 * (-1) ** i, .3, 7.0)
    desk.look(last(s), [*(pt(i) for i in range(n)), *names, "title"], .30, .02, .3)


# --- the claim: what was said to be there, and what was

def claim_times(b, said, start): d = b["claim"]; first = max(said(d["said"]) if d["said"].get("cue") else start, start + .3) if start else .3; return first, max(said(d["real"]) if d["real"].get("cue") else first + 2.2, first + 1.8)


def claim_hold(b, said, start): return claim_times(b, said, start)[1] + 1.8 + READ


def claim_sheets(b): d = b["claim"]; return common(b) | plain(b, false="bone", false2="cream", true="teal", true2="navy", wire="oxblood") | label(b, "said", d["said"]) | label(b, "real", d["real"])


def claim(s):
    b, d = s.b, s.b["claim"]; first, cue = claim_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.0); V, R = d["said"]["value"], d["real"]["value"]; top = 4.6; H, h = top * V / max(V, R, 1e-9), top * R / max(V, R, 1e-9); H, h = max(H, .06), max(h, .0 if not R else .06); more = R > V; y = .8; W = 2.1; r = random.Random(hash_of(s.id)); part = lambda size: max(1, round(size / .30)); under = min(H, h); kt = part(under) if under > 0 else 0; extra = abs(H - h); kx = part(extra) if extra > .02 else 0; flies = []
    for k in range(kx):
        z = under + (k + .5) * extra / kx; a = r.uniform(-.9, .9) + (math.pi if k % 2 else 0); flies.append((z, a, r.uniform(2.2, 4.2), r.uniform(.5, 2.4), r.uniform(-5, 5), r.uniform(-4, 4), (kx - 1 - k) * .05))
    lay = min(first - .4, s.start + .25); gap = max(.04, (first + .25 - lay) / max(kt + (0 if more else kx), 1))   # it is piled up while it is being claimed
    def items(t):
        made = []
        for k in range(kt):
            z = (k + .5) * under / kt; u = t - lay - k * gap
            if u <= 0: continue
            known = t > cue + .25 + .03 * k; made.append(Item(texture(s.id, ("true" if k % 2 else "true2") if known else ("false" if k % 2 else "false2")), mesh=rod(W, 1.5, round(under / kt * .94, 3)), basis=held(np.eye(4), .05 * math.sin(k * 2.3), y, z + drop(u, 2.6), rz=.03 * math.sin(k * 1.7)), fibre=.5))
        for k, (z, a, v, up, sx, sy, late) in enumerate(flies):
            box = rod(W, 1.5, round(extra / kx * .94, 3)); key = "true" if k % 2 else "true2"
            if more:   # there was more than was said: it goes on up, piece by piece
                u = t - cue - k * .07
                if u > 0: made.append(Item(texture(s.id, key), mesh=box, basis=held(np.eye(4), .05 * math.sin(k * 2.3 + 1), y, z + drop(u, 2.6), rz=.03 * math.sin(k * 1.7)), fibre=.5))
                continue
            u = t - lay - (kt + k) * gap; q = t - cue - late; key = "false" if k % 2 else "false2"
            if u <= 0: continue
            if q <= 0: made.append(Item(texture(s.id, key), mesh=box, basis=held(np.eye(4), .05 * math.sin(k * 2.3 + 1), y, z + drop(u, 2.6), rz=.03 * math.sin(k * 1.7)), fibre=.5)); continue
            g = 13.0; land = (up + math.sqrt(up * up + 2 * g * max(z - .08, 0))) / g; w = min(q, land); on = ease((q - land) / .15) if q > land else 0; x1, y1 = v * math.cos(a) * w * 1.25, (.35 * v * abs(math.sin(a)) + 1.9) * w   # it falls away behind, never over what is written in front; e = 1 - on; made.append(Item(texture(s.id, key), mesh=box, basis=held(np.eye(4), x1, y + y1, max(z + up * w - g * w * w / 2, .09 + .02 * (k % 4)), rx=sx * w * e, ry=sy * w * e, rz=a + 2 * w), fibre=.5))
        u = clamp((t - cue + .1) / .4)
        if u > 0:   # the height that was claimed stays drawn in wire
            e = W / 2 + .16; q = [(-e, y - .95, H), (e, y - .95, H), (e, y + .95, H), (-e, y + .95, H), (-e, y - .95, H)]; made.append(Item(texture(s.id, "wire"), mesh=tube(q, .03), fibre=.1)); made += [Item(texture(s.id, "wire"), mesh=tube([(x, y - .95, H), (x, y - .95, H * (1 - u))], .022), fibre=.1) for x in (-e, e)]
        return made
    s.extra.append(items); col = (-W / 2 - .3, y - .8, 0, W / 2 + .3, y + .8, max(H, h) + .3); wl = 3.6 if not tall else 3.3
    if not tall: desk.tag("said", -1.75, y - .9, wl, first, high=1.45, side=1, tilt=.01); desk.tag("real", 1.75, y - .9, wl, cue + .45, high=1.45, side=-1, tilt=.01)
    else: desk.tag("said", -.15, y - 2.3, wl, first, high=1.35, side=1, tilt=.01); desk.tag("real", .15, y - 2.3, wl, cue + .45, high=1.35, side=-1, tilt=.01)
    s.sounds += [(lay + .3 + gap * k, "tap", .4) for k in range(kt + (0 if more else kx))]; desk.boom(cue, .9, "rip" if not more else "thud", .9)
    if not more: desk.burst(cue, 0, y + .5, H * .8, 3.0, .5, flat=False); desk.bits(cue, 0, y, H * .8, 16, 4.0, 4.0, .2)
    if d.get("label"): desk.tag("title", 0, y - 3.8, 5.0, high=.95)
    desk.look(s.start, [col, "said"], .96, -.12, 1.8, 7.0); desk.look(then(s, cue - .3), [col, "said", "real"], .92, .08, 1.6, 7.0); desk.look(last(s), [col, "said", "real", "title"], .88, .04, 1.6); sharpen(s, y, 1.8)


# --- the snowball: it grows because it rolls

def snowball_times(b, said, start): return spaced(b["snowball"]["steps"], said, start, 1.4, .5)


def snowball_hold(b, said, start): return snowball_times(b, said, start)[-1] + 1.4 + READ


def snowball_sheets(b):
    jobs = common(b) | plain(b, hill="sage", edge="bone", stop="oxblood"); jobs[texture(b["id"], "ball")] = ("flow-ball", {})
    for i, q in enumerate(b["snowball"]["steps"]): jobs |= label(b, f"step{i}", q)
    return jobs


def scrap_ball(a, seed):
    """Wound from strips of paper, so that it can be seen to turn."""
    w, h = 900, 450; c = stock.paper(w, h, "cream", seed, .7); r = random.Random(seed)
    for tint_, k in (("oxblood", 7), ("teal", 6), ("mustard", 6), ("charcoal", 4)):
        q = stock.paper(w, h, tint_, seed + k, .5); m = stock.letters(w, h, lambda d: [d.line([(x + r.uniform(-14, 14), y + 40 * math.sin(x / 130 + y)) for x in range(0, w + 60, 60)], fill=235, width=r.randrange(10, 26)) for y in (r.uniform(0, h) for _ in range(k))])[..., None]; c = c * (1 - m) + q * m
    return stock.pack(c, np.ones((h, w), "f4"))


@functools.lru_cache(None)
def round_ball(): return lathe([(math.cos(a) or .001, math.sin(a)) for a in np.linspace(-math.pi / 2 + .02, math.pi / 2 - .02, 16)], 30)


def snowball(s):
    b, d = s.b, s.b["snowball"]; rows = d["steps"]; n = len(rows); at = snowball_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.0); big = max(q["value"] for q in rows) or 1; R = 1.55 if not tall else 1.25; size = [max(R * math.sqrt(q["value"] / big), .09) for q in rows]; half = 5.6 if not tall else 3.3; slope = .20 if not tall else .32; y = 1.0; x = [-half + .5 + (2 * half - 1.0 - R) * i / (n - 1) for i in range(n)]; low = .35; rise = lambda q: low + (half - q) * math.tan(slope)
    def ball(t):
        p, r = x[0], size[0]
        for i in range(1, n): long = at[i] - at[i - 1] - .25; u = clamp((t - at[i] + long) / long); e = u * u * (1.6 - .6 * u) if i < n - 1 or n == 2 else u * u * (2 - u); p += (x[i] - x[i - 1]) * e; r += (size[i] - size[i - 1]) * e ** 1.6
        if t > at[-1]: p += .10 * math.exp(-3 * (t - at[-1])) * math.sin(12 * (t - at[-1]))
        return p, r
    knots = np.arange(s.start - .1, s.end + 6, .04); run = np.array([ball(t) for t in knots]); spin = np.concatenate([[0], np.cumsum(np.diff(run[:, 0]) / np.maximum(run[1:, 1], .05))])
    hill = prism([(-half, 0), (half, 0), (half, low), (-half, rise(-half))], 2.4); snow = prism([(-half, rise(-half)), (half, low), (half, low + .10), (-half, rise(-half) + .10)], 2.5)
    def items(t):
        p, r = ball(t); turn_ = float(np.interp(t, knots, spin)); c = math.cos(slope); m = upright(0, y, 0, 0); made = [Item(texture(s.id, "hill"), mesh=hill, basis=m, fibre=.6), Item(texture(s.id, "edge"), mesh=snow, basis=m, fibre=.5), Item(texture(s.id, "ball"), mesh=round_ball(), basis=held(np.eye(4), p + r * math.sin(slope), y, rise(p) + .10 / c + r * c, ry=turn_) @ held(np.eye(4), rx=.5) @ np.diag([r, r, r, 1]), fibre=.6)]
        return made
    s.extra.append(items); names = [f"step{i}" for i in range(n)]; gap = (x[-1] - x[0]) / (n - 1)
    for i in range(n):
        if not tall or n < 3: desk.tag(f"step{i}", x[i], y - 2.35, min(gap - .15, 3.6), at[i], high=1.3, tilt=.01)
        else: desk.tag(f"step{i}", x[i] * .62, y - 2.2 - 1.35 * (i % 2 if n < 4 else i % 3), 2.6, at[i], high=1.05, tilt=.01)
        desk.boom(at[i], .15 + .5 * size[i] / R, "thud", .3 + .5 * size[i] / R)
    s.sounds += [(at[i - 1] + .4, "slide", .5) for i in range(1, n)]; full = (-half, y - 1.2, 0, half + .3, y + 1.0, max(rise(x[i]) + 2 * size[i] for i in range(n)) + .2)
    if d.get("label"): desk.tag("title", 0, y - (3.7 if not tall else 6.0), 5.0, high=.95)
    near = lambda i: (x[i] - 1.3 - size[i], y - 1.2, max(rise(x[i]) - 1.2, 0), x[i] + 1.3 + size[i], y, rise(x[i]) + 2 * size[i] + .3); desk.look(s.start, [near(0), (x[0], y - 2.6, 0)], .98, -.10, 1.6, 6.5)
    for i in range(1, n): desk.look(then(s, at[i] - .7), [near(i - 1), near(i), names[i]], .96, .06 * (-1) ** i, 1.5, 7.0)
    desk.look(last(s), [full, *names, "title"], .92, .04, 1.5); sharpen(s, y, 1.4)


# --- ruled out: one by one they fall, and what is left still stands

def ruled_times(b, said, start): d = b["ruled"]; at = spaced(d["out"], said, start, 1.15, 1.0); return at, (max(said(d["left"]) if d["left"].get("cue") else at[-1] + 1.3, at[-1] + 1.0) if d.get("left") else None)


def ruled_hold(b, said, start): at, end = ruled_times(b, said, start); return (end or at[-1]) + 1.4 + READ


def ruled_sheets(b):
    d = b["ruled"]; jobs = common(b) | plain(b, ball="oxblood", foot="charcoal", stand="mustard", back="mustard")
    for i, q in enumerate(d["out"]): jobs |= label(b, f"out{i}", q) | plain(b, **{f"board{i}": ("teal", "navy", "sage", "charcoal")[(i + hash_of(b["id"])) % 4]})
    return jobs | (label(b, "left", d["left"]) if d.get("left") else {})


def ruled(s):
    b, d = s.b, s.b["ruled"]; rows = d["out"]; n = len(rows); at, end = ruled_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.6); keys = [f"out{i}" for i in range(n)]; r = random.Random(hash_of(s.id)); keep = r.randrange(n + 1) if end else None
    if end: keys.insert(keep, "left")
    m = len(keys); per = (4 if m > 5 else m) if not tall else 2; lines = -(-m // per); gap = {1: 3.6, 2: 3.5, 3: 3.2, 4: 3.0, 5: 2.8}[per] if not tall else 3.3; WB, HB, at_ = gap - .35, 2.5, .64; size, spot = {}, {}
    for k, key in enumerate(keys):
        a = s.k.aspect[texture(s.id, key)]; w = min(gap - .5, 1.25 * a); size[key] = (w, w / a); line = k // per; here = min(per, m - line * per); spot[key] = ((k % per - (here - 1) / 2) * gap, 1.6 - line * 3.5)
    fell = {f"out{i}": at[i] for i in range(n)}; low = .10
    def tipped(u):
        """How far over it is: pushed, faster and faster, down flat, with one small bounce."""
        if u <= 0: return 0.0
        a = .25 * u + 5.6 * u * u
        if a < 1.45: return a
        v = u - .49; return 1.45 - .16 * abs(math.sin(9 * v)) * math.exp(-7 * v)
    def items(t):
        made = []
        for k, key in enumerate(keys):
            w, h = size[key]; x, y = spot[key]; up = step(t - s.start + .5 - .05 * k, 9, 5); hit = fell.get(key); a = .16 + (tipped(t - hit) if hit is not None else 0); z = low
            if key == "left" and end: e = step(t - end, 7, 3); y -= .8 * clamp(e); z += .35 * e; made.append(Item(texture(s.id, "stand"), mesh=disc(1, .3, 40), basis=held(np.eye(4), x, y, .15 * clamp(e) - .1) @ np.diag([WB * .62 * max(e, .02), .75 * max(e, .02), max(e, .02), 1]), fibre=.5))
            q = upright(x, y, z, a + 1.35 * (1 - up)); made += [Item(texture(s.id, "back" if key == "left" else f"board{key[3:]}"), mesh=rod(round(WB, 2), HB, .16), basis=held(q, y=HB / 2, z=-.09), fibre=.5), Item(texture(s.id, key), w=w, h=h, basis=held(q, y=HB * at_, z=.02), fibre=.5)]
        for i in range(n):   # what knocks it over
            x, y = spot[f"out{i}"]; u = t - at[i] + .55; side = -1 if x > 0 else 1
            if u <= 0: continue
            e = clamp(u / .55); p0, p1 = np.array([x + side * 2.2, y - 6.5, 1.2]), np.array([x, y - .30, 1.5]); q = p0 + (p1 - p0) * e; q[2] += 2.2 * e * (1 - e)
            if u > .55: v = u - .55; q = p1 + np.array([side * .9 * (1 - math.exp(-2 * v)), -.95 * (1 - math.exp(-2.2 * v)), 0]); q[2] = .24 + drop(v, 1.26)
            made.append(Item(texture(s.id, "ball"), mesh=marble(), basis=held(np.eye(4), *q, rx=-7 * u) @ np.diag([.5, .5, .5, 1]), gloss=.4, fibre=.1))
        return made
    s.extra.append(items); s.sounds += [(s.start + .1 + .05 * k, "flap", .4) for k in range(m)]
    for t in at: desk.boom(t, .4, "clack", .8); s.sounds.append((t + .5, "slap", .7))
    for key in keys:
        w, h = size[key]; x, y = spot[key]; a = .16 + (1.45 if key in fell else 0); y -= .8 if key == "left" else 0; z = low + (.35 if key == "left" else 0); desk.where[key] = [(x + i * w / 2, y + (HB * at_ + j * h / 2) * math.sin(a), z + (HB * at_ + j * h / 2) * math.cos(a)) for i in (-1, 1) for j in (-1, 1)]
    box = lambda key: (spot[key][0] - WB / 2 - .1, spot[key][1] - .9, 0, spot[key][0] + WB / 2 + .1, spot[key][1], HB + .3); full = [box(k) for k in keys]
    if end: x, y = spot["left"]; desk.burst(end + .1, x, y + .35, 2.0, 4.6, .8, flat=False); s.sounds.append((end, "stamp", .7))
    if d.get("label"): desk.tag("title", 0, spot[keys[-1]][1] - 2.4, 5.0, high=.95)
    desk.look(s.start, full, .82, -.10, .8, 7.0)
    for i in range(0, n, 2): desk.look(then(s, at[i] - .4), full, .78, .07 * (-1) ** (i // 2), .7, 7.0)
    if end: desk.look(then(s, end - .1), [box("left"), (spot["left"][0] - 2.6, spot["left"][1] - .8, .2), (spot["left"][0] + 2.6, spot["left"][1], .2)], .84, .06, .8, 6.5)
    desk.look(last(s), [*full, *keys, "title"], .52, .03, .6)


SHOTS = {"streams": (streams, streams_sheets, streams_hold), "reaction": (reaction, reaction_sheets, reaction_hold), "sift": (sift, sift_sheets, sift_hold), "web": (web, web_sheets, web_hold), "trial": (trial, trial_sheets, trial_hold), "weigh": (weigh, weigh_sheets, weigh_hold), "needle": (needle, needle_sheets, needle_hold), "tape": (tape, tape_sheets, tape_hold), "claim": (claim, claim_sheets, claim_hold), "snowball": (snowball, snowball_sheets, snowball_hold), "ruled": (ruled, ruled_sheets, ruled_hold)}
PAPERS = {"flow-dial": dial_face, "flow-ball": scrap_ball}
