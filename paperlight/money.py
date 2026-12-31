"""What money is and where it stops: one pile for each kind of money an account holds, coins for a named token, and a picture for a stop that has none of its own."""
import re

import cv2
import numpy as np

import stock

DOLLARS = ("", "$", "USD", "US$")
CASH = ("£", "€", "¥", "₦", "₹", "GBP", "EUR", "JPY", "NGN", "INR")
METAL = {"BTC": (214, 142, 48), "ETH": (128, 140, 160), "USDC": (62, 112, 164), "USDT": (58, 138, 112), "SOL": (126, 92, 164), "BNB": (212, 170, 52), "FTT": (74, 158, 172), "XRP": (92, 100, 110)}
OTHERS = ((196, 158, 72), (172, 108, 66), (150, 154, 156), (128, 146, 88))
KINDS = {"vault": "commons-new-hampshire-vault-door", "contract": "drawn-self-running-contract", "pool": "drawn-coin-tank", "bridge": "drawn-bridge", "mixer": "drawn-coin-drum", "exchange": "drawn-trading-screen", "wallet": "dpla-leather-strap-wallet", "bank": "drawn-bank"}

DENS = ("vault", "contract", "pool", "mixer")   # money is seen to go into these and to come out of them


def plain(unit): unit = str(unit or "").strip(); return "" if unit.upper() in DOLLARS else unit


def sheet(unit): return "note" if not unit or unit.upper() in CASH else f"coin:{unit}"


def words(v, unit): return f"{v:,.0f} {unit}" if unit else f"${v:,.0f}"


def node(account): return account.split("|")[0]


def passing(plan, stop):
    """Every kind of money that goes through one stop, in the order it is heard of."""
    found = []
    for f in (b.get("flow") or b.get("money_flow") or {} for b in plan["beats"]):
        own = {q["id"]: q.get("unit") for q in f.get("nodes") or []}
        for u in [own.get(stop), *(e.get("unit") if e.get("unit") is not None else own.get(e["from"]) for e in f.get("edges") or [] if stop in (e["from"], e["to"]))]:
            if u is not None and plain(u) not in found: found.append(plain(u))
    return found[:3]


def alone(b):
    """The one stop of a money beat in which nothing is paid: it only fills, or is found empty."""
    f = b.get("flow") or b.get("money_flow") or {}; q = (f.get("nodes") or [None])[0]
    return q if len(f.get("nodes") or []) == 1 and not f.get("edges") and isinstance(q.get("value"), (int, float)) else None


def stand(b, main, held, amounts):
    """Settle what a stop on its own holds before and after its word, and leave it for the beats that follow."""
    q = alone(b); f = b["flow"]; i = q["id"]; unit = plain(q["unit"]) if q.get("unit") is not None else main.get(i, "")
    if main.setdefault(i, unit) != unit: i = f"{i}|{unit}"; main[i] = unit   # a second kind of money has a pile of its own
    q["unit"] = unit; q["name"] = q.get("label"); had = held.get(i); most = held["most", i] = max(held.get(("most", i), 0), had or 0, q["value"]); f["alone"] = {"had": had, "was": amounts.get(i) if had else None, "most": most}; held[i] = q["value"]; held.pop(("vague", i), None)
    if q.get("display"): amounts[i] = q["display"]
    else: amounts.pop(i, None)


def furnish(b, index, say, plan, stops=None):
    """A stop with a kind and no picture of its own is given the library's picture of that kind."""
    f = b.get("flow") or b.get("money_flow") or {}; have = b.get("assets") or []; named = {a.get("id") for a in have} | {a.get("subject") for a in have}
    for q in (f.get("nodes") or []) if stops is None else stops:
        kind = q.get("kind")
        if not kind or q.get("asset") in named and q.get("asset"): continue
        if kind not in KINDS: say(f"{b['id']}: no kind of stop called {kind!r}; left out"); continue
        name = KINDS[kind]; q["asset"] = f"stop-{q['id']}"; b["assets"] = have = [*have, {"id": q["asset"], "library": name, "subject": index[name]["subject"], "medium": index[name]["medium"], "kind": "cutout", "role": "support", **({"den": kind} if kind in DENS else {}), **({"poses": index[name]["outcomes"]["empty"]} if kind == "vault" else {}), **({"vessel": kind, "units": passing(plan, q["id"])} if kind in ("pool", "mixer") and stops is None else {})}]


NAMES = {"BTC": "bitcoin", "ETH": "ether", "SOL": "solana", "USDT": "tether"}


def worth(f, say, main, held, usual):
    """Payments whose size nobody gave are still seen to happen: part of what the payer holds goes, and no figure is made up for either side."""
    own = {q["id"]: q for q in f.get("nodes") or []}; run = {k: v for k, v in held.items() if isinstance(k, str)} | {i: held.get(i) or q.get("value") or 0 for i, q in own.items()}; kind = {i: main.get(i) or plain(q.get("unit")) for i, q in own.items()}; say = say.lower()
    for e in sorted(f.get("edges") or [], key=lambda e: say.find((e.get("cue") or "").lower())):
        if e.get("carrier"): return
        who, to = own.get(e["from"], {}), own.get(e["to"], {}); has = kind.get(e["from"], ""); unit = plain(e["unit"]) if e.get("unit") is not None else has
        priced = has and run.get(e["from"]) and e.get("unit") is not None and not unit and f"{e['from']}|" not in held and (has.lower() in say or NAMES.get(has.upper(), has.lower()) in say)   # "$3.6 billion in Bitcoin": the coins go, at that price
        if priced: unit = has
        pays = e["from"] if unit == has else f"{e['from']}|{unit}"; have = run.get(pays, 0)
        if e.get("value") and not priced: gone = e["value"]
        else:
            gone = (.8 if e.get("display") else .5) * have if have else usual.get(unit, 1); e["worth"], e["unit"], e["value"] = e.get("display") or True, unit, gone
            if not have and e["from"] not in held and unit == has: who["value"] = run[pays] = 1.4 * gone   # it is not said to have paid all it had
            other = to.get("value") and to.get("unit") is not None and plain(to["unit"]) != unit and to.get("display") != e.get("display")   # it has money of another kind, which stays as it is
            if e["to"] not in held and not other:
                if to.get("display") or e.get("display"): to["display"] = to.get("display") or e["display"]
                to["value"], to["unit"] = None, unit
        gets = e["to"] if (kind.get(e["to"]) or unit) == unit else f"{e['to']}|{unit}"; run[pays] = max(run.get(pays, 0) - gone, 0); run[gets] = run.get(gets, 0) + gone; kind[e["to"]] = kind.get(e["to"]) or unit


def accounts(b, main):
    """Which pile each payment leaves and which it joins. Money of one kind is never added to another."""
    f = b["flow"]; own = {q["id"]: q.get("unit") for q in f["nodes"]}; f["extra"], f["open"], f["units"] = {}, {}, {}
    def pays_in(e, seen=()):
        """What a payment is made in: as it says, or what its payer holds, or what its payer has just been given."""
        for u in (e.get("unit"), own[e["from"]], main.get(e["from"])):
            if u is not None: return plain(u)
        return next((pays_in(o, (*seen, e["from"])) for o in f["edges"] if o["to"] == e["from"] and o["from"] not in (*seen, e["from"])), "")
    for e, u in [(e, pays_in(e)) for e in f["edges"]]: e["unit"] = u
    for j, q in enumerate(f["nodes"]):
        said = own[q["id"]]; near = next((e["unit"] for e in f["edges"] if q["id"] in (e["to"], e["from"])), ""); mine = f["units"][q["id"]] = main.setdefault(q["id"], plain(said) if said is not None else near)
        if said is None or plain(said) == mine: continue
        i = f"{q['id']}|{plain(said)}"; f["units"][i] = plain(said)   # it is named again for a second kind of money, which has a pile of its own
        if q.get("value"):
            f["extra"][i] = q["value"]
            if i not in main and not any(e["to"] == q["id"] and e["unit"] == plain(said) for e in f["edges"]): f["open"][i] = (f"{b['id']}/open{j}", q.get("display") or words(q["value"], plain(said)))
        q["value"] = q["display"] = None
    pile = lambda who, unit: who if main[who] == unit else f"{who}|{unit}"
    for e in f["edges"]:
        e["pays"], e["gets"] = pile(e["from"], e["unit"]), pile(e["to"], e["unit"]); f["units"] |= {e["pays"]: e["unit"], e["gets"]: e["unit"]}
    main |= f["units"]


def levels(b):
    """How full a tank stands, step by step, from what it held to what it comes to hold."""
    q = alone(b); had = b["flow"]["alone"]["had"]; had = had if had is not None else 0 if q["value"] else 1; top = max(had, q["value"], b["flow"]["alone"]["most"]) or 1
    return [float(v) for v in np.linspace(had / top, q["value"] / top, 5)]


def coin(unit, seed=0):
    """A struck token: milled edge, raised rim, its name across the face."""
    s = 420; y, x = np.mgrid[0:s, 0:s].astype("f4") - s / 2 + .5; d = np.hypot(x, y); an = np.arctan2(y, x); R = s / 2 - 6; soft = lambda q, w=1.6: 1 / (1 + np.exp(np.clip(-q / w, -60, 60)))
    z = 1.0 * soft(R - 4 - d) - .55 * soft(R - 30 - d) + .10 * np.sin(an * 96) * soft(d - R + 17) + .10 * np.cos((d - R * .5) * .42) * soft(R - 44 - d, 5) * soft(d - R * .60, 4)
    f = stock.fit(unit, "AlfaSlabOne-Regular", R * 1.18, 170); w = stock.letters(s, s, lambda q: (q.text((s / 2, s / 2), unit, fill=255, font=f, anchor="mm"), [q.regular_polygon((s / 2, s / 2 + k * R * .60, 9), 4, fill=255) for k in (-1, 1)]))
    z = cv2.GaussianBlur((z + .75 * w).astype("f4"), (0, 0), 1.3) + .02 * stock.noise(s, s, 5, seed, 3); gy, gx = np.gradient(z * 9); lit = np.clip(.80 - .62 * gx - .80 * gy, .12, 1.9) * (.90 + .16 * np.cos(an * 2 + 2.2)) + .10 * w
    tint = np.array(METAL.get(unit.upper()) or OTHERS[sum(map(ord, unit)) % len(OTHERS)], "f4") / 255; rgb = tint * lit[..., None] + np.maximum(lit - 1.05, 0)[..., None] * .55
    return stock.pack(rgb, soft(R - d, .7))


def heap(units, w, h, spots, size, seed):
    """Many coins thrown together, the nearest last, each turned its own way and shading the ones under it."""
    r = np.random.default_rng(seed); face = {u: coin(u, seed).astype("f4") / 255 for u in units}; out = np.zeros((h, w, 4), "f4")
    for i, (x, y, unit, flat) in enumerate(spots):
        s = size * r.uniform(.94, 1.06); a = r.uniform(-.7, .7); k = s / 420; f = flat * r.uniform(.85, 1.1); lean = r.uniform(-.5, .5); c, n = np.cos(lean), np.sin(lean); m = np.array([[c, -n], [n, c]]) @ np.diag([1, min(f, 1)]) @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) * k
        put = lambda dx, dy: cv2.warpAffine(face[unit], np.column_stack([m, np.array([x + dx, y + dy]) - m @ [210, 210]]).astype("f4"), (w, h), flags=cv2.INTER_AREA)
        fall = cv2.GaussianBlur(put(3, 7)[..., 3], (0, 0), 5)[..., None] * .55; out[..., :3] *= 1 - fall
        for dy in (size * .07, size * .035, 0):   # its edge has thickness
            q = put(0, dy); q[..., :3] *= .45 if dy else r.uniform(.82, 1.08); al = q[..., 3:]; out[..., :3] = out[..., :3] * (1 - al) + q[..., :3] * al; out[..., 3:] = np.maximum(out[..., 3:], al)
    return out


def bar(img, box, tint, round_=10, upright=False):
    """A length of polished metal."""
    x0, y0, x1, y1 = box; h, w = img.shape[:2]; m = np.zeros((h, w), "u1"); cv2.rectangle(m, (x0 + round_, y0), (x1 - round_, y1), 255, -1); cv2.rectangle(m, (x0, y0 + round_), (x1, y1 - round_), 255, -1)
    for cx in (x0 + round_, x1 - round_):
        for cy in (y0 + round_, y1 - round_): cv2.circle(m, (cx, cy), round_, 255, -1)
    y, x = np.mgrid[0:h, 0:w].astype("f4"); u = np.clip((x - x0) / (x1 - x0) if upright else (y - y0) / (y1 - y0), 0, 1); lit = .48 + .62 * np.exp(-((u - .28) / .13) ** 2) + .22 * np.exp(-((u - .8) / .1) ** 2) - .22 * u; a = cv2.GaussianBlur(m.astype("f4") / 255, (0, 0), .8)[..., None]
    img[..., :3] = img[..., :3] * (1 - a) + np.array(tint) * lit[..., None] * a; img[..., 3:] = np.maximum(img[..., 3:], a)


def vessel(kind, units, seed=0, level=1.0):
    """A pool is a clear tank that holds both coins of the swap; a mixer is a clear drum that tumbles everyone's coins together until none can be told apart."""
    units = [u or "$" for u in units] or ["$"]; level = max(level, .2) if level > 0 else 0; r = np.random.default_rng(seed); steel, brass = (.74, .75, .76), (.86, .66, .34)
    if kind == "pool":
        w, h = 1240, 900; x0, x1, y0, y1 = 70, w - 70, 90, h - 80; size = 150; spots = []
        for row in range(9):
            for x in np.arange(x0 + 75, x1 - 60, 76):
                y = y1 - 62 - row * 50 + r.uniform(-14, 14); top = y1 - (380 + 45 * np.sin((x - x0) / (x1 - x0) * 6.3 + 1)) * level
                if y > top and level: spots.append((x + r.uniform(-18, 18), y, units[int((x - x0) / (x1 - x0) * len(units) + r.normal(0, .16)) % len(units) if len(units) > 1 else 0], .62))
        pane = np.zeros((h, w), "f4"); pane[y0:y1, x0:x1] = 1
    else:
        w, h = 1160, 1080; cx, cy, R = 580, 450, 385; size = 142; spots = []
        for row in range(11):
            for x in np.arange(cx - R, cx + R, 74):
                x, y = x + r.uniform(-24, 24), cy + R - 78 - row * 50 + r.uniform(-20, 20)
                if np.hypot(x - cx, y - cy) < R - 78 and y > cy - 60 + .32 * (x - cx) - 40 * np.sin(x / 90): spots.append((x, y, units[r.integers(len(units))], r.uniform(.35, 1)))
        spots += [(cx + np.cos(a) * q, cy + np.sin(a) * q, units[r.integers(len(units))], r.uniform(.3, .9)) for a, q in ((-1.0, 250), (-1.6, 205), (-2.2, 260), (-.5, 285), (-1.35, 300))]   # some are in the air
        y, x = np.mgrid[0:h, 0:w].astype("f4"); pane = np.clip((R - np.hypot(x - cx, y - cy)) / 1.5, 0, 1)
    coins = heap(units, w, h, spots, size, seed); y, x = np.mgrid[0:h, 0:w].astype("f4"); out = np.zeros((h, w, 4), "f4"); depth = np.array([.62, .73, .74]) * (.92 - .42 * (y / h))[..., None]
    if kind != "pool":
        for a in (-1, 1): p = np.array([[cx + a * 60, cy], [cx + a * 110, cy], [cx + a * 330, h - 62], [cx + a * 270, h - 62]], "i4"); m = cv2.GaussianBlur(cv2.fillPoly(np.zeros((h, w), "f4"), [p], 1.0), (0, 0), .8)[..., None]; out[..., :3] = out[..., :3] * (1 - m) + np.array(steel) * (.72 - .12 * a) * m; out[..., 3:] = np.maximum(out[..., 3:], m)
        bar(out, (170, h - 86, w - 170, h - 40), steel, 14)
    p = pane[..., None]; out[..., :3] = out[..., :3] * (1 - p) + depth * p; out[..., 3:] = np.maximum(out[..., 3:], p); al = coins[..., 3:] * p; out[..., :3] = out[..., :3] * (1 - al) + coins[..., :3] * al
    glare = np.exp(-((x + y * .55 - w * .42) / 46) ** 2) * .30 + np.exp(-((x + y * .55 - w * .53) / 16) ** 2) * .22
    if kind == "pool":
        out[..., :3] += (glare * pane)[..., None]; bar(out, (44, 62, w - 44, 104), steel, 12); bar(out, (44, h - 96, w - 44, h - 44), steel, 12)
        for q in (44, w - 82): bar(out, (q, 62, q + 38, h - 44), steel, 12, True)
    else:
        d = np.hypot(x - cx, y - cy); out[..., :3] += ((glare * .8 + .5 * np.exp(-((d - R + 26) / 9) ** 2) * np.clip(-(x - cx) / R - (y - cy) / R, 0, 1)) * pane)[..., None]; ring = np.clip(17 - np.abs(d - R), 0, 1)[..., None]; an = np.arctan2(y - cy, x - cx)
        out[..., :3] = out[..., :3] * (1 - ring) + np.array(steel) * (.72 + .36 * np.cos(an * 2 + 1.6) + .2 * np.cos((d - R) / 6))[..., None] * ring; out[..., 3:] = np.maximum(out[..., 3:], ring)
        bar(out, (cx + R - 20, cy - 20, cx + R + 120, cy + 20), steel, 12); bar(out, (cx + R + 84, cy - 20, cx + R + 124, cy + 170), steel, 12, True); bar(out, (cx + R + 58, cy + 140, cx + R + 150, cy + 200), brass, 22)
    return stock.pack(out[..., :3], out[..., 3])
