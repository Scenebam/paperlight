"""Paper people and animals on split pins: how they stand, walk, sit, reach and feel. A pose is a set of angles; the ground is always found from the lowest foot, so nobody floats or sinks."""
import math
import random

import numpy as np

import cutouts
from acts import clamp, ease
from case_kit import held
from cutouts import BEASTS, BUILD, FINS, SEATS, THINGS, WINGS, size_of
from lens import Item
from tally import texture

REST = {"lean": 0, "nod": 0, "tn": .05, "tf": -.07, "kn": .04, "kf": .04, "sn": .06, "sf": -.08, "en": .15, "ef": .15, "roll": 0, "seat": 0, "up": 0}
POSES = {
    "stand": {}, "sit": {"tn": 1.50, "tf": 1.42, "kn": 1.50, "kf": 1.42, "sn": .55, "sf": .45, "en": .75, "ef": .8, "seat": 1}, "ground": {"tn": 1.85, "tf": 1.70, "kn": 1.55, "kf": 1.25, "sn": .7, "sf": .6, "en": .5, "ef": .5, "lean": -.08, "seat": 2}, "kneel": {"tn": 1.35, "kn": 1.45, "tf": -.12, "kf": 1.45, "lean": .12, "sn": .7, "sf": .6, "en": .7, "ef": .7},
    "lie": {"roll": 1.53, "tn": .03, "tf": .10, "kn": .05, "kf": .12, "sn": .06, "sf": .02, "en": .12, "seat": 3}, "sleep": {"roll": 1.53, "tn": .10, "tf": .18, "kn": .20, "kf": .28, "sn": .22, "sf": .1, "en": .8, "nod": .05, "seat": 3},
    "wave": {"sn": 2.55, "en": .45}, "cheer": {"sn": 2.65, "sf": 2.35, "en": .3, "ef": .4, "nod": -.16, "lean": -.05}, "cry": {"nod": .42, "lean": .16, "sn": 1.0, "sf": .95, "en": 2.0, "ef": 2.0}, "read": {"sn": .75, "sf": .85, "en": 1.25, "ef": 1.15, "nod": .30}, "write": {"sn": .85, "en": .85, "sf": .6, "ef": .9, "nod": .34, "lean": .18},
    "look_up": {"nod": -.42, "lean": -.08}, "look_down": {"nod": .42, "lean": .06}, "point": {"sn": 1.60, "en": .02}, "reach": {"sn": 1.45, "sf": 1.25, "en": .12, "ef": .2, "lean": .14}, "hug": {"sn": 1.40, "sf": 1.20, "en": .75, "ef": .85, "lean": .10, "nod": .12}, "give": {"sn": 1.30, "en": .30, "lean": .08}, "pray": {"sn": .80, "sf": .80, "en": 1.75, "ef": 1.75, "nod": .32},
    "think": {"sn": .85, "en": 2.25, "sf": .35, "ef": 1.5, "nod": .14}, "shrug": {"sn": .5, "sf": -.4, "en": 1.8, "ef": 1.5, "nod": -.1}, "shout": {"sn": 1.0, "en": 2.1, "nod": -.12, "lean": .12, "sf": -.3}, "phone": {"sn": .90, "en": 2.45, "nod": .05}, "carry": {"sn": .90, "sf": .80, "en": .85, "ef": .95, "lean": -.07}, "talk": {"sn": .75, "en": 1.15, "sf": .1}, "ride": {"tn": 1.0, "tf": .7, "kn": 1.0, "kf": .9, "sn": .95, "sf": .9, "en": .25, "ef": .3, "lean": .22, "seat": 1}, "push": {"sn": 1.40, "sf": 1.25, "en": .25, "ef": .35, "lean": .38, "tn": .55, "kn": .75, "tf": -.45, "kf": .1},
    "pull": {"sn": 1.45, "sf": 1.3, "en": .1, "ef": .1, "lean": -.38, "tn": .55, "kn": .3, "tf": -.05, "kf": .4}, "crouch": {"tn": 1.75, "tf": 1.45, "kn": 2.25, "kf": 2.05, "lean": .55, "sn": .9, "sf": .8, "en": 1.3, "ef": 1.2, "nod": .15}, "work": {"sn": .85, "sf": .65, "en": .95, "ef": 1.05, "lean": .14, "nod": .28}, "dig": {"sn": 1.0, "sf": .7, "en": .4, "ef": .9, "lean": .34, "tn": .4, "kn": .5, "tf": -.2, "kf": .15},
    "play": {"sn": .55, "sf": .75, "en": 1.45, "ef": 1.35, "nod": .16}, "eat": {"sn": .70, "en": 2.0, "sf": .5, "ef": 1.2, "nod": .12}, "leap": {"tn": 1.0, "kn": .9, "tf": -.7, "kf": .7, "sn": 2.3, "sf": 1.6, "en": .3, "ef": .3, "nod": -.12}, "hands": {"sn": -.55, "sf": .62, "en": .08, "ef": .08}, "drop": {"sn": 2.2, "sf": 1.9, "en": .5, "ef": .6, "tn": .5, "tf": -.35, "kn": .6, "kf": .8, "roll": .5}, "tremble": {"sn": .75, "sf": .7, "en": 2.0, "ef": 1.9, "nod": .2, "lean": .1, "tn": .12, "kn": .2, "tf": .04, "kf": .2}}
HELD = {"read": (1.0, .15), "carry": (1.25, 0), "work": (.8, 0), "play": (1.2, 0)}   # how large a thing is in the hands


def seated(name):
    """The same thing done sitting down: the legs sit, the hands and head do as they did."""
    both = f"sit:{name}"
    if both not in POSES: POSES[both] = {**POSES["sit"], "sn": .2, "sf": .15, "en": .5, "ef": .5, **{k: v for k, v in POSES.get(name, {}).items() if k in ("sn", "sf", "en", "ef", "nod", "lean")}}
    return both


def posed(name): return {**REST, **POSES.get(name, {})}
def between(a, b, u): return {k: a[k] + (b[k] - a[k]) * u for k in REST}


def walking(dist, h, fast=0.0):
    """Legs and arms after so far a walk. The stride is as long as the legs reach, so the foot on the ground stays where it is."""
    p = dist / (h * (.74 + .62 * fast)) * math.tau; a = .42 + .34 * fast; q = lambda p: max(math.cos(p), 0) ** 1.3
    return {**REST, "tn": a * math.sin(p) + .05 * fast, "tf": -a * math.sin(p) + .05 * fast, "kn": .08 + (.80 + .6 * fast) * q(p), "kf": .08 + (.80 + .6 * fast) * q(p + math.pi), "sn": -(.40 + .5 * fast) * math.sin(p), "sf": (.40 + .5 * fast) * math.sin(p), "en": .22 + 1.1 * fast, "ef": .22 + 1.1 * fast, "lean": .03 + .17 * fast, "nod": -.02 - .1 * fast, "up": .055 * fast * abs(math.sin(p + .6))}


def alive(name, t, seed=0):
    """The small movement inside a pose: a hand that waves, shoulders that sob, a chest that breathes."""
    p = posed(name); q = seed * 1.7; name = name.split(":")[-1]; p["lean"] += .012 * math.sin(t * 1.7 + q); p["nod"] += .022 * math.sin(t * 1.1 + q * 2); p["sn"] += .02 * math.sin(t * 1.7 + q)
    if name == "wave": p["en"] += .42 * math.sin(t * 9)
    elif name == "cheer": p["sn"] += .20 * math.sin(t * 9); p["sf"] += .20 * math.sin(t * 9 + 1.5); p["up"] += .05 * abs(math.sin(t * 6))
    elif name == "cry": p["lean"] += .035 * math.sin(t * 9)
    elif name in ("work", "write", "eat"): p["en"] += .20 * math.sin(t * 6.5); p["sn"] += .10 * math.sin(t * 6.5 + 1)
    elif name == "play": p["en"] += .22 * math.sin(t * 10); p["nod"] += .06 * math.sin(t * 5)
    elif name == "dig": u = math.sin(t * 3.6); p["lean"] += .16 * u; p["sn"] += .4 * u; p["sf"] += .3 * u
    elif name == "talk": p["en"] += .35 * math.sin(t * 5.2) * (.6 + .4 * math.sin(t * 1.3)); p["nod"] += .05 * math.sin(t * 6)
    elif name == "ride": a, b = math.sin(t * 7), math.cos(t * 7); p.update(tn=.95 + .32 * a, tf=.95 - .32 * a, kn=1.05 + .42 * b, kf=1.05 - .42 * b)
    elif name == "tremble": p["lean"] += .018 * math.sin(t * 41); p["en"] += .05 * math.sin(t * 47)
    elif name == "shout": p["nod"] += .06 * math.sin(t * 8)
    elif name == "dance":
        u = math.sin(t * 5.2 + q); v = math.cos(t * 5.2 + q); (p["seat"] or p.update(tn=.30 * u, tf=-.30 * u, kn=.5 * max(v, 0) + .1, kf=.5 * max(-v, 0) + .1, up=.05 * abs(v))); p.update(lean=.14 * u, sn=1.7 + .9 * u, sf=1.3 - .9 * u, en=.7, ef=.7, nod=-.10 * u)
    return p


def wears(id, key, a):
    """The papers one person or animal needs."""
    look = a["look"]; P = lambda part, **k: (texture(id, f"{key}:{part}{'-far' if k.get('far') else ''}"), ("cut-person" if look in BUILD else "cut-animal", {**{q: a.get(q) for q in ("look", "seed", "wears")}, "part": part, **k}))
    if look in BUILD: made = [P(f"head-{f}") for f in cutouts.FACES] + [P(q) for q in ("trunk", "arm", "fore", "thigh", "shin")] + [P(q, far=True) for q in ("arm", "fore", "thigh", "shin")] + ([P("gown"), P("lap")] if gowned(a) else [])
    elif look in BEASTS: made = [P("body"), P("head"), P("tail"), P("leg"), P("leg", far=True)]
    elif look in WINGS: made = [P("body"), P("wing"), P("wing", far=True)] + ([P("leg")] if look not in ("butterfly", "bee") else [])
    else: made = [P("body"), P("tail")]
    return dict(made)


def gowned(a): q = cutouts.dressed(a); w = q["wears"]; return a["look"] in cutouts.DRESS and (q["long"] != 1 or w in ("bride", "queen")) and w not in ("doctor", "worker", "soldier", "astronaut", "police", "pilot")


def sheet(tex, m, w, h, px, py, z, rz, face, **more):
    """One piece hung from a joint. px is where the joint is on the body and how far along the piece it sits, py how far up the piece, from its middle; `face` turns the whole body to left or right, and thin as it turns."""
    c, s = math.cos(rz), math.sin(rz); jx, ox, jy = px; x, y = jx - (c * ox - s * py), jy - (s * ox + c * py); f = -1 if face < 0 else 1; k = max(abs(face), .04); q = np.eye(4); q[:2, :2] = [[c, -s * f], [s * f, c]]; q[0, 3], q[1, 3], q[2, 3] = x * f, y, z; q[0] *= k
    return Item(tex, w=w, h=h, basis=m @ q, uv=(0, 0, 1, 1) if f > 0 else (1, 0, -1, 1), fibre=.35, **more)


KNEE = lambda long: long + .058   # both halves of a leg reach past the knee, so that it stays whole however far it bends
SHIN = lambda long: long + .056
BONE = -19 / 92   # the shin is not in the middle of its paper: the foot needs the room in front


def human(id, key, a, m, p, face=1.0, mood="calm", hold=None, k=1.0, seat=None):
    """A person standing at m with their feet on it, in pose p. `hold` is a thing in the near hand: (paper, width, height, where it is gripped). Returns the pieces and where the near hand is, in m's own measure."""
    H, hr, TL, LU, LL, AU, AF, B = BUILD[a["look"]]; H *= k; T = lambda q: texture(id, f"{key}:{q}"); roll = p["roll"]; R = lambda x, y, r: (x * math.cos(r) + y * math.sin(r), -x * math.sin(r) + y * math.cos(r))   # leaning forward is turning clockwise
    if p["sn"] > 1.9: p = {**p, "sn": -p["sn"], "en": -p["en"]} if p["sf"] > 1.9 or hold else {**p, "sn": p["sf"], "sf": p["sn"], "en": p["ef"], "ef": p["en"]}   # an arm goes up beside the face, never across it
    leg = lambda t, kn: ((LU * math.sin(t), -LU * math.cos(t)), (LU * math.sin(t) + LL * math.sin(t - kn), -LU * math.cos(t) - LL * math.cos(t - kn) - .025)); low = min(y for t, q in ((p["tn"], p["kn"]), (p["tf"], p["kf"])) for _, y in leg(t, q)); knee = min(y for t, q in ((p["tn"], p["kn"]), (p["tf"], p["kf"])) for y in (leg(t, q)[0][1] - .03,)); low = min(low, knee)
    hip = -low; s = p["seat"]
    if s and s <= 1: hip = hip * (1 - s) + s * ((seat or 0) / H + .05 if seat is not None else LL + .06)
    elif 1 < s <= 2: hip = hip * (2 - s) + (s - 1) * .06 if s < 2 else .06
    elif s > 2: hip = .075 + (seat or 0) / H
    hip = max(hip, .055) + p["up"]; q = p["lean"] + roll; made = []
    def limb(name, at, ang, long, w, h, z, joint=.04, off=0.0):   # hangs down and swings forward by ang; `off` is where the bone runs across the piece, from its middle
        made.append(sheet(T(name), m, w * H, h * H, (at[0] * H, off * w * H, at[1] * H), (h / 2 - joint) * H, z, ang, face)); return at[0] + long * math.sin(ang), at[1] - long * math.cos(ang)
    hx = 0.0; chest = R(0, TL, q); apart = lambda o: (hx + chest[0] * .87 + o * math.cos(q), hip + chest[1] * .87 - o * math.sin(q)); sh, fsh = apart(-B * .42), apart(B * .36); neck = (hx + chest[0], hip + chest[1]); near_hip, far_hip = -B * .17 * math.cos(roll), B * .19 * math.cos(roll); wide = B * 1.18
    limb("thigh-far", (hx + far_hip, hip), p["tf"] - roll, LU, KNEE(LU) * 56 / 110 * .92, KNEE(LU), -.05, .025); kf = (hx + far_hip + LU * math.sin(p["tf"] - roll), hip - LU * math.cos(p["tf"] - roll)); limb("shin-far", kf, p["tf"] - roll - p["kf"], LL, SHIN(LL) * 92 / 124, SHIN(LL), -.06, .031, BONE)
    ef = limb("arm-far", fsh, p["sf"] - q * .6, AU, (AU + .05) * .44, AU + .05, -.07, .025); limb("fore-far", ef, p["sf"] - q * .6 + p["ef"], AF, (AF + .04) * 44 / 116, AF + .04, -.08, .015)
    f = T(f"head-{mood}"); hw = hr * 2 / 100 * 170; hh = hr * 2 / 100 * 190; n = q + p["nod"]; made.append(sheet(f, m, hw * H, hh * H, (neck[0] * H, -.02 * H, (neck[1] - .012) * H), -(.5 - 22 / 190) * hh * H, .0, -n, face))
    made.append(sheet(T("trunk"), m, wide * H, (TL + .05) * H, (hx * H, 0, hip * H), -(TL / 2 + .005) * H, .02, -q, face))
    t = p["tn"] - roll; kx, ky = limb("thigh", (hx + near_hip, hip), t, LU, KNEE(LU) * 56 / 110 * .92, KNEE(LU), .03, .025); limb("shin", (kx, ky), t - p["kn"], LL, SHIN(LL) * 92 / 124, SHIN(LL), .025, .031, BONE)
    if gowned(a) and (p["tn"] + p["tf"]) / 2 - roll > .85: g = (p["tn"] + p["tf"]) / 2 - roll; u = LU / 87 * 130; made.append(sheet(T("lap"), m, u * 176 / 130 * H, u * H, (hx * H, (29 - 88) / 130 * u * H, hip * H), (104 - 65) / 130 * u * H, .045, g - 1.5, face))
    elif gowned(a): g = (p["tn"] + p["tf"]) / 2 - roll; open_ = min(1.0 + .5 * abs(p["tn"] - p["tf"]), 1.35); gl = LU * 1.35; made.append(sheet(T("gown"), m, gl * 1.05 * open_ * H, gl * H, (hx * H, 0, (hip + .03) * H), (gl / 2 - .02) * H, .045, g, face))
    ex, ey = limb("arm", sh, p["sn"] - q * .6, AU, (AU + .05) * .44, AU + .05, .07, .025); far = p["sn"] - q * .6 + p["en"]; tip = (ex + AF * math.sin(far), ey - AF * math.cos(far)); f = -1 if face < 0 else 1
    if hold: tex, w, h, grip = hold; made.append(sheet(tex, m, w, h, (tip[0] * H, 0, tip[1] * H), grip * h, .085, -(q * .3) + .06 * math.sin(far), face))
    limb("fore", (ex, ey), far, AF, (AF + .04) * 44 / 116, AF + .04, .10, .015)
    return made, (tip[0] * H * f, tip[1] * H, (hip + (TL + 2 * hr) * max(math.cos(q), .12)) * H)


def beast(id, key, a, m, t, dist=0.0, go=0.0, face=1.0, pose="stand", k=1.0):
    """An animal on four legs. `dist` is how far it has gone, `go` how much it is moving (0 to 1; 2 is a run)."""
    H, _, _, long, leg, neck, *_ = BEASTS[a["look"]]; H *= k; u = H / 100; T = lambda q: texture(id, f"{key}:{q}"); L = (100 * long + 20) * u; D = (100 * (1 - leg) + 4) * u; lw = {"elephant": 48, "bear": 42, "horse": 29, "deer": 25, "pig": 34, "cow": 33, "camel": 28}.get(a["look"], 31) * u; lh = (100 * leg + 20) * u; made = []; run = max(go - 1, 0); ph = dist / (H * (1.1 + .9 * run)) * math.tau; swing = min(go, 1) * (.36 + .30 * run)
    pitch, sink, legs = 0.0, 0.0, [swing * math.sin(ph + q) for q in ((0, math.pi, math.pi / 2, 3 * math.pi / 2) if not run else (0, math.pi * .85, .5, math.pi * 1.35))]   # near fore, near hind, far fore, far hind
    if pose == "sit": pitch, sink, legs = .50, .20 * H, [.0, 1.25, .05, 1.2]
    elif pose in ("sleep", "lie"): sink, legs = (leg - .06) * H, [1.45, 1.45, 1.40, 1.40]
    elif pose == "leap": pitch, legs = .22 , [.9, -.8, .7, -.95]
    hop = .10 * H * run * abs(math.sin(ph / 1)); base = leg * H - sink + hop + .012 * H * math.sin(t * 2); c, s = math.cos(pitch), math.sin(pitch); at = lambda x, y: (x * c - y * s, base + D * .42 + x * s + y * c)
    def part(q, x, y, w, h, px, py, z, rz): X, Y = at(x, y); made.append(sheet(T(q), m, w, h, (X, px, Y), py, z, rz, face))
    for name, x, z, q in (("leg-far", L * .33, -.06, legs[2]), ("leg-far", -L * .33, -.06, legs[3])): X, Y = at(x, -D * .30); made.append(sheet(T(name), m, lw, lh, (X, 0, Y), lh * .5 - .05 * lh, z, q, face))
    up = BEASTS[a["look"]][8] in ("up", "long"); w = 40 * u * 1.1; wag = (.30 * math.sin(t * 9) if a["look"] in ("dog",) else .12 * math.sin(t * 2.1)) + pitch; part("tail", -L * .47, D * .24, w, 78 * u * 1.1, (8 if up else 18) * 1.1 * u - w / 2, (78 / 2 - 14) * u * (-1 if up else 1), -.03, wag + (.75 if up else 0)); part("body", 0, 0, L, D, 0, 0, 0, pitch)
    img = cutouts.beast(a["look"], "head")[0]; hw, hh = img[0] * u, img[1] * u; nod = {"eat": -1.05, "sleep": -.55, "lie": -.1}.get(pose, 0) + .05 * math.sin(t * 1.4) + (.06 * math.sin(ph) if go else 0) + (.12 * abs(math.sin(t * 7)) if pose == "shout" else 0); part("head", L * .36, D * .20, hw, hh, 24 * u - hw / 2, -(hh / 2 - 16 * u), .05, nod)
    for x, z, q in ((L * .33, .07, legs[0]), (-L * .33, .07, legs[1])): X, Y = at(x, -D * .30); made.append(sheet(T("leg"), m, lw, lh, (X, 0, Y), lh * .5 - .05 * lh, z, q, face))
    return made, (L * .62 * (1 if face >= 0 else -1), base + D * .8, base + D)


def bird(id, key, a, m, t, fly=0.0, dist=0.0, go=0.0, face=1.0, pose="stand", k=1.0):
    """A bird, a bee or a butterfly; `fly` from 0, wings folded, to 1, beating."""
    look = a["look"]; H = WINGS[look][0] * k; u = H / 90; T = lambda q: texture(id, f"{key}:{q}"); beat = math.sin(t * (30 if look == "bee" else 11 if look != "eagle" else 6)); f = 1 if face >= 0 else -1
    if look == "butterfly":
        q = .25 + .75 * abs(math.cos(t * 7)); w, h = 60 * u * q, 100 * u; return [Item(T("body"), w=20 * u, h=100 * u, basis=held(m, y=H * .5, rz=-.35 * f), fibre=.3), *(Item(T("wing"), w=w, h=h, basis=held(held(m, y=H * .5, z=.02, rz=-.35 * f), x=s * w * .52), uv=(0, 0, 1, 1) if s > 0 else (1, 0, -1, 1), fibre=.3) for s in (-1, 1))], (0, H * .5, H)
    size = (100, 70) if look == "bee" else (138, 90); w, h = size[0] * u, size[1] * u; legs = 30 * u if look != "bee" else 0; peck = -.75 * max(math.sin(t * 5), 0) if pose == "eat" else 0; y = legs * .8 + h * .46 if fly < .5 else h / 2; made = []; tip = .10 * beat * fly + peck; hop = .10 * H * abs(math.sin(dist / H * 6)) * min(go, 1)
    if look != "bee" and fly < .5: made += [sheet(T("leg"), m, 24 * u, 34 * u, (x * u, 0, legs + hop), 14 * u, z, .4 * go * math.sin(dist / H * 7 + p), face) for x, z, p in ((-4, .03, 0), (8, -.03, 3.1))]
    wing = (110 * u, 66 * u) if look != "bee" else (50 * u, 60 * u); ang = fly * (.55 + .95 * beat); fold = -.10
    if fly: made.append(sheet(T("wing-far"), m, wing[0] * .95, wing[1], (4 * u, wing[0] * .43, y + hop + 6 * u), 14 * u, -.05, -(ang * .8 + .2) if look != "bee" else .3 * beat, face))
    made.append(sheet(T("body"), m, w, h, (0, 0, y + hop), 0, 0, tip, face)); made.append(sheet(T("wing"), m, *wing, (14 * u if look != "bee" else 6 * u, wing[0] * .43 if look != "bee" else 0, y + hop + (4 if look != "bee" else 14) * u), 10 * u if look != "bee" else -24 * u, .05, -ang if fly and look != "bee" else fold if look != "bee" else .4 * beat, face)); return made, (w * .45 * f, y, h + legs)


def fish(id, key, a, m, t, dist=0.0, go=0.0, face=1.0, k=1.0):
    look = a["look"]; H = FINS[look][0] * k; u = H / 92; T = lambda q: texture(id, f"{key}:{q}"); bw, bh = (150, 80) if look == "turtle" else (200, 92); w = math.sin(t * (2.6 + 3 * go) + dist) * (.18 + .2 * go); y = H * .55; made = []
    if look != "turtle": tw = 56 * u; q = max(.35, math.cos(w * 2.4)); made.append(sheet(T("tail"), m, tw * q, 90 * u, (-bw * u * .44, tw * q * .45, y), 0, -.02, w * .5, face))
    else: made += [sheet(T("tail"), m, 30 * u, 46 * u, (x * u, 0, y - 8 * u), 20 * u, z, .5 * math.sin(t * 3 + p), face) for x, z, p in ((-34, -.03, 0), (24, -.03, 2), (-26, .04, 3), (30, .04, 5))]
    made.append(sheet(T("body"), m, bw * u, bh * u, (0, 0, y), 0, 0, .06 * w, face)); return made, (bw * u * .5 * (1 if face >= 0 else -1), y, H)


def prop(id, key, look, m, k=1.0, face=1.0, rz=0.0, turned=0.0, **more):
    """A thing standing on its foot at m."""
    w, h = size_of(look); w, h = w * k, h * k; return [sheet(texture(id, key), m, w, h, (0, 0, 0), -h / 2, 0, rz, face, **more)]


def paper(id, key, look): return {texture(id, key): ("cut-thing", {"look": look})}
