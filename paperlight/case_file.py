"""The work of finding out: a shell opened to show the shell inside it, two halves that turn out to fit, a transaction roll under the glass, a pinboard, messages, and the days torn off a calendar."""
import functools
import math
import random

import numpy as np

import fit
import stock
from acts import clamp, ease, out
from case_kit import KINDS, TALL, Desk, after, block, common, disc, drop, face, faces, hash_of, held, landing, model, pick, pop, spaced, swing, upright
from case_money import kind_of, label, name_of, worth
from case_scheme import TINTS
from lens import Item, lathe, tube, turn
from tally import prism, slab, texture

READ = 1.8


# --- the nest: a company inside a company inside a company

def nest_times(b, said, start):
    d = b["nest"]; rows = d["layers"]; at = spaced(rows, said, start, 1.55, .3); at[0] = min(at[0], start + .3) if not rows[0].get("cue") else at[0]; end = after(b, "cue", said, start, at[-1] + 1.5) if not d.get("inside") else max(said(d["inside"]) if d["inside"].get("cue") else at[-1] + 1.6, at[-1] + 1.5); return at, end


def nest_hold(b, said, start): return nest_times(b, said, start)[1] + 1.2 + READ


def nest_sheets(b):
    d = b["nest"]; jobs = common(b); base = hash_of(b["id"])
    for i, q in enumerate(d["layers"]): jobs[texture(b["id"], f"box{i}")] = ("case-box", {"tint": TINTS[(i + base) % 6], "text": name_of(q)}); jobs[texture(b["id"], f"side{i}")] = ("case-plain", {"tint": TINTS[(i + base) % 6]}); jobs[texture(b["id"], f"name{i}")] = ("caption", {"text": name_of(q)})
    if d.get("inside"): jobs |= faces(b, [kind_of({"kind": d["inside"].get("kind") or "person"})]) | label(b, "inside", d["inside"])
    return jobs


def box(a, seed):
    """A box front with its name on a pasted label."""
    w, h = 900, 660; c = stock.paper(w, h, a["tint"], seed, .6); y, x = np.mgrid[:h, :w]; edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); c = c * (1 - .30 * np.exp(-((edge - 22) / 5.0) ** 2))[..., None]; rows = stock.stacked(a["text"]); f = min((stock.fit(q, "LibreCaslonText-Bold", w * .70, 108) for q in rows), key=lambda f: f.size); hh = int(len(rows) * f.size * 1.3 + 70); ww = int(max(f.getlength(q) for q in rows) + 110); tagm = stock.mark(stock.paper(ww, hh, "bone", seed + 1, .5), stock.letters(ww, hh, lambda d: [d.text((ww / 2, 35 + f.size * 1.3 * (i + .5)), q, fill=255, font=f, anchor="mm") for i, q in enumerate(rows)]), stock.INK, .95, seed)
    t = stock.tear(tagm, seed, "tblr", .8).astype("f4") / 255; x0, y0 = (w - ww) // 2, (h - hh) // 2; al = t[..., 3:]; c[y0:y0 + hh, x0:x0 + ww] = c[y0:y0 + hh, x0:x0 + ww] * (1 - al) + t[..., :3] * al; return stock.pack(c, np.ones((h, w), "f4"))


def nest(s):
    b, d = s.b, s.b["nest"]; rows = d["layers"]; n = len(rows); at, end = nest_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, back=6.6); side = 1 if hash_of(s.id) % 2 else -1; k = min(.80, .30 ** (1 / max(n, 2))) if n > 2 else .74; size = [(4.6 * k ** i, 3.4 * k ** i, 3.1 * k ** i) for i in range(n)]; cx, cy = (0, 1.2); small = .30; gap = min(2.6, (6.4 if tall else 12.0) / n); y1 = -3.0
    opens = [*at[1:], end]; opens = [o - .75 for o in opens]   # the lid is off just as the next name is said
    if not d.get("inside"): opens[-1] = 1e9
    rest = [((i - (n - 1) / 2) * gap, y1, 0) for i in range(n)]
    def shell(i, t):
        w, h, dp = size[i]; u = t - opens[i]; rattle = .035 * math.sin(t * 38) * ease((u + .55) / .4) if -.55 < u < 0 else 0
        if u <= 0:
            x, y, z, a, kk = cx, cy, 0, rattle, 1
            if i == 0: z = drop(t - s.start - .05, 4.0)
        else: up = ease(u / .5); go = ease((u - .38) / .85); x, y, z0 = rest[i]; x, y = cx + (x - cx) * go, cy + (y - cy) * go; kk = 1 + (small * 4.6 * .74 / w - 1) * go; z = (size[i][1] + .5) * up * (1 - go) + 1.1 * math.sin(math.pi * go) * (go > 0); a = side * .35 * math.sin(math.pi * min(u / 1.2, 1))
        m = held(np.eye(4), x, y, z, rz=a); m[:3, :3] *= kk; return m, w, h, dp
    def items(t):
        made = []
        for i in range(n):
            if i and t < opens[i - 1] - .05: continue   # what is inside is not there to be seen until the lid moves
            m, w, h, dp = shell(i, t); wall = .05; made += [Item(texture(s.id, f"box{i}"), mesh=face(w, h, wall), basis=held(held(m, 0, -dp / 2, .02), rx=math.pi / 2), fibre=.5), Item(texture(s.id, f"side{i}"), mesh=face(w, h, wall), basis=held(held(m, 0, dp / 2, .02), rx=math.pi / 2), fibre=.5), *(Item(texture(s.id, f"side{i}"), mesh=block(wall, dp, h), basis=held(m, e * w / 2, 0, h / 2 + .02), fibre=.5) for e in (-1, 1)), Item(texture(s.id, f"side{i}"), mesh=block(w + .14, dp + .14, .12), basis=held(m, 0, 0, h + .06), fibre=.5)]
        if d.get("inside") and t >= opens[-1]:
            q = d["inside"]; kind = q.get("kind") if q.get("kind") in KINDS else "person"; u = t - opens[-1] - .35; g = max(pop(u, .5), .05); m = held(np.eye(4), cx, cy, 0, rz=.10 * math.sin(t * 1.1)); m[:3, :3] *= g * 1.45; made += model(s.id, 0, kind, m, t)
        return made
    s.extra.append(items); w0, h0, d0 = size[0]; desk.boom(s.start + .05 + landing(4.0), .8); wide = min(gap * .94, 3.0)
    for i, o in enumerate(opens):
        if o < 1e8: s.sounds += [(o - .5, "flick", .5), (o + .05, "whoosh", .6), (o + 1.2, "thud", .5)]; desk.tag(f"name{i}", rest[i][0], y1 - 1.15 - (.95 * (i % 2) if gap < 2.3 else 0), wide if gap >= 2.3 else min(gap * 1.75, 3), max(o + 1.25, (end if d.get("inside") else at[-1]) + .9 + .16 * i), high=.85)
    low = y1 - 1.7 - (.95 if gap < 2.3 else 0); lid = 0
    if d.get("inside"):
        kind = d["inside"].get("kind") if d["inside"].get("kind") in KINDS else "person"; hh = TALL[kind] * 1.45; desk.burst(end - .25, cx, cy + .9, 1.5, 5.2, .6, flat=False); desk.boom(end - .3, .8, "clack", .9); desk.bits(end - .3, cx, cy, 1.0, 26, 4.2, 7, .27)
        if texture(s.id, "inside") in s.k.aspect: desk.tag("inside", cx, cy - 1.75, 4.4, end + .2, high=1.35)
    if d.get("label"): desk.tag("title", 0, low - .5, 5.0, high=1.0)
    whole = lambda i: (cx - size[i][0] / 2, cy - size[i][2] / 2, 0, cx + size[i][0] / 2, cy + size[i][2] / 2, size[i][1] + .1); desk.look(s.start, [whole(0)], .78, -.20 * side, 1.4, 8.5)
    for i in range(1, n): desk.look(at[i] + .25, [whole(i), (rest[i - 1][0], y1 - .6, 0)] if i < 3 else [whole(max(i - 1, 0))], .76, .14 * side * (-1) ** i, 1.0, 7.0)
    row = [(rest[0][0] - .8, y1 - .5, 0, rest[-1][0] + .8, y1 + .5, 1.0), *(f"name{i}" for i in range(n))]
    if d.get("inside"): desk.look(max(end + .1, s.shots[-1][0] + .4), [(cx - 1.4, cy - .7, 0, cx + 1.4, cy, hh), "inside"], .84, -.08 * side, 1.4, 7.0)
    desk.look(max(s.end + .1, s.shots[-1][0] + .6), [(cx - 1.4, cy - .7, 0, cx + 1.4, cy, hh) if d.get("inside") else whole(n - 1), *row, "inside", "title"], .70, .10 * side, .8)


# --- the match: two halves that turn out to be one sheet

def match_times(b, said, start): d = b["match"]; at = spaced(d["pairs"], said, start, 1.25, .8); return at, after(b, "cue", said, start, at[-1] + 1.3)
def match_hold(b, said, start): return match_times(b, said, start)[1] + .9 + READ


def match_sheets(b):
    d = b["match"]; jobs = common(b); seed = hash_of(b["id"]) % 9973
    for tall in (0, 1):
      for e in ("l", "r"): jobs[texture(b["id"], f"half{tall}-{e}")] = ("case-half", {"side": e, "tall": tall, "pairs": [[q.get("label") or "", q["left"], q["right"]] for q in d["pairs"]], "names": [d.get("left") or "", d.get("right") or ""], "cut": seed})
    for i in range(len(d["pairs"])): jobs[texture(b["id"], f"ring{i}")] = ("ring", {})
    if d.get("verdict"): jobs[texture(b["id"], "verdict")] = ("stamp", {"text": d["verdict"]})
    return jobs


def sheet_of(n, tall): return (1000 if tall else 1500), 190 + 50 + n * ((210 if n < 4 else 180) + 70 * tall)


def half(a, seed):
    """One side of a record that was ripped down the middle. Both sides are ripped along the same line, so they fit."""
    n = len(a["pairs"]); w, h = sheet_of(n, a["tall"]); seed = a["cut"]; c = stock.paper(w, h, "cream", seed, 1.0); top = 190; step = (h - top - 50) / n
    def words(d):
        for x, q in ((w * .25, a["names"][0]), (w * .75, a["names"][1])): d.text((x, 92), q, fill=255, font=stock.fit(q, "LibreCaslonText-Bold", w * .42, 70), anchor="mm")
        d.line((60, 150, w - 60, 150), fill=230, width=6)
        for i, (what, l, r) in enumerate(a["pairs"]):
            y = top + step * (i + .5)
            for x, q in ((w * .25, l), (w * .75, r)): d.text((x, y + 26), q, fill=250, font=stock.fit(q, "SpecialElite", w * .37, 82), anchor="mm"); what and d.text((x, y - step * .35), what, fill=215, font=stock.fit(what, "LibreCaslonText-Regular", w * .36, 42), anchor="mm")
            if i: d.line((60, y - step / 2, w - 60, y - step / 2), fill=110, width=3)
    c = stock.mark(c, stock.letters(w, h, words), stock.INK, .94, seed); y, x = np.mgrid[:h, :w].astype("f4"); line = w * .5 + 60 * stock.noise(h, 4, 210, seed + 3, 5)[:, 1:2]; s = -1 if a["side"] == "l" else 1; q = (x - line) * s + 2 * stock.noise(h, w, 9, seed, 2); k = np.clip((q - 9 - 4 * stock.noise(h, w, 30, seed + 5, 3)) / 2, 0, 1)[..., None]; edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) - 6 + 3 * stock.noise(h, w, 26, seed + 8, 3)
    return stock.pack(np.array([.95, .92, .87]) * (1 - k) + c * k, np.clip(np.minimum(q, edge), 0, 1))


def match(s):
    b, d = s.b, s.b["match"]; rows = d["pairs"]; n = len(rows); at, fits = match_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); sw, sh = sheet_of(n, tall); W = 11.0 if not tall else 7.6; H = W * sh / sw; top, step = 190, (sh - 240) / n; k = W / sw; ys = [H / 2 - (top + step * (i + .5) + 26) * k for i in range(n)]; gap = 1.9 if not tall else .75; q = hash_of(s.id) % 2 * 2 - 1
    def place(e, t):
        """Where a half lies: apart and askew, nudged a little nearer by every likeness, then home in one move."""
        near = sum(ease((t - a - .35) / .5) for a in at) / n * .45; go = ease((t - fits + .30) / .34) if t < fits + .04 else 1; f = (1 - near) * (1 - go); hop = .5 * math.sin(math.pi * go) if go < 1 else .05 * math.exp(-7 * (t - fits)) * abs(math.sin((t - fits) * 20)); came = ease((t - s.start + .1) / .7); x, y = e * gap * f, e * q * .5 * f; return x + e * 13 * (1 - came), y, e * q * .07 * f, .14 + hop + .9 * (1 - came)
    def spot(e, i, t): x, y, a, z = place(e, t); px, py = e * W / 4, ys[i]; return x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z, a
    def items(t):
        made = [Item(texture(s.id, f"half{int(tall)}-{'l' if e < 0 else 'r'}"), w=W, h=H, x=x, y=y, z=z + .004 * (e > 0), rz=a, fibre=.6, grid=(20, 12)) for e in (-1, 1) for x, y, a, z in [place(e, t)]]
        for i, w in enumerate(at):
            for j, e in enumerate((-1, 1)):
                if t < w + .32 * j: continue
                x, y, z, a = spot(e, i, t); u = clamp((t - w - .32 * j) / .38); made.append(Item(texture(s.id, f"ring{i}"), w=W * .40, h=min(step * k * .62, 1.1), x=x, y=y, z=z + .02, rz=a, ink=True, shadow=False, fibre=0, wipe=u, order=2))
            if t >= w + .62 and t < fits + .1:
                (x0, y0, z0, _), (x1, y1, z1, _) = spot(-1, i, t), spot(1, i, t); g = ease((t - w - .62) / .3); v = np.linspace(0, g, 18); o0, o1 = W * .20, -W * .20; tw = .10 * math.exp(-5 * (t - w - .9)) * math.sin(45 * (t - w)) if t > w + .9 else 0
                made.append(Item("thread", mesh=tube(np.column_stack([x0 + o0 + (x1 + o1 - x0 - o0) * v, y0 + (y1 - y0) * v, .5 + z0 + (.5 + tw) * np.sin(v * math.pi)]), .04), fibre=0, order=3))
        return made
    s.extra.append(items); s.sounds += [(s.start + .1, "slide", .7)] + [(w + .32 * j, "marker", .6) for w in at for j in (0, 1)] + [(w + .62, "string", .5) for w in at] + [(fits - .3, "slide", .8)]; desk.boom(fits, .9, "thud", .9); desk.bits(fits, 0, 0, .3, 18, 3.6, 5.5, .24); s.jolts.append((fits + .02, .4))
    if d.get("verdict"): desk.tag("verdict", (W * .30 if not tall else 0), -H / 2 - (.35 if not tall else 1.3), 4.6, fits + .55, high=1.7, z=.34, tilt=-.09); s.sounds.append((fits + .74, "stamp", 1.0)); s.jolts.append((fits + .76, .8))
    if d.get("label"): desk.tag("title", 0, H / 2 + 1.7, 5.4, high=1.0)
    both = [(-W / 2 - gap, -H / 2 - .5, 0, W / 2 + gap, H / 2 + .5, .3)]; one = [(-W / 2, -H / 2, 0, W / 2, H / 2, .3)]; desk.look(s.start, both, .34, -.12 * q, .3)
    for i, w in enumerate(at): desk.look(w - .05, both, .30, .08 * q * (-1) ** i, .3)
    desk.look(max(fits - .1, s.shots[-1][0] + .3), one + ["verdict"], .34, -.05 * q, .3); desk.look(max(s.end + .1, s.shots[-1][0] + .6), one + ["verdict", "title"], .22, .05 * q, .3)


# --- the roll: transactions, row after row, under a magnifying glass

HEAD_ = 210


def roll_cut(tall): return (1000, 210) if tall else (1500, 124)


def roll_times(b, said, start): return spaced(b["roll"]["rows"], said, start, 1.25, .8)
def roll_hold(b, said, start): return roll_times(b, said, start)[-1] + 1.0 + READ


def roll_sheets(b):
    d = b["roll"]; jobs = common(b); flags = [q.get("flag", True) is not False for q in d["rows"]]
    for tall in (0, 1):
        for lit in (0, 1): jobs[texture(b["id"], f"paper{tall}{lit}")] = ("case-roll", {"rows": [[q.get("when") or "", q["from"], q["to"], q["amount"]] for q in d["rows"]], "label": d.get("title") or "Transactions", "tall": tall, "lit": flags if lit else [], "cut": hash_of(b["id"]) % 9973})
    for k, c in (("rim", "charcoal"), ("handle", "oxblood"), ("clip", "mustard")): jobs[texture(b["id"], k)] = ("case-plain", {"tint": c})
    return jobs


def transactions(a, seed):
    """Fan-fold printout with sprocket holes and banded lines, plain or gone over with a marker. Only what the plan gave is printed."""
    seed, tall = a["cut"], a["tall"]; n = len(a["rows"]); w, ROW = roll_cut(tall); h = HEAD_ + ROW * n + 90; c = stock.paper(w, h, "bone", seed, .5); y, x = np.mgrid[:h, :w]; band = ((y - HEAD_) // ROW % 2 == 0) & (y > HEAD_) & (y < HEAD_ + ROW * n) & (x > 74) & (x < w - 74); c = np.where(band[..., None], c * np.array([.86, .95, .87]), c); timed = any(q[0] for q in a["rows"])
    for i, lit in enumerate(a["lit"]):
        if lit: v = HEAD_ + ROW * (i + .5); e = 7 * stock.noise(h, w, 60, seed + i, 3); on = np.clip(np.minimum(np.minimum(x - 88 - e, w - 88 + e - x), ROW * .41 + e * .5 - np.abs(y - v)) / 4, 0, 1)[..., None]; c = c * (1 - on) + c * np.array([1.0, .86, .30]) * on
    cols = (100, 330, 720, w - 100) if timed else (100, 100, 640, w - 100)
    def ink(d):
        d.text((100, 74), a["label"], fill=255, font=stock.fit(a["label"], "LibreCaslonText-Bold", w - 240, 74), anchor="lm"); d.line((90, HEAD_ - 6, w - 90, HEAD_ - 6), fill=230, width=5); head = lambda x_, q, m: d.text((x_, HEAD_ - 40), q, fill=205, font=stock.font("LibreCaslonText-Regular", 38), anchor=m); arrow = lambda u, v: (d.line((u, v, u + 34, v), fill=230, width=6), d.polygon([(u + 30, v - 11), (u + 48, v), (u + 30, v + 11)], fill=235)); f = lambda q, most, size=58: stock.fit(q, "SpecialElite", most, size)
        for x_, q, m in ([(100, "From", "lm"), (w / 2 + 40, "To", "lm")] if tall else [(cols[0], "When" if timed else "", "lm"), (cols[1], "From", "lm"), (cols[2], "To", "lm"), (cols[3], "Amount", "rm")]): head(x_, q, m)
        for i, (when, a_, b_, amount) in enumerate(a["rows"]):
            v = HEAD_ + ROW * (i + .5)
            if tall: d.text((100, v - 44), a_, fill=250, font=f(a_, w / 2 - 170, 62), anchor="lm"); arrow(w / 2 - 34, v - 44); d.text((w / 2 + 40, v - 44), b_, fill=250, font=f(b_, w / 2 - 140, 62), anchor="lm"); when and d.text((100, v + 46), when, fill=235, font=f(when, w / 2 - 170, 50), anchor="lm"); d.text((w - 100, v + 44), amount, fill=255, font=stock.fit(amount, "AbrilFatface", w * .5, 76), anchor="rm"); continue
            when and d.text((cols[0], v), when, fill=235, font=f(when, 215), anchor="lm"); d.text((cols[1], v), a_, fill=250, font=f(a_, cols[2] - cols[1] - 90), anchor="lm"); d.text((cols[2], v), b_, fill=250, font=f(b_, 400), anchor="lm"); d.text((cols[3], v), amount, fill=255, font=stock.fit(amount, "AbrilFatface", 330, 62), anchor="rm"); arrow(cols[2] - 62, v)
    c = stock.mark(c, stock.letters(w, h, ink), stock.INK, .94, seed); hole = np.minimum(np.hypot(x - 38, np.mod(y, 62) - 31), np.hypot(x - w + 38, np.mod(y, 62) - 31)); saw = 6 * np.abs(np.mod(x / 14, 1) - .5); return stock.pack(c, np.clip(np.minimum(hole - 15, np.minimum(y - saw, h - 1 - y - saw)), 0, 1).astype("f4"))


def strip_of(name, x0, x1, y0, y1, z, W, H):
    """A piece of a sheet, in its own place on it."""
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]; return Item(name, mesh=(np.array([(x, y, 0.0) for x, y in p]), np.tile((0, 0, 1.0), (6, 1)), np.array([(x / W + .5, y / H + .5) for x, y in p])), z=z, fibre=.45, shadow=False, order=1)


@functools.lru_cache(None)
def hoop(r): return tube([(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, math.tau, 49)], .11, 10)
@functools.lru_cache(None)
def grip(): return lathe([(.001, 0), (.10, 0), (.10, .35), (.17, .45), (.20, 1.0), (.17, 2.0), (.001, 2.1)], 16)


def lens_over(name, x, y, z, r, W, H, zoom):
    """What is under the glass, enlarged: the same sheet, showing a smaller part of itself."""
    a = np.linspace(0, math.tau, 45); p = [(0, 0)] + [(math.cos(q), math.sin(q)) for q in a]; tri = [(0, i, i + 1) for i in range(1, 45)]; pts = np.array([(p[k][0] * r, p[k][1] * r, .06 * (1 - (p[k][0] ** 2 + p[k][1] ** 2))) for t in tri for k in t]); uv = np.array([((x + q[0] / zoom) / W + .5, (y + q[1] / zoom) / H + .5) for q in pts]); return Item(name, mesh=(pts, np.tile((0, 0, 1.0), (len(pts), 1)), uv), x=x, y=y, z=z, gloss=.5, fibre=.05, order=4)


def roll(s):
    b, d = s.b, s.b["roll"]; rows = d["rows"]; n = len(rows); at = roll_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); rw, ROW = roll_cut(tall); W = 11.4 if not tall else 7.8; k = W / rw; H = k * (HEAD_ + ROW * n + 90); ys = [H / 2 - (HEAD_ + ROW * (i + .5)) * k for i in range(n)]; left = s.start + .1; side = 1 if hash_of(s.id) % 2 else -1; tex, lit = (texture(s.id, f"paper{int(tall)}{j}") for j in (0, 1)); R_ = 1.55 if not tall else 1.35; ZOOM = 1.3; far_l, far_r = (-.36 * W, .36 * W) if not tall else (-.28 * W, .26 * W); drop_ = 0 if not tall else ROW * k * .22; out_ = (side * 9.5, -H / 2 - 2)
    def eye(t):
        """The glass goes along the row it is on, from who paid to how much, then swoops to the next."""
        p = out_; p0 = out_
        for i, a in enumerate(at):
            begin = a - .55
            if t < begin: break
            u = ease((t - begin) / .55); long = max(min((at[i + 1] - a - .6) if i + 1 < n else 2.2, 2.4), .4); v = ease((t - a) / long); x0, x1 = far_l, far_r; q = (x0 + (x1 - x0) * v, ys[i] + drop_ * (1 - 2 * v)); f = p0 if i == 0 else (x1, ys[i - 1] - drop_); p = (f[0] + (q[0] - f[0]) * u, f[1] + (q[1] - f[1]) * u); lift = .7 * math.sin(math.pi * u)
        else: lift = 0
        return p[0], p[1], .62 + (lift if t >= at[0] - .55 else 0)
    def items(t):
        u = ease((t - left) / .9); c = H / 2 - u * (H + 1.4); made = [Item(tex, w=W, h=H, z=.12, fibre=.45, grid=(8, 90), curl=((0, c, 0, -1, .42, 70.0),) if u < 1 else (), wave=(.05 * (1 - u), .7, 1.1, t * 3))]; made += [Item(texture(s.id, "clip"), mesh=block(1.3, .5, .18), x=e * W * .3, y=H / 2 - .12, z=.26, gloss=.3) for e in (-1, 1)]
        for i, a in enumerate(at):
            if rows[i].get("flag", True) and t >= a + .1: w_ = clamp((t - a - .1) / .7); made.append(strip_of(lit, -W / 2, -W / 2 + W * w_, ys[i] - ROW * k / 2, ys[i] + ROW * k / 2, .15, W, H))
        x, y, z = eye(t)
        if t >= at[0] - .6 and abs(x) < 9.4:
            done_ = [i for i, a in enumerate(at) if t >= a + .1]; made.append(lens_over(lit if done_ and abs(y - ys[done_[-1]]) < ROW * k * .6 else tex, x, y, z, R_, W, H, ZOOM)); made.append(Item(texture(s.id, "rim"), mesh=hoop(R_ + .04), x=x, y=y, z=z + .02, gloss=.5, fibre=.1, order=5)); m = held(held(np.eye(4), x, y, z, rz=-2.35 if side > 0 else 2.35), y=R_ + .02, rx=-math.pi / 2); made.append(Item(texture(s.id, "handle"), mesh=grip(), basis=m, gloss=.35, fibre=.2, order=5))
        return made
    s.extra.append(items); s.sounds += [(left, "unroll", .9)] + [(a - .5, "whoosh", .25) for a in at] + [(a + .1, "marker", .7) for a in at]
    if d.get("label"): desk.tag("title", 0, H / 2 + 1.1, 5.4, high=1.0)
    page = (-W / 2, -H / 2, 0, W / 2, H / 2 + .2, .3); near = lambda i: (-W / 2, ys[i] - 2.0, 0, W / 2, ys[i] + 2.0, .5) if n > 4 else page; desk.look(s.start, [(-W / 2, max(H / 2 - 5.5, -H / 2), 0, W / 2, H / 2, .3)], .40, -.10 * side, .3)
    for i, a in enumerate(at): desk.look(a - .1, [near(i)], .30 - .04 * (i % 2), .07 * side * (-1) ** i, .4, 7.4)
    desk.look(max(at[-1] + 1.7, s.shots[-1][0] + .5), [page, "title"], .22, .05 * side, .3); desk.look(max(s.end + .1, s.shots[-1][0] + .5), [page, "title"], .16, -.03, .3, pad=.93)


# --- the pinboard: everything found, and what it leads to

def board_times(b, said, start): d = b["board"]; at = spaced(d["clues"], said, start, .95, .55); return at, max(at[-1] + 1.1, said(d["center"]) if d["center"].get("cue") else 0)
def board_hold(b, said, start): return board_times(b, said, start)[1] + 1.2 + READ
LOOKS = ("note", "ticket", "clipping", "photo", "file")


def board_sheets(b):
    d = b["board"]; jobs = common(b); base = hash_of(b["id"])
    for i, q in enumerate(d["clues"]): jobs[texture(b["id"], f"clue{i}")] = ("case-clue", {"look": q.get("look") if q.get("look") in LOOKS else ("note", "file", "ticket", "clipping")[(i + base) % 4], "text": name_of(q), "small": q.get("detail") or ""})
    jobs[texture(b["id"], "center")] = ("case-clue", {"look": "center", "text": name_of(d["center"]), "small": d["center"].get("detail") or ""}); return jobs


def clue(a, seed):
    look, r = a["look"], random.Random(seed); w, h = {"note": (640, 600), "ticket": (820, 400), "clipping": (640, 700), "photo": (620, 700), "file": (820, 560), "center": (900, 620)}[look]; tint = {"note": r.choice(("mustard", "sage", "rose")), "ticket": "cream", "clipping": "newsprint", "photo": "bone", "file": "kraft", "center": "oxblood"}[look]; c = stock.paper(w, h, tint, seed, .7); ink = (240, 230, 208) if look == "center" else stock.INK; face_ = {"note": "SpecialElite", "ticket": "OldStandard-Bold", "clipping": "AbrilFatface", "photo": "SpecialElite", "file": "SpecialElite", "center": "AbrilFatface"}[look]
    def draw(d):
        x0, y0, x1, y1 = {"note": (45, 80, w - 45, h - 50), "ticket": (110, 50, w - 110, h - 50), "clipping": (45, 40, w - 45, h * .52), "photo": (45, h * .70, w - 45, h - 40), "file": (60, 120, w - 60, h - 60), "center": (60, 60, w - 60, h - 60)}[look]; small = a["small"]; room = (y1 - y0) * (.66 if small else 1)
        for size in range(150, 25, -4):
            f = stock.font(face_, size); lines, row = [], ""
            for q in a["text"].split():
                if row and f.getlength(f"{row} {q}") > x1 - x0: lines.append(row); row = q
                else: row = f"{row} {q}".strip()
            lines.append(row)
            if len(lines) * size * 1.12 <= room and max(f.getlength(q) for q in lines) <= x1 - x0: break
        top = y0 + (room - len(lines) * size * 1.12) / 2; [d.text(((x0 + x1) / 2, top + size * 1.12 * (i + .5)), q, fill=255, font=f, anchor="mm") for i, q in enumerate(lines)]
        if small: d.text(((x0 + x1) / 2, y0 + room + (y1 - y0 - room) / 2), small, fill=225, font=stock.fit(small, "LibreCaslonText-Regular", x1 - x0, 58), anchor="mm")
        if look == "ticket": d.rectangle((70, 26, w - 70, h - 26), outline=230, width=6); [d.line((88, y, 88, y + 12), fill=230, width=5) for y in range(36, h - 40, 24)]
        elif look == "clipping": [d.line((x, y, x + (w / 2 - 70) * r.uniform(.8, 1), y), fill=120, width=6) for x in (45, w / 2 + 14) for y in range(int(h * .57), h - 36, 24)]
        elif look == "file": d.line((60, 96, w - 60, 96), fill=220, width=6); d.rectangle((40, 30, 260, 74), outline=200, width=5)
        elif look == "center": d.rectangle((26, 26, w - 26, h - 26), outline=235, width=8)
        elif look == "photo": d.rectangle((40, 40, w - 40, h * .66), fill=205); d.ellipse((w / 2 - 74, 110, w / 2 + 74, 262), fill=70); d.pieslice((w / 2 - 170, 270, w / 2 + 170, 640), 180, 360, fill=70)
    m = stock.letters(w, h, draw); c = c * (1 - .88 * m[..., None]) + np.array(ink, "f4") / 255 * .88 * m[..., None] if look == "center" else stock.mark(c, m, ink, .93, seed); img = stock.tear(c, seed, "tblr" if look in ("clipping", "center") else "b", .8)
    if look == "ticket": y, x = np.mgrid[:h, :w]; img[..., 3] = (img[..., 3] * np.clip(np.minimum(np.hypot(x, y - h / 2), np.hypot(x - w, y - h / 2)) - 40, 0, 1)).astype("u1")
    return img


def board(s):
    b, d = s.b, s.b["board"]; rows = d["clues"]; n = len(rows); at, end = board_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); r = random.Random(hash_of(s.id)); way = pick(b, "link", ("hub", "chain")); turn0 = r.uniform(-.2, .2)
    rx, ry = (3.0, 5.0 + .2 * n) if tall else (6.5, 3.75); spots = []
    if tall: rows_ = math.ceil(n / 2); spots = [((-1 if i % 2 else 1) * 2.25, (rows_ - 1) * 1.95 - (i // 2) * 3.9 + (.5 if i % 2 else 0)) for i in range(n)]; mid = (0, rows_ * 1.95 + 1.6)
    else: ang = [math.pi / 2 + .5 + turn0 * .3 - math.tau * (i + (.5 if n % 2 == 0 else 0)) / n for i in range(n)]; spots = [(rx * math.cos(a) * (1 + .06 * (i % 2)), ry * math.sin(a)) for i, a in enumerate(ang)]; mid = (0, 0)
    size = {}
    def lay(key, x, y, box_, at_, rz):
        a = s.k.aspect[texture(s.id, key)]; h = min(box_[1], box_[0] / a); w = h * a; size[key] = (w, h); desk.where[key] = [(x + i * w / 2, y + j * h / 2, .2) for i in (-1, 1) for j in (-1, 1)]
        def show(t):
            if t < at_: return []
            u = clamp((t - at_) / .30); sw = .10 * math.exp(-3.2 * (t - at_ - .3)) * math.sin(11 * (t - at_ - .3)) if u >= 1 else 0; a_ = rz + sw + .25 * (1 - u); py = h / 2 - .22; return [Item(texture(s.id, key), w=w, h=h, x=x + math.sin(a_) * py, y=y + py - math.cos(a_) * py, z=.16 + 3.4 * (1 - u * u), rz=a_, rx=.4 * (1 - u), fibre=.6, grid=(10, 10), wave=(.05 * math.exp(-5 * max(t - at_ - .3, 0)), 1.2, .9, t * 20))]   # it hangs from its pin, so it swings before it is still
        s.extra.append(show); s.sounds.append((at_ + .28, "slap", .5)); s.pin(x, y + h / 2 - .22, at_ + .18, z=.32); return (x, y + h / 2 - .22)
    room = (3.5, 2.55) if not tall else (3.9, 3.0); room = (room[0] * (1 if n <= 6 else .86), room[1] * (1 if n <= 6 else .86)); pins = [lay(f"clue{i}", x, y, room, a, r.uniform(-.09, .09)) for i, ((x, y), a) in enumerate(zip(spots, at))]; first = min(s.start + .1, at[0]); known = d["center"].get("cue") and s.when(d["center"], s.end) >= at[0]; core = lay("center", *mid, (4.6, 2.9), end - .25 if known else first - .2, r.uniform(-.03, .03))
    if way == "chain": links = [(pins[i], pins[i + 1], at[i + 1] + .45) for i in range(n - 1)] + [(pins[-1], core, end + .1)]
    else: links = [(p, core, (a + .45) if not known else end + .1 + .12 * i) for i, (p, a) in enumerate(zip(pins, at))]
    for p, q, t in links: s.string(p, q, t, t + .32, z=.10, sag=.012)   # the thread runs behind the papers, so nothing written is struck through
    desk.boom(end + .5, .5); desk.burst(end + .02, *mid, .13, 6.6, .5)
    if d.get("label"): desk.tag("title", 0, max([y for _, y in spots] + [mid[1]]) + 2.4, 5.4, high=1.0)
    everything = ["center", "title", *(f"clue{i}" for i in range(n))]; desk.look(s.start, ["center"] if not known else ["clue0"], .34, -.10, .3, 7.8); desk.follow(at if not known else at[1:], [f"clue{i}" for i in range(0 if not known else 1, n)], always=["clue0"] if known else ["center"], gather=True)
    desk.look(max(end + .35, s.shots[-1][0] + .4), everything, .24, -.05, .3); desk.look(max(s.end + .1, s.shots[-1][0] + .6), everything, .14, .04, .3, pad=.93)


# --- messages, popping up as they are read out

def chat_times(b, said, start): return spaced(b["chat"]["messages"], said, start, 1.0, .3)
def chat_hold(b, said, start): return chat_times(b, said, start)[-1] + .8 + READ


def chat_sheets(b):
    d = b["chat"]; jobs = common(b); who = []
    for q in d["messages"]: who.append(q.get("from") or "") if (q.get("from") or "") not in who else None
    pair = (("mustard", "teal"), ("sage", "oxblood"), ("rose", "navy"), ("cream", "charcoal"))[hash_of(b["id"]) % 4]; jobs |= {texture(b["id"], f"wait{e}"): ("case-bubble", {"text": "", "who": "", "side": e, "tall": 0, "tint": pair[e]}) for e in (0, 1)}; jobs[texture(b["id"], "dot")] = ("case-plain", {"tint": "bone"})
    for tall in (0, 1):
      for i, q in enumerate(d["messages"]): e = who.index(q.get("from") or "") % 2; jobs[texture(b["id"], f"said{tall}{i}")] = ("case-bubble", {"tall": tall, "text": q["text"], "who": q.get("from") or "", "side": e, "tint": pair[e]})
    return jobs


def bubble(a, seed):
    """A speech balloon cut from paper, as wide as its words need."""
    f = stock.font("LibreCaslonText-Bold", 74); most = 560 if a["tall"] else 900; lines, row = [], ""
    for q in a["text"].split():
        if row and f.getlength(f"{row} {q}") > most: lines.append(row); row = q
        else: row = f"{row} {q}".strip()
    lines.append(row); g = stock.font("SpecialElite", 46); w = int(max(*(f.getlength(q) for q in lines), g.getlength(a["who"]), 260)) + 150; top = 92 if a["who"] else 44; h = top + 94 * len(lines) + 44; H = h + 74; c = stock.paper(w, H, a["tint"], seed, .5); pale = a["tint"] in ("teal", "oxblood", "navy", "charcoal")
    cut = stock.letters(w, H, lambda d: (d.rounded_rectangle((6, 6, w - 6, h - 4), 70, fill=255), d.polygon([(90, h - 30), (210, h - 30), (60, H - 6)] if a["side"] == 0 else [(w - 90, h - 30), (w - 210, h - 30), (w - 60, H - 6)], fill=255))); cut = np.clip((stock.cv2.GaussianBlur(cut, (0, 0), 2) + .05 * stock.noise(H, w, 14, seed, 2) - .5) * 5 + .5, 0, 1); inner = np.clip((stock.cv2.GaussianBlur(cut, (0, 0), 6) - .66) * 7, 0, 1)[..., None]
    m = stock.letters(w, H, lambda d: (a["who"] and d.text((75, 62), a["who"], fill=190, font=g, anchor="lm"), [d.text((75, top + 94 * (i + .5)), q, fill=255, font=f, anchor="lm") for i, q in enumerate(lines)]))[..., None]; ink = np.array([.95, .91, .82] if pale else [.12, .10, .09]); c = c * (1 - .92 * m) + ink * .92 * m; return stock.pack(c * inner + np.array([.94, .91, .84]) * (1 - inner), cut)


def chat(s):
    b, d = s.b, s.b["chat"]; rows = d["messages"]; n = len(rows); at = chat_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); y = 0; who = []; W = 7.6 if not tall else 6.4; lay = []
    for i, q in enumerate(rows):
        name = q.get("from") or ""; who.append(name) if name not in who else None; e = -1 if who.index(name) % 2 == 0 else 1; a = s.k.aspect[texture(s.id, f"said{int(tall)}{i}")]; h = min(2.6 if not tall else 4.4, W / a); w = h * a; lay.append((e * ((W - w) / 2 + (1.7 if not tall else .5)), y - h / 2, w, h, e)); y -= h + .45
    mid = y / 2; lay = [(x, v - mid, w, h, e) for x, v, w, h, e in lay]
    for i, ((x, v, w, h, e), t) in enumerate(zip(lay, at)):
        desk.where[f"said{i}"] = [(x + p * w / 2, v + q * h / 2, .3) for p in (-1, 1) for q in (-1, 1)]; s.sounds += [(t, "tap", .7), (t + .05, "flap", .4)]
        def show(now, i=i, x=x, v=v, w=w, h=h, e=e, t=t):
            if now < t: return []
            g = max(pop(now - t, .34), .03); hit = sum(math.exp(-6 * (now - k)) * math.sin(22 * (now - k)) for k in at[i + 1:] if now > k); ax, ay = x + e * w / 2, v - h / 2; return [Item(texture(s.id, f"said{int(tall)}{i}"), w=w * g, h=h * g, x=ax - e * w * g / 2, y=ay + h * g / 2 + .05 * hit, z=.30 + .05 * math.sin(now * 1.2 + i), rz=e * .02 + .05 * e * (1 - min(g, 1)) + .02 * hit, fibre=.5)]   # each one grows out of its tail, and shoves the ones before it a little
        def writing(now, x=x, v=v, w=w, h=h, e=e, t=t, t0=max(t - 1.5, at[i - 1] + .5 if i else s.start + .1)):
            if not t0 <= now < t: return []
            g = max(pop(now - t0, .3), .03); a = s.k.aspect[texture(s.id, f"wait{max(e, 0)}")]; w1 = 2.3; h1 = w1 / a; ax, ay = x + e * w / 2, v - h / 2; m = [Item(texture(s.id, f"wait{max(e, 0)}"), w=w1 * g, h=h1 * g, x=ax - e * w1 * g / 2, y=ay + h1 * g / 2, z=.30, fibre=.5)]; return m + [Item(texture(s.id, "dot"), mesh=disc(.13, .06, 18), x=ax - e * w1 / 2 + .42 * k, y=ay + h1 * .66 + .16 * max(0, math.sin(now * 8 - k * .9)), z=.36, fibre=.3) for k in (-1, 0, 1) if g > .9]
        s.extra.append(writing); s.extra.append(show)
    if d.get("label"): desk.tag("title", 0, lay[0][1] + lay[0][3] / 2 + 1.1, 5.2, high=1.0)
    desk.look(s.start, ["said0"], .36, -.10, .3, 7.5)
    for i, t in enumerate(at[1:], 1): desk.look(max(t - .6, s.shots[-1][0] + .4), [f"said{j}" for j in range(max(0, i - (1 if not tall else 2)), i + 1)], .30, .08 * (-1) ** i, .3, 8.0)
    all_ = [f"said{i}" for i in range(n)] + ["title"]; desk.look(max(at[-1] + 1.1, s.shots[-1][0] + .5), all_, .22, .03, .3); desk.look(max(s.end + .1, s.shots[-1][0] + .5), all_, .15, -.03, .3, pad=.93)


# --- the calendar: days torn off and gone

def calendar_times(b, said, start): return spaced(b["calendar"]["days"], said, start, 1.35, .3)
def calendar_hold(b, said, start): return calendar_times(b, said, start)[-1] + .7 + READ


def calendar_sheets(b):
    d = b["calendar"]; jobs = common(b); jobs[texture(b["id"], "blank")] = ("case-leaf", {"text": "", "small": ""}); jobs[texture(b["id"], "backing")] = ("case-plain", {"tint": "charcoal"}); jobs[texture(b["id"], "coil")] = ("case-plain", {"tint": "bone"})
    for i, q in enumerate(d["days"]):
        jobs[texture(b["id"], f"day{i}")] = ("case-leaf", {"text": name_of(q), "small": q.get("small") or ""})
        if q.get("what"): jobs[texture(b["id"], f"what{i}")] = ("caption", {"text": q["what"]})
    return jobs


def leaf(a, seed):
    w, h = 900, 960; c = stock.paper(w, h, "bone", seed, .4); bar = 190; c[:bar] = stock.paper(w, bar, "oxblood", seed + 1, .4); words = a["text"].split(); f = lambda q, m, z, n="AbrilFatface": stock.fit(q, n, m, z)
    if words:   # the year, or whatever else is a figure, is the big thing on the page
        big = max(words, key=lambda q: (sum(ch.isdigit() for ch in q), len(q))) if len(words) > 1 else words[0]; rest = " ".join(q for q in words if q is not big).strip(" ,"); big = big.strip(",")
        m = stock.letters(w, h, lambda d: d.text((w / 2, bar + (h - bar) * .48), big, fill=255, font=f(big, w - 110, 420), anchor="mm")); c = stock.mark(c, m, stock.INK, .96, seed); t = stock.letters(w, h, lambda d: rest and d.text((w / 2, bar / 2 + 20), rest, fill=255, font=f(rest, w - 120, 110, "LibreCaslonText-Bold"), anchor="mm"))[..., None]; c = c * (1 - t) + np.array([.95, .91, .82]) * t
        if a["small"]: c = stock.mark(c, stock.letters(w, h, lambda d: d.text((w / 2, h - 90), a["small"], fill=235, font=f(a["small"], w - 120, 70, "SpecialElite"), anchor="mm")), stock.RED, .95, seed)
    y, x = np.mgrid[:h, :w]; holes = np.hypot(np.mod(x, 90) - 45, y - 34); return stock.pack(c, np.clip(np.minimum(holes - 13, np.minimum(np.minimum(x, w - 1 - x), h - 1 - y) - 2 + stock.noise(h, w, 20, seed, 2)), 0, 1).astype("f4"))


def calendar(s):
    b, d = s.b, s.b["calendar"]; rows = d["days"]; n = len(rows); at = calendar_times(b, s.when, s.start); tall = fit.tall(s); desk = Desk(s, stand=False); W, H = 4.9, 5.2; told = any(q.get("what") for q in rows); cx, cy = (0, 1.8 if told else 0) if tall else (-2.9 if told else 0, 0); r = random.Random(hash_of(s.id)); body = block(W + .3, H + .35, .5); rings = [tube([(0, .20 * math.cos(a), .26 * math.sin(a)) for a in np.linspace(0, math.tau, 16)], .045, 6)]; flying = []
    for i in range(1, n):   # the leaves between two dates go faster and faster, and the last is off as the new date is said
        k = rows[i].get("leaves") or 7; begin = max(at[i] - 1.0, at[i - 1] + .55); flying.append((begin, f"day{i - 1}", r.uniform(-.6, .6), r.uniform(.8, 1.2))); flying += [(begin + (at[i] - begin) * ((j + 1) / k) ** .75, "blank", r.uniform(-1, 1), r.uniform(.8, 1.25)) for j in range(k - 1)]
    flying.sort(); s.sounds += [(t, "flick" if j % 3 else "rip", .6 if j % 3 == 0 else .5) for j, (t, *_ ) in enumerate(flying)]
    def items(t):
        made = [Item(texture(s.id, "backing"), mesh=body, x=cx, y=cy, z=.25, fibre=.5)]; now = max([i for i in range(n) if t >= at[i] - .02] or [0]); passing = any(b_ <= t < at[i] for i in range(1, n) for b_ in [max(at[i] - 1.0, at[i - 1] + .55)]); top = f"day{now}" if not passing else "blank"; early = s.start + .05
        made.append(Item(texture(s.id, "blank"), w=W, h=H, x=cx, y=cy - .05, z=.51, fibre=.4)); made.append(Item(texture(s.id, top), w=W, h=H, x=cx, y=cy - .05, z=.525, fibre=.4, rz=.0)); made += [Item(texture(s.id, "coil"), mesh=rings[0], x=cx - W / 2 + W * (j + .5) / 10, y=cy + H / 2 + .02, z=.52, gloss=.5, fibre=0) for j in range(10)]
        for q, (t0, key, sx, k) in enumerate(flying):
            u = t - t0
            if not 0 <= u < 1.5: continue
            e = ease(u / .24); go = max(u - .16, 0); far = go * go * 9 * k + go * 3.0; made.append(Item(texture(s.id, key), w=W, h=H, x=cx + sx * far * 1.1 + .25 * math.sin(u * 9 + q), y=cy - .05 + far * (1.0 + .1 * sx), z=.54 + .7 * e + go * 3.4 * k, rx=-.9 * e - go * 2.0, rz=sx * go * 1.7, fibre=.4, grid=(8, 40), curl=((0, -H / 2 + H * (1 - e) * .9, 0, -1, .8, 1.5 * e * (1 - min(go, 1))),), wave=(.07 * min(go * 3, 1), 1.0, .8, t * 14 + q), order=1 + .01 * q))
        return made
    s.extra.append(items); lx = cx + W / 2 + .7
    for i, (q, a) in enumerate(zip(rows, at)):
        if q.get("what"): v = cy + H / 2 - .8 - i * min(1.5, (H - .3) / n); desk.tag(f"what{i}", lx if not tall else 0, v if not tall else cy - H / 2 - 1.3 - 1.25 * i, 5.4 if not tall else 5.8, a + .2, high=min(1.35, (H - .3) / n * .92) if not tall else 1.1, side=-1 if not tall else 0, tilt=.012)
        s.jolts.append((a + .02, .25))
    if d.get("label"): desk.tag("title", (cx + 2.2) if told and not tall else cx, cy + H / 2 + 1.2, 5.2, high=1.0)
    pad_ = (cx - W / 2 - .2, cy - H / 2, 0, cx + W / 2 + .2, cy + H / 2 + .2, .9); desk.look(s.start, [pad_, "what0"], .36, -.14, .5, 8.0)
    for i, a in enumerate(at[1:], 1): desk.look(a - .1, [pad_, f"what{i}", f"what{i - 1}"], .32, .09 * (-1) ** i, .5, 8.4)
    all_ = [pad_, "title", *(f"what{i}" for i in range(n))]; desk.look(max(s.end + .1, s.shots[-1][0] + .8), all_, .20, -.04, .5)


SHOTS = {"nest": (nest, nest_sheets, nest_hold), "match": (match, match_sheets, match_hold), "roll": (roll, roll_sheets, roll_hold), "board": (board, board_sheets, board_hold), "chat": (chat, chat_sheets, chat_hold), "calendar": (calendar, calendar_sheets, calendar_hold)}
PAPERS = {"case-box": box, "case-half": half, "case-roll": transactions, "case-clue": clue, "case-bubble": bubble, "case-leaf": leaf}
