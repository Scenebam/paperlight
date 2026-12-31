"""The investigation shots the director may ask for: money followed, split, frozen and hidden, schemes built and brought down, records matched. Every name, amount and word on the table is copied from the scene itself."""
import re

import flow_stage
from number_stage import amount

ROWS = {"trail": (2, 7), "globe": (2, 6), "chute": (2, 5), "pyramid": (2, 5), "balloon": (1, 5), "cards": (2, 5), "nest": (2, 5), "match": (1, 4), "roll": (1, 7), "board": (2, 7), "chat": (1, 5), "calendar": (1, 5),
        "gears": (2, 5), "layers": (2, 5), "mobile": (2, 6), "cycle": (2, 6), "fork": (2, 3), "spread": (1, 6), "tug": (2, 2), "press": (1, 5), "versus": (1, 5), **flow_stage.ROWS}
SHOTS = {*ROWS, "burst", "seize", "rug", *flow_stage.SHOTS}
KEYS = {"trail": "stops", "globe": "stops", "chute": "steps", "pyramid": "levels", "balloon": "steps", "cards": "items", "nest": "layers", "match": "pairs", "roll": "rows", "board": "clues", "chat": "messages", "calendar": "days",
        "gears": "wheels", "layers": "sheets", "mobile": "parts", "cycle": "steps", "fork": "roads", "spread": "reached", "tug": "sides", "press": "pages", "versus": "rows", **flow_stage.KEYS}
IDEAS = {"gears", "layers", "mobile", "cycle", "fork", "spread", "tug", "press", "versus"}
FALLS = {"mobile": ("cut", "cut_cue"), "fork": ("take", "cue"), "tug": ("wins", "cue")}   # which of the rows it happens to, and on what words
MOVES = {"trail", "burst", "globe", "seize", "chute", "pyramid", "rug", "roll", "match", *flow_stage.MOVES}   # money is seen going somewhere in these
PLAIN = {"calendar", "globe", "roll", "match", "press", "versus", "spread", *flow_stage.PLAIN}   # these only lay out a record, so they may stand where a death is told
OFTEN = {"trail", "roll", "burst", "calendar", "versus", "press", *flow_stage.OFTEN}   # may come twice in one film; the others are a surprise only once
STANDS = {"pyramid", "balloon", "cards", "rug", "nest", "mobile", "fork", "tug", *flow_stage.STANDS}   # these stand up in a place; the others lie on a table
KINDS = {"wallet", "bank", "exchange", "mixer", "company", "person", "vault", "bridge", "house", "contract", "casino", "unknown"}
TABLES = {"corkboard", "cutting-mat", "world-map", "printout", "banknote-paper"}
WAYS = {"trail": ("by", {"plane", "coin", "bundle", "van", "boat"}), "burst": ("by", {"plane", "coin", "bundle"}), "balloon": ("ends", {"pop", "leak"}), "board": ("link", {"hub", "chain"}), **flow_stage.WAYS}
TALK = re.compile(r"[\"“”]|\b(?:said|says|wrote|writes|told|replied|answered|texted|messaged|asked|tweeted|posted|emailed)\b", re.I)
DATED = re.compile(r"\b(?:\d{4}|\d{1,2}(?:st|nd|rd|th)?|january|february|march|april|may|june|july|august|september|october|november|december|monday|tuesday|wednesday|thursday|friday|saturday|sunday|spring|summer|autumn|fall|winter|christmas|days?|weeks?|months?|years?|morning|night)\b", re.I)
HINTS = {
    "burst": r"\b(?:split|spread|scatter\w*|dispers\w*|fann?ed|broke\w*|sent|moved|divided)\b.*\b(?:wallets|accounts|addresses)\b",
    "trail": r"\b(?:wallets?|exchanges?|mixers?|bridges?|banks?|accounts?|compan(?:y|ies))\b.*\b(?:then|through|via|onward|and on to|next)\b.*\b(?:wallets?|exchanges?|mixers?|bridges?|banks?|accounts?|compan(?:y|ies))\b",
    "seize": r"\b(?:froze\w*|freez\w+|seized?|seizing|confiscat\w+|impound\w+|recovered)\b",
    "rug": r"\brug\b|\b(?:vanished|disappeared|ran off|fled)\b.*\bwith\b|\bpulled (?:the|all)\b.*\b(?:liquidity|money|funds)\b",
    "pyramid": r"\b(?:pyramid|ponzi|recruit\w*|downlines?|multi-?level|new investors)\b",
    "balloon": r"\b(?:valuation|valued at|bubble|hype|inflat\w+)\b",
    "cards": r"\b(?:house of cards|collateral|propped|rested on|built on|depended on|backed by)\b",
    "nest": r"\b(?:shell (?:compan\w+|firms?)|belonged to|owned by|subsidiar\w+|holding compan\w+|offshore)\b",
    "chute": r"\b(?:launder\w*|layer\w*|clean(?:ed)? (?:money|cash))\b",
    "match": r"\b(?:match(?:ed|es)?|identical|same (?:amount|time|address|wallet|sum))\b",
    "roll": r"\b(?:transactions?|on-?chain|blockchain|bank statements?|transfers|records)\b",
    "board": r"\b(?:clues?|evidence|pointed to|linked to|led (?:to|back to)|connected|traced to)\b",
    "gears": r"\b(?:which (?:led|drove|caused|meant|pushed|forced)|led to|in turn|caused|triggered|drove|set off|fuell?ed)\b",
    "layers": r"\b(?:beneath|underneath|under (?:the|it|that)|below|behind the|on the surface|deeper|layers?|hidden (?:in|under|below|behind)|peel\w*)\b",
    "mobile": r"\b(?:reported to|answered to|answers to|worked for|works for|headed|in charge of|under (?:him|her|them)|deput(?:y|ies)|lieutenants?|sons?|daughters?|famil(?:y|ies)|inner circle|chain of command)\b",
    "cycle": r"\b(?:cycle|over and over|again and again|vicious|round and round|repeat\w*|feeds? (?:itself|on itself|back)|spiral\w*|every (?:year|season|day|time)|loop)\b",
    "fork": r"\b(?:could (?:either|have)|had (?:a|two|three) choices?|choice|choose|chose|either|decided|crossroads|options?|instead of)\b",
    "spread": r"\b(?:spread|reached|swept|infected|contagio\w*|outbreak|rippled?|town (?:to|by) town|from \w+ to \w+|caught on)\b",
    "tug": r"\b(?:against|versus|rivals?|fought|battle|dispute\w*|clash\w*|stand-?off|strike|both sides|refused|sued|competed|wanted)\b",
    "press": r"\b(?:headlines?|newspapers?|front pages?|the press|news (?:broke|spread)|reported|papers said|announced|broke the (?:story|news))\b",
    "versus": r"\b(?:while|whereas|compared (?:to|with)|unlike|than|on the other hand|by contrast|before and after|the other)\b",
    "globe": r"\b(?:flew|offshore|overseas|across borders|countries)\b"}

BRIEF = """
BUILT SCENES (for ideas, causes, people's standing, money, schemes, records and clues; they fill the table, so give them no cast. Use the one that shows what these words mean; trail, burst, roll, calendar, versus, press, streams, web, tape, claim and trial at most twice in a film, the others once)
Give "case": {"rows": [{"name": exact words, "amount": exact words, "kind": %s, "cue": exact words}], "main": {"name", "amount", "kind"}, "after": {"name", "amount", "kind"}, "cue": exact words on which it breaks, splits, shuts, fits or is settled, "pick": the name of the row that happens to}, only the parts the shot needs. Names, amounts and cues are copied from this scene; one to five words each. "COULD BE" under a scene suggests some.
- trail: one sum goes from holder to holder (two to seven rows, in the order the money went). Optional "by": plane|coin|bundle|van|boat.
- burst: main splits its money to very many wallets at once; "count": exact words giving how many; after = who gathers it all again, if said.
- globe: money crosses a turning earth; rows are two to six real places named here.
- seize: a cage slams down over main's money on cue; after = what got away, if said.
- chute: coins roll through two to five stages of a scheme; after = what comes out.
- pyramid: two to five levels of people, top first, amount = how many there are; falls on cue. balloon: a value blown up over one to five amounts, then bursts on cue ("ends": pop or leak); after = what it was worth then.
- cards: a house of cards made of the two to five things it rested on; falls on cue. rug: main = the crowd and what they put in, pulled from under them on cue; after = who is left.
- nest: a company inside a company; two to five rows from the outside in; after = who is inside the last.
- match: a torn record whose halves fit; rows of {"name": what is compared, "left": exact words, "right": exact words, "cue"}; cue = the word that says they match.
- roll: payments on a printout read under a magnifying glass; rows of {"from", "to", "amount", "cue"}.
- board: two to seven clues pinned up and tied to main, what they lead to. "link": hub or chain.
- chat: one to five messages the script quotes; rows of {"name": who, "words": the exact words}.
- calendar: leaves fly off between one to five dates; rows of {"name": the date as said, "what": what happened then}.
- gears: why one thing led to the next: two to five causes in order, each turning the next; cue = the words on which it all locks, if said.
- layers: what lies beneath: two to five things from the surface down. cycle: a circle that feeds itself: two to six steps; cue = the words on which it is broken, if said.
- mobile: who stands over whom: main = the one on top, two to six rows hang from them. If one is cut off, dropped or lost: "pick": its name, and cue.
- fork: a choice: main = who chooses, two or three rows = the ways open; "pick": the one taken, and cue, if said.
- spread: something reaches place after place or group after group: main = where it began, one to six rows = whom it reached.
- tug: two sides against each other: exactly two rows; "pick": who won, and cue, if said.
- press: front pages: one to five rows of {"words": up to nine exact words that are news here}.
%s- versus: two things compared point by point: main = the first, after = the second, one to five rows of {"name": what is compared, if said, "left": exact words about main, "right": exact words about after}.
For these a "ground" may also be a table: %s. Pyramid, balloon, cards, rug, nest, mobile, fork, tug, weigh, claim, snowball and ruled stand in any of the places; choose one that belongs to this scene.
In a scene about money, figures, research or evidence, a built scene that moves says more than a picture: choose the one whose movement IS what the words say. Never bend the words to fit one.
""" % ("|".join(sorted(KINDS)), flow_stage.BRIEF, ", ".join(sorted(TABLES)))


def at(text, words):
    words = str(words or "").strip(" .,;:!?\"“”"); m = re.search(rf"(?<!\w){re.escape(words)}(?!\w|[.,]\d)", text, re.I) if words else None; return m.start() if m else -1


def cased(words): words = str(words).strip(" .,;:!?\"“”"); return words[:1].upper() + words[1:]


def hints(text):
    """The shots these words could be told with."""
    from script_plan import figures
    found = [k for k, q in HINTS.items() if re.search(q, text, re.I) and (k != "roll" or figures(text))] + flow_stage.hints(text, figures)
    if re.search(r"[\"“][^\"”]{6,}[\"”]", text): found.append("chat")
    if len(re.findall(r"\b(?:(?:january|february|march|april|may|june|july|august|september|october|november|december) )?(?:1[89]|20)\d\d\b|\b\w+ (?:days|weeks|months|years) later\b", text, re.I)) > 1: found.append("calendar")
    return found


def stage(text, shot, given, places=None):
    """The engine's own record for an investigation scene, or a sentence saying what is wrong. `places` finds the places a text names."""
    given = given if isinstance(given, dict) else {}; bad = []

    def words(q, k, most=6):
        v = str(q.get(k) or "").strip(" .,;:!?\"“”")
        if not v: return None
        if at(text, v) < 0: bad.append(f"{shot}: \"{v}\" is not said in this scene"); return None
        if len(v.split()) > most or len(v) > (110 if most > 6 else 40): bad.append(f"{shot}: \"{v}\" is too long for a label"); return None
        return v

    def party(q, cued=True):
        """A name with, where it is said, its amount."""
        name = words(q, "name"); f = amount(text, q["amount"]) if q.get("amount") else None; made = {}
        if q.get("amount") and not f: bad.append(f"{shot}: \"{q['amount']}\" is not an amount said in this scene")
        if name: made["label"] = cased(name)
        if f and f["display"].lower() not in str(name).lower(): made["display"] = f["display"]
        if q.get("kind") in KINDS: made["kind"] = q["kind"]
        cue = words(q, "cue", 8) if cued and q.get("cue") else None; cue = cue or name or f and f["cue"]
        if cued and cue: made["cue"] = cue
        return made, f

    if shot in flow_stage.SHOTS: made = flow_stage.build(text, shot, given, words, party, amount, cased, at, bad); return (None, bad[0]) if bad else (made, None)
    made = {}; cue = words(given, "cue", 8) if given.get("cue") else None
    main = given["main"] if isinstance(given.get("main"), dict) else {}; after = given["after"] if isinstance(given.get("after"), dict) else {}
    if shot in ROWS:
        rows, last = [], -1; key, (least, most) = KEYS[shot], ROWS[shot]
        for q in [q for q in given.get("rows") or [] if isinstance(q, dict)]:
            f = None
            if shot == "match": row = {"left": words(q, "left"), "right": words(q, "right"), "cue": words(q, "cue", 8) or words(q, "right"), **({"label": cased(q["name"])} if words(q, "name") else {})}
            elif shot == "roll":
                f = amount(text, q.get("amount")); row = {"from": words(q, "from"), "to": words(q, "to"), "amount": f and f["display"], "cue": words(q, "cue", 8) or f and f["cue"]}
                if not f: bad.append(f"roll: \"{q.get('amount')}\" is not an amount said in this scene")
                row.update({k: cased(row[k]) for k in ("from", "to") if row[k]})
            elif shot == "versus": row = {"left": words(q, "left"), "right": words(q, "right"), "cue": words(q, "cue", 8) or words(q, "left"), **({"label": cased(q["name"])} if words(q, "name") else {})}; row.update({k: cased(row[k]) for k in ("left", "right") if row[k]})
            elif shot == "press": v = words(q, "words", 9); row = {"text": cased(v) if v else None, "cue": " ".join(v.split()[:3]).strip(".,;:!?") if v else None}
            elif shot == "chat": v = words(q, "words", 20); row = {"text": cased(v) if v else None, "cue": " ".join(v.split()[:3]).strip(".,;:!?") if v else None, **({"from": cased(q["name"])} if words(q, "name") else {})}
            else:
                row, f = party(q)
                if shot == "calendar" and words(q, "what"): row["what"] = cased(q["what"])
                if shot == "calendar" and not DATED.search(str(q.get("name") or "")): bad.append(f"calendar: \"{q.get('name')}\" is not a date")
                if shot == "pyramid" and f and f["n"] == int(f["n"]) and not f["cur"]: row["count"] = max(1, int(f["n"]))
                if shot == "balloon":
                    if f: row["value"] = f["n"]; row["display"] = f["display"]
                    else: bad.append("balloon needs an amount in every row")
                if shot == "globe":
                    p = next((p for p in (places(text) if places else []) if p["name"].lower() == str(q.get("name") or "").strip().lower()), None)
                    if p: row.update(place=p["name"], lat=round(p["lat"], 3), lon=round(p["lon"], 3))
                    else: bad.append(f"globe: \"{q.get('name')}\" is not a place on the map named in this scene")
                elif shot != "balloon" and "label" not in row: bad.append(f"{shot} needs a name from this scene in every row")
            here = at(text, row.get("cue")) if row.get("cue") else -1
            if here < last or here < 0: row.pop("cue", None)   # told in another order than it happened: it comes when its turn comes
            else: last = here
            rows.append({k: v for k, v in row.items() if v is not None})
        if not least <= len(rows) <= most: bad.append(f"{shot} needs {least} to {most} rows")
        need = {"match": ("left", "right"), "roll": ("from", "to", "amount"), "chat": ("text",), "press": ("text",), "versus": ("left", "right")}.get(shot, ())
        if any(k not in q for q in rows for k in need): bad.append(f"{shot} needs {', '.join(need)} in every row, in this scene's words")
        if len({q.get("label", i) for i, q in enumerate(rows)}) < len(rows) and shot in ("trail", "nest", "cards", "board", "pyramid", *IDEAS): bad.append(f"{shot} has the same name twice")
        if shot == "chat" and not TALK.search(text): bad.append("chat is only for words the script quotes")
        made[key] = rows
    if shot == "balloon" and len({(f["cur"] or f["unit"]) for q in given.get("rows") or [] if isinstance(q, dict) and (f := amount(text, q.get("amount")))}) > 1: bad.append("balloon needs amounts of one kind")
    if shot in ("burst", "seize", "rug", "board", "mobile", "fork", "spread", "versus"):
        q, f = party(main); k = {"burst": "from", "seize": "held", "rug": "on", "board": "center", "mobile": "top", "fork": "who", "spread": "origin", "versus": "left"}[shot]
        whose = {"board": "what the clues lead to", "mobile": "who is on top", "fork": "who chooses", "spread": "where it began", "versus": "the first of the two"}.get(shot, "whose money it is")
        if not (q.get("label") or q.get("display")): bad.append(f"{shot} needs main: {whose}, in this scene's words")
        made[k] = q
    if shot == "burst":
        f = amount(text, given.get("count")); n = f and f["n"]
        if not f or n != int(n) or not 2 <= n <= 100000: bad.append("burst needs count: how many wallets, said in this scene")
        else: made["count"] = int(n); more = re.match(r"\s*(?:\w+ )?(wallets|accounts|addresses|people|companies|banks)\b", text[f["end"]:], re.I); made["to"] = (more[1] if more else "wallets").lower()
    if after:
        q, _ = party(after); k = {"burst": "into", "seize": "lost", "chute": "result", "balloon": "after", "rug": "left", "nest": "inside", "versus": "right"}.get(shot)
        if k and (q.get("label") or q.get("display")): made[k] = q
    if shot == "versus" and "right" not in made: bad.append("versus needs after: the second of the two, in this scene's words")
    if shot in FALLS and (cue or given.get("pick")):
        one = next((q["label"] for q in made[KEYS[shot]] if q.get("label", "").lower() == str(given.get("pick") or "").strip(" .,;:!?").lower()), None)
        if not one or not cue: bad.append(f"{shot} needs both pick, the name of one of its rows, and cue, the words on which it happens; or neither")
        else: made[FALLS[shot][0]], made[FALLS[shot][1]] = one, cue
    if cue:
        if shot in ("gears", "cycle"): made["jam_cue" if shot == "gears" else "break_cue"] = cue
        if shot in ("pyramid", "cards"): made["fall_cue"] = cue
        elif shot == "balloon": made["end_cue"] = cue; made["ends"] = given["ends"] if given.get("ends") in ("pop", "leak") else "pop"
        elif shot in ("burst", "seize", "rug", "match"): made["cue"] = cue
        if shot == "seize": made["by"] = cased(cue) if len(cue) < 14 else "Frozen" if re.search("fr[eo]+z", cue, re.I) else "Seized"
        if shot == "match" and len(cue) < 16: made["verdict"] = cased(cue)
    elif shot in ("seize", "rug"): bad.append(f"{shot} needs a cue: the words on which it happens")
    if shot == "cards" and not cue: made["falls"] = False   # nothing falls that the words do not bring down
    if shot in WAYS and given.get(WAYS[shot][0]) in WAYS[shot][1] and not (shot == "balloon" and not cue): made[WAYS[shot][0]] = given[WAYS[shot][0]]
    coin = re.search(r"\b(BTC|ETH|USDT|USDC|SOL|bitcoins?|ether)\b", text)
    if coin and shot in MOVES - {"match", "roll"}: made["unit"] = {"bitcoin": "BTC", "bitcoins": "BTC", "ether": "ETH"}.get(coin[1].lower(), coin[1].upper())
    return (None, bad[0]) if bad else (made, None)
