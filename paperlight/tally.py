"""Parts, rankings, counted samples and signed entries as things on paper."""
import math
import random
from urllib.parse import quote

import fit
import numpy as np

import stock
from acts import clamp, ease, out
from lens import Item, turn

LISTS = {"share": ("parts", 2, 6), "rank": ("items", 2, 7), "ledger": ("rows", 2, 7),
         "tower": ("items", 2, 5), "gauge": ("steps", 1, 5), "measure": ("items", 1, 4)}
PHYSICAL = ("balance", "tower", "gauge", "measure")
SHOTS = (*LISTS, "ratio", "balance")
SLATE = (93, 105, 123)
TINTS = ("teal", "mustard", "oxblood", SLATE, "sage", "bone")
W, H = 1500, 900
WHEEL = 660


def texture(beat_id, piece):
    return f"tally:{quote(beat_id, safe='')}:{piece}"


def number(v):
    return type(v) is int or type(v) is float and math.isfinite(v)


def check(plan):
    for b in plan["beats"]:
        shot = b.get("shot")
        if shot not in SHOTS: continue
        data = b.get(shot)

        def need(ok, message):
            if not ok: raise SystemExit(f"{b['id']}: {shot} {message}")

        need(isinstance(data, dict), "needs an object")
        for key in ("label", "unit", "source"):
            need(key not in data or isinstance(data[key], str), f"needs text for {key}")
        if shot == "ratio":
            hit, total = data.get("hit"), data.get("total")
            need(type(hit) is int and type(total) is int and 0 <= hit <= total and total >= 1,
                 "needs whole numbers with 0 <= hit <= total and total >= 1")
            rows = [data]
        elif shot == "balance":
            rows = [data.get("left"), data.get("right")]
        else:
            key, least, most = LISTS[shot]; rows = data.get(key)
            need(isinstance(rows, list) and least <= len(rows) <= most, f"needs {least} to {most} {key}")
            if shot == "ledger" and "total" in data: rows = [*rows, data["total"]]
        if shot == "gauge":
            top = data.get("max"); red = data.get("redline", top)
            need(number(top) and top > 0, "needs a positive finite max")
            need(number(red) and 0 < red <= top, "needs a redline above zero and at most max")
        for q in rows:
            need(isinstance(q, dict), "entries must be objects")
            for key in ("display", "cue"):
                need(key not in q or isinstance(q[key], str), f"needs text for {key}")
            if shot == "ratio": continue
            is_total = shot == "ledger" and q is data.get("total")
            label = q.get("label", "")
            need(isinstance(label, str) and (is_total or shot == "gauge" or label.strip()), "entries need a label")
            v = q.get("value")
            need(number(v) and (shot == "ledger" or v >= 0), "entries need finite values" + ("" if shot == "ledger" else " of 0 or more"))
            if shot == "gauge": need(v <= top, "steps cannot exceed max")
            if shot == "tower":
                need("collapse" not in q or type(q["collapse"]) is bool, "needs true or false for collapse")
                need("drop_cue" not in q or isinstance(q["drop_cue"], str), "needs text for drop_cue")
            need("highlight" not in q or type(q["highlight"]) is bool, "needs true or false for highlight")
        if shot == "share": need(any(q["value"] > 0 for q in rows), "needs a positive whole")


def entries(b):
    shot = b["shot"]; data = b[shot]
    if shot == "ratio": return [data]
    if shot == "balance": return [data["left"], data["right"]]
    rows = data[LISTS[shot][0]]
    if shot == "rank": return sorted(rows, key=lambda q: q["value"], reverse=True)
    if shot == "ledger" and "total" in data: return [*rows, data["total"]]
    return rows


def times(b, said, start):
    """Use one arrival schedule for the animation and the narration's hold."""
    rows = entries(b); at = [start - 9] * len(rows)
    order = [i for i, q in enumerate(rows) if q.get("cue")]
    if b["shot"] in ("share", "rank", "balance", "tower"): order.sort(key=lambda i: said(rows[i]))
    last = start - 1
    for i in order:
        gap = 1.35 if b["shot"] == "measure" else .8 if b["shot"] in PHYSICAL else .58
        last = at[i] = max(start + .5, said(rows[i]), last + gap)
    return at


def counts(data):
    hit, total = data["hit"], data["total"]
    return (hit, total) if total <= 100 else ((200 * hit + total) // (2 * total), 100)


def hold(b, said, start):
    at = times(b, said, start); last = max(at)
    if b["shot"] == "tower":
        drops = topples(entries(b), at, said, start)
        return max([start, *(t + 2.2 for t in at if t >= start), *(t + 1.85 for t in drops if t is not None)])
    if last < start: return start
    if b["shot"] in PHYSICAL: return last + 2.65
    return last + (cascade(counts(b["ratio"])[0]) + 1.4 if b["shot"] == "ratio" else 1.9)


def cascade(n):
    return min(.075 * max(n - 1, 0), 1.55)


def shown(data, q, signed=False):
    if q.get("display"): return q["display"]
    value, unit = q["value"], data.get("unit") or ""; sign = "−" if value < 0 else "+" if signed and value > 0 else ""
    n = f"{abs(value):,}"
    if len(unit) == 1 and unit in "$£€¥₹₩₽": return sign + unit + n
    return sign + (n + unit if unit == "%" else f"{n} {unit}".strip())


def sectors(rows):
    top = max(q["value"] for q in rows); weights = [q["value"] / top for q in rows]
    total, start = sum(weights), -math.pi / 2
    for v in weights:
        end = start + math.tau * v / total
        yield start, end
        start = end


def paper_size(b): return (1000, 1500) if fit.upright(b) else (W, H)


def row_centres(n, first=210, last=735, pitch=117):
    gap = min(pitch, (last - first) / (n - 1))
    return [(first + last) / 2 + (i - (n - 1) / 2) * gap for i in range(n)]


def cells(total):
    cols = math.ceil(math.sqrt(total)); rows = math.ceil(total / cols); step = min(112, 64 * 10 / max(cols, rows))
    return step, [(439 + (i % cols - (cols - 1) / 2) * step, 477 + (i // cols - (rows - 1) / 2) * step) for i in range(total)]


def sheets(b):
    shot = b["shot"]; data = b[shot]; rows = entries(b); name = b["id"]
    if shot in PHYSICAL: return solids(b)
    jobs = {texture(name, "tally"): ("tally-board", {"shot": shot, "label": data.get("label", ""), "source": data.get("source", ""),
                                            **({"tall": True} if fit.upright(b) else {}), "count": len(data["rows"]) if shot == "ledger" else counts(data)[1] if shot == "ratio" else len(rows)})}

    def tile(key, size, label="", value="", tint=None, red=False, swatch=None, rule=False):
        jobs[texture(name, key)] = ("tally-tile", dict(size=size, label=label, value=value, tint=tint, red=red, swatch=swatch, rule=rule))

    if shot == "share":
        for i, (q, (a, z)) in enumerate(zip(rows, sectors(rows))):
            if z > a: jobs[texture(name, f"wedge{i}")] = ("tally-wedge", {"start": a, "end": z, "tint": TINTS[i]})
            tile(f"part{i}", (535, 94), q["label"], shown(data, q), "cream", q.get("highlight", False), TINTS[i])
    elif shot == "rank":
        for tint in ("teal", "oxblood"):
            jobs[f"panel:{tint}:0"] = ("panel", {"tint": tint})
        for i, q in enumerate(rows):
            tile(f"name{i}", (315, 64), q["label"])
            tile(f"worth{i}", (280, 71), value=shown(data, q), tint="cream", red=q.get("highlight", False))
    elif shot == "ratio":
        tile("fraction", (590, 246), value=data.get("display") or f"{data['hit']:,} / {data['total']:,}", tint="cream", red=True)
        if counts(data)[0]: tile("token", (90, 90), tint="oxblood")
    else:
        for i, q in enumerate(data["rows"]):
            tile(f"entry{i}", (840 if fit.upright(b) else 1220, 70), q["label"], shown(data, q, signed=True), red=q["value"] < 0)
        if "total" in data:
            q = data["total"]
            tile("rule", (840 if fit.upright(b) else 1220, 20), rule=True)
            tile("balance", (840 if fit.upright(b) else 1060, 94), q.get("label", ""), shown(data, q), "cream", q["value"] <= 0)
    return jobs


def board(a, seed):
    shot, label, source, n = (a[k] for k in ("shot", "label", "source", "count"))
    tall = a.get("tall"); W, H = (1000, 1500) if tall else (globals()["W"], globals()["H"]); c = stock.paper(W, H, "bone", seed, .95)

    def guides(d):
        if shot == "ratio":
            step, slots = cells(n); r = step * .36
            for x, y in slots: x, y = (x + 61, y + 63) if tall else (x, y); d.rectangle((x - r, y - r, x + r, y + r), outline=180, width=2)
        elif shot == "share":
            d.ellipse((189, 189, 811, 811) if tall else (89, 173, 711, 795), outline=130, width=2)
        else:
            ys = (row_centres(n, 230, 1130, 150) if tall else row_centres(n, 198, 653, 90)) if shot == "ledger" else row_centres(n, 270, 1330, 230) if tall else row_centres(n)
            for y in ys: y = y + 40 if tall and shot == "rank" else y; d.line((94, y + 34, W - 94, y + 34), fill=155, width=2)
            x = 108 if shot == "ledger" or tall else 457; foot = H - 77
            d.line((x, 141, x, foot), fill=145, width=2)
            if shot == "ledger": d.line((x + 10, 141, x + 10, foot), fill=95, width=2)

    def words(d):
        if label:
            d.text((92, 84), label, fill=255, font=stock.fit(label, "LibreCaslonText-Bold", W - 185, 54), anchor="lm")
            d.line((92, 126, W - 92, 126), fill=170, width=3)
        if source: d.text((W - 78, H - 47), f"Source: {source}"[:100], fill=222, font=stock.font("LibreCaslonText-Regular", 26), anchor="rs")

    c = stock.mark(c, stock.letters(W, H, guides), (64, 102, 112), .68, seed)
    c = stock.mark(c, stock.letters(W, H, words), stock.INK, .94, seed)
    return stock.tear(stock.fold(c, .53, True, seed), seed, "tblr", .65)


def tile(a, seed):
    w, h = a["size"]; label, value, tint, swatch = (a[k] for k in ("label", "value", "tint", "swatch"))
    ink = stock.RED if a["red"] else stock.INK; left = 73 if swatch else 30; right = w - 30
    size = min(int(h * .54), 108)
    f = stock.fit(label, "SpecialElite", (w - left - 55) * (.54 if value else 1), min(size, 52))
    g = stock.fit(value, "AbrilFatface", (w - 70) * (.34 if label else 1), size)

    def names(d):
        if a["rule"]: d.line((0, h / 2, w, h / 2), fill=255, width=7)
        if label: d.text((left, h / 2 + 2), label, fill=255, font=f, anchor="lm")

    def amounts(d):
        if value: d.text((right if label else w / 2, h / 2), value, fill=255, font=g, anchor="rm" if label else "mm")

    name, amount = stock.letters(w, h, names), stock.letters(w, h, amounts)
    if tint is None:
        mask = np.maximum(name, amount); grain = np.clip(.87 + .21 * stock.noise(h, w, 3, seed, 2), .35, 1)
        return stock.pack(np.broadcast_to(np.array(ink) / 255, (h, w, 3)), mask * grain)
    c = stock.mark(stock.paper(w, h, tint, seed, .7), name, stock.INK, .95, seed)
    c = stock.mark(c, amount, ink, .97, seed)
    if swatch:
        c = stock.mark(c, stock.letters(w, h, lambda d: d.rectangle((23, 22, 52, h - 22), fill=255)), stock.TINTS.get(swatch, swatch), 1, seed)
    return stock.tear(c, seed, "tblr", .72)


def wedge(a, seed):
    """Cut an arc out of scanned stock, with its lighter exposed edge."""
    lo, hi = a["start"], a["end"]; mid = (lo + hi) / 2; span = hi - lo; m = WHEEL / 2
    y, x = np.mgrid[:WHEEL, :WHEEL].astype("f4"); x -= m; y -= m
    r = np.hypot(x, y); theta = np.remainder(np.arctan2(y, x) - mid + math.pi, math.tau) - math.pi
    snip = stock.noise(WHEEL, WHEEL, 12, seed, 3)
    arc = 311 - r + 1.5 * snip
    cut = arc if span >= math.tau else np.minimum(arc, r * np.sin(np.clip(span / 2 - np.abs(theta), -math.pi / 2, math.pi / 2)))
    edge = np.clip(cut / 2, 0, 1)[..., None]
    c = stock.paper(WHEEL, WHEEL, a["tint"], seed, .8) * (.80 + .20 * edge) + .14 * (1 - edge)
    return stock.pack(c, np.clip(cut + .5, 0, 1))


class Board:
    """The same coordinates for the printed sheet and the things laid on it."""
    def __init__(self, s):
        self.s = s; self.r = random.Random(s.seed); self.b = s.b[s.b["shot"]]
        beside = next(iter(s.assets.values()), None)
        self.tall = s.stacked = fit.tall(s); self.w, self.h = W, H = paper_size(s.b)
        self.k, self.cx, self.cy = ((9.6 / W, 0, -2.4) if beside else (9.6 / W, 0, 0)) if self.tall else (10.7 / W, 2.3, 0) if beside else (13.1 / W, 0, 0)
        s.table(panel=False, litter=0)
        self.paper_z = .27
        s.extra.append(lambda t: [self.item("tally", W / 2, H / 2, (W, H), self.paper_z, fibre=.86, grid=(44, 30),
                                            curl=((W * self.k * .42, -H * self.k * .41, .7, -.7, .59, .43),))])
        if beside: s.put(beside, *((0, self.cy + H * self.k / 2 + 2.9, 5.0) if self.tall else (-5.32, -.2, 5.7)), z=.37, wmax=6.0 if self.tall else 4.1)
        far = 17.0 if beside else 16.5
        s.cam(s.start, .08, -.02, far + .45, .17, -.065, .45)
        s.settle(.08, 0, far, .10, .038, .47, after=2.1)
        s.room = (.08, 3.8)

    def xy(self, x, y):
        return self.cx + (x - self.w / 2) * self.k, self.cy + (self.h / 2 - y) * self.k

    def item(self, key, x, y, size, z, **look):
        x, y = self.xy(x, y)
        return Item(texture(self.s.id, key), w=size[0] * self.k, h=size[1] * self.k, x=x, y=y, z=z, **look)

    def paper(self, key, x, y, size, at, z=.41, lift=.9, tilt=.03):
        rz = self.r.uniform(-tilt, tilt)

        def show(t):
            if t < at: return []
            u = clamp((t - at) / .32); up = lift * (1 - u * u)
            return [self.item(key, x, y, size, z + up, rz=rz + .13 * up, rx=.2 * up, fibre=.57, grid=(16, 10),
                              wave=(.035 * math.exp(-5 * max(0, t - at - .32)) * math.sin(u * math.pi / 2), 1.4, .8, t * 12))]

        self.s.extra.append(show)

    def stamp(self, key, x, y, size, at, draw=False):
        def show(t):
            if t < at: return []
            return [self.item(key, x, y, size, self.paper_z + .018, ink=True, shadow=False, fibre=0,
                              wipe=ease((t - at) / .32) if draw else 1)]
        self.s.extra.append(show)


def share(s):
    lay = Board(s); rows = entries(s.b); at = times(s.b, s.when, s.start); mx, my, px = (500, 500, 500) if lay.tall else (400, 484, 1134)
    for i, (q, (a, b), y, t) in enumerate(zip(rows, sectors(rows), row_centres(len(rows), 915, 1390, 125) if lay.tall else row_centres(len(rows), 224, 765, 108), at)):
        mid = (a + b) / 2; dx, dy = math.cos(mid), math.sin(mid); strong = q.get("highlight")
        gap = 44 if strong else 15
        if b > a:
            def piece(now, key=f"wedge{i}", t=t, dx=dx, dy=dy, gap=gap):
                if now < t: return []
                e = ease((now - t) / .47); loft = math.sin(e * math.pi)
                return [lay.item(key, mx + dx * (4 + gap * e), my + dy * (4 + gap * e), (WHEEL, WHEEL), .39 + .55 * loft,
                                 fibre=.77, grid=(25, 25), wave=(.11 * loft, 1.7, .75, now * 9))]
            s.extra.append(piece)
        lay.paper(f"part{i}", px, y, (700, 123) if lay.tall and len(rows) < 5 else (535, 94), t + .12, tilt=.018)
        if b - a >= .30:
            reach = 218 + gap
            s.pin(*lay.xy(mx + dx * reach, my + dy * reach), t + .48, z=.40)
        else:
            s.pin(*lay.xy(px - 243, y - 20), t + .44, z=.45)
        if strong: s.sounds.append((t + .09, "rip", .9)); s.jolts.append((t + .09, .72))


def rank(s):
    lay = Board(s); rows = entries(s.b); top = rows[0]["value"] or 1; at = times(s.b, s.when, s.start)
    for i, (q, y, t) in enumerate(zip(rows, row_centres(len(rows), 270, 1330, 230) if lay.tall else row_centres(len(rows)), at)):
        start = 112 if lay.tall else 462; length = (510 if lay.tall else 645) * (q["value"] / top); tip = start + length; tint = "oxblood" if q.get("highlight") else "teal"
        lay.stamp(f"name{i}", *((112 + 197, y - 52, (394, 80)) if lay.tall else (265, y, (315, 64))), t); y += 27 * lay.tall
        if length > 0:
            def bar(now, t=t, y=y, length=length, tint=tint):
                if now <= t: return []
                u = out((now - t) / .51); wide = length * u
                x, row = lay.xy(start + wide / 2, y)
                return [Item(f"panel:{tint}:0", w=wide * lay.k, h=57 * lay.k, x=x, y=row, z=.37, fibre=.67, grid=(32, 6),
                             wave=(.10 * math.sin(math.pi * u), 2.3, 1.1, now * 14))]
            s.extra.append(bar)
            s.sounds.append((t + .03, "unroll", .57))
        lay.paper(f"worth{i}", tip + 164, y, (280, 71), t + .21, lift=.65, tilt=.018)
        s.pin(*lay.xy(tip - min(length * .21, 17), y), t + .52, z=.40)


def ratio(s):
    lay = Board(s); hit, n = counts(lay.b); step, slots = cells(n); t, = times(s.b, s.when, s.start)
    lay.paper("fraction", *((500, 1130, (720, 300)) if lay.tall else (1119, 479, (590, 246))), t, z=.47, lift=1.7)
    s.sounds.append((t + .31, "slap", .85)); s.jolts.append((t + .31, .49))
    for i, (x, y) in enumerate(slots[:hit]):
        at = t + cascade(hit) * i / max(1, hit - 1)
        if lay.tall: x, y = x + 61, y + 63
        lay.paper("token", x, y, (step * .65, step * .65), at, z=.34, lift=.43, tilt=.072)
        if i % max(1, hit // 9) == 0: s.sounds.append((at + .27, "tap", .49))


def ledger(s):
    lay = Board(s); rows = lay.b["rows"]; at = times(s.b, s.when, s.start)
    for i, (y, t) in enumerate(zip(row_centres(len(rows), 230, 1130, 150) if lay.tall else row_centres(len(rows), 198, 653, 90), at)):
        lay.stamp(f"entry{i}", *((510, y, (800, 67)) if lay.tall else (750, y, (1220, 70))), t)
        s.sounds.append((t, "stamp", .64))
    if "total" in lay.b:
        t = at[-1]; strong = lay.b["total"]["value"] <= 0
        lay.stamp("rule", *((510, 1225, (840, 20)) if lay.tall else (750, 701, (1220, 20))), t, draw=True)
        lay.paper("balance", *((510, 1310, (840, 94)) if lay.tall else (830, 751, (1060, 94))), t + .14, lift=1.55, tilt=.017)
        s.sounds.append((t + .46, "thud" if strong else "slap", .92 if strong else .74))
        if strong: s.jolts.append((t + .46, .72))


def solids(b):
    shot = b["shot"]; data = b[shot]; rows = entries(b); name = b["id"]
    jobs = {texture(name, k): ("tally-stock", {"tint": c}) for k, c in
            (("frame", "kraft"), ("rim", "bone"), ("pin", "mustard"))}
    if shot in ("balance", "tower", "measure"):
        for i in range(len(rows)):
            jobs[texture(name, f"weight{i}")] = ("tally-stock", {"tint": ("teal", "oxblood", "mustard", "sage", SLATE)[i]})
        if shot == "measure": jobs[texture(name, "rail")] = ("tally-stock", {"tint": "bone", "ruler": True})
    else:
        jobs[texture(name, "pointer")] = ("tally-stock", {"tint": "oxblood"})
        red = data.get("redline")
        jobs[texture(name, "dial")] = ("tally-dial", {"red": red / data["max"] if red is not None else None,
                                               "max_text": shown(data, {"value": data["max"]})})

    def slip(key, size, label="", value="", red=False):
        jobs[texture(name, key)] = ("tally-tile", dict(size=size, label=label, value=value, tint="cream", red=red, swatch=None, rule=False))

    if data.get("label"): slip("title", (700, 101), value=data["label"])
    if data.get("source"): slip("source", (630, 68), label=f"Source: {data['source']}")
    for i, q in enumerate(rows):
        red = shot == "gauge" and "redline" in data and q["value"] >= data["redline"]
        if fit.upright(b) and shot in ("balance", "tower"): slip(f"reading{i}", (300, 100), "", shown(data, q), red); slip(f"name{i}", (300, 78), value=q.get("label", ""))   # one above the other, large enough to read
        else: slip(f"reading{i}", (420, 118), q.get("label", ""), shown(data, q), red)
    return jobs


def solid_stock(a, seed):
    w, h = 580, 320; c = stock.paper(w, h, a["tint"], seed, .89)
    if a.get("ruler"):
        ticks = stock.letters(w, h, lambda d: [d.line((x, h - 26, x, h - (140 if i % 5 == 0 else 75)), fill=250, width=3)
                                              for i, x in enumerate(range(28, w - 18, 13))])
        c = stock.mark(c, ticks, stock.INK, .91, seed)
    return stock.pack(c, np.ones((h, w)))


def dial_angle(fraction):
    return math.radians(216 - 252 * fraction)


def dial_paper(a, seed):
    w = 860; m = w / 2; rad = m - 13
    y, x = np.mgrid[:w, :w].astype("f4"); x -= m; y = m - y
    r = np.hypot(x, y); angle = np.remainder(math.radians(216) - np.arctan2(y, x), math.tau)
    cut = rad - r + stock.noise(w, w, 18, seed, 3) * 2.8
    c = stock.paper(w, w, "bone", seed, .8)
    a_red = a["red"]
    if a_red is not None:
        mask = (angle >= math.radians(252) * a_red) & (angle <= math.radians(252)) & (r > .79 * rad) & (r < .89 * rad)
        c = stock.mark(c, mask.astype("f4"), stock.RED, 1.1, seed)

    def print_ticks(d):
        for i in range(41):
            theta = dial_angle(i / 40); u, v = math.cos(theta), -math.sin(theta)
            f = .73 if i % 10 == 0 else .82
            d.line((m + f * rad * u, m + f * rad * v, m + .91 * rad * u, m + .91 * rad * v), fill=242, width=5 if i % 10 == 0 else 2)
        for t, f in (("0", 0), (a["max_text"], 1)):
            theta = dial_angle(f)
            d.text((m + .60 * rad * math.cos(theta), m - .60 * rad * math.sin(theta) + 17), t, fill=240,
                   font=stock.fit(t, "SpecialElite", 145, 43), anchor="mm")
        d.ellipse((m - .94 * rad, m - .94 * rad, m + .94 * rad, m + .94 * rad), outline=126, width=2)

    c = stock.mark(c, stock.letters(w, w, print_ticks), stock.INK, .91, seed)
    return stock.pack(c, np.clip(cut + .5, 0, 1))


def prism(polygon, thick):
    """Extrude counterclockwise paper edges into one solid, including its back."""
    pts, ns, uv = [], [], []
    lo = np.min(polygon, axis=0); span = np.ptp(polygon, axis=0)
    def emit(q, n, u):
        pts.extend(q); ns.extend([n] * len(q)); uv.extend(u)
    up = [(*p, thick / 2) for p in polygon]; down = [(*p, -thick / 2) for p in polygon]
    face = (np.asarray(polygon) - lo) / span
    for i in range(1, len(polygon) - 1):
        for row, n, idx in ((up, 1, [0, i, i + 1]), (down, -1, [0, i + 1, i])):
            emit([row[j] for j in idx], (0, 0, n), face[idx])
    for i, a in enumerate(polygon):
        j = (i + 1) % len(polygon); b = polygon[j]
        dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
        emit((down[i], down[j], up[j], down[i], up[j], up[i]), (dy / d, -dx / d, 0),
             ((0, .25), (1, .25), (1, .65), (0, .25), (1, .65), (0, .65)))
    return np.asarray(pts), np.asarray(ns), np.asarray(uv)


def slab(w, d, h, bevel=.05):
    x, y = w / 2, d / 2; e = min(bevel, x * .2, y * .2)
    return prism([(-x + e, -y), (x - e, -y), (x, -y + e), (x, y - e),
                  (x - e, y), (-x + e, y), (-x, y - e), (-x, -y + e)], h)


def circle(radius, count=40):
    return [(radius * math.cos(t * math.tau / count), radius * math.sin(t * math.tau / count)) for t in range(count)]


def impact(height):
    return math.sqrt(2 * height / 17)


def falling(t, height):
    """Free fall followed by two successively less elastic impacts."""
    g = 17; land = impact(height)
    if t < land: return height - g * t * t / 2
    t -= land; speed = g * land
    for _ in range(2):
        speed *= .29; flight = 2 * speed / g
        if t < flight: return max(t * (speed - .5 * g * t), 0)
        t -= flight
    return 0


def driven(start, initial, changes, spring, drag, bounds, restitution=.25):
    """Integrate a damped rotor across load changes and hard-stop impacts."""
    step = 1 / 120; starts = [t for t, *_ in changes]; end = max([start, *starts]) + 3.0
    clock = np.union1d(np.arange(start, end + step, step), starts)
    path = np.empty(len(clock)); path[0] = pos = target = initial
    force = 1.; speed = 0.; strikes = []; i = 0
    for n, (last, now) in enumerate(zip(clock, clock[1:]), 1):
        dt = now - last
        while i < len(changes) and changes[i][0] <= last:
            _, target, force = changes[i]; i += 1
        speed += (spring * (target - pos) * force - drag * speed) * dt
        pos += speed * dt
        if pos < bounds[0] or pos > bounds[1]:
            if abs(speed) > .20 and (not strikes or now - strikes[-1] > .26): strikes.append(now)
            pos = min(max(pos, bounds[0]), bounds[1]); speed *= -restitution
        path[n] = pos
    return lambda t: float(np.interp(t, clock, path)), strikes, clock, path


class Tabletop:
    def __init__(self, s, near, tilt, focus):
        self.s = s; self.data = s.b[s.b["shot"]]
        s.table(panel=False, litter=0); s.cam(s.start, -.15, .15, near + 1.0, tilt + .055, -.15, focus)
        s.cam(s.end + .1, .12, .26, near, tilt, .06, focus, hold=False)
        s.room = (0, 3.44); self.tall = s.stacked = fit.tall(s)
        if self.data.get("source"): self.slip("source", 0 if self.tall else 4.2, -4.6 if self.tall else -3.59, 3.1, .335, s.start - 9)

    def prop(self, key, mesh, x=0, y=0, z=0, **look):
        return Item(texture(self.s.id, key), mesh=mesh, x=x, y=y, z=z, fibre=.63, **look)

    def slip(self, key, x, y, w, h, at):
        self.s.extra.append(lambda t: [Item(texture(self.s.id, key), x=x, y=y, z=.12 + .55 * (1 - ease((t - at) / .27)),
                                                   w=w, h=h, rz=.02 * math.sin(x * 3), fibre=.6)] if t >= at else [])


def balance(s):
    stage = Tabletop(s, 14.7, .49, .82); rows = entries(s.b); at = times(s.b, s.when, s.start)
    largest = max(q["value"] for q in rows) or 1
    mass = [q["value"] / largest for q in rows]; height = 2.65; landed = [t + impact(height) for t in at]
    live = [m if t < s.start else 0 for m, t in zip(mass, at)]
    base = live[:]
    target = lambda loads: .34 * (loads[1] - loads[0])
    stop = .265
    changes = []
    for i in sorted(range(2), key=landed.__getitem__):
        if at[i] < s.start or not mass[i]: continue
        live[i] = mass[i]
        changes.append((landed[i], target(live), 1 / (1 + sum(live) * .68)))
        s.sounds.append((landed[i], "thud", .52 + .35 * mass[i]))
    angle, strikes, _, _ = driven(s.start, min(max(target(base), -stop), stop), changes, 118, 7.8, (-stop, stop), .19)
    for t in strikes:
        s.sounds.append((t, "thud", .91)); s.jolts.append((t, .9))
    pivot, arm, y = (2.1, 2.45, .25) if stage.tall else (1.47, 4.17, .25)   # an upright frame has height to use, not width
    deep = 1.7 if stage.tall else 1.0; foot = slab(3.0, 2.15, .21); support = prism([(-1.29, .04), (1.29, .04), (0, pivot + .06)], .86)
    beam = slab(2 * arm + .65, .53, .29); pan = slab(2.38, 1.67, .19, .15); key = prism(circle(.16, 22), .19)
    bracket = slab(.82, .83, .24); finish = [slab(1.76, 1.12, h * 1.58 * deep) if h else None for h in mass]
    if stage.data.get("label"): stage.slip("title", 0, 2.28, 4.6, .64, s.start - 9)
    for i, q in enumerate(rows):
        due = min(s.start - .1, landed[i]) if at[i] < s.start else landed[i]
        if stage.tall: stage.slip(f"name{i}", (2 * i - 1) * 1.66, -1.95, 3.0, .78, due); stage.slip(f"reading{i}", (2 * i - 1) * 1.66, -2.90, 3.0, 1.0, due)
        else: stage.slip(f"reading{i}", (2 * i - 1) * 4.18, -1.93, 3.3, .82, due)

    def items(now):
        a = angle(now)
        made = [stage.prop("rim", foot, 0, y, .145), stage.prop("frame", support, 0, y, .195, rx=math.pi / 2),
                stage.prop("frame", beam, 0, y, pivot, ry=a), stage.prop("pin", key, 0, y - .48, pivot, rx=math.pi / 2)]
        for i, t in enumerate(at):
            x = (2 * i - 1) * arm; dz = -x * math.sin(a); x *= math.cos(a)
            z = pivot + dz
            made.extend([stage.prop("frame", bracket, x, y, z + .14), stage.prop("rim", pan, x, y, z + .31)])
            if now >= t and finish[i] is not None:
                lift = falling(now - t, height) if t >= s.start else 0.
                made.append(stage.prop(f"weight{i}", finish[i], x, y, z + .405 + .79 * mass[i] * deep + lift))
        return made
    s.extra.append(items)


LAYER_DELAY = .145
LAYER_DROP = 2.06
SLABS = 5


def topples(rows, at, said, start):
    return [max(start + .75, t + (SLABS - 1) * LAYER_DELAY + impact(LAYER_DROP) + .39,
                said({"cue": q["drop_cue"]}) if q.get("drop_cue") else t)
            if q["value"] > 0 and (q.get("collapse") or q.get("drop_cue")) else None for q, t in zip(rows, at)]


def tumble(elapsed, level, thick, depth):
    """Pivot together about the rear edge, then slide apart and rock on contact."""
    floor = .13
    if elapsed < .55:
        a = -math.pi / 2 * clamp(elapsed / .55) ** 2
        y = depth / 2 - depth / 2 * math.cos(a) - level * math.sin(a)
        z = floor - depth / 2 * math.sin(a) + level * math.cos(a)
        return y, z, a
    t = elapsed - .55; part = out(t / .75); slab_index = level / thick - .5
    y = depth / 2 + level + (.13 + .19 * slab_index) * part
    a = -math.pi / 2 + .12 * math.sin(t * 17) * math.exp(-t * 5) * part
    rest = math.sin(abs(a)) * depth / 2 + abs(math.cos(a)) * thick / 2
    return y, floor + rest + .15 * abs(math.sin(t * 14)) * math.exp(-t * 6) * part, a


def tower(s):
    stage = Tabletop(s, 15.5, .57, 1.22); rows = entries(s.b); at = times(s.b, s.when, s.start)
    drops = topples(rows, at, s.when, s.start); largest = max(q["value"] for q in rows) or 1
    spacing = min(2.9, 5.6 / (len(rows) - 1)) if stage.tall else min(3.3, 10.25 / (len(rows) - 1)); y = -.76; depth = 1.29; high = 5.6 if stage.tall else 3.48
    if stage.data.get("label"): stage.slip("title", 0, 3.3, 4.9, .67, s.start - 9)
    for i, (q, t, crash) in enumerate(zip(rows, at, drops)):
        x = (i - (len(rows) - 1) / 2) * spacing; rel = q["value"] / largest
        n = max(1, math.ceil(rel * SLABS)) if rel else 0
        thick = high * rel / n if n else 0.
        mats = [slab(1.45 - .035 * j, depth, thick, .09) for j in range(n)]
        plinth = slab(1.82, 1.71, .09, .09)
        if stage.tall: wide = min(2.75, spacing - .1); stage.slip(f"name{i}", x, -2.45, wide, wide * .26, t); stage.slip(f"reading{i}", x, -2.45 - wide * .31, wide, wide / 3, t)
        else: stage.slip(f"reading{i}", x, -2.4, min(2.35, spacing - .11), .68, t)
        if t >= s.start:
            for j in range(n): s.sounds.append((t + j * LAYER_DELAY + impact(LAYER_DROP), "thud", .45 + .19 * rel))
        if crash is not None:
            s.sounds += [(crash + .55, "thud", .87), (crash + .66, "slide", .55)]
            s.jolts.append((crash + .55, .72))

        def items(now, i=i, t=t, crash=crash, x=x, thick=thick, mats=mats, plinth=plinth):
            made = [stage.prop("rim", plinth, x, y, .085)]
            lift = 0.
            for j, mat in enumerate(mats):
                begun = t + j * LAYER_DELAY
                if now < begun: break
                level = (j + .5) * thick
                if crash is not None and now >= crash:
                    yy, z, a = tumble(now - crash, level, thick, depth)
                else:
                    if t >= s.start: lift = max(lift, falling(now - begun, LAYER_DROP))
                    yy, z, a = 0, .13 + level + lift, 0
                made.append(stage.prop(f"weight{i}", mat, x, y + yy, z, rx=a))
            return made
        s.extra.append(items)


def gauge(s):
    stage = Tabletop(s, 13.8, .48, 1.94); data = stage.data; rows = entries(s.b); at = times(s.b, s.when, s.start)
    vals = [q["value"] / data["max"] for q in rows]
    past = [i for i, t in enumerate(at) if t < s.start]
    initial = vals[past[-1]] if past else 0.
    fresh = [(t, v, 1.) for t, v in zip(at, vals) if t >= s.start]
    needle, _, clock, path = driven(s.start, initial, fresh, 101, 7.1, (0., 1.), .18)
    if "redline" in data:
        limit = data["redline"] / data["max"]; prev = s.start - 1.
        for i in np.flatnonzero((path[:-1] < limit) & (path[1:] >= limit)):
            t = clock[i + 1]
            if t - prev < .62: continue
            s.sounds.append((t, "tap", .9)); s.jolts.append((t, .53)); prev = t
    r = 2.53; pitch = 1.04
    body = prism(circle(r, 64), .22); hub = prism(circle(.16, 24), .17)
    hand = prism([(-.43, -.18), (.19, -.12), (1.93, 0), (.19, .12), (-.43, .18)], .13)
    foot = slab(3.8, 2.04, .22, .11); stand = slab(1.05, .66, 2.23)
    origin = np.eye(4); origin[:3, :3] = turn(rx=pitch); origin[:3, 3] = (0, .44, 2.58)

    def place(z, a=0.):
        local = np.eye(4); local[:3, :3] = turn(rz=a); local[2, 3] = z
        return origin @ local

    if data.get("label"): stage.slip("title", *((0, -1.6, 4.6, .74) if stage.tall else (-3.44, -1.44, 3.55, .57)), s.start - 9)

    def items(now):
        seen = [i for i, t in enumerate(at) if now >= t + .22]
        current = max(seen, key=lambda i: (at[i], i)) if seen else None
        made = [stage.prop("frame", foot, 0, .7, .15), stage.prop("frame", stand, 0, 1., 1.22),
                stage.prop("rim", body, basis=origin), Item(texture(s.id, "dial"), w=2 * r, h=2 * r, basis=place(.119), fibre=.65),
                stage.prop("pointer", hand, basis=place(.215, dial_angle(needle(now)))), stage.prop("pin", hub, basis=place(.314))]
        if current is not None:
            made.append(Item(texture(s.id, f"reading{current}"), x=0 if stage.tall else 3.35, y=-3.0 if stage.tall else -1.62, z=.17, w=4.1 if stage.tall else 2.73, h=1.2 if stage.tall else .80, rz=-.044, fibre=.6))
        return made
    s.extra.append(items)


def measure(s):
    stage = Tabletop(s, 14.6, .62, .69); rows = entries(s.b); at = times(s.b, s.when, s.start)
    top = max(q["value"] for q in rows) or 1
    radii = [2.26 * (q["value"] / top) for q in rows]
    discs = [prism(circle(r, 52), .82) if r > 0 else None for r in radii]
    rail = slab(9.65, .72, .30); jaw = slab(.51, 2.65, .61); shoe = slab(1.05, .94, .16)
    ordered = sorted(range(len(at)), key=lambda i: (at[i], i), reverse=True)
    past = [i for i in ordered if at[i] < s.start]
    initial = radii[past[0]] if past else 3.25
    changes = sorted((when, target, 1.) for t, r in zip(at, radii) if t >= s.start
                     for when, target in ((t, 3.25), (t + .68, r)))
    jaws, _, _, _ = driven(s.start, initial, changes, 109, 8.0, (0, 3.42))
    if stage.data.get("label"): stage.slip("title", 0, 2.65, 4.40, .62, s.start - 9)
    for t in at:
        if t >= s.start: s.sounds += [(t + .08, "slide", .49), (t + .94, "tap", .65)]

    def items(now):
        seen = [i for i in ordered if at[i] <= now]; current = seen[0] if seen else None
        made = [stage.prop("rail", rail, 0, .96, .30)]
        aperture = jaws(now)
        if current is not None:
            r = radii[current]; fresh = at[current] >= s.start; t = now - at[current]
            if fresh and t < .35 and len(seen) > 1:
                old = seen[1]; e = ease(t / .35)
                if discs[old] is not None:
                    aperture = max(aperture, radii[old])
                    made.append(stage.prop(f"weight{old}", discs[old], 0, -1.74 + 5.6 * e, .50 + .67 * math.sin(math.pi * e / 2)))
            if discs[current] is not None and (not fresh or t >= .31):
                travel = 1 - ease((t - .31) / .34) if fresh else 0
                aperture = max(r, aperture)
                made.append(stage.prop(f"weight{current}", discs[current], 0, -1.74 - 3.4 * travel, .50 + .27 * travel,
                                       rz=.9 * travel))
            if not fresh or t > .88:
                made.append(Item(texture(s.id, f"reading{current}"), x=3.78, y=-2.67, z=.15, w=3.25, h=.78, rz=-.045, fibre=.64))
        for sign in (-1, 1):
            x = sign * (aperture + .255)
            made.extend([stage.prop("frame", jaw, x, -.55, .49), stage.prop("pin", shoe, x, .95, .54)])
        return made
    s.extra.append(items)
