"""Shots that make one wonder: the sky turning over, something growing, a house lit room by room, a thing about to be opened, one world inside another, somebody small before something vast, lives drawn as threads, photographs falling on a table, and a letter as it is written."""
import functools
import math
import random

import numpy as np

import cutouts
import fit
import puppets
import scenery
import stage
import stock
from acts import clamp, ease
from case_ideas import plain, sharpen
from case_kit import Desk, after, block, common, disc, drop, face, hash_of, held, landing, pop, spaced, swing, upright
from case_money import label
from cutouts import BEASTS, BUILD, THINGS, size_of
from lens import Item, tube
from life import LIFT, lone, told
from stage import LIVING, extras
from tally import texture

READ = 1.6


# --- heavens: the whole sky turns, from sunset to stars

SKIES = {"sunrise": .5, "day": .9, "sunset": math.pi - .42, "dusk": math.pi - .1, "night": 4.0, "moon": 4.35, "stars": 4.5, "aurora": 4.7, "meteor": 4.4, "eclipse": 1.25, "rainbow": 1.1, "storm": 4.71}   # how far the wheel of the sky has turned


def heavens_times(b, said, start): return spaced(b["heavens"]["skies"], said, start, 1.7, .2)
def heavens_hold(b, said, start): return heavens_times(b, said, start)[-1] + 2.0 + READ


def heavens_sheets(b):
    d = b["heavens"]; P = lambda k: texture(b["id"], k); jobs = common(b) | {P("wheel"): ("wonder-sky", {}), P("sun"): ("cut-thing", {"look": "sun"}), P("moon"): ("cut-thing", {"look": "moon"}), P("star"): ("cut-thing", {"look": "star"}), P("ridge"): ("wonder-ridge", {"tint": (44, 58, 62)}), P("ridge2"): ("wonder-ridge", {"tint": (28, 36, 44)}), P("ribbon0"): ("wonder-ribbon", {"tint": (92, 186, 148)}), P("ribbon1"): ("wonder-ribbon", {"tint": (150, 108, 176)}), P("bow"): ("wonder-bow", {}), P("trail"): ("wonder-trail", {})}
    for i, q in enumerate(d["skies"]): jobs |= label(b, f"sky{i}", q) if q.get("label") else {}
    for i, q in enumerate(d.get("who") or []): jobs |= lone(b, f"who{i}", q).papers()
    return jobs


def sky_wheel(a, seed):
    """The day on one half and the night on the other, with dawn and dusk where they meet."""
    n = 1500; y, x = np.mgrid[:n, :n].astype("f4"); u, v = x - n / 2, n / 2 - y; r = np.hypot(u, v) / (n / 2); q = np.arctan2(v, u)   # day above, night below; turned, the night comes up
    day, night, warm, rose = (np.array(c, "f4") for c in ((158, 190, 188), (30, 42, 68), (226, 158, 92), (176, 92, 96))); k = np.clip(np.sin(q) * 2.6 / np.maximum(r, .25) * .5 + .5, 0, 1)[..., None]; band = np.exp(-(np.sin(q) * np.maximum(r, .3) * 6.0) ** 2)[..., None]; c = night * (1 - k) + day * k; low = np.where(np.sin(q)[..., None] > 0, warm, rose); c = (c * (1 - .85 * band) + low * .85 * band) / 255; c = c * (stock.paper(n, n, (228, 226, 220), seed, .5) / np.array([.88, .88, .86], "f4"))
    c = stock.mark(c, (np.clip(1.5 - np.abs(np.mod(r * n / 2, 26) - 13), 0, 1) * .5).astype("f4"), (90, 96, 108), .35, seed); t = random.Random(seed); stars = stock.letters(n, n, lambda d: [d.ellipse((n / 2 + g * math.cos(e) - z, n / 2 + g * math.sin(e) - z, n / 2 + g * math.cos(e) + z, n / 2 + g * math.sin(e) + z), fill=t.randrange(150, 256)) for e, g, z in ((t.uniform(.22, math.pi - .22), n / 2 * math.sqrt(t.random()), t.choice((1.5, 2, 2.5, 4))) for _ in range(330))])
    return stock.pack(stock.mark(c, stars, (244, 236, 206), .95, seed, .1), np.clip((1 - r) * n / 4, 0, 1))


def ridge(a, seed):
    w, h = 2000, 420; x = np.arange(w); r = random.Random(seed); top = 150 + sum(k * np.sin(x * math.tau * f / w + r.random() * 6) for k, f in ((56, 2), (30, 5), (9, 13))); y = np.arange(h)[:, None]; return scenery.cut(stock.paper(w, h, a["tint"], seed, .6), np.broadcast_to(y >= top, (h, w)).astype("f4"), seed, .7)


def ribbon(a, seed):
    w, h = 900, 520; y, x = np.mgrid[:h, :w].astype("f4"); hem = 380 + 60 * np.sin(x / 90) + 24 * np.sin(x / 31); rays = .60 + .40 * np.sin(x / 11 + 2 * np.sin(x / 70)); m = np.clip((hem - y) / 14, 0, 1) * np.clip(y / hem, 0, 1) ** 1.7 * rays * np.clip(np.minimum(x, w - x) / 120, 0, 1); return stock.pack(np.ones((h, w, 3), "f4") * np.array(a["tint"], "f4") / 255 * 1.1, m * .85)


def bow(a, seed):
    w, h = 1200, 620; y, x = np.mgrid[:h, :w].astype("f4"); r = np.hypot(x - w / 2, y - h + 10); c = np.ones((h, w, 3), "f4"); m = np.zeros((h, w), "f4")
    for i, tint in enumerate(((176, 58, 50), (212, 128, 60), (222, 184, 82), (112, 150, 92), (72, 116, 150), (112, 88, 138))): k = (np.abs(r - 575 + 30 * i) < 15.5); c[k] = np.array(tint, "f4") / 255; m[k] = .92
    return stock.pack(c * stock.paper(w, h, (240, 238, 232), seed, .4), stock.cv2.GaussianBlur(m, (0, 0), 1))


def trail(a, seed):
    w, h = 600, 60; y, x = np.mgrid[:h, :w].astype("f4"); m = np.clip(1 - np.abs(y - h / 2) / (h / 2 * np.maximum(x / w, .02)), 0, 1) * (x / w) ** 1.6; return stock.pack(np.ones((h, w, 3), "f4") * np.array([1, .93, .72], "f4"), m)


def heavens(s):
    b, d = s.b, told(s.b); s.lift = LIFT + 1.2; desk = Desk(s, back=9.0, floor=True); rows = d["skies"]; at = heavens_times(b, s.when, s.start); r = random.Random(hash_of(s.id)); T = lambda k: texture(s.id, k); turns = [SKIES.get(q["what"], 4.0) for q in rows]; angles = [turns[0] - (1.1 if len(rows) > 1 else .5) if turns[0] else -.55]
    for q in turns: angles.append(q if q >= angles[-1] - .4 else q + math.tau)   # time only runs one way
    def turned(t):
        a = angles[0]
        for i, t0 in enumerate(at): a += (angles[i + 1] - a) * ease((t - t0 + .7) / 1.9)
        return a + .012 * (t - s.start)
    black = all(q["what"] == "storm" for q in rows)   # behind a storm there is neither moon nor star
    broad = 8.2 if not fit.tall(s) else 2.7; cy, R = -1.2, 13.5; who = []; people = d.get("who") or []
    for i, q in enumerate(people[:4]): p = lone(b, f"who{i}", {"seed": hash_of(q["look"] + str(i)) % 9973, **q}, (i - (len(people[:4]) - 1) / 2) * (2.3 if not fit.tall(s) else 1.75), .3, 1 if i % 2 == 0 else -1, s); p.k = (1.5 if p.person else 1.35) * (1 if not fit.tall(s) else .74); p.poses = [(-99, "look_up" if i % 2 else "ground", None) if p.person else (-99, "sit", None)]; p.moods = [(-99, "wonder")]; who.append(p)
    has = lambda what: next((t for q, t in zip(rows, at) if q["what"] == what), None); aurora, meteor, eclipse, rain = has("aurora"), has("meteor"), has("eclipse"), has("rainbow"); stars = [(r.uniform(-9, 9), r.uniform(4.5, 10.5), r.uniform(.22, .5), r.uniform(0, 6)) for _ in range(16)]; dark = min([t for q, t in zip(rows, at) if SKIES.get(q["what"], 4) > 3.5] or [1e9])
    def items(t):
        a = turned(t); made = [Item(T("wheel"), w=2 * R, h=2 * R, basis=held(upright(0, 9.2, cy, .02), rz=math.pi / 2 - a), fibre=.7, order=-3)]
        for key, ph, size in (("sun", 0.45, 3.0), ("moon", 0.45 + math.pi, 2.6)):   # fixed to the wheel, opposite each other: they rise as it turns
            q = a + ph - .45; hide = eclipse and key == "moon" and t > eclipse - .5; x, z = -broad * math.cos(q), cy + 8.6 * math.sin(q)
            if hide: qs = a; sx, sz = -broad * math.cos(qs), cy + 8.6 * math.sin(qs); u = ease((t - eclipse) / 2.2); made.append(Item(T("moon"), w=2.75, h=2.75, basis=upright(sx + 4.2 * (1 - u), 8.7, sz + 1.6 * (1 - u), .02), fibre=.5, order=-2.7)); continue
            if z > cy - 1.6 and not black: made.append(Item(T(key), w=size, h=size, basis=held(upright(x, 8.9, z, .02), rz=.04 * t if key == "sun" else 0), fibre=.5, order=-2.8))
        for i, (x, z, k, ph) in enumerate(stars):
            u = pop(t - dark - .3 - .09 * i, .5)
            if u > .01 and dark < 1e8 and not black: q = k * u * (1 + .18 * math.sin(t * 2.6 + ph)); made.append(Item(T("star"), w=q, h=q, basis=held(upright(x, 8.6, z, .02), rz=.2 * math.sin(t + ph)), fibre=.3, order=-2.6, shadow=False))
        if aurora and t > aurora - .2:
            for i in range(7): u = ease((t - aurora - .22 * i) / 1.5); made.append(Item(T(f"ribbon{i % 2}"), w=6.4, h=5.4 * u + .01, basis=held(upright((i - 3) * 2.7 + .7 * math.sin(t * .5 + i), 8.2 - .15 * i, 6.6 + .5 * math.sin(i * 2.1) + .25 * math.sin(t * .8 + i), .02), rz=.10 * math.sin(t * .6 + i * 1.4)), fibre=0, gloss=0, shadow=False, order=-2.4 + .01 * i))
        if meteor and 0 < t - meteor < 1.3: u = (t - meteor) / 1.3; m = held(upright(-7 + 13 * u, 8.1, 10.4 - 5.2 * u, .02), rz=-.38); made += [Item(T("trail"), w=4.2, h=.5, basis=held(m, x=-2.1), fibre=0, gloss=0, shadow=False, order=-2.2), Item(T("star"), w=.8, h=.8, basis=held(m, rz=-9 * u), fibre=.3, order=-2.1, shadow=False)]
        if rain and t > rain: made.append(Item(T("bow"), w=15, h=7.75, basis=upright(0, 8.3, cy + 4.6, .02), wipe=ease((t - rain) / 1.4) * 1.05, fibre=.4, order=-2.5, shadow=False))
        made += [Item(T("ridge"), w=26, h=5.4, basis=upright(1.5, 6.9, .5, .04), fibre=.7, order=-1.5), Item(T("ridge2"), w=28, h=4.4, basis=upright(-2, 5.4, .5, .04), fibre=.7, order=-1.2)]
        for p in who: made += p.items(t)
        for i, q in enumerate(rows):
            if q.get("label") and at[i] <= t < (at[i + 1] if i + 1 < len(at) else 1e9): u = t - at[i]; ra = s.k.aspect[T(f"sky{i}")]; h = min(.95, 5.6 / ra) if not tall else min(.8, 3.6 / ra); made.append(Item(T(f"sky{i}"), w=h * ra, h=h, basis=upright(0, -2.5, .02 + h / 2 + 1.3 * (1 - ease(u / .3)), .42), fibre=.5))
        return made
    tall = fit.tall(s); s.extra.append(items); s.sounds += [(a - .4, "whoosh", .6) for a in at] + ([(meteor, "whoosh", 1.0)] if meteor else []); W = 6.6 if not tall else 3.2; full = (-W, 0, 0, W, .1, 8.0); near = [(-3.2, -.4, 0, 3.2, 0, 5.0)]
    desk.look(s.start, near if who else [(-W * .6, 0, 1, W * .6, .1, 6)], 1.16, .06, 1.5, 7, .84, top=1.34)
    for i, a in enumerate(at): desk.look(max(a, s.shots[-1][0] + .7), [full, (0, -3.0, 0)], 1.19 + .02 * (i % 2), .05 * (-1) ** i, 1.5, 8, .95, top=1.36)
    if d.get("label"): desk.tag("title", 0, -3.4, 4.8, high=.85, tilt=0)
    desk.look(max(s.end, s.shots[-1][0] + .8), [full, (0, -3.0, 0), *(["title"] if d.get("label") else [])], 1.18, 0, 1.5, 8, .93, top=1.36); sharpen(s, 2, 3)


# --- grow: from a seed, or from a cradle, to what it became

AGES = {"life": ("baby", "boy", "man", "old man"), "her life": ("baby", "girl", "woman", "old woman")}
GROWS = ("tree", "flower", *AGES)


def grow_times(b, said, start): return spaced(b["grow"]["stages"], said, start, 1.45, .4)
def grow_hold(b, said, start): return grow_times(b, said, start)[-1] + 1.5 + READ


def grow_sheets(b):
    d = b["grow"]; what = d.get("what") or "tree"; jobs = common(b) | extras(b["id"]); n = len(d["stages"])
    for i, q in enumerate(d["stages"]): jobs |= label(b, f"stage{i}", q)
    if what in AGES: [jobs.update(lone(b, f"age{i}", {"look": q, "seed": hash_of(b["id"]) % 9973, **({"wears": d["wears"]} if d.get("wears") and i > 1 else {})}).papers()) for i, q in enumerate(ages(what, n))]
    else: jobs |= {texture(b["id"], "bark"): ("case-plain", {"tint": (108, 74, 50) if what == "tree" else (96, 130, 70)}), texture(b["id"], "leaf0"): ("wonder-leaf", {"tint": (60, 98, 66)}), texture(b["id"], "leaf1"): ("wonder-leaf", {"tint": (104, 138, 74)}), texture(b["id"], "leaf2"): ("wonder-leaf", {"tint": (196, 140, 50)}), texture(b["id"], "bloom"): ("cut-thing", {"look": "flower"}), texture(b["id"], "fruit"): ("cut-thing", {"look": "apple"})}
    return jobs


def ages(what, n): lot = AGES[what]; return [lot[round(i * 3 / max(n - 1, 1))] for i in range(n)] if n > 1 else [lot[2]]


def leafy(a, seed):
    w = 300; y, x = np.mgrid[:w, :w].astype("f4") - w / 2; q = np.arctan2(y, x); r = np.hypot(x, y); e = 122 + 11 * np.abs(np.sin(q * 5 + seed)) + 5 * np.sin(q * 3); m = np.clip(e - r, 0, 1); lines = np.clip(1.5 - np.abs(np.mod(r + 8 * np.sin(q * 5), 30) - 15), 0, 1) * .5; return scenery.cut(stock.mark(stock.paper(w, w, a["tint"], seed, .5), lines.astype("f4"), tuple(int(c * .55) for c in a["tint"]), .6, seed), m, seed, .7)


def boughs(seed, depth=5):
    """Every branch of a tree: where from, where to, how thick, and when in its life it comes."""
    r = random.Random(seed); made, tips = [], []
    def put(x, z, a, long, thick, k):
        u, v = x + long * math.sin(a), z + long * math.cos(a); made.append((x, z, u, v, thick, k))
        if k == depth: tips.append((u, v, k)); return
        for side in ((-1, 1) if k else (-1, 0, 1)): put(u, v, a + side * r.uniform(.30, .52) + r.uniform(-.08, .08), long * r.uniform(.66, .80), thick * .62, k + 1)
        if k >= 2: tips.append((u, v, k))
    put(0, 0, 0, 1.75, .42, 0); return made, tips


def grow(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); at = grow_times(b, s.when, s.start); rows = d["stages"]; n = len(rows); what = d.get("what") or "tree"; tall = fit.tall(s); T = lambda k: texture(s.id, k); lot = ages(what, n) if what in AGES else None
    def stage_(t):   # how far along, 0 to 1
        v = .06 + .02 * clamp((t - s.start) / 2)
        for i, a in enumerate(at): v += ((i + 1) / n - v) * ease((t - a + .2) / 1.5)
        return v
    made_, tips = boughs(hash_of(s.id), 4)
    if lot: people = [lone(b, f"age{i}", {"look": q, "seed": hash_of(b["id"]) % 9973, **({"wears": d["wears"]} if d.get("wears") and i > 1 else {})}, 0, 0, 1, s) for i, q in enumerate(lot)]; gap = min(2.3, 10.5 / n) if not tall else min(1.75, 5.4 / n)
    def items(t):
        if lot:   # they walk on, and at each age stand up older
            made = []
            for i, p in enumerate(people):
                u = t - at[i] + .1
                if u < 0: continue
                x = (i - (n - 1) / 2) * gap; f = math.cos(math.pi * (1 - ease(u / .4))) if u < .4 else 1; p.home = (x, 0); p.faces = [(-99, max(f, .05))]; now = i + 1 == n or t < at[i + 1]; p.moods = [(-99, "happy" if now else "calm")]; q = p.items(t)
                made += q
            return made
        g = stage_(t); size = .22 + .78 * g; made = []; sway = lambda z: .035 * z * math.sin(t * 1.1 + z * .5) * (1 + 2.2 * (s.set["weather"] in ("wind", "storm")))
        if what == "flower":
            H = 4.2 * g + .15; pts = [(.10 * math.sin(z * 1.3) + sway(z), z) for z in np.linspace(0, H, 9)]
            made.append(Item(T("bark"), mesh=tube([(x, 0, z) for x, z in pts], .07 + .05 * g), fibre=.5))
            for j in range(4):
                z = H * (.25 + .17 * j); u = clamp((g - .15 - .15 * j) / .2)
                if u: side = (-1) ** j; made.append(Item(T(f"leaf{j % 2}"), w=1.0 * u, h=.46 * u, basis=held(upright(float(np.interp(z, [q[1] for q in pts], [q[0] for q in pts])) + side * .5 * u, -.02 * j, z + .1, .05), rz=side * .4), fibre=.4))
            u = clamp((g - .62) / .3); x, z = pts[-1]
            made.append(Item(T("leaf1"), w=.34, h=.44, basis=upright(x, -.05, z, .05), fibre=.4)) if u < .3 else None
            if u: made.append(Item(T("bloom"), w=2.1 * pop(u, 1), h=1.75 * pop(u, 1), uv=(.0, .0, 1, .46), basis=held(upright(x, -.30, z + .1, .05), rz=.05 * math.sin(t * 1.4)), fibre=.4))
            return made
        for x, z, u, v, thick, k in made_:
            e = clamp(g * 6.2 - k * 1.05)
            if not e: continue
            x, z, u, v = x * size, z * size, u * size, v * size; e = min(e, 1); u, v = x + (u - x) * e, z + (v - z) * e; long = math.hypot(u - x, v - z); w = max(thick * size * (.5 + .5 * g), .035); m = held(upright((x + u) / 2 + sway((z + v) / 2), .02 * k, (z + v) / 2, 0), rz=-math.atan2(u - x + sway(v) - sway(z), v - z)); made.append(Item(T("bark"), w=w, h=long + w * .6, basis=m, fibre=.6))
        autumn = d.get("autumn")
        for j, (x, z, k) in enumerate(tips):
            e = clamp(g * 6.2 - k * 1.05 - .55)
            if e: q = (.62 + .30 * ((j * 7) % 5) / 5) * (1.45 if k < 4 else 1.15) * e * size; made.append(Item(T("leaf2" if autumn and g > .9 else f"leaf{j % 2}"), w=q, h=q, basis=held(upright(x * size + sway(z * size), -.05 - .012 * (j % 9), z * size, .02), rz=j + .06 * math.sin(t * 1.6 + j)), fibre=.4))
        if g < .16: made.append(Item(T("leaf1"), w=.5, h=.26, basis=held(upright(.16, -.05, .22 + g, .05), rz=.5), fibre=.4))
        for j in range(5):
            x, z, _ = tips[(j * 5 + 3) % len(tips)]; u = pop((g - .97) * 30, .6) if g > .97 else 0
            if u and what == "tree" and not autumn: made.append(Item(T("fruit"), w=.32 * u, h=.34 * u, basis=upright(x * size + sway(z * size), -.22, z * size - .1, .05), fibre=.3))
        return made
    s.extra.append(items); s.sounds += [(a, "unroll", .7) for a in at]; top = 5.6 if what == "tree" else 5.0 if what == "flower" else 3.3
    for i, a in enumerate(at):
        if lot: p = people[i]; desk.sign(f"stage{i}", (i - (n - 1) / 2) * gap, -1.75 - (.75 if not tall else 1.0) * (i % 2 if n > 3 or tall else 0), gap * 1.2 if n > 3 else 2.3, a + .1, high=.62, lean=.36)
        else: desk.sign(f"stage{i}", 0, -2.3, 5.0 if not tall else 3.8, a, until=at[i + 1] if i + 1 < n else None, high=.9, lean=.36)
    def box(i):
        if lot: x = (i - (n - 1) / 2) * gap; return [(x - 1.0, -.2, 0, x + 1.0, .1, size_of(lot[i])[1] * 1.05), f"stage{i}"]
        g = (i + 1) / n; h = max(top * (.22 + .78 * g), 1.7); return [(-h * .46, 0, 0, h * .46, .1, h), f"stage{i}"]
    desk.look(s.start, box(0) if lot else [(-1.1, 0, 0, 1.1, .1, 1.6)], 1.08, .2, 1.4, 4.8, .74, top=1.27)
    for i, a in enumerate(at): desk.look(max(a + .15, s.shots[-1][0] + .6), [*box(i), *(box(i - 1) if lot and i else [])], 1.10, .10 * (-1) ** i, 1.4, 5.4, .84, top=1.29)
    if d.get("label"): desk.tag("title", 0, -3.7, 4.8, high=.85, tilt=0)
    desk.look(max(s.end, s.shots[-1][0] + .7), [*(q for i in range(n) for q in (box(i) if lot or i == n - 1 else [])), *(["title"] if d.get("label") else [])], 1.08, 0, 1.4, 5.8, .88, top=1.27); sharpen(s, 0, 1.6)


# --- rooms: a doll's house, dark, lit one room at a time

def rooms_times(b, said, start): return spaced(b["rooms"]["rooms"], said, start, 1.15, .7)
def rooms_hold(b, said, start): return rooms_times(b, said, start)[-1] + 1.2 + READ


def rooms_sheets(b):
    d = b["rooms"]; jobs = common(b) | extras(b["id"]) | plain(b, wall=("oxblood", "teal", "navy", "mustard")[hash_of(b["id"]) % 4], roof="charcoal", floor="kraft", night=(34, 36, 46))
    for i, q in enumerate(d["rooms"]): jobs |= label(b, f"room{i}", q) | {texture(b["id"], f"paper{i}"): ("wonder-paper", {"tint": ((222, 190, 140), (190, 206, 190), (220, 176, 164), (186, 200, 212), (226, 210, 170), (204, 190, 212))[i % 6]})}; jobs |= lone(b, f"in{i}", {"look": q["look"], "seed": hash_of(q["label"]) % 9973, "wears": q.get("wears")}).papers() if q.get("look") else {}
    return jobs


def wallpaper(a, seed):
    w, h = 520, 400; c = stock.paper(w, h, a["tint"], seed, .5); return stock.pack(stock.mark(c, stock.letters(w, h, lambda d: ([d.line((x, 0, x, h), fill=130, width=3) for x in range(20, w, 46)], [d.ellipse((x + 18, y, x + 28, y + 14), fill=120) for x in range(20, w, 46) for y in range(20 + 30 * ((x // 46) % 2), h, 60)], d.rectangle((0, h - 34, w, h - 28), fill=200))), tuple(int(q * .55) for q in a["tint"]), .5, seed), np.ones((h, w), "f4"))


def rooms(s):
    b, d = s.b, told(s.b); s.lift = LIFT + .6; desk = Desk(s, floor=True); at = rooms_times(b, s.when, s.start); rows = d["rooms"]; n = len(rows); tall = fit.tall(s); cols = (1 if n < 3 else 2) if tall else (n if n < 3 else 2 if n < 5 else 3); lines = math.ceil(n / cols); W, H = 3.5, 2.55; T = lambda k: texture(s.id, k); wide = cols * W; row = lambda i: min(cols, n - i // cols * cols); B = lambda i: wide / row(i); X = lambda i: (i % cols - (row(i) - 1) / 2) * B(i); Z = lambda i: .25 + (lines - 1 - i // cols) * H; top = .25 + lines * H; guests = []
    for i, q in enumerate(rows):
        if not q.get("look"): guests.append(None); continue
        p = lone(b, f"in{i}", {"look": q["look"], "seed": hash_of(q["label"]) % 9973, "wears": q.get("wears"), "low": True}, 0, 0, 1 if i % 2 == 0 else -1, s); do = q.get("do") or ("wait" if p.person else "stand"); p.poses = [(-99, stage.AS.get(do, do) if p.person else "sleep" if do == "sleep" else "stand", None)]; p.moods = [(-99, stage.MOODS.get(do, "calm"))]; p.holds = [(-99, "book")] if do == "read" else p.holds; guests.append(p)
    def items(t):
        made = [Item(T("wall"), mesh=face(wide + .5, top + .1, 1.5), basis=held(upright(0, 1.55, 0, 0), y=0), fibre=.7), Item(T("roof"), mesh=gable(wide + 1.1, 1.9), basis=upright(0, .9, top, 0), fibre=.7), Item(T("roof"), mesh=block(.6, .6, 1.5), basis=held(np.eye(4), wide * .28, 1.0, top + 1.2), fibre=.6)]
        for i in range(n):
            x, z = X(i), Z(i); on = t > at[i] - .12; u = t - at[i] + .12; flick = on and (u > .30 or int(u * 22) % 2 == 0); m = upright(x, .74, z, 0); made.append(Item(T(f"paper{i}" if flick else "night"), w=B(i) - .22, h=H - .2, basis=held(m, y=H / 2 - .05), fibre=.4)); made.append(Item(T("floor"), w=B(i) - .22, h=.55, basis=held(held(m, y=.05, z=.27), rx=-math.pi / 2 + .05), fibre=.5))
            if flick: made.append(Item(T("glow"), w=B(i) * .9 * min(1, u * 3), h=H * .95, basis=held(m, y=H * .62, z=.03), fibre=0, gloss=0, shadow=False, order=.1))
            p = guests[i]
            if flick and p: k = min((H - .75) / size_of(p.look)[1], (B(i) - .8) / size_of(p.look)[0], .72); e = np.linalg.inv(upright(0, 0, 0, .06)); inner = held(m, y=.07, z=.22, x=0); inner[:3, :3] = inner[:3, :3] * k; made += [moved_(q, inner @ e) for q in p.items(t)]
            for sx in (-1, 1): made.append(Item(T("wall"), mesh=block(.16, .95, H), basis=held(np.eye(4), x + sx * (B(i) / 2), .35, z + H / 2 - .1), fibre=.6))
            made.append(Item(T("wall"), mesh=block(B(i) + .16, .95, .14), basis=held(np.eye(4), x, .35, z - .10), fibre=.6))
            if u > 0: a = s.k.aspect[T(f"room{i}")]; h = min(.46, (W - .3) / a); made.append(Item(T(f"room{i}"), w=h * a, h=h, basis=held(upright(x, -.20, z + H - .30, 0), rx=1.3 * swing(u, 1, 9, 5), y=-.02), fibre=.4))
        return made
    s.extra.append(items); s.sounds += [(a - .12, "flick", 1.0) for a in at]; whole = (-wide / 2 - .5, 0, 0, wide / 2 + .5, .5, top + 1.9); room = lambda i: (X(i) - B(i) / 2, -.1, Z(i) - .1, X(i) + B(i) / 2, .4, Z(i) + H)
    desk.look(s.start, [whole], 1.08, .26, 1.4, 7, .92, top=1.28)
    for i, a in enumerate(at): desk.look(max(a - .5, s.shots[-1][0] + .6), [room(i)], 1.16, .12 * (-1) ** i, 1.5, 5.2, .70, top=1.32)
    if d.get("label"): desk.tag("title", 0, -1.8, 5.0, high=.9, tilt=0)
    desk.look(max(s.end, s.shots[-1][0] + .8), [whole, *(["title"] if d.get("label") else [])], 1.08, -.14, 1.4, 7, .92, top=1.28); sharpen(s, 0, 2.0)


def moved_(q, m): q.basis = m @ q.model(); return q


@functools.lru_cache(None)
def gable(w, h): from tally import prism; return prism([(-w / 2, 0), (w / 2, 0), (0, h)], 1.9)


# --- unlock: something shut, for longer than one can bear, and then open

OPENS = ("chest", "box", "gift", "suitcase", "letter", "book", "door", "wardrobe", "window", "fridge")


def unlock_times(b, said, start): return after(b, "cue", said, start, start + 1.8)
def unlock_hold(b, said, start): return unlock_times(b, said, start) + 2.6 + READ


def unlock_sheets(b):
    d = b["unlock"]; q = d.get("inside") or {}; jobs = common(b) | extras(b["id"], ("?",)) | puppets.paper(b["id"], "shut", d.get("what") or "chest") | label(b, "within", q); return jobs | (lone(b, "in", {"look": q["look"], **({"seed": q["seed"]} if "seed" in q else {})}).papers() if q.get("look") else {})


def unlock(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); t1 = unlock_times(b, s.when, s.start); what = d.get("what") or "chest"; q = d.get("inside") or {}; k = 1.7 if size_of(what)[1] < 2.4 else 1.15; w, h = (v * k for v in size_of(what)); box_ = stage.Player(s, "shut", {"look": what, "low": True}, 0, .4, 1, k); box_.does = [(t1, "open")]; doorlike = what in ("door", "wardrobe", "window", "fridge"); inn = lone(b, "in", {"look": q["look"], "low": True, **({"seed": q["seed"]} if "seed" in q else {})}, 0, 0, 1, s) if q.get("look") else None; T = lambda key: texture(s.id, key)
    rattles = [t for t in np.arange(s.start + .9, t1 - .4, 1.5)]
    def items(t):
        x = 0; rz = 0
        for r in rattles:
            u = t - r
            if 0 < u < .5: x += .05 * math.sin(u * 60) * (1 - 2 * u); rz += .02 * math.sin(u * 67) * (1 - 2 * u)
        box_.home = (x, .4); made = box_.items(t); leak = ease((t - s.start) / max(t1 - s.start, .5)) if t < t1 else 0
        if rz: made = [moved_(i, held(upright(x, .4, 0, 0), rz=rz) @ np.linalg.inv(upright(x, .4, 0, 0))) for i in made]
        if leak: g = w * (1.3 + .5 * leak) * (1 + .05 * math.sin(t * 9)); made += [Item(T("glow"), w=g * v, h=g * v, basis=upright(0, .62 + .02 * j, h * .55, .02), fibre=0, gloss=0, shadow=False, order=-1.4) for j, v in enumerate((1.5, 1.2, 1.0))]   # light finds its way out round the edges
        if t < t1 and not d.get("quiet"):
            for j in range(3): u = ((t - s.start) * .45 + j / 3) % 1; g = .5 * math.sin(math.pi * u); made.append(Item(T("mark-?"), w=g + .001, h=g + .001, basis=held(upright((j - 1) * w * .42, .2, h + .2 + 1.3 * u, .05), rz=.2 * math.sin(t * 2 + j)), fibre=.3))
        if t > t1 + .5:
            u = t - t1 - .5; g = pop(u, .7); lift = (h * .62 + .55 * ease(u / 1.0) + .07 * math.sin(t * 1.5)) if not doorlike else .05
            if inn:
                f = min(1.9 / size_of(inn.look)[1], 2.6 / size_of(inn.look)[0], 1.1) if not doorlike else min(h * .72 / size_of(inn.look)[1], w * .9 / size_of(inn.look)[0], 1.0); y = -.05 if doorlike else .22; m = upright(0, y - (.7 * ease(u / 1.2) if doorlike else 0), lift, .05); m[:3, :3] = m[:3, :3] * max(g if not doorlike else min(1, .7 + .3 * ease(u)), .01) * f; made += [moved_(i, m @ np.linalg.inv(upright(0, 0, 0, .06))) for i in inn.items(t)]
        return made
    s.extra.append(items); s.sounds += [(r, "clack", .5) for r in rattles] + [(t1 + .1, "flap", 1.0), (t1 + .3, "whoosh", 1.0)]; desk.boom(t1, .6, "thud", .7); desk.bits(t1 + .35, 0, .1, h * .6, 16, 2.8, 6.5, .16)
    up = h * .62 + 2.8 if inn and not doorlike else h; body = (-w / 2, 0, 0, w / 2, .4, h); desk.sign("within", 0, -2.1, 5.4 if not fit.tall(s) else 3.8, t1 + .9, high=1.0, lean=.36)
    desk.look(s.start, [body, (0, 0, h + 1)], 1.04, .3, 1.4, 6.6, .66, top=1.26); desk.look(max(t1 - .2, s.start + 1), [(-w * .42, 0, h * .1, w * .42, .3, h)], 1.16, .06, 1.4, 4.4, .86, top=1.32); desk.look(t1 + 1.0, [body, (0, 0, up), "within"], 1.12, -.10, 1.4, 6.4, .84, top=1.29)
    if d.get("label"): desk.tag("title", 0, -3.3, 4.8, high=.85, tilt=0)
    desk.look(max(s.end, t1 + 2.0), [body, (0, 0, up), "within", *(["title"] if d.get("label") else [])], 1.08, -.18, 1.4, 6.8, .88, top=1.27); sharpen(s, 0, 1.4)


# --- zoom: each thing turns out to lie inside a greater one

STEP = 4.3


def zoom_times(b, said, start): return spaced(b["zoom"]["levels"], said, start, 1.7, .15)
def zoom_hold(b, said, start): return zoom_times(b, said, start)[-1] + 1.6 + READ


def zoom_sheets(b):
    d = b["zoom"]; tints = ("mustard", "teal", "cream", "oxblood", "sage", "navy"); jobs = common(b)
    for i, q in enumerate(d["levels"]): jobs |= label(b, f"level{i}", q) | {texture(b["id"], f"plate{i}"): ("wonder-plate", {"tint": tints[(i + hash_of(b["id"])) % 6], "n": 6 + 2 * i})}; jobs |= {k: v for k, v in lone(b, f"thing{i}", {"look": q["look"]}).papers().items()} if q.get("look") else {}
    return jobs


def plate(a, seed):
    """A round of paper with rings drawn on it, as on the inside of a tree."""
    n = 900; y, x = np.mgrid[:n, :n].astype("f4") - n / 2; r = np.hypot(x, y); q = np.arctan2(y, x); wob = r + 9 * np.sin(q * 3 + seed) + 4 * np.sin(q * 7); lines = np.clip(2.0 - np.abs(np.mod(wob, 46) - 23), 0, 1) * .5; ticks = (np.abs(np.mod(q * 60 / math.tau, 1) - .5) < .06) & (r > 405) & (r < 428); pale = a["tint"] in ("teal", "oxblood", "navy"); c = stock.paper(n, n, a["tint"], seed, .6); ink = (228, 216, 186) if pale else (92, 72, 52); m = np.maximum(lines, ticks * .8).astype("f4"); c = c * (1 - .5 * m[..., None]) + np.array(ink, "f4") / 255 * .5 * m[..., None]; return scenery.cut(c, np.clip(442 - wob, 0, 1), seed, .8)


def zoom(s):
    b, d = s.b, told(s.b); desk = Desk(s, stand=False); rows = d["levels"]; n = len(rows); at = zoom_times(b, s.when, s.start); tall = fit.tall(s); T = lambda k: texture(s.id, k); R = 4.1 if not tall else 3.7; out_ = d.get("way") != "in"; order = list(range(n)); guests = [lone(b, f"thing{i}", {"look": q["look"], "low": True}, 0, 0, 1, s) if q.get("look") else None for i, q in enumerate(rows)]; spin = [(.9 + 2.3 * i + hash_of(s.id) % 6) for i in range(n)]
    rank = (lambda i: i) if out_ else (lambda i: n - 1 - i)   # rank 0 is the smallest world
    def level(t):
        v = float(rank(0))
        for i, a in enumerate(at[1:], 1): v += (rank(i) - v) * ease((t - a + .55) / 1.5)
        return v + (.035 if out_ else -.035) * (t - s.start) * .3
    def items(t):
        v = level(t); made = []
        for i in order:
            k = STEP ** (rank(i) - v)
            if k < .02 or k > 9: continue
            z = .06 + .10 * (n - rank(i)); m = held(np.eye(4), 0, 0, z, rz=.05 * math.sin(t * .4 + i)); m[:3, :3] = m[:3, :3] * k; made.append(Item(T(f"plate{i}"), w=2 * R, h=2 * R, basis=m, fibre=.6, order=n - rank(i)))
            p = guests[i]
            seen = 1 if not out_ or not rank(i) else pop(v - rank(i) + .62, .45)
            if p and seen > .01:
                inner = rank(i) > 0; w, h = size_of(p.look); f = min((2.7 if inner else 4.6) / h, (3.2 if inner else 5.0) / w); a = spin[i]; x, y = (R * .60 * math.cos(a), R * .60 * math.sin(a)) if inner else (0, 0); q = held(m, x, y - h * f / 2, .05); q[:3, :3] = q[:3, :3] * f * seen; e = np.linalg.inv(upright(0, 0, 0, .06)); lot = [moved_(j, q @ e) for j in p.items(t)]
                for j in lot: j.order = n - rank(i) + .3
                made += lot
        return made
    s.extra.append(items); s.sounds += [(a - .3, "whoosh", .9) for a in at[1:]]
    for i, a in enumerate(at):   # what it is, on a card below the plate, for as long as it is the whole world
        desk.tag(f"level{i}", 0, -R - .55, 5.4 if not tall else 4.6, a + (.25 if i else .1), until=at[i + 1] - .1 if i + 1 < n else None, high=1.05, z=1.3, tilt=.01)
    if d.get("label"): desk.tag("title", 0, R + .7, 5.0, high=.9)
    box = (-R, -R - 1.0, 0, R, R, .3); desk.look(s.start, [box], .14, .06, .3, 8, .92); [desk.look(max(a, s.shots[-1][0] + .5), [box], .12 + .08 * (i % 2), .08 * (-1) ** i, .3, 8, .92) for i, a in enumerate(at[1:])]; desk.look(max(s.end, s.shots[-1][0] + .5), [box, *(["title"] if d.get("label") else [])], .12, 0, .3, 8, .92)


# --- small: one person before something vast

def small_times(b, said, start): return after(b, "cue", said, start, start + 1.5)
def small_hold(b, said, start): return small_times(b, said, start) + 2.4 + READ


def small_sheets(b):
    d = b["small"]; q = d["against"]; jobs = common(b) | extras(b["id"]) | lone(b, "who", d["who"]).papers() | label(b, "vast", q); return jobs | ({texture(b["id"], "vastly"): ("wonder-wave", {})} if q["look"] == "wave" else lone(b, "vastly", {"look": q["look"]}).papers())


def wave_(a, seed):
    w, h = 1300, 900; back = ((0, 0), (0, .10), (.14, .16), (.28, .34), (.40, .60), (.52, .82), (.66, .95), (.80, .97), (.92, .88), (.99, .72), (1.0, .60), (.93, .70), (.84, .74), (.76, .70), (.71, .58), (.70, .42), (.74, .26), (.84, .12), (1, .07), (1, 0)); pts = np.array(back)
    m = stock.letters(w, h, lambda d: d.polygon([(6 + x * (w - 12), h - 4 - y * (h - 12)) for x, y in pts], fill=255)); m = np.clip((stock.cv2.GaussianBlur(m, (0, 0), 17) - .5) * 14 + .5, 0, 1); d = stock.cv2.distanceTransform((m > .5).astype("u1"), stock.cv2.DIST_L2, 5); lines = np.clip(2 - np.abs(np.mod(d, 34) - 17), 0, 1) * .8; v = 1 - np.mgrid[:h, :w][0] / h
    c = stock.mark(stock.paper(w, h, (44, 96, 116), seed, .6), lines.astype("f4"), (150, 196, 200), .8, seed); foam = np.clip((26 - d) / 8, 0, 1)[..., None] * (v > .2)[..., None]; return scenery.cut(c * (1 - foam) + np.array([.92, .93, .90], "f4") * foam, m, seed, 1.0)


def small(s):
    b, d = s.b, told(s.b); s.lift = LIFT; desk = Desk(s, floor=True); t1 = small_times(b, s.when, s.start); q = d["against"]; tall = fit.tall(s); look = q["look"]; w, h = (1.44, 1.0) if look == "wave" else size_of(look); H = 8.4 if not tall else 7.6; W = H * w / h; most = 12.0 if not tall else 5.4
    if W > most: W, H = most, most * h / w
    who = lone(b, "who", d["who"], -W * .5 - .6 if not tall else -2.5, -.5, 1, s); who.does = []; k = .62; who.k = k; who.poses = [(-99, "stand", None), (t1 + .5, "look_up", None)] if who.person else who.poses; who.moods = [(-99, "calm"), (t1 + .3, "wonder")]; big = None if look == "wave" else lone(b, "vastly", {"look": look, "low": True}, 0, 0, -1, s); X = 1.0 if not tall else .9
    def items(t):
        u = t - t1; e = 1 - math.exp(-2.2 * u) * math.cos(3.0 * u) if u > 0 else 0; made = who.items(t)
        if u > -.02:
            m = upright(X, 1.6, -H * (1 - e) * .98, .03)   # it comes up from behind the edge of the world
            if big: f = H / h; m2 = m.copy(); m2[:3, :3] = m[:3, :3] * f; made += [moved_(i, m2 @ np.linalg.inv(upright(0, 0, 0, .06))) for i in big.items(t)]
            else: made.append(Item(texture(s.id, "vastly"), w=W * 1.02, h=H, basis=held(held(m, y=H / 2), rz=.02 * math.sin(t * 1.1)), uv=(1, 0, -1, 1), fibre=.6))
        return made
    s.extra.append(items); desk.boom(t1 + .1, 1.0, "thud", 1.0); s.sounds += [(t1, "whoosh", 1.0)] + [(t1 + .5 + .4 * i, "thud", .3) for i in range(2)]; me = (who.home[0] - .7, -.6, 0, who.home[0] + .7, -.4, 2.3); all_ = [me, (X - W / 2, 1.5, 0, X + W / 2, 1.7, H)]
    desk.sign("vast", X, -1.4, 5.0 if not tall else 3.8, t1 + 1.0, high=1.15, lean=.36); desk.look(s.start, [me], 1.1, .16, 1.4, 4.2, .62, top=1.28); desk.look(max(t1 - .1, s.start + .8), [me], 1.14, .10, 1.4, 4.6, .60, top=1.30); desk.look(t1 + 1.5, [*all_, "vast"], 1.20, -.04, 1.4, 8, .92, top=1.35)
    if d.get("label"): desk.tag("title", 0, -2.6, 4.8, high=.85, tilt=0)
    desk.look(max(s.end, t1 + 2.3), [*all_, "vast", *(["title"] if d.get("label") else [])], 1.17, .04, 1.4, 8, .90, top=1.34); sharpen(s, 0, 2)


# --- threads: lives as threads, that meet, part, tangle and end

def threads_times(b, said, start): return spaced(b["threads"]["events"], said, start, 1.3, 1.1)
def threads_hold(b, said, start): return threads_times(b, said, start)[-1] + 1.5 + READ


COLOURS = ("oxblood", "teal", "mustard", "navy")


def threads_sheets(b):
    d = b["threads"]; jobs = common(b) | plain(b, **{f"thread{i}": (168, 44, 40) if c == "oxblood" else c for i, c in enumerate(COLOURS)}, knob="bone")
    for i, q in enumerate(d["lives"]): jobs |= label(b, f"life{i}", q)
    for i, q in enumerate(d["events"]): jobs |= label(b, f"event{i}", q)
    return jobs


def courses(d, step=3.6):
    """The way every thread takes, x by x, and where each event lies on it."""
    names = [q["label"] for q in d["lives"]]; n = len(names); lane = [((n - 1) / 2 - i) * 1.9 for i in range(n)]; now = list(lane); end = [1e9] * n; keys = [[(0.0, y)] for y in lane]; spots = []; wave = [[] for _ in range(n)]
    for j, e in enumerate(d["events"]):
        x = step * (j + 1); who = [names.index(w) for w in e.get("who") or names if w in names] or list(range(n)); do = e.get("what") or "meet"; mid = sum(now[i] for i in who) / len(who)
        if do in ("meet", "knot"): goals = {i: mid + (k - (len(who) - 1) / 2) * .16 for k, i in enumerate(who)}
        elif do == "part": goals = {i: lane[i] * 1.12 for i in who}
        elif do == "cross": goals = dict(zip(who, [now[i] for i in reversed(who)]))
        else: goals = {i: now[i] - (.5 if do == "end" else 0) for i in who}
        for i in range(n): keys[i].append((x, goals.get(i, now[i]))); now[i] = goals.get(i, now[i])
        if do == "end":
            for i in who: end[i] = x
        if do == "knot": [wave[i].append(x) for i in who]
        spots.append((x, mid if do != "cross" else sum(goals.values()) / len(goals), who, do))
    return keys, end, spots, wave


def threads(s):
    b, d = s.b, told(s.b); desk = Desk(s, stand=False); at = threads_times(b, s.when, s.start); tall = fit.tall(s); step = 3.6 if not tall else 3.0; keys, end, spots, wave = courses(d, step); n = len(keys); T = lambda k: texture(s.id, k); far = step * (len(at) + .75); flip = (lambda x, y: (y * .85, -x)) if tall else (lambda x, y: (x, y))
    ts = [s.start - .2, *at, max(s.end + .2, at[-1] + 1.4)]; xs = [0, *[q[0] for q in spots], far]; head = lambda t: float(np.interp(t, ts, xs))
    def y_at(i, x):
        k = keys[i]; j = max(q for q in range(len(k)) if k[q][0] <= x + 1e-6); (x0, y0), (x1, y1) = k[j], k[min(j + 1, len(k) - 1)]
        u = ease((x - x0) / max(x1 - x0, 1e-6)) if x1 > x0 else 1; y = y0 + (y1 - y0) * u + .07 * math.sin(x * 2.1 + i * 1.7)
        for w in wave[i]: y += .42 * math.exp(-((x - w) / .5) ** 2) * math.sin((x - w) * 7 + i * math.pi)
        return y
    grid = np.arange(0, far + .01, .09); paths = [np.array([(*flip(x, y_at(i, x)), .16 + .05 * i + (.10 * math.sin(x * 9 + i * 3) if any(abs(x - w) < .8 for w in wave[i]) else 0)) for x in grid if x <= end[i]]) for i in range(n)]
    def items(t):
        x = head(t); made = []
        for i, p in enumerate(paths):
            k = min(int(x / .09), len(p) - 1)
            if k < 2: continue
            made.append(Item(T(f"thread{i}"), mesh=tube(p[:k + 1], .062, 7), fibre=.6, gloss=.1)); q = p[k]; gone = x > end[i]
            if not gone: made.append(Item(T(f"thread{i}"), mesh=disc(.20, .16, 20), basis=held(np.eye(4), *q[:2], .2 + .05 * i, rz=t * 2), fibre=.3))
            else:   # a cut end frays and curls up
                u = clamp((t - at[next(j for j, e in enumerate(spots) if i in e[2] and e[3] == "end")]) / .7); made += [Item(T(f"thread{i}"), mesh=tube([(q[0] + v * .10 * f * ca, q[1] + v * .10 * f * sa, q[2] + .04 * v * u) for v in range(5)], .022, 5), fibre=.4) for f, ca, sa in ((u, math.cos(a), math.sin(a)) for a in (-.9 - 1.57 * tall, -.3 - 1.57 * tall, .3 - 1.57 * tall, .9 - 1.57 * tall))]
        for j, (ex, ey, who, do) in enumerate(spots):
            u = pop(t - at[j], .35)
            if u: X, Y = flip(ex, ey if do != "cross" else y_at(who[0], ex)); made.append(Item(T("knob"), mesh=disc(.17, .12, 22), basis=held(np.eye(4), X, Y, .34 + .5 * (1 - min(u, 1))), fibre=.3))
        return made
    s.extra.append(items); s.sounds += [(a, "pin", .8) for a in at] + [(t, "string", 1.0) for t in np.arange(s.start + .2, at[-1], 1.7)]; names = []
    for i in range(n): X, Y = flip(-.25, y_at(i, 0)); w = 2.3 if not tall else 1.55; desk.tag(f"life{i}", X - (w / 2 if not tall else 0), Y + (.75 if tall else 0), w, s.start + .15 * i - .3, high=.8, z=.3, tilt=.01); names.append(f"life{i}")
    low, high = min(q[1] for k in keys for q in k), max(q[1] for k in keys for q in k); cards = []
    for j, (ex, ey, who, do) in enumerate(spots):
        up = j % 2 == 0; X, Y = flip(ex, high + 1.05 if up else low - 1.05)
        if tall: X, Y = flip(ex + .55, 0); X = (1 if up else -1) * .9
        desk.tag(f"event{j}", X, Y, 3.0 if not tall else 2.7, at[j] + .1, high=1.15 if not tall else .75, z=.45, tilt=.02); cards.append(f"event{j}")
        if not tall: line = tube([(*flip(ex, ey), .3), (*flip(ex, (high + .6) if up else (low - .6)), .3)], .018); s.extra.append(lambda t, line=line, a=at[j]: [Item(T("knob"), mesh=line, fibre=.2)] if t > a + .1 else [])
    if d.get("label"): X, Y = flip(far / 2, high + 2.3); desk.tag("title", X if not tall else 0, Y if not tall else 1.9, 5.0, high=.9)
    part = lambda x: [(*flip(max(x - step * 1.1, -.2), low - .4), .2), (*flip(x + 1.0, high + .4), .2)]
    desk.look(s.start, [*names, *part(.6)], .30, .10, .3, 6.5, .88)
    for j, a in enumerate(at): desk.look(max(a - .5, s.shots[-1][0] + .5), [*part(spots[j][0]), cards[j], *(cards[j - 1:j] if j else names)], .34, .10 * (-1) ** j, .3, 6.8, .88)
    desk.look(max(s.end, s.shots[-1][0] + .8), [*names, *part(far - 1), (*flip(0, low), .1), *cards, *(["title"] if d.get("label") else [])], .22, 0, .3, 7, .92)


# --- album: photographs, one after another, on a table

def album_times(b, said, start): return spaced(b["album"]["photos"], said, start, .95, .2)
def album_hold(b, said, start): return album_times(b, said, start)[-1] + 1.2 + READ


def album_sheets(b):
    d = b["album"]; jobs = common(b) | extras(b["id"])
    for i, q in enumerate(d["photos"]): jobs[texture(b["id"], f"photo{i}")] = ("wonder-photo", {"looks": [q["look"], *(q.get("with") or [])][:3], "caption": q.get("label") or "", "wears": q.get("wears"), "seed": hash_of(q.get("name") or q.get("label") or q["look"]) % 9973, "blank": bool(q.get("missing")), "n": i, "tint": ((170, 192, 186), (222, 190, 140), (196, 168, 160), (178, 196, 150))[(i + hash_of(b["id"])) % 4]})
    return jobs


@functools.lru_cache(8)
def flat(look, seed, wears, mood, face, t):
    """Somebody or something as it stands, printed flat: the same pieces the stage uses, laid one over another. 170 px to a unit."""
    b = {"id": "flat"}; p = lone(b, "who", {"look": look, "seed": seed, "wears": wears, "low": True}, 0, 0, face); p.moods = [(-99, mood)]; papers = p.papers(); k = 170; w, h = (int(v * k) + 260 for v in size_of(look)); out = np.zeros((h, w, 4), "f4"); back = np.linalg.inv(upright(0, 0, 0, .06))
    for it in sorted((q for q in p.items(t) if q.tex in papers and q.mesh is None), key=lambda q: float((back @ q.model())[2, 3])):
        kind, args = papers[it.tex]; img = cutouts.PAPERS[kind](args, seed); H, W = img.shape[:2]; m = back @ it.model(); x, y, ww, hh = it.uv; to = lambda u, v: (lambda q: (w / 2 + q[0] * k, h - 60 - q[1] * k))(m @ np.array([(u - .5) * it.w, (.5 - v) * it.h, 0, 1])); src = np.float32([((x + ww * u) * W, (y + hh * v) * H) for u, v in ((0, 0), (1, 0), (0, 1))]); dst = np.float32([to(u, v) for u, v in ((0, 0), (1, 0), (0, 1))]); f = img.astype("f4") / 255; f[..., :3] *= f[..., 3:]; f = stock.cv2.warpAffine(f, stock.cv2.getAffineTransform(src, dst), (w, h), flags=stock.cv2.INTER_AREA); out = out * (1 - f[..., 3:]) + f
    out[..., :3] /= np.maximum(out[..., 3:], 1e-4); ys, xs = np.where(out[..., 3] > .1); return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def snapshot(a, seed):
    """A paper photograph with whoever is in it cut out and stuck down, and a line of typing under it."""
    w, h = 640, 760; c = stock.paper(w, h, (236, 230, 214), seed, .5); im = stock.paper(w - 80, 560, a["tint"], seed + 1, .5); H, W = im.shape[:2]; y = np.arange(H)[:, None, None]; im = np.where(y > H * .74, im * np.array([.78, .74, .62], "f4"), im); looks = a["looks"]; n = len(looks)
    if a["blank"]: im = im * .35
    else:
        cut = [flat(q, a["seed"] + 977 * i, a.get("wears") if not i else None, "happy" if (a["n"] + i) % 2 == 0 else "calm", 1 if i % 2 == 0 else -1, 3.0) for i, q in enumerate(looks)]; tall = max(q.shape[0] for q in cut); f = min(H * .84 / tall, W * .92 / (sum(q.shape[1] for q in cut) * (.86 if n > 1 else 1))); f = max(f, H * .42 / tall); widths = [q.shape[1] * f for q in cut]; x = (W - sum(widths) * (.86 if n > 1 else 1)) / 2
        for i, q in sorted(enumerate(cut), key=lambda p: p[1].shape[1] < 300):   # the broad things behind
            q = stock.cv2.resize(q, None, fx=f, fy=f, interpolation=stock.cv2.INTER_AREA if f < 1 else stock.cv2.INTER_LINEAR); at = int(x + sum(widths[:i]) * (.86 if n > 1 else 1)); layer = np.zeros((H, W, 4), "f4"); hh, ww = q.shape[:2]; y0 = int(H * (.93 if ww < 300 else .90)) - hh; a0, b0 = max(at, 0), max(y0, 0); part = q[b0 - y0:, a0 - at:a0 - at + W - a0]; layer[b0:b0 + part.shape[0], a0:a0 + part.shape[1]] = part
            m = layer[..., 3:]; dark = stock.cv2.GaussianBlur(np.roll(m[..., 0], (7, 6), (0, 1)), (0, 0), 6)[..., None]; im = im * (1 - .35 * dark * (1 - m)); im = im * (1 - m) + layer[..., :3] * m
    c[40:40 + H, 40:40 + W] = im
    if a["caption"]: rows = stock.stacked(a["caption"]) if len(a["caption"]) > 16 else [a["caption"]]; size = 58 if len(rows) == 1 else 44; f = stock.font("SpecialElite", size); size = int(size * min(1, (w - 70) / max(f.getlength(r) for r in rows))); f = stock.font("SpecialElite", size); c = stock.mark(c, stock.letters(w, h, lambda d: [d.text((w / 2, 680 + (i - (len(rows) - 1) / 2) * size * 1.08), r, fill=255, font=f, anchor="mm") for i, r in enumerate(rows)]), stock.INK, .92, seed)
    if a["blank"]: c = stock.mark(c, stock.letters(w, h, lambda d: d.text((w / 2, 320), "?", fill=255, font=stock.font("AbrilFatface", 330), anchor="mm")), (230, 220, 196), .9, seed)
    return stock.pack(c, np.ones((h, w), "f4"))


def album(s):
    b, d = s.b, told(s.b); desk = Desk(s, stand=False); rows = d["photos"]; n = len(rows); at = album_times(b, s.when, s.start); tall = fit.tall(s); r = random.Random(hash_of(s.id)); cols = (1 if n == 1 else 2) if tall else (n if n < 4 else 3 if n > 4 else 2 if fit.narrow(s) else 4); lines = math.ceil(n / cols); W = 3.3; H = W * 760 / 640; spots = []
    for i in range(n): k = i // cols; m = n - k * cols if k == lines - 1 else cols; spots.append(((i % cols - (min(m, cols) - 1) / 2) * (W + .35) + r.uniform(-.1, .1), ((lines - 1) / 2 - k) * (H + .30) + r.uniform(-.1, .1), r.uniform(-.09, .09)))
    def items(t):
        made = []
        for i, (x, y, rz) in enumerate(spots):
            u = t - at[i] + .35
            if u < 0: continue
            e = clamp(u / .55); q = Item(texture(s.id, f"photo{i}"), w=W, h=H, x=x + 2.2 * (1 - e) * (-1) ** i, y=y - 1.0 * (1 - e), z=.08 + .015 * i + 4.6 * (1 - e * e), rz=rz + .9 * (1 - e) * (-1) ** i, rx=.5 * (1 - e), fibre=.15, gloss=.22, grid=(14, 14), wave=(.10 * math.exp(-(u - .5) * 7), 1.4, 1.1, u * 26) if u > .5 else (0, 0, 0, 0))
            made.append(q)
        return made
    s.extra.append(items); s.sounds += [(a + .2, "slap", .9) for a in at]; box = lambda i: (spots[i][0] - W / 2, spots[i][1] - H / 2, 0, spots[i][0] + W / 2, spots[i][1] + H / 2, .2)
    if d.get("label"): desk.tag("title", 0, max(q[1] for q in spots) + H / 2 + .8, 5.0, high=.95)
    desk.look(s.start, [box(0)], .30, .14, .2, 5.6, .80)
    for i, a in enumerate(at[1:], 1): desk.look(max(a, s.shots[-1][0] + .6), [box(i)] if i % 3 else [box(j) for j in range(max(i - 1, 0), i + 1)], .20 + .10 * (i % 2), .12 * (-1) ** i, .2, 5.6, .80)
    desk.look(max(s.end, s.shots[-1][0] + .8), [*(box(i) for i in range(n)), *(["title"] if d.get("label") else [])], .16, 0, .2, 6.5, .90)


# --- letter: written line by line, as it is read out

def letter_times(b, said, start): d = b["letter"]; at = spaced(d["lines"], said, start, .9, .25); return at
def letter_hold(b, said, start): d = b["letter"]; at = letter_times(b, said, start); return at[-1] + spell(d["lines"][-1]["text"]) + (1.0 if d.get("sign") else .4) + READ
def spell(text): return min(.5 + .035 * len(text), 2.6)


def letter_sheets(b):
    d = b["letter"]; jobs = common(b) | plain(b, pen="navy", nib="mustard") | {texture(b["id"], "page"): ("wonder-page", {"kind": d.get("kind") or "letter"})}
    for i, q in enumerate(rows_of(d)): jobs[texture(b["id"], f"line{i}")] = ("wonder-hand", {"text": q["text"], "sign": i >= len(d["lines"]), "narrow": fit.upright(b)})
    return jobs


def rows_of(d): return [*d["lines"], *([{"text": d["sign"]}] if d.get("sign") else [])]


def page(a, seed):
    w, h = 1000, 1240; c = stock.paper(w, h, {"letter": (238, 228, 204), "diary": (228, 214, 184), "telegram": (224, 200, 142)}.get(a["kind"], (238, 228, 204)), seed, 1.2); rule = stock.letters(w, h, lambda d: ([d.line((60, y, w - 60, y), fill=120, width=3) for y in range(190, h - 40, 96)], d.line((130, 0, 130, h), fill=150, width=3) if a["kind"] == "diary" else None)); c = stock.mark(c, rule, (110, 132, 146), .5, seed); return stock.tear(stock.fold(stock.fold(c, .34, False, seed), .67, False, seed + 1), seed, "tblr", .8)


def hand(a, seed):
    """A line in somebody's own hand: the letters lean, and no two sit quite alike."""
    f = stock.font("LibreCaslonText-Regular" if not a["sign"] else "LibreCaslonText-Bold", 82); most = 1050 if not a["narrow"] else 900; rows, row = [], ""
    for q in a["text"].split():
        if row and f.getlength(f"{row} {q}") > most: rows.append(row); row = q
        else: row = f"{row} {q}".strip()
    rows.append(row); w, h = most + 130, 118 * len(rows) + 30; r = random.Random(seed)
    def draw(d):
        for i, text in enumerate(rows):
            x = 24
            for ch in text: d.text((x, 104 + 118 * i + r.uniform(-3.5, 3.5) + 3 * math.sin(x / 90)), ch, fill=r.randrange(215, 256), font=f, anchor="ls"); x += f.getlength(ch) + r.uniform(-1.5, 1.5)
    m = stock.letters(w, h, draw); m = stock.cv2.warpAffine(m, np.array([[1, -.22, .22 * h], [0, 1, 0]], "f4"), (w, h)); return stock.pack(np.ones((h, w, 3), "f4") * np.array((34, 48, 92), "f4") / 255, np.clip(m * (1 + .25 * stock.noise(h, w, 9, seed, 2)), 0, 1))


def letter(s):
    b, d = s.b, told(s.b); desk = Desk(s, stand=False); rows = rows_of(d); at = letter_times(b, s.when, s.start); T = lambda k: texture(s.id, k); W = 7.6 if not fit.tall(s) else 5.6
    if d.get("sign"): at = [*at, at[-1] + spell(rows[-2]["text"]) + .2]
    wide = W * .80; high = [wide / s.k.aspect[T(f"line{i}")] for i in range(len(rows))]; gap = .10; H = max(sum(high) + gap * len(rows) + 1.6, W * .62); y = H / 2 - .75; tops = []
    for h in high: tops.append(y); y -= h + gap
    late = [spell(q["text"]) for q in rows]; late = [min(v, max((at[i + 1] - at[i]) if i + 1 < len(at) else v, .5)) for i, v in enumerate(late)]; open_ = lambda t: ease((t - s.start + .1) / .9)
    def items(t):
        e = open_(t); made = [Item(T("page"), w=W, h=H, z=.08, rz=.012, fibre=.6, grid=(20, 60), curl=((0, H / 2 - .1 - H * .5 * e, 0, 1, .5, 3.0 * (1 - e)),) if e < 1 else ())]; tip = None
        for i, h in enumerate(high):
            u = clamp((t - at[i]) / late[i])
            if u <= 0: continue
            n = max(round(h / (wide / (1180 if not fit.tall(s) else 1030) * 118)), 1); x = -W * .02
            for k in range(n):   # every row of the line in its turn
                v = clamp(u * n - k); hh = h / n
                if v: made.append(Item(T(f"line{i}"), w=wide, h=hh, x=x, y=tops[i] - hh * (k + .5), z=.10, uv=(0, k / n, 1, 1 / n), wipe=v * 1.02 if v < 1 else 1.0, ink=True, shadow=False, fibre=0, order=2))
                if 0 < v < 1: tip = (x - wide / 2 + wide * v, tops[i] - hh * (k + .62) + .07 * math.sin(t * 24))
        rest = (W / 2 + .7, -H * .1); p = tip or rest; made.append(Item(T("pen"), mesh=quill(), basis=held(np.eye(4), p[0], p[1], .16 if tip else .22, rz=-.75 + (.05 * math.sin(t * 19) if tip else 0), rx=-math.pi / 2 + (.5 if tip else 0)), fibre=.3, gloss=.3)); return made
    s.extra.append(items); s.sounds += [(s.start + .1, "unroll", .8)] + [(a + k * .5, "marker", .25) for a, v in zip(at, late) for k in range(int(v / .5) + 1)]; box = (-W / 2, -H / 2, 0, W / 2, H / 2, .1); line = lambda i: (-W / 2 + .2, tops[i] - high[i], .1, W / 2, tops[i] + .25, .2)
    desk.look(s.start, [box], .40, .16, .2, 6.5, .92)
    for i, a in enumerate(at): desk.look(max(a, s.shots[-1][0] + .6), [line(i), line(max(i - 1, 0))], .46, .10 * (-1) ** i, .2, 5.0, .92)
    if d.get("label"): desk.tag("title", 0, H / 2 + .7, 5.0, high=.9)
    desk.look(max(s.end, s.shots[-1][0] + .7), [box, *(["title"] if d.get("label") else [])], .24, 0, .2, 6.5, .92)


@functools.lru_cache(None)
def quill():
    from lens import lathe
    p, n, u = lathe([(.001, 0), (.05, .28), (.085, .34), (.095, 1.2), (.09, 3.0), (.001, 3.05)], 14); return p, n, u


SHOTS = {"heavens": (heavens, heavens_sheets, heavens_hold), "grow": (grow, grow_sheets, grow_hold), "rooms": (rooms, rooms_sheets, rooms_hold), "unlock": (unlock, unlock_sheets, unlock_hold), "zoom": (zoom, zoom_sheets, zoom_hold), "small": (small, small_sheets, small_hold), "threads": (threads, threads_sheets, threads_hold), "album": (album, album_sheets, album_hold), "letter": (letter, letter_sheets, letter_hold)}
PAPERS = {"wonder-sky": sky_wheel, "wonder-ridge": ridge, "wonder-ribbon": ribbon, "wonder-bow": bow, "wonder-trail": trail, "wonder-leaf": leafy, "wonder-paper": wallpaper, "wonder-plate": plate, "wonder-wave": wave_, "wonder-photo": snapshot, "wonder-page": page, "wonder-hand": hand}
