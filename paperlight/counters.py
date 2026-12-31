"""Figures that are counted out in front of you: drums, flaps, discs, pen strokes, beads, a filling tank, dominoes, a till roll and a crowd of paper people."""
import functools
import math
import random

import fit
import numpy as np

import physics
import settings
import stock
from acts import clamp, ease, out
from lens import Item, lathe, tube
from tally import SLATE, circle, driven, number, prism, shown, slab, texture

ROWS = {"counter": ("steps", 1, 6), "flaps": ("rows", 1, 6), "jar": ("items", 1, 4), "abacus": ("steps", 1, 5), "tank": ("steps", 1, 5),
        "dominoes": ("items", 2, 7), "receipt": ("rows", 1, 8)}
SHOTS = ("counter", "flaps", "jar", "strokes", "abacus", "tank", "dominoes", "receipt", "people")
READ = 1.9
PAPERS_USED = ("teal", "oxblood", "mustard", "sage", SLATE, "rose")
RESULTS = ("fall", "turn", "leave")
GLYPHS = "0123456789,.’ %+−/$£€¥₦₹₩₽×:"
CARDS = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ,.’%+−/$£€¥₦₹:"
COLS, SIZE = 10, 150


# --- what a plan must say

def check(plan):
    for b in plan["beats"]:
        shot = b.get("shot")
        if shot not in SHOTS: continue
        data = b.get(shot)

        def need(ok, message):
            if not ok: raise SystemExit(f"{b['id']}: {shot} {message}")

        need(isinstance(data, dict), "needs an object")
        for key in ("label", "unit", "source", "cue", "push_cue", "display", "hit_label"): need(key not in data or isinstance(data[key], str), f"needs text for {key}")
        if "each" in data: need(number(data["each"]) and data["each"] > 0, "needs a positive amount for each")
        if shot in ("strokes", "people"):
            hit, total = data.get("hit", data.get("total")), data.get("total")
            need(type(hit) is int and type(total) is int and 0 <= hit <= total and total >= 1, "needs whole numbers with 0 <= hit <= total and total >= 1")
            need(shot != "people" or data.get("result", "fall") in RESULTS, f"needs one of {', '.join(RESULTS)} for result")
            if shot == "strokes": need(math.ceil(total / each(b)) <= 100, "cannot draw more than 100 strokes; make each stand for more")
            continue
        key, least, most = ROWS[shot]; rows = data.get(key)
        need(isinstance(rows, list) and least <= len(rows) <= most, f"needs {least} to {most} {key}")
        early = True
        for q in rows:
            need(isinstance(q, dict), "entries must be objects")
            for k in ("label", "display", "cue"): need(k not in q or isinstance(q[k], str), f"needs text for {k}")
            need(shot in ("counter", "abacus", "tank") or (q.get("label") or "").strip(), "entries need a label")
            if shot != "dominoes" or "value" in q: need(number(q.get("value")) and (shot == "receipt" or q["value"] >= 0), "entries need finite values" + ("" if shot == "receipt" else " of 0 or more"))
            if shot in ("counter", "abacus", "tank"):
                need(early or q.get("cue"), "steps without a cue are from before the beat, so they come first"); early = early and not q.get("cue")
        if shot in ("counter", "abacus"):
            first = data.get("start", 0); need(number(first) and first >= 0, "needs a start of 0 or more"); values = [first, *(q["value"] for q in rows)]
            if shot == "counter":
                need(type(data.get("decimals", 0)) is int and 0 <= data.get("decimals", 0) <= 2, "needs 0 to 2 decimals")
                need(len(str(round(max(values) * 10 ** data.get("decimals", 0)))) <= 12, "has room for 12 figures")
            else: need(round(max(values) / data.get("each", 1)) < 10 ** 7, "has seven rods; make each bead stand for more")
        if shot == "tank": need(number(data.get("goal")) and data["goal"] > 0, "needs a goal above zero")
        if shot == "flaps": need(all(len(shown(data, q)) <= 12 for q in rows), "has 12 flaps to a line; use a shorter display"); need(all(c in CARDS for q in rows for c in shown(data, q).upper()), "has no flap for one of these signs")
        if shot == "dominoes": need(all(type(q.get("holds", False)) is bool for q in rows), "needs true or false for holds")


def entries(b): return [b[b["shot"]]] if b["shot"] in ("strokes", "people") else b[b["shot"]][ROWS[b["shot"]][0]]


def nice(v):
    """The smallest of 1, 2, 5, 10, 20… that is not less than v."""
    if v <= 1: return 1
    e = 10 ** math.floor(math.log10(v) + 1e-9); return int(next(k * e for k in (1, 2, 5, 10) if k * e >= v * (1 - 1e-9)))


def each(b):
    """How much one mark, disc or bead stands for."""
    shot = b["shot"]; data = b[shot]
    if data.get("each"): return data["each"]
    if shot == "strokes": return nice(data["total"] / 60) if data["total"] > 60 else 1
    if shot == "jar": v = [q["value"] for q in data["items"]]; return nice(max(max(v) / 60, sum(v) / 150)) if max(v) > 60 or sum(v) > 150 else 1
    return 1


def crowd(data):
    hit, total = data.get("hit", data["total"]), data["total"]
    if total <= 50: return hit, total
    small = math.gcd(hit, total)
    if total // small <= 50: k = 50 // (total // small); return hit // small * k, total // small * k
    return round(50 * hit / total), 50


# --- when each thing is counted

def pace(b): return (b.get("set") or settings.USUAL)["pace"]
def pull(b): return (b.get("set") or settings.USUAL)["gravity"]


def lasts(b):
    """How long each entry takes to be counted, and how long before the next may start."""
    shot = b["shot"]; data = b[shot]; rows = entries(b); k = pace(b)
    if shot in ("counter", "abacus"):
        was = [data.get("start", 0), *(q["value"] for q in rows)]
        return [(k * d, k * d + .5) for d in (max(1.0, min(.17 * abs(v - u), 3.4)) if shot == "counter" and singly(data, u, v) else 1.7 if shot == "counter" else 1.25 for u, v in zip(was, was[1:]))]
    if shot == "flaps": return [(1.15 * k, .45)] * len(rows)
    if shot == "jar": return [(pour(b, q) + 1.6 / math.sqrt(pull(b)), .7) for q in rows]
    if shot == "strokes": n = math.ceil(data["total"] / each(b)); return [(k * min(.24 * n, 1.2 + .045 * n) + .2, 0)]
    if shot == "tank": return [(1.6, 1.2)] * len(rows)
    if shot == "dominoes": return [(.45, .4)] * len(rows)
    if shot == "receipt": return [(.5, .55 * k)] * len(rows)
    hit = crowd(data)[0]; return [(k * min(.13 * hit, 2.4) + 1.0, 0)]


def singly(data, u, v):
    """Near enough to be counted one by one."""
    return not data.get("decimals") and u == int(u) and v == int(v) and 0 < abs(v - u) <= 25


def times(b, said, start):
    rows = entries(b); long = lasts(b); at = [start - 9.0] * len(rows); free = start + .5; held = [i for i, q in enumerate(rows) if q.get("cue")]
    if b["shot"] in ("jar", "flaps", "dominoes"): held.sort(key=lambda i: said(rows[i]))
    for i in held: at[i] = max(said(rows[i]), free); free = at[i] + long[i][1]
    return at


def pushed(b, said, start):
    data = b["dominoes"]; at = times(b, said, start); return max(start + .8, max(at) + .75, said({"cue": data["push_cue"]}) if data.get("push_cue") else 0)


def hold(b, said, start):
    at = times(b, said, start); end = max([start, *(t + k for t, (k, _) in zip(at, lasts(b)) if t >= start)])
    if b["shot"] == "dominoes": end = pushed(b, said, start) + chain(b)[2]
    if b["shot"] == "receipt": end = max(at[-1], start) + .55 * pace(b) + .9
    return end + (READ if end > start else 0)


# --- the papers

def glyphs(a, seed):
    """Every figure once, so that a count can be printed anew in any frame."""
    w, h = cell(); rows = math.ceil(len(GLYPHS) / COLS); f = stock.font("AbrilFatface", SIZE)
    m = stock.letters(w * COLS, h * rows, lambda d: [d.text((i % COLS * w + w / 2, i // COLS * h + h * .76), c, fill=255, font=f, anchor="ms") for i, c in enumerate(GLYPHS)])
    ink = np.broadcast_to(np.array(a["ink"], "f4") / 255, (*m.shape, 3)); return stock.pack(ink, m * np.clip(.90 + .16 * stock.noise(*m.shape, 4, seed, 2), .4, 1))


def cell(): return 160, 200


@functools.lru_cache(None)
def advance(c): return stock.font("AbrilFatface", SIZE).getlength(c)


def cards(a, seed):
    w, h = 130, 190; rows = math.ceil(len(CARDS) / COLS); f = stock.font("Anton", 150); W, H = w * COLS, h * rows
    c = stock.paper(W, H, a["tint"], seed, .35); yy, xx = np.mgrid[:H, :W]; x, y = xx % w, yy % h; edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    m = stock.letters(W, H, lambda d: [d.text((i % COLS * w + w / 2, i // COLS * h + h * .5), q, fill=255, font=stock.fit(q, "Anton", w - 24, 138), anchor="mm") for i, q in enumerate(CARDS)])
    c = c * (1 - m[..., None]) + np.array([.93, .88, .76]) * m[..., None]; c *= np.where(np.abs(y - h / 2) < 2, .35, 1)[..., None]
    return stock.pack(c, np.clip(edge - 3, 0, 1).astype("f4"))


def drum(a, seed):
    w, h = 220, 300; c = stock.paper(w, h * 10, a["tint"], seed, .3); pale = a["tint"] in ("oxblood", "charcoal", "navy", "teal")
    m = stock.letters(w, h * 10, lambda d: [d.text((w / 2, h * (i + .5) + 4), str(i), fill=255, font=stock.font("AbrilFatface", 262), anchor="mm") for i in range(10)])
    return stock.pack(stock.mark(c, m, (240, 230, 208), 1.6, seed) * (1 - m[..., None]) + np.array([.93, .88, .76]) * m[..., None] if pale else stock.mark(c, m, stock.INK, .96, seed), np.ones((h * 10, w), "f4"))


def tag(a, seed):
    """A small two-line slip: what it is, and how much."""
    w, h = 420, 190 if a["value"] else 120; c = stock.paper(w, h, "cream", seed, .7); f, g = stock.fit(a["label"], "SpecialElite", w - 50, 54), stock.fit(a["value"], "AbrilFatface", w - 60, 84)
    c = stock.mark(c, stock.letters(w, h, lambda d: d.text((w / 2, 52 if a["value"] else h / 2), a["label"], fill=255, font=f, anchor="mm")), stock.INK, .95, seed)
    if a["value"]: c = stock.mark(c, stock.letters(w, h, lambda d: d.text((w / 2, 128), a["value"], fill=255, font=g, anchor="mm")), stock.RED if a.get("red") else stock.INK, .97, seed)
    return stock.tear(c, seed, "tblr", .72)


def pad(a, seed):
    w, h = (1000, 1400) if a.get("tall") else (1500, 820); c = stock.paper(w, h, "bone", seed, .9)
    c = stock.mark(c, stock.letters(w, h, lambda d: [d.line((70, y, w - 70, y), fill=150, width=2) for y in range(200, h - 60, 88)]), (64, 102, 112), .55, seed)
    c = stock.mark(c, stock.letters(w, h, lambda d: (d.text((90, 86), a["label"], fill=255, font=stock.fit(a["label"], "LibreCaslonText-Bold", w - 200, 58), anchor="lm"), d.line((90, 130, w - 90, 130), fill=170, width=3), a["source"] and d.text((w - 80, h - 34), f"Source: {a['source']}"[:100], fill=222, font=stock.font("LibreCaslonText-Regular", 26), anchor="rs"))), stock.INK, .94, seed)
    return stock.tear(c, seed, "tblr", .65)


def stroke(a, seed):
    r = np.random.default_rng(seed); w, h = (760, 420) if a["across"] else (110, 420); n = 320; u = np.linspace(0, 1, n)
    p = np.stack([34 + u * (w - 68), h * .70 - u * h * .40 + 7 * np.sin(u * 4)], 1) if a["across"] else np.stack([w / 2 + 12 * (.5 - u) + r.uniform(4, 9) * np.sin(u * 3 + r.uniform(0, 3)), 24 + u * (h - 48)], 1)
    return stock.pen(p, w, h, 30, stock.RED if a["red"] else stock.INK, seed)


def water(a, seed):
    w, h = 2000, 1200; c = stock.paper(w, h, a["tint"], seed, .5) * a["shade"]; x = np.arange(w); top = 34 + 15 * np.sin(x / 74 + seed) + 8 * np.sin(x / 31 + 2 * seed) + 5 * stock.noise(1, w, 40, seed)[0]
    d = np.arange(h)[:, None] - top[None]; lip = np.clip(d / 7, 0, 1)[..., None]; return stock.pack(c * lip + np.array([.93, .90, .82]) * (1 - lip), np.clip(d, 0, 1).astype("f4"))


def roll(a, seed):
    """The whole till roll, first line at the top."""
    rows = a["rows"]; w = 900; h = HEAD + LINE * (len(rows) + 1) + TAIL; c = stock.paper(w, h, "bone", seed, .3, "paper"); black, red = [], []
    for i, (label, value, bad) in enumerate(rows): (red if bad else black).append((HEAD + LINE * (i + .5), label, value))
    def line(d, y, label, value): g = stock.fit(value, "SpecialElite", w * .48, 58); d.text((w - 60, y), value, fill=255, font=g, anchor="rm"); d.text((60, y), label, fill=255, font=stock.fit(label, "SpecialElite", w - 150 - g.getlength(value), 52), anchor="lm")
    def ink(d):
        d.text((w / 2, HEAD * .45), a["label"], fill=255, font=stock.fit(a["label"], "LibreCaslonText-Bold", w - 130, 60), anchor="mm")
        for y in (HEAD - 16, HEAD + LINE * len(rows) + 6): [d.line((x, y, x + 16, y), fill=220, width=4) for x in range(60, w - 60, 28)]
        for q in black: line(d, *q)
        y = HEAD + LINE * (len(rows) + .5) + 12; g = stock.fit(a["total"], "AbrilFatface", w * .6, 84); d.text((w - 60, y), a["total"], fill=255, font=g, anchor="rm"); d.text((60, y), a["name"], fill=255, font=stock.fit(a["name"], "SpecialElite", w - 160 - g.getlength(a["total"]), 60), anchor="lm")
        if a["source"]: d.text((w / 2, h - 44), f"Source: {a['source']}"[:70], fill=220, font=stock.fit(f"Source: {a['source']}"[:70], "LibreCaslonText-Regular", w - 120, 30), anchor="mm")
    c = stock.mark(c, stock.letters(w, h, ink), stock.INK, .92, seed); c = stock.mark(c, stock.letters(w, h, lambda d: [line(d, *q) for q in red]), stock.RED, .95, seed)
    x = np.arange(w); edge = 10 + 9 * np.abs((x / 26) % 2 - 1); d = np.minimum(np.arange(h)[:, None] - edge[None], h - 1 - np.arange(h)[:, None] - edge[None]); return stock.pack(c, np.clip(d + .5, 0, 1).astype("f4"))


HEAD, LINE, TAIL = 150, 112, 110


def person(a, seed):
    """A plain figure cut from paper. Which of six it is changes the head, the coat and the stance, never who it is."""
    k = a["kind"]; w, h = 300, 620; r = random.Random(k * 7 + 1); half = (76, 88, 70, 94, 80, 66)[k]; hem = (0, 34, 58, 0, 46, 20)[k]; head = (56, 58, 54, 60, 55, 57)[k]
    def body(d):
        m = w / 2; d.ellipse((m - head, 26, m + head, 26 + head * 2.12), fill=255); d.rectangle((m - 21, 120, m + 21, 175), fill=255)
        d.rounded_rectangle((m - half, 158, m + half, 372), radius=46, fill=255); d.polygon([(m - half, 260), (m + half, 260), (m + half * .86 + hem, 412), (m - half * .86 - hem, 412)], fill=255)
        for s in (-1, 1): d.polygon([(m + s * 8, 380), (m + s * half * .84, 380), (m + s * half * .72, 596), (m + s * 22, 596)], fill=255); d.rounded_rectangle((m + s * (half + 12) - 19, 184, m + s * (half + 12) + 19, 392 - 14 * (k % 3)), radius=19, fill=255)
        if k in (2, 5): d.ellipse((m - head - 9, 20, m + head + 9, 104), fill=255)
        if k == 3: d.rectangle((m - head - 24, 52, m + head + 24, 64), fill=255); d.rounded_rectangle((m - head + 6, 10, m + head - 6, 64), radius=12, fill=255)
    m = stock.cv2.GaussianBlur(stock.letters(w, h, body), (0, 0), 3) + .05 * stock.noise(h, w, 10, seed, 2); cut = np.clip((m - .5) * 9 + .5, 0, 1); inner = np.clip((stock.cv2.GaussianBlur(cut, (0, 0), 5) - .62) * 7, 0, 1)[..., None]
    c = stock.paper(w, h, a["tint"], seed, .45); return stock.pack(c * inner + np.array([.94, .91, .84]) * (1 - inner), cut)


PAPERS = {"count-glyphs": glyphs, "count-cards": cards, "count-drum": drum, "count-tag": tag, "count-pad": pad, "count-stroke": stroke, "count-water": water, "count-roll": roll, "count-person": person}


def tints(b, n): own = (b.get("set") or {}).get("papers") or PAPERS_USED; return [own[i % len(own)] for i in range(n)]


def sheets(b):
    shot = b["shot"]; data = b[shot]; rows = entries(b); jobs = {"count:ink": ("count-glyphs", {"ink": stock.INK}), "count:red": ("count-glyphs", {"ink": stock.RED})}
    def add(key, paper, /, **a): jobs[texture(b["id"], key)] = (paper, a)
    def slip(key, size, label="", value="", red=False): add(key, "tally-tile", size=size, label=label, value=value, tint="cream", red=red, swatch=None, rule=False)
    for k, c in (("frame", "kraft"), ("rim", "bone"), ("pin", "mustard"), ("dark", "charcoal")): add(k, "tally-stock", tint=c)
    label = data.get("label") or ""
    if label and shot not in ("strokes", "receipt"): slip("title", (820, 101), value=label)
    if data.get("source") and shot not in ("strokes", "receipt"): slip("source", (630, 68), label=f"Source: {data['source']}")
    papers = tints(b, len(rows))
    if shot == "counter":
        add("drum", "count-drum", tint="cream"); add("drum-low", "count-drum", tint="oxblood")
        if data.get("unit"): slip("unit", (300, 150), value=data["unit"])
        for i, q in enumerate(rows):
            if q.get("label"): slip(f"step{i}", (520, 100), value=q["label"])
    elif shot == "flaps":
        add("cards", "count-cards", tint="charcoal"); add("cards-red", "count-cards", tint="oxblood")
        for i, q in enumerate(rows): slip(f"name{i}", (560, 110), label=q["label"])
    elif shot == "jar":
        for i, q in enumerate(rows): add(f"disc{i}", "tally-stock", tint=papers[i]); add(f"tag{i}", "count-tag", label=q["label"], value=" "); add(f"worth{i}", "count-tag", label=q["label"], value=shown(data, q))
        if each(b) != 1: slip("key", (760, 90), label=f"Each disc is {shown(data, {'value': each(b)})}")
    elif shot == "strokes":
        add("pad", "count-pad", label=label, source=data.get("source") or "", **({"tall": True} if fit.upright(b) else {}))
        for red in (0, 1):
            for v in range(4): add(f"stroke{v}{red}", "count-stroke", red=red, across=0)
            add(f"across{red}", "count-stroke", red=red, across=1)
        if data.get("hit_label"): slip("marked", (700, 110), value=data["hit_label"], red=True)
        slip("sum", (560, 190)); slip("key", (760, 90), label=f"Each stroke is {shown(data, {'value': each(b)})}")
    elif shot == "abacus":
        for i, c in enumerate(tints(b, 7)): add(f"bead{i}", "tally-stock", tint=c)
        for i in range(rods(b)): slip(f"place{i}", (300, 92), label=f"{10 ** i * data.get('each', 1):,}s" if type(data.get("each", 1)) is int else "")
        slip("sum", (900, 190))
        for i, q in enumerate(rows):
            if q.get("label"): slip(f"step{i}", (520, 100), value=q["label"])
    elif shot == "tank":
        c = tints(b, 1)[0]
        for i, shade in enumerate((.66, .84, 1.05)): add(f"water{i}", "count-water", tint=c, shade=shade)
        slip("sum", (760, 220)); slip("part", (560, 130)); add("goal", "count-tag", label="Goal", value=shown(data, {"value": data["goal"]}), red=True)
        for i, q in enumerate(rows):
            if q.get("label"): slip(f"step{i}", (520, 100), value=q["label"])
    elif shot == "dominoes":
        for i, q in enumerate(rows): add(f"block{i}", "tally-stock", tint="charcoal" if q.get("holds") else papers[i]); add(f"tag{i}", "count-tag", label=q["label"], value=(q.get("display") or (shown(data, q) if "value" in q else "")))
    elif shot == "receipt":
        total = {"value": sum_of(rows)}; add("roll", "count-roll", label=label, source=data.get("source") or "", rows=[(q["label"], shown(data, q, signed=any(k["value"] < 0 for k in rows)), q["value"] < 0) for q in rows], total=data.get("display") or shown(data, total), name="Total")
        slip("sum", (900, 230)); slip("so-far", (420, 90), label="So far")
    else:
        for k in range(6): add(f"person{k}", "count-person", kind=k, tint="newsprint" if k % 2 else "cream"); add(f"marked{k}", "count-person", kind=k, tint=(tints(b, 1)[0] if (b.get("set") or {}).get("papers") else "oxblood"))
        hit, total = data.get("hit", data["total"]), data["total"]; slip("sum", (560, 200)); slip("of", (560, 110), value=data.get("display") or f"of {total:,}")
        if crowd(data)[1] != total: slip("key", (760, 90), label=f"{crowd(data)[1]} figures stand for {total:,}")
    return jobs


def sum_of(rows): v = sum(q["value"] for q in rows); return round(v, 4) if isinstance(v, float) else v


# --- the table they are counted on

class Bench:
    def __init__(self, s, near=14.6, tilt=.2, y=0.0, focus=.3):
        self.s, self.b, self.data = s, s.b, s.b[s.b["shot"]]; s.table(panel=False, litter=0); s.aperture = .006
        s.cam(s.start, -.05, y, near + .7, tilt + .05, -.07, focus); s.cam(s.end + .1, .05, y, near, tilt, .05, focus, hold=False); s.room = (0, y + 3.5); self.paper_z = .13; self.tall = s.stacked = fit.tall(s)

    def prop(self, key, mesh, x=0, y=0, z=0, **look): return Item(texture(self.s.id, key), mesh=mesh, x=x, y=y, z=z, **{"fibre": .6, **look})

    def slip(self, key, x, y, w, at=None, until=None, z=.12, tilt=.02):
        """A torn slip laid flat. Returns its height."""
        h = w / self.s.k.aspect[texture(self.s.id, key)]; at = self.s.start - 9 if at is None else at; rz = tilt * math.sin(x * 3 + y)
        def show(t):
            if t < at or until is not None and t >= until: return []
            u = clamp((t - at) / .28); return [Item(texture(self.s.id, key), x=x, y=y, z=z + .8 * (1 - u * u), w=w, h=h, rz=rz + .1 * (1 - u), rx=.15 * (1 - u), fibre=.6)]
        self.s.extra.append(show)
        if at > self.s.start: self.s.sounds.append((at + .26, "slap", .4))
        return h

    def fixtures(self, x=0.0, y=3.62, w=5.0, source=(5.1, -3.95)):
        if self.data.get("label"): self.slip("title", x, y, w, tilt=.008)
        if self.data.get("source"): self.slip("source", *source, 3.6, tilt=.008)

    def write(self, text, x, y, h, z=.128, red=False, align=.5, most=99):
        """Print a figure on whatever lies there. It may be different in every frame."""
        cw, ch = cell(); wide = sum(map(advance, text)); k = min(h / (SIZE * .72), most / max(wide, 1)); left = x - wide * k * align; made = []; rows = math.ceil(len(GLYPHS) / COLS)
        for c in text:
            a = advance(c)
            if c != " ": n = GLYPHS.index(c); made.append(Item("count:red" if red else "count:ink", x=left + a * k / 2, y=y + k * ch * .76 - k * ch / 2 - k * SIZE * .35, z=z, w=cw * k, h=ch * k, uv=((n % COLS) / COLS, (n // COLS) / rows, 1 / COLS, 1 / rows), ink=True, shadow=False, fibre=0, order=.5))
            left += a * k
        return made

    def amount(self, v, places=0):
        """The count so far, in the plan's own way of grouping."""
        how = self.s.set["numbers"].get("group", "comma"); unit = self.data.get("unit") or ""; return (unit if unit in "$£€¥₦₹₩₽" else "") + settings.plain(round(v, places), how, places) + ("%" if unit == "%" else "")


def between(at, values, long, start, first, step=None):
    """The value being shown at any time."""
    def now(t):
        v = first
        for a, q, (k, _) in zip(at, values, long):
            if t >= a: v = v + (q - v) * ease((t - a) / k) if a >= start else q
        return v
    return now


# --- the shots

def cylinder(r, w, sides=60):
    """A drum lying across the page. The first figure faces up; the next one follows from below."""
    a = np.radians(18) - np.linspace(0, math.tau, sides + 1); p = np.stack([np.stack([np.full_like(a, x), r * np.sin(a), r * np.cos(a)], 1) for x in (-w / 2, w / 2)]); n = np.stack([a * 0, np.sin(a), np.cos(a)], 1); v = 1 - np.linspace(0, 1, sides + 1)
    pts, ns, uv = [], [], []
    for i in range(sides):
        for x, j in ((0, i), (0, i + 1), (1, i + 1), (0, i), (1, i + 1), (1, i)): pts.append(p[x, j]); ns.append(n[j]); uv.append((x, v[j]))
    return np.array(pts), np.array(ns), np.array(uv)


def turned(t, at, long, u, v, k, n, one):
    """Where drum k of n stands, in figures. Close numbers are counted through, one by one, as a mileage counter does; far ones spin and settle from the left."""
    base = 10 ** k
    if one:
        e = clamp((t - at) / long) * abs(v - u); e = math.floor(e) + ease(clamp((e % 1) / .75)); x = u + math.copysign(e, v - u); low = x % base; return math.floor(x / base) + max(0, low - (base - 1))
    a, z = u // base % 10, v // base % 10
    if u // base == v // base: return a
    way = 1 if v > u else -1; far = (z - a) * way % 10 + 10 * min(n - 1 - k, 3); begin = .06 * (n - 1 - k); s = clamp((t - at - begin) / max(long - .06 * n, .4)); return a + way * (far * out(s, 3) + (.10 * math.sin(s * 22) * (1 - s) ** 2 if s > .55 else 0) * (far > 0))


def counter(s):
    stage = Bench(s, 14.4, .16, -.25); data = stage.data; rows = entries(s.b); at = times(s.b, s.when, s.start); long = lasts(s.b); places = data.get("decimals", 0); scale = 10 ** places
    values = [round(data.get("start", 0) * scale), *(round(q["value"] * scale) for q in rows)]; n = max(len(str(max(values))), places + 1); how = s.set["numbers"].get("group", "comma")
    breaks = [k for k in range(1, n) if (k - places) > 0 and ((k - places) % 3 == 0 if how != "lakh" else k - places == 3 or k - places > 3 and (k - places) % 2 == 1)] if how != "none" else []; gaps = [*breaks, *([places] if places else [])]
    extra = 2.0 if data.get("unit") and not stage.tall else 0; w = min(1.9 if stage.tall else 1.55, ((10.6 if stage.tall else 12.4) - extra) / (n + .30 * len(gaps))); r = 2.1 * w; mesh = cylinder(r, w * .93); wide = w * (n + .30 * len(gaps)); right = wide / 2 + extra / 2; xs = [right - w * (k + .5) - .30 * w * sum(g <= k for g in gaps) for k in range(n)]
    top = .62; reach = .74 * w; plate = slab(wide + .9, 1.0, .42, .1); cheek = slab(.45, 2 * reach + .2, .42); bar = slab(.26 * w, 2 * reach + .2, .3, .02); knob = lathe([(.001, .3), (.12, .27), (.17, .15), (.17, 0)][::-1], 20); mark = lathe([(.001, .1), (.07 * w, .08), (.09 * w, 0)][::-1], 14)
    stage.fixtures(0, reach + 2.1 + 1.5 * bool(stage.tall and data.get("unit")), 5.4 + 1.8 * stage.tall, (0, -reach - 3.4) if stage.tall else (4.9, -reach - 2.6))
    if data.get("unit"): stage.slip("unit", *((0, reach + 2.0, 2.3) if stage.tall else (right - wide - .45 - .95, 0, 1.75)), z=.3)
    for i, q in enumerate(rows):
        if q.get("label"): stage.slip(f"step{i}", 0, -reach - 1.75, 3.9 + 1.6 * stage.tall, at[i] if at[i] >= s.start else None, next((a for a in at[i + 1:] if a >= s.start), None))
        if at[i] < s.start: continue
        one = singly(data, values[i], values[i + 1]); turns = abs(values[i + 1] - values[i]) if one else 0
        s.sounds += [(at[i] + long[i][0] * (c + .7) / turns, "clack", .5) for c in range(turns)] if one else [(at[i] + .11 * c, "clack", .34) for c in range(int(long[i][0] * .8 / .11))]
        s.sounds.append((at[i] + long[i][0], "thud", .5)); s.jolts.append((at[i] + long[i][0], .3))
    def items(t):
        i = max([j for j, a in enumerate(at) if t >= a], default=None); made = []
        for k in range(n):
            if i is None: d = values[0] // 10 ** k % 10
            elif at[i] < s.start: d = values[i + 1] // 10 ** k % 10
            else: d = turned(t, at[i], long[i][0], values[i], values[i + 1], k, n, singly(data, values[i], values[i + 1]))
            made.append(stage.prop("drum-low" if k < places else "drum", mesh, xs[k], 0, top - .16 - r, rx=-math.radians(36) * d, fibre=.25, gloss=.12))
        for y in (-1, 1): made.append(stage.prop("frame", plate, right - wide / 2, y * (reach + .5), top - .1))
        for x in (right - wide - .22, right + .22): made.append(stage.prop("frame", cheek, x, 0, top - .1)); made += [stage.prop("pin", knob, x, y * (reach + .5), top + .1, gloss=.5) for y in (-1, 1)]
        for g in gaps: x = xs[g] + w * .5 + .15 * w; made += [stage.prop("rim", bar, x, 0, top - .16), stage.prop("dark", mark, x, -reach * .62, top - .01)]
        return made
    s.extra.append(items)


def flaps(s):
    data = s.b["flaps"]; rows = entries(s.b); stage = Bench(s, 14.3, .13, .1); at = times(s.b, s.when, s.start); texts = [shown(data, q).upper() for q in rows]; cols = max(map(len, texts)); n = len(rows); pitch = min(1.62, 6.1 / n); h = pitch * .82; w = min(h * .66, 8.2 / cols); h = min(h, w / .60); left = 6.3 - cols * w; name_w = min(4.6, left + 6.3 - .5); edge = -6.35; r = random.Random(s.seed); k = pace(s.b); total = pitch * n
    if stage.tall: pitch = min(3.6, 13.6 / n); h = pitch * .52; w = min(h * .66, 7.8 / cols); h = w / .60 if h > w / .60 else h; left = -cols * w / 2; name_w = min(6.0, 7.8); edge = -name_w / 2; total = pitch * n   # each name over its own cards
    board = slab(8.9 if stage.tall else 13.5, total + .5, .3, .12); stage.fixtures(0, total / 2 + .95, 5.2, (0 if stage.tall else 4.9, -total / 2 - .8)); per = .095 * k; runs = {}
    for i, text in enumerate(texts):
        for c, ch in enumerate(text.rjust(cols)):
            steps = r.randint(3, 6) if ch != " " else 1; runs[i, c] = (at[i] + .035 * c * k, [" ", *(r.choice(CARDS[:10] if ch.isdigit() else CARDS[11:37]) for _ in range(steps - 1)), ch])
        if at[i] >= s.start: s.sounds += [(at[i] + .06 * q, "flick", .5) for q in range(int(1.0 * k / .06))]; s.sounds.append((at[i] + 1.0 * k, "clack", .7))
    grid = math.ceil(len(CARDS) / COLS); fine = {q: [((CARDS.index(q) % COLS) / COLS, (CARDS.index(q) // COLS + half) / grid, 1 / COLS, .5 / grid) for half in (0, .5)] for q in CARDS}
    def items(t):
        made = [stage.prop("frame", board, 0, 0, .15)]
        for i in range(n):
            y = total / 2 - pitch * (i + .5); red = "cards-red" if rows[i].get("highlight") else "cards"; hn = name_w / s.k.aspect[texture(s.id, f"name{i}")]; f = min(1, (pitch * .32 if stage.tall else h * .92) / hn); up = pitch * .29 if stage.tall else 0; y -= pitch * .16 * stage.tall; made.append(Item(texture(s.id, f"name{i}"), x=0 if stage.tall else edge + name_w * f / 2, y=y + up + (h / 2 - pitch * .06 if stage.tall else 0), z=.33, w=name_w * f, h=hn * f, fibre=.6))
            for c in range(cols):
                begun, chain_ = runs[i, c]; x = left + w * (c + .5); u = (t - begun) / per; j = int(clamp(u / (len(chain_) - 1)) * (len(chain_) - 1)) if u > 0 else 0; new = chain_[min(j + 1, len(chain_) - 1)]; old = chain_[j]; f = u - j if u > 0 and j < len(chain_) - 1 else 0; last = j == len(chain_) - 1
                def half(q, side, **look): return Item(texture(s.id, red), w=w * .95, h=h / 2, uv=fine[q][side], fibre=.2, gloss=.16, **{"x": x, "y": y + (h / 4 if side == 0 else -h / 4), "z": .345, **look})
                made += [half(old if last or not f else new, 0), half(old, 1)]
                bounce = .22 * math.exp(-(u - j) * 1.1) * abs(math.sin((u - j) * 2.2)) if last and u > 0 and u - j < 5 else 0; a = math.pi * f * f if f else math.pi - bounce if bounce > .01 else None
                if a is not None:
                    if a < math.pi / 2: made.append(half(old, 0, y=y + math.cos(a) * h / 4, z=.36 + math.sin(a) * h / 4, rx=a))
                    else: b_ = math.pi - a; made.append(half(old if last else new, 1, y=y - math.cos(b_) * h / 4, z=.36 + math.sin(b_) * h / 4, rx=-b_))
        return made
    s.extra.append(items)


def pour(b, q): n = discs(b, q); return min(.06 * n, .5 + .026 * n) * pace(b)
def discs(b, q): return max(1, round(q["value"] / each(b))) if q["value"] else 0


def jar(s):
    rows = entries(s.b); stage = Bench(s, 15.3, .15, -.1); data = stage.data; at = times(s.b, s.when, s.start); n = len(rows); pitch = min(12.8 / n, 5.2); inner = pitch - 1.0 if n > 1 else 5.0; low, high = (-5.2, 5.2) if stage.tall else (-2.05, 2.7); counts = [discs(s.b, q) for q in rows]; most = max(counts) or 1
    size = min(.55 if stage.tall else .40, .90 * math.sqrt((high - low - .5) * inner / (4 * most))); disc = prism(circle(size * .97, 26), .16); side = slab(.24, high - low + .3, .62); foot = slab(inner + .62, .26, .62); r = random.Random(s.seed); stage.fixtures(0, high + 1.05, 5.4 + 1.6 * stage.tall, (0, low - 3.6) if stage.tall else (5.0, -4.15)); ty = low - 1.2
    if each(s.b) != 1: stage.slip("key", -4.6 if data.get("source") and not stage.tall else 0, low - 2.1 - .5 * stage.tall, 3.9 + stage.tall, tilt=.006)
    floor_z = slab(inner + .3, high - low, .05)
    for i, (q, t0, c) in enumerate(zip(rows, at, counts)):
        x = (i - (n - 1) / 2) * pitch; secs = pour(s.b, q); g = 26 * pull(s.b); fresh = t0 >= s.start; w = min(pitch - .5, 3.1); drop = [{"x": x + r.uniform(-.5, .5) * (inner - 2.4 * size), "y": high + 2.6 + r.uniform(0, .3), "w": 2 * size, "h": 2 * size, "round": True, "vy": -7 * math.sqrt(pull(s.b)), "vx": r.uniform(-1.5, 1.5), "grip": .35, "bounce": .22, "weight": 1.0, "wait": .001 + secs * k / max(c, 1)} for k in range(c)]
        track = physics.run(t0, secs + 1.6 / math.sqrt(pull(s.b)) + .8, drop, low, g, lively=s.set["bounce"], walls=(x - inner / 2, low - 9, x + inner / 2, high + 90)) if c else None
        land = sorted(next((h[0] for h in track.hits if k in h[2]), t0 + secs) for k in range(c)) if c else []
        done = max(land, default=t0) + .12
        if fresh: s.sounds += [(h, "tap", .30) for h in land[::max(1, c // 26)]]
        tag_h = stage.slip(f"tag{i}", x, ty, w, None if n == 1 else (t0 - .1 if fresh else None), done if fresh else s.start - 8.9); stage.slip(f"worth{i}", x, ty, w, done if fresh else None)
        if fresh: s.extra[-1] = still(s.extra[-1], done)
        def items(t, i=i, x=x, track=track, c=c, t0=t0, land=land, q=q, fresh=fresh, secs=secs, done=done, w=w, tag_h=tag_h):
            made = [stage.prop("rim", floor_z, x, (low + high) / 2, .03), stage.prop("frame", foot, x, low - .13, .31), *(stage.prop("frame", side, x + e * (inner / 2 + .12), (low + high) / 2, .31) for e in (-1, 1))]
            for k in range(c):
                begun = t0 + .001 + secs * k / c
                if fresh and t < begun: break
                px, py, a = track(k, t if fresh else 1e9); made.append(stage.prop(f"disc{i}", disc, px, py, .16, rz=a, fibre=.5))
            if fresh and t0 <= t < done: made += stage.write(stage.amount(q["value"] * sum(v <= t for v in land) / max(c, 1)), x, ty - tag_h * .17, tag_h * .36, most=w * .8)
            return made
        s.extra.append(items)


def still(show, at):
    """Already lying there when it comes into view: it takes the place of one just like it."""
    return lambda t: show(t + 9) if t >= at else []


def strokes(s):
    data = s.b["strokes"]; stage = Bench(s, 14.8, .12, 0); at, = times(s.b, s.when, s.start); (long, _), = lasts(s.b); one = each(s.b); total = data["total"]; n = math.ceil(total / one); bad = math.ceil(data["hit"] / one) if "hit" in data else 0; groups = math.ceil(n / 5); across, down = (7.6, 8.6) if stage.tall else (11.6, 4.1); cols = max(range(1, 11), key=lambda c: (min(across / c, 2.3, 1.35 * down / math.ceil(groups / c)), c))
    lines = math.ceil(groups / cols); gw = min(across / cols, 2.3); gh = min(gw * .95, down / lines); gw = min(gw, gh * 1.35); W = 9.2 if stage.tall else 13.4; H = W / s.k.aspect[texture(s.id, "pad")]; r = random.Random(s.seed)
    s.extra.append(lambda t: [Item(texture(s.id, "pad"), w=W, h=H, z=.10, fibre=.8, grid=(40, 24), curl=((W * .43, -H * .42, .7, -.7, .55, .4),))])
    speed = lambda k: at + (long - .2) * (k / n) ** .8 if at >= s.start else s.start - 9; left = -W / 2 + .75; top = H / 2 - 1.55
    marks = []
    for k in range(n):
        g, c = divmod(k, 5); x = left + gw * (g % cols + .5); y = top - gh * (g // cols + .5); red = int(k < bad); t0 = speed(k); h = gh * .74; lean = r.uniform(-.05, .05)
        if c < 4: marks.append((t0, f"stroke{(k * 3 + g) % 4}{red}", x + (c - 1.5) * gw * .17, y + r.uniform(-.03, .03) * gh, h * 110 / 420, h, lean, (0, -1)))
        else: marks.append((t0, f"across{red}", x, y, gw * .88, gw * .88 * 420 / 760, lean, (1, 0)))
        if t0 >= s.start and (n <= 30 or k % 3 == 0): s.sounds.append((t0, "marker", .55))
    end = at + long; x, y = W / 2 - 1.9, -H / 2 + .62; hh = stage.slip("sum", x, y, 3.3, z=.16, tilt=.01)
    if bad and data.get("hit_label"): stage.slip("marked", x - 4.2 + .5 * stage.tall, y - .02, 4.2, end if at >= s.start else None, z=.17, tilt=.01)
    if one != 1: stage.slip("key", -W / 2 + 2.6 - .3 * stage.tall, -H / 2 + .5 - 1.4 * stage.tall, 3.9, z=.16, tilt=.006)
    long_each = min(.2, long / max(n, 1) * 1.6)
    def items(t):
        made = [Item(texture(s.id, q), x=a, y=b, z=.118, w=w, h=h, rz=rz, ink=True, shadow=False, fibre=0, wipe=ease((t - t0) / long_each), wipe_dir=way) for t0, q, a, b, w, h, rz, way in marks if t >= t0]
        done = sum(t >= m[0] for m in marks); v = total if done == n else done * one; return made + stage.write(data["display"] if data.get("display") and done == n and all(c in GLYPHS for c in data["display"]) else stage.amount(v), x, y, hh * .50, z=.17, most=2.8)
    s.extra.append(items)


def rods(b): d = b["abacus"]; return max(len(str(round(max(d.get("start", 0), *(q["value"] for q in d["steps"])) / d.get("each", 1)))), 2)


def abacus(s):
    stage = Bench(s, 14.6, .24, .1); data = stage.data; rows = entries(s.b); at = times(s.b, s.when, s.start); long = lasts(s.b); one = data.get("each", 1); values = [data.get("start", 0), *(q["value"] for q in rows)]; whole = [round(v / one) for v in values]; n = rods(s.b); pitch = min(1.7, 9.4 / n) if stage.tall else min(1.0, 5.0 / n); rad = pitch * .43; bw = min(.56 if stage.tall else .44, rad * 1.1)
    bead = lathe([(.08, -bw / 2), (rad * .72, -bw * .42), (rad, -bw * .12), (rad, bw * .12), (rad * .72, bw * .42), (.08, bw / 2)], 22); lay = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float); L, R = -3.85, 4.0; y0 = -pitch * (n - 1) / 2 + .35; tall = pitch * n; zed = rad + .16
    rod = tube([(L - .2, 0, 0), (R + .2, 0, 0)], .05, 8); post = slab(.42, tall + .7, zed + .32); beam = slab(R - L + 1.25, .36, zed + .2); stage.fixtures(0, y0 + tall - pitch / 2 + 1.15, 5.2 + 1.4 * stage.tall, (0, y0 - pitch / 2 - 3.6) if stage.tall else (5.0, -4.0)); by = y0 - pitch / 2 - 1.12
    for k in range(n): stage.slip(f"place{k}", L - 1.72, y0 + k * pitch, min(2.0, pitch * 2.6), tilt=.01)
    hh = stage.slip("sum", 0, by, 3.8, tilt=.008); now = between(at, values[1:], long, s.start, values[0])
    for i, q in enumerate(rows):
        if q.get("label"): stage.slip(f"step{i}", *((0, by - 1.3, 4.6) if stage.tall else (4.6, by, 3.0)), at[i] if at[i] >= s.start else None, next((a for a in at[i + 1:] if a >= s.start), None))
        if at[i] >= s.start: s.sounds += [(at[i] + .1 * k + .38, "clack", .7) for k in range(n) if whole[i] // 10 ** k % 10 != whole[i + 1] // 10 ** k % 10]
    def items(t):
        made = [stage.prop("frame", post, x, y0 + tall / 2 - pitch / 2, zed / 2 + .1) for x in (L - .4, R + .4)] + [stage.prop("frame", beam, (L + R) / 2, y0 + d, zed / 2 + .05) for d in (-pitch / 2 - .3, tall - pitch / 2 + .3)]
        i = max([j for j, a in enumerate(at) if t >= a], default=None); final = i is not None and (at[i] < s.start or t >= at[i] + long[i][0])
        for k in range(n):
            u, v = (whole[0],) * 2 if i is None else (whole[i + 1],) * 2 if at[i] < s.start else (whole[i], whole[i + 1]); a, z = u // 10 ** k % 10, v // 10 ** k % 10
            made.append(Item("metal", mesh=rod, x=0, y=y0 + k * pitch, z=zed, fibre=0, gloss=.5))
            for c in range(10):
                was, will = c < a, c < z; e = float(was)
                if was != will:   # they are pushed one after another and stop against the ones already there
                    order = (c - a) if will else (a - 1 - c); f = clamp((t - at[i] - .1 * k - .045 * order) / .34); e = f * f if f < 1 else 1.0; f2 = t - at[i] - .1 * k - .045 * order - .34; e -= .035 * abs(math.sin(f2 * 16)) * math.exp(-f2 * 9) if f2 > 0 else 0; e = e if will else 1 - e
                x = (L + bw * (9.5 - c)) * (1 - e) + (R - bw * (c + .5)) * e; m = np.eye(4); m[:3, :3] = lay; m[:3, 3] = x, y0 + k * pitch, zed; made.append(stage.prop(f"bead{k}", bead, basis=m, gloss=.25, fibre=.35))
        text = rows[i].get("display") if final and rows[i].get("display") and all(c in GLYPHS for c in rows[i]["display"]) else stage.amount(values[i + 1] if final else now(t)); return made + stage.write(text, 0, by, hh * .52, most=3.3)
    s.extra.append(items)


def tank(s):
    stage = Bench(s, 14.6, .15, .05); data = stage.data; rows = entries(s.b); at = times(s.b, s.when, s.start); long = lasts(s.b); goal = data["goal"]; vals = [q["value"] for q in rows]; top = max(goal, *vals) * 1.10; x0, W, low, H = (0, 7.4, -2.6, 8.6) if stage.tall else (-3.3, 5.6, -3.45, 6.7)
    sum_at, part_at, step_at, title_at, source_at, goal_at = ((0, -4.3, 6.2), (-2.0, -6.05, 3.7), (2.0, -6.05, 3.7), (0, 7.3, 6.6), (0, -7.3, 4.2), None) if stage.tall else ((4.3, -.35, 4.6), (4.3, -1.75, 3.2), (4.3, -2.85, 3.2), (3.55, 3.1, 5.4), (4.25, -3.9, 3.6), None)
    past = [v for v, t in zip(vals, at) if t < s.start]; first = past[-1] if past else data.get("start", 0) if number(data.get("start", 0)) else 0; fresh = [(t, v / top, 1.0) for t, v in zip(at, vals) if t >= s.start]; level, _, clock, path = driven(s.start, first / top, fresh, 26, 4.6, (0, 1.0), .1)
    side = slab(.34, H + .3, .8); foot = slab(W + 1.02, .36, .8); back = slab(W + .3, H, .05); y = low + goal / top * H; rx = 3.55; line = tube([(x0 - W / 2 - .1, y, .74), (x0 + W / 2 + 1.0, y, .74)], .032); crossed = [clock[i + 1] for i in np.flatnonzero((path[:-1] < goal / top) & (path[1:] >= goal / top))][:1]
    if data.get("label"): stage.slip("title", *title_at, tilt=.008)
    if data.get("source"): stage.slip("source", *source_at, tilt=.008)
    s.pin(x0 + W / 2 + .75, y, s.start - 9, z=.62); s.pin(x0 - W / 2 - .17, y, s.start - 9, z=.72); stage.slip("goal", *((W / 2 - 1.5, y - .85, 2.5) if stage.tall else (x0 + W / 2 + 1.75, min(max(y, -2.4), 2.0), 1.9)), z=.82 if stage.tall else .12, tilt=.01); hh = stage.slip("sum", *sum_at, tilt=.01); hp = stage.slip("part", *part_at, tilt=.01)
    now = between(at, vals, long, s.start, first)
    for i, q in enumerate(rows):
        if q.get("label"): stage.slip(f"step{i}", *step_at, at[i] if at[i] >= s.start else None, next((a for a in at[i + 1:] if a >= s.start), None))
        if at[i] >= s.start: s.sounds += [(at[i], "whoosh", .6), (at[i] + .5, "slide", .35)]
    for t in crossed: s.sounds.append((t, "stamp", .8)); s.jolts.append((t, .6))
    speed = lambda t: (level(t + .02) - level(t - .02)) / .04
    def items(t):
        made = [stage.prop("rim", back, x0, low + H / 2, .03), stage.prop("frame", foot, x0, low - .18, .4), *(stage.prop("frame", side, x0 + e * (W / 2 + .17), low + H / 2, .4) for e in (-1, 1)), Item("thread", mesh=line, fibre=0, gloss=.05)]
        v = level(t); stir = min(abs(speed(t)) * 1.4, .5)
        for i in range(3):
            h = v * H - .16 * i + .05 * (1 + 3 * stir) * math.sin(t * (1.3 + .3 * i) + 2 * i) * min(v * 8, 1)
            if h > .06: q = min(h / 6.7, 1); made.append(Item(texture(s.id, f"water{i}"), x=x0, y=low + h / 2, z=.16 + .14 * i, w=W, h=h, uv=(.25 + .22 * math.sin(t * (.42 + .1 * i) + i * 2.1), 0, .5, q), fibre=.5, grid=(24, 8), wave=(.02 + .04 * stir, 1.2, .7, t * 2 + i)))
        i = max([j for j, a in enumerate(at) if t >= a], default=None); final = i is not None and (at[i] < s.start or t >= at[i] + long[i][0]); n = vals[i] if final else now(t); text = rows[i]["display"] if final and rows[i].get("display") and all(c in GLYPHS for c in rows[i]["display"]) else stage.amount(n)
        return made + stage.write(text, *sum_at[:2], hh * .50, most=sum_at[2] * .87) + stage.write(f"{round(100 * n / goal):,}%", *part_at[:2], hp * .50, red=n >= goal, most=2.6)
    s.extra.append(items)


THICK, DEEP = .46, 1.7


def chain(b):
    """The blocks and their fall. Heights follow the figures as far as the smaller can still knock over the larger."""
    rows = b["dominoes"]["items"]; data = b["dominoes"]; key = (tuple((q.get("value"), bool(q.get("holds"))) for q in rows), pull(b), (b.get("set") or settings.USUAL)["bounce"]); return _chain(*key)


@functools.lru_cache(64)
def _chain(rows, g, lively):
    n = len(rows); top = max([v for v, _ in rows if v] or [1]); stop = next((i for i, (_, holds) in enumerate(rows) if holds), n)
    for spread in (1.0, .8, .6, .45, .3, .15, 0):
        size = [3.1 * (1 - .60 * spread * (1 - (v / top) ** .5)) if v is not None else 2.5 for v, _ in rows]; gap = [max(.60 * min(a, b), 1.2) for a, b in zip(size, size[1:])]; k = min(1, (12.2 - 2.2) / (sum(gap) + THICK * (n - 1))) if n > 1 else 1; size = [h * min(1, k ** .5) for h in size]; x = [0.0]
        for d in gap: x.append(x[-1] + (d + THICK) * k)
        x = [q - x[-1] / 2 - .5 for q in x]; bodies = [{"x": q, "y": h / 2, "w": THICK, "h": h, "held": holds, "grip": .5, "bounce": .04, "weight": 1.0} for q, h, (_, holds) in zip(x, size, rows)]; bodies[0] |= {"spin": -2.4 * math.sqrt(g)} if not rows[0][1] else {}
        track = physics.run(0.0, 1.6 + (.42 * n + 1.2) / math.sqrt(g), bodies, 0.0, 26 * g, lively=lively); fell = [abs(a) > .5 for a in track.rows[-1][:, 2]]
        if all(fell[:stop]): break
    return track, size, max(track.still, .5), x, stop


def dominoes(s):
    stage = Bench(s, 13.0, .56, .35, .8); rows = entries(s.b); at = times(s.b, s.when, s.start); go = pushed(s.b, s.when, s.start); track, size, long, xs, stop = chain(s.b); n = len(rows); y = .75; meshes = [slab(THICK, DEEP, h, .07) for h in size]; near = min(b - a for a, b in zip(xs, xs[1:])); two = near < 2.1; w = min(2.5, (2 if two else 1) * near - .14); stage.fixtures(0, 3.85, 5.0, (4.7, -3.45)); struck = {}
    for h in track.hits:
        for k in h[2]:
            if h[1] > .4: struck.setdefault(k, h[0])
    s.sounds += [(go, "whoosh", .4)] + [(go + h, "clack", .8) for h in sorted(set(round(v, 2) for v in struck.values() if v > .03))] + [(go + long * .8, "thud", .6)]; s.jolts.append((go + long * .75, .5))
    fall = .35
    for i, (x, t) in enumerate(zip(xs, at)):
        stage.slip(f"tag{i}", x, -1.35 - (1.05 * w / 2.2 * (i % 2) if two else 0), w, t + .1 if t >= s.start else None)
        if t >= s.start: s.sounds.append((t + fall, "thud", .5))
    def items(t):
        made = []
        for i, (x, a) in enumerate(zip(xs, at)):
            if t < a: continue
            px, pz, ang = track(i, max(t - go, 0)); up = 5 * (1 - clamp((t - a) / fall) ** 2) if a >= s.start else 0; made.append(stage.prop(f"block{i}", meshes[i], px, y, .02 + pz + up, ry=-ang))
        return made
    s.extra.append(items)


def receipt(s):
    stage = Bench(s, 14.8, .13, 0); data = stage.data; rows = entries(s.b); at = times(s.b, s.when, s.start); n = len(rows); x = 0 if stage.tall else -2.7; W = 7.0 if stage.tall else 5.4; k = W / 900; whole = W / s.k.aspect[texture(s.id, "roll")]; slot = 0; k2 = min(1, (10.4 if stage.tall else 6.9) / whole); W *= k2; k *= k2; whole *= k2; r = pace(s.b); slot = max(-whole / 2 - .1, -3.1);
    end = max(at[-1], s.start) + .55 * r if at[-1] >= s.start else s.start - 9; stops = [(s.start - 9, HEAD * k + .15), *((t, (HEAD + LINE * (i + 1)) * k + .12) for i, t in enumerate(at)), (end, whole)]
    def length(t):
        v = stops[0][1]
        for a, q in stops[1:]:
            if t >= a: u = clamp((t - a) / (.34 if q < whole else .55)); u = (math.floor(u * 6) + ease((u * 6) % 1)) / 6 if u < 1 else 1; v = v + (q - v) * u
        return v
    body = slab(W + 1.5, 1.5, .95, .16); lip = slab(W + .7, .24, .25, .04); knob = lathe([(.001, .34), (.15, .30), (.2, .15), (.2, 0)][::-1], 20); torn = end + .75 if end > s.start else s.start - 9; sx, sy = (0, slot - 2.9) if stage.tall else (3.75, .1)
    hh = stage.slip("sum", sx, sy, 5.2 + stage.tall, tilt=.01); stage.slip("so-far", *((0, sy - 1.35) if stage.tall else (sx - 1.3, 1.25)), 2.2 + .8 * stage.tall, tilt=.02); tot = [0, *np.cumsum([q["value"] for q in rows]).tolist()]; places = max(len(repr(float(q["value"])).split(".")[1].rstrip("0")) for q in rows)
    for t in at:
        if t >= s.start: s.sounds += [(t + .05 * c, "flick", .5) for c in range(6)]
    if end > s.start: s.sounds += [(end + .06 * c, "flick", .5) for c in range(8)] + [(torn, "rip", .8), (torn, "tap", .5)]; s.jolts.append((torn, .4))
    def items(t):
        h = length(t); off = out((t - torn) / .5) if t >= torn else 0; made = [Item(texture(s.id, "roll"), x=x + .12 * off, y=slot + h / 2 + .30 * off, z=.24 + .1 * off, rz=-.018 * off, w=W, h=h, uv=(0, 0, 1, min(h / whole, 1)), fibre=.35, grid=(6, 60), curl=((0, h / 2 - .55, 0, 1, .55, .75),), wave=(.012, .8, .9, t))]
        made += [stage.prop("dark", body, x, slot - .62, .5), stage.prop("pin", lip, x, slot + .06, .62, gloss=.4), stage.prop("pin", knob, x + W / 2 + .4, slot - .6, .97, gloss=.5)]
        v, was = tot[0], 0
        for i, a in enumerate(at):
            if t >= a: was, v = v, tot[i + 1]; v = was + (v - was) * ease((t - a) / .4) if a >= s.start else v
        text = data["display"] if t >= end and data.get("display") and all(c in GLYPHS for c in data["display"]) else ("−" if v < -1e-9 else "") + stage.amount(v, places); return made + stage.write(text, sx, sy, hh * .52, red=v < 0, most=4.6)
    s.extra.append(items)


def people(s):
    data = s.b["people"]; stage = Bench(s, 14.6, .42, .25, .4); (at,), ((long, _),) = times(s.b, s.when, s.start), lasts(s.b); hit, total = crowd(data); how = data.get("result", "fall"); cols = min(10, math.ceil(math.sqrt(total * (.8 if stage.tall else 1.9)))); lines = math.ceil(total / cols); pitch = min(2.9, 10.0 / lines) if stage.tall else min(2.5, 6.0 / lines); wide = min((8.6 if stage.tall else 9.3) / cols, pitch * .95); h = min(pitch * .93, wide * 1.85); w = h * 300 / 620; r = random.Random(s.seed); order = list(range(total)); r.shuffle(order); hits = {k: i for i, k in enumerate(order[:hit])}; live = at >= s.start; k = pace(s.b); lean = .82; g = pull(s.b)
    foot0 = 5.0 if stage.tall else 2.6; under = foot0 - lines * pitch; mx = 0 if stage.tall else -1.7; rx, ry0, rw = (-1.9, under - 1.1, 3.4) if stage.tall else (5.35, .8, 2.9)
    stage.fixtures(mx, foot0 + 1.25 + .4 * stage.tall, 5.0 + 1.4 * stage.tall, (0, under - 3.6) if stage.tall else (4.7, -3.7)); hs = stage.slip("sum", rx, ry0, rw, tilt=.01); stage.slip("of", *((1.9, ry0, 3.4) if stage.tall else (rx, -.35, 2.9)), tilt=.01)
    if crowd(data)[1] != data["total"]: stage.slip("key", *((0, under - 2.5, 4.6) if stage.tall else (-1.7, -3.9, 3.9)), tilt=.006)
    when = {q: at + (long - 1.0) * i / max(hit - 1, 1) if live else s.start - 9 for q, i in hits.items()}; land = .30 + .42 / math.sqrt(g)
    if live: s.sounds += [(t + land, "tap", .5) for t in list(when.values())[::max(1, hit // 20)]] if how == "fall" else [(t, "flick", .5) for t in list(when.values())[::max(1, hit // 20)]]
    def items(t):
        made = []; done = 0
        for q in range(total):
            c, l = q % cols, q // cols; in_row = min(cols, total - l * cols); x = mx + (c - (in_row - 1) / 2) * wide + .06 * math.sin(q * 5.1); foot = foot0 - (l + 1) * pitch + (pitch - h * .75) / 2; t0 = when.get(q); a = lean + .02 * math.sin(t * 1.1 + q); ry = 0; tex = f"person{(q * 5 + l) % 6}"; gone = 0
            if t0 is not None and t >= t0:
                u = clamp((t - t0) / .30); ry = math.pi * ease(u); done += t >= t0 + (land if how == "fall" else .2)
                if ry > math.pi / 2: tex = tex.replace("person", "marked"); ry -= math.pi
                f = t - t0 - .30
                if how == "fall" and f > 0:
                    v = (f / (land - .30)) ** 2; a = lean * (1 - v) if v < 1 else .16 * s.set["bounce"] * abs(math.sin((f - land + .30) * 13)) * math.exp(-(f - land + .30) * 8)
                if how == "leave" and f > 0: gone = 12 * ease(f / 1.1)
            if gone > 11.5: continue
            m = np.eye(4); from_ = turn_up(a, ry); m[:3, :3] = from_; m[:3, 3] = x - gone, foot + math.cos(a) * h / 2, .03 + math.sin(a) * h / 2; made.append(Item(texture(s.id, tex), basis=m, w=w, h=h, fibre=.4, grid=(2, 2)))
        full = data.get("hit", data["total"]); n = full if done >= hit else round(full * done / max(hit, 1)); return made + stage.write(stage.amount(n), rx, ry0, hs * .55, red=True, most=rw * .83)
    s.extra.append(items)


def turn_up(a, ry):
    """Stood up on its feet by a, and turned about its own height by ry."""
    ca, sa, cy, sy = math.cos(a), math.sin(a), math.cos(ry), math.sin(ry); return np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
