"""One reader's account of a script: who each word means, what passes from whom to whom, and what each amount measures.
The reader never plans, and nothing it says is used unless the script's own words hold it."""
import re

from rise_sense import standing
from stage_sense import DOES

ACTS = {v: two for v, two in DOES.values()}
SORTS = {"person", "place", "organization", "object", "crowd", "digital", "idea"}
ACCOUNTS = {"vault", "contract", "pool", "bridge", "mixer", "exchange", "wallet", "bank"}

FELL = {"plunged", "fell", "dropped", "crashed", "sank", "tumbled", "slumped", "collapsed"}
MOVED_BY = re.compile(r"\b(?:shares?|stocks?|prices?|value|sales|revenue|profits?|index|market|currency|coins?|tokens?)\b[^.;!?\d]{0,30}?\b(?P<how>plunged|fell|dropped|crashed|sank|tumbled|slumped|collapsed|rose|jumped|climbed|soared|surged)\b(?: by)?(?: (?:more than|over|about|nearly|almost|some|around))? (?P<cue>(?P<n>\d+(?:\.\d+)?) ?(?:percent|per cent|%))", re.I)
BOOKED = re.compile(r"\b(?:moved|shifted|transferred|took)\b(?:[^.;]|\.\d)*?\b(?:out of|from) (?:the |its |their )?(?P<a>[a-z][a-z ]{2,28}?),? and (?P<how>(?:booked|recorded|counted|entered|listed|hid)(?: them| it)?) (?:as|in|under|among) (?P<z>[a-z][a-z ]{2,28}?)(?= instead|[,.;]|$)", re.I)   # costs moved from one page of the books to another
NUMBERS = {w: n for n, w in enumerate("two three four five six seven eight nine ten".split(), 2)}
SPLIT = re.compile(r"\bsplit (\w+)[- ]for[- ](?:one|1)\b", re.I)

PROMPT = f"""You read a script that will be narrated over pictures. Say what each numbered line means. You do not plan scenes or choose pictures.

Reply with one JSON object: {{"lines": [ ... ]}}, one entry for each numbered line, in order, each with:
- "n": the line's number.
- "shows": the two to five people and things in that line a viewer should see, most telling first. Take in the things people use, open, print, carry or hide, and each item of a list, not only who acts. Each is:
  - "words": the exact words in the line that name it, copied letter for letter. A pronoun is allowed.
  - "is": what those words mean here, in plain words. A crypto wallet is "a crypto wallet address", not a purse.
  - "sort": one of {", ".join(sorted(SORTS))}.
  - "who": for a person, the full name the script gives, also when the words are a pronoun; otherwise "".
  - "article": the title of the English Wikipedia article about exactly this person, place, building, machine or thing; "" when there is none or you are not sure. Never a related or similar one.
  - "object": the plain physical thing to photograph for it, as a short everyday noun phrase. For a thing, the thing itself: "a gold coin", "a padlock". For unnamed people, the tool, paper or machine they are using in that very act: "a laptop", "a printed bank statement". For something on a computer, the machine it is seen on. Never a figure of speech, and never an object that only shares a word with it. "" only when nothing physical takes part.
- "payments": money, coins or goods that really pass from one holder to another in that line. When money comes in to a holder and goes out again, that is two payments. Each is:
  - "from" and "to": who gives and who receives, as short names a label could carry. Use the same name for the same holder in every line.
  - "from_kind" and "to_kind": one of {", ".join(sorted(ACCOUNTS))}, or "" for people, firms and anything else.
  - "amount": the exact words of the amount in that line, or "" when the line gives none. Never work one out.
  - "words": the exact words in the line that say it passes.
- "values": amounts that measure the same thing at different moments of the story, such as what a hoard was worth. Each is:
  - "of": a short name for what is measured, the same in every line that measures it. Two different things never share a name.
  - "amount": the exact words in the line.
  - "when": the date or time words the script gives for it, exactly as written anywhere in the script, or "".
- "moves": what somebody or something visibly does in that line, and really did. Each is:
  - "does": one of {", ".join(sorted(ACTS))}.
  - "who" and "what": the exact words, from "shows", for who does it and what it is done to; "what" is "" when nothing is.
  - "words": the exact words in the line that say it.

Leave a list empty rather than guess. Nothing that was only planned, feared, promised or denied goes in "payments" or "moves"."""


def numbered(lines): return "\n".join(f"{i}. {line}" for i, line in enumerate(lines, 1))


class Reading:
    def __init__(self, said, lines, script, figures):
        """Keeps only what the script's words hold; what was dropped is listed in `unheld`."""
        self.lines, self.figures, self.unheld, self.drawn = lines, figures, [], {}
        given = {e.get("n"): e for e in said.get("lines", []) if isinstance(e, dict)}; self.entries = []
        for i, line in enumerate(lines, 1):
            e = given.get(i, {}); each = lambda k: [x for x in e.get(k) or [] if isinstance(x, dict)]
            def held(k, x, *need):
                ok = all(isinstance(x.get(w), str) and x[w] and self.find(line, x[w]) >= 0 for w in need)
                if not ok: self.unheld.append({"line": i, k: x})
                return ok
            shows = [s for s in each("shows") if held("shows", s, "words") and s.get("sort") in SORTS]
            self.entries.append({"line": line, "shows": shows, "payments": [p for p in each("payments") if held("payments", p, "words", *(["amount"] if p.get("amount") else [])) and p.get("from") and p.get("to") and p["from"].lower() != p["to"].lower()],
                                 "values": [v for v in each("values") if held("values", v, "amount") and v.get("of")], "moves": [m for m in each("moves") if held("moves", m, "words", "who") and m.get("does") in ACTS]})
            e = self.entries[-1]; e["payments"] = [p for p in e["payments"] if not re.search(r"\b(?:stock|share|all-stock|all-share)[- ](?:takeover|swap|deal|merger|acquisition)\b", p["words"], re.I) or re.search(r"\bcash\b", line, re.I)]; e["payments"] = [] if re.search(r"\b(?:no|without(?: any)?|not a (?:cent|dollar|penny) of) cash\b|\b(?:paid|entirely|wholly|solely|purely|only)(?: for)?(?: it| them)? (?:in|with) (?:its |their |his |her )?(?:own )?(?:stock|shares)\b", line, re.I) else [p for p in e["payments"] if not (re.search(r"\ball-(?:stock|share)\b", line, re.I) and not re.search(r"\bcash\b", line, re.I))]   # paid in shares, so no money moves
            m = BOOKED.search(line)
            if m and not e["payments"] and standing(re.sub(r"\baccording to (?:the |its |their )?(?:\w+ )?(?:accounts|records|books|filings|statements)\b", "", line, flags=re.I)) in (None, "convicted") and not re.search(r"\?$|\b(?:whether|if|would|could|might|may have|planned|proposed|considered|asked)\b", line[:m.end()] + line[-1], re.I) and not re.search(r"\b(?:never|not)\b", re.split(r"[,;:] ", line[:m.end()])[-1] if "," not in m[0] else re.split(r"[,;:] ", line[:m.start()])[-1] + m[0], re.I): e["payments"].append({"from": m["a"].strip(), "to": m["z"].strip(), "from_kind": "", "to_kind": "", "amount": "", "words": m["how"]})
            for v in self.entries[-1]["values"]:
                if v.get("when") and self.find(script, v["when"]) < 0: self.unheld.append({"line": i, "when": v["when"]}); v["when"] = ""

    @staticmethod
    def find(text, words):
        m = re.search(rf"(?<!\w){re.escape(words.strip())}(?!\w)", text, re.I); return m.start() if m else -1

    def of(self, text, kind):
        """What was read in these lines, each with where its words begin."""
        out = []
        for e, start in self.within(text):
            for x in e[kind]:
                at = start + self.find(e["line"], x["amount"] if kind == "values" else x["words"])
                if 0 <= at < len(text): out.append({**x, "at": at})
        return out

    def within(self, text):
        """The lines this scene holds, and where each begins in it: before the scene does, when a long line was parted."""
        return [(e, text.index(e["line"]) if e["line"] in text else -e["line"].index(text)) for e in self.entries if e["line"] in text or text in e["line"]]

    def breaks(self, line):
        """Where a long line turns from what is there to what is paid, so that each is seen."""
        e = next((e for e in self.entries if e["line"] == line), None); first = min((self.find(line, p["words"]) for p in e["payments"]), default=0) if e else 0
        cuts = [m.end() for m in re.finditer(r"[,;] (?=(?:while|and|but|where|then|before|after)\b)", line) if m.end() <= first and len(line[:m.start()].split()) >= 8 and len(line[m.end():].split()) >= 8]
        return cuts[-1] if cuts and any(self.find(line, s["words"]) < cuts[-1] for s in e["shows"]) else None

    def amount(self, text, x):
        """The amount as the script writes it, counted in its own coin."""
        from script_plan import COIN_WORDS
        if not x.get("amount"): return None
        line = next(e["line"] for e, start in self.within(text) if start <= x["at"] < start + len(e["line"])); low = self.find(line, x["amount"])
        f = next((f for f in self.figures(line) if low <= f["at"] < low + len(x["amount"]) + 1), None)
        if f is None or f["n"] <= 0 or f["unit"] == "%": return None
        coin = re.match(r"\s+([A-Za-z]+?)s?\b", line[f["end"]:]) if not (f["cur"] or f.get("coin") or f["unit"]) else None; coin = coin and COIN_WORDS.get(coin[1].lower())
        return {**f, "coin": f.get("coin") or bool(coin), "u": f["unit"] if f.get("coin") else coin or f["cur"] or ""}

    def figure(self, text, low, long):
        """The amount written at this place, counted in its own coin, with the words around it left as the script has them."""
        from script_plan import COIN_WORDS
        f = next((f for f in self.figures(text) if low - 1 <= f["at"] <= low + long), None)
        if f is None or f["n"] <= 0 or f["unit"] == "%": return None
        coin = re.match(r"\s+([A-Za-z]+?)s?\b", text[f["end"]:]) if not (f["cur"] or f.get("coin") or f["unit"]) else None; coin = coin and COIN_WORDS.get(coin[1].lower()); u = f["unit"] if f.get("coin") else coin or f["cur"]
        return {"n": f["n"], "u": u, "cue": f["cue"], "text": f["cur"] + f["display"].removeprefix(f["cur"])} if u else None

    def board(self, text, trail, cue):
        """Who passes what to whom in this scene. A payment with no amount moves without one; none is ever made up."""
        paid = self.of(text, "payments"); nodes, edges, moves = {}, [], []
        for p in paid:
            f = self.amount(text, p); f = f if f and f["u"] else None
            for name, k in ((p["from"], p.get("from_kind")), (p["to"], p.get("to_kind"))):
                nodes.setdefault(name.lower(), {"id": trail.id(name), "label": name[:1].upper() + name[1:], **({"kind": k} if k in ACCOUNTS else {})})
            edges.append({"from": trail.id(p["from"]), "to": trail.id(p["to"]), "cue": cue(text, p["at"]), **({"value": f["n"], "unit": f["u"], "display": trail.show(f["n"], f["u"])} if f else {})})
            if f: moves.append((p["from"], p["to"], f["n"], f["u"]))
        if not edges: return None
        if len(moves) == len(edges):
            for q in nodes.values():
                mine = [m for m in moves if q["id"] in (trail.id(m[0]), trail.id(m[1]))]; u = trail.main.setdefault(q["label"], mine[0][3])
                top = max(sum(m[2] for m in mine if m[3] == u and trail.id(m[k]) == q["id"]) for k in (0, 1))
                if top: q.update(value=top, display=trail.show(top, u), **({"unit": u} if u != "$" else {}))
        else:
            for e in edges: [e.pop(k, None) for k in ("value", "unit", "display")]   # sums beside unsaid ones would weigh them against each other
        return {"nodes": list(nodes.values())[:4], "edges": [e for e in edges if {e["from"], e["to"]} <= {q["id"] for q in list(nodes.values())[:4]}]}

    def drop(self, text):
        """\"Shares plunged 80 percent\": how much of it was left, set against the whole of it before."""
        m = MOVED_BY.search(text)
        if not m: return None
        n = float(m["n"]); down = m["how"].lower() in FELL
        if down and n > 100: return None
        return {"unit": "%", "points": [{"when": "Before", "value": 100, "display": "100%"}, {"when": "After", "value": round(100 - n if down else 100 + n, 2), "display": f"{'Down' if down else 'Up'} {m['n']}%", "cue": m["cue"]}], **({"turn": 1} if down and n > 30 else {})}

    def chart(self, text, script=""):
        """The line one measured thing follows through the story, once it has been measured twice. A share split in ten is worth a tenth from then on, so what came before is drawn on the same footing."""
        best = None; again = lambda v, f: sum(x["of"].lower() == v["of"].lower() for e in self.entries for x in e["values"]) > 1; split = SPLIT.search(script); parts = split and NUMBERS.get(split[1].lower(), int(split[1]) if split[1].isdigit() else 0); place = script.find(text)
        for v in self.of(text, "values"):
            f = self.amount(text, v)
            if not f or not f["u"]: continue
            shared = {x["of"].lower() for e in self.entries for x in e["values"] if re.search(r"\b(?:shares?|stocks?)\b", x["of"], re.I)}; mine = len(shared) < 2 or any(x["of"].lower() == v["of"].lower() for e in self.entries if split and split[0] in e["line"] for x in e["values"])
            if parts and mine and place >= 0 and re.search(r"\b(?:shares?|stocks?)\b", v["of"], re.I):
                if place + v["at"] < split.start(): was = f; f = {**f, "n": f["n"] / parts, "same": f"{was['cur']}{f['n'] / parts:,.2f}".replace(".00", "") + " after the split"}; v = {**v, "when": v.get("when") or "Before the split"}
                elif not v.get("when"): v = {**v, "when": "After the split"}
            line = self.drawn.setdefault((v["of"].lower(), f["u"]), []); when = v.get("when") or ""
            if any(p["value"] == f["n"] and p["when"] == (when or p["when"]) for p in line): continue
            when = re.sub(r"^(?:in|on|by|at|during) ", "", when, flags=re.I); line.append({"when": when[:1].upper() + when[1:] if when else "Then", "value": f["n"], "display": f["cur"] + f["display"].removeprefix(f["cur"]), "cue": f["cue"], **({"note": f"= {f['same']}"} if f.get("same") else {})})
            if len(line) == 1 and again(v, f) and not best: best = {"unit": f["u"], "points": [{**line[0]}]}   # the rest of it comes in a later scene
            if 2 <= len(line) <= 8:
                fresh = [p for p in line if self.find(text, p["cue"]) >= 0]
                shown = [{k: x for k, x in p.items() if k != "cue" or p in fresh} for p in line]; fell = next((i for i in range(1, len(shown)) if shown[i]["value"] < .7 * shown[i - 1]["value"]), None)
                best = {"unit": f["u"], "points": shown, **({"turn": fell} if fell else {})}
        if best:
            at = self.find(text, split[0].split(" ", 1)[1]) if split else -1; k = next((n for n, p in enumerate(best["points"][:-1]) if "note" in p and "note" not in best["points"][n + 1]), None)
            if k is not None and (at >= 0 or split and split.start() < place): best["between"] = [{"after": k, "text": f"1 share becomes {parts}", **({"cue": text[at:at + len(split[0].split(" ", 1)[1])]} if at >= 0 else {})}]   # told in a scene of its own, it is already there
        return best

    def acts(self, text, found, flat, cue):
        """What the things on the table do, as it was read; a flat photograph goes nowhere."""
        def on_table(words):
            at = words and self.find(text, words)
            return None if at in (None, "", -1) else next((f["asset"]["id"] for f in found if at <= f["at"] < at + len(words) or f["at"] <= at < f["at"] + len(f["key"])), None)
        out = []
        for m in self.of(text, "moves"):
            who, what = on_table(m["who"]), on_table(m.get("what")); two = ACTS[m["does"]]
            if who is None or two and (what is None or what == who) or m["does"] in ("walk", "drive", "fly", "chase") and who in flat: continue
            if not any(a["from"] == who and a["verb"] == m["does"] for a in out): out.append({"verb": m["does"], "from": who, **({"to": what} if two else {}), "cue": cue(text, m["at"])})
        return out[:4]
