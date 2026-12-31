"""Number scenes, places, weather and settings the director may ask for. Every amount and name is checked against the scene's own words; nothing is made up."""
import re

ROWS = {"counter": ("steps", 1, 6), "abacus": ("steps", 1, 5), "flaps": ("rows", 2, 6), "jar": ("items", 1, 4), "tank": ("steps", 1, 5), "dominoes": ("items", 2, 7),
        "receipt": ("rows", 2, 8), "rank": ("items", 2, 7), "tower": ("items", 2, 5), "share": ("parts", 2, 6)}
COUNTED = {"strokes", "people", "ratio"}
BESIDE = {"rank", "share", "ratio"}   # these leave room for one cast member
SHOTS = {*ROWS, *COUNTED, "balance"}
PLACES = {"city-night", "trading-floor", "server-room", "courtroom", "vault", "office", "harbor", "warehouse", "lab", "desert", "prison", "bank", "hospital", "market", "home", "airport", "village", "street", "boardroom", "stage", "evidence-room", "mining-hall", "island", "penthouse", "newsroom", "interview-room", "marina", "parliament", "casino", "subway", "mailroom"}
SAID = {"hour": {"dawn": r"dawn|sunrise|daybreak|early morning", "day": r"noon|midday|afternoon|daylight", "dusk": r"dusk|sunset|evening|twilight", "night": r"night|midnight|after dark"},
        "weather": {"rain": r"rain\w*|downpour", "storm": r"storms?|thunder\w*|hurricane|lightning", "snow": r"snow\w*|blizzard", "wind": r"winds?|gales?|windy", "dust": r"dust\w*|sandstorm|harmattan", "fog": r"fog\w*|mist"}}
LOOKS = {"light": {"lamp", "day", "window", "dusk", "noir"}, "camera": {"still", "gentle", "normal", "lively"}, "gravity": {"feather", "moon", "normal", "heavy"}, "bounce": {"dead", "normal", "lively"}, "pace": {"slow", "normal", "quick"}}
FIGURATIVE = re.compile(r"\b(?:perfect|media|political|financial) storm|storm of|rain(?:ed|ing)? (?:money|cash)|snowball\w*|winds? of change", re.I)
SOUGHT = re.compile(r"\b(?:look(?:s|ed|ing)?|search(?:es|ed|ing)?|hunt(?:s|ed|ing)?) for\b", re.I)

BRIEF = """
NUMBER SCENES (use one when the amounts themselves are the story, never more than two running; one cast member may stand beside rank, share or ratio; the others fill the table, so give them no cast)
Give "numbers": {"title": one to five exact words naming what is counted, "rows": [{"name": exact words, "amount": exact words}], "goal": exact words, "hit": exact words, "total": exact words}, only the parts the shot needs. Every name and amount is copied from this scene.
- counter: a large amount rolls up on number drums. abacus: beads are pushed across. rows of one to five amounts, in the order they are said.
- flaps: a departures board, two to six named amounts. jar: discs pour into trays, one to four named amounts. rank: bars. tower: falling blocks. share: slices of one whole. balance: exactly two named amounts are weighed.
- receipt: two to eight named costs, added up. dominoes: two to seven named things, each knocking over the next.
- tank: rows of amounts filling towards "goal".
- strokes: "total" tallied by pen. people: "hit" out of "total" paper people fall. ratio: the same as marks on a grid.
MORE PLACES for "ground": %s.
"setting" (optional): {"hour": dawn|day|dusk|night, "weather": rain|storm|snow|wind|dust|fog, "light": lamp|day|window|dusk|noir, "gravity": feather|moon|normal|heavy, "bounce": dead|normal|lively, "pace": slow|normal|quick, "camera": still|gentle|normal|lively}. Give hour and weather only when this scene says so; weather is only seen outdoors.
""" % ", ".join(sorted(PLACES))


def amount(text, words):
    """The figure these exact words give, or None."""
    from script_plan import figures
    words = str(words or "").strip(" .,;:!?"); m = words and (re.search(rf"(?<![\w.,]){re.escape(words)}(?![\w]|[.,]\d)", text, re.I) or re.search(re.escape(words), text, re.I)); at = m.start() if m else -1   # the 12 that is said, and not the one in 12,000
    return next((f for f in figures(text) if at >= 0 and f["at"] < at + len(words) and f["end"] > at), None)


def said(text):
    """The amounts of a scene that has two or more of one kind, so that a number scene can be made of them."""
    from script_plan import figures
    found = figures(text); kinds = [f["cur"] or f["unit"] for f in found]
    return [f["cue"] for f, k in zip(found, kinds) if kinds.count(k) > 1]


def short(text):
    """What a tank needs, when an amount was promised or due and a smaller one of the same kind came of it."""
    from script_plan import figures
    found = [f for f in figures(text) if f["cur"] or f["unit"]]
    if len(found) != 2 or (found[0]["cur"] or found[0]["unit"]) != (found[1]["cur"] or found[1]["unit"]): return None
    goal, got = found if found[0]["n"] > found[1]["n"] else found[::-1]
    if goal["n"] == got["n"] or not re.search(r"\b(?:promised|pledged|owed|needed|agreed|goal|target|budget)\b(?:\W+\w+){0,4}\W*$", text[:goal["at"]], re.I) or not re.search(r"\b(?:paid|received|raised|returned|repaid|got|gave|delivered|collected|recovered)\b(?:\W+\w+){0,3}\W*$", text[:got["at"]], re.I): return None
    return {"rows": [{"amount": got["cue"]}], "goal": goal["cue"]}


def stage(text, shot, given):
    made, wrong = count(text, shot, given); title = str(given.get("title") or "").strip(" .,;:!?") if isinstance(given, dict) else ""
    if made and title and len(title.split()) <= 5 and title.lower() in text.lower(): made["label"] = title[:1].upper() + title[1:]
    return made, wrong


def count(text, shot, given):
    """The engine's own record for a number scene, or a sentence saying what is wrong."""
    given = given if isinstance(given, dict) else {}
    if shot in COUNTED:
        total, hit = amount(text, given.get("total")), amount(text, given.get("hit"))
        if not total or total["n"] < 1 or total["n"] != int(total["n"]) or shot != "strokes" and not hit: return None, f"{shot} needs whole amounts said in this scene"
        if hit and not 0 <= hit["n"] <= total["n"] or hit and hit["n"] != int(hit["n"]): return None, f"{shot} needs a hit no larger than its total"
        return {**({"hit": int(hit["n"])} if hit else {}), "total": int(total["n"]), "cue": (hit or total)["cue"]}, None
    rows, units = [], set()
    for q in given.get("rows") or []:
        f = amount(text, q.get("amount")) if isinstance(q, dict) else None; name = str(q.get("name") or "").strip(" .,;:!?") if isinstance(q, dict) else ""
        if not f: return None, f"{shot}: \"{q.get('amount') if isinstance(q, dict) else q}\" is not an amount said in this scene"
        if name and name.lower() not in text.lower(): return None, f"{shot}: \"{name}\" is not said in this scene"
        if not name and shot not in ("counter", "abacus", "tank"): return None, f"{shot} needs a name from this scene for every amount"
        units.add(f["cur"] or f["unit"]); rows.append({"value": f["n"], "display": f["display"], "cue": f["cue"], **({"label": name[:1].upper() + name[1:]} if name else {})})
    key, least, most = ROWS.get(shot, ("", 2, 2))
    if not least <= len(rows) <= most: return None, f"{shot} needs {least} to {most} amounts"
    if len(units) > 1: return None, f"{shot} cannot set {' and '.join(sorted(u or 'plain numbers' for u in units))} side by side"
    if any(q["value"] < 0 for q in rows): return None, f"{shot} cannot show an amount below zero"
    unit = units.pop(); made = {"unit": unit} if unit and unit != "money" else {}
    if shot in ("counter", "abacus"):
        if any(q["value"] != int(q["value"]) or q["value"] >= 10 ** 12 for q in rows): return None, f"{shot} needs whole amounts below a trillion"
        if shot == "abacus" and max(q["value"] for q in rows) >= 10 ** 7: return None, "abacus has room for seven figures; use a counter"
        [q.pop("display") for q in rows]
    if shot == "flaps" and any(len(q["display"]) > 12 for q in rows): return None, "flaps has room for twelve signs to an amount"
    if shot == "share" and not any(q["value"] for q in rows): return None, "share needs an amount above zero"
    if shot == "tank":
        goal = amount(text, given.get("goal"))
        if not goal or goal["n"] <= 0 or (goal["cur"] or goal["unit"]) != unit: return None, "tank needs a goal said in this scene, in the same unit"
        made["goal"] = goal["n"]
    if shot == "balance": return {**made, "left": rows[0], "right": rows[1]}, None
    return {**made, key: rows}, None


def setting(text, given):
    """Hour and weather only where the words say them; the rest is a matter of taste and only has to exist."""
    if not isinstance(given, dict): return {}
    plain = FIGURATIVE.sub(" ", text); made = {k: given[k] for k, words in LOOKS.items() if isinstance(given.get(k), str) and given[k] in words}
    for k, words in SAID.items():
        v = given.get(k); m = isinstance(v, str) and v in words and re.search(rf"\b(?:{words[v]})\b", plain, re.I)
        if m and not re.search(r"\b(?:no|not|never|without)\s+(?:\w+\s+)?$", plain[:m.start()], re.I): made[k] = v
    return made
