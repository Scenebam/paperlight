#!/usr/bin/env python3
"""scene plan in, narrated film out:  film.py plan.json out.mp4 --art DIR [--voice alba] [--size 1920x1080] [--still 3.2,8]"""
import argparse
import json
import math
import multiprocessing as mp
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

os.environ["LP_NUM_THREADS"] = "1"; os.environ["OMP_NUM_THREADS"] = "1"; os.environ["OPENBLAS_NUM_THREADS"] = "1"
import cv2
import numpy as np

import acts
import art
import chart
import cases
import counters
import figure
import frame
import life
import money
import move
import riddle
import scenery
import settings
import stock
import tally as tallies
import travel
import dressing
import weather
import wonders
from direct import clamp, looks, scenes, hash_of, out, smooth
from lens import Item, Lens, lathe, look
from voice import mix, narrate

cv2.setNumThreads(1)
FPS = int(os.environ.get("PAPERLIGHT_FPS", 24))   # half of it, still steady, when a long film would otherwise run out of time
CUT = .62   # how long a page takes to leave
LEAVES = {"tear": ("rip", CUT), "turn": ("turn", CUT), "return": ("back", .7), "later": ("days", 1.0), "cut": ("strips", .72), "carry": ("turn", CUT), "shatter": ("shatter", 1.0), "flip": ("tiles", .95), "fold": ("fold", .85), "drain": ("drain", .95)}   # how the beat is entered: what the page before it does, and for how long
LAND = .4    # how long a carried thing takes to settle once the page is gone


def bake(job):
    """Every sheet is made once, before filming."""
    folder, name, kind, a = job; seed = hash_of(name) % 100000; extra = None; extras = []
    if kind == "ground": img = stock.tear(stock.paper(2300, 1650, a["tint"], seed), seed, "lr")
    elif kind == "panel": img = stock.tear(stock.paper(1250, 1500, a["tint"], seed, .8), seed, "tblr", 1.2)
    elif kind == "scrap": img = stock.tear(stock.paper(520, 420, a["tint"], seed, .5), seed, "tblr", 1.7)
    elif kind == "half": img = halves(a["tint"], a["side"])
    elif kind == "picture":
        most = a.get("most", 1250); first = stock.lift(a["path"], most, a.get("clear", False)); cut = lambda q: stock.trimmed(q, seed, a["medium"], a.get("border")); more = {}
        if a.get("before"):
            old = stock.lift(a["before"], most, a.get("clear", False)); left, piece = stock.undone(old, first); sheets = stock.around(old, left, *([] if piece is None else [piece])); first = sheets[0]; more = {"after": cut(sheets[1])}
            if piece is not None: more["off"] = cut(sheets[2])
        elif a.get("poses"): moved = [stock.lift(p, most, a.get("clear", False)) for p in a["poses"]]; first, *rest = stock.around(first, *([stock.within(q, *first.shape[1::-1]) for q in moved] if a.get("whole") else stock.posed(first, moved))); more = {i: cut(q) for i, q in enumerate(rest, 1)}
        else: first, *rest = stock.around(first, *(move.stirred(first) if most > 420 and not a.get("real") else [])); more = {i: cut(q) for i, q in enumerate(rest, 1)}
        img = cut(first)
        for k, q in more.items():
            ys, xs = np.where(q[..., 3] > 128); keep(folder, f"{name}~{k}", q); extras.append((f"{name}~{k}", q.shape[1] / q.shape[0], (float(xs.mean() / q.shape[1]), float(ys.mean() / q.shape[0])) if k == "off" else None))
    elif kind == "print":
        p = cv2.imread(a.get("before") or a["path"]); k = 1150 / max(p.shape[:2]); h, w = round(p.shape[0] * k), round(p.shape[1] * k)
        def printed(path): sheet = stock.paper(w + 90, h + 90, "bone", seed, .7); sheet[45:45 + h, 45:45 + w] *= stock.cover(cv2.imread(path)[..., ::-1], w, h).astype("f4") / 255; return stock.tear(sheet, seed, "b", .7)
        img = printed(a.get("before") or a["path"])
        if a.get("before"): keep(folder, f"{name}~after", printed(a["path"])); extras.append((f"{name}~after", img.shape[1] / img.shape[0], None))
    elif kind == "record":
        c, extra = stock.record(a["title"], a.get("lines") or [], a.get("key_line") or "", seed); img = stock.tear(c, seed, "b", .8)
    elif kind == "map":
        s = stock.Atlas(a["stops"], pad=a.get("pad", .24)); ways = art.streets(s, a["folder"]) if s.close else None
        if s.close and not ways: print("The street survey could not be reached; using the wider map", file=sys.stderr); s = stock.Atlas([*a["stops"], {"lat": a["stops"][0]["lat"] + 3, "lon": a["stops"][0]["lon"] + 6}]); s.at = s.at[:-1]
        extra = [s.spot(*p) for p in a["points"]] if a.get("points") else s.at; img = stock.tear(stock.street_plan(s, ways, seed) if ways else s.draw(cv2.imread(str(stock.SCANS / "relief.jpg"))[..., ::-1], cv2.imread(str(stock.SCANS / "land.png"), 0), seed), seed, "tblr", .5)
    elif kind == "letter": img = stock.clipping(a["ch"], seed)
    elif kind == "stamp": img = stock.docket(a["text"], seed=seed)
    elif kind == "caption": img = stock.caption(a["text"], seed, **{k: a[k] for k in ("face", "tint") if k in a})
    elif kind == "cover": img = stock.hiding(a["with"], seed)
    elif kind == "strip": img = stock.strip(a["text"], seed, a.get("face", "AbrilFatface"), a.get("tint", "bone"), a.get("ink", stock.INK), a.get("size", 170), a.get("over"))
    elif kind == "account": img = stock.account(a["name"], a["amount"], seed)
    elif kind == "ring":
        w, h = 1000, 260; t = np.linspace(-.25, 1.06, 700) * 2 * np.pi + math.pi * .95
        img = stock.pen(np.stack([w / 2 + (w * .46 + 6 * np.sin(t * .5)) * np.cos(t), h / 2 + (h * .38 + 8 * np.sin(t * .7)) * np.sin(t)], 1), w, h, 13, seed=seed)
    elif kind == "strike": x = np.linspace(20, 980, 300); img = stock.pen(np.stack([x, 60 + 9 * np.sin(x / 210) - .02 * x], 1), 1000, 110, 15, seed=seed)
    elif kind == "litter": img = stock.ephemera(a["kind"], seed + len(a["words"]), a["words"], a["stops"])
    elif kind == "leaf": img = figure.leaf(a, seed)
    elif kind == "vessel":
        made = [stock.trimmed(money.vessel(a["kind"], a["units"], 3, v).astype("f4") / 255, seed, "photo", 0) for v in a.get("levels") or [1.0]]; img = made[0]
        for k, q in enumerate(made[1:], 1): keep(folder, f"{name}~{k}", q); extras.append((f"{name}~{k}", q.shape[1] / q.shape[0], None))
    elif kind == "coin": img = money.coin(a["unit"], seed)
    elif kind == "graph": img = stock.tear(chart.paper(a["source"], seed), seed, "tblr", .6)
    elif kind == "tally-board": img = tallies.board(a, seed)
    elif kind == "tally-tile": img = tallies.tile(a, seed)
    elif kind == "tally-wedge": img = tallies.wedge(a, seed)
    elif kind == "tally-stock": img = tallies.solid_stock(a, seed)
    elif kind == "tally-dial": img = tallies.dial_paper(a, seed)
    elif kind in counters.PAPERS: img = counters.PAPERS[kind](a, seed)
    elif kind in cases.PAPERS: img = cases.PAPERS[kind](a, seed)
    elif kind == "weather": img = weather.bake(a["of"], seed)
    elif kind == "dress": img = dressing.bake(a, seed)
    elif kind == "dress-light": img = dressing.light(a["of"], seed)
    elif kind == "dress-bit": img = dressing.bit(a["of"], seed)
    elif kind == "place": img = scenery.bake(name, a["words"])
    elif kind == "tape": img = stock.tape(seed)
    elif kind == "flat": img = np.full((16, 16, 4), (*a["c"], 255), "u1")
    elif kind == "thread":
        x, y = np.meshgrid(np.arange(64), np.arange(64)); s = .55 + .45 * np.abs(np.sin((x + y) * np.pi / 16)); img = stock.pack(s[..., None] * np.array([.66, .07, .06], "f4"), np.ones((64, 64)))
    elif kind == "wood": img = stock.pack(stock.scan("wood", 1500, 2700) * .62, np.ones((1500, 2700)))
    elif kind == "fibre": img = np.dstack([cv2.imread(str(stock.SCANS / "fibre.jpg"))[..., ::-1], np.full((2048, 2048), 255, "u1")])
    if a.get("torn"):
        for s, q in zip("lr", split(more["after"] if kind == "picture" and a.get("before") else printed(a["path"]) if kind == "print" and a.get("before") else img, seed)): keep(folder, f"{name}~torn-{s}", q); extras.append((f"{name}~torn-{s}", q.shape[1] / q.shape[0], None))
    keep(folder, name, img); return [(name, img.shape[1] / img.shape[0], extra), *extras]


def keep(folder, name, img): to = Path(folder) / (safe(name) + ".npy"); to.unlink(missing_ok=True); np.save(to, img)


def split(img, seed):
    """One finished thing, ripped through from top to bottom."""
    h, w = img.shape[:2]; line = w * .5 + w * .05 * stock.noise(h, 4, h / 5, seed + 2, 6)[:, 1:2] + .10 * w * (np.arange(h)[:, None] / h - .5); d = np.arange(w)[None] - line; made = []
    for s in (-1, 1):
        q = d * s + 2.5 * stock.noise(h, w, 9, seed + s, 2); k = np.clip((q - (13 if s < 0 else 4) - 4 * stock.noise(h, w, 30, seed + 8 + s, 3)) / 2, 0, 1)[..., None]
        made.append(np.dstack([(np.array([232, 226, 214]) * (1 - k) + img[..., :3] * k).astype("u1"), (img[..., 3] * np.clip(q, 0, 1)).astype("u1")]))
    return made


def halves(tint, side):
    """Both halves of one sheet, ripped along the same line."""
    whole = stock.paper(1500, 1700, tint, 77); w = 1500; rip = 105 + 34 * stock.noise(1700, 4, 260, 31, 6)[:, 1]
    x = np.arange(w)[None]; d = (w - rip[:, None] - x) if side == "l" else (x - (190 - rip[:, None]) - 10); core = d + 3 * stock.noise(1700, w, 9, 5, 2); k = np.clip((core - (19 if side == "l" else 7) - 6 * stock.noise(1700, w, 40, 6, 4)) / 2, 0, 1)[..., None]
    return stock.pack(np.array([.95, .92, .87], "f4") * (1 - k) + whole * k, np.clip(core, 0, 1))


def safe(n): return quote(n, safe="")


BEAT = {"act", "answer", "assets", "closer", "colors", "data_claims", "figure", "flow", "geo_route", "ground", "headline", "id", "money_flow", "mood", "narration", "narrative_role", "open", "points", "question", "read", "route", "scale", "set", "settings", "shot", "transition", "trend", "visual_intent"}
ASSET = {"archive", "caption", "change", "change_cue", "count", "cover", "cue", "document", "doing", "geometry", "id", "kind", "library", "medium", "motion", "person", "poses", "poses_cue", "poses_play", "role", "same_as", "source", "spare", "subject", "tags", "weight", "when"}


def strange(plan, say):
    """Name every field the engine does not read, so that a misspelt one is not lost in silence."""
    for b in plan["beats"]:
        for k in sorted(set(b) - BEAT - set(tallies.SHOTS) - set(counters.SHOTS) - set(cases.SHOTS) - set(travel.MONEY_TRAVEL_SHOTS)): say(f"{b['id']}: nothing reads the field {k!r}")
        for a in b.get("assets") or []:
            for k in sorted(set(a) - ASSET): say(f"{b['id']}/{a.get('id')}: nothing reads the field {k!r}")


def tidy(plan):
    """Accept either spelling of the plan's fields, and an asset named by its description instead of its id. What is shown again is the same thing."""
    seen = {}; dots = {}; held = {}; main = {}; amounts = {}; say = lambda q: print(q, file=sys.stderr); index = json.loads((art.LIBRARY / "index.json").read_text()) if (art.LIBRARY / "index.json").exists() else {}
    for b in plan["beats"]:
        b["ground"] = b.get("ground") or plan.get("ground")
        if b.get("shot") in travel.MONEY_TRAVEL_SHOTS: money.furnish(b, index, say, plan, travel.tidy(b))
        else: money.furnish(b, index, say, plan)
        for field, bad in (("ground", b["ground"] not in (None, "plain", *scenery.SHEETS, *scenery.PLACES)), ("transition", b.get("transition") not in (None, *LEAVES))):
            if bad: print(f"{b['id']}: no {field} called {b.pop(field)!r}; left out", file=sys.stderr)
        for c in b.get("colors") or []:
            if c not in stock.TINTS: print(f"{b['id']}: no paper colour called {c!r}; left out", file=sys.stderr)
        for q in acts.ignored(b): print(f"{b['id']}: this act cannot be filmed and is left out: {q}", file=sys.stderr)
    for b in plan["beats"]:
        for a in b.get("assets") or []:
            if a.get("same_as"): a.update({k: v for k, v in art.twin(plan, b, a)[1].items() if k in ("subject", "medium", "kind", "document", "caption") and k not in a})
            elif a.get("subject") and not a.get("change"):
                same = (a["subject"], a.get("medium"), a.get("kind"), *(a.get(k) for k in ("person", "archive", "when")))
                if same in seen: a["same_as"] = seen[same]; a.setdefault("caption", art.twin(plan, b, a)[1].get("caption"))
                else: seen[same] = f"{b['id']}/{a['id']}"
            if art.whole(plan, f"{b['id']}-{a['id']}.png"): a.setdefault("poses_play", "once")   # what opens or fills does not close again by itself
            if a.get("role") == "hero" and b.get("shot") in ("hero", "collage", "reveal") and not any(a.get(k) for k in ("poses", "motion", "change", "same_as", "doing")) and a.get("kind", "cutout") == "cutout": a["poses"], a["spare"] = list(art.LATER), True
        p = b.get("points")
        if p and p.get("same_as"): b["points"] = {**{k: v for k, v in dots[p["same_as"]].items() if k != "cue"}, **p}
        if p: dots[b["id"]] = b["points"]
    settings.tidy(plan, say); weather.tidy(plan, say); riddle.tidy(plan, say, art.twin); strange(plan, say)
    usual = {}   # the largest sum of each kind of money in the plan, for payments of no stated size
    for f in (b.get("flow") or b.get("money_flow") or {} for b in plan["beats"]):
        for q in [*(f.get("nodes") or []), *(f.get("edges") or [])]:
            if isinstance(q.get("value"), (int, float)) and q["value"] > 0: u = money.plain(q.get("unit")); usual[u] = max(usual.get(u, 0), q["value"])
    for b in plan["beats"]:
        for new, old in (("flow", "money_flow"), ("route", "geo_route")):
            if not b.get(new): b[new] = b.pop(old, None)
        ids = {a["id"]: a["id"] for a in b.get("assets") or []} | {a.get("subject"): a["id"] for a in b.get("assets") or []}
        if b.get("shot") in travel.MONEY_TRAVEL_SHOTS: travel.resolve(b, ids)
        for x in ((b["flow"] or {}).get("nodes") or []): x["asset"] = ids.get(x.get("asset"))
        for x in ((b["flow"] or {}).get("edges") or []): x["carrier"] = ids.get(x.get("carrier"))
        if b["route"]: b["route"]["carrier"] = ids.get(b["route"].get("carrier"))
        for x in ((b.get("scale") or {}).get("items") or []): x["asset_id"] = ids.get(x.get("asset_id"))
        f = b["flow"]
        if money.alone(b): money.stand(b, main, held, amounts)
        elif f: money.worth(f, b.get("narration") or "", main, held, usual)
        if f and f.get("edges") and all(e.get("value") and not e["carrier"] for e in f["edges"]): money.accounts(b, main); f["name"] = b["id"]; f["narration"] = b.get("narration") or ""; tally(f, held, amounts)  # money, not goods
    paid = [b["flow"] for b in plan["beats"] if (b["flow"] or {}).get("held")]
    for f in paid: label(f)
    share_board(plan); chart.tidy(plan); figure.check(plan); tallies.check(plan); counters.check(plan); cases.check(plan)
    cast(plan); paid = [b["flow"] for b in plan["beats"] if (b.get("flow") or {}).get("full")]
    for f in paid: f["most"] = {u: max([v for g in paid for k, v in (g.get("board") or g)["full"].items() if g["units"].get(k) == u] or [1]) or 1 for u in set(f["units"].values())}
    return plan


def cast(plan):
    """Where each returning thing was first seen, and, for a pull-back without a money board, everyone and everything met so far as they last looked."""
    met, papers = {}, {}
    for b in plan["beats"]:
        if b.get("shot") == "overview" and not (b.get("flow") or {}).get("board"):
            b["cast"] = list((met or papers).values())[-12:]
            if not b["cast"]: raise SystemExit(f"{b['id']} pulls back before anything has been shown")
        for a in b.get("assets") or []:
            q, o = b, a; names = []
            while o.get("same_as"): q, o = art.twin(plan, q, o); names.append(f"{q['id']}/{o['id']}")
            first = names[-1] if names else f"{b['id']}/{a['id']}"
            if a.get("change_cue"): a["origin"] = names
            who = o.get("person") or first   # one person in two years is still one person
            look = {k: a.get(k) for k in ("id", "medium", "kind")} | {"sheet": f"{b['id']}/{a['id']}" + ("~after" if a.get("change_cue") else "")}
            if a.get("kind") in ("document", "print") and not art.real_map(plan, a): papers[who] = look
            if a.get("kind", "cutout") == "cutout" and not art.real_map(plan, a) and not (b.get("route") and a["id"] != b["route"].get("carrier")): met[who] = look


def needs(plan):
    """For each beat, the earlier beats its frames depend on: the one whose page turns away, those sharing its table, and those it returns to."""
    made, board = {}, []
    for i, b in enumerate(plan["beats"]):
        on = {plan["beats"][i - 1]["id"]} if i else set()
        if (b.get("flow") or {}).get("board"): on |= set(board); board.append(b["id"])
        if b.get("cast"): on |= {c["sheet"].split("/")[0] for c in b["cast"]}
        for a in b.get("assets") or []: on |= {n.split("/")[0] for n in a.get("origin") or []}
        made[b["id"]] = [q["id"] for q in plan["beats"][:i] if q["id"] in on or any(q["id"] in made[o] for o in on)]
    return made


def changed_between(plan):
    """Whether a stop shown on its own gains or loses money between two payments of the same account, which a board that only replays payments cannot know."""
    paid = [(n, {q["id"] for q in b["flow"]["nodes"]}) for n, b in enumerate(plan["beats"]) if (b["flow"] or {}).get("held")]
    for n, b in enumerate(plan["beats"]):
        q = money.alone(b)
        if q and b["flow"]["alone"]["had"] not in (None, q["value"]) and any(m < n and q["id"] in ids for m, ids in paid) and any(m > n and q["id"] in ids for m, ids in paid): return True
    return False


def share_board(plan):
    """Money beats that follow the same accounts are filmed on one board: what was there stays, what comes later is not there yet."""
    told = [b for b in plan["beats"] if (b["flow"] or {}).get("held")]; apart = plan.get("board") == "separate" or changed_between(plan); begun = plan["beats"].index(told[0]) if told else math.inf
    close = [b for i, b in enumerate(plan["beats"]) if b.get("shot") == "closer" or b.get("shot") == "overview" and i > begun and not apart]
    if any(b.get("shot") == "closer" for b in close) and not told: raise SystemExit("A closer look needs a money beat before it")
    if apart and close: raise SystemExit("A closer look needs the shared money board, which this plan turns off")
    if apart: return
    groups = []   # money that never meets is on a table of its own
    for b in told:
        ids = {q["id"] for q in b["flow"]["nodes"]}; met = [g for g in groups if g[0] & ids]; groups = [g for g in groups if not any(g is m for m in met)] + [(ids.union(*(g[0] for g in met)), [b for g in met for b in g[1]] + [b])]
    order = plan["beats"].index
    for _, g in groups: g.sort(key=order)
    for _, g in groups:
        mine = [c for c in close if g is max((h for ids, h in groups if order(h[0]) < order(c) and (c["shot"] != "closer" or c["closer"]["node"] in ids)), key=lambda h: max(order(b) for b in h if order(b) < order(c)), default=told)]
        if mine or len(g) > 1: one_board(plan, g, mine)
    lost = [c for c in close if not (c.get("flow") or {}).get("board")]
    if lost: raise SystemExit(f"{lost[0]['id']} looks at the money board before any money has moved")


def one_board(plan, told, close):
    """Film these money beats, and the closer looks at them, on one table."""
    first, held, edges, was, units, opens = {}, {}, [], {}, {}, {}
    for i, b in enumerate(told):
        look = {a["id"]: a for a in b.get("assets") or []}
        for q in b["flow"]["nodes"]:
            if q["id"] not in first: a = look.get(q.get("asset")); first[q["id"]] = (i, {**q, "picture": {**a, "sheet": f"{b['id']}/{a['id']}"} if a else None})
            elif q.get("label") and not first[q["id"]][1].get("name"):
                first[q["id"]][1]["name"] = q["label"]
        units |= b["flow"]["units"]; opens |= {k: (*v, i) for k, v in b["flow"].get("open", {}).items()}; held = {**b["flow"]["held"], **held}
        edges += [(i, e) for e in b["flow"]["edges"]]
    has = dict(held); late = {}   # a second kind of money is not there before the beat that first pays it
    for n, b in enumerate(told):
        for k in b["flow"]["held"]: late.setdefault(k, n)
    late = {k: n for k, n in late.items() if "|" in k and k not in opens}
    for b in told:  # an account that later pays out more than it was seen to receive had the rest all along
        for k in b["flow"]["held"]:
            has[k] += sum(e["value"] * ((e["gets"] == k) - (e["pays"] == k)) for e in b["flow"]["edges"])
            if has[k] < 0: held[k] -= has[k]; has[k] = 0
    full = {k: held[k] + sum(e["value"] for _, e in edges if e["gets"] == k) for k in held}
    full_nodes, i = list(first.values()), -1
    def sheet(b, a):
        while a.get("same_as") and not (a.get("doing") or a.get("change")): b, a = art.twin(plan, b, a)
        return f"{b['id']}/{a['id']}" + ("~after" if a.get("change_cue") else "")
    look = {q["id"]: q["picture"] for _, q in full_nodes}; shows = {q["id"]: sheet(told[n], next(a for a in told[n]["assets"] if a["id"] == q["asset"])) for n, q in full_nodes if q["picture"]}
    for b in plan["beats"]:
        if b in told: i += 1; now = i
        elif b in close: now = i + .5; b["flow"] = {"nodes": [], "edges": [], "held": held, "full": full, "left": {}}
        else: continue
        if now < 0: raise SystemExit(f"{b['id']} looks at the money board before any money has moved")
        new = {}
        for q in b["flow"]["nodes"]:  # an account shown doing something else, or changed, is seen to become that
            a = next((a for a in b.get("assets") or [] if a["id"] == q.get("asset")), None)
            if a and sheet(b, a) != shows.get(q["id"]): new[q["id"]] = {**a, "sheet": f"{b['id']}/{a['id']}"}; shows[q["id"]] = sheet(b, a)
        b["flow"]["units"] = units; mark = lambda n, k=0: {"past": k} if n < now else {"later": 1} if n > now else {}
        b["flow"]["board"] = {"id": told[0]["id"] + "/board", "mood": told[0].get("mood"), "whole": [e for _, e in edges], "open": {k: v for k, v in opens.items() if v[2] <= now}, "unseen": [k for k, v in opens.items() if v[2] > now] + [k for k, n in late.items() if n > now], "fresh": [k for k, v in opens.items() if v[2] == now], "held": held, "full": full, "nodes": [{**q, "picture": look[q["id"]], **({"next": new[q["id"]]} if q["id"] in new else {}), **mark(n)} for n, q in full_nodes], "edges": [{**e, **mark(n, k)} for k, (n, e) in enumerate(edges) if n <= now]}
        if b.get("shot") == "closer" and b["closer"]["node"] not in {q["id"] for n, q in full_nodes if n <= now}: raise SystemExit(f"{b['id']} leans in on {b['closer']['node']!r}, which is not on the board yet")
        for k, a in new.items(): look[k] = {**{x: v for x, v in a.items() if x not in ("change_cue", "origin")}, "sheet": a["sheet"] + ("~after" if a.get("change_cue") else "")}
        b["flow"]["was"] = dict(was); was.update({k: f"{b['id']}/left-{k}" for k in b["flow"]["left"]})


def label(f):
    """Every account carries its name, and its amount only where that changes: money passed on whole is not written twice."""
    for q in f["nodes"]:
        came = [e for e in f["edges"] if e["gets"] == q["id"]]; q["shown"] = bool(q.get("display")) and not (len(came) == 1 and any(e["pays"] == q["id"] for e in f["edges"]) and next(s for s in f["nodes"] if s["id"] == came[0]["from"]).get("display") == q["display"] and not f["held"][q["id"]] and abs(came[0]["value"] - f["full"][came[0]["pays"]]) < 1)


def written(like, v): token = re.search(r"\d\s?([A-Z][A-Z0-9]{1,5})$", like); return re.match(r"\D*", like)[0] + (f"{v:,.0f}" if abs(v - round(v)) < .005 else f"{v:,.2f}") + (f" {token[1]}" if token else "")


def brief(s):
    """$11,460,000 as $11.46M: read at a glance, while the exact figure stays in the narration and records."""
    m = re.fullmatch(r"(\D{0,3})(\d{1,3}(?:,\d{3})+)(\s?[A-Z][A-Z0-9]{1,5})?", s.strip()); v = int(m[2].replace(",", "")) if m else 0
    for size, unit in ((1e9, "B"), (1e6, "M")):
        if v >= max(size, 1e6): return f"{m[1]}{v / size:.2f}".rstrip("0").rstrip(".") + unit + (m[3] or "")
    return s


def tally(f, held, amounts=None):
    """What each account holds as a money beat opens. One seen in an earlier beat still has only what it had left."""
    into, paid = ({i: sum(e["value"] for e in f["edges"] if e[k] == i) for i in f["units"]} for k in ("gets", "pays")); f["held"], f["full"], f["left"] = {}, {}, {}
    whose = {q["id"]: q for q in f["nodes"]} | {i: {"value": v} for i, v in f.get("extra", {}).items()}
    for i in f["units"]:
        q = whose.get(i, {}); amounts = {} if amounts is None else amounts
        if q and i in held and not q.get("display") and amounts.get(i): q["display"] = amounts[i]   # what it holds was said in an earlier beat
        if q.get("display"): amounts[i] = q["display"]
        f["held"][i] = first = max(held[i], paid[i] - into[i], 0) if i in held else max((q.get("value") or 0) - into[i], paid[i] - into[i], 0)
        if i in held and not held.get(("vague", i)) and not any(e.get("worth") and i in (e["pays"], e["gets"]) for e in f["edges"]) and abs(first + into[i] - (q.get("value") or 0)) > 1 and q.get("display") and re.match(r"\D{0,3}\d", q["display"]): q["display"] = written(q["display"], first + into[i])
        f["full"][i] = first + into[i]; held[i] = first + into[i] - paid[i]; q["name"] = q.get("label")
        held["most", i] = max(held.get(("most", i), 0), f["full"][i])
        if q.get("display"): amounts[i] = q["display"]
        if any(e.get("worth") and i in (e["pays"], e["gets"]) for e in f["edges"]): held["vague", i] = True   # from here on nobody has said how much it is
        if held.get(("vague", i)):
            for e in f["edges"]:   # it had some already, so what came is written as added
                if e["gets"] == i and isinstance(e.get("worth"), str) and f["held"][i] and q: f["left"][i] = f"+ {e['worth']}"
            if paid[i]: amounts.pop(i, None)
            continue
        if paid[i] and re.search(r"\d", amounts.get(i) or ""): amounts[i] = written(amounts[i], held[i])
        if paid[i] and held[i] > .01 * f["full"][i] and q.get("display"): f["left"][i] = written(q["display"], held[i])
    spot = lambda e: f.get("narration", "").lower().find((e.get("cue") or "").lower()) if e.get("cue") else -1
    now = {i: v for i, v in f["held"].items() if "|" in i}
    for e in sorted(f["edges"], key=spot):   # what a second kind of money comes to is written anew after each payment, in the order they are told
        n = f["edges"].index(e)
        for i, k, by in ((e["gets"], "said", e["value"]), (e["pays"], "rest", -e["value"])):
            if i not in now or e.get("worth") or held.get(("vague", i)): continue
            new = now[i] + by; e.pop(k, None)
            if new > .01 * f["full"][i]: e[k] = (f"{f['name']}/{k}{n}", e["display"] if k == "said" and not now[i] and e.get("display") else money.words(new, f["units"][i]))
            now[i] = new


class Kit:
    """What every worker needs to know about the baked sheets."""
    def __init__(self, folder, sizes, spots, atlas):
        self.folder, self.aspect, self.spots, self.atlas = Path(folder), sizes, spots, atlas; self.bead = lathe([(.001, .10), (.035, .093), (.06, .055), (.06, .02), (.04, 0)][::-1], 9)
        self.poses = {}
        for n in sizes:
            if n.rpartition("~")[2].isdigit(): self.poses[n.rpartition("~")[0]] = self.poses.get(n.rpartition("~")[0], 0) + 1
        self.pin = lathe([(0.001, .62), (.13, .60), (.20, .50), (.20, .42), (.12, .35), (.08, .24), (.10, .14), (.17, .10), (.17, .05), (.001, .04)][::-1], 18); self.needle = lathe([(.018, -.3), (.018, .1)], 6)

    def load(self, name):
        """A sheet nobody made is plain dark paper: it is said aloud, and the film goes on."""
        try: return np.load(self.folder / (safe(name) + ".npy"))
        except FileNotFoundError:
            if os.environ.get("PAPERLIGHT_STRICT"): raise
            print(f"no sheet {name}: plain paper in its place", file=sys.stderr); return np.full((8, 8, 4), (58, 56, 54, 255), "u1")


def wanted(plan, folder):
    """The list of sheets this plan will use."""
    from direct import MOODS
    stops = next((b["route"]["stops"] for b in plan["beats"] if b.get("route")), [])
    jobs = {"scan:fibre": ("fibre", {}), "thread": ("thread", {}), "wood": ("wood", {}), "tape": ("tape", {}), "strike": ("strike", {}), **{f"litter:{k}": ("litter", {"kind": k, "words": " ".join(b["narration"] for b in plan["beats"]), "stops": stops}) for k in ("news", "ledger", "graph", "halftone", "relief") if k != "relief" or stops}, "metal": ("flat", {"c": (170, 170, 168)}), "pinhead": ("flat", {"c": (186, 30, 24)}), "bead": ("flat", {"c": (34, 24, 24)}), "note:other": ("picture", {"path": str(stock.HERE / "assets/note-other.png"), "medium": "photo", "border": 0, "most": 700}), "note": ("picture", {"path": str(stock.HERE / "assets/note.png"), "medium": "photo", "border": 0, "most": 700})}
    routes = [(i, q["id"], {s["place"].split(",")[0].lower() for s in q["route"]["stops"]}) for i, q in enumerate(plan["beats"]) if q.get("route")]

    def told(b, a, order):
        """The route a map print belongs to: the one whose places it names most, else the latest one told."""
        words = f"{a.get('subject')} {b['narration']}".lower()
        return max(routes, key=lambda r: (sum(p in words for p in r[2]), r[0] <= order, r[0] if r[0] <= order else -r[0]))[1]

    for order, b in enumerate(plan["beats"]):
        ground, panels, _ = looks(b)
        if (b.get("flow") or {}).get("board"): g, p, _ = MOODS.get(b["flow"]["board"]["mood"], MOODS["calm"]); jobs |= {f"ground:{g}:{i}": ("ground", {"tint": g}) for i in (0, 1)}; panels = (*panels, *p)
        if b.get("ground") in scenery.SHEETS or b.get("ground") in scenery.PLACES and b["shot"] not in (*tallies.SHOTS, *counters.SHOTS): jobs |= {n: ("place", {"words": " ".join(q["narration"] for q in plan["beats"])}) for n in scenery.sheets(b["ground"], b["set"]["hour"], b["shot"] in {*life.SHOTS, *wonders.SHOTS})}
        if weather.outside(b) and b["set"]["weather"] == "snow": jobs |= {f"place:cap:{b['ground']}:{i}": ("place", {"words": ""}) for i in range(len(scenery.PLACES[b["ground"]][2]))}
        if weather.outside(b): jobs |= {n: ("weather", {"of": n.split(":")[1]}) for n in weather.sheets(b["set"]["weather"])}
        if b["shot"] in {*life.SHOTS, *wonders.SHOTS}: jobs |= dressing.sheets(b)
        doing = acts.listed(b)
        if b["shot"] == "figure": jobs |= figure.sheets(b)
        if b["shot"] == "trend": jobs |= chart.sheets(b); jobs |= {f"panel:{p}:0": ("panel", {"tint": p}) for p in ("oxblood", "teal")}
        if b["shot"] in tallies.SHOTS: jobs |= tallies.sheets(b)
        if b["shot"] in counters.SHOTS: jobs |= counters.sheets(b)
        if b["shot"] in cases.SHOTS: jobs |= cases.sheets(b)
        if b["shot"] in travel.MONEY_TRAVEL_SHOTS: jobs |= travel.sheets(b)
        if any(q["verb"] == "open" for q in doing): jobs["place:cover"] = ("panel", {"tint": "kraft"})
        for i in (0, 1):
            jobs[f"ground:{ground}:{i}"] = ("ground", {"tint": ground})
            for p in panels: jobs[f"panel:{p}:{i}"] = ("panel", {"tint": p})
        for p in (*panels, ground):
            for i in range(3): jobs[f"scrap:{p}:{i}"] = ("scrap", {"tint": p})
        if b["shot"] == "reveal":
            for s in "lr": jobs[f"half:{ground}:{s}"] = ("half", {"tint": ground, "side": s})
        jobs |= riddle.sheets(b, hash_of)
        for a in b.get("assets") or []:
            n = f"{b['id']}/{a['id']}"
            if a.get("caption"): jobs[f"caption/{hash_of(a['caption'])}"] = ("caption", {"text": a["caption"]})
            if art.real_map(plan, a): jobs[n] = ("copy", {"of": told(b, a, order) + "/map"}); continue
            if b.get("route") and a.get("kind") != "print" and a["id"] != b["route"].get("carrier"): continue
            if a.get("kind") == "document": jobs[n] = ("record", a["document"]); jobs[f"{b['id']}/ring"] = ("ring", {}); continue
            path = art.picture(plan, folder, b, a)
            if path is None: raise SystemExit(f"No picture for {n}: {a.get('subject')}")
            if a.get("vessel"): jobs[n] = ("vessel", {"kind": a["vessel"], "units": a["units"], **({"levels": money.levels(b) if money.alone(b) else [1.0, .75, .5, .25, 0.0]} if a["vessel"] == "pool" else {})}); continue
            many = b["shot"] == "multiply"
            before = str(art.picture(plan, folder, *art.twin(plan, b, a))) if a.get("change_cue") else None
            jobs[n] = ("print", {"path": str(path), "before": before}) if a.get("kind") == "print" or ".print." in path.name else ("picture", {"path": str(path), "medium": a.get("medium", "engraving"), "border": 0 if a.get("medium") == "photo" else None, "most": 420 if many else 1250, "before": before, "clear": art.clear(a), "real": art.living(plan, b, a), "whole": art.whole(plan, path), "poses": [str(p) for p in sorted(Path(folder).glob(f"{b['id']}-{a['id']}~*.png")) or sorted(path.parent.glob(f"{path.stem}~*.png"))]})
        for q in doing:
            n = f"{b['id']}/{q['from']}"
            if q["verb"] == "break" and n in jobs and jobs[n][0] != "copy": jobs[n][1]["torn"] = True
        h = b.get("headline")
        if h and h.get("text"):
            n = f"{b['id']}/head"
            if h.get("style") == "stamp": jobs[n] = ("stamp", {"text": h["text"]})
            elif h.get("style") == "torn" or len(h["text"]) > 11: jobs[n] = ("strip", {"text": h["text"], "tint": "bone"})
            else:
                for i, c in enumerate(h["text"]):
                    if c != " ": jobs[f"{n}{i}"] = ("letter", {"ch": c})
        for i, s in enumerate((b.get("route") or {}).get("stops", [])): jobs[f"{b['id']}/place{i}"] = ("strip", {"text": s["place"], "size": 110, "face": "LibreCaslonText-Bold"})
        if b.get("route"): jobs[f"{b['id']}/map"] = ("map", {"stops": b["route"]["stops"], "folder": str(folder)})
        if b["shot"] == "cluster":
            p = b["points"]; near = p["near"]; q = np.array([d[:2] for d in p["places"]]); away = np.abs(q - [near["lat"], near["lon"]]); far = np.maximum(np.minimum(away.max(0), np.percentile(away, 90, 0) * 2), [2e-5, 3e-5]) * 1.08; lost = int((away > far).any(1).sum())
            if lost: print(f"{b['id']}: {lost} of {len(q)} places are too far away to fit on the map", file=sys.stderr)
            jobs[f"{b['id']}/map"] = ("map", {"stops": [{"lat": near["lat"] + s * far[0], "lon": near["lon"] + s * far[1]} for s in (-1, 1)], "pad": .02, "points": [[near["lat"], near["lon"]], *q.tolist()], "folder": str(folder)})
            if near.get("place"): jobs[f"{b['id']}/place0"] = ("strip", {"text": near["place"], "size": 110, "face": "LibreCaslonText-Bold"})
        for i, s in enumerate((b.get("scale") or {}).get("items", [])): jobs[f"{b['id']}/value{i}"] = ("strip", {"text": s.get("display") or "", "tint": "bone" if i == 0 else "mustard"})
        jobs |= {money.sheet(u): ("coin", {"unit": u}) for q in [b.get("flow") or {}, *(b.get("flow") or {}).get("edges", []), *(b.get("flow") or {}).get("nodes", [])] for u in [*(q.get("units") or {}).values(), money.plain(q.get("unit"))] if money.sheet(u) != "note"}
        jobs |= {n: ("strip", {"text": brief(words), "size": 110, "tint": "bone"}) for f in [b.get("flow") or {}] for n, words, *_ in (f.get("board") or f).get("open", {}).values()}
        jobs |= {e[k][0]: ("strip", {"text": brief(e[k][1]), "size": 110, "tint": tint}) for k, tint in (("said", "bone"), ("rest", "mustard")) for e in (b.get("flow") or {}).get("edges", []) if e.get(k)}
        for i, s in enumerate((b.get("flow") or {}).get("nodes", [])):
            if "held" in b["flow"]:
                if s.get("name") or s.get("shown"): jobs[f"{b['id']}/tag{i}"] = ("account", {"name": s.get("name"), "amount": brief(s["display"]) if s.get("shown") else None})
                if s.get("name") and s.get("shown"): jobs[f"{b['id']}/tag{i}/name"] = ("account", {"name": s["name"], "amount": None})
            elif money.alone(b):
                f = b["flow"]["alone"]
                for n, text, tint in (("name", s.get("name"), "bone"), ("sum", s.get("display"), "mustard"), ("was", f["was"], "bone")):
                    if text: jobs[f"{b['id']}/{n}"] = ("strip", {"text": brief(text) if n != "name" else text, "size": 130 if n != "name" else 100, "tint": tint})
            elif s.get("display") or s.get("label"): jobs[f"{b['id']}/tag{i}"] = ("account", {"name": s.get("label"), "amount": brief(s["display"]) if s.get("display") else None}) if s.get("label") else ("strip", {"text": brief(s["display"]), "size": 130, "tint": "bone"})
            if (b["flow"].get("board") or {}).get("id") == f"{b['id']}/board":
                for j, q in enumerate(b["flow"]["board"]["nodes"]): jobs[f"{b['id']}/board/tag{j}"] = ("account", {"name": q.get("name"), "amount": brief(q["display"]) if q.get("shown") else None}); jobs[f"{b['id']}/board/tag{j}/name"] = ("account", {"name": q.get("name") or " ", "amount": None})
            left = b["flow"].get("left", {}).get(s["id"])
            if left: jobs[f"{b['id']}/left-{s['id']}"] = ("strip", {"text": brief(left), "size": 130, "tint": "mustard", "over": brief(s.get("display") or "") or None})
    if any(b.get("transition") == "later" for b in plan["beats"]): jobs["place:leaf"] = ("ground", {"tint": "bone"})
    return jobs


class Stage:
    """Films any frame of the plan, including the page leaving between beats."""
    def __init__(self, plan, clocks, kit, size):
        self.kit = kit; self.lens = Lens(size, kit.load); self.size = size
        self.scenes = scenes(plan, clocks, kit); self.taken = {}

    def at(self, t):
        return max([i for i, s in enumerate(self.scenes) if s.start <= t + 1e-6] or [0])

    def style(self, i):
        """How the page of beat i goes: by what the next beat says of itself, or else one of the two plain ways."""
        asked = self.scenes[i + 1].b.get("transition") if i + 1 < len(self.scenes) else None
        return LEAVES.get(asked) or (("rip" if hash_of(self.scenes[i].id + "x") % 3 == 1 else "turn"), CUT)

    def page(self, i):
        """The end of beat i, as a sheet."""
        if i in self.taken: return
        for k in list(self.taken):
            for n in self.taken.pop(k): self.lens.drop(n)
        s = self.scenes[i]; held = self.scenes[i + 1].carried if i + 1 < len(self.scenes) else None; img = self.lens.snapshot(s.items(s.end, held and held[1]), s.view(s.end)); h, w = img.shape[:2]; names = [f"page{i}"]
        if self.style(i)[0] == "rip":
            y, x = np.mgrid[0:h, 0:w].astype("f4"); d = x - w * .5 - (y - h / 2) * .22 + 46 * stock.noise(h, 4, 240, i + 3, 6)[:, 1:2]; names = [f"page{i}l", f"page{i}r"]
            for n, q in zip(names, (-d, d)):
                e = q + 3 * stock.noise(h, w, 8, i, 2); k = np.clip((q - (26 if n[-1] == "l" else 5) - 7 * stock.noise(h, w, 34, i + 8, 4)) / 2, 0, 1)[..., None]
                self.lens.put(n, np.dstack([(np.array([200, 194, 184]) * (1 - k) + img[..., :3] * k).astype("u1"), (np.clip(e, 0, 1) * 255).astype("u1")]))
        else: self.lens.put(names[0], img)
        self.taken[i] = names

    def leaving(self, i, t, view):
        """Take the last beat away. The page fills the view exactly, so there is no cut to see."""
        style, long = self.style(i); u = (t - self.scenes[i].end) / long
        if u >= 1: return []
        self.page(i); dist = np.linalg.norm(np.subtract(view.eye, view.target)) * (.30 if hasattr(self.scenes[i + 1], "desk") else .60); m, w, h = self.lens.facing(view, dist); names = self.taken[i]; r = hash_of(self.scenes[i].id)
        keep = dict(photo=1.0, fibre=0, gloss=0, order=9); full = dict(w=w, h=h)
        def at(x=0.0, y=0.0, z=0.0, a=0.0): local = np.eye(4); local[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]; local[:3, 3] = x, y, z; return m @ local
        if style == "rip":
            e = smooth(u); return [Item(n, basis=at(s * e * w * .66, 0, e * .4, s * e * -.16), grid=(70, 20), curl=((s * (.02 + .16 * e) * w, 0, -s, 0, .8, .1 + 2.2 * e),) if e > 0 else (), **full, **keep) for n, s in zip(names, (-1, 1))]
        if style == "strips":   # cut into strips, pulled out up and down in turn
            n = 6; made = []
            for c in range(n): e = smooth((u - .05 * c) / .74); s = 1 if c % 2 else -1; made.append(Item(names[0], w=w / n, h=h, uv=(c / n, 0, 1 / n, 1), basis=at((c + .5) * w / n - w / 2, s * e * h * 1.12, .02 * (c % 2) * min(u * 8, 1) + .3 * e, s * .05 * e), grid=(4, 40), curl=((0, s * (h / 2 - e * h * .5), 0, s, .9, 1.2 * e),) if e > 0 else (), **keep))
            return made
        if style == "shatter":  # struck once: the page breaks into shards from where it was hit, and they fall away
            made = []; q = random.Random(r); hx, hy = q.uniform(-.2, .2), q.uniform(-.2, .2); nx, ny = 7, 5; grid = [[(i / nx + (q.uniform(-.045, .045) if 0 < i < nx else 0), j / ny + (q.uniform(-.06, .06) if 0 < j < ny else 0)) for i in range(nx + 1)] for j in range(ny + 1)]
            for j in range(ny):
                for i in range(nx):
                    a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
                    for tri in ((a, b, c), (a, c, d)):
                        p = np.array(tri); cx, cy = p.mean(0) - .5; away = math.hypot(cx - hx, cy - hy); v = clamp((u - .10 - .26 * away) / .62); s1, s2, s3 = q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(.7, 1.3); crack = .010 * clamp(u / .10); e = v * v
                        if v >= 1: continue
                        shape = np.column_stack([(p[:, 0] - .5 - cx) * w, (p[:, 1] - .5 - cy) * h, np.zeros(3)]) * (1 - crack * 2); local = np.eye(4); local[:3, :3] = Item("", rx=s1 * 4 * e, ry=s2 * 4 * e, rz=s1 * e).model()[:3, :3]; local[:3, 3] = cx * w * (1 + crack) + (cx - hx) * w * 1.1 * v * s3, cy * h * (1 + crack) + (cy - hy) * h * .7 * v - 1.25 * h * e * s3, .5 * v * s3 - .2 * e; made.append(Item(names[0], mesh=(shape, np.tile((0, 0, 1.0), (3, 1)), p), basis=m @ local, **keep))
            return made
        if style == "tiles":    # squares turning over one after another, like a departures board
            made = []; nx, ny = (8, 5) if w > h * 1.2 else (5, 5) if w > h * .8 else (4, 7); way = r % 4
            for j in range(ny):
                for i in range(nx):
                    k = ((i if way % 2 else nx - 1 - i) / nx + (j if way // 2 else ny - 1 - j) / ny) / 2; v = smooth((u - .62 * k) / .36)
                    if v >= 1: continue
                    local = np.eye(4); local[:3, :3] = Item("", ry=(math.pi / 2) * v).model()[:3, :3]; local[:3, 3] = (i + .5) * w / nx - w / 2 - .5 * w / nx * v, (j + .5) * h / ny - h / 2, .35 * math.sin(math.pi * v); made.append(Item(names[0], w=w / nx, h=h / ny, uv=(i / nx, 1 - (j + 1) / ny, 1 / nx, 1 / ny), basis=m @ local, **keep))
            return made
        if style == "fold":     # folded in half, and in half again, and flicked off
            e1, e2, e3 = smooth(u / .42), smooth((u - .30) / .34), smooth((u - .58) / .42); s = 1 if r % 2 else -1; made = []
            for i in (0, 1):
                for j in (0, 1):
                    local = np.eye(4); local[:3, 3] = (i - .5) * w / 2, (j - .5) * h / 2, 0; f1 = np.eye(4); f2 = np.eye(4)
                    if i == (0 if s > 0 else 1): f1[:3, :3] = Item("", ry=s * math.pi * .995 * e1).model()[:3, :3]
                    if j == 1: f2[:3, :3] = Item("", rx=math.pi * .99 * e2).model()[:3, :3]
                    off = np.eye(4); off[:3, :3] = Item("", rz=-s * .5 * e3).model()[:3, :3]; off[:3, 3] = s * w * .95 * e3, h * .75 * e3 * e3, .8 * math.sin(math.pi * e3); made.append(Item(names[0], w=w / 2, h=h / 2, uv=(i / 2, .5 - j / 2, .5, .5), basis=m @ off @ f2 @ f1 @ local, **keep))
            return made
        if style == "drain":    # squares sucked round and down a hole, the nearest first
            made = []; nx, ny = (10, 6) if w > h * 1.2 else (7, 7) if w > h * .8 else (5, 9); hx, hy = ((r % 5) - 2) * .05 * w, ((r // 5 % 5) - 2) * .05 * h; far = math.hypot(w, h) / 2
            for j in range(ny):
                for i in range(nx):
                    x, y = (i + .5) * w / nx - w / 2 - hx, (j + .5) * h / ny - h / 2 - hy; g, q = math.hypot(x, y), math.atan2(y, x); v = clamp((u - .42 * g / far) / .58); e = v * v
                    if v >= 1: continue
                    q += 3.4 * e; k = (1 - e) * (1 - .15 * e); local = np.eye(4); local[:3, :3] = Item("", rx=.8 * e, ry=-.6 * e, rz=3.4 * e).model()[:3, :3] * max(1 - e, .02); local[:3, 3] = hx + g * k * math.cos(q), hy + g * k * math.sin(q), .15 * math.sin(math.pi * v) - .3 * e; made.append(Item(names[0], w=w / nx, h=h / ny, uv=(i / nx, 1 - (j + 1) / ny, 1 / nx, 1 / ny), basis=m @ local, **keep))
            return made
        if style == "back":     # slid off the way it came, uncovering what is under it
            e = smooth(u); s = 1 if r % 2 else -1; return [Item(names[0], basis=at(s * e * w * 1.18, -e * h * .10, .25 * math.sin(math.pi * e), -s * .10 * e), grid=(40, 20), wave=(.05 * math.sin(math.pi * u), .8, .5, u * 8), **full, **keep)]
        if style == "days":     # leaves of a calendar, one after another
            made = []
            for c, n in enumerate((names[0], "place:leaf", "place:leaf")):
                v = (u - .2 * c) / .58
                if v < 1: c_ = h / 2 + .02 - (smooth(v) * .8 + clamp(v) * .2) * (h + 2.6); made.append(Item(n, basis=at(0, 0, -.03 * c), grid=(8, 70), curl=((0, -c_, 0, -1, .8, math.pi * 1.02),) if v > 0 else (), **full, **{**keep, "order": 9 - .1 * c}))
            return made
        dx, dy = [(-.86, -.5), (-.86, .5), (.86, .5), (.86, -.5)][r // 7 % 4]; reach = (abs(dx) * w + abs(dy) * h) / 2; c = reach + .02 - (smooth(u) * .8 + u * .2) * (2 * reach + 3.2)
        return [Item(names[0], basis=m, grid=(90, 50), curl=((dx * c, dy * c, dx, dy, .95, math.pi * 1.02),) if u > 0 else (), **full, **keep)]

    def held(self, i, t, view):
        """A thing kept from the last scene: it hangs in front of the leaving page where it was, and comes down where it is needed."""
        s = self.scenes[i]; mine, old = s.carried; last = self.scenes[i - 1]; a, b = old.item(last.end, self.kit), mine.item(t, self.kit); u = (t - last.end) / (CUT + LAND)
        if not a or not b or u >= 1: return None
        eye = lambda v: look(v.eye, v.target, (math.sin(v.roll), math.cos(v.roll), 0)); e = smooth(u); near = .5 + .5 * smooth((t - last.end - CUT) / LAND)
        was = eye(last.view(last.end)) @ a.model() @ np.diag([a.w / b.w, a.h / b.h, 1, 1]); now = eye(view) @ b.model(); m = was * (1 - e) + now * e; m[:3] *= near; b.basis = np.linalg.inv(eye(view)) @ m; b.order = 10; return b

    def frame(self, t, n):
        i = self.at(t); s = self.scenes[i]; v = s.view(t); gone = t - self.scenes[i - 1].end if i else 99; long = self.style(i - 1)[1] if i else 0; items = None
        if i and s.carried and gone < CUT + LAND:
            kept = self.held(i, t, v)
            if kept: items = s.items(t, s.carried[0]) + [kept]; v.aperture = 0   # it hangs well above the table, and must stay sharp
        if items is None: items = s.items(t)
        if i and s.carried and gone >= CUT + LAND: v.aperture *= smooth((gone - CUT - LAND) / .5)
        if i and not s.joined and gone < long: v.aperture *= smooth(gone / long); items = items + self.leaving(i - 1, t, v)
        return self.lens.draw(items, v, before=s.view(t - 1 / FPS), shutter=.5, seed=n)


def film(job):
    """One worker films a run of frames straight into its own piece of video."""
    k, plan, clocks, kit, size, queue, folder = job; stage = Stage(plan, clocks, kit, size); done = 0
    while True:
        part = queue.get()
        if part is None: return done
        n, a, b = part; enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % size, "-r", str(FPS), "-i", "-", "-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
                                                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "1", "-bf", "0", f"{folder}/part{n:04d}.mp4"], stdin=subprocess.PIPE)
        for f in range(a, b): enc.stdin.write(stage.frame(f / FPS, f)); done += 1
        enc.stdin.close()
        if enc.wait(): raise RuntimeError("Could not write the film")


def main():
    p = argparse.ArgumentParser(); p.add_argument("plan"); p.add_argument("out"); p.add_argument("--art", required=True, help="folder of pictures; missing ones are made"); p.add_argument("--voice", default="alba"); p.add_argument("--size", default="1920x1080"); p.add_argument("--still", default=""); p.add_argument("--work", default=""); p.add_argument("--workers", type=int, default=os.cpu_count())
    a = p.parse_args(); t0 = time.time(); plan = tidy(json.loads(Path(a.plan).read_text())); size = tuple(map(int, a.size.split("x"))); [b.update(shape=size[0] / size[1]) for b in plan["beats"]]; work = Path(a.work or tempfile.mkdtemp(prefix="paper-")); work.mkdir(parents=True, exist_ok=True); times = {}
    talk = ThreadPoolExecutor(1); speaking = talk.submit(narrate, plan, a.voice, work)
    pictures = art.draw(plan, a.art); times["pictures"] = time.time() - t0
    ctx = mp.get_context("spawn"); jobs = [(str(work), n, k, v) for n, (k, v) in wanted(plan, a.art).items() if k != "copy"]
    order = {"map": 0, "ground": 1, "half": 1, "picture": 2}; jobs.sort(key=lambda j: order.get(j[2], 3))
    with ctx.Pool(a.workers) as pool:
        baking = pool.imap_unordered(bake, jobs); clocks, words = speaking.result(); times["voice"] = time.time() - t0; made = [q for some in baking for q in some]
    times["paper"] = time.time() - t0
    for n, (k, v) in wanted(plan, a.art).items():
        if k == "copy":
            got = next((q for q in made if q[0] == v["of"]), None)
            if got is None: raise SystemExit(f"{v['of']} missing from {[q[0] for q in made]}")
            to = work / (safe(n) + ".npy"); to.unlink(missing_ok=True); os.link(work / (safe(v["of"]) + ".npy"), to); made.append((n, got[1], None))
    kit = Kit(work, {n: r for n, r, _ in made}, {n: e for n, _, e in made if e and "/map" not in n}, {n.split("/")[0]: e for n, _, e in made if n.endswith("/map")}); kit.shape = size[0] / size[1]; total = clocks[-1]["end"]; frames = int(total * FPS)
    if a.still:
        stage = Stage(plan, clocks, kit, size)
        for s in map(float, a.still.split(",")): cv2.imwrite(f"{a.out}_{s:05.2f}.jpg", np.frombuffer(stage.frame(s, int(s * FPS)), "u1").reshape(size[1], size[0], 3)[::-1, :, ::-1], [1, 93])
        print(json.dumps({"clocks": [(round(c["start"], 2), round(c["end"], 2)) for c in clocks]})); return
    queue = ctx.Queue(); queue.cancel_join_thread(); step = 24
    crew = [ctx.Process(target=film, args=((k, plan, clocks, kit, size, queue, str(work)),)) for k in range(a.workers)]
    [c.start() for c in crew]
    for n, f in enumerate(range(0, frames, step)): queue.put((n, f, min(f + step, frames)))
    for _ in range(a.workers): queue.put(None)
    told = scenes(plan, clocks, kit); bare = [f"{s.id}: {t[0]:.1f} to {t[-1]:.1f}s" for s in told for t in [frame.bare(s)] if len(t) > 1]
    if bare: print("Nearly empty frames, " + "; ".join(bare), file=sys.stderr)
    mix(plan, told, words, total, work, CUT); [c.join() for c in crew]
    if any(c.exitcode for c in crew): raise SystemExit("A filming worker stopped")
    times["film"] = time.time() - t0; (work / "parts.txt").write_text("".join(f"file 'part{n:04d}.mp4'\n" for n in range(math.ceil(frames / step))))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "parts.txt"), "-i", str(work / "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", a.out], check=True)
    print(json.dumps({"seconds_of_film": round(total, 1), "nearly_empty": bare, "pictures_made": pictures, "picture_requests": len(art.spent), "picture_dollars": art.cost(), "picture_dollars_old_model": art.cost("gemini-3-1-flash-image"), "seconds_taken": round(time.time() - t0, 1), **{k: round(v, 1) for k, v in times.items()}}))
    if not a.work: shutil.rmtree(work)


if __name__ == "__main__": main()
