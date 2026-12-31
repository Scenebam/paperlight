"""A value over time as things on a sheet of graph paper: a pin for each figure, thread between them, and a column of cut paper under each."""
import math
import random
import re

import numpy as np

import stock
from acts import clamp, ease, out
from lens import Item, tube

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
MOST = 8


def dated(when):
    """A point in time as a number of years, or nothing if the words hold no year."""
    year = re.search(r"\b(1[5-9]|20)\d\d\b", str(when)); month = next((i for i, m in enumerate(MONTHS) if re.search(rf"\b{m}", str(when).lower())), None)
    return None if not year else int(year[0]) + (0 if month is None else month / 12)


def tidy(plan):
    """Beats that share points are one chart, so they share one scale."""
    charts = []
    for b in plan["beats"]:
        if b.get("shot") != "trend": continue
        p = (b.get("trend") or {}).get("points") or []
        if not 1 <= len(p) <= MOST: raise SystemExit(f"{b['id']}: a trend needs from one to {MOST} points")
        if any(not isinstance(q.get("value"), (int, float)) or q["value"] < 0 for q in p): raise SystemExit(f"{b['id']}: every point of a trend needs a value of 0 or more")
        if any(not isinstance(q.get("after"), int) or not 0 <= q["after"] < max(len(p) - 1, 1) or not q.get("text") for q in b["trend"].get("between") or []): raise SystemExit(f"{b['id']}: `between` needs a `text` and, in `after`, the index of the point before the gap")
        keys = {(b["trend"].get("unit"), q.get("when"), q["value"]) for q in p}; same = next((c for c in charts if c["keys"] & keys), None)
        if not same: same = {"keys": set(), "of": [], "id": b["id"]}; charts.append(same)
        same["keys"] |= keys; same["of"].append(b["trend"])
    for c in charts:
        full = max((t["points"] for t in c["of"]), key=len)
        if len(full) < 2: raise SystemExit(f"{c['id']}: a trend of one point needs another beat that carries the same chart on")
        for t in c["of"]:
            if len(t["points"]) == 1:   # one figure from the middle of a chart brings what came before it along
                k = next((k for k, q in enumerate(full) if (q.get("when"), q["value"]) == (t["points"][0].get("when"), t["points"][0]["value"])), 0); t["points"] = [{x: v for x, v in q.items() if x != "cue"} for q in full[:k]] + t["points"]; t |= {"turn": k} if t.get("turn") is not None else {}; t |= {"between": [q | {"after": max(k - 1, 0)} for q in t["between"]]} if t.get("between") else {}
        for t in c["of"]: t["top"] = max(v for *_, v in c["keys"]) or 1; t["whole"] = [{"when": q.get("when")} for q in full] if [q.get("when") for q in t["points"]] == [q.get("when") for q in full[:len(t["points"])]] else [{"when": q.get("when")} for q in t["points"]]


def sheets(b):
    t = b["trend"]; jobs = {f"{b['id']}/graph": ("graph", {"source": t.get("source") or "", "split": t.get("turn") is not None})}
    for i, q in enumerate(t["points"]):
        jobs[f"{b['id']}/worth{i}"] = ("strip", {"text": q.get("display") or f"{t.get('unit') or ''}{q['value']:,}", "size": 130, "tint": "bone"}); jobs[f"{b['id']}/when{i}"] = ("strip", {"text": str(q.get("when") or ""), "size": 90, "face": "SpecialElite"})
        if q.get("note"): jobs[f"{b['id']}/note{i}"] = ("caption", {"text": q["note"], "face": "SpecialElite", "tint": "mustard"})
    for i, q in enumerate(t.get("between") or []): jobs[f"{b['id']}/between{i}"] = ("caption", {"text": q["text"], "face": "SpecialElite", "tint": "mustard"})
    return jobs


def paper(source="", seed=0):
    w, h = 1900, 1180; y, x = np.mgrid[0:h, 0:w].astype("f4"); rule = lambda gap, off: np.clip(1.5 - np.abs(np.mod(y - 1040 + gap / 2, gap) - gap / 2), 0, 1) if off else np.clip(1.5 - np.abs(np.mod(x - 90 + gap / 2, gap) - gap / 2), 0, 1)
    c = stock.mark(stock.paper(w, h, "bone", seed, 1.0), np.maximum(np.maximum(rule(38, 0), rule(38, 1)) * .34, np.maximum(rule(190, 0), rule(190, 1)) * .72).astype("f4"), (62, 112, 124), .8, seed, .4)
    f = stock.font("LibreCaslonText-Regular", 28); c = stock.mark(c, stock.letters(w, h, lambda d: (d.line((60, 1040, w - 60, 1040), fill=255, width=6), source and d.text((w - 70, h - 34), f"Source: {source}"[:110], fill=235, font=f, anchor="rs"))), stock.INK, .85, seed)
    return stock.fold(c, .5, True, seed)


def draw(s):
    """The `trend` shot. `s` is the scene."""
    t = s.b["trend"]; pts = t["points"]; n = len(pts); s.table(panel=False, litter=0); beside = next(iter(s.assets.values()), None); W, H = (11.4, 7.1) if beside else (13.4, 8.3); cx, cy = (2.3 if beside else 0), -.1; base = cy - H * .5 + H * 140 / 1180; tall = H * .66
    Thing = s.Thing; turn = t.get("turn"); turn = turn if isinstance(turn, int) and 0 < turn < n else None
    at = []
    for i, q in enumerate(pts): at.append(s.start - 9 if not q.get("cue") else max(s.when(q, .5 + i), s.start + .45, *(a + .55 for a in at[-1:])))
    whole_life = t.get("whole") or pts; many = len(whole_life); years = [dated(q.get("when")) for q in whole_life]; u = np.linspace(0, 1, many)   # room is kept for what later beats will add, so a pin never moves
    if None not in years and all(b > a for a, b in zip(years, years[1:])):   # true to time, but never so close that the papers cover each other
        u = (np.array(years) - years[0]) / (years[-1] - years[0]); least = min(.62 / (many - 1), .16); gaps = np.maximum(np.diff(u), least); u = np.concatenate([[0], np.cumsum(gaps)]) / gaps.sum()
    left, wide = cx - W * .5 + W * .11, W * .78; xs = left + wide * u; xs = xs[:n]; ys = base + tall * np.array([q["value"] for q in pts]) / t["top"]; gap = min(np.diff(left + wide * u)); r = random.Random(s.seed)
    set_up = lambda i: min(at[i], s.start + .1) if i == 0 else at[i]   # the first pin and its date wait there for their figure
    whole = f"{s.id}/graph"; broke = at[turn] if turn else None; rip = (xs[turn - 1] + xs[turn]) / 2 if turn else None
    slip = lambda now: ease((now - broke) / .55) if turn else 0
    def moved(x, y, now):
        """Where a place on the sheet is once the right-hand side has dropped away."""
        if turn is None or x < rip: return x, y, 0
        e = slip(now); a = -.045 * e; dx, dy = x - rip, y - cy; return rip + .22 * e + dx * math.cos(a) - dy * math.sin(a), cy - .34 * e + dx * math.sin(a) + dy * math.cos(a), a
    def sheet(now):
        look = dict(w=W, h=H, x=cx, y=cy, z=.26, fibre=.85, grid=(60, 30), curl=((W / 2 - 1.1, H / 2 - 1.1, .7, .7, .7, 1.1),))
        if turn is None or now < broke: return [Item(whole, **look)]
        part = (rip - cx) / W + .5; made = []
        for side, a, b in (("l", 0, part), ("r", part, 1)):
            x, y, rz = moved(cx - W / 2 + (a + b) / 2 * W, cy, now) if side == "r" else (cx - W / 2 + b / 2 * W, cy, 0)
            made.append(Item(whole, w=W * (b - a), h=H, x=x, y=y, z=.26 + .02 * (side == "r"), rz=rz, uv=(a, 0, b - a, 1), fibre=.85, grid=(40, 24), wave=(.03 * slip(now), 1.2, .9, 2.0)))
        return made
    s.extra.append(sheet); broad = min(gap * .56, 1.5); tint = lambda i: "oxblood" if turn is not None and i >= turn else s.panels[0] if s.panels[0] != "oxblood" else "teal"
    def columns(now):
        made = []
        for i in range(n):
            e = ease((now - s.start - .2) / max(at[i] - s.start, .8)) if i == 0 and at[0] > s.start else out((now - at[i] + .25) / .8); full = ys[i] - base; tallest = full * e
            if e <= 0 or full < .03: continue
            x, y, rz = moved(xs[i], base + tallest / 2, now); made.append(Item(f"panel:{tint(i)}:0", w=broad, h=tallest, x=x, y=y, z=.36, rz=rz, uv=(.2 + .06 * i, .15, broad / 10, max(tallest / 12, .01)), fibre=.8, grid=(6, 12), wave=(.02, 1.5, .7, i)))
        return made
    s.extra.append(columns)
    def thread(now):
        made = []
        for i in range(1, n):
            e = ease((now - at[i] + .5) / .75)
            if e <= .01: continue
            a, b = moved(xs[i - 1], ys[i - 1], now)[:2], moved(xs[i], ys[i], now)[:2]; k = np.linspace(0, e, 40); p = np.column_stack([a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, np.full(40, .92)])
            if turn == i: p[:, 1] += (1.1 * np.sin(math.pi * k) * (1 - k)) * (1 - ease((now - at[i]) / .8)); p[:, 0] += .10 * np.sin((now - at[i]) * 22) * np.sin(math.pi * k) * math.exp(-max(now - at[i], 0) * 3)   # it goes slack and whips down
            else: p[:, 1] -= .12 * np.sin(math.pi * k)
            made.append(Item("thread", mesh=tube(p, .045), fibre=0, gloss=.03, order=3))
        return made
    s.extra.append(thread)
    for i, q in enumerate(pts):
        fresh = at[i] > s.start; before = len(s.extra); s.pin(xs[i], ys[i], set_up(i), z=.66); pin = s.extra.pop(before)
        def with_sheet(now, pin=pin, i=i):
            made = pin(now); x, y, _ = moved(xs[i], ys[i], now)
            for m in made: m.basis = m.basis.copy(); m.basis[0, 3] += x - xs[i]; m.basis[1, 3] += y - ys[i]
            return made
        s.extra.append(with_sheet); h = .98 if many < 6 else .8; room = min(h, (gap * 1.75 if many > 2 else 5) / s.k.aspect[f"{s.id}/worth{i}"]); extra = min(.95, (gap * 1.2 if many > 2 else 3.4) / s.k.aspect[f"{s.id}/note{i}"]) if q.get("note") else 0; up = 1 if ys[i] + room + extra < base + tall + .9 else -1
        side = 0 if i == 0 or i == n - 1 or ys[i] >= max(ys[i - 1], ys[i + 1]) else .25 * (1 if ys[i + 1] < ys[i] else -1)
        for name, y, tall_, z, lag in ((f"{s.id}/worth{i}", ys[i] + up * (.42 + room / 2), room, 1.25, .18), (f"{s.id}/when{i}", base - .42, min(.56, gap * .92 / s.k.aspect[f"{s.id}/when{i}"]), .5, 0), *([(f"{s.id}/note{i}", ys[i] + up * (.58 + room + extra / 2), extra, 1.2, .7)] if extra else [])):
            m = Thing(name, (set_up(i) if "/when" in name else at[i]) + lag, x=float(np.clip(xs[i], cx - W / 2 + tall_ * s.k.aspect[name] / 2, cx + W / 2 - tall_ * s.k.aspect[name] / 2)) if "/note" in name else xs[i] + (0 if "/when" in name else side), y=y, z=z, h=tall_, how="slap" if fresh else "there", rz=r.uniform(-.04, .04), fibre=.5); s.things.append(m)
            def ride(item, now, m=m): x, y, a = moved(m.x, m.y, now); item.x += x - m.x; item.y += y - m.y; item.rz += a
            m.acts.append(ride)
        if fresh: s.sounds += [(at[i] - .4, "string", .6), (at[i] - .2, "slide", .4)]
    for i, q in enumerate(t.get("between") or []):
        k = q["after"]
        if k + 1 >= n: continue
        name = f"{s.id}/between{i}"; high = min(1.0, max(gap * .95, 2.4) / s.k.aspect[name]); due = max(s.when(q, .5), s.start + .3) if q.get("cue") else s.start - 9
        s.things.append(Thing(name, due, x=(xs[k] + xs[k + 1]) / 2, y=(ys[k] + ys[k + 1]) / 2 + .2 + high / 2, z=1.05, h=high, how="slap" if due > s.start else "there", rz=r.uniform(-.04, .04), fibre=.5))
    if turn is not None and at[turn] > s.start: s.sounds += [(broke, "rip", 1), (broke + .5, "thud", 1)]; s.jolts.append((broke + .5, 1.0))
    if beside:
        s.put(beside, -5.3, -.4, 6.6, z=.7, wmax=5.0, at=s.start + .06 if s.when(beside, 0) < s.start + 1.5 else None)
    new = [i for i in range(n) if at[i] > s.start] or [n - 1]; far = 16.8 if beside else 15.4; near = at[0] > s.start; s.cam(s.start, xs[0] + 2.6 if near else .1 if beside else 0, base + 1.9 if near else .1, 9.4 if near else far - .5, .20, -.06, .5)
    for i in new:
        if at[i] - .35 > s.shots[-1][0] + .5: s.cam(at[i] - .35, xs[i] * .62 + (1.4 if n == 1 else 0), ys[i] * .62 + .2, 10.4 if n == 1 else 12.4, .24, .05 * (-1) ** i, .8)
    rest = (.1 if beside else 0, .1, far)
    if n < many and not beside: reach = xs[-1] - left + 5.4; rest = (left - 1.9 + reach / 2, (base + max(ys)) / 2 + .5, float(np.clip(max(reach, (max(ys) - base + 3.6) * 1.7), 9.6, far)))   # the empty half waits outside the frame
    s.settle(*rest, .15, .04, .6, after=1.2); s.room = (cx, 3.9)
