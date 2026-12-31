"""Named money movements on a pinned paper board."""
import math
from collections import defaultdict
from dataclasses import dataclass, field

import fit
import numpy as np

import money
from acts import clamp, ease
from lens import Item, tube

MONEY_TRAVEL_SHOTS = {
    "relay": {"does": "Follow money through a chain of custody, optionally taking a cut off to a named side slip.",
              "fields": {"stops": "2–6 stops in travel order; each may have a cut (side slip)", "edges": "optional from/to stop ids forming one chain through all stops; each may have a cue"}},
    "split": {"does": "Fan one pile of money out to named recipients; their amounts stamp down as the streams arrive.",
              "fields": {"source": "one stop", "targets": "2–6 stops; give values for visibly proportional streams of the same unit"}},
    "gather": {"does": "Bring money from named sources together into a growing destination pile.",
               "fields": {"sources": "2–6 stops", "target": "one stop"}},
    "loop": {"does": "Circulate money around a closed ring of named stops, optionally siphoning part off.",
             "fields": {"stops": "2–5 stops in circulation order", "cycles": "positive integer; defaults to 2", "leak": "optional side slip with a from stop id"}},
}
STOP = {"id": "unique stop id", "label": "required name shown on screen", "kind": "optional money_kinds entry",
        "asset": "optional asset id or subject; takes precedence over kind", "value": "optional nonnegative amount",
        "display": "optional exact wording for the amount", "unit": "optional cash currency or named token",
        "cue": "optional words from narration; relay/loop depart on the payer's cue, split/gather use the branch stop's cue"}
SIDE = {k: STOP[k] for k in ("label", "value", "display", "cue")}
FIRST, FLIGHT, GAP, READ = .85, .86, .087, 1.3


def tidy(b):
    """Normalize the public shot shape before supplying and resolving stop pictures."""
    shot = b["shot"]

    def fail(why):
        raise SystemExit(f"{b['id']}: {shot} {why}")

    def words(q, keys):
        if not isinstance(q, dict): fail("needs a record for each stop or side slip")
        for k in keys:
            if k == "value" or q.get(k) is None: continue
            if not isinstance(q[k], str): fail(f"needs text for {k}")
            q[k] = q[k].strip()
        v = q.get("value")
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1e308):
            fail("needs a finite, nonnegative value")
        if not q.get("label"): fail("needs a label on every stop and side slip")
        return q

    f = b.get(shot)
    if not isinstance(f, dict): fail(f"needs a {shot} record")
    key = {"split": "targets", "gather": "sources"}.get(shot, "stops")
    row = f.get(key)
    limit = 5 if shot == "loop" else 6
    if not isinstance(row, list) or not 2 <= len(row) <= limit: fail(f"needs 2–{limit} {key}")
    main = {"split": "source", "gather": "target"}.get(shot)
    nodes = [words(q, STOP) for q in ([f.get(main)] if main else []) + row]
    ids = {q.get("id"): q for q in nodes}
    if len(ids) != len(nodes) or not all(ids): fail("needs unique, nonempty stop ids")
    if shot == "relay" and f.get("edges") is not None:
        edges = f["edges"]
        if not isinstance(edges, list) or len(edges) != len(row) - 1: fail("edges must form one chain through all stops")
        next_ = {}; incoming = set()
        for e in edges:
            if not isinstance(e, dict) or any(not isinstance(e.get(k), str) or e[k] not in ids for k in ("from", "to")):
                fail("edges must name existing from/to stop ids")
            a, z = e["from"], e["to"]
            if a in next_ or z in incoming: fail("edges must form one chain through all stops")
            if e.get("cue") is not None and not isinstance(e["cue"], str): fail("needs text for an edge cue")
            next_[a] = e; incoming.add(z)
        start = next(iter(ids.keys() - incoming)); row = [ids[start]]; chain = []
        while row[-1]["id"] in next_ and len(row) < len(nodes):
            e = next_[row[-1]["id"]]; chain.append(e); row.append(ids[e["to"]])
        if len({q["id"] for q in row}) != len(nodes): fail("edges must form one chain through all stops")
        f[key] = nodes = row; f["edges"] = chain
    if shot == "relay":
        for q in nodes:
            if q.get("cut") is not None: words(q["cut"], SIDE)
    if shot == "loop":
        cycles = f.setdefault("cycles", 2)
        if isinstance(cycles, bool) or not isinstance(cycles, int) or cycles < 1: fail("needs a positive integer number of cycles")
        if f.get("leak") is not None:
            leak = words(f["leak"], SIDE)
            if not isinstance(leak.get("from"), str) or leak["from"] not in ids: fail("leak must name an existing from stop")
    return nodes


def nodes(b):
    f = b[b["shot"]]
    if b["shot"] == "split": return [f["source"], *f["targets"]]
    if b["shot"] == "gather": return [f["target"], *f["sources"]]
    return f["stops"]


def resolve(b, ids):
    for q in nodes(b):
        if q.get("asset") and q["asset"] not in ids:
            raise SystemExit(f"{b['id']}: no asset {q['asset']!r} for money stop {q['id']!r}")
        q["asset"] = ids.get(q.get("asset")); q["unit"] = money.plain(q["unit"]) if q.get("unit") is not None else None


def pockets(b):
    f = b[b["shot"]]
    if b["shot"] == "relay": return {i: q["cut"] for i, q in enumerate(nodes(b)) if q.get("cut") is not None}
    if b["shot"] == "loop" and f.get("leak") is not None:
        return {next(i for i, q in enumerate(nodes(b)) if q["id"] == f["leak"]["from"]): f["leak"]}
    return {}


def stop_name(b, i):
    return f"{b['id']}/travel/{i}"


def display(q, unit):
    if q.get("display"): return q["display"]
    if q.get("value") is None: return None
    n = f"{q['value']:,}"
    return n + " " + unit if unit else "$" + n


def units(b):
    """The unit actually carried in each lane; an unspecified stop inherits from its lane."""
    ns = nodes(b); given = [q.get("unit") for q in ns]
    if b["shot"] in ("split", "gather"): return [u if u is not None else given[0] or "" for u in given]
    last = next((u for u in given if u is not None), "")
    result = []
    for u in given:
        if u is not None: last = u
        result.append(last)
    return result


def sheets(b):
    us = units(b); ns = nodes(b)
    jobs = {money.sheet(u): ("coin", {"unit": u}) for u in us if money.sheet(u) != "note"}
    for i, q, u in [(i, q, us[i]) for i, q in enumerate(ns)] + [(len(ns) + i, q, us[i]) for i, q in pockets(b).items()]:
        name = stop_name(b, i)
        jobs[name] = ("account", {"name": q["label"], "amount": None})
        amount = display(q, u)
        if amount: jobs[name + "/amount"] = ("strip", {"text": amount, "size": 125, "tint": "mustard"})
    return jobs


@dataclass
class Piece:
    stop: int
    unit: str
    legs: list = field(default_factory=list)


def score(b, when, start):
    """One timetable for the scene and narration. Each piece leaves one pile and joins the next."""
    kind = b["shot"]; f = b[kind]; ns = nodes(b); n = len(ns); us = units(b); side = pockets(b)
    pieces, runs, landed, piles = [], [], {}, defaultdict(list)

    def fill(i, unit, count):
        made = [Piece(i, unit) for _ in range(count)]
        pieces.extend(made); piles[i].extend(made)
        return made

    def transfer(a, z, batch, at):
        if not batch: return at
        runs.append((a, z, at))
        for j, p in enumerate(batch):
            begin = at + j * GAP
            p.legs.append((begin, begin + FLIGHT, a, z, us[a] if kind in ("relay", "loop") else p.unit))
            piles[a].remove(p); piles[z].append(p)
        end = at + (len(batch) - 1) * GAP + FLIGHT
        landed[z] = end
        return end

    if kind in ("split", "gather"):
        largest = {u: max((q.get("value") or 0 for q, k in zip(ns[1:], us[1:]) if k == u), default=0) for u in us[1:]}
        counts = [0 if q.get("value") == 0 else max(1, round(8 * (q["value"] / largest[u]))) if q.get("value") else 4 for q, u in zip(ns[1:], us[1:])]
        branches = [(i, fill(0 if kind == "split" else i, us[i], count)) for i, count in enumerate(counts, 1)]
        for i, batch in sorted(branches, key=lambda p: when(ns[p[0]], FIRST + .23 * (p[0] - 1))):
            at = max(start + FIRST, when(ns[i], FIRST + .23 * (i - 1)))
            a, z = (0, i) if kind == "split" else (i, 0)
            if kind == "gather" and z in landed: at = max(at, landed[z] - FLIGHT + GAP)
            transfer(a, z, batch, at)
    else:
        fill(0, us[0], 0 if ns[0].get("value") == 0 else 9)
        at = start + FIRST; taken = set(); edges = f.get("edges") or []
        order = [(i, (i + 1) % n) for i in range(n if kind == "loop" else n - 1)]
        for cycle in range(f.get("cycles", 2) if kind == "loop" else 1):
            for i, j in order + ([(n - 1, None)] if kind == "relay" else []):
                edge = edges[i] if i < len(edges) and edges[i].get("cue") else ns[i]
                cue = when(edge, FIRST) if not cycle else start
                q = side.get(i)
                if q is not None and i not in taken:
                    taken.add(i)
                    value, total = q.get("value"), ns[i].get("value")
                    left = len(piles[i]); k = round(left * min(value / total, 1)) if value is not None and total else 2
                    if value != 0 and left > 1:
                        end = transfer(i, n + i, piles[i][-min(left - 1, max(1, k)):], max(landed.get(i, at), when(q, FIRST)))
                        at = end + .08
                if j is not None:
                    at = transfer(i, j, piles[i][::-1], max(at, cue)) + .10
    return pieces, runs, landed


def finish(b, when, start):
    _, _, landed = score(b, when, start)
    return max(landed.values(), default=start + FIRST) + READ


@dataclass
class Site:
    pin: tuple
    outward: tuple

    def offset(self, out, side=0):
        x, y = self.pin; u, v = self.outward
        return x + u * out + v * side, y + v * out - u * side


def layout(b):
    n = len(nodes(b)); side = pockets(b); kind = b["shot"]
    if kind in ("split", "gather"):
        sign = 1 if kind == "split" else -1
        sites = [Site((-4.7 * sign, 0), (-sign, 0))]
        for i in range(n - 1):
            row = 1 if i % 2 == 0 else -1
            x = -1.75 + 3.65 * (i // 2)
            sites.append(Site((x * sign, row * 2.12), (0, row)))
    else:
        upper = (n + 1) // 2; pitch = 4.65
        sites = []
        for i in range(n):
            top = i < upper
            col = i if top else n - 1 - i
            x = pitch * (col - (upper - 1) / 2) - (.75 if side else 0)
            sites.append(Site((x, 1.85 if top else -1.85), (0, 1 if top else -1)))
    made = dict(enumerate(sites)) | {n + i: Site((sites[i].pin[0] + 2.36, sites[i].pin[1] + sites[i].outward[1] * .6), sites[i].outward) for i in side}
    return {i: Site((q.pin[1] * 1.12, -q.pin[0] * (1.52 if side else 1.18)), (q.outward[1], -q.outward[0])) for i, q in made.items()} if fit.upright(b) else made   # an upright frame reads down, not across


def route(a, b, bend, t):
    """A slight bow in the thread; two links round a two-stop loop are distinct arcs."""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
    arc = bend * 4 * t * (1 - t)
    return a[0] + dx * t - dy / d * arc, a[1] + dy * t + dx / d * arc


def draw(s):
    b = s.b; ns = nodes(b); n = len(ns); sites = layout(b)
    pieces, runs, landed = score(b, s.when, s.start)
    s.table(panel=False, litter=0); s.labels = []
    side = pockets(b)
    for i, q in list(enumerate(ns)) + [(n + i, q) for i, q in side.items()]:
        place = sites[i]; name = stop_name(b, i); picture = s.assets.get(q.get("asset"))
        a = s.start + .12 + .03 * (i % 4)
        s.pin(*place.pin, s.start - .18, z=.41)
        if picture:
            x, y = place.offset(1.35, .96 if not place.outward[0] else .98)
            s.put(picture, x, y, 1.5, at=s.start - .5, how="drop", rz=0, wmax=1.65)
        if place.outward[0]: x, y = place.offset(1.12, -.68)
        else: x, y = place.offset(1.05, -.63) if picture else place.offset(1.12)
        wide = 1.24 if picture and not place.outward[0] else 1.69 if i >= n else 2.02
        label = s.Thing(name, a, x=x, y=y, z=.30, h=min(.72 if i >= n else .74, wide / s.k.aspect[name]), how="there", fibre=.54)
        def slap(it, t, a=a):
            k = 1 - ease((t - a + .26) / .39)
            it.z += .39 * k; it.rx += .19 * k
        label.acts.append(slap)
        s.things.append(label); s.labels.append(label)
        s.sounds.append((a + .13, "slap", .28))
        tex = name + "/amount"
        if tex in s.k.aspect:
            if place.outward[0]: ax, ay = x, y + place.outward[0] * .75
            else: ax, ay = x, y + place.outward[1] * .71
            if i in landed: at = landed[i]
            else: at = a
            amount = s.Thing(tex, at, x=ax, y=ay, z=.31, h=min(.52, wide / s.k.aspect[tex]), how="there", fibre=.6)
            amount.born = at; s.things.append(amount); s.labels.append(amount)
            if i in landed: s.sounds.append((at, "stamp", .32))
    bow = lambda a, z: 1.0 if b["shot"] == "loop" and n == 2 and z < n else 0
    shown = set()
    for a, z, at in runs:
        if (a, z) not in shown:
            shown.add((a, z))
            line = [(*route(sites[a].pin, sites[z].pin, bow(a, z), t), .43 - .19 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 25)]
            mesh = tube(line, .028)
            s.extra.append(lambda t, at=at, mesh=mesh: [Item("thread", mesh=mesh, fibre=0, gloss=.05, order=3)] if t >= at else [])
            s.sounds.append((at, "string", .42))
        s.sounds.extend([(at + .15, "whoosh", .32), (at + FLIGHT, "flick", .38)])

    slots = defaultdict(dict)
    for j, p in enumerate(pieces):
        for i in dict.fromkeys((p.stop, *(leg[3] for leg in p.legs))): slots[i][j] = len(slots[i])

    def bank(i, j):
        k = slots[i][j]
        x, y = sites[i].offset(.03 - .13 * (k % 3), .76 + .1 * (k % 2))
        return x, y, .18 + .026 * k

    def bills(t):
        out = []
        for j, p in enumerate(pieces):
            pos = p.stop; u = p.unit; x, y, z = bank(pos, j); flip = 0
            for at, end, a, dest, unit in p.legs:
                if t < at: break
                pos = dest; u = unit
                if t >= end:
                    x, y, z = bank(pos, j)
                    continue
                progress = clamp((t - at) / FLIGHT); k = .65 * ease(progress) + .35 * progress
                flip = math.sin(math.pi * progress); x, y = route(sites[a].pin, sites[dest].pin, bow(a, dest), k)
                ox, oy, oz = bank(a, j); dx, dy, dz = bank(dest, j)
                v0, v1 = (1 - progress) ** 4, progress ** 4
                x += (ox - sites[a].pin[0]) * v0 + (dx - sites[dest].pin[0]) * v1
                y += (oy - sites[a].pin[1]) * v0 + (dy - sites[dest].pin[1]) * v1
                z = oz + (dz - oz) * k + 1.18 * flip
                break
            tex = money.sheet(u); az = .09 * math.sin(j * 2.2) + .39 * flip * math.cos(j + 5 * t)
            look = dict(x=x, y=y, z=z, rz=az, rx=.5 * flip * math.sin(j + 8 * t), ry=.43 * flip * math.cos(j + 6 * t), order=2 if flip else 0)
            if tex == "note": out.append(Item(tex, w=min(.88, .52 * s.k.aspect[tex]), h=.52, wave=(.012 + .08 * flip, 1.7, .8, j + 9 * t * flip), grid=(12, 5), fibre=.2, gloss=.07, **look))
            else: out.append(Item(tex, w=.56, h=.56, fibre=0, gloss=.35, grid=(4, 4), **look))
        return out

    s.extra.append(bills)
    s.cam(s.start, 0, -.15, 18.8, .07, -.025, .45)
    s.cam(s.end, 0, -.05, 17.9, .105, .02, .55, hold=False)
    s.room = (0, 5.0); s.stacked = fit.tall(s)
