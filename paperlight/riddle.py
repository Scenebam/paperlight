"""What the viewer is kept waiting for: a thing under a cover, and a question pinned up until it is answered."""
import copy
import math

import numpy as np

from acts import clamp, ease, out
from lens import Item

COVERS = {"paper": "bone", "envelope": "kraft", "black bar": None}
READ, GONE = 1.9, 2.5          # an answer is read, then the slip and the answer leave together
TOP, WIDE, TALL = .985, .47, .105   # the strip along the top edge, in parts of the frame


def words_of(t): return " ".join(str(t or "").split())


def tidy(plan, say, twin):
    """Follow every cover and every question through the plan, so each beat knows what is still hidden and still open."""
    hidden = {}; waiting = {}
    for b in plan["beats"]:
        for a in b.get("assets") or []:
            c = a.get("cover"); c = {"with": c} if isinstance(c, str) else c; q, o = b, a
            while o.get("same_as"):
                try: q, o = twin(plan, q, o)
                except (KeyError, StopIteration, SystemExit): break
            root = q["id"], o["id"]; before = hidden.get(root)
            if before: c = {**{k: v for k, v in before.items() if k in ("with", "label")}, **(c or {}), "was": True}
            if not c: a.pop("cover", None); continue
            if c.setdefault("with", "paper") not in COVERS: say(f"{b['id']}: no cover called {c['with']!r}; paper is used"); c["with"] = "paper"
            a["cover"] = c; hidden[root] = None if c.get("off_cue") else {**c, "by": b["id"]}
        b["open"] = [dict(q) for q in waiting.values()]; done = b.get("answer"); ask = b.get("question")
        if done:
            if done.get("to") in waiting: waiting.pop(done["to"])
            else: say(f"{b['id']}: answers {done.get('to')!r}, which no scene has asked; left out"); b.pop("answer")
        if ask:
            if not words_of(ask.get("text")) or not ask.get("id") or len(waiting) > 1: say(f"{b['id']}: this question has no words or id, or two are open already; left out: {ask}"); b.pop("question")
            else: free = [n for n in (0, 1) if n not in [q["spot"] for q in waiting.values()]]; ask["spot"] = free[0]; waiting[ask["id"]] = {k: ask[k] for k in ("id", "text", "spot")}
        if not b["open"]: b.pop("open")
    for (_, a), c in hidden.items():
        if c: say(f"{c['by']}: {a} is covered and never uncovered")
    for q in waiting.values(): say(f"the question {q['text']!r} is never answered")


def sheets(b, hash_of):
    """The papers these need, by name."""
    made = {}
    for a in b.get("assets") or []:
        c = a.get("cover")
        if not c: continue
        made[f"cover:{c['with']}"] = ("cover", {"with": c["with"]})
        if c.get("label"): made[f"cover/{hash_of(c['label'])}"] = ("strip", {"text": words_of(c["label"]), "size": 110, "face": "SpecialElite", "tint": "bone"})
    for q in [*(b.get("open") or []), *([b["question"]] if b.get("question") else [])]: made[f"ask/{hash_of(words_of(q['text']))}"] = ("strip", {"text": words_of(q["text"]), "size": 100, "face": "SpecialElite", "tint": "mustard"})
    if b.get("answer"): made[f"tell/{hash_of(words_of(b['answer']['text']))}"] = ("strip", {"text": words_of(b["answer"]["text"]), "size": 110, "tint": "bone"}); made["strike"] = ("strike", {})
    return made


def cover(s, a, hash_of):
    """A sheet over the thing, going wherever the thing goes: it can be lifted by a corner, and comes away when the story lets it."""
    c = a["cover"]; q = next((o for o in s.things if o.tex == s.tex(a)), None)
    if q is None: return
    bar = c["with"] == "black bar"; name = f"cover:{c['with']}"; label = f"cover/{hash_of(c['label'])}" if c.get("label") else None; off = s.when({"cue": c["off_cue"]}, 1.5) if c.get("off_cue") else None; peek = s.when({"cue": c["peek_cue"]}, 1.0) if c.get("peek_cue") else None; side = 1 if q.x > 0 else -1; k = s.k
    if off is not None: off = min(max(off, q.at + .7), s.end - 1.0)
    if peek is not None and off is not None and off < peek + 1.6: peek = None
    def f(t):
        i = q.item(t, k)
        if not i or off is not None and t > off + 1.5: return []
        w, h = (i.w * 1.06, i.h * .24) if bar else (i.w * 1.10 + .1, i.h * 1.08 + .1); u = ease((t - off) / 1.2) if off is not None else 0; up = q.z + .5
        p = Item(name, w=w, h=h, x=i.x, y=i.y + (i.h * .2 if bar else 0), z=max(i.z, .1) + .14 + 2 * abs((i.wave or (0,))[0]), rz=i.rz, rx=i.rx, ry=i.ry, fibre=.1 if bar else .7, gloss=.12 if bar else .04, grid=(60, 30)); made = [p]
        if bar and u: p.x += side * u * 17; p.z += .5 * math.sin(math.pi * u); p.rz += side * .25 * u
        elif u: m = w / 2; p.curl = ((side * (m - .1 - u * (w + 1.6)), 0, side, 0, .34, 3.5),); p.x -= side * ease((u - .8) / .2) * 3
        elif peek is not None and peek < t < peek + 1.5:   # one corner comes up, not far enough to be sure of what is there
            v = math.sin(math.pi * clamp((t - peek) / 1.5)) ** .7; d = math.sqrt(.5); far = (w + h) / 2 * d; reach = far - .02 - v * min(w, h) * .62; p.curl = ((side * d * reach, -d * reach, side * d, -d, .30, 2.6),)
        if label:
            lw = min(w * (.86 if not bar else .7), 6.5); lh = min(lw / k.aspect[label], h * (.6 if bar else .34)); lw = lh * k.aspect[label]; r = p.rz; n = Item(label, w=lw, h=lh, x=p.x, y=p.y, z=p.z + .05, rz=r, rx=p.rx, ry=p.ry, fibre=.4)
            if u and not bar: g = ease((t - off) / .55); n.x -= side * g * 1.2; n.y += g * 9; n.z += 1.5 * g; n.rz += side * .5 * g   # the label is pulled off first
            made.append(n)
        return made
    s.extra.append(f); q.covered = True
    if peek is not None: s.sounds += [(peek + .05, "flick", .6), (peek + 1.35, "tap", .5)]
    if off is not None:
        s.sounds.append((off, "slide" if bar else "unroll", .9)); w = q.h * k.aspect[q.tex]
        s.follow(off - .35, off + 1.5, q.x * .85, q.y * .7, max(q.h * 1.7, w * 1.25, 10))


def place(v, size, nx, ny, z):
    """The point of a flat sheet at height z that is seen at (nx, ny), and how much table one unit of nx is there (the frame is two of them wide)."""
    eye, to = np.array(v.eye, float), np.array(v.target, float); f = (to - eye) / np.linalg.norm(to - eye); up = np.array([math.sin(v.roll), math.cos(v.roll), 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); half = math.tan(math.radians(v.fov) / 2); asp = size[0] / size[1]
    at = lambda x, y: (lambda d: eye + d * (z - eye[2]) / d[2])(f + r * x * half * asp + u * y * half)
    p = at(nx, ny); return p[0], p[1], float(np.linalg.norm(at(nx + .01, ny) - at(nx - .01, ny)) / .02), math.atan2(*(at(nx + .1, ny) - at(nx - .1, ny))[1::-1])


def slips(s, hash_of):
    """The questions still open, kept along the top edge from scene to scene, and the answer laid over the one it settles."""
    b = s.b; ask, done = b.get("question"), b.get("answer"); held = [(q, -math.inf) for q in b.get("open") or []]; old = getattr(s.past[-1], "asked", {}) if s.past else {}; held = [(q, old.get(q["id"], -math.inf)) for q, _ in held]
    if ask: held.append((ask, min(s.when(ask, 1.0), s.end - .15)))
    s.asked = {q["id"]: at for q, at in held}
    if not held: return
    told = min(s.when(done, 1.0), s.end - 1.2) if done else None; k = s.k
    if ask: s.sounds += [(s.asked[ask["id"]] + .3, "tap", .7), (s.asked[ask["id"]] + .62, "pin", .7)]
    if done: s.sounds += [(told, "marker", .9), (told + .5, "slap", .9)]; s.jolts.append((told + .55, .35))
    end = lambda q: told + GONE if done and q["id"] == done["to"] else math.inf
    def share(t):
        """How much of the strip is in use: the picture makes room for it, and takes the room back."""
        return max(ease((t - at + .35) / .8) * (1 - ease((t - end(q)) / .7)) for q, at in held)
    def f(t):
        made = []; v = s.view(t)
        for q, at in held:
            if t < at or t > end(q) + .6: continue
            name = f"ask/{hash_of(words_of(q['text']))}"; into = out((t - at) / .55, 3); away = ease((t - end(q)) / .55) if end(q) < math.inf else 0; tall = min(TALL / v.aspect, WIDE / k.aspect[name]); wide = tall * k.aspect[name]; side = 1 if q["spot"] else -1   # parts of the frame's width
            nx = side * (1 - .03 - wide); ny = TOP - tall * v.aspect - .012 + (1 - into) * .5 + away * .5; z = 1.5; x, y, unit, tilt = place(v, (v.aspect, 1), nx, ny, z); big = 1 + .35 * (1 - into); w = 2 * wide * unit * big
            lean = tilt + side * .012 + .10 * (1 - into) * side; made.append(Item(name, w=w, h=w / k.aspect[name], x=x, y=y, z=z, rz=lean, rx=0, fibre=.45, order=6))
            if done and q["id"] == done["to"] and t >= told:
                made.append(Item("strike", w=w * .94, h=w * .94 / k.aspect["strike"], x=x, y=y, z=z + .04, rz=lean + .015, ink=True, wipe=clamp((t - told) / .35), order=6.1)); a = f"tell/{hash_of(words_of(done['text']))}"; g = t - told - .45
                if g > 0:
                    high = min(TALL / v.aspect * 1.15, WIDE / k.aspect[a]); wa = high * k.aspect[a]; n = 1 - clamp(g / .16); ax, ay, unit, _ = place(v, (v.aspect, 1), side * (1 - .035 - wa), ny - .055, z + .12); wa = 2 * wa * unit * (1 + .5 * n); made.append(Item(a, w=wa, h=wa / k.aspect[a], x=ax, y=ay, z=z + .12 + 1.2 * n, rz=tilt - side * .02 + .06 * n, fibre=.45, order=6.2))
        return made
    s.extra.append(f); s.strip = share


def lower(p, much):
    """The picture steps back and down a little, so the strip along the top covers nothing."""
    q = np.array(p, float); q[2] *= 1 + .15 * much; q[1] += .042 * q[2] * much; return q
