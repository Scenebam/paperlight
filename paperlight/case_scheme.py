"""How schemes are built and how they come down: a tower of recruits, a valuation blown up like a balloon, a house of cards, the rug pulled from under everybody."""
import functools
import math
import random

import numpy as np

import fit
import physics
import stock
from acts import clamp, ease, out
from case_kit import G, Desk, after, block, carrier, carriers, common, disc, drop, hash_of, held, landing, pick, pop, spaced, swing, upright
from case_money import label, name_of, unit_of, worth
from counters import turn_up
from lens import Item, lathe, tube, turn
from tally import prism, slab, texture

READ = 1.8
TINTS = ("oxblood", "teal", "mustard", "navy", "sage", "charcoal")


def crowd_sheets(b, n=6): return {texture(b["id"], f"person{k}"): ("count-person", {"kind": k, "tint": ("teal", "mustard", "rose", "sage", "navy", "kraft")[(k + hash_of(b["id"])) % 6]}) for k in range(n)} | {texture(b["id"], "boss"): ("count-person", {"kind": 3, "tint": "oxblood"})}


def figure(id, key, x, y, z, h, a=0.0, ry=0.0, turnz=0.0):
    """A paper person standing on their feet, leaning back by a."""
    m = np.eye(4); q = turn_up(math.pi / 2 - a, ry); m[:3, :3] = turn(rz=turnz) @ q; f = m[:3, :3] @ np.array([0, h / 2, 0]); m[:3, 3] = x + f[0], y + f[1], z + .02 + max(f[2], .03); return Item(texture(id, key), basis=m, w=h * .484, h=h, fibre=.4)


# --- the pyramid: everybody stands on the shoulders of the newest

STOREY, RINGS = 1.62, (1, 5, 9, 14, 19, 24)


def pyramid_times(b, said, start):
    rows = b["pyramid"]["levels"]; at = spaced(rows, said, start, 1.25, .3); fall = after(b, "fall_cue", said, start, at[-1] + 1.5) if b["pyramid"].get("fall_cue") or b["pyramid"].get("falls") else None; return at, fall


def pyramid_hold(b, said, start): at, fall = pyramid_times(b, said, start); return (fall + 1.6 + .34 * len(at) if fall else at[-1] + 1.2) + READ


def pyramid_sheets(b):
    d = b["pyramid"]; jobs = common(b) | carriers(b, "coin", unit_of(b)) | crowd_sheets(b)
    for i, q in enumerate(d["levels"]): jobs |= label(b, f"level{i}", q); jobs[texture(b["id"], f"tier{i}")] = ("case-plain", {"tint": TINTS[(i + hash_of(b["id"])) % 6]})
    return jobs


def pyramid(s):
    b, d = s.b, s.b["pyramid"]; rows = d["levels"]; n = len(rows); at, fall = pyramid_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=9.5); r = random.Random(hash_of(s.id)); radius = [.75 + .92 * i for i in range(n)]; cx, cy = (0, 1.6) if tall else (-1.8, 1.6); side = 1; H = 1.42
    def lifted(i, t):
        """How high the floor of level i is: every level that joins underneath raises all those above it."""
        return sum(STOREY * ease((t - at[j]) / .75) for j in range(i + 1, n)) + .10
    crash = {i: fall + .30 * (n - 1 - i) for i in range(n)} if fall else {}   # the newest go first, and each storey drops when those holding it are gone
    def floor(i, t):
        z = lifted(i, t)
        if fall:
            for j in range(i + 1, n):
                u = t - crash[j] - .12
                if u > 0: z -= STOREY - drop(u, STOREY)
        return max(z, .06 + .115 * (n - 1 - i))   # what has come down lies on top of what came down before it
    seats = []
    for i in range(n):
        want = rows[i].get("count"); k = min(RINGS[i], want) if type(want) is int and want > 0 else RINGS[i]; k = 1 if i == 0 else max(k, 2); seats.append([(0, 0)] if k == 1 else [((radius[i] - .32) * math.sin(math.tau * (c + .5 * (i % 2)) / k), -(radius[i] - .32) * math.cos(math.tau * (c + .5 * (i % 2)) / k)) for c in range(k)])
    ways = [[(r.uniform(1.8, 4.6), r.uniform(-.5, .5), r.uniform(0, .16), r.uniform(-1.2, 1.2)) for _ in q] for q in seats]
    def items(t):
        made = []
        for i in range(n):
            if t < at[i] and i: continue
            z = floor(i, t); grown = 1 if i == 0 else ease((t - at[i]) / .5); sway = .02 * math.sin(t * 1.4) * i; wob = .05 * math.sin((t - crash.get(0, 1e9)) * 17) * math.exp(-3 * (t - crash[0])) if fall and t > crash[0] else 0
            made.append(Item(texture(s.id, f"tier{i}"), mesh=disc(round(radius[i] + .12, 3), .10, 44), basis=held(np.eye(4), cx, cy, z - .05, rx=wob, ry=wob * .7) @ np.diag([max(grown, .02), max(grown, .02), 1, 1]), fibre=.6))
            for c, (x, y) in enumerate(seats[i]):
                key = "boss" if i == 0 else f"person{(c * 5 + i) % 6}"; a = .10 + .03 * math.sin(t * 1.3 + c * 1.7 + i); up = grown if i else 1; px, py, pz, tz = cx + x, cy + y, z, 0
                if i and t < at[i] + .7: a = a + 1.45 * (1 - ease((t - at[i] - .12 - .016 * c) / .5))
                if fall and t >= crash[i] + ways[i][c][2] and i:
                    u = t - crash[i] - ways[i][c][2]; far, tw, _, spin = ways[i][c]; ang = math.atan2(y, x) + tw; q = 1 - math.exp(-2.6 * u); px += far * q * math.cos(ang); py += far * q * math.sin(ang) * .8; px = min(px, cx + radius[-1] + .5) if not tall else px; py = max(py, cy - radius[-1] - .1 + .08 * (c % 5)) if tall else py; pz = max(z, .05) if u < .05 else .08 + .01 * (c % 9) + max(0, (z - .1) * (1 - (u / .4) ** 2)) + .5 * abs(math.sin(min(u * 4, math.pi))) * math.exp(-2 * u); a = min(1.52, .1 + 5.5 * u) * (1 if y > 0 else -1); tz = spin * q
                if fall and i == 0 and t > crash[0]: a = .1 + .5 * math.sin((t - crash[0]) * 9) * math.exp(-2.2 * (t - crash[0]))
                made.append(figure(s.id, key, px, py, pz, H * (1.12 if i == 0 else 1) * max(up, .05), a, turnz=tz))
        if n > 1 and d.get("pays", True):   # what the newest pay in climbs hand over hand to the top
            for i in range(1, n):
                for c in range(min(6, len(seats[i]))):
                    begin = at[i] + 1.0 + .17 * c; long = .62; every = 1.35; u = t - begin
                    if u < 0 or fall and t > fall - .1: continue
                    u = (u % every) / long; k = int((t - begin) // every)
                    if u >= 1: continue
                    x, y = seats[i][(c * 7 + k * 3) % len(seats[i])]; x2, y2 = seats[i - 1][(c + k) % len(seats[i - 1])]; z0, z1 = floor(i, t) + H, floor(i - 1, t) + H * .9; e = ease(u) * .5 + u * .5; p = (cx + x + (x2 - x) * e, cy + y + (y2 - y) * e - .25 * math.sin(math.pi * u), z0 + (z1 - z0) * e + .75 * 4 * u * (1 - u)); made.append(Item(texture(s.id, "coin"), mesh=disc(.19, .06, 18), basis=held(np.eye(4), *p, rx=1.1 + 6 * u, rz=c), gloss=.55, fibre=.1))
        return made
    s.extra.append(items); rise = lambda i: lifted(i, 1e9); out_ = radius[-1] + .5
    for i, t in enumerate(at):
        if i: desk.boom(t + .1, .35, "whoosh", .5); s.sounds += [(t + .15 + .07 * c, "flap", .35) for c in range(min(5, len(seats[i])))]
        if texture(s.id, f"level{i}") in s.k.aspect: tier = (lambda now, i=i: lifted(i, now)); desk.sign(f"level{i}", cx + (radius[i] + .5 if not tall else 0), cy + (.3 if not tall else -radius[-1] - .75 - 1.0 * i), 3.6, t + .35 if i else s.start - 9, until=None if tall or not fall else crash[i] + .1 if i else None, high=1.2 if not tall else .95, z=(lambda now, i=i: floor(i, now) + .1) if not tall else 0, lean=.32, left=True) if not tall else desk.tag(f"level{i}", cx, cy - out_ - .9 - 1.75 * i, 4.2, t + .35 if i else s.start - 9, high=1.05)
    if fall:
        desk.bits(fall + .1, cx, cy - .6, 1.2, 26, 4.6, 7.0, .28); s.sounds.append((fall, "rip", .8))
        for i in range(1, n): desk.boom(crash[i] + .12 + landing(STOREY), .75, "thud", .85)
    if d.get("label"): desk.tag("title", cx, cy - out_ - (.8 if not tall else 1.1 + 1.15 * n), 4.8, high=1.0)
    top = rise(0) + 1.7; stood = (cx - radius[-1], cy - radius[-1], 0, cx + radius[-1], cy, top); names = [f"level{i}" for i in range(n)]; desk.look(s.start, [(cx - 1.4, cy - .6, 0, cx + 1.4, cy, 2.0), "level0"], .98, -.16, 1.0, 8.0)
    for i in range(1, n): z = sum([STOREY] * i) + 1.8; desk.look(at[i] + .8, [(cx - radius[i], cy - radius[i], 0, cx + radius[i], cy, z)] + ([(cx + radius[k] + 3.6, cy, STOREY * (i - k)) for k in range(i + 1)] if not tall else names[:i + 1]), .98 - .05 * i, .10 * (-1) ** i, z * .5)
    last = [stood, "title", *names]
    if fall: desk.look(max(fall - .1, s.shots[-1][0] + .3), last, .86, -.12, top * .5); desk.look(fall + 1.0, last, .92, .02, 2.0)
    desk.look(max(s.end + .1, s.shots[-1][0] + .5), [(cx - radius[-1] - (2 if fall else 0), cy - radius[-1] - (1 if fall else 0), 0, cx + radius[-1] + (2 if fall else 0), cy, 2.2 if fall else top), "title", *([] if fall and not tall else names)], .80, .10, 1.4)


# --- the balloon: a figure blown up breath by breath

def balloon_times(b, said, start):
    d = b["balloon"]; at = spaced(d["steps"], said, start, 1.15, .35); go = after(b, "end_cue", said, start, at[-1] + 1.4) if d.get("ends") else None; return at, go


def balloon_hold(b, said, start): at, go = balloon_times(b, said, start); return (go + (2.9 if b["balloon"].get("ends") == "leak" else 1.7) if go else at[-1] + 1.0) + READ


def balloon_sheets(b):
    d = b["balloon"]; jobs = common(b); a, c = [("oxblood", "bone"), ("teal", "mustard"), ("mustard", "charcoal"), ("navy", "cream")][hash_of(b["id"]) % 4]; jobs[texture(b["id"], "skin")] = ("case-gores", {"a": a, "b": c}); jobs[texture(b["id"], "shred0")] = ("case-plain", {"tint": a}); jobs[texture(b["id"], "shred1")] = ("case-plain", {"tint": c})
    for i, q in enumerate(d["steps"]): jobs |= label(b, f"step{i}", q)
    if d.get("after"): jobs |= label(b, "after", d["after"])
    jobs[texture(b["id"], "weight")] = ("case-plain", {"tint": "charcoal"}); return jobs


def gores(a, seed):
    w, h = 1200, 600; x = np.arange(w)[None]; k = ((x // (w // 12)) % 2 == 0)[..., None]; c = np.where(np.broadcast_to(k, (h, w, 1)), stock.paper(w, h, a["a"], seed, .4), stock.paper(w, h, a["b"], seed + 1, .4)); seam = np.clip(2.4 - np.abs(np.mod(x + 50, 100) - 50), 0, 1)[..., None]; return stock.pack(c * (1 - .45 * seam), np.ones((h, w), "f4"))


@functools.lru_cache(None)
def skin(): a = np.linspace(-math.pi / 2, math.pi / 2, 30); return lathe([(max(math.cos(q) * (1 + .10 * math.sin(q)), .02), math.sin(q) - (.18 * (1 - math.cos(q)) if q < 0 else 0)) for q in a], 48)


def balloon(s):
    b, d = s.b, s.b["balloon"]; rows = d["steps"]; at, go = balloon_times(b, s.when, s.start); ends = d.get("ends"); tall = fit.tall(s); desk = Desk(s, back=9.0); most = max(q["value"] for q in rows) or 1; sizes = [.55 + 1.95 * (max(q["value"], 0) / most) ** .5 for q in rows]; cx, cy = (0, 1.4) if tall else (-2.7, 1.4); r = random.Random(hash_of(s.id))
    def big(t):
        v = .34
        for i, a in enumerate(at):
            if t < a: break
            u = t - a; w = clamp(u / .75); w = (math.floor(w * 3) + ease((w * 3) % 1)) / 3 if w < 1 else 1; v = v + (sizes[i] - v) * w + .07 * sizes[i] * math.exp(-4 * max(u - .6, 0)) * math.sin(max(u - .6, 0) * 15)   # three breaths, then it settles
        return v
    rope = 1.7; peak = 2.0 + rope + 2 * max(sizes)
    def spot(t): v = big(t); lift = min(1, .25 + v / 1.4); return cx + .22 * math.sin(t * .9) + .05 * math.sin(t * 2.3), cy, .5 + rope * lift + v * 1.1 + .10 * math.sin(t * 1.3), v
    shreds = [(r.uniform(0, math.tau), r.uniform(-1, 1), r.uniform(2.2, 6.4), r.uniform(-1.5, 5.5), r.uniform(.5, 1.0), r.uniform(-8, 8), r.uniform(-8, 8), i % 2) for i in range(38)]
    def lost(t):
        """Let go: it races about, giving out its breath, and drops empty."""
        u = t - go; k = clamp(u / 2.1); x, y, z, v = spot(go); wide = 3.3 if not tall else 2.2; a = u * 5.2 + 1.2 * math.sin(u * 3.1); e = math.sin(math.pi * k); v = max(v * (1 - k) ** .8, .24); return x + 1.5 * ease(k) + wide * e * math.cos(a), y - .3 + 1.1 * e * math.sin(a * 1.3) - .9 * ease(k), (z * (1 - k) ** .9 + 1.7 * e * (1 + .6 * math.sin(a)) + .2), v, a
    def items(t):
        made = [Item(texture(s.id, "weight"), mesh=block(.9, .7, .34), x=cx, y=cy, z=.17, fibre=.5)]
        if go and t >= go and ends != "leak":
            u = t - go; x0, y0, z0, v = spot(go)
            for a, el, sp, up, w, sx, sy, k in shreds:
                g = 7.5; pz = z0 + v * el * .8; land = (up + math.sqrt(up * up + 2 * g * pz)) / g; q = min(u, land); on = q >= land; slow = sp * (1 - math.exp(-1.5 * q)) / 1.5 + v * .8; sx_ = min(x0 + slow * math.cos(a), 99 if tall else lx - 4.3 + .4 * math.sin(a * 9)); sy_ = max(y0 + slow * math.sin(a) * .75, ly + 1.4 + .3 * math.sin(a * 7) if tall else -9); made.append(Item(texture(s.id, f"shred{k}"), w=.62 * v / 1.6 * w + .15, h=.95 * v / 1.6 * w + .15, x=sx_, y=sy_, z=.06 + .01 * k if on else pz + up * q - g * q * q / 2, rx=0 if on else sx * q, ry=0 if on else sy * q, rz=a + 1.4 * math.sin(q * 3), fibre=.7, grid=(6, 6), curl=((0, 0, 1, .2, .35, .9),)))
            s_ = np.linspace(0, 1, 26); fall = 1 - clamp(u / .55) ** 2; made.append(Item("thread", mesh=tube(np.column_stack([cx + 1.3 * s_ * (1 - fall) + .3 * np.sin(s_ * 9) * (1 - fall), cy - .5 * s_ * (1 - fall) - .1, .36 * (1 - s_) + .05 + s_ * z0 * .55 * fall]), .035), fibre=0)); return made
        if go and t >= go: x, y, z, v, a = lost(t); m = held(np.eye(4), x, y, z, ry=a + 1.5, rx=.5 * math.sin(a)) @ np.diag([v * (.8 + .06 * math.sin(t * 60)), v * .8, v * 1.1, 1]); made.append(Item(texture(s.id, "skin"), mesh=skin(), basis=m, fibre=.5, gloss=.15)); return made
        x, y, z, v = spot(t); shake = .03 * math.sin(t * 55) * ease((t - go + .7) / .6) if go and t > go - .7 else 0; m = held(np.eye(4), x + shake, y, z, ry=.10 * math.sin(t * .9), rz=t * .22) @ np.diag([v, v, v * 1.08, 1]); made += [Item(texture(s.id, "skin"), mesh=skin(), basis=m, fibre=.5, gloss=.15)]
        q = np.linspace(0, 1, 26); foot = z - v * 1.28; made.append(Item("thread", mesh=tube(np.column_stack([cx + (x - cx) * q ** 1.5 + .16 * np.sin(q * math.pi * 2 + t * 1.4) * (1 - q) * q * 2, np.full(26, cy), .34 + (foot - .34) * q]), .035), fibre=0)); made.append(Item(texture(s.id, "shred0"), mesh=prism([(-.16, -.12), (.16, -.12), (0, .14)], .12), basis=upright(x + shake, y, foot, 0), fibre=.5)); return made
    s.extra.append(items); lx, ly = (0, cy - 2.6) if tall else (3.0, cy - .4); ends_ = [*at[1:], go if d.get("after") else None]
    for i, (a, stop) in enumerate(zip(at, ends_)):
        s.sounds += [(a + .25 * k, "whoosh", .35 + .1 * k) for k in range(3)]
        if texture(s.id, f"step{i}") in s.k.aspect:
            if tall: desk.tag(f"step{i}", lx, ly, 5.6, a + .3, until=stop + .25 if stop else None, high=2.1)
            else: desk.sign(f"step{i}", lx, ly, 6.2, a + .3, until=stop + .25 if stop else None, high=2.6, z=1.5)
    if go:
        x0, y0, z0, v0 = spot(go)
        if ends != "leak": desk.burst(go, x0, y0 - .3, z0, 6.0, .42, flat=False, lean=.4); desk.boom(go, 1.0, "rip", 1.0); s.sounds.append((go, "clack", 1.0)); desk.bits(go, x0, y0, z0, 24, 5, 3.0, .24)
        else: s.sounds += [(go + .3 * k, "whoosh", .8 - .1 * k) for k in range(6)]; desk.boom(go + 2.2, .3, "slap", .6)
        late = go + (.9 if ends != "leak" else 2.2)
        if d.get("after") and texture(s.id, "after") in s.k.aspect: desk.tag("after", lx, ly, 5.6, late, high=2.1) if tall else desk.sign("after", lx, ly, 6.2, late, high=2.6, z=1.5)
        elif texture(s.id, f"step{len(at) - 1}") in s.k.aspect: pass
    if d.get("label"): desk.tag("title", (cx + lx) / 2, cy - 2.6 - 2.0 * tall, 5.0, high=1.0)
    names = [f"step{i}" for i in range(len(at))] + ["after"]; full = (cx - max(sizes) - .3, cy - .8, 0, cx + max(sizes) + .3, cy, .5 + rope + 2.3 * max(sizes) + .3); desk.look(s.start, [(cx - 1.6, cy - .6, 0, cx + 1.6, cy, 3.0)], 1.05, -.16, 1.6, 9.0)
    for i, a in enumerate(at): v = sizes[i]; desk.look(a + .55, [(cx - v, cy - .6, 0, cx + v, cy, .8 + rope + 2.3 * v), f"step{i}"], 1.04 - .04 * (i % 2), .10 * (-1) ** i, 2.2, 9.5)
    if go: desk.look(go + .25, [full, *names], 1.0, -.06, 2.0)
    desk.look(max(s.end + .1, s.shots[-1][0] + .6), [full if not go else (cx - 3.0 * (1 - .3 * tall), cy - 1.4, 0, cx + 2.4, cy, 2.6), *(names if not go else ["after" if d.get("after") else names[len(at) - 1]]), "title"], .92, .08, 1.6)


# --- the house of cards

def tents(n): return next(k for k in (2, 3, 4) if k * (k + 1) // 2 * 2 + k * (k - 1) // 2 >= max(n, 7))


def cards_times(b, said, start):
    d = b["cards"]; at = spaced(d["items"], said, start, .95, .35); go = after(b, "fall_cue", said, start, at[-1] + 1.3) if d.get("fall_cue") or d.get("falls", True) else None; return at, go


def cards_hold(b, said, start): at, go = cards_times(b, said, start); return (go + 2.4 if go else at[-1] + 1.0) + READ


def cards_sheets(b):
    d = b["cards"]; jobs = common(b); base = hash_of(b["id"])
    for i, q in enumerate(d["items"]): jobs[texture(b["id"], f"name{i}")] = ("caption", {"text": name_of(q)})
    for i in range(4): jobs[texture(b["id"], f"card{i}")] = ("case-card", {"tint": TINTS[(i + base) % 5], "suit": i})
    return jobs


def card(a, seed):
    """The back of a playing card."""
    w, h = 420, 600; c = stock.paper(w, h, "bone", seed, .4); m = stock.letters(w, h, lambda d: ([d.line((x, 40, x + h, 40 + h), fill=255, width=7) for x in range(-h, w, 44)], [d.line((x, 40 + h, x + h, 40), fill=255, width=7) for x in range(-h, w, 44)]))
    y, x = np.mgrid[:h, :w]; inside = ((x > 38) & (x < w - 38) & (y > 38) & (y < h - 38)).astype("f4"); edge = np.maximum(((x > 26) & (x < w - 26) & (y > 26) & (y < h - 26)).astype("f4") - inside, 0); q = stock.paper(w, h, a["tint"], seed + 1, .3); k = np.clip(inside * (1 - m * .85) + edge, 0, 1)[..., None]
    from_ = c * (1 - k) + q * k; u = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); r = 34; dx, dy = np.maximum(r - np.minimum(x, w - 1 - x), 0), np.maximum(r - np.minimum(y, h - 1 - y), 0); return stock.pack(from_, np.clip(r - np.hypot(dx, dy) + .5, 0, 1).astype("f4"))


L_, LEAN, THICK, DEEP = 1.62, .36, .05, 1.16


@functools.lru_cache(16)
def built(k, g, seed, pulled):
    """Where every card stands, storey by storey, and the fall once one is pulled away: real cards sliding off each other."""
    step = 2 * L_ * math.sin(LEAN) + .10; up = L_ * math.cos(LEAN); cards = []; z = 0.0
    for floor in range(k):
        m = k - floor; x0 = -(m - 1) * step / 2
        for i in range(m): x = x0 + i * step; cards += [(x - step / 4 + .012, z + up / 2, LEAN * -1, floor), (x + step / 4 - .012, z + up / 2, LEAN, floor)]
        z += up + .03
        if m > 1: cards += [(x0 + (i + .5) * step, z + .02, math.pi / 2, floor) for i in range(m - 1)]; z += .075
    r = random.Random(seed); bodies = [{"x": x, "y": y, "w": THICK, "h": L_ * .985, "rz": a, "grip": .32, "bounce": .05, "weight": 3, "spin": r.uniform(-.2, .2), "vx": (0 if n != pulled else 0) + r.uniform(-.12, .12)} for n, (x, y, a, _) in enumerate(cards)]
    bodies[pulled] |= {"x": -40.0, "held": True}; return cards, physics.run(0.0, 2.8, bodies, 0.0, 20 * g), z


def cards(s):
    b, d = s.b, s.b["cards"]; rows = d["items"]; n = len(rows); at, go = cards_times(b, s.when, s.start); tall = fit.tall(s); k = 3 if n <= 4 else 4; seed = hash_of(s.id) % 991; side = 1 if seed % 2 else -1; pulled = (2 * k - 1) if side > 0 else 0; all_, track, high = built(k, s.set["gravity"], seed, pulled); desk = Desk(s, back=8.5); y0 = 1.6; m = len(all_); early = [s.start + .1, *at[1:]]; share = [early[min(c * n // m, n - 1)] for c in range(m)]; first = {}
    when = []
    for c, a in enumerate(share): first.setdefault(a, 0); when.append(a + .075 * first[a]); first[a] += 1
    mesh = slab(DEEP * 1.0, L_, THICK, .06); r = random.Random(seed); odd = [(r.uniform(-.05, .05), r.uniform(-.06, .06), r.uniform(-1, 1)) for _ in all_]
    def items(t):
        made = []
        for c, (x, z, a, _) in enumerate(all_):
            if t < when[c]: continue
            dy, yaw, way = odd[c]; e = np.eye(4); py = y0 + dy
            if go and t >= go:
                if c == pulled: u = t - go; q = 1 - math.exp(-3.4 * u); x, z, a = x + side * 5.2 * q * (.62 if tall else 1), max(z * (1 - u / .5), .06 + 0) if u < .5 else .06, a + (side * math.pi / 2 - a) * ease(u / .5); py -= 2.4 * q
                else: x, z, a = track(c, t - go); u = t - go; py += way * 1.5 * ease(u / 1.4); yaw += way * .4 * ease(u / 1.4)
            else:
                f = 1 - ease((t - when[c]) / .34); z += 3.2 * f; a += way * 1.2 * f; tremble = .012 * math.sin(t * 31 + c) * ease((t - (go or 1e9) + .6) / .5); a += tremble + .004 * math.sin(t * 2 + c)
            e[:3, :3] = turn(rz=yaw) @ turn(ry=-a) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]); e[:3, 3] = x, py, z + .03; made.append(Item(texture(s.id, f"card{c % 4}"), mesh=mesh, basis=e, fibre=.4, gloss=.12))
        return made
    s.extra.append(items); s.sounds += [(w + .3, "tap", .4) for w in when]; wide = min(3.1, 12.6 / min(n, 4)); per = 2 if tall else 4 if n > 5 else n; per = max(per, 1)
    for i, a in enumerate(at): c, l = i % per, i // per; m_ = min(per, n - l * per); desk.tag(f"name{i}", (c - (m_ - 1) / 2) * (3.35 if tall else min(3.6, 13.5 / per)), y0 - 2.6 - 1.65 * l, 3.1 if tall or per >= 4 else 3.4, a + .25, high=.95)
    if go:
        s.sounds.append((go, "whoosh", .7)); s.sounds += [(h[0] + go, "clack" if h[1] > 2 else "flick", .5) for h in track.hits[::3] if h[0] > .1][:24]; desk.boom(go + .55, .7); desk.bits(go + .45, 0, y0 - .4, .4, 14, 4, 4, .22)
    if d.get("label"): desk.tag("title", 0, y0 - 2.6 - 1.15 * ((n - 1) // per + 1) - .15, 5.0, high=1.0)
    lines = [f"name{i}" for i in range(n)]; w = k * .62 + .7; house_ = (-w, y0 - .7, 0, w, y0, high + .4); desk.look(s.start, [(-w, y0 - .7, 0, w, y0, 1.8)], 1.02, -.30 * side, 1.0, 8.0)
    for i, a in enumerate(at[1:], 1): desk.look(max(a, s.shots[-1][0] + .3), [house_, *lines[:i + 1]], .98, -.24 * side * (1 - i / n) + .05, 1.4)
    if go: desk.look(max(go + .1, s.shots[-1][0] + .3), [house_, *lines], .92, .10 * side, 1.4)
    desk.look(max(s.end + .1, s.shots[-1][0] + .6), [(-w - (2 if go else 0), y0 - 1.2, 0, w + (2 if go else 0), y0, 1.6 if go else high + .3), *lines, "title"], .74, .20 * side, .7)


# --- the rug: what everybody was standing on, taken

def rug_times(b, said, start):
    d = b["rug"]; on = max(said(d["on"]) if d["on"].get("cue") else start + .3, start + .3); return on, max(said(d) if d.get("cue") else on + 1.8, on + 1.4)


def rug_hold(b, said, start): return rug_times(b, said, start)[1] + 2.0 + READ


def rug_sheets(b):
    d = b["rug"]; jobs = common(b) | carriers(b, "coin", unit_of(b)) | crowd_sheets(b) | label(b, "on", d["on"]) ; pair = [("oxblood", "mustard"), ("navy", "rose"), ("teal", "cream")][hash_of(b["id"]) % 3]; jobs[texture(b["id"], "rug")] = ("case-rug", {"a": pair[0], "b": pair[1]})
    for k in ("taken", "left"):
        if d.get(k): jobs |= label(b, k, d[k])
    return jobs


def carpet(a, seed):
    w, h = 1700, 820; c = stock.paper(w, h, a["a"], seed, .6); y, x = np.mgrid[:h, :w]; q = np.minimum(np.minimum(x - 60, w - 61 - x), np.minimum(y, h - 1 - y))
    def draw(d):
        for i, g in enumerate((34, 58, 150)): d.rectangle((60 + g, g, w - 60 - g, h - g), outline=255 if i != 1 else 170, width=11 if i != 1 else 5)
        for u in range(150, w - 150, 92): [d.polygon([(u, v), (u + 30, v + 28), (u, v + 56), (u - 30, v + 28)], fill=235) for v in (76, h - 132)]
        for u in range(3): cx = w * (.28 + .22 * u); [d.regular_polygon((cx, h / 2, k), 4, 45, outline=255, width=12) if k > 40 else d.regular_polygon((cx, h / 2, k), 4, 45, fill=255) for k in (150, 104, 36)]
        [d.line((u, v, u, v), fill=0) for u, v in ()]
    m = stock.letters(w, h, draw)[..., None]; c = c * (1 - .85 * m) + stock.paper(w, h, a["b"], seed + 1, .4) * .85 * m; weave = .93 + .07 * np.sin(y * 1.05) * np.sin(x * .7); fringe = np.where((x < 60) | (x >= w - 60), (np.mod(y, 16) < 9), 1).astype("f4"); return stock.pack(np.where(((x < 60) | (x >= w - 60))[..., None], np.array([.86, .80, .66]), c * weave[..., None]), fringe)


def rug(s):
    b, d = s.b, s.b["rug"]; on, go = rug_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=7.5); r = random.Random(hash_of(s.id)); side = 1 if hash_of(s.id) % 2 else -1; W, H = (6.4, 5.6) if tall else (10.4, 5.0); y0 = .9; cols, lines = (4, 3) if tall else (7, 3); many = min(d.get("people") or cols * lines, cols * lines); hgt = 1.75; folk = []
    for i in range(many): c, l = i % cols, i // cols; row = min(cols, many - l * cols); folk.append(((c - (row - 1) / 2) * (W - 1.8) / cols + r.uniform(-.08, .08), y0 + (1 - l) * 1.32 + r.uniform(-.06, .06), r.uniform(0, .1), r.uniform(.7, 1.25), r.uniform(-.7, .7)))
    coins = [(r.uniform(-.34, .34) * W, y0 - H / 2 + .45 + r.uniform(0, .35), r.uniform(0, 6), r.uniform(.2, .8)) for _ in range(9 if not tall else 5)]; coins = [q for i, q in enumerate(coins) if all(math.hypot(q[0] - o[0], q[1] - o[1]) > .72 for o in coins[:i])]
    long = .72
    def edge(t): return ease((t - go) / long) * .35 + clamp((t - go) / long) ** 2 * .65   # snatched: slow for an instant, then gone
    def items(t):
        made = []; u = t - go; e = edge(t) if u > 0 else 0; dx = side * e * (W + 14); rise = 1.1 * math.sin(math.pi * clamp(u / long)) if u > 0 else 0
        if u < long + .2:
            w = .03 if u < 0 else .16 * (1 - .4 * e); born = ease((t - s.start + .4) / .6); made.append(Item(texture(s.id, "rug"), w=W, h=H, x=dx, y=y0, z=.045 + w * 1.6 + .2 * rise, rz=side * .10 * e, fibre=.8, grid=(70, 24), wave=(w if u > 0 else .012, 1.6 if u > 0 else .8, .35, t * (26 if u > 0 else .8))))
        for i, (x, y, late, hard, tw) in enumerate(folk):
            begin = on + .03 * i - .5; key = f"person{(i * 5) % 6}"; px, a, tz, z = x, .10 + .025 * math.sin(t * 1.5 + i * 1.9), 0, .06
            if t < begin: a += 1.45
            elif t < begin + .5: a += 1.45 * (1 - ease((t - begin) / .5))
            v = u - late * .6
            if v > 0:   # the feet go with the rug, the head stays where it was
                q = 1 - math.exp(-3.2 * v); px = x + side * 1.5 * hard * q; f = clamp(v / .62); a = .1; roll = -side * math.pi / 2 * f * f; hop = .85 * hard * 4 * f * (1 - f) if f < 1 else .10 * abs(math.sin((v - .62) * 11)) * math.exp(-(v - .62) * 6); lay = ease((v - .45) / .35)
                m = np.eye(4); stand = turn_up(math.pi / 2 - .1, 0); flat = turn(rz=roll * 1.0 + tw * lay); m0 = turn(ry=-roll) @ stand; k = lay; mix = m0 * (1 - k) + flat * k; uq, _, vq = np.linalg.svd(mix); m[:3, :3] = uq @ np.diag([1, 1, np.linalg.det(uq @ vq)]) @ vq; m[:3, 3] = px - side * .45 * f, y, max(hgt / 2 * math.cos(roll), .05 + .012 * (i % 7)) + hop; made.append(Item(texture(s.id, key), basis=m, w=hgt * .484, h=hgt, fibre=.4)); continue
            made.append(figure(s.id, key, px, y, z, hgt, a))
        for i, (x, y, a, k) in enumerate(coins):   # the money goes with whoever has the rug
            begin = on + .25 + .06 * i
            if t < begin or u > long + .1: continue
            z = .14 + drop(t - begin, 3.0); made.append(Item(texture(s.id, "coin"), mesh=disc(.32, .10, 24), x=x + dx, y=y, z=z + (.2 + rise * .7 * k if u > 0 else 0), rz=a, rx=(5 * u * k if u > 0 else 0), gloss=.55, fibre=.1))
        return made
    s.extra.append(items); s.sounds += [(on + .1 * i, "flap", .35) for i in range(4)] + [(on + .6 + .08 * i, "clack", .35) for i in range(4)] + [(go, "rip", .8), (go + .06, "whoosh", 1.0)] + [(go + .62 + .05 * i, "thud", .5) for i in range(5)]; s.jolts += [(go + .1, .5), (go + .68, .9)]; desk.bits(go + .3, 0, y0 - 1, .3, 16, 3.6, 4.4, .24)
    below = y0 - H / 2 - .85
    if texture(s.id, "on") in s.k.aspect: desk.tag("on", 0, below - .1, 4.4, max(on, s.start) if d["on"].get("cue") else s.start - 9, high=1.4)
    if d.get("taken") and texture(s.id, "taken") in s.k.aspect: desk.tag("taken", side * (3.9 if not tall else 0), below - (.1 if not tall else 2.2), 3.5, go + 1.0, high=1.35, tilt=.05)
    if d.get("left") and texture(s.id, "left") in s.k.aspect: desk.tag("left", -side * (3.9 if not tall else 0), below - (.1 if not tall else 4.2), 3.5, go + 1.3, high=1.35)
    if d.get("label"): desk.sign("title", 0, y0 + H / 2 + 1.0, 5.6, s.start - 9, high=1.1, z=1.2)
    mat = (-W / 2, y0 - H / 2, 0, W / 2, y0 + H / 2, 1.4); desk.look(s.start, [(-W * .3, y0 - H / 2, 0, W * .3, y0 + 1, 1.8), "on"], .92, -.14 * side, .8); desk.look(max(go - .5, s.start + .5), [mat, "on"], .84, .02, .8); desk.look(go + .7, [mat, "on"], .80, .08 * side, .8); desk.look(max(s.end + .1, go + 1.5), [mat, "on", "taken", "left", "title"], .66, .12 * side, .6)


SHOTS = {"pyramid": (pyramid, pyramid_sheets, pyramid_hold), "balloon": (balloon, balloon_sheets, balloon_hold), "cards": (cards, cards_sheets, cards_hold), "rug": (rug, rug_sheets, rug_hold)}
PAPERS = {"case-gores": gores, "case-card": card, "case-rug": carpet}
