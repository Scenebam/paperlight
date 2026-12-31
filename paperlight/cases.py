"""The investigation shots, in one list: what each is told, what paper it needs, how long it takes and how it is played."""
import math

import case_file
import case_flow
import case_ideas
import case_kit
import case_money
import case_scheme
import cutouts
import homes
import life
import stage
import wonders

FAMILIES = (case_money, case_scheme, case_file, case_ideas, case_flow, life, wonders)
TABLE = {k: v for f in FAMILIES for k, v in f.SHOTS.items()}
SHOTS = tuple(TABLE)
PAPERS = {**case_kit.PAPERS, **{k: v for f in FAMILIES for k, v in f.PAPERS.items()}}


# what each shot does, its list (how few, how many), what every entry must have, its named parts, and what may be added
SPEC = {
    "trail": {"does": "follows one sum from stop to stop, carried across the table; a stop can keep a part of it", "rows": ("stops", 2, 7), "each": ("label",), "parts": {}, "optional": {"by": case_kit.BY, "way": case_money.WAYS}, "row_optional": "kind, display, cue, keeps: {label?, display?}"},
    "burst": {"does": "one purse bursts and its money flies to many wallets at once; `into` then draws it all back into one", "rows": None, "parts": {"from": True, "into": False}, "optional": {"by": ("plane", "coin", "bundle"), "way": case_money.FORMS}, "row_optional": "count (2 to 100000), to, cue"},
    "globe": {"does": "a turning paper globe; money flies from place to place over it", "rows": ("stops", 2, 6), "each": ("place", "lat", "lon"), "parts": {}, "optional": {}, "row_optional": "label, display, cue"},
    "seize": {"does": "money pours into a heap and a cage slams down over it; what was too quick rolls away", "rows": None, "parts": {"held": True, "lost": False}, "optional": {}, "row_optional": "by (what is stamped on the cage), cue"},
    "chute": {"does": "coins roll down through every stage of a scheme; each gate opens as its stage is named", "rows": ("steps", 2, 5), "each": ("label",), "parts": {"result": False}, "optional": {}, "row_optional": "cue"},
    "pyramid": {"does": "a tower of recruits lifted up from below by the newest, whose money climbs to the top; it can come down", "rows": ("levels", 2, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "count, display, cue; fall_cue, falls, pays"},
    "balloon": {"does": "a value blown up breath by breath, which then bursts or leaks", "rows": ("steps", 1, 5), "each": ("value",), "parts": {"after": False}, "optional": {"ends": ("pop", "leak")}, "row_optional": "label, display, cue; end_cue"},
    "cards": {"does": "a house of cards built from what a thing rests on; one is pulled and it falls", "rows": ("items", 2, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "cue; fall_cue, falls"},
    "rug": {"does": "a crowd stands on a rug with their money, and it is pulled from under them", "rows": None, "parts": {"on": True, "taken": False, "left": False}, "optional": {}, "row_optional": "people (3 to 24), cue"},
    "nest": {"does": "a box lifted to show the box inside it, down to who is inside the last", "rows": ("layers", 2, 5), "each": ("label",), "parts": {"inside": False}, "optional": {}, "row_optional": "cue"},
    "match": {"does": "two halves of a torn record, their like entries ringed and tied, slide together and fit", "rows": ("pairs", 1, 4), "each": ("left", "right"), "parts": {}, "optional": {}, "row_optional": "label, cue; left, right (names of the halves), cue, verdict"},
    "roll": {"does": "a printout of payments read row by row under a real magnifying glass, and marked", "rows": ("rows", 1, 7), "each": ("from", "to", "amount"), "parts": {}, "optional": {}, "row_optional": "when, cue, flag; title"},
    "board": {"does": "clues pinned up one by one and tied with thread to what they point to", "rows": ("clues", 2, 7), "each": ("label",), "parts": {"center": True}, "optional": {"link": ("hub", "chain")}, "row_optional": "detail, look (note, ticket, clipping, photo, file), cue"},
    "chat": {"does": "messages pop up in comic balloons as they are read out", "rows": ("messages", 1, 5), "each": ("text",), "parts": {}, "optional": {}, "row_optional": "from, cue"},
    "calendar": {"does": "a tear-off calendar; its leaves rip away and fly from one date to the next", "rows": ("days", 1, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "what, small, cue"},
    "gears": {"does": "cogs drop into place one by one; each sets the next one turning; `jam_cue` locks them all", "rows": ("wheels", 2, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "layers": {"does": "sheets are peeled off one after another, down to what lies beneath", "rows": ("sheets", 2, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "mobile": {"does": "names hang by threads from the one above them; each new weight tips the bar; the thread of `cut` snaps on `cut_cue`", "rows": ("parts", 2, 6), "each": ("label",), "parts": {"top": True}, "optional": {}, "row_optional": "display, cue"},
    "cycle": {"does": "a ball runs round the steps of a circle, faster every time; it flies out on `break_cue`", "rows": ("steps", 2, 6), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "fork": {"does": "a walker comes to where the road parts; takes the road called `take` on `cue`, and the others roll up", "rows": ("roads", 2, 3), "each": ("label",), "parts": {"who": True}, "optional": {}, "row_optional": "display, cue"},
    "spread": {"does": "a field of discs flips over, from one spot out to the others", "rows": ("reached", 1, 6), "each": ("label",), "parts": {"origin": True}, "optional": {}, "row_optional": "display, cue"},
    "tug": {"does": "two sides pull on one rope; the side called `wins` drags the other over on `cue`", "rows": ("sides", 2, 2), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "press": {"does": "front pages spin in and slap down on each other", "rows": ("pages", 1, 5), "each": ("text",), "parts": {}, "optional": {}, "row_optional": "from, cue"},
    "versus": {"does": "two columns of cards turned over pair by pair", "rows": ("rows", 1, 5), "each": ("left", "right"), "parts": {"left": True, "right": True}, "optional": {}, "row_optional": "label, cue"},
    "streams": {"does": "one sum parts into streams, each as wide as its share, with coins running in them; or, `way` in, many come together into one. What is not told of stays behind in the bar", "rows": ("parts", 1, 6), "each": ("label", "value"), "parts": {"from": True}, "optional": {"way": ("out", "in")}, "row_optional": "display, cue; from.value is the whole"},
    "reaction": {"does": "cause and effect as a machine: a marble is let go, strikes dominoes, a wheel or a hammer, each sends on the next, and at the end a box springs open", "rows": ("steps", 2, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "sift": {"does": "many pieces come up against one bar after another; fewer get through each time, in true proportion, until the few that are left", "rows": ("stages", 2, 5), "each": ("label", "value"), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "web": {"does": "names tied to each other one tie at a time; what passes between them keeps running along the ties, and `center` rises as the one it all runs through", "rows": ("links", 1, 8), "each": ("from", "to"), "parts": {"center": False}, "optional": {}, "row_optional": "cue; kinds: {name: model}, center_cue"},
    "trial": {"does": "two groups drop into two trays, those it happened to flip over, and then they are sorted so that the shares can be compared at a glance", "rows": ("groups", 2, 2), "each": ("label", "hit", "total"), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "weigh": {"does": "evidence dropped on a beam, for on one end and against on the other; it tips with every piece", "rows": ("points", 1, 7), "each": ("label",), "parts": {"left": True, "right": True}, "optional": {}, "row_optional": "side (left or right), cue"},
    "needle": {"does": "a needle swings up a dial to each reading, and past its `limit` it shakes and the dial gives", "rows": ("readings", 1, 4), "each": ("value",), "parts": {"limit": False}, "optional": {}, "row_optional": "label, display, cue; limit.value"},
    "tape": {"does": "a measuring tape rolls out from one moment to the next, to scale, so that a long wait looks long", "rows": ("marks", 2, 6), "each": ("label", "at"), "parts": {}, "optional": {}, "row_optional": "what, cue"},
    "claim": {"does": "a tower as high as what was claimed; on the words the false part flies off and what was really there is left, inside the wire outline of the claim; or, when there was more, it grows past it", "rows": None, "parts": {"said": True, "real": True}, "optional": {}, "row_optional": "said.value, real.value, cue in each"},
    "snowball": {"does": "a ball rolls down a hill and grows as it goes, its size true to each amount", "rows": ("steps", 2, 5), "each": ("value",), "parts": {}, "optional": {}, "row_optional": "display, cue"},
    "ruled": {"does": "every possibility stands in a line; each is knocked flat as it is ruled out, and what is left steps forward", "rows": ("out", 1, 6), "each": ("label",), "parts": {"left": False}, "optional": {}, "row_optional": "cue"},
    "play": {"does": "a scene acted out by paper people, animals and things on a stage: they come in, go up to each other, sit, sleep, read, hug, give, open, break; `hidden` keeps somebody a black outline until `cue`", "rows": ("acts", 1, 6), "each": ("who", "do"), "parts": {}, "optional": {}, "row_optional": "to, with (a thing in the hand), says, mood, cue; cast: 1 to 5 {name?, look, wears?, seed?, label?, hidden?, cue?}; things: 0 to 4 {name?, look}"},
    "journey": {"does": "somebody travels a long way past one thing after another, on foot or on or in something", "rows": ("stops", 1, 6), "each": ("label",), "parts": {}, "optional": {"by": life.BY}, "row_optional": "look, cue; who: {name?, look, wears?}"},
    "together": {"does": "people come from both sides, one by one, and gather round something; on `end_cue` they all do one thing", "rows": ("people", 2, 8), "each": ("look",), "parts": {}, "optional": {"do": ("cheer", "hands", "dance", "wave", "pray", "mourn", "sit", "gather")}, "row_optional": "label, wears, cue; middle: {look?, label?}, end_cue"},
    "changed": {"does": "a pop-up book: what stood in a place folds down, and what came after springs up", "rows": None, "parts": {"then": True, "now": True}, "optional": {}, "row_optional": "then and now each: label, things (1 to 4 looks); cue"},
    "thoughts": {"does": "what is in somebody's head rises from them as clouds with things in them", "rows": ("things", 1, 4), "each": (), "parts": {}, "optional": {"mind": tuple(life.MINDS)}, "row_optional": "look, label, cue; who: {name?, look, wears?}"},
    "climb": {"does": "somebody goes up step after step, each with its name; they reach the top, or on `fall_cue` tumble to the bottom", "rows": ("steps", 2, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "display, cue; who: {name?, look, wears?}, fall_cue"},
    "heavens": {"does": "the whole sky turns over like a wheel, from sunrise to stars, with whoever watches it", "rows": ("skies", 1, 5), "each": ("what",), "parts": {}, "optional": {}, "row_optional": f"what is one of {', '.join(wonders.SKIES)}; label, cue; who: 0 to 4 {{look}}"},
    "grow": {"does": "a tree or a flower grows from nothing, stage by stage, or one person from baby to old age", "rows": ("stages", 2, 5), "each": ("label",), "parts": {}, "optional": {"what": wonders.GROWS}, "row_optional": "display, cue; autumn (the leaves end up gold)"},
    "rooms": {"does": "a doll's house in the dark, lit room by room, with who or what is in each", "rows": ("rooms", 2, 6), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "look, do, wears, cue"},
    "unlock": {"does": "a shut thing rattles, with light leaking out, until on `cue` it opens and shows what was inside", "rows": None, "parts": {"inside": True}, "optional": {"what": wonders.OPENS}, "row_optional": "inside: label, look; cue"},
    "zoom": {"does": "pulls back and back: each world turns out to lie inside a greater one; `way` in goes the other way", "rows": ("levels", 2, 5), "each": ("label",), "parts": {}, "optional": {"way": ("out", "in")}, "row_optional": "look, cue"},
    "small": {"does": "one small figure, and something vast that rises before them on `cue`", "rows": None, "parts": {"against": True}, "optional": {}, "row_optional": "who: {look, wears?}; against: label, look (or wave); cue"},
    "threads": {"does": "lives drawn as coloured threads that meet, cross, tangle, part and end", "rows": ("events", 1, 5), "each": ("label",), "parts": {}, "optional": {}, "row_optional": "what (meet, part, cross, knot, end), who (names of lives), cue; lives: 2 to 4 {label}"},
    "album": {"does": "photographs drop on a table one by one", "rows": ("photos", 1, 6), "each": ("look",), "parts": {}, "optional": {}, "row_optional": "label, with (more looks), wears, missing, cue"},
    "letter": {"does": "a letter, a diary or a note written by hand, line by line, as it is read out", "rows": ("lines", 1, 5), "each": ("text",), "parts": {}, "optional": {}, "row_optional": "cue; sign"},
}
LONG = {"text": 110, "says": 70}   # letters; a name on a label is kept to 40


def number(q): return isinstance(q, (int, float)) and not isinstance(q, bool) and math.isfinite(q)


def check(plan):
    """Say what is wrong with a plan before anything is drawn."""
    for b in plan["beats"]:
        shot = b.get("shot")
        if shot not in SPEC: continue
        d, spec = b.get(shot), SPEC[shot]

        def need(ok, message):
            if not ok: raise SystemExit(f"{b['id']}: {shot} {message}")

        def words(q, where):
            for k, v in q.items():
                if k in ("label", "display", "cue", "place", "detail", "text", "from", "to", "amount", "when", "what", "small", "by", "unit", "title", "verdict", "left", "right", "fall_cue", "end_cue", "jam_cue", "cut_cue", "break_cue", "center_cue", "side", "cut", "take", "wins", "says", "who", "do", "with", "look", "wears", "name", "mood") and not (k in ("who", "with") and isinstance(v, (dict, list))) and v is not None and not isinstance(v, dict): need(isinstance(v, str), f"needs text for {k} in {where}"); need(k.endswith("cue") or len(v) <= LONG.get(k, 40), f"has too long a {k} in {where}: {v!r}")
            need(q.get("kind") is None or q["kind"] in case_kit.KINDS, f"has no model called {q.get('kind')!r}; it has {', '.join(case_kit.KINDS)}")

        need(isinstance(d, dict), "needs an object"); words(d, "itself")
        if spec["rows"]:
            key, least, most = spec["rows"]; rows = d.get(key); need(isinstance(rows, list) and least <= len(rows) <= most, f"needs {least} to {most} {key}")
            for q in rows:
                need(isinstance(q, dict), f"needs objects in {key}"); words(q, key)
                for k in spec["each"]: need(number(q.get(k)) if k in ("lat", "lon", "value", "hit", "total", "at") else isinstance(q.get(k), str) and q[k].strip(), f"needs {k} in every one of its {key}")
                if shot == "globe": need(abs(q["lat"]) <= 90 and abs(q["lon"]) <= 180, "has a place that is not on the earth")
                if "value" in q: need(number(q["value"]) and q["value"] >= 0, "needs values of 0 or more")
                if "count" in q: need(type(q["count"]) is int and q["count"] >= 1, "needs whole numbers for count")
                if "keeps" in q and q["keeps"] is not None: need(isinstance(q["keeps"], dict), "needs an object for keeps"); words(q["keeps"], "keeps")
        for k, must in spec["parts"].items():
            q = d.get(k)
            if q is None: need(not must, f"needs {k}"); d.pop(k, None); continue
            need(isinstance(q, dict) and any((q.get(w) or "").strip() for w in ("label", "display")), f"needs a label for {k}"); words(q, k)
        for k, allowed in spec["optional"].items(): need(d.get(k) in (None, *allowed), f"needs one of {', '.join(allowed)} for {k}")
        for k, key in (("mobile", "cut"), ("fork", "take"), ("tug", "wins")):
            if shot == k and d.get(key) is not None: need(d[key] in [q["label"] for q in d[spec["rows"][0]]], f"has no {key} called {d[key]!r}"); need(d.get("cut_cue" if k == "mobile" else "cue"), f"needs the words on which {key} happens")
        amount = lambda q, k="value": number(q.get(k)) and q[k] >= 0
        if shot == "streams": need(d["from"].get("value") is None or amount(d["from"]), "needs a whole of 0 or more"); need(any(q["value"] for q in d["parts"]), "needs an amount above zero")
        if shot == "snowball": need(all(q.get("label") or q.get("display") for q in d["steps"]), "needs a label for every step")
        if shot in ("sift", "snowball"): need(max(q["value"] for q in d[spec["rows"][0]]) > 0, "needs an amount above zero")
        if shot == "trial": need(all(amount(q, "hit") and q["total"] >= 1 and q["hit"] <= q["total"] for q in d["groups"]), "needs a hit no larger than its total")
        if shot == "claim": need(all(amount(d[k]) for k in ("said", "real")) and max(d["said"]["value"], d["real"]["value"]) > 0, "needs both amounts")
        if shot == "needle": need(not d.get("limit") or amount(d["limit"]), "needs the limit as an amount"); need(all(q.get("label") or q.get("display") for q in d["readings"]), "needs a label for every reading")
        if shot == "weigh": need(all(q.get("side") in (None, "left", "right") for q in d["points"]), "needs left or right for every side")
        if shot == "web": need(all(q["from"] != q["to"] for q in d["links"]), "ties a name to itself"); need(isinstance(d.get("kinds") or {}, dict) and all(v in case_kit.KINDS for v in (d.get("kinds") or {}).values()), "has no such model"); need(not d.get("center") or d["center"].get("label") in case_flow.tied(d)[0], "has a center that is tied to nothing")
        looks = lambda q, where, of=stage.LOOKS: need(q in of, f"has no paper {q!r} for {where}")
        if shot in ("journey", "thoughts", "climb", "small"): need(isinstance(d.get("who"), dict), "needs who"); looks(d["who"].get("look"), "who", stage.LIVING)
        if shot == "play":
            cast, things = d.get("cast"), d.get("things") or []; need(isinstance(cast, list) and 1 <= len(cast) <= 5 and isinstance(things, list) and len(things) <= 4, "needs 1 to 5 in its cast and at most 4 things"); known = set()
            for q in [*cast, *things]: need(isinstance(q, dict), "needs objects in its cast"); looks(q.get("look"), "its cast"); known |= {(q.get("name") or q["look"]).lower(), q["look"]}
            for a in d["acts"]: need(a["who"].lower() in known, f"has nobody called {a['who']!r}"); need(a.get("to") is None or a["to"].lower() in known, f"has nothing called {a.get('to')!r}"); need(a["do"] in stage.DOES, f"cannot show {a['do']!r}"); need(a.get("with") is None or a["with"] in stage.INHAND, f"has no {a.get('with')!r} for a hand"); need(a.get("mood") in (None, *cutouts.FACES), f"has no face for {a.get('mood')!r}")
        for q in [*(d.get("people") or [] if shot == "together" else []), *(d["stops"] if shot == "journey" else []), *(d["things"] if shot == "thoughts" else []), d.get("middle") or {}]:
            if q.get("look") is not None: looks(q["look"], "one of its rows")
        for q in [*(d["rooms"] if shot == "rooms" else []), *(d["levels"] if shot == "zoom" else []), *(d["photos"] if shot == "album" else []), *(d.get("who") or [] if shot == "heavens" else []), *([d["inside"]] if shot == "unlock" else [])]:
            if q.get("look") is not None: looks(q["look"], "one of its rows")
        if shot == "heavens": need(all(q["what"] in wonders.SKIES for q in d["skies"]), f"has only these skies: {', '.join(wonders.SKIES)}"); need(len(d.get("who") or []) <= 4, "has room for four who watch")
        if shot == "small": looks(d["against"].get("look"), "against", (*stage.LOOKS, "wave"))
        if shot == "threads":
            lives = d.get("lives"); need(isinstance(lives, list) and 2 <= len(lives) <= 4 and all(isinstance(q, dict) and q.get("label") for q in lives), "needs 2 to 4 lives with a label"); names = {q["label"] for q in lives}
            for q in d["events"]: need(q.get("what") in (None, "meet", "part", "cross", "knot", "end"), f"cannot show {q.get('what')!r}"); need(all(w in names for w in q.get("who") or []), "names a life that is not there")
        if shot == "album": need(all(w in stage.LOOKS for q in d["photos"] for w in q.get("with") or []), "has no paper for one of its photos")
        if shot == "thoughts": need(all(q.get("look") or q.get("label") for q in d["things"]), "needs a look or a label for every thought")
        if shot == "together": need(all(q["look"] in stage.LIVING for q in d["people"]), "gathers only people and animals")
        if shot == "changed":
            for k in ("then", "now"): [looks(q, k) for q in d[k].get("things") or []]
        if shot == "burst": need(type(d.get("count")) is int and 2 <= d["count"] <= 100000, "needs a whole number of wallets, 2 or more")
        if shot == "rug" and d.get("people") is not None: need(type(d["people"]) is int and 3 <= d["people"] <= 24, "needs 3 to 24 people")


def sheets(b): return TABLE[b["shot"]][1](b)
def hold(b, said, start): return TABLE[b["shot"]][2](b, said, start)
def draw(scene): TABLE[scene.b["shot"]][0](scene); scene.desk.done()
