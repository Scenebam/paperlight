"""One number that does not stay the same: a pad with the figure printed large. A higher one is laid on top; when it falls, the sheet is ripped away and the lower one is what was under it."""
import math
import random

import stock
from acts import clamp, ease

MOST = 6
STEP = 1.0   # the least time between two figures, so each is read


def check(plan):
    for b in plan["beats"]:
        if b.get("shot") != "figure": continue
        p = (b.get("figure") or {}).get("steps") or []
        if not 2 <= len(p) <= MOST: raise SystemExit(f"{b['id']}: a figure needs from two to {MOST} steps")
        if any(isinstance(q.get("value"), bool) or not isinstance(q.get("value"), (int, float)) or q["value"] < 0 for q in p): raise SystemExit(f"{b['id']}: every step of a figure needs a value of 0 or more")
        early = [bool(q.get("cue")) for q in p]
        if early != sorted(early): raise SystemExit(f"{b['id']}: a step with no cue is one from before the beat, so it cannot follow one that is said in it")


def falls(steps, i): return i > 0 and steps[i]["value"] < steps[i - 1]["value"]


def shown(f, q):
    if q.get("display"): return q["display"]
    unit = f.get("unit") or ""; n = f"{q['value']:,}"; return unit + n if len(unit) == 1 else f"{n} {unit}".strip()


def sheets(b):
    f = b["figure"]; p = f["steps"]
    return {f"{b['id']}/leaf{i}": ("leaf", {"text": shown(f, q), "label": f.get("label") or "", "when": str(q.get("when") or ""), "source": f.get("source") or "", "red": falls(p, i), "torn": i + 1 < len(p) and falls(p, i + 1)}) for i, q in enumerate(p)}


def leaf(a, seed=0):
    w, h = 1500, 860; big = stock.fit(a["text"], "AbrilFatface", w - 190, 330); small, typed, foot = stock.fit(a["label"], "LibreCaslonText-Bold", w - 200, 84), stock.fit(a["when"], "SpecialElite", w - 200, 76), stock.font("LibreCaslonText-Regular", 30)
    plain = lambda d: (d.text((w / 2, 112), a["label"], fill=255, font=small, anchor="mm"), d.line((100, 186, w - 100, 186), fill=255, width=5), d.text((w / 2, h - 104), a["when"], fill=255, font=typed, anchor="mm"), a["source"] and d.text((w - 60, h - 30), f"Source: {a['source']}"[:90], fill=230, font=foot, anchor="rs"))
    c = stock.mark(stock.paper(w, h, "bone", seed, .8), stock.letters(w, h, plain), stock.INK, .92, seed)
    c = stock.mark(c, stock.letters(w, h, lambda d: d.text((w / 2, 455), a["text"], fill=255, font=big, anchor="mm")), stock.RED if a["red"] else stock.INK, .96, seed)
    return stock.tear(c, seed, "tblr", .8)


def times(steps, said, start):
    """When each figure lands. Ones said in a rush still land one by one."""
    at = []
    for q in steps: at.append(start - 9 if not q.get("cue") else max(said(q), start + .5, *(a + STEP for a in at[-1:])))
    return at


def draw(s):
    """The `figure` shot. `s` is the scene."""
    f = s.b["figure"]; steps = f["steps"]; n = len(steps); s.table(panel=True, litter=1); beside = next(iter(s.assets.values()), None); r = random.Random(s.seed)
    at = times(steps, lambda q: s.when(q, 1.0), s.start); cx, cy, H = (2.7, -1.0, 5.0) if beside else (0, -1.0, 5.7); k = s.k.aspect[f"{s.id}/leaf0"]; H = min(H, 9.6 / k); W = H * k
    small = min(1.75, (W + .6) / max(n - 1, 3) / k * .96); gap = small * k * 1.05; row = lambda i: (cx - W / 2 + small * k / 2 + i * gap, cy + H / 2 + .5 + small / 2)
    for i, q in enumerate(steps):
        name = f"{s.id}/leaf{i}"; fresh = at[i] > s.start; end = at[i + 1] if i + 1 < n else None; x, y = row(i); tilt = r.uniform(-.035, .035); past = end is not None and end <= s.start
        kept = lambda t, how: s.Thing(name, t, x=x, y=y, z=.5 + .04 * i, h=small, how=how, rz=tilt, fibre=.5)
        if past: s.things.append(kept(s.start - 9, "there"))
        else:
            drop = i and falls(steps, i); m = s.Thing(name, at[i] - (.3 if drop and fresh else 0), x=cx, y=cy, z=.7 + .02 * i, h=H, how="there" if drop or not fresh else "slap", rz=tilt, fibre=.6)
            if drop and fresh: m.born = at[i] - .3   # it was lying underneath
            s.things.append(m)
            if end and falls(steps, i + 1):
                m.broken = end; m.gone = end + 1.6; m.z += .3; m.acts.append(lambda it, t, end=end: (setattr(it, "y", it.y - 11 * clamp((t - end - .25) / 1.1) ** 2), setattr(it, "z", it.z + .8 * clamp((t - end) / .5)))); s.sounds += [(end, "rip", 1), (end + .9, "slide", .5)]; s.jolts.append((end, .9))
                s.things.append(kept(end + 1.0, "slap"))
            elif end:
                def away(it, t, end=end, x=x, y=y, m=m):
                    u = ease((t - end + .55) / .8); it.x += (x - m.x) * u; it.y += (y - m.y) * u; g = 1 + (small / H - 1) * u; it.w *= g; it.h *= g; it.z += 1.1 * math.sin(math.pi * u) - .2 * u
                m.acts.append(away); s.sounds.append((end - .45, "slide", .6))
        if past or end:
            t = s.start - 9 if past else end + (1.0 if falls(steps, i + 1) else .3); s.pin(x, y + small * .42, t, z=.62 + .04 * i)
    if beside: s.put(beside, -5.2, -.5, 6.8, z=.7, wmax=5.2, at=s.start + .06 if s.when(beside, 0) < s.start + 1.5 else None)
    far = 16.4 if beside else 14.6; mid = .1 if beside else 0; s.cam(s.start, mid, .1, far - .4, .20, -.06, .6)
    for i in range(n):
        if i and at[i] > s.start and at[i] - .4 > s.shots[-1][0] + .5: s.cam(at[i] - .4, cx * .8, cy * .5, 11.8, .24, .05 * (-1) ** i, .8)
    s.settle(mid, .2, far, .14, .04, .6, after=1.3); s.room = (cx, 4.0)
