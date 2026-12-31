"""Money on the move: carried from stop to stop, bursting out to many wallets and drawn back in, crossing a globe, caught in a cage, rolling down through every stage of a scheme."""
import functools
import math
import random

import cv2
import numpy as np
import pymunk

import fit
import physics
import stock
from acts import clamp, ease, out
from case_kit import (BY, KINDS, TALL, Desk, after, block, carrier, carriers, common, disc, drop, faces, flight, hash_of, heading, held, landing, model, pick, pop, riding, spaced, upright)
from lens import Item, lathe, tube, turn
from tally import prism, slab, texture

HOP = 1.25     # how long money is on its way
READ = 1.7


def name_of(q): return (q.get("label") or "").strip()
def worth(q): return q.get("display") or None
def kind_of(q): return q.get("kind") if q.get("kind") in KINDS else "wallet"
def unit_of(b): d = b[b["shot"]]; return d.get("unit") or next((q["unit"] for q in rows_of(d) if q.get("unit")), "$")
def rows_of(d): return [q for v in d.values() for q in (v if isinstance(v, list) else [v]) if isinstance(q, dict)]


def label(b, key, q, **more):
    n, a = name_of(q), worth(q); return {texture(b["id"], key): ("case-name", {"name": n or None, "amount": a, **more})} if n or a else {}


# --- the trail: one sum, stop after stop

WAYS = ("wind", "stairs", "ring", "rows")


def stops_at(n, way, tall):
    """Where the stops stand. Any two are far enough apart for a model, its label and whatever flies between them."""
    if way == "ring" and n < 4: way = "wind"
    if way == "ring": rx, ry = max(5.0, n * 1.16), max(3.6, n * .74); p = [(-rx * math.cos(math.tau * i / n + .35), ry * math.sin(math.tau * i / n + .35)) for i in range(n)]
    elif way == "stairs": p = [(i * 4.5, i * 1.6 if i % 4 < 3 else i * 1.6 - 1.2) for i in range(n)] if n <= 5 else None
    elif way == "wind": p = [(i * 3.9, 1.7 * (-1) ** i) for i in range(n)] if n <= 6 else None
    else: p = None
    if p is None: per = 3 if n <= 6 else 4; p = [((i % per if i // per % 2 == 0 else per - 1 - i % per) * 5.0, -(i // per) * 4.7) for i in range(n)]
    if tall and way != "ring" or tall and n > 5: p = [(1.9 * (-1) ** i, -i * 4.2) for i in range(n)]
    lo, hi = np.min(p, 0), np.max(p, 0); return [tuple(np.array(q) - (lo + hi) / 2) for q in p]


def trail_times(b, said, start):
    rows = b["trail"]["stops"]; at = spaced(rows, said, start, lambda q: HOP + .45 + (.75 if q.get("keeps") else 0), .35)
    at[0] = start + .2; return at


def trail_hold(b, said, start): at = trail_times(b, said, start); return at[-1] + (1.2 if b["trail"]["stops"][-1].get("keeps") else .5) + 1.4 + READ


def trail_sheets(b):
    d = b["trail"]; rows = d["stops"]; jobs = common(b) | carriers(b, pick(b, "by", BY), unit_of(b)) | faces(b, [kind_of(q) for q in rows])
    for i, q in enumerate(rows):
        jobs |= label(b, f"stop{i}", q)
        if isinstance(q.get("keeps"), dict): jobs |= label(b, f"kept{i}", q["keeps"])
    return jobs


def trail(s):
    b, d = s.b, s.b["trail"]; rows = d["stops"]; n = len(rows); by = pick(b, "by", BY); tall = fit.tall(s); p = stops_at(n, pick(b, "way", WAYS), tall); at = trail_times(b, s.when, s.start); side = 1 if hash_of(s.id) % 2 else -1; long = max(at[-1], s.start + .5)
    desk = Desk(s, stand=False); box = [(x - 1.2, y - .7, 0, x + 1.2, y + .5, TALL[kind_of(q)]) for q, (x, y) in zip(rows, p)]; reach = max(1.0, np.ptp(np.array(p), 0).max() / 15); ground = by in ("coin", "van", "boat"); ways = []
    for i in range(1, n):   # what flies goes over the top from door to door; what rolls leaves by one side and comes in at the other, clear of models and labels
        a, c = p[i - 1], p[i]; dx = c[0] - a[0]; o = 1 if dx >= 0 else -1; same = abs(dx) < 3.4
        if ground: o = o if not same else (1 if a[0] >= 0 else -1); ways.append(((a[0] + 1.6 * o, a[1] - .1), (c[0] + (1.6 if same else -1.6) * o, c[1] - .1), (.9 if same else 0) * (1 if (c[1] < a[1]) == (o > 0) else -1)))
        else: ways.append((a, c, side * (.9 if i % 2 else -.7) if by == "plane" else 0))
    lines = [flight((*a, 0), (*c, 0), u, 0, bow)[0] for a, c, bow in ways for u in np.linspace(.12, .88, 14)]
    if d.get("label"): desk.tag("title", 0, max(q[1] for q in p) + 2.6 + reach, 5.0 * reach, z=.10)
    for i, (q, (x, y), t) in enumerate(zip(rows, p, at)):
        kind = kind_of(q); rise = t - HOP * .72 if i else s.start - 1
        def stand(now, i=i, x=x, y=y, t=t, kind=kind, rise=rise):
            if now < rise: return []
            u = now - rise; lean = 1.5 * (1 - 1) + 1.45 * math.exp(-5.5 * u) * math.cos(9 * u) if i else 0; hit = now - t; m = upright(x, y, 0, 0); m[:3, :3] = turn(rz=.10 * math.sin(i * 2.3)) @ turn(rx=-lean); squash = 1 + (.10 * math.exp(-7 * hit) * math.sin(hit * 26) if hit > 0 and i else 0); m[:3, 2] *= squash
            leave = at[i + 1] - HOP if i + 1 < n else 1e9; open_ = max(ease((now - t + .35) / .25) * (1 - ease((now - t - .25) / .3)), ease((now - leave + .3) / .25) * (1 - ease((now - leave - .3) / .3))); return model(s.id, i, kind, m, now, open_, stir=(now * 3 if kind == "mixer" and hit > 0 else 0))
        s.extra.append(stand)
        if i: s.sounds.append((rise + .12, "flap", .5))
        k = texture(s.id, f"stop{i}")
        if k in s.k.aspect: desk.tag(f"stop{i}", x, y - 1.25, 3.3 * min(reach, 1.15), t + .12 if i else s.start - 9, high=1.2 * min(reach, 1.15))
        if i:
            h = TALL[kind] + .1; desk.bits(t, x, y - .1, h, 9, 2.4, 4.2, .20); desk.burst(t, x, y + .55, h * .7, 3.0, .42, flat=False); desk.boom(t, .45, "tap" if by == "plane" else "thud", .6)
        if isinstance(q.get("keeps"), dict):
            t1 = t + .55; spots = [(x + dx, y + dy) for dx, dy in ((2.4, .5), (-2.4, .5), (2.4, -1.0), (-2.4, -1.0), (2.3, 1.6), (-2.3, 1.6))]; spots = [q for q in spots if not tall or abs(q[0]) < 3.6] or spots; hx, hy = desk.clear(spots, [*lines, *(q for j, q in enumerate(p) if j != i), *((q[0], q[1] - 1.25) for q in p)])
            def slice_(now, x=x, y=y, t1=t1, hx=hx, hy=hy, i=i):
                if now < t1: return []
                u = clamp((now - t1) / .7); q_, yaw, climb, lean = flight((x, y, TALL[kind_of(rows[i])]), (hx, hy, .2), u, 1.3, 0); m = np.eye(4); m[:3, :3] = turn(rx=(1 - u) * 5, rz=u * 1.4 + i); m[:3, 3] = q_; return [Item("note", mesh=block(1.24, .56, .20), basis=m, fibre=.3)]
            s.extra.append(slice_); desk.boom(t1 + .7, .25, "slap", .5)
            if texture(s.id, f"kept{i}") in s.k.aspect: desk.tag(f"kept{i}", hx, hy - .95, 2.0, t1 + .75, high=.8)
    for i in range(1, n):
        a, c, bow = ways[i - 1]; go = at[i] - HOP; ha, hc = TALL[kind_of(rows[i - 1])] * .9, TALL[kind_of(rows[i])] * .9; way = [flight((*a, 0), (*c, 0), u, 0, bow)[0] for u in np.linspace(0, 1, 30)]; desk.trace(way, go, at[i]); s.sounds.append((go, "whoosh" if by in ("plane", "bundle") else "slide", .5))
        def ride(now, a=a, c=c, go=go, arrive=at[i], bow=bow, ha=ha, hc=hc):
            if not go <= now < arrive: return []
            u = (now - go) / (arrive - go); size = min(1, .35 + 5 * u, .35 + 5 * (1 - u)); return riding(s.id, by, (a[0], a[1], .02 if ground else ha), (c[0], c[1], .02 if ground else hc), u, 1.7, bow, size * 1.15)
        s.extra.append(ride)
    has = lambda i: [box[i], f"stop{i}", f"kept{i}"]; desk.look(s.start, has(0), .62, -.12 * side, .7, 8.6)
    for i in range(1, n):
        go = at[i] - HOP - .1
        if go > s.shots[-1][0] + .4: desk.look(go, has(i - 1), .60, .05 * side, .7, 8.8)
        desk.look(at[i] + .3, has(i) + [(*p[i - 1], .5)] * (n < 4), .66 - .12 * (i % 2), .12 * side * (-1) ** i, .7, 8.8)
    done = at[-1] + (1.6 if rows[-1].get("keeps") else .9); everything = [q for i in range(n) for q in has(i)] + ["title"]; desk.look(max(done + 1.2, s.start + 1.6), everything, .42, .06 * side, .6); desk.look(max(s.end + .1, done + 1.8), everything, .36, -.02, .6, pad=.92)


# --- the burst: one purse, then a crowd of them

FORMS = ("ring", "fan", "wall")
MOST = 44


def shown_of(n): return n if n <= MOST else MOST


def burst_times(b, said, start):
    d = b["burst"]; go = max(said(d) if d.get("cue") else start + 1.0, start + .7); lands = go + 2.3; back = max(said(d["into"]) if d["into"].get("cue") else lands + .9, lands + .5) if isinstance(d.get("into"), dict) else None; return go, lands, back


def burst_hold(b, said, start): go, lands, back = burst_times(b, said, start); return (back + 2.3 if back else lands) + READ


def burst_sheets(b):
    d = b["burst"]; jobs = common(b) | carriers(b, pick(b, "by", ("plane", "coin", "bundle")), unit_of(b)) | faces(b, [kind_of(d["from"]), "wallet", *([kind_of(d["into"])] if d.get("into") else [])]) | label(b, "from", d["from"])
    if d.get("into"): jobs |= label(b, "into", d["into"])
    jobs[texture(b["id"], "many")] = ("case-name", {"name": d.get("to") or "wallets", "amount": "0" * len(f"{d['count']:,}") + "0"}); jobs[texture(b["id"], "sum")] = ("tally-tile", dict(size=(620, 230), label="", value="", tint="cream", red=False, swatch=None, rule=False)); jobs[texture(b["id"], "to")] = ("caption", {"text": d.get("to") or "wallets"}); return jobs


def places_for(n, form, tall, r):
    if form == "ring":
        lot = []; ring = 0; left = n
        while left > 0:
            rad = 3.5 + 1.45 * ring; room = int(math.tau * rad / 1.5); k = min(left, room); k = left if left - k < 4 else k; lot += [((rad + (.12 if i % 2 else -.12)) * math.cos(math.tau * i / k + .3 * ring) * (1.0 if tall else 1.22), (rad) * math.sin(math.tau * i / k + .3 * ring) * (1.3 if tall else .84)) for i in range(k)]; left -= k; ring += 1
        return (0, 0), lot
    cols = max(2, math.ceil(math.sqrt(n * (.62 if tall else .95)))); 
    if form == "fan" and not tall:
        lot = []; left = n; ring = 0
        while left > 0:
            rad = 5.6 + 1.5 * ring; wide = 1.05; k = min(left, max(2, int(rad * wide * 1.5 / 1.35))); k = left if left - k < 3 else k; lot += [(-6.3 + rad * math.cos(a), rad * math.sin(a) * .98) for a in (np.linspace(-wide * .75, wide * .75, k) if k > 1 else [0.0])]; left -= k; ring += 1
        return (-6.3, 0), lot
    lines = math.ceil(n / cols); lot = [((i % cols - (min(cols, n - i // cols * cols) - 1) / 2) * 1.62, (i // cols) * -1.42) for i in range(n)]
    if tall: return (0, 5.2), [(x, y + 1.6) for x, y in lot]
    return (-6.2, 0), [(x + 1.9, y + (lines - 1) * .71) for x, y in lot]


def burst(s):
    b, d = s.b, s.b["burst"]; n = shown_of(d["count"]); tall = fit.tall(s); r = random.Random(hash_of(s.id)); by = pick(b, "by", ("plane", "coin", "bundle")); home, lot = places_for(n, pick(b, "way", FORMS), tall, r); go, lands, back = burst_times(b, s.when, s.start); home = np.array(home, float); lot = np.array(lot, float)
    lo, hi = np.vstack([lot, home[None]]).min(0) - (.7, .9), np.vstack([lot, home[None]]).max(0) + (.7, .9); mid = (lo + hi) / 2; k = max(1.0, (hi[0] - lo[0]) / 15, (hi[1] - lo[1]) / 11); desk = Desk(s, stand=False)
    if d.get("label"): desk.tag("title", mid[0], hi[1] + .9 * k, 5.0 * k, high=1.0 * k)
    order = sorted(range(n), key=lambda i: math.hypot(*(lot[i] - home)) + r.uniform(-.8, .8)); leave = {i: go + 1.15 * (j / max(n - 1, 1)) ** .8 for j, i in enumerate(order)}; land = {i: leave[i] + .55 + .045 * math.hypot(*(lot[i] - home)) for i in range(n)}; last = max(land.values()); scale = .60 if n > 14 else .66 if n > 8 else .72
    away = {i: back + .9 * r.random() for i in range(n)} if back else {}; kind = kind_of(d["from"]); into = kind_of(d["into"]) if back else None; swap = back - .2 if back else 1e9; turnr = {i: r.uniform(-.25, .25) for i in range(n)}
    def purse(now):
        made = []; shake = .10 * math.sin(now * 70) * ease((now - go + .6) / .6) if go - .6 < now < go + 1.2 else 0; m = held(np.eye(4), *home, rz=shake)
        if now < swap or not back: made += model(s.id, 0, kind, m, now, ease((now - go + .25) / .2) * (1 - ease((now - go - 1.6) / .5)))
        else:
            u = now - swap; grow = pop(u, .5); m = np.eye(4); fed = max(0, sum(now >= away[i] + .75 for i in away)); jig = .06 * math.exp(-4 * max(now - back - 1.7, 0)) * math.sin(now * 40) if now > back + .7 else 0; m[:3, :3] = turn(rz=jig) * max(grow, .02) * (1.0 + .45 * fed / n); m[:3, 3] = *home, 0; made += model(s.id, 0, into, m, now, ease((now - back) / .3) * (1 - ease((now - back - 1.9) / .3)), stir=now * 4)
        return made
    s.extra.append(purse); hh = TALL[kind] * .9
    def crowd(now):
        made = []
        for i in range(n):
            x, y = lot[i]; dist = math.hypot(*(lot[i] - home)); bow = .18 * dist * (1 if i % 2 else -1) * (by == "plane"); size = .82 * (scale / .72)
            if leave[i] <= now < land[i]: u = (now - leave[i]) / (land[i] - leave[i]); made += riding(s.id, by, (*home, hh), (x, y, .5), u, .5 + .28 * dist, bow, size * min(1, .4 + 4 * u))
            if now >= land[i] - .12:
                k = max(pop(now - land[i] + .12, .34), .02); emptied = ease((now - away[i]) / .35) if back and now >= away[i] else 0; m = np.eye(4); m[:3, :3] = turn(rz=turnr[i]) @ turn(rx=-1.42 * emptied) * k * scale; m[:3, 3] = x, y, .02 + .12 * emptied; made += model(s.id, i, "wallet", m, now, emptied * .6 if emptied else max(0, 1 - 3 * (now - land[i])))
            if back and away[i] <= now < away[i] + .8: u = (now - away[i]) / .8; made += riding(s.id, by, (x, y, .6), (*home, TALL[into] * .9), u, .4 + .22 * dist, -bow, size)
        return made
    s.extra.append(crowd); s.sounds += [(t, "whoosh", .32) for t in sorted(leave.values())[::max(1, n // 6)]] + [(t, "tap", .4) for t in sorted(land.values())[::max(1, n // 14)]]; desk.boom(go, .7, "rip", .6); desk.bits(go, *home, hh, 18, 3.6, 7.0, .24); desk.burst(go, home[0], home[1] + .6, 1.1, 4.4, .5, flat=False)
    if texture(s.id, "from") in s.k.aspect: desk.tag("from", home[0], home[1] - 1.25, 3.2, until=swap if back else None, high=1.15)
    if back:
        s.sounds += [(t, "whoosh", .3) for t in sorted(away.values())[::max(1, n // 6)]]; desk.boom(back + 1.75, .9); desk.bits(back + 1.7, *home, TALL[into] * 1.4, 22, 3.4, 6.5, .26); desk.burst(back + 1.65, home[0], home[1] + .7, 1.4, 5.0, .55, flat=False)
        if texture(s.id, "into") in s.k.aspect: desk.tag("into", home[0], home[1] - 1.5, 3.8, back + 1.8, high=1.45)
    cx, cy = mid[0], lo[1] - .85 * k; h = desk.tag("sum", cx - .15 * k, cy, 2.6 * k, go + .3, tilt=.01, side=1); desk.tag("to", cx + .15 * k, cy, 3.4 * k, last, high=.95 * k, tilt=.01, side=-1); total = d["count"]; at_ = cx - .15 * k - 1.3 * k
    def tell(now):
        if now < go + .56: return []
        got = sum(now >= land[i] for i in range(n)); v = total if got == n else round(total * (got / n) ** (1 if total <= MOST else 1.4)); return desk.write(f"{v:,}", at_, cy, h * .56, red=got == n, most=2.2 * k)
    s.extra.append(tell); box = (home[0] - 1.3, home[1] - .7, 0, home[0] + 1.3, home[1] + .5, 1.8); field = [(*lo, 0, *hi, .6), box, "sum", "to", "title"]; desk.look(s.start, [box, "from"], .66, -.12, .8, 8.0); desk.look(go - .1, [box, "from"], .60, -.05, .8, 7.4); desk.look(go + 1.6, field, .44, .07, .6)
    if back: desk.look(back, field, .42, -.02, .6); desk.look(back + 1.8, [box, "into"], .62, .10, .7, 9.5); desk.look(max(s.end + .1, back + 2.4), [*field, "into"], .42, .02, .7, 9.0)
    else: desk.look(max(s.end + .1, go + 2.4), field, .36, -.03, .6, pad=.93)


# --- the globe

R = 3.05


@functools.lru_cache(None)
def ball(): a = np.linspace(-math.pi / 2, math.pi / 2, 37); return lathe([(R * math.cos(q) + 1e-4, R * math.sin(q)) for q in a], 72)


def earth(a, seed):
    """The whole world printed for a globe: the same relief and coast as the maps, on tinted paper."""
    w, h = 2400, 1200; rel = cv2.resize(cv2.imread(str(stock.SCANS / "relief.jpg"))[..., ::-1], (w, h), interpolation=cv2.INTER_AREA).astype("f4") / 255; land = cv2.GaussianBlur(cv2.resize(cv2.imread(str(stock.SCANS / "land.png"), 0), (w, h), interpolation=cv2.INTER_AREA).astype("f4") / 255, (0, 0), .8)[..., None]
    land = np.clip((land - .5) * 3 + .5, 0, 1); grey = rel.mean(2, keepdims=True); soil = np.clip((grey - .55) * 1.4 + .80, 0, 1) * np.array([1.0, .84, .60], "f4"); sea = np.array([(44, 92, 96), (38, 52, 78), (128, 156, 150)][a["tint"]], "f4") / 255 * (.92 + .25 * (grey - grey.mean())); edge = np.clip(np.abs(cv2.GaussianBlur(land[..., 0], (0, 0), 1.6) - land[..., 0]) * 3, 0, 1)[..., None]
    c = sea * (1 - land) + soil * land; c = c * (1 - .7 * edge); y, x = np.mgrid[0:h, 0:w]; grid = np.maximum(np.clip(1.4 - np.abs(np.mod(x + 100, 200) - 100), 0, 1), np.clip(1.4 - np.abs(np.mod(y + 100, 200) - 100), 0, 1))[..., None]; c = c * (1 - .16 * grid) + .10 * grid; return stock.pack(np.clip(c * stock.paper(w, h, "bone", seed, .3) / .86, 0, 1), np.ones((h, w), "f4"))


def globe_times(b, said, start): return spaced(b["globe"]["stops"], said, start, 2.0, .5)
def globe_hold(b, said, start): return globe_times(b, said, start)[-1] + .5 + READ + .6


def globe_sheets(b):
    d = b["globe"]; jobs = common(b) | carriers(b, "plane", unit_of(b)); jobs[texture(b["id"], "world")] = ("case-earth", {"tint": hash_of(b["id"]) % 3})
    for i, q in enumerate(d["stops"]): jobs[texture(b["id"], f"stop{i}")] = ("case-name", {"name": q.get("label") or q["place"], "amount": worth(q)}); jobs[texture(b["id"], f"list{i}")] = ("caption", {"text": q["place"].split(",")[0]})
    for k, c in (("stone", "kraft"), ("dark", "charcoal")): jobs[texture(b["id"], k)] = ("case-plain", {"tint": c})
    return jobs


def point(lat, lon): a, o = math.radians(lat), math.radians(lon + 180); return np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)])


def globe(s):
    b, d = s.b, s.b["globe"]; rows = d["stops"]; at = globe_times(b, s.when, s.start); tall = fit.tall(s); q = [point(r["lat"], r["lon"]) for r in rows]; cx, cy, cz = (0, .6, R + 1.0) if tall else (-1.9, .8, R + 1.0); tilt = .95; desk = Desk(s, back=8.0)
    def face_(v): lon = math.atan2(v[1], v[0]); lat = math.asin(max(-1, min(1, v[2]))); return -math.pi / 2 - lon, lat
    aims = []
    for v in q:   # turned the short way round, so that the stop comes to face the camera
        yaw, lat = face_(v)
        if aims: yaw += math.tau * round((aims[-1][0] - yaw) / math.tau)
        aims.append((yaw, max(-.62, min(.75, lat * .8 - .28))))
    marks = [(s.start, aims[0][0] - 1.3 + 0, aims[0][1])]
    for i, t in enumerate(at):
        if i: mid = ((aims[i - 1][0] + aims[i][0]) / 2, (aims[i - 1][1] + aims[i][1]) / 2)
        marks.append((t if i else max(t, s.start + .6), *aims[i]))
        if i + 1 < len(at): marks.append((max(at[i + 1] - 1.45, t + .2), *aims[i]))
    marks.append((max(s.end + .2, marks[-1][0] + .5), aims[-1][0] - .16, aims[-1][1]))
    def frame(t):
        j = max([k for k, m in enumerate(marks) if m[0] <= t] or [0]); a, c = marks[j], marks[min(j + 1, len(marks) - 1)]; u = ease((t - a[0]) / max(c[0] - a[0], .01)) if c is not a else 1; yaw, lat = a[1] + (c[1] - a[1]) * u, a[2] + (c[2] - a[2]) * u; m = np.eye(4); m[:3, :3] = turn(rx=lat) @ turn(rz=yaw); m[:3, 3] = cx, cy, cz; return m
    pin = lathe([(.001, 0), (.018, 0), (.018, .30), (.09, .31), (.13, .40), (.09, .50), (.001, .52)], 12); ring = tube([(1.08 * R * math.cos(a), 0, 1.08 * R * math.sin(a)) for a in np.linspace(-1.9, 1.9, 50)], .10, 8); foot = lathe([(.001, 0), (1.5, 0), (1.5, .12), (.5, .30), (.22, .62), (.001, .62)], 30)
    arcs = []
    for a, c in zip(q, q[1:]):
        w = math.acos(max(-1, min(1, float(a @ c)))); lift = .10 + .42 * w / math.pi; arcs.append(lambda u, a=a, c=c, w=w, lift=lift: (a if w < 1e-3 else (a * math.sin((1 - u) * w) + c * math.sin(u * w)) / math.sin(w)) * R * (1.012 + lift * math.sin(math.pi * u)))
    def items(t):
        m = frame(t); made = [Item(texture(s.id, "world"), mesh=ball(), basis=m, fibre=.5, gloss=.10, grid=(2, 2)), Item(texture(s.id, "stone"), mesh=foot, x=cx, y=cy, z=.02, fibre=.5), Item(texture(s.id, "stone"), mesh=ring, basis=held(np.eye(4), cx, cy, cz, ry=-.41 + math.pi / 2, rz=0), fibre=.5)]
        for i, (v, a) in enumerate(zip(q, at)):
            if t >= a - .18:
                z = v; x = np.cross((0, 0, 1), z); x = x / (np.linalg.norm(x) + 1e-9); e = np.eye(4); e[:3, :3] = np.column_stack([x, np.cross(z, x), z]) * 1.15; e[:3, 3] = v * (R + 1.2 * (1 - clamp((t - a + .18) / .18) ** 2)); made.append(Item("pinhead", mesh=pin, basis=m @ e, fibre=0, gloss=1.0))
        for i, f in enumerate(arcs):
            t0, t1 = at[i + 1] - 1.35, at[i + 1]
            if t < t0: continue
            u = ease((t - t0) / (t1 - t0)); 
            if u > .02: made.append(Item("thread", mesh=tube([f(v) for v in np.linspace(0, u, 26)], .035), basis=m, fibre=0, gloss=.05))
            if u < 1:
                p = f(u); ahead = f(min(u + .03, 1.0)) - f(max(u - .03, 0)); y = ahead / (np.linalg.norm(ahead) + 1e-9); z = p / np.linalg.norm(p); x = np.cross(y, z); x /= np.linalg.norm(x) + 1e-9; e = np.eye(4); e[:3, :3] = np.column_stack([x, y, np.cross(x, y)]) * .78; e[:3, 3] = p + z * .16; made += carrier(s.id, "plane", m @ e)
        return made
    s.extra.append(items); lx = 0 if tall else 5.0; step = min(1.5, 7.4 / len(rows))
    for i, a in enumerate(at):
        s.sounds += [(a - .02, "pin", .8)] + ([(a - 1.35, "whoosh", .5)] if i else []); nxt = at[i + 1] - 1.2 if i + 1 < len(at) else None; k = s.k.aspect[texture(s.id, f"stop{i}")]; h = min(1.25, 3.2 / k)
        under = (frame(a) @ np.array([*(q[i] * R), 1]))[2] > cz + R * .3   # a northern place has its name below the pin, where there is room for it
        def flag(t, i=i, a=a, nxt=nxt, h=h, k=k, under=under):   # the name of the place, on a card pinned beside it, for as long as it is the one spoken of
            if t < a + .05 or nxt and t >= nxt + .25: return []
            g = pop(t - a - .05, .35) * (1 - ease((t - nxt) / .25) if nxt else 1); p = frame(t) @ np.array([*(q[i] * R * 1.14), 1]); 
            return [Item(texture(s.id, f"stop{i}"), w=h * k * g, h=h * g, basis=upright(p[0] + (.2 if tall else .5), p[1] - .55, p[2] + (-.75 - h * .5 if under else 1.0 + h * .5), .35), fibre=.5, rz=0)] if g > .03 else []
        s.extra.append(flag)
        if not tall and len(rows) > 1: desk.sign(f"list{i}", lx + .25 * (i % 2), -.6, 3.1, a + .35, high=.95, z=6.3 - i * min(1.15, 6.0 / len(rows)), lean=.32)
    if d.get("label"): desk.tag("title", 0 if tall else 2.8, -2.4, 4.8, high=1.0)
    ball_ = (cx - R, cy - R * .4, 1.0, cx + R, cy + R * .4, cz + R); desk.look(s.start, [(cx - R * .8, cy, 1.4, cx + R * .8, cy, cz + R * .8)], tilt, -.16, cz)
    for i, t in enumerate(at): desk.look(t + .4, [(cx - R * .9, cy - R * .5, 1.9, cx + R * .9, cy, cz + R * .92)], tilt - .06 * (i % 2), .10 * (-1) ** i, cz + R * .8)
    whole = [ball_, "title", *(f"list{i}" for i in range(len(at)))]; desk.look(at[-1] + 1.7, whole, tilt - .06, .05, cz * .9); desk.look(max(s.end + .1, at[-1] + 2.2), whole, tilt - .08, .10, cz * .9, pad=.92)


# --- caught: the cage comes down

def seize_times(b, said, start): d = b["seize"]; pour = max(said(d["held"]) if d["held"].get("cue") else start + .3, start + .3); return pour, max(said(d) if d.get("cue") else pour + 2.0, pour + 1.5), 0


def seize_hold(b, said, start): _, t, _ = seize_times(b, said, start); return t + 1.4 + READ


def seize_sheets(b):
    d = b["seize"]; jobs = common(b) | carriers(b, "coin", unit_of(b)) | label(b, "held", d["held"])
    if d.get("lost"): jobs |= label(b, "lost", d["lost"])
    if d.get("by"): jobs[texture(b["id"], "by")] = ("stamp", {"text": d["by"]})
    for k, c in (("bar", "charcoal"), ("lock", "mustard"), ("stone", "kraft")): jobs[texture(b["id"], k)] = ("case-plain", {"tint": c})
    return jobs


@functools.lru_cache(8)
def pile(n, seed, wide, g):
    """Coins poured into a heap, three rows deep, each row worked out as real discs landing on each other."""
    r = random.Random(seed); rows = []
    for k in range(3):
        m = n // 3; bodies = [{"x": r.uniform(-.32, .32) * wide, "y": 6.0 + r.uniform(0, 1), "w": .92, "h": .16, "rz": r.uniform(-.6, .6), "spin": r.uniform(-6, 6), "vy": -4, "vx": r.uniform(-1, 1), "weight": 1.2, "wait": .001 + 1.05 * (c + k / 3) / m, "bounce": .28, "grip": .5} for c in range(m)]; rows.append(physics.run(0.0, 3.4, bodies, 0.0, 26 * g, walls=(-wide / 2, 0, wide / 2, 30)))
    return rows


def seize(s):
    b, d = s.b, s.b["seize"]; pour, slam, _ = seize_times(b, s.when, s.start); tall = fit.tall(s); n = 54; wide = 4.6; rows = pile(n, hash_of(s.id) % 999, wide, s.set["gravity"]); H, W, D = 3.9, 5.7, 3.4; y0 = .9; side = 1 if hash_of(s.id) % 2 else -1; lost = d.get("lost"); hang = 6.6; fall = landing(hang); hit = slam + .12; let = hit - fall; r = random.Random(3)
    desk = Desk(s, back=7.5)
    flee = {(k, c) for k in range(3) for c in range(n // 3 - 2, n // 3)} if lost else set(); bars = tube([(0, 0, 0), (0, 0, H)], .085, 8); edge = block(W + .3, .24, .22); edge2 = block(.24, D + .3, .22); go = slam - .75
    def coins(t):
        made = []
        for k, tr in enumerate(rows):
            for c in range(n // 3):
                if t < pour + tr_wait(c, k, n): continue
                x, z, a = tr(c, max(t - pour, 0)); y = y0 + (k - 1) * .86 + .22 * math.sin(c * 2.3 + k)
                if (k, c) in flee and t >= go:   # the part that got away was rolling before the cage came down
                    u = max(t - go - .05 * (2 * k + c % 2), 0); q = 1 - math.exp(-u * 1.5); j = 2 * k + c % 2; tx, ty = (side * (.7 + 1.15 * (j % 3)), -5.0 - 1.15 * (j // 3)) if tall else (side * (5.0 + 1.15 * (j % 3)), -1.0 - 1.15 * (j // 3)); m = np.eye(4); bx, by_ = side * (4.4 if tall else 3.4), -1.9 if tall else y; px, py = (1 - q) ** 2 * x + 2 * q * (1 - q) * bx + q * q * tx, (1 - q) ** 2 * y + 2 * q * (1 - q) * by_ + q * q * ty; roll = math.hypot(tx, ty) * q / .5; m[:3, :3] = turn(rz=math.atan2(ty - y, tx - x) - math.pi / 2); m[:3, 3] = px, py, z * max(1 - 3 * u, 0); made += carrier(s.id, "coin", m, -roll); continue
                made.append(Item(texture(s.id, "coin"), mesh=disc(.50, .13), basis=held(np.eye(4), x, y, z + .06, ry=-a, rx=.10 * math.sin(c + k), rz=0), gloss=.55, fibre=.1))
        return made
    s.extra.append(coins)
    def cage(t):
        z = hang + 1.5 * (1 - ease((t - let + 1.1) / .8)) if t < let else drop(t - let, hang); sway = .035 * math.sin(t * 5.5) * (t < let); m = held(np.eye(4), 0, y0, z, ry=sway + (.03 * swing_(t - hit) if t > hit else 0)); q = []
        if t < let - 1.2: return []
        for x in np.linspace(-W / 2, W / 2, 9): q += [held(m, x, -D / 2, .1), held(m, x, D / 2, .1)]
        for y in np.linspace(-D / 2, D / 2, 5)[1:-1]: q += [held(m, -W / 2, y, .1), held(m, W / 2, y, .1)]
        made = [Item(texture(s.id, "bar"), mesh=bars, basis=e, fibre=.2, gloss=.35) for e in q]; made += [Item(texture(s.id, "bar"), mesh=edge, basis=held(m, 0, e * D / 2, h), fibre=.3, gloss=.3) for e in (-1, 1) for h in (.12, H * .55)] + [Item(texture(s.id, "bar"), mesh=edge2, basis=held(m, e * W / 2, 0, .12), fibre=.3) for e in (-1, 1)] + [Item(texture(s.id, "bar"), mesh=q, basis=held(m, x, y, H + .06), fibre=.3, gloss=.3) for q, x, y in [(edge, 0, e * D / 2) for e in (-1, 1)] + [(edge2, x, 0) for x in np.linspace(-W / 2, W / 2, 6)]] + [Item(texture(s.id, "bar"), mesh=ring_(), basis=held(m, 0, 0, H + .5), gloss=.4, fibre=0)]
        if t > hit + .35:
            u = t - hit - .35; a = .9 * math.exp(-4 * u) * math.cos(10 * u); e = held(m, .0, -D / 2 - .22, H * .55, ry=a); made += [Item(texture(s.id, "lock"), mesh=lock(), basis=held(held(e, 0, -.02, -.62), rx=math.pi / 2), gloss=.45, fibre=.2), Item(texture(s.id, "bar"), mesh=shackle(), basis=e, gloss=.5, fibre=0)]
        return made
    s.extra.append(cage); desk.boom(hit, 1.0, "thud", 1.0); desk.boom(hit + .45, .2, "clack", .8); desk.bits(hit, 0, y0 - D / 2, .2, 16, 4.0, 5.0, .26, spread=math.pi, toward=-math.pi / 2); s.sounds += [(pour + .15 * i, "clack", .35) for i in range(8)]
    if texture(s.id, "held") in s.k.aspect: desk.tag("held", -1.5 * (not tall and bool(d.get("by"))), -2.3, 4.0, pour + 1.0, high=1.5)
    if d.get("by"): desk.tag("by", 2.6 if not tall else -1.6 * side, -2.35 if not tall else -4.6, 3.6, hit + .55, high=1.3, tilt=.09); s.sounds.append((hit + .75, "stamp", .9))
    if lost and texture(s.id, "lost") in s.k.aspect: desk.tag("lost", side * (6.1 if not tall else 1.8), -3.7 if not tall else -7.6, 2.9, hit + .8, high=1.1)
    if d.get("label"): desk.sign("title", 0, 5.2, 6.0, s.start - 9, high=1.2, z=4.6)
    cage_ = (-W / 2, y0 - D / 2, 0, W / 2, y0 + D / 2, H); heap_ = (-2.6, y0 - 1.4, 0, 2.6, y0 + 1, 2.4); desk.look(s.start, [heap_], .92, -.20 * side, 1.0); desk.look(max(slam - .8, s.start + .4), [heap_, "held"], .86, -.06 * side, 1.2); desk.look(hit + .2, [cage_, "held"], .84, .06 * side, 1.4); desk.look(max(s.end + .1, hit + 1), [cage_, "held", "by", "lost", "title"], .76, .13 * side, 1.4)


@functools.lru_cache(None)
def ring_(): return tube([(.42 * math.cos(a), 0, .42 * math.sin(a)) for a in np.linspace(0, math.tau, 26)], .08, 8)
def swing_(u): return math.exp(-6 * u) * math.sin(u * 32)
def tr_wait(c, k, n): return .001 + 1.05 * (c + k / 3) / (n // 3)


@functools.lru_cache(None)
def lock(): return slab(.92, .78, .34, .12)
@functools.lru_cache(None)
def shackle(): return tube([(.26 * math.cos(a), -.05, -.28 + .34 * max(math.sin(a), -.2)) for a in np.linspace(-.2, math.pi + .2, 18)], .065, 8)


# --- the chute: every stage of a scheme, and the money rolling through it

COINS = 7


def chute_times(b, said, start): return spaced(b["chute"]["steps"], said, start, 1.75, .9)


def chute_hold(b, said, start): return chute_times(b, said, start)[-1] + 2.6 + READ


def chute_sheets(b):
    d = b["chute"]; jobs = common(b) | carriers(b, "coin", unit_of(b))
    for i, q in enumerate(d["steps"]): jobs[texture(b["id"], f"step{i}")] = ("caption", {"text": name_of(q)}); jobs[texture(b["id"], f"num{i}")] = ("case-num", {"text": str(i + 1), "tint": ("oxblood", "teal", "mustard", "navy", "sage", "charcoal")[i % 6]}); jobs[texture(b["id"], f"ramp{i}")] = ("case-plain", {"tint": ("oxblood", "teal", "mustard", "navy", "sage", "charcoal")[i % 6]})
    if d.get("result"): jobs |= label(b, "result", d["result"])
    for k, c in (("gate", "charcoal"), ("wall", "kraft"), ("tray", "bone")): jobs[texture(b["id"], k)] = ("case-plain", {"tint": c})
    return jobs


def number_(a, seed):
    w = 300; c = stock.paper(w, w, a["tint"], seed, .4); m = stock.letters(w, w, lambda d: d.text((w / 2, w / 2), a["text"], fill=255, font=stock.font("AbrilFatface", 210), anchor="mm"))[..., None]; pale = a["tint"] in ("oxblood", "teal", "navy", "charcoal"); c = c * (1 - m) + np.array([.94, .90, .80] if pale else [.13, .11, .10], "f4") * m
    y, x = np.mgrid[:w, :w]; return stock.pack(c, np.clip(w / 2 - 4 - np.hypot(x - w / 2, y - w / 2) + 2 * stock.noise(w, w, 20, seed, 2), 0, 1))


@functools.lru_cache(16)
def rolling(ramps, gates, floor, half, g, secs, drop_x, seed):
    """Discs let go at the top, held at each gate until it opens. ramps: ((x0, y0, x1, y1), ...); gates: ((x, y, when), ...)."""
    s = pymunk.Space(); s.gravity = 0, -11.0 * g; s.iterations = 40; s.collision_slop = .01; r = random.Random(seed); fixed = s.static_body
    def wall(p, q, thick=.09): e = pymunk.Segment(fixed, p, q, thick); e.friction, e.elasticity = .7, .25; s.add(e); return e
    for x0, y0, x1, y1 in ramps: wall((x0, y0), (x1, y1))
    wall((-half, floor), (half, floor)); wall((-half, floor), (-half, 20)); wall((half, floor), (half, 20)); shut = [(wall((x, y), (x, y + 1.5), .06), when) for x, y, when in gates]; coins = []
    for i in range(COINS): o = pymunk.Body(1, pymunk.moment_for_circle(1, 0, .33)); o.position = drop_x + r.uniform(-.2, .2), ramps[0][1] + 1.6 + .75 * i; q = pymunk.Circle(o, .33); q.friction, q.elasticity = .28, .34; s.add(o, q); coins.append(o)
    rows = []
    for n in range(int(secs * 240) + 1):
        for e in [e for e in shut if e[1] <= n / 240]: s.remove(e[0]); shut.remove(e)
        if n % 4 == 0: rows.append([(*o.position, o.angle) for o in coins])
        s.step(1 / 240)
    return physics.Track(0.0, np.array(rows), [])


def chute(s):
    b, d = s.b, s.b["chute"]; rows = d["steps"]; n = len(rows); at = chute_times(b, s.when, s.start); tall = fit.tall(s); half = 3.1 if tall else 4.4; left = -1 if hash_of(s.id) % 2 else 1; cx = 0 if tall else -1.6 * left; gap = min(1.75, 8.6 / n) if not tall else min(2.3, 11 / n); top = gap * n / 2 + .35; ramps, gates = [], []
    for i in range(n):
        o = 1 if i % 2 == 0 else -1; y = top - i * gap; hi, lo = -o * half, o * (half - 1.75); ramps.append((hi, y, lo, y - .62)); gates.append((lo - o * .02, y - .62, at[i + 1] - s.start - .15 if i + 1 < n else at[-1] + 1.0 - s.start))
    floor = top - n * gap - .35; tr = rolling(tuple(ramps), tuple(gates), floor, half, s.set["gravity"], s.end - s.start + .5, -half + 1.0, hash_of(s.id) % 97); full = top - floor + 3.2; my = (top + floor) / 2 + .35; desk = Desk(s, stand=False)
    bar = {i: block(math.hypot(r[2] - r[0], r[3] - r[1]) + .1, .20, .62) for i, r in enumerate(ramps)}; side_ = block(.22, full + .2, .66); base = block(2 * half + .5, .24, .66); gate = block(.13, 1.35, .60); tray = block(2 * half, full, .06)
    P = lambda k, mesh, **q: Item(texture(s.id, k), mesh=mesh, fibre=.6, **q)
    def items(t):
        made = [P("wall", tray, x=cx, y=my, z=.05)] + [P("wall", side_, x=cx + e * (half + .2), y=my, z=.36) for e in (-1, 1)] + [P("tray", base, x=cx, y=floor - .2, z=.36)]
        for i, (x0, y0, x1, y1) in enumerate(ramps):
            made.append(P(f"ramp{i}", bar[i], x=cx + (x0 + x1) / 2, y=(y0 + y1) / 2 - .10, z=.36, rz=math.atan2(y1 - y0, x1 - x0))); gx, gy, when = gates[i]; u = t - s.start - when; a = 0 if u < 0 else (1.75 + .5 * math.exp(-3 * u) * math.sin(14 * u)) * (1 if i % 2 == 0 else -1) * min(u * 9, 1)
            if u < 0: made.append(P("gate", gate, x=cx + gx, y=gy + .62, z=.36))
            else: made.append(P("gate", gate, x=cx + gx + math.sin(a) * .65, y=gy + 1.25 - math.cos(a) * .65, z=.36, rz=a))
        for c in range(COINS): x, y, a = tr(c, max(t - s.start, 0)); made.append(Item(texture(s.id, "coin"), mesh=disc(.33, .14), x=cx + x, y=y, z=.34, rz=a, gloss=.55, fibre=.1))
        return made
    s.extra.append(items); lab = cx + left * (half + .55)
    for i, t in enumerate(at):
        y = top - i * gap - .35; s.sounds += [(s.start + gates[i][2], "clack", .7), (s.start + gates[i][2] + .3, "slide", .5)]
        if tall: desk.tag(f"num{i}", (-1 if i % 2 else 1) * (half - .5) * -1, y - .85, .72, t, z=.75, tilt=0); desk.tag(f"step{i}", (.35 if i % 2 else -.35), y - .95, 3.9, t + .05, high=.72, z=.74, tilt=.01)
        else: desk.tag(f"num{i}", lab, y, .9, t, tilt=0, side=-left); desk.tag(f"step{i}", lab + left * 1.1, y, 4.2, t + .08, high=min(gap * .75, 1.2), tilt=.01, side=-left)
    end = at[-1] + 2.0; desk.boom(end, .4)
    if d.get("result") and texture(s.id, "result") in s.k.aspect: desk.tag("result", cx, floor - 1.15, 4.6, end + .1, high=1.4, tilt=.01)
    if d.get("label"): desk.tag("title", cx, top + 1.75, 5.2, high=1.0, z=.72, tilt=.01)
    board = (cx - half, floor - .3, .4, cx + half, top + .9, .7); names = [f"{k}{i}" for i in range(n) for k in ("num", "step")]; desk.look(s.start, [(cx - half, top - gap * 1.4, .4, cx + half * .4, top + 1.2, .6)], .30, -.10, .4)
    for i, t in enumerate(at): y = top - i * gap; desk.look(t + .3, [(cx - half, y - gap * 1.3, .4, cx + half, y + .9, .6), f"num{i}", f"step{i}"], .28, .07 * (-1) ** i, .4)
    desk.look(end - .1, [board, "result", *names], .24, .04, .4); desk.look(max(s.end + .1, end + .6), [board, "result", "title", *names], .18, -.03, .4, pad=.93)


SHOTS = {"trail": (trail, trail_sheets, trail_hold), "burst": (burst, burst_sheets, burst_hold), "globe": (globe, globe_sheets, globe_hold), "seize": (seize, seize_sheets, seize_hold), "chute": (chute, chute_sheets, chute_hold)}
PAPERS = {"case-earth": earth, "case-num": number_}
