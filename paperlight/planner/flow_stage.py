"""The moving scenes of an investigation: streams of money, chains of cause and effect, sifting, ties, trials, evidence weighed, limits passed, time to scale, claims against what was found. Sizes, counts and distances follow the script's own amounts and dates, or the scene is not made."""
import re

ROWS = {"streams": (1, 6), "reaction": (2, 5), "sift": (2, 5), "web": (1, 8), "trial": (2, 2), "weigh": (1, 7), "needle": (1, 4), "tape": (2, 6), "snowball": (2, 5), "ruled": (1, 6)}
KEYS = {"streams": "parts", "reaction": "steps", "sift": "stages", "web": "links", "trial": "groups", "weigh": "points", "needle": "readings", "tape": "marks", "snowball": "steps", "ruled": "out"}
SHOTS = {*ROWS, "claim"}
MOVES = {"streams"}
PLAIN = {"tape", "web", "trial", "sift", "claim", "weigh"}   # these lay out a record
OFTEN = {"streams", "web", "tape", "claim", "trial"}
STANDS = {"weigh", "claim", "snowball", "ruled"}
WAYS = {"streams": ("way", {"out", "in"})}
TABLE = {"streams": "banknote-paper", "reaction": "cutting-mat", "sift": "printout", "web": "corkboard", "trial": "cutting-mat", "needle": "printout", "tape": "blueprint"}   # what each lies on when nothing else is asked for
SHEETS = {"sea-chart", "case-file", "newsprint", "ledger", "blueprint", "field-notes", "corkboard", "cutting-mat", "world-map", "printout", "banknote-paper"}
ROOMS = (("lab", r"\b(?:patients?|doctors?|virus\w*|scientists?|drugs?|disease|vaccine\w*|compounds?|germs?|infection|clinical|laborator\w+)\b"), ("courtroom", r"\b(?:judge|jury|courtroom|prosecut\w+|on trial|verdict)\b"), ("evidence-room", r"\b(?:police|detectives?|murder\w*|thief|thieves|stolen|robbery|crime|investigators?|inquiry)\b"), ("bank", r"\b(?:banks?|debt|loans?)\b"))
SAID = {"claim", "weigh"}   # these show a claim as a claim, so they may hold what is only alleged
HINTS = {
    "streams": r"\b(?:went|goes|flowed|poured|spent|paid|kept|came|allocated|divided)\b.*\b(?:to|on|for|into|from|between)\b",
    "reaction": r"\b(?:so|because|led to|leading to|caused|causing|triggered|set off|as a result|which meant|meant that|which (?:sent|forced|pushed|left|made))\b",
    "sift": r"\b(?:only|out of|of (?:them|those|these)|narrowed|remained|left|screened|applied|passed|survived|made it)\b",
    "web": r"\b(?:called|met|introduced|paid|worked (?:for|with)|knew|connected|linked|tied|married|partner\w*|shared|signed|hired|emailed)\b",
    "trial": r"\b(?:group|placebo|trial|study|control|treated|patients|volunteers|compared (?:to|with)|versus|while)\b",
    "weigh": r"\b(?:evidence|for and against|on (?:the )?(?:one|other) (?:hand|side)|theory|argued|pointed (?:to|away)|against (?:it|him|her|them)|prosecut\w+|defen[cs]e|supports?|contradict\w*)\b",
    "needle": r"\b(?:limit|threshold|safe|normal|maximum|allowed|legal|exceed\w*|above|over|measured|reading|level)\b",
    "claim": r"\b(?:claimed|reported|promised|said|declared|told|advertised|supposed)\b.*\b(?:actually|in fact|really|real|found|only|audit\w*|turned out|truth|showed|records?)\b",
    "snowball": r"\b(?:grew|grows|doubled|tripled|became|swelled|rose|climbed|soared|snowball\w*|then|by)\b",
    "ruled": r"\b(?:ruled out|not the|it was(?:n't| not)|wasn't|eliminat\w*|excluded|cleared|neither|nor|only one|that left|suspects?|possibilit\w+|explanations?)\b"}
SUMS = {"streams": 2, "sift": 2, "trial": 2, "needle": 1, "claim": 2, "snowball": 2}   # how many amounts the words must give

BRIEF = """- streams: one sum parts, every stream as wide as its share: main = the whole, rows of {"name": where it went, "amount"}; or "way": "in" when many pay into main.
- reaction: cause and effect as a machine, each event knocking on into the next: two to five rows of {"name": the event in up to six exact words}, first cause first. Only where the words say one thing brought about the next.
- sift: so many, then fewer, then fewer: two to five rows of {"name", "amount"}, each a part of the one before.
- web: who is tied to whom, tie by tie: one to eight rows of {"from", "to", "cue"}; main = the one it all runs through, if said, and "cue".
- trial: two groups counted alike: exactly two rows of {"name": the group, "hit": how many of them, "total": out of how many}; a percentage needs no total.
- weigh: evidence on a beam: main = one explanation or side, after = the other, rows of {"name": the evidence, "side": "left" if it speaks for main, "right" if for after}.
- needle: a reading against its limit: rows of {"name", "amount"}; main = {"name", "amount"} of the limit, if said.
- tape: time laid out to scale, so that a delay is felt: two to six rows of {"name": the clock time, date or "ten minutes later" as said, "what": what happened then}, earliest first.
- claim: main = {"name", "amount", "cue"} as claimed or reported; after = {"name", "amount", "cue"} as it really was.
- snowball: one amount that keeps growing: two to five rows of {"name", "amount"}.
- ruled: possibilities knocked down one by one: rows of {"name"} ruled out; after = the one left standing, if said.
"""
MODELS = {"bank": r"\bbanks?\b", "exchange": r"\bexchange\b", "company": r"\b(?:compan\w+|firm|corporation|inc|ltd|llc|agency|studio|factory)\b", "house": r"\b(?:house|home|villa|apartment|flat|hotel)\b", "casino": r"\bcasino\b", "vault": r"\bvault\b", "mixer": r"\bmixer\b", "wallet": r"\bwallet\b", "contract": r"\bcontract\b",
          "person": r"\b(?:man|woman|boy|girl|he|she|minister|president|broker|banker|driver|lawyer|brother|sister|father|mother|wife|husband|son|daughter|cousin|uncle|aunt|friend|boss|chief|director|founder|manager|officer|detective|agent|doctor|nurse|teacher|professor|accountant|trader|hacker|thief|courier|dealer|partner|assistant|secretary|mayor|governor|senator|judge|witness|owner|buyer|seller|investor|engineer|scientist|researcher|captain|pilot|guard|general|spy|journalist|reporter|client|promoter)\b"}
MONTHS = "january february march april may june july august september october november december".split()
COUNT = dict(zip("a an one two three four five six seven eight nine ten eleven twelve fifteen twenty thirty forty fifty sixty".split(), (1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 30, 40, 50, 60)))
SPAN = {"second": 1 / 60, "minute": 1, "hour": 60, "day": 1440, "week": 10080, "month": 43830, "year": 525960}


def ground(shot, script, asked):
    """What a moving scene stands or lies on: what was asked for where it can be, or else what belongs to this story."""
    if shot in TABLE: return asked if asked in SHEETS else {"sea": "sea-chart", "city": "blueprint"}.get(asked, TABLE[shot])
    rooms = dict(ROOMS); asked = None if asked in rooms and not re.search(rooms[asked], script, re.I) else asked   # no laboratory in a story without one
    return asked if asked not in (None, "plain") else "hills" if shot == "snowball" else next((k for k, w in ROOMS if re.search(w, script, re.I)), "office")


def hints(text, figures):
    found = figures(text); kinds = [f["cur"] or f["unit"] for f in found]; alike = max([kinds.count(k) for k in kinds] or [0]); ties = len(re.findall(HINTS["web"], text, re.I)); why = len(re.findall(HINTS["reaction"], text, re.I)); made = []
    for shot, words in HINTS.items():
        if not re.search(words, text, re.I) or alike < SUMS.get(shot, 0): continue
        if shot in ("web",) and ties < 2 or shot == "weigh" and not re.search(r",| and ", text) or shot == "needle" and not re.search(r"\b(?:limit|threshold|safe|normal|maximum|allowed|legal|exceed\w*)\b", text, re.I) or shot == "ruled" and not re.search(r"\bruled out|eliminat|excluded|that left|suspects?|possibilit|explanations?|\bnot\b.*\bnot\b|\bneither\b", text, re.I) or shot == "reaction" and not (why > 1 or re.search(r"\b(?:led to|caus|trigger|set off|as a result|which (?:sent|forced|pushed|left|made))", text, re.I)): continue
        made.append(shot)
    if len([1 for m in re.finditer(r"\b\d{1,2}[:.]\d\d\b|\b(?:\w+) (?:minutes|hours|days|weeks|months|years) later\b|\b(?:noon|midnight)\b|\b(?:1[6-9]|20)\d\d\b", text, re.I)]) > 1: made.append("tape")
    return made


def moment(words, before=None):
    """When these words say it was, in minutes: ("clock" or "date", minutes); counted on from the moment before when they say "later"."""
    t = words.lower().strip(); m = re.search(r"\b(\w+) (second|minute|hour|day|week|month|year)s? (?:later|after)\b|\bafter (\w+) (second|minute|hour|day|week|month|year)s?\b", t)
    if m:
        n, unit = m[1] or m[3], m[2] or m[4]; k = COUNT.get(n, float(n) if n.isdigit() else None)
        return (before[0], before[1] + k * SPAN[unit]) if k is not None and before else None
    m = re.search(r"\b(\d{1,2})(?:[:.](\d\d))?\s*(a\.?m|p\.?m|o'clock)?", t)
    if m and (m[2] or m[3]) and int(m[1]) < 25 and int(m[2] or 0) < 60:
        h = int(m[1]); late = (m[3] or "").startswith("p") or re.search(r"\b(?:afternoon|evening|at night)\b", t); early = (m[3] or "").startswith("a") or "morning" in t; h = h % 12 + 12 if late else h % 12 if early else h; at = h * 60 + int(m[2] or 0)
        if before and before[0] == "clock":
            while at < before[1]: at += 720 if not (late or early) and at + 720 >= before[1] else 1440   # past noon, or past midnight
        return "clock", float(at)
    for word, at in (("midnight", 0), ("noon", 720), ("midday", 720)):
        if re.search(rf"\b{word}\b", t): return "clock", float(at + (1440 * -(-(before[1] - at) // 1440) if before and before[0] == "clock" and before[1] > at else 0))
    y = re.search(r"\b(1[0-9]\d\d|20\d\d)\b", t); mo = next((i for i, q in enumerate(MONTHS) if re.search(rf"\b{q}\b", t)), None); d = re.search(r"\b([12]?\d|3[01])(?:st|nd|rd|th)?\b", re.sub(r"\b\d{4}\b", "", t))
    if y or mo is not None:
        year = int(y[1]) if y else int(before[1] // SPAN["year"]) if before and before[0] == "date" else 2000; at = year * SPAN["year"] + (mo or 0) * SPAN["month"] + (int(d[1]) - 1 if d and mo is not None else 0) * 1440
        if not y and before and before[0] == "date" and at < before[1] - 1: at += SPAN["year"]
        return "date", float(at)
    m = re.search(r"\b(day|week|month|year|hour|minute) (\w+)\b", t)
    if m and (m[2].isdigit() or m[2] in COUNT): return "count", float(COUNT.get(m[2]) or int(m[2])) * SPAN[m[1]]
    return None


def build(text, shot, given, words, party, amount, cased, at, bad):
    """The engine's record for one of these scenes. What is wrong with it goes into `bad`."""
    main = given["main"] if isinstance(given.get("main"), dict) else {}; after = given["after"] if isinstance(given.get("after"), dict) else {}; raw = [q for q in given.get("rows") or [] if isinstance(q, dict)]; unit = lambda f: f["cur"] or f["unit"]; made, units = {}, []

    def sized(q, need=True, cued=True):
        row, f = party(q, cued)
        if f: row["value"] = f["n"]; row["display"] = f["display"]; units.append(unit(f))
        elif need: bad.append(f"{shot} needs an amount said in this scene for \"{q.get('name')}\"")
        return row, f

    rows, last, before = [], -1, None
    for q in raw:
        if shot == "web": row = {k: cased(v) for k in ("from", "to") if (v := words(q, k))}; row["cue"] = words(q, "cue", 8) or row.get("to")
        elif shot == "trial":
            row, _ = party({k: v for k, v in q.items() if k != "amount"}); hit, total = (amount(text, q.get(k)) if q.get(k) else None for k in ("hit", "total"))
            if hit and hit["unit"] == "%": row.update(hit=hit["n"], total=100, display=hit["display"])
            elif hit and total: row.update(hit=hit["n"], total=total["n"], display=f"{hit['display']} of {total['display']}")
            else: bad.append("trial needs hit and total, as this scene gives them, in both rows")
            if "hit" in row and (row["hit"] > row["total"] or row["total"] < 1): bad.append("trial needs a hit no larger than its total")
        elif shot == "tape":
            row, _ = party({k: v for k, v in q.items() if k != "amount"}); when = moment(str(q.get("name") or ""), before)
            if words(q, "what"): row["what"] = cased(q["what"])
            if not when: bad.append(f"tape: \"{q.get('name')}\" is not a time that can be measured; use a calendar")
            elif before and when[0] != before[0]: bad.append("tape needs times of one kind: all clock times, or all dates; use a calendar")
            elif before and when[1] < before[1]: bad.append("tape needs the earliest first")
            else: before = when; row["at"] = when[1]
        elif shot in ("streams", "sift", "needle", "snowball"): row, _ = sized(q)
        else:
            row, _ = party(q)
            if shot == "weigh": row["side"] = "right" if str(q.get("side")).lower() in ("right", "after", "against") else "left"
        here = at(text, row.get("cue")) if row.get("cue") else -1
        if here < last or here < 0: row.pop("cue", None)
        else: last = here
        rows.append(row)
    if shot in ROWS:
        least, most = ROWS[shot]
        if not least <= len(rows) <= most: bad.append(f"{shot} needs {least} to {most} rows")
        if shot == "web":
            if any("from" not in q or "to" not in q or q["from"] == q["to"] for q in rows): bad.append("web needs from and to, two different names from this scene, in every row")
        elif any("label" not in q for q in rows) and shot not in ("needle", "snowball"): bad.append(f"{shot} needs a name from this scene in every row")
        elif len({q.get("label", i) for i, q in enumerate(rows)}) < len(rows) and shot not in ("tape", "snowball", "needle"): bad.append(f"{shot} has the same name twice")
        made[KEYS[shot]] = rows
    if bad: return made
    v = [q.get("value", 0) for q in rows]
    if shot == "streams":
        q, f = sized(main, False) if main else ({}, None); percent = units and units[0] == "%"
        if not (q.get("label") or q.get("display")): bad.append("streams needs main: whose money it is, in this scene's words")
        if f and unit(f) != units[0] and percent: units.pop(); q["value"] = 100   # shares of a sum
        elif percent and not f: q["value"] = 100
        if q.get("value") and sum(v) > q["value"] * 1.02: bad.append("streams: the parts are more than the whole")
        if not sum(v): bad.append("streams needs an amount above zero")
        made["from"] = q
        if given.get("way") == "in": made["way"] = "in"
    if shot == "sift" and (any(a < b for a, b in zip(v, v[1:])) or v[0] <= 0): bad.append("sift needs the largest first, each a part of the one before")
    if shot == "snowball" and (any(a > b for a, b in zip(v, v[1:])) or v[0] >= v[-1]): bad.append("snowball needs amounts that keep growing, in order")
    if shot == "needle":
        if main: q, f = sized(main); made["limit"] = q
        elif len(rows) < 2: bad.append("needle needs main, the limit, or two readings")
    if shot == "claim":
        for k, q in (("said", main), ("real", after)):
            row, f = sized(q)
            if "label" not in row: bad.append("claim needs main, what was claimed, and after, what was found, each with a name and an amount")
            made[k] = row
        if not bad and made["said"]["value"] == made["real"]["value"]: bad.append("claim needs two amounts that differ")
        if not bad and at(text, made["real"].get("cue")) < at(text, made["said"].get("cue")): made["real"].pop("cue", None)
    if len(set(units)) > 1: bad.append(f"{shot} cannot measure {' and '.join(sorted(u or 'plain numbers' for u in set(units)))} on one scale")
    if shot == "weigh":
        for k, q in (("left", main), ("right", after)):
            row, _ = party(q, False)
            if "label" not in row: bad.append("weigh needs main and after: the two sides, in this scene's words")
            made[k] = row
    if shot == "ruled" and after:
        row, _ = party(after)
        if "label" in row: made["left"] = row
    if shot == "web":
        names = {n: next((k for k, w in MODELS.items() if re.search(w, n, re.I)), None) for q in rows for n in (q["from"], q["to"])}; kinds = {n: k for n, k in names.items() if k}
        if kinds: made["kinds"] = kinds
        if main and (n := cased(main.get("name") or "")) in names: made["center"] = {"label": n}; cue = words(given, "cue", 8) if given.get("cue") else None; made.update({"center_cue": cue} if cue else {})
    return made
