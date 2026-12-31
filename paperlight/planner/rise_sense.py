"""How a story's numbers move through time, where it stands in its rise and fall, and how sure the words are about a real person."""
import re

MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
WHEN = re.compile(rf"\b(?:(?:in|by|on|since|until|during) )?((?:\d{{1,2}} )?{MONTH}(?: \d{{1,2}},?)?(?: (?:1[5-9]|20)\d\d)?|(?:late |early |mid-)?(?:1[5-9]|20)\d\d)\b", re.I)
LATER = re.compile(r"\b((?:\w+ ){1,2}(?:years?|months?|weeks?|days?|hours?|minutes?) later|(?:the )?next (?:day|morning|week|month|year)|today|now|overnight|by morning)\b", re.I)
# what is being measured, by the words around the amount; the first that fits
MEASURES = [("loss", r"\blost (?:about |around |nearly |almost |over |more than |another )?[$£€¥₦]?\d|\bloss(?:es)? of (?:about |around |nearly |over |more than )?[$£€¥₦]?\d"), ("fortune", r"\b(?:fortune|net worth|wealth)\b"), ("price", r"\b(?:price|coin|token|share price|shares?|stock|bitcoin|ether|pound|naira|rate)\b[^.!?]*\b(?:was|traded|trading|cost|fell|dropped|rose|climbed|jumped|hit|reached|worth|crashed|sank|soared|collapsed|peaked)\b"),
            ("balance", r"\b(?:account|balance|savings|wallet|vault|pot)\b[^.!?]*\b(?:with|had|held|holds|grew|grown|fell|dropped|rose|down|up|contained|worth|showed|shrank|left)\b"), ("value", r"\b(?:valued|valuation|worth|market value)\b|\b(?:company|firm|business|start-?up|it) was sold for\b"),
            ("tally", r"\bthere (?:were|are|was)\b"), ("count", r"\b(?:had|counted|reached|grew to|served|employed|claimed)\b")]
MEASURES = [(k, re.compile(p, re.I)) for k, p in MEASURES]
MOVED = re.compile(r"\b(?:grown|grew|risen|rose|climbed|jumped|soared|fallen|fell|dropped|crashed|sank|slid|shrank|shrunk|collapsed|plunged|cut|slashed|doubled|down|up|hit|reached|peaked)\b", re.I)
NOTHING = re.compile(r"\b(?:to|worth) (nothing|zero)\b", re.I)
PEOPLE = re.compile(r"^\s+(?:\w+ )?(users|customers|members|investors|stores|employees|locations|clients|subscribers|accounts)\b", re.I)


LOSER = re.compile(r"\b((?!(?:It|He|She|They|This|That|The|In|By|On|Then|But|And)\b)[A-Z][\w&.\-]*(?: [A-Z][\w&.\-]*)*|(?:[Aa]nother|[Aa] (?:second|third|different|rival)|[Tt]he other) [a-z]+) (?:had |has |also |later )*(?:lost|reported a loss|held a loss)\b()")
PAID = re.compile(r"\b(?:invested|raised|put in|owed?|owes|borrowed|spent|paid|pay|fined|settled)\b", re.I)
SHARE = re.compile(r"\b(?:price|coin|token|shares?|stock|bitcoin|ether|pound|naira)\b[^.!?]*?\b(?:was|traded|trading|cost|fell|dropped|rose|climbed|jumped|hit|reached|crashed|sank|soared|collapsed|peaked)\b", re.I)

DROVE = re.compile(r"\b(?:driv\w+|drove|push\w*|sen[dt]\w*|bid\w*|forc\w+|lift\w*|rais\w+)\b[^.!?,]{0,20}\bprices?\b[^.!?,]{0,30}\b(?:from|to|past|above|below)\b", re.I)
TRADED = re.compile(r"\b(?:buy\w*|bought|sell\w*|sold|trad(?:e|ed|ing)|hoard\w*|prices? of|stockpil\w+)\b((?: (?!and\b|to\b|for\b|from\b|in\b|at\b)[a-z\-]+){1,6})", re.I)
WENT = re.compile(r"\b([a-z\-]+) (?:had |has |then |suddenly |later )*(?:rose|climbed|jumped|soared|fell|dropped|crashed|sank|slid|collapsed|plunged|peaked|traded|hit|reached)\b[^.!?,]{0,12}\b(?:to|at)\b", re.I)

LABELS = {"loss": "What had been lost", "fortune": "What the fortune was worth", "price": "What one was worth", "value": "What it was worth", "balance": "What the account held"}

OWNER = re.compile(r"\b((?!(?:It|He|She|They|This|That|The|In|By|On)\b)[A-Z][\w&.\-]*(?: [A-Z][\w&.\-]*)*) (?:was |is |were |had been )?(?:now |then |already |still |briefly )?(?:valued at|worth)\b|\bvalued ((?!It\b)[A-Z][\w&.\-]*(?: [A-Z][\w&.\-]*)*) at\b")


class Course:
    """Every value the story gives for the same thing, in the order it gives them."""
    def __init__(self, figures): self.figures, self.lines, self.last, self.when, self.year, self.kept, self.whose, self.shelf, self.alone, self.drawn, self.sold = figures, {}, None, "", "", {}, {}, {}, None, None, set()

    def scene(self, text, sentences):
        """The chart this scene adds to, or None. Points told earlier come without a cue: they are already drawn."""
        new = {}
        for line in sentences:
            low = line.lower(); figs = [f for f in self.figures(line) if f["n"] > 0]; zero = NOTHING.search(line)
            dates = [(m.start(), m[1][0].upper() + m[1][1:].rstrip(",")) for m in [*WHEN.finditer(line), *LATER.finditer(line)] if not re.fullmatch(r"may", m[0])]; dates.sort()
            for i, (at, d) in enumerate(dates):
                y = re.search(r"\d{4}", d); self.year = y[0] if y else self.year
                if not y and self.year and re.fullmatch(MONTH, d, re.I): dates[i] = (at, f"{d} {self.year}")   # the year the story is in
            what = next((k for k, p in MEASURES if p.search(line)), None); self.sold |= {w for m in TRADED.finditer(low) for w in m[1].split()}
            if what in (None, "count") and (DROVE.search(line) or "price" in {*self.lines, *new} and any(m[1].lower() in self.sold for m in WENT.finditer(line))): what = "price"   # what the story said was bought is what has the price
            if what in (None, "count") and self.last and MOVED.search(line) and re.match(r"(?:(?:in|by|on) [^,]+, )?(?:it|that|they|the number)\b", low): what = self.last   # "by March, it had grown to"
            if what is None and self.last and re.match(r"(?:in|by|on) [^,]+, (?:it was|it stood at)\b", low): what = self.last
            if what is None: self.when = dates[-1][1] if dates else self.when; continue
            lost_by = LOSER.search(line) if what == "loss" else None; owner = lost_by or OWNER.search(line) if what in ("loss",) else OWNER.search(line) if what in ("value", "fortune", "price") else None; owner = owner and (owner[1] or owner[2])
            if owner and self.whose.get(what) not in (None, owner):   # another company has a line of its own
                self.shelf[what, self.whose[what]] = [*self.lines.pop(what, []), *new.pop(what, [])]; self.lines[what] = self.shelf.pop((what, owner), []); self.kept.pop(what, None)
            if owner: self.whose[what] = owner
            kind = "count" if what == "count" else "money"; own = []
            for f in figs:
                if re.match(r"\s+cents?\b", line[f["end"]:]): f.update(n=f["n"] / 100, unit="money", display=f["display"] + " cents")   # 62 cents is part of a dollar
            for f in figs:
                at = re.search(rf"(?<![\w.,]){re.escape(f['cue'])}\s+[A-Za-z]+", line)
                if len(f["cue"]) < 3 and at: f["cue"] = at[0]   # "1" alone is heard in too many places
            if what == "tally":
                for f in figs:
                    m = re.match(r"\s+(?!of\b|more\b)([a-z]+s)\b", line[f["end"]:]); key = m[1] if m else self.last if self.last in self.lines or self.last in new else None
                    if not f["unit"] and key and key not in ("years", "months", "days", "weeks", "hours", "minutes") and dates: own.append((f, key))
                figs = []
            for f in figs:
                if re.match(r"\s+(?:more|less|years?|months?|percent)\b", line[f["end"]:]) or f["unit"] == "%": continue
                named = PEOPLE.match(line[f["end"]:])
                if kind == "count" and named and not f["cur"]: own.append((f, named[1].lower()))
                elif kind == "money" and not named and (f["unit"] == "money" or f.get("coin") or not f["unit"] and (what in self.lines or what in new) and f["n"] >= 1000):
                    said = line[:f["at"]]; falls = max((m.start() for m in re.finditer(r"\b(?:lost|loss(?:es)?)\b", said, re.I)), default=-1)
                    priced = max(((m.end(), m.start()) for m in SHARE.finditer(said)), default=(-1, -1)); paid = max((m.end() for m in PAID.finditer(said) if m.end() > priced[0] and re.search(r"[,;]|\b(?:and|but|then|before|after|while|so)\b", said[max(priced[0], 0):m.start()])), default=-1)   # fell to what buyers had paid is still a price
                    if what == "loss" and priced[1] > falls and priced[0] > paid:   # a loss and a share price in one breath are two different things
                        own.append((f, "price")); continue
                    if what == "loss" and not re.search(r"\b(?:lost|loss(?:es)? of|it was|it stood at|to|reached)\b[^.!?,\d]{0,18}[$£€¥₦]?$", line[:f["at"]], re.I): continue
                    if what != "loss" and re.search(r"\b(?:invested|raised|put in|lost|owed?|owes|borrowed|spent|paid)\b(?:(?!valu|worth)[^.!?,])*$", line[:f["at"]], re.I): continue   # what was paid in is not what it was worth
                    if what in ("value", "fortune", "price") and not re.search(r"\b(?:valu\w+|worth|at|to|from|for|was|cost|hit|reached|of)\b[^.!?]{0,24}$", line[:f["at"]], re.I): continue
                    if what == "price" and re.search(r"\d[^.!?]*, [^.!?]*$", line[:f["at"]]) and not re.search(r"\b(?:price|to|at|worth|was|cost|hit|reached|traded)\b[^,.!?]*$", line[:f["at"]], re.I): continue   # the debt it set off is not another price
                    own.append((f, what))
            for f, key in own:
                at = [d for d in dates if d[0] <= f["at"]] or dates; when = at[-1][1] if at else self.when; first = re.search(r"\bfrom\s+(?:about |around |roughly )?$", line[:f["at"]], re.I)
                old = [*self.lines.get(key, []), *new.get(key, [])]; cur = f["cur"] or (old[-1]["unit"] if old and not f.get("coin") else "") or (f["unit"] if f.get("coin") else "")
                began = self.when if first and re.search(r"\b(?:within|in|over|for|after) (?:a|an|one|two|three|four|five|six|\d+|the next)\b[^.!?,]*\b(?:days?|weeks?|months?|years?)\b", low) and not [d for d in dates if d[0] < f["at"]] else ""   # "within a year" counts from where the story last stood
                point = {"when": began or "Before" if first else when or "Then", "value": f["n"], "display": f["display"] if f["cur"] or f.get("coin") or f["display"].endswith("cents") or key not in ("value", "fortune", "price", "balance") else cur + f["display"], "cue": f["cue"], "unit": cur}
                new.setdefault(key, []).append(point); self.last = key
            if zero and (own or what in self.lines): new.setdefault(own[-1][1] if own else what, []).append({"when": dates[-1][1] if dates else self.when or "Then", "value": 0, "display": zero[1].lower(), "cue": zero[1], "unit": (self.lines.get(what) or new.get(what) or [{"unit": ""}])[-1]["unit"]})
            self.when = dates[-1][1] if dates else self.when
        best = self.alone = self.drawn = None
        for key, points in new.items():
            old = self.lines.get(key, []); points = [p for p in points if not any(p["value"] == q["value"] and p["when"] == q["when"] for q in old)]
            if not points: continue
            if key == "loss" and old and points[0]["value"] <= old[-1]["value"]: continue   # a smaller loss is another loss, not this one shrinking
            unit = next((p["unit"] for p in [*old, *points] if p["unit"]), ""); points = [p for p in points if p["unit"] in (unit, "")]; joined = [*old, *points]; self.lines[key] = joined
            if len(joined) == 1 and not old: self.alone = {"key": (key, self.whose.get(key)), "unit": unit, "point": {k: v for k, v in joined[0].items() if k != "unit"}}
            if len(old) >= 8 or len(joined) < 2 or len({p["value"] for p in joined}) < 2: continue
            shown = [{k: v for k, v in p.items() if k != "unit" and not (k == "cue" and i < len(old))} for i, p in enumerate(joined)][:8]
            fell = next((i for i in range(1, len(shown)) if shown[i]["value"] < .7 * shown[i - 1]["value"]), None)
            whens = [p["when"] for p in shown]; loose = any(w in ("Before", "Then") for w in whens) or len(set(whens)) < len(whens)
            if self.kept.setdefault(key, "figure" if loose and key in LABELS else "trend") == "figure" and len(shown) < 7:   # one number said again, with no dates to set it against
                best = {"figure": {"label": LABELS[key], "unit": unit, "steps": shown}}; continue
            self.drawn = (key, self.whose.get(key)); best = {"unit": unit, "points": shown, **({"turn": fell} if fell else {})}
        return best


STAGES = [("start", r"\b(?:founded|co-founded|launched|opened|started|set up|began|registered|invented|dropped out|had an idea)\b"),
          ("rise", r"\b(?:valued|valuation|worth|raised|grew|grown|invested|investors|expanded|cover of|hired|soared|joined|customers|doubled|famous|celebrit\w+|stadium)\b"),
          ("crack", r"\b(?:but|however|reported|published|questions?|asked to|rushed to|refused|warned|warning|whistleblower|lost|losses|leaked|noticed|could not|could give wrong|secret(?:ly)?|no blockchain|investigat\w+|audit\w*|suspicious|doubts?|sell his)\b"),
          ("collapse", r"\b(?:bankrupt\w*|collapsed?|crashed|fell|dropped|hole|vanished|disappeared|not been seen|empty|gone|went down|not there|resigned|arrested|shut down|zero|nothing|cancelled|froze|frozen|raided|closed)\b"),
          ("after", r"\b(?:convicted|guilty|sentenced|jailed|prison|today|still owes?|offers up to|years later|seen since|wanted|appeal\w*|reward)\b")]
STAGES = [(k, re.compile(p, re.I)) for k, p in STAGES]
LOOK = {"start": ("calm", ["cream", "kraft", "sage"]), "rise": ("warm", ["mustard", "cream", "teal"]), "crack": ("cold", ["newsprint", "cream", "charcoal"]), "collapse": ("tense", ["oxblood", "bone", "charcoal"]), "after": ("cold", ["charcoal", "bone", "navy"])}


def arc(texts):
    """Where each scene stands from the start to what came after, or nothing when the story does not both rise and fall. It never steps back."""
    order = [k for k, _ in STAGES]; n = len(texts); hits = [[len(p.findall(t)) for _, p in STAGES] for t in texts]
    if not any(h[0] or h[1] for h in hits[:max(1, n // 2)]) or not any(h[3] or h[4] for h in hits[n // 2:]) or not any(h[1] for h in hits): return []
    best = [[(-9.0, 0)] * 5 for _ in texts]
    for i, h in enumerate(hits):
        for k in range(5):
            came = max(((best[i - 1][j][0], j) for j in range(k + 1)), default=(0, 0)) if i else (0 if k < 2 else -3, 0)
            best[i][k] = (came[0] + min(h[k], 2) - (.3 if i and came[1] < k - 1 else 0), came[1])
    k = max(range(5), key=lambda j: best[-1][j][0]); out = []
    for i in range(n - 1, -1, -1): out.append(order[k]); k = best[i][k][1]
    return out[::-1]


SURE = [("convicted", r"\b(?:was |were |been )?(?:convicted|found guilty|pleaded guilty|admitted|confessed|sentenced)\b|\bfound \w+(?: \w+)? guilty\b"), ("denied", r"\b(?:denies|denied|pleaded not guilty|not guilty|acquitted|cleared of|never (?:been )?(?:charged|convicted))\b"), ("charged", r"\b(?:charged|indicted|accused|sued)\b"),
        ("alleged", r"\b(?:alleg\w+|prosecutors (?:say|said|claim)|police (?:say|said|believe)|according to|reportedly|suspected)\b")]
SURE = [(k, re.compile(p, re.I)) for k, p in SURE]


def standing(line):
    """How far the words go: alleged, charged, denied or convicted. \"Not guilty\" is never a conviction."""
    if re.search(r"\b(?:not guilty|acquitted|cleared of|never (?:been )?(?:charged|convicted))\b", line, re.I): return "denied"
    line = re.sub(r"\bpolice (?:say|said) (?:that )?(?:it|they|each|one|these|those)(?: \w+){0,2} (?:fetch|sell|sells|worth|cost|costs)\b", " ", line, flags=re.I)
    return next((k for k, p in SURE if p.search(line)), None)   # a price police quote accuses nobody
