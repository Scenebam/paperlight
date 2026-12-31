"""Clear space around everything the story puts on the table: things touch only when the plan says they do."""
import numpy as np

import fit

TOUCH = ("pass", "send", "join", "part", "block", "wrap", "circle", "fly", "fall", "pile", "knock")   # a plan that asks for one of these wants the two together
SHOTS = ("hero", "collage", "reveal")
GAP, SIDE, TALL, LEAST = .15, 7.0, 4.3, .62


def meant(scene, verbs):
    """The pairs that are supposed to meet."""
    made = set()
    for a in verbs:
        if a["verb"] not in TOUCH: continue
        ids = [scene.tex(scene.assets[i]) for i in (a.get("from"), a.get("to"), a.get("what")) if i in scene.assets]; made |= {frozenset((p, q)) for p in ids for q in ids if p != q}
    return made


def cast(scene):
    """What the plan put on the table, but not what leaves with the sheet it lies on."""
    names = {scene.tex(a) for a in scene.assets.values()}; return [q for q in scene.things if q.tex in names and not q.leave and not getattr(q, "stroke", None)]


def over(a, b):
    """How far two outlines (x, y, w, h) run into each other, across and up; cutouts have a little empty paper at their corners."""
    return ((a[2] + b[2]) * .45 + GAP - abs(a[0] - b[0]), (a[3] + b[3]) * .45 + GAP - abs(a[1] - b[1]))


def solve(boxes, fixed, free, firm=(), most=(SIDE, TALL)):
    """Shift, and where there is no room shrink, until no two run into each other; the firm ones keep their size. boxes: for every thing its outline at each time, nan where it is not there."""
    n = len(boxes); move = np.zeros((n, 2)); size = np.ones(n); now = lambda k: np.column_stack([boxes[k][:, :2] + move[k], boxes[k][:, 2:] * size[k]])
    for _ in range(90):
        clear = True
        for i in range(n):
            for j in range(i + 1, n):
                if frozenset((i, j)) in free: continue
                a, b = now(i), now(j); ox, oy = over(a.T, b.T); bad = np.where(np.isfinite(ox) & (ox > .02) & (oy > .02))[0]
                if not len(bad): continue
                clear = False; t = bad[np.argmax(np.minimum(ox, oy)[bad])]; axis = 0 if ox[t] <= oy[t] * 1.3 else 1; need = (ox, oy)[axis][t]; s = 1 if b[t][axis] >= a[t][axis] else -1; loose = [k for k in (i, j) if not fixed[k]]; short = not loose
                for k in loose:
                    room = max(most[axis] - np.nanmin(now(k)[:, 2 + axis]) / 2, 0); at = boxes[k][t][axis]; to = float(np.clip(at + move[k][axis] + (s if k == j else -s) * need / len(loose), min(-room, at), max(room, at))); short |= abs(to - at - move[k][axis]) < need / len(loose) * .9; move[k][axis] = to - at
                if short:
                    for k in {i, j} - set(firm): size[k] = max(size[k] * .97, LEAST)
        if clear: break
    return move, size


def pairs(scene, things, verbs):
    met = meant(scene, verbs); return {frozenset((i, j)) for i, p in enumerate(things) for j, q in enumerate(things) if i < j and (p.tex == q.tex or frozenset((p.tex, q.tex)) in met)}


def settle(scene, verbs):
    """Before anything moves: every thing has a place of its own, and its caption and tape go there with it."""
    things = cast(scene)
    if scene.b["shot"] not in SHOTS or len(things) < 2: return
    heaps = {scene.tex(scene.assets[a["from"]]) for a in verbs if a["verb"] == "pile" and not a.get("to")}; wide = lambda q: q.h * scene.k.aspect[q.tex]
    struck = {scene.tex(scene.assets[a[k]]) for a in verbs if a["verb"] == "knock" for k in ("from", "to")}
    for q in things:   # a blow needs room to swing and room to skid
        if q.tex in struck:
            k = min(1, 3.9 / q.h, 5.0 / wide(q))
            for o in scene.things:
                if getattr(o, "on", None) is q: o.x, o.y, o.h = q.x + k * (o.x - q.x), q.y + k * (o.y - q.y), o.h * k
            q.h *= k
    move, size = solve([np.array([[q.x, q.y, max(wide(q), 3.8 + .55 * wide(q)) if q.tex in heaps else wide(q), q.h]]) for q in things], [False] * len(things), pairs(scene, things, [a for a in verbs if a["verb"] == "pile"]), most=fit.room(scene))   # even two that will meet start out apart
    for q, (dx, dy), k in zip(things, move, size):
        for o in scene.things:
            if getattr(o, "on", None) is q: o.x, o.y, o.h = q.x + dx + k * (o.x - q.x), q.y + dy + k * (o.y - q.y), o.h * k
        q.x += dx; q.y += dy; q.h *= k


def path(scene, q, ts):
    made = []
    for t in ts:
        i = q.item(t, scene.k) if t > q.at + .4 or q.how == "there" else None; made.append((i.x, i.y, abs(i.w), abs(i.h)) if i else (np.nan,) * 4)
    return np.array(made)


def keep(scene, verbs):
    """Once everything moves: what stands in the way of a movement stands aside for it from the start."""
    things = cast(scene)
    if scene.b["shot"] not in SHOTS or len(things) < 2 or not verbs: return
    ts = np.arange(scene.start + .3, scene.end, .2); boxes = [path(scene, q, ts) for q in things]
    for q, p in zip(things, boxes):
        for t0, t1 in getattr(q, "comes", ()): p[(ts > t0 - .1) & (ts < t1)] = np.nan   # on its way in it passes over the rest
    named = {scene.tex(scene.assets[i]) for a in verbs for i in (a.get("from"), a.get("to"), a.get("what")) if i in scene.assets}   # they are already where the movement expects them
    move, size = solve(boxes, [q.tex in named for q in things], pairs(scene, things, verbs), [n for n, q in enumerate(things) if any(a["verb"] == "wrap" and scene.tex(scene.assets[a["from"]]) == q.tex for a in verbs)], most=fit.room(scene))   # a wrapper made smaller would no longer cover what it wraps
    for q, (dx, dy), k in zip(things, move, size):
        if abs(dx) + abs(dy) < .02 and k > .995: continue
        def aside(i, t, dx=dx, dy=dy, k=k): i.x += dx; i.y += dy; i.w *= k; i.h *= k
        q.acts.insert(0, aside)


def spot(scene, w, h, at, x, y):
    """Where words can go without covering anything, as near as possible to where they were going."""
    ts = np.arange(at + .2, max(scene.end, at + .5), .3); lie = [p for p in (path(scene, q, ts) for q in cast(scene)) if np.isfinite(p).any()]
    def cost(c):
        hid = 0
        for p in lie:
            ox, oy = over(np.array([[c[0]], [c[1]], [w / .9], [h / .9]]), p.T); hid = max(hid, float(np.nanmax(np.clip(ox, 0, w) * np.clip(oy, 0, h))))
        return hid + .12 * abs(c[0] - x) + .2 * abs(c[1] - y)
    side, tall = fit.room(scene); low, high = (-3.6, 3.9) if tall == TALL else (.7 - tall, tall - .4); room = max(side - w / 2, 0); return min([(x, y), *((float(a), float(b)) for a in np.linspace(-room, room, 13) for b in np.linspace(low, high, 11 if tall == TALL else 21))], key=cost)
