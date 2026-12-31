"""What a plan may set about every film: how figures are written, how things fall, the light, the camera, the papers. A beat's own `settings` win over the plan's."""
import math

from stock import TINTS

STYLES = {"full": "11,460,000", "short": "11.46M", "long": "11.46 million", "words": "eleven million four hundred and sixty thousand"}
GROUPS = {"comma": (",", "."), "point": (".", ","), "space": (" ", "."), "apostrophe": ("’", "."), "lakh": (",", "."), "none": ("", ".")}
GRAVITY = {"feather": .35, "moon": .5, "normal": 1.0, "heavy": 1.8}
BOUNCE = {"dead": 0.0, "normal": 1.0, "lively": 2.2}
PACE = {"slow": 1.5, "normal": 1.0, "quick": .65}
LIGHTS = {   # direction, the lamp's colour, the room's colour, how soft shadows are, exposure
    "lamp": {}, "day": {"sun": (-.35, .45, .95), "sun_tint": (2.0, 1.98, 1.92), "sky": (.86, .90, .95), "softness": .034},
    "window": {"sun": (-.92, .30, .58), "sun_tint": (2.35, 2.12, 1.76), "sky": (.60, .68, .80), "softness": .020},
    "dusk": {"sun": (.86, .34, .50), "sun_tint": (2.55, 1.72, 1.10), "sky": (.50, .54, .74), "softness": .022},
    "noir": {"sun": (-.80, .52, .52), "sun_tint": (2.75, 2.55, 2.25), "sky": (.26, .29, .36), "softness": .013, "close": .62}}
HOURS = {"dawn": (1.10, .97, .90), "day": (1.0, 1.0, 1.0), "dusk": (1.14, .90, .78), "night": (.66, .77, 1.02)}
WEATHER = ("rain", "storm", "snow", "wind", "dust", "fog")
CAMERA = {"still": 0.0, "gentle": .5, "normal": 1.0, "lively": 1.6}
MEANS = {"numbers": {"style": STYLES, "group": list(GROUPS), "decimals": "0 to 4; most places kept"}, "gravity": {**GRAVITY, "number": "0.2 to 3"}, "bounce": {**BOUNCE, "number": "0 to 3"},
         "pace": {**PACE, "number": "0.5 to 2; how long counting takes"}, "light": list(LIGHTS), "hour": list(HOURS), "weather": f"one of {', '.join(WEATHER)}; only in an outdoor place", "camera": {**CAMERA, "number": "0 to 2"}, "papers": f"one to six of {', '.join(TINTS)}, used in turn for the parts of a number shot"}
SCALES = {"gravity": (GRAVITY, .2, 3), "bounce": (BOUNCE, 0, 3), "pace": (PACE, .5, 2), "camera": (CAMERA, 0, 2)}
USUAL = {"numbers": {}, "gravity": 1.0, "bounce": 1.0, "pace": 1.0, "light": "lamp", "hour": None, "weather": None, "camera": 1.0, "papers": []}
FIGURED = ("trend", "figure", "scale", "share", "rank", "ratio", "ledger", "balance", "tower", "gauge", "measure")
SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
SIZES = ((10 ** 12, "trillion", "T"), (10 ** 9, "billion", "B"), (10 ** 6, "million", "M"))


def real(v): return type(v) in (int, float) and math.isfinite(v)


def read(given, say, whose):
    """Only what is known and in range; the rest is left out and said."""
    made = {}
    if given is None: return made
    if not isinstance(given, dict): say(f"{whose}: settings must be a record; left out"); return made
    def no(k, v): say(f"{whose}: no setting {k} = {v!r}; left out")
    for k, v in given.items():
        if k in SCALES:
            names, lo, hi = SCALES[k]
            if isinstance(v, str) and v in names: made[k] = names[v]
            elif real(v) and lo <= v <= hi: made[k] = float(v)
            else: no(k, v)
        elif k == "light" and isinstance(v, str) and v in LIGHTS: made[k] = v
        elif k == "hour" and isinstance(v, str) and v in HOURS or k == "weather" and isinstance(v, str) and v in (*WEATHER, "clear"): made[k] = None if v == "clear" else v
        elif k == "papers" and isinstance(v, list) and 1 <= len(v) <= 6 and all(isinstance(c, str) and c in TINTS for c in v): made[k] = v
        elif k == "numbers" and isinstance(v, dict):
            good = {}
            for q, x in v.items():
                if q == "style" and isinstance(x, str) and x in STYLES or q == "group" and isinstance(x, str) and x in GROUPS or q == "decimals" and type(x) is int and 0 <= x <= 4: good[q] = x
                else: no(f"numbers.{q}", x)
            made[k] = good
        else: no(k, v)
    return made


def tidy(plan, say):
    """Give every beat its settings, and write the figures the plan did not word itself in the way it asks."""
    whole = read(plan.get("settings"), say, "plan")
    for b in plan["beats"]:
        own = read(b.get("settings"), say, b.get("id", "?")); b["set"] = {**USUAL, **whole, **own, "numbers": {**whole.get("numbers", {}), **own.get("numbers", {})}}
        if b["set"]["numbers"] and b.get("shot") in FIGURED: worded(b)


def worded(b):
    shot = b["shot"]; data = b.get(shot)
    if not isinstance(data, dict): return
    rows = [q for k in ("points", "steps", "items", "parts", "rows") for q in (data.get(k) if isinstance(data.get(k), list) else [])] + [data[k] for k in ("left", "right", "total") if isinstance(data.get(k), dict)]
    for q in rows:
        if isinstance(q, dict) and real(q.get("value")) and not q.get("display"): q["display"] = figure(q["value"], q.get("unit") or data.get("unit") or "", b["set"]["numbers"], signed=shot == "ledger" and q is not data.get("total"))


def grouped(n, how):
    mark = GROUPS[how][0]; s = str(n)
    if how == "lakh" and len(s) > 3:
        head, tail = s[:-3], s[-3:]; parts = []
        while head: parts.insert(0, head[-2:]); head = head[:-2]
        return ",".join([*parts, tail])
    return f"{n:,}".replace(",", mark)


def plain(v, how="comma", places=4):
    whole, _, rest = f"{abs(v):.{places}f}".partition("."); rest = rest.rstrip("0"); return grouped(int(whole), how) + (GROUPS[how][1] + rest if rest else "")


def said(n):
    """A whole number in words."""
    if n < 20: return SMALL[n]
    if n < 100: return TENS[n // 10] + ("-" + SMALL[n % 10] if n % 10 else "")
    if n < 1000: return SMALL[n // 100] + " hundred" + (" and " + said(n % 100) if n % 100 else "")
    for size, word in [(z, w) for z, w, _ in SIZES] + [(1000, "thousand")]:
        if n >= size: rest = n % size; return said(n // size) + " " + word + ((" and " if rest < 100 else " ") + said(rest) if rest else "")


def figure(v, unit="", how=None, signed=False):
    how = how or {}; style, group, places = how.get("style", "full"), how.get("group", "comma"), how.get("decimals"); n = abs(v); after = ""
    if style in ("short", "long"):
        for size, word, letter in (*SIZES, *(((1000, "thousand", "K"),) if style == "short" and n >= 10000 else ())):
            if round(n / size, 2 if places is None else places) >= 1: n, after = n / size, letter if style == "short" else " " + word; break
        text = plain(n, group, 2 if places is None else places) + after
    elif style == "words" and n == int(n) and n < 10 ** 15: text = said(int(n))
    else: text = plain(n, group, 4 if places is None else places)
    sign = "−" if v < 0 and re_digit(text) else "+" if signed and v > 0 else ""
    if style == "words" and unit in NAMED: return sign + text + " " + NAMED[unit][n != 1]
    if len(unit) == 1 and unit in "$£€¥₦₹₩₽": return sign + unit + text
    return sign + (text + unit if unit == "%" else f"{text} {unit}".strip())


NAMED = {"$": ("dollar", "dollars"), "£": ("pound", "pounds"), "€": ("euro", "euros"), "¥": ("yen", "yen"), "₦": ("naira", "naira"), "₹": ("rupee", "rupees"), "%": ("percent", "percent")}


def re_digit(text): return any(c not in "0,.’ " for c in text)   # nothing is written "minus zero"
