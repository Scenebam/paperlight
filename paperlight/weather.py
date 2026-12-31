"""What falls and blows through a place: cut-paper rain, snow, leaves and dust, with the light and the sound that go with them."""
import functools
import math
import re

import numpy as np

import physics
import stock
from acts import ease
from lens import Item

OUTSIDE = ("sky", "night", "sea", "hills", "forest", "city", "city-night", "harbor", "desert", "market", "village", "street", "park", "farm", "mountains", "snowfield", "road", "beach", "lake", "garden", "island", "marina", "deck")
KINDS = {   # what is in the air, how many, how fast it falls and is carried, how much paper stirs, the light on it
    "rain": dict(bits=(("rain", 150, 15.0, -2.2),), stir=.25, light=(.70, .80, .90)),
    "storm": dict(bits=(("rain", 230, 19.0, -8.5), ("leaf", 7, 1.2, -9.0)), stir=1.0, light=(.50, .60, .78)),
    "snow": dict(bits=(("snow", 150, 1.5, -.7),), stir=.2, light=(.86, .93, 1.02)),
    "wind": dict(bits=(("leaf", 26, .7, -7.0),), stir=.8, light=(1.0, 1.0, .98)),
    "dust": dict(bits=(("grit", 130, .35, -6.5),), veil=("dust", 5, -2.6), stir=.6, light=(1.06, .97, .84)),
    "fog": dict(bits=(), veil=("fog", 6, -.55), stir=.05, light=(.94, .98, 1.0)),
}
MEANS = {"rain": "falls in cut-paper streaks", "storm": "driving rain, torn leaves and lightning", "snow": "drifts down in paper flakes", "wind": "leaves and scraps tumble past", "dust": "a brown haze and grit blow through", "fog": "pale sheets drift between the layers"}
INDOORS = ("counter", "flaps", "jar", "strokes", "abacus", "tank", "dominoes", "receipt", "people", "share", "rank", "ratio", "ledger", "balance", "tower", "gauge", "measure")
SIZE = {"rain": (.030, .95), "snow": (.15, .15), "leaf": (.46, .34), "grit": (.05, .04)}
WIDE, HIGH = 23.0, 13.0


def outside(b):
    """Whether this beat has weather to film."""
    return bool((b.get("set") or {}).get("weather")) and b.get("ground") in OUTSIDE and b.get("shot") not in INDOORS


ROOMS = ("home", "bedroom", "kitchen", "attic", "classroom", "cafe", "hospital", "office", "church", "prison", "warehouse", "courtroom", "stage", "theatre", "tower", "shop")   # where it is heard from inside
WORDS = (("storm", r"\b(?:thunder(?:storms?|ed|ing|clap)?|lightning|storms?|stormy|hurricane|typhoon|tempest|cyclone|gale|(?:sky|skies|clouds?) (?:had |has |have )?(?:turned|went|gone|grew|grown) black|waves? (?:as high|as tall|as big|the size|higher|taller))\b"), ("rain", r"\b(?:rain(?:s|ed|ing|y|drops?|fall)?|drizzl(?:e|ed|ing)|downpour|monsoon)\b"), ("snow", r"\b(?:snow(?:s|ed|ing|y|flakes?|fall|storm)?|blizzard)\b"),
         ("fog", r"\b(?:fog|foggy|mist|misty)\b"), ("dust", r"\b(?:sandstorms?|dust storms?)\b"), ("wind", r"\b(?:wind(?:s|y)?|gusts?|breeze)\b(?!\s+(?:up|down|turbines?|farms?|power|energy|instruments?))"))
NOT = re.compile(r"\b(?:no|without|never|before the|after the|until the|like|like the|as if it|by|perfect|weather the|weathered the|calm before the|for a|under the weather|a cloud of|acid|media|political|financial|twitter)\s+(?:\w+\s+)?$", re.I)
FIGURE = re.compile(r"^\s*(?:of\s+(?!snow|rain)|down\s+(?:on|like)|clouds? data|in a teacup|white\b|day fund|cone|machine|coat|man\b)", re.I)
ENDS = re.compile(r"\b(?:(?:rain|storm|snow|wind|fog|mist|thunder|blizzard|downpour|clouds?|sky|skies)\s+(?:had\s+|has\s+|finally\s+|slowly\s+|at last\s+)*(stop(?:ped|s)?|ends?|ended|pass(?:ed|es)?|clear(?:ed|s)?|lift(?:ed|s)?|eased|parted|died)|(stopped|stops)\s+(?:raining|snowing)|(?:rain|water|flood|snow|storm)\s+(?:is|was|had|has)\s+(gone)|sun\s+(?:finally\s+)?(?:came|comes|broke|breaks)\s+(?:back\s+)?(out|through))\b", re.I)
LATER = re.compile(r"\b(?:next (?:day|morning|week|month|year|spring|summer)|(?:days?|weeks?|months?|years?|decades?) (?:later|after|passed|went by)|the following (?:day|morning|week)|by morning|in the morning|today|now(?:adays)?)\b", re.I)
HOURS = (("night", r"\b(?:at night|that night|tonight|midnight|nightfall|(?:one|every|all|each|the (?:first|second|third|fourth|fifth|last|same)|a (?:\w+ )?) ?night|after dark|moonlight|moonlit|starlight)\b(?! shift)"), ("dusk", r"\b(?:sunset|dusk|twilight|(?:that|one|in the|every) evening)\b"), ("dawn", r"\b(?:dawn(?! of)|sunrise|daybreak|first light|before sunrise)\b"), ("day", r"\b(?:morning|noon|midday|afternoon|daylight|next day|in broad day)\b"))


OPEN = (("beach", "sea|ocean|beach|shore|coast"), ("city", "city|town|streets?"), ("village", "village"), ("forest", "forest|woods|trees"), ("farm", "farm|fields?"), ("mountains", "mountains?"), ("desert", "desert"), ("lake", "lake|river"), ("garden", "garden|yard"))
FEELS = (("sad", r"\b(?:cried|crying|wept|weeping|in tears|died|dead|death|funeral|grief|griev\w+|mourn\w*|lonely|loneliness|heartbroken|goodbye|sorrow|buried|sadly|sad|miss(?:ed|es) (?:her|him|them)|lost (?:everything|it all|hope)|never came back|gave up)\b"),
         ("wonder", r"\b(?:afraid|scared|terrif\w+|frighten\w*|suddenly|froze|gasp\w*|shock\w*|surpris\w+|astonish\w*|amaz\w+|disbelief|unbelievable|could not believe|couldn't believe|screamed|panic\w*|vanished)\b"),
         ("happy", r"\b(?:smil\w+|laugh\w*|happy|happily|happiest|joy\w*|loved|married|celebrat\w+|proud\w*|delight\w*|hugged|danced|cheer\w*|grateful|relieved|hope returned|reunited)\b"))


def feel(b):
    """How those in a scene take what is being said, and on which word it shows."""
    text = b.get("narration") or ""; rows = [q for q in told(text, FEELS, False) if not re.search(r"\b(?:not|never|no|without|nobody|\w+n't)\s+(?:\w+\s+)?$", text[:q[0]], re.I)]; made = []
    for _, _, mood, word in rows:
        if not made or made[-1]["mood"] != mood: made.append({"cue": word.strip(".,;:!?\"'"), "mood": mood})
    return made[:3]


def told(text, words, bad=True):
    """Where the voice speaks of something in the air itself, and not in a manner of speaking."""
    return sorted((m.start(), m.end(), k, m.group().split()[-1]) for k, w in words for m in re.finditer(w, text, re.I) if not bad or not NOT.search(text[:m.start()]) and not FIGURE.search(text[m.end():]))


def listen(plan):
    """The sky follows the story: it starts to rain on the word, goes on raining in the next scene, and stops when it is said to stop. What the plan asked for itself stands."""
    whole = (plan.get("settings") or {}); kind, spell, hour, age, last = None, 0, None, 0, None
    for b in plan["beats"]:
        if b.get("shot") == "heavens" and b.get("ground") in ROOMS: b["ground"] = next((g for g, w in OPEN if re.search(rf"\b(?:{w})\b", b.get("narration") or "", re.I)), "hills")   # the sky is not seen from the middle of a room
        feels = feel(b) if b.get("shot") == "play" else []
        if feels: b["set"]["feels"] = feels
        now, own, text = b["set"], b.get("settings") or {}, b.get("narration") or ""; later = LATER.search(text); free = b.get("ground") in OUTSIDE and b.get("shot") not in INDOORS
        if later: kind = hour = None; spell = 0
        said = [q for q in told(text, HOURS, False)]
        age = 0 if said else age + (b.get("ground") != last); last = b.get("ground")   # the hour holds where it was named, and for a place or two after
        if said: hour = said[0][2]
        elif age > 2: hour = None
        if b.get("ground") and not now.get("hour") and "hour" not in own and "hour" not in whole and hour and not (hour == "day" and not free): now["hour"] = hour
        if own.get("weather") == "clear" or whole.get("weather") == "clear": kind = None; continue
        asked = now.get("weather"); end = ENDS.search(text); hits = [q for q in told(text, WORDS) if not (end and end.start() <= q[0] < end.end())]
        if any(q[2] in ("storm", "dust") for q in hits): hits = [q for q in hits if q[2] in ("storm", "dust")]
        elif len({q[2] for q in hits}) > 1: hits = [q for q in hits if q[2] != "wind"]
        was = kind; turns = []
        if asked and asked == whole.get("weather") and not hits: hits = []
        if hits and not asked: kind = hits[0][2]
        elif asked: kind = asked
        if hits and not was and hits[0][0] > .3 * len(text) and not (asked and "weather" in whole): turns.append({"cue": hits[0][3].strip(".,;:!?\"'"), "on": True})
        if end and not kind and not was: end = None
        if end: turns.append({"cue": next(q for q in end.groups() if q).split()[0], "on": False}); turns.sort(key=lambda q: text.lower().find(q["cue"].lower()))
        spell = spell + 1 if kind and kind == was else 0
        if kind and spell > 4 and not hits and not asked: kind = None
        if kind and free: now["weather"] = kind; now["spell"] = spell
        elif kind and b.get("ground") in ROOMS and b.get("shot") not in INDOORS and kind in ("rain", "storm", "wind"): now["beyond"] = kind; now["weather"] = None
        if turns and kind: now["turns"] = turns
        if end and (not turns or not turns[-1]["on"]): kind = None; spell = 0


def tidy(plan, say):
    """Weather asked for the whole plan stays out of the rooms; asked for one room, it is said to be left out."""
    for b in plan["beats"]:
        if (b.get("settings") or {}).get("weather") not in (None, "clear") and not outside(b): say(f"{b.get('id')}: there is no weather indoors or on a table; left out")
    listen(plan)


def force(s):
    """How hard it is coming down at each moment: it sets in on its word, and eases off on its word."""
    turns = sorted((s.when({"cue": q["cue"]}), q["on"]) for q in s.set.get("turns") or ()); first = 0.0 if turns and turns[0][1] else 1.0
    def at(t):
        v = first
        for t0, on in turns: v += ((1.0 if on else 0.0) - v) * ease((t - t0 + .15) / (1.5 if on else 2.2))
        return v
    return at


def bake(kind, seed=0):
    if kind == "rain": h, w = 128, 8; y = np.linspace(0, 1, h)[:, None]; return stock.pack(np.ones((h, w, 3), "f4") * np.array([.80, .88, .92]), np.broadcast_to(np.sin(np.pi * y) ** .5 * .62, (h, w)))
    if kind in ("snow", "grit"):
        n = 96; y, x = np.mgrid[:n, :n] - n / 2 + .5; a = np.arctan2(y, x); r = np.hypot(x, y); edge = n * .43 * (1 + .10 * np.sin(a * 6 + seed) + .05 * np.sin(a * 11)); return stock.pack(stock.paper(n, n, "bone" if kind == "snow" else (150, 108, 68), seed, .1) * (1.12 if kind == "snow" else 1), np.clip(edge - r, 0, 1))
    if kind == "ring": n = 128; y, x = np.mgrid[:n, :n] / n * 2 - 1; r = np.hypot(x, y); return stock.pack(np.ones((n, n, 3), "f4") * np.array([.86, .93, .96]), np.clip(1 - np.abs(r - .84) * 11, 0, 1) * .75 + np.clip(1 - np.abs(r - .5) * 14, 0, 1) * .35)
    if kind == "splat": n = 96; y, x = np.mgrid[:n, :n] / n; m = sum(np.clip(1 - np.hypot((x - .5 - d * (1 - y) ** .7) * (9 + 7 * (1 - y)), (y - c) * 3.2), 0, 1) for d, c in ((-.42, .52), (-.2, .36), (0, .28), (.2, .36), (.42, .52))); return stock.pack(np.ones((n, n, 3), "f4") * np.array([.88, .94, .97]), np.clip(m * 1.6, 0, .85))
    if kind == "puddle":
        h, w = 300, 620; y, x = np.mgrid[:h, :w].astype("f4"); u, v = x / w * 2 - 1, y / h * 2 - 1; edge = .82 + .10 * np.sin(np.arctan2(v, u) * 3 + seed) + .06 * np.sin(np.arctan2(v, u) * 7); r = np.hypot(u, v); lines = np.clip(1.4 - np.abs(np.mod(r * 9, 1) - .5) * 14, 0, 1) * .4
        return stock.pack(stock.mark(stock.paper(w, h, (96, 120, 134), seed, .1), lines.astype("f4"), (190, 210, 216), .6, seed, .2), np.clip((edge - r) * 90, 0, 1) * .90)
    if kind == "lay":
        n = 520; y, x = np.mgrid[:n, :n].astype("f4") / n * 2 - 1; a = np.arctan2(y, x); edge = .80 + .07 * np.sin(a * 5 + seed) + .05 * np.sin(a * 11 + 1) + .03 * np.sin(a * 23); r = np.hypot(x, y); c = stock.paper(n, n, (236, 240, 243), seed, .3); return stock.pack(c * (1 - .14 * np.clip((r - edge + .10) * 8, 0, 1))[..., None], np.clip((edge - r) * 120, 0, 1))
    if kind.startswith("bank"):
        w, h = 2400, 520; y, x = np.mgrid[:h, :w].astype("f4"); r = np.random.default_rng(seed); tint = {"rain": (120, 130, 138), "storm": (74, 80, 94), "snow": (178, 186, 194)}[kind.split("-")[1]]; low = np.full(w, 60.0)
        for i in range(26): c, q = (i + r.random() * .7) * w / 26, r.uniform(90, 190); d = np.abs((x[0] - c + w / 2) % w - w / 2); low = np.maximum(low, 250 + .4 * q + np.where(d < q, np.sqrt(np.maximum(q * q - d * d, 0)) * .9 - 90, -400))
        lines = np.clip(1.6 - np.abs(np.mod(low - y, 26) - 13), 0, 1) * np.clip(1 - (low - y) / 260, 0, 1) * .55; rim = np.clip(1 - np.abs(low - y - 5) / 6, 0, 1)
        c = stock.mark(stock.paper(w, h, tint, seed, .5), lines, tuple(int(v * .62) for v in tint), .7, seed, .3); c = c * (1 - rim[..., None]) + rim[..., None] * np.array([.90, .89, .86]); return stock.pack(c, np.clip(low - y, 0, 1))
    if kind == "leaf":
        h, w = 150, 210; y, x = np.mgrid[:h, :w].astype("f4"); u = x / w * 2 - 1; v = (y / h * 2 - 1) - .12 * np.sin(u * 3); body = .82 * (1 - np.abs(u) ** 2.2) ** .9; vein = np.minimum(np.abs(v), np.abs(np.mod(np.abs(v) + u * .8, .34) - .17) + .03) < .035
        c = stock.paper(w, h, (164, 92, 46), seed, .4); return stock.pack(np.where((vein & (np.abs(v) < body))[..., None], c * .62, c), np.clip((body - np.abs(v)) * h / 2.4, 0, 1))
    w, h = 1100, 460; y, x = np.mgrid[:h, :w]; u, v = x / w * 2 - 1, y / h * 2 - 1; soft = np.clip(1 - (u ** 2 + v ** 2), 0, 1) ** 1.3; m = np.clip(.62 + .5 * stock.noise(h, w, 150, seed, 4), 0, 1); return stock.pack(stock.paper(w, h, (226, 226, 214) if kind == "fog" else (190, 142, 92), seed, .1), soft * m * (.60 if kind == "fog" else .52))


MORE = {"rain": ("ring", "splat", "puddle", "bank-rain"), "storm": ("ring", "splat", "puddle", "bank-storm"), "snow": ("lay", "bank-snow")}


def sheets(kind):
    k = KINDS[kind]; return [f"weather:{q[0]}" for q in k["bits"]] + (["weather:snow"] if any(q[0] == "leaf" for q in k["bits"]) else []) + ([f"weather:{k['veil'][0]}"] if k.get("veil") else []) + [f"weather:{q}" for q in MORE.get(kind, ())]


@functools.lru_cache(32)
def seeds(kind, n, seed): return np.random.default_rng(seed).random((n, 7))


def swarm(c, u, v, w, h):
    """Many small pieces as one shape. u and v are the sides of each."""
    s = np.array([[-.5, -.5], [.5, -.5], [.5, .5], [-.5, -.5], [.5, .5], [-.5, .5]]); p = c[:, None] + u[:, None] * (s[None, :, :1] * w[:, None, None]) + v[:, None] * (s[None, :, 1:] * h[:, None, None])
    n = np.cross(u, v); n *= np.where(n[:, 2:] < 0, -1, 1); return p.reshape(-1, 3), np.repeat(n, 6, 0), np.tile(s + .5, (len(c), 1))


def pieces(kind, n, fall, blow, t, seed, pull=1.0):
    """Where everything in the air is at one moment. Light bits have reached the speed the air lets them fall at; rain falls faster the harder it is pulled."""
    r = seeds(kind, n, seed); fall = fall * pull ** .5 * (.8 + .4 * r[:, 2]); blow = blow * (.75 + .5 * r[:, 3]); gust = 1 + .35 * math.sin(t * .9) + .2 * math.sin(t * 2.3); near = .25 + 2.3 * r[:, 4]; loose = {"rain": 0, "snow": .5, "leaf": .8, "grit": .15}[kind]; ph = r[:, 5] * 6.28
    carried = blow * (t + (.35 / .9) * (1 - math.cos(t * .9)) + (.2 / 2.3) * (1 - math.cos(t * 2.3)))   # the gusts, added up, so nothing jumps back
    x = r[:, 0] * WIDE + carried * (.7 + .2 * near) + loose * np.sin(t * (1.1 + r[:, 6]) + ph); y = r[:, 1] * HIGH - fall * t * (.7 + .2 * near) + loose * .5 * np.sin(t * (1.7 + r[:, 6]) + ph * 2); c = np.stack([np.mod(x, WIDE) - WIDE / 2, np.mod(y, HIGH) - HIGH / 2, near], 1); w0, h0 = SIZE[kind]; k = .75 + .5 * r[:, 6]
    if kind == "rain":
        v = np.stack([-blow * gust, fall, fall * 0], 1); v /= np.linalg.norm(v, axis=1, keepdims=True); return swarm(c, np.stack([v[:, 1], -v[:, 0], v[:, 0] * 0], 1), v, w0 * k, h0 * k)
    spin = t * (1.2 if kind == "snow" else 5.0) * (.6 + r[:, 6]) + ph; tip = (.5 if kind == "snow" else 1.15) * np.sin(spin * .8 + ph); ca, sa, cb, sb = np.cos(spin * .5), np.sin(spin * .5), np.cos(tip), np.sin(tip)
    return swarm(c, np.stack([ca, sa, sa * 0], 1), np.stack([-sa * cb, ca * cb, sb], 1), w0 * k, h0 * k)


def flashes(seed, start, end):
    r = np.random.default_rng(seed); made = []; t = start + r.uniform(.7, 1.4)
    while t < end - .3: made.append(t); t += r.uniform(2.6, 4.6)
    return made


def flash(at, t): return max([math.exp(-(t - a) * 9) + .7 * math.exp(-(t - a - .17) * 11) * (t > a + .17) for a in at if 0 <= t - a < 1] or [0])


def starts(s, kind, seed):
    """What every scene with weather has: how strong it is, how much has come down, the wind, the lightning and its thunder."""
    s.air = kind; s.force = f = force(s); base = min(1.0, .30 + .30 * (s.set.get("spell") or 0)) if f(s.start) > .5 else 0.0; fine = np.linspace(s.start, s.end + 2, 160); down = base + np.cumsum([f(q) for q in fine]) * (fine[1] - fine[0]) * .11; stir = KINDS[kind]["stir"]
    s.settled = lambda t: float(min(np.interp(t, fine, down), 1.0)); s.wind = lambda t: .30 + 1.6 * stir * f(t)
    if kind == "storm": s.flashes = [t for t in flashes(seed, s.start, s.end) if f(t) > .5]; s.sounds += [(t + .35, "thunder", .9) for t in s.flashes]; s.jolts += [(t + .4, .35) for t in s.flashes]


def some(mesh, n, f):
    """Only as many of the bits as it is coming down hard."""
    k = 6 * int(round(n * min(max(f, 0), 1))); return tuple(q[:max(k, 6)] for q in mesh)


def bank(s, kind, put):
    """Torn cloud comes down over the sky as the weather sets in, and goes up again when it clears."""
    tex = f"weather:bank-{kind}"
    if kind not in MORE or tex not in s.k.aspect: return
    W = 34.0; h = W / s.k.aspect[tex]
    def clouds(t):
        f = s.force(t)
        if f < .01: return []
        return [put(tex, W + .02, h, (x0 + v * t + W * 1.5) % (2 * W) - W, drop + 5.5 * (1 - f), i, flip) for i, (v, drop) in enumerate(((.22, 1.0), (.42, 0.0))) for x0, flip in ((3 * i, (0, 0, 1, 1)), (3 * i + W, (0, 0, 1, 1)))]
    s.extra.append(clouds)


def around(s, kind, seed, x=0.0, wide=1.0, rows=(-.7, 2.2, 5.2), far=8.0, floor=None):
    """The same air round things that stand up: it falls past them, in front and behind, and lands."""
    k = KINDS[kind]; bits = k["bits"] if s.b.get("ground") not in ("snowfield", "space") else tuple(("snow", n * 5, 1.1, wind * 1.2) if q == "leaf" else (q, n, fall, wind) for q, n, fall, wind in k["bits"]); pull = s.set["gravity"]; starts(s, kind, seed); f = s.force; stands = []; thick = {"rain": (.62, 1.0, 1.4), "snow": (.45, .9, 1.3)}
    for y in rows: m = np.eye(4); m[:3, :3] = [[wide, 0, 0], [0, 0, -1], [0, 1, 0]]; m[:3, 3] = x, y, HIGH / 2 - 1.2; stands.append(m)
    bank(s, kind, lambda tex, w, h, x, low, i, uv: Item(tex, w=w, h=h, basis=m_up(x, far - .75 - .3 * i, 3.5 + low + h / 2), uv=uv, fibre=.7, order=-2.7 + .05 * i))
    def air(t):
        g = f(t)
        if g < .01: return []
        made = [Item(f"weather:{b}", mesh=some(pieces(b, int(n * thick.get(b, (.33, .33, .34))[j]), fall * (1 - .12 * j), wind * (1 - .12 * j), t, seed + i + 7 * j, pull), int(n * thick.get(b, (.33, .33, .34))[j]), g), basis=m, fibre=0 if b == "rain" else .3, gloss=.25 if b == "rain" else 0, shadow=False, order=4 - 2 * j) for i, (b, n, fall, wind) in enumerate(bits) for j, m in enumerate(stands)]
        if k.get("veil"):
            tex, n, v = k["veil"]
            for q in seeds(tex, n, seed): u = (q[0] * 34 + v * t * (.6 + q[2])) % 34 - 17; made.append(Item(f"weather:{tex}", w=(13 + 6 * q[5]) * (.3 + .7 * g), h=(3.6 + 2 * q[6]) * g, basis=stands[int(q[3] * len(stands)) % len(stands)] @ np.array([[1, 0, 0, u], [0, 1, 0, -4.6 + 3.4 * q[1]], [0, 0, 1, q[4]], [0, 0, 0, 1.0]]), fibre=0, gloss=0, shadow=False, order=3 + q[4]))
        return made
    s.extra.append(air)
    if kind in ("rain", "storm"): s.extra.append(lambda t: landing(f(t), t, seed, past=s.scroll(t) if getattr(s, "scroll", None) else 0.0)); 
    if kind in ("rain", "storm") and floor in ("asphalt", "stone", "earth", "grass", "boards", "tiles"): s.extra.append(lambda t: puddles(s.settled(t), seed, s.scroll(t) if getattr(s, "scroll", None) else 0.0))
    if kind == "snow" and floor not in ("snow", "water"): s.extra.append(lambda t: lying(s.settled(t), seed, s.scroll(t) if getattr(s, "scroll", None) else 0.0))


def m_up(x, y, z): return np.array([[1.0, 0, 0, x], [0, .087, -.996, y], [0, .996, .087, z], [0, 0, 0, 1]])


FLAT = np.array([[1.0, 0, 0], [0, 1.0, 0]])


def landing(f, t, seed, n=78, past=0.0):
    """Where the drops hit: a ring that spreads on the ground, and a little crown that stands up out of it."""
    n = max(int(n * f), 1); r = seeds("ring", 78, seed)[:n]; long = .42 + .30 * r[:, 0]; u = t / long + r[:, 1]; turn, u = np.floor(u), np.mod(u, 1); hop = lambda q: np.mod(np.sin(turn * 12.9898 + r[:, q] * 78.233) * 43758.5453, 1); x = np.mod(hop(2) * 22 - past, 22) - 11; y = hop(3) * 9.4 - 3.4; a = np.repeat(FLAT[:1], n, 0); b = np.repeat(FLAT[1:], n, 0); size = (.08 + .46 * u ** .7) * (.7 + .6 * r[:, 4]) * min(f * 1.5, 1)
    up = np.repeat(np.array([[0, .1, .995]]), n, 0); s = .26 * np.sin(np.pi * np.clip(u / .5, 0, 1)) * (.7 + .6 * r[:, 4]) * min(f * 1.5, 1) + 1e-4; z = np.full(n, .035)
    return [Item("weather:ring", mesh=swarm(np.stack([x, y, z], 1), a, b, size, size), fibre=0, gloss=.4, shadow=False, order=-.9), Item("weather:splat", mesh=swarm(np.stack([x, y, s * .45], 1), a, up, s * 1.3, s), fibre=0, gloss=.2, shadow=False, order=-.8)]


def puddles(wet, seed, past=0.0):
    """Water gathers on the ground."""
    made = []
    for i, r in enumerate(seeds("puddle", 9, seed)):
        k = ease((wet - .10 - .5 * r[4]) / .4)
        if k > .02: made.append(Item("weather:puddle", x=((i - 4) * 3.1 + 1.6 * r[0] - past + 16) % 32 - 16, y=-2.3 + 6.6 * ((i * .618 + r[1]) % 1), z=.014 + .001 * i, w=(2.3 + 1.7 * r[2]) * k, h=(1.0 + .7 * r[3]) * k, rz=.3 * (r[5] - .5), fibre=.12, gloss=1.1, shadow=False, order=-4.2))
    return made


def lying(down, seed, past=0.0):
    """Snow settles in patches that meet, until the ground is white."""
    r = seeds("lay", 66, seed); x = (np.arange(66) % 11 - 5) * 3.1 + 1.7 * (r[:, 0] - .5); y = (np.arange(66) // 11) * 2.0 - 4.4 + 1.2 * (r[:, 1] - .5); k = np.clip((down - .62 * r[:, 2]) / .34, 0, 1); k = k * k * (3 - 2 * k) * (3.9 + 1.4 * r[:, 3]) + 1e-4; x = np.mod(x - past + 17, 34) - 17
    a = r[:, 4] * 6.28; z = .010 + .0004 * np.arange(66); return [Item("weather:lay", mesh=swarm(np.stack([x, y, z], 1), np.stack([np.cos(a), np.sin(a), a * 0], 1), np.stack([-np.sin(a), np.cos(a), a * 0], 1), k, k * .8), fibre=.35, gloss=.02, shadow=False, order=-4.1)]


def blow(s, kind, seed):
    """Fill the air of a scene, and let it move what stands there: paper flutters, iron does not."""
    k = KINDS[kind]; bits = k["bits"] if s.b.get("ground") not in ("snowfield", "space") else tuple(("snow", n * 5, 1.1, wind * 1.2) if q == "leaf" else (q, n, fall, wind) for q, n, fall, wind in k["bits"]); pull = s.set["gravity"]; starts(s, kind, seed); f = s.force; many = {"rain": 1.5, "snow": 1.4}
    bank(s, kind, lambda tex, w, h, x, low, i, uv: Item(tex, w=w, h=h, x=x, y=2.9 + low + h / 2, z=.07 + .012 * i, uv=uv, fibre=.7))
    def air(t):
        g = f(t)
        if g < .01: return []
        made = [Item(f"weather:{b}", mesh=some(pieces(b, int(n * many.get(b, 1)), fall, wind, t, seed + i, pull), int(n * many.get(b, 1)), g), fibre=0 if b == "rain" else .3, gloss=.25 if b == "rain" else 0, shadow=b == "leaf", order=4) for i, (b, n, fall, wind) in enumerate(bits)]
        if k.get("veil"):
            tex, n, v = k["veil"]; r = seeds(tex, n, seed)
            for q in r: x = (q[0] * 34 + v * t * (.6 + q[2])) % 34 - 17; made.append(Item(f"weather:{tex}", x=x, y=-4.4 + 7.5 * q[1] + .2 * math.sin(t * .5 + q[3] * 6), z=.5 + 1.6 * q[4], w=(13 + 6 * q[5]) * (.3 + .7 * g), h=(4.4 + 2 * q[6]) * g, fibre=0, gloss=0, shadow=False, order=3 + q[4]))
        return made
    s.extra.append(air)


def inside(s, kind, seed):
    """It is raining out there: in the room one hears it, the light is colder, and lightning reaches in."""
    s.set = {**s.set}; f = force(s); s.muffled = (kind, f); s.dim = lambda t: np.array([1.0, 1.0, 1.0]) * (1 - .8 * f(t)) + .8 * f(t) * np.array(KINDS[kind]["light"])
    if kind == "storm": s.flashes = [t for t in flashes(seed, s.start, s.end) if f(t) > .5]; s.sounds += [(t + .35, "thunder", .55) for t in s.flashes]


def tint(s, t):
    """The colour the air gives the light at this moment."""
    if getattr(s, "dim", None): return s.dim(t)
    if not getattr(s, "air", None): return np.ones(3)
    f = s.force(t) if hasattr(s, "force") else 1.0; return 1 + (np.array(KINDS[s.air]["light"]) - 1) * f


def stir(s, kind):
    """Once everything has its place: how far the wind moves each thing depends on what it weighs."""
    k = KINDS[kind]["stir"]; whose = {s.tex(a): a for a in s.assets.values()}
    for q in s.things:
        if q.tex not in whose: continue
        light = min(1.2, .55 / physics.heft(whose[q.tex])); ph = q.phase
        def sway(i, t, light=light, ph=ph):
            g = k * s.force(t) * light * (.6 + .4 * math.sin(t * .9)) * ease((t - q.at) / .8) if t > q.at else 0
            i.rz += .030 * g * (1 + math.sin(t * 2.6 + ph)); i.x -= .05 * g * math.sin(t * 2.6 + ph)
            if light > .9: i.wave = (.07 * g, 1.3, .8, t * 8 + ph)
        q.acts.append(sway)
