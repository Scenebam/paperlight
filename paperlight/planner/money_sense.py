"""Who paid whom, read from a script's own words or from a pasted ledger. Money that was only asked for, owed, promised or refused never moves."""
import functools
import csv
import io
import json
import re

GIVE = set("send pay transfer wire move put deposit give lend invest pour donate hand forward route funnel divert repay return refund stake lock bridge sweep shift siphon launder pump feed inject carry".split())
GET = set("borrow steal take receive collect withdraw drain pull raise loot siphon empty claim cash".split())
LAND = set("land arrive meet end go flow reach return come leave exit move pass travel vanish disappear".split())
SWAP = set("swap convert exchange trade".split())
MEANT = {"may", "might", "could", "would", "should", "must", "if", "will"}
WANTS = {"try", "want", "plan", "hope", "fail", "refuse", "expect", "promise", "need", "agree", "offer", "ask", "threaten", "order", "tell"}
CLAIMS = {"allege", "claim", "accuse", "suspect", "deny", "believe", "charge", "insist", "estimate"}
MONEY = re.compile(r"\b(?:money|funds?|cash|it|half|rest|remainder|everything|all|amounts?|payments?|sums?|proceeds|deposits?|coins?|tokens?|savings|profits?|loans?)\b", re.I)
# what a stop on the trail is, by the word for it; the first that fits
KINDS = [("bridge", "bridge"), ("mixer", "mixer|tumbler"), ("pool", "pool|swap|market maker"), ("vault", "vault|treasury|reserve|safe"), ("contract", "contract|protocol"), ("exchange", "exchange|brokerage"), ("wallet", "wallet|address"), ("bank", "bank|account")]
HOLDER = re.compile(r"\b(?:account|wallet|exchange|bank|company|firm|fund|mixer|address|lender|buyer|investor|charity|trust|scheme|supplier|contractor|broker|office|agency|foundation|partner|platform|vault|contract|pool|bridge|protocol|treasury|chain|network|attacker|hacker|thief|brother|sister|friend|founder|client|customer|trader|casino|business|shell|startup|airline|subsidiary|tumbler|depositor|victim|member|lawyer|dealer|agent|government|user|team|saver|liquidator|student|staff)s?\b", re.I)
CROOK = re.compile(r"\b(?:attacker|hacker|thief|exploiter|intruder|culprit|robber)s?\b", re.I)
THEY = ("he", "she", "him", "her", "them", "they", "himself", "herself")
CASH = {2: "xx", 3: "yen", 4: "yuan", 5: "pesos", 6: "rupees"}   # a parser that has never met USDC reads the price around it well enough in another money


def real(v):
    """Whether the words say it happened. What is only alleged has not been shown to."""
    up = v
    while up is not None:
        if any(c.dep_ == "neg" or c.lower_ in MEANT for c in up.children): return False
        if up.dep_ == "xcomp" and up.head.lemma_ in WANTS or up.dep_ in ("acl", "relcl") and up.tag_ == "VB": return False
        if up.dep_ in ("ccomp", "xcomp", "pcomp") and (up.head.lemma_ in CLAIMS or up.head.head.lemma_ in CLAIMS): return False
        up = up.head if up.dep_ in ("xcomp", "conj", "ccomp") and up.head.pos_ == "VERB" else None
    return v.tag_ != "VB" or any(c.dep_ == "aux" and c.lemma_ in ("have", "do") for c in v.children) or v.dep_ in ("xcomp", "conj") and v.head.lemma_ in ("rush", "begin", "start", "manage", "continue", "go", "help", "use")


def title(chunk):
    """A holder's name as the script gives it, short enough for a tag."""
    words = [t for t in chunk if t.dep_ not in ("det", "poss", "relcl") and not t.is_punct and t.lower_ not in ("own", "same", "called", "named") and t.ent_type_ not in ("DATE", "TIME")]
    s = " ".join(t.text for t in words[-4:]).strip() if not (len(words) == 1 and chunk[0].lower_ == "another") else "Another " + words[0].text; return s[:1].upper() + s[1:]


def kind(name): return next((k for k, ws in KINDS if re.search(rf"\b(?:{ws})s?\b", name, re.I)), None)


def masked(text):
    """The words with every coin's ticker written as an ordinary money of the same length, so nothing moves."""
    return re.sub(r"(?<=[\d.] )(?:thousand |million |billion )?[A-Z]{2,6}\b", lambda m: re.sub(r"[A-Z]{2,6}$", lambda k: CASH[len(k[0])], m[0]), text)


class Trail:
    """The accounts seen so far and what moved between them, scene by scene."""
    def __init__(self, figures, nlp=None): self.figures, self.nlp, self.ids, self.names, self.kinds, self.pots, self.unit, self.named, self.lender, self.house, self.recent = figures, nlp, {}, {}, {}, [], "$", {}, None, None, []; self.done, self.split = [], None

    it, owed, bought, coins = None, None, False, False

    @functools.cached_property
    def main(self): return {}   # the coin each stop is counted in

    def id(self, name): return self.ids.setdefault(name.lower(), "acct-" + (re.sub(r"\W+", "-", name.lower()).strip("-")[:28] or str(len(self.ids))))

    def show(self, v, unit):
        n = next((f"{v / k:,.4g} {w}" for k, w in ((10**9, "billion"), (10**6, "million")) if v >= k and abs(v / k * 1000 - round(v / k * 1000)) < 1e-6), f"{v:,.0f}" if abs(v - round(v)) < .005 else f"{v:,.2f}")
        return unit + n if unit in ("$", "£", "€", "¥", "₦") or unit.endswith("$") else f"{n} {unit}"

    def called(self, doc):
        """\"A lending vault called Fernlock\": later, \"the vault\" is Fernlock."""
        for m in re.finditer(r"\b(?:[Aa]n?|[Tt]he|[Hh]is|[Hh]er|[Tt]heir|[Ii]ts) (?:[\w-]+ ){0,3}?([a-z]+),? (?:called|named|known as) ((?:[A-Z][\w'-]*(?:\.\w+)*|0x\w+)(?: (?:[A-Z][\w'-]*(?:\.\w+)*))*)|\b((?:[A-Z][\w'-]*(?:\.\w+)*)(?: [A-Z][\w'-]*(?:\.\w+)*)*), (?:an?|the|his|her|their|its) (?:[\w-]+ ){0,3}?([a-z]+)\b", doc.text):
            word, name = (m[1], m[2]) if m[1] else (m[4], m[3])
            if re.fullmatch(r"(?:coin|token|currency|cryptocurrency|stablecoin)", word): self.names[word] = name; continue
            if not HOLDER.search(word) or m[3] and re.match(r"(?:In|On|By|At|From|Since|Until|During|After|Before|Then|Later)\b|(?:That|Last|Next)(?: (?:January|February|March|April|May|June|July|August|September|October|November|December|\w+day|Christmas|Easter|Thanksgiving|Ramadan|Eid|Diwali|Hanukkah|Passover|Halloween|New Year(?:'s)?(?: (?:Eve|Day))?|Spring|Summer|Autumn|Fall|Winter))?$", name): continue   # "In July, the team" names nobody
            self.names[word] = name; self.kinds[name] = kind(word)
            if word in ("company", "exchange", "firm", "fund", "platform", "bank", "scheme", "startup", "business", "charity", "broker"): self.house = name; self.named["it"] = name

    def holder(self, tok, doc):
        chunk = next((c for c in doc.noun_chunks if c.start <= tok.i < c.end), None)
        if tok.pos_ == "PRON" and tok.lower_ not in ("someone", "somebody"): return self.named.get(tok.lower_)
        if tok.lower_ in ("someone", "somebody"): self.named.update(dict.fromkeys((*THEY, "crook"), "Someone")); return "Someone"
        if chunk is None: chunk = doc[tok.i:tok.i + 1]
        s = title(chunk)
        if not s: return None
        word = tok.lemma_.lower(); the = any(t.lower_ in ("the", "that", "this", "its", "same") for t in chunk[:1])
        if CROOK.search(s) and the and self.named.get("crook"): return self.named["crook"]
        if CROOK.search(s): self.named.update(dict.fromkeys((*THEY, "crook"), s))
        if any(s == n for n in self.kinds): return s
        if word in self.names and re.match(r",? (?:called|named|known as) ", doc.text[tok.idx + len(tok.text):]): return self.names[word]
        if the and not any(t.pos_ in ("PROPN", "ADJ") for t in chunk if t.i != tok.i):
            if word in self.names: return self.names[word]
            old = next((n for n in reversed(self.recent) if re.search(rf"\b{re.escape(word)}s?\b", n, re.I)), None)
            if old: return old
        at = next((g for p in tok.children if p.dep_ == "prep" and p.lower_ in ("in", "at") for g in p.children if g.ent_type_ == "GPE"), None)
        s = f"{s}, {at.text}" if at is not None and len(s) + len(at.text) < 26 else s
        self.kinds.setdefault(s, kind(s)); return s

    def is_holder(self, t):
        if t.ent_type_ in ("DATE", "TIME", "MONEY", "PERCENT", "CARDINAL", "ORDINAL", "QUANTITY"): return False
        if t.pos_ == "PRON": return t.lower_ in self.named or t.lower_ in ("someone", "somebody")
        return bool(HOLDER.search(t.text)) or t.ent_type_ in ("ORG", "PERSON", "PRODUCT", "NORP") and t.pos_ == "PROPN" or t.pos_ == "PROPN" and (t.text in " ".join(self.kinds).split() or not t.ent_type_ and t.dep_ in ("pobj", "nsubj", "dative"))

    def settle(self, moves):
        """Where the money lies after these payments."""
        self.done += moves
        left = {}
        for a, b, n, u, _ in moves: left[b, u] = left.get((b, u), 0) + n; left[a, u] = left.get((a, u), 0) - n
        ends = [(x, n, u) for (x, u), n in left.items() if n > 0]; givers = {m[0] for m in moves}
        beside = [p for p in self.pots if len(ends) == 1 and ends[0][2] == p[2] and p[0] not in givers and p[0] != ends[0][0] and any(m[1] == p[0] and m[0] in givers for m in self.done)]   # the same hand paid both, so both still hold it
        self.pots = [e for e in reversed(ends)] + [p for p in self.pots if not any(e[2] == p[2] for e in ends) and not any(m[0] == p[0] and m[3] == p[2] for m in moves)] if not (len(ends) > 1 and len({e[2] for e in ends}) == 1) else ends
        self.pots += [p for p in beside if p not in self.pots]

    def pot(self, unit=None): return next((p for p in self.pots if unit is None or p[2] == unit), None)

    def scene(self, doc, cue):
        """The payments these words describe, as a board of accounts, or None."""
        text = doc.text; figs = [f for f in self.figures(text) if (f["unit"] == "money" or f.get("coin")) and f["n"] > 0]
        self.coins = self.coins or any(f.get("coin") for f in figs)   # once a coin is in the story, dollars must say that they are dollars
        for f in figs: f["u"] = f["unit"] if f.get("coin") else f["cur"] or "$"
        if self.nlp and any(f.get("coin") for f in figs): doc = self.nlp(masked(text))
        self.called(doc); moves = []; counted = 0
        for v in doc:
            if len(moves) > counted: self.settle(moves[counted:]); counted = len(moves)
            if v.dep_ in ("nsubj", "nsubjpass", "oprd", "appos") and v.pos_ in ("PROPN", "NOUN") and (v.ent_type_ not in ("GPE", "LOC", "MONEY", "DATE", "CARDINAL") or v.ent_type_ == "GPE" and v.dep_ == "nsubj" and v.head.lemma_.lower() in GIVE | GET | {"open", "say", "buy", "sell"}):
                who = title(next((c for c in doc.noun_chunks if c.start <= v.i < c.end), [v]))
                if v.pos_ == "PROPN" and (v.ent_type_ != "ORG" or " " not in who and not who.isupper() and v.head.lemma_.lower() in GIVE | GET | {"open", "say", "buy", "sell", "launch"}) and who not in (self.house, *self.names.values()): self.named.update(dict.fromkeys(THEY, v.text if v.ent_type_ != "PERSON" else who))
                elif v.pos_ == "NOUN" and v.tag_ == "NNS" and re.search(r"investor|buyer|customer|friend|member|victim|founder|partner|people|depositor", v.lower_): self.named.update(they=who, them=who)
            if v.dep_ == "nsubj" and v.pos_ in ("NOUN", "PROPN") and v.ent_type_ not in ("PERSON", "GPE", "MONEY", "DATE") and (self.is_holder(v) or v.text.lower() in self.names): self.it = self.holder(v, doc)
            lemma = v.lemma_.lower()
            if lemma == "buy" and re.search(r"\btokens?\b", v.sent.text): self.bought = True
            if v.pos_ == "NOUN" and lemma == "lender": self.lender = "Lender"
            if v.pos_ != "VERB" or lemma not in GIVE | GET | LAND | SWAP or not real(v): continue
            kids = list(v.children); own = any(c.dep_ in ("nsubj", "nsubjpass") for c in kids); up = v.head if v.dep_ in ("conj", "xcomp") and not own else None
            while up is not None and not any(c.dep_ in ("nsubj", "nsubjpass") for c in up.children) and up.dep_ in ("conj", "xcomp"): up = up.head
            near = kids + ([c for c in up.children if c.dep_ in ("nsubj", "nsubjpass")] if up is not None else [])
            who = next((c for c in near if c.dep_ in ("nsubj", "nsubjpass")), None); passive = any(c.dep_ in ("nsubjpass", "auxpass") for c in kids)
            cut = min((min([t.i, *(c.left_edge.i for c in t.children if c.dep_ in ("nsubj", "nsubjpass") and c.i > v.i)]) for t in v.subtree if t.i > v.i and t.pos_ in ("VERB", "AUX") and t.dep_ in ("conj", "advcl", "relcl", "ccomp")), default=max(t.i for t in v.subtree) + 1)
            low = min([v.i, *(t.i for t in who.subtree)]) if who is not None and own else v.i; part = [t for t in v.subtree if t.i < cut and t.i >= low and t is not v]; after = [t for t in part if t.i > v.i]
            last = v.sent.end if v.dep_ == "xcomp" and cut >= v.right_edge.i else cut; clip = lambda t: t.i < cut; first, final = doc[low].idx, doc[last].idx if last < len(doc) else 10**9
            here = [f for f in figs if first <= f["at"] < final]; said = " ".join(t.text for t in part)
            paid = who is not None and not HOLDER.search(who.text) and (MONEY.search(who.text) or who.lower_ in ("both", "amount") or any(who.left_edge.idx <= f["at"] <= who.right_edge.idx for f in figs) and who.ent_type_ not in ("PERSON", "ORG") and who.lemma_.lower() not in ("people", "person", "man", "woman"))
            objs = lambda *ps: [t for t in after if t.dep_ in ("pobj", "conj") and self.after(t) in ps and not (t.dep_ == "pobj" and t.head.lower_ in ("in", "at") and t.head.head.pos_ == "NOUN" and self.is_holder(t.head.head)) and clip(t) and self.is_holder(t)]
            src = next((self.holder(t, doc) for t in objs("from", "of") if self.after(t) == "from" or re.search(r"\bout of\b", said)), None)
            by = next((self.holder(t, doc) for c in kids if c.dep_ == "agent" for t in c.children if t.dep_ == "pobj"), None)
            gets = [t for t in kids if t.dep_ == "dative" and t.pos_ != "ADP"] + [t for c in kids if c.dep_ == "dative" and c.pos_ == "ADP" for t in c.children]; gets = [t for t in gets if t.pos_ == "PROPN" or self.is_holder(t)]
            seen = [*gets, *objs("to", "into", "in", "with", "at", "onto", "for" if lemma in ("leave", "exit") else "to", "among", "between")]
            to = list(dict.fromkeys(x for x in (self.holder(t, doc) for t in seen) if x)); lands = [g.text if g.dep_ != "conj" or g.left_edge.i == g.i else doc[g.left_edge.i:g.i + 1].text for g in after if g.ent_type_ == "GPE" and g.dep_ in ("pobj", "conj")]
            via = [f"Banks: {', '.join(lands)}"] if len(lands) > 1 and re.search(r"\bbanks in\b", said) else list(dict.fromkeys(self.holder(t, doc) or t.text for t in after if t.dep_ in ("pobj", "conj") and self.after(t) in ("through", "via", "using") and (self.is_holder(t) or t.ent_type_ == "GPE")))
            giver = None if who is None or paid else self.holder(who, doc) if self.is_holder(who) or who.pos_ == "PROPN" else None if who.pos_ == "PRON" else title(next((c for c in doc.noun_chunks if c.start <= who.i < c.end), [who])) if lemma not in LAND else None
            if giver and giver.lower() in ("it", "that", "this", "which", "who"): giver = None
            if giver is None and who is not None and who.lower_ == "it" and here and not passive and self.it and lemma in GIVE | GET: giver, paid = self.it, False
            if not here and self.bought and any(t.dep_ == "dobj" and t.lemma_.lower() in ("token", "coin") for t in kids): continue   # what was bought was never counted
            if lemma == "repay" and not here and self.owed and any(t.dep_ == "dobj" and t.lemma_ in ("loan", "debt") for t in kids):
                payer = giver if giver and giver.lower() not in THEY else (moves[-1][1] if moves else self.owed[1])
                if payer != self.owed[0]: moves.append((payer, self.owed[0], self.owed[2], self.owed[3], v.idx))
                continue
            pot = self.pot(here[0]["u"] if here else None) or (self.pot() if not here else None); at = v.idx
            if lemma in SWAP:
                if len(here) < 2 or not (giver or pot): continue
                mine = giver or pot[0]; place = next((self.holder(t, doc) for t in after if t.dep_ == "pobj" and t.pos_ == "PROPN" and self.after(t) in ("on", "through", "at", "via", "using", "in") and t.ent_type_ not in ("DATE", "TIME", "MONEY", "GPE")), None) or next((self.holder(t, doc) for t in objs("on", "through", "at", "via", "in")), None) or "Swap"; self.kinds[place] = self.kinds.get(place) or "pool"
                if pot and pot[0] != mine and giver in THEY: mine = pot[0]
                moves += [(mine, place, here[0]["n"], here[0]["u"], at), (place, mine, here[1]["n"], here[1]["u"], here[1]["cue"])]; continue
            half = re.search(r"\bhalf\b", said, re.I); rest = re.search(r"\b(?:rest|remainder|remaining)\b", said, re.I)
            if here: n, u = here[0]["n"], here[0]["u"]
            elif pot and (paid or MONEY.search(said)) and (lemma not in ("take", "steal", "give", "hand", "raise", "claim") or passive): n, u = pot[1], pot[2]
            else: continue
            if here: self.split = None
            other = not here and self.split if rest or re.search(r"\bother half\b", said, re.I) and len(to) < 2 else None
            if not here and rest and not other: n = max(pot[1] - sum(m[2] for m in moves if m[0] == pot[0] and m[3] == u), 0) or n
            if other: pot, n, u, src = (other[0], other[1], other[2]), other[1], other[2], other[0]
            elif here and pot and lemma not in GET and pot[1] > n and pot[2] == u: self.split = (src or pot[0], pot[1] - n, u)
            elif not here and half and len(to) < 2: n = n / 2; self.split = (src or pot[0], n, u)
            if lemma in GET and not passive or lemma == "raise":
                thing = next((t for t in kids if t.dep_ == "dobj" and self.is_holder(t)), None)
                src = src or (self.holder(thing, doc) if thing is not None and lemma in ("drain", "empty", "loot") else None) or (self.lender or "Lender" if lemma == "borrow" else self.house if lemma == "withdraw" and self.house != giver else None)
                if giver and src and src != giver:
                    moves.append((src, giver, n, u, at))
                    if lemma == "borrow": self.owed = (src, giver, n, u)
                continue
            if giver and self.kinds.get(giver) in ("bridge", "mixer") and pot and pot[0] != giver: via, giver = [giver], pot[0]
            if lemma in LAND and (paid or giver is None):
                left = next((self.holder(t, doc) for t in kids if t.dep_ == "dobj" and self.is_holder(t)), None) if lemma in ("leave", "exit") else None
                if left is None and lemma in ("reach",): to = [self.holder(t, doc) for t in kids if t.dep_ == "dobj" and self.is_holder(t)] or to
                if len(self.pots) > 1 and not here and not half and not rest and not src and not left and to:
                    moves += [(a, to[0], m, w, at) for a, m, w in self.pots if a != to[0]]; continue
                giver = src or left or (pot[0] if pot else None)
            elif lemma in LAND and lemma not in GIVE: continue
            else: giver = src or by or giver
            if giver is None: giver = pot[0] if pot and (paid or passive or via) else None
            elif not here and pot and not src and self.kinds.get(giver) is None and giver.lower() != pot[0].lower(): giver = pot[0]   # "he moved it": out of where it was lying
            if giver is None: continue
            back = bool(re.search(r"\bback\b|\brepaid\b", said + " " + v.text))
            if back and not to: to = [x for x in [next((m[0] for m in reversed([*self.done, *moves]) if m[1] == giver), None) or self.lender] if x]
            if not to and lemma in ("put", "invest", "pour", "deposit", "send") and self.house and self.house != giver: to = [self.house]
            if not to and via and re.search(r"\banother chain\b", said): to = ["Another chain"]
            to = [x for x in to if x.lower() != giver.lower()]
            hops = [giver, *[x for x in via if x and x.lower() != giver.lower()]]
            moves += [(a, b, n, u, at) for a, b in zip(hops, hops[1:])]
            if not to: continue
            share = [n / 2] * 2 if len(to) == 2 and half else [h["n"] for h in here] if len(here) == len(to) else [n] if len(to) == 1 else None
            if share: moves += [(hops[-1], x, k, u, at) for x, k in zip(to, share)]
        for t in doc:   # what was launched or founded holds what people put in
            if t.pos_ == "PROPN" and (t.head.lemma_ in ("name", "call") or t.dep_ == "appos") and re.search(r"\b(?:coin|token|fund|scheme|company|charity|platform|bank)\b", " ".join(x.text for x in t.head.head.subtree), re.I): self.house = self.house or t.text
        if len(moves) > counted: self.settle(moves[counted:])
        if not moves: return None
        for a, b, *_ in moves:
            for x in (a, b):
                if x in self.recent: self.recent.remove(x)
                self.recent.append(x)
        edges = [{"from": self.id(a), "to": self.id(b), "value": int(n) if n == int(n) else n, "unit": u, "cue": at if isinstance(at, str) else cue(text, at)} for a, b, n, u, at in moves]; nodes, held = {}, {}
        for a, b, n, u, _ in moves:
            for x in (a, b): nodes.setdefault(x, {"id": self.id(x), "label": x, **({"kind": self.kinds[x]} if self.kinds.get(x) else {})}); held.setdefault(x, {}).setdefault(u, [0, 0])
            held[a][u][1] += n; held[b][u][0] += n
        for x, q in nodes.items():
            u = self.main.setdefault(x, next(iter(held[x])))   # a stop is counted in the first coin it held, in every scene
            if u in held[x]: top = max(held[x][u]); q.update(value=int(top) if top == int(top) else top, display=self.show(top, u))
            if u != "$": q["unit"] = u
        for e in edges:
            if e["unit"] == "$" and not self.coins: del e["unit"]
            else: e["display"] = self.show(e["value"], e["unit"])
        return {"nodes": list(nodes.values()), "edges": edges}

    def after(self, t):
        while t.dep_ == "conj":
            p = next((c for c in t.children if c.dep_ == "prep"), None)
            if p is not None: return p.lower_
            t = t.head
        return t.head.lower_

FAILED = re.compile(r"(?:failed|failure|cancell?ed|rejected|declined|reverted|reversed|dropped|pending|unconfirmed|void(?:ed)?|error)", re.I)


def rows(text):
    """A pasted ledger's rows, or None when the text is not one that says who paid whom, in one currency."""
    try: table = json.loads(text)
    except ValueError: table = None
    if isinstance(table, dict): table = next((v for v in table.values() if isinstance(v, list)), None)
    if table is not None and not (isinstance(table, list) and table and all(isinstance(x, dict) for x in table)): return None
    if table: table = [{str(k): "" if v is None else str(v) for k, v in x.items()} for x in table]
    lines = [l for l in text.strip().splitlines() if l.strip()]
    if not table and len(lines) < 3: return None
    try: table = table or list(csv.DictReader(io.StringIO("\n".join(lines)), dialect=csv.Sniffer().sniff("\n".join(lines[:4]), ",;\t|")))
    except csv.Error: return None
    find = lambda *ws: next((k for w in ws for k in table[0] if k and re.search(rf"\b{w}\b", k.replace("_", " "), re.I)), None)
    src, dst, amt = find("from", "sender", "source", "payer"), find("to", "receiver", "recipient", "destination", "payee", "beneficiary"), find("amount", "value", "sum", "total")
    if not (src and dst and amt): return None
    when, unit, note = find("date", "time", "timestamp", "day"), find("asset", "currency", "token", "coin"), find("note", "memo", "description", "comment", "purpose", "label", "status", "type"); state = find("status", "state", "result")
    out = []
    for r in table:
        plain = re.fullmatch(r"\s*[\d.]+[eE][+-]?\d+\s*", r[amt] or "")
        try: n = float(plain[0] if plain else re.sub(r"[^\d.\-]", "", r[amt] or ""))
        except ValueError: return None
        if n <= 0 or not (r[src] or "").strip() or not (r[dst] or "").strip(): return None
        out.append({"from": r[src].strip(), "to": r[dst].strip(), "n": n, "unit": (r.get(unit) or "").strip() if unit else (re.search(r"_(usd|eur|gbp|ngn|eth|btc)\b", amt, re.I) or [0, re.match(r"\D*", r[amt].strip())[0].strip()])[1], "when": (r.get(when) or "").strip()[:10] if when else "", "at": (r.get(when) or "").strip() if when else "", "failed": any(FAILED.fullmatch((r.get(k) or "").strip()) for k in ([state] if state else [note] if note else [])), "note": (r.get(note) or "").strip() if note else ""})
    if all(x["failed"] for x in out): return None
    if len({x["unit"] for x in out}) == 1: return out
    return out if all(re.fullmatch(r"[A-Za-z][\w.]{1,9}", x["unit"]) for x in out) else None   # several coins may share a ledger, each counted in its own; an amount with no coin beside others cannot be read


def day(when):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", when); names = "January February March April May June July August September October November December".split()
    return f"{int(m[3])} {names[int(m[2]) - 1]}" if m and 1 <= int(m[2]) <= 12 else when


def listed(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def story(ledger, effects=True):
    """A ledger told in the order it happened. Every sentence is a row, a sum of rows or the ledger's own note; what the rows do not say is said to be missing."""
    SIGN = {"USD": "$", "EUR": "€", "GBP": "£", "$": "$", "€": "€", "£": "£"}; num = lambda v: (f"{v:,.8f}" if v >= 1e-6 else f"{v:.18f}").rstrip("0").rstrip(".")
    amount = lambda v, u: SIGN[u.upper()] + num(v) if u.upper() in SIGN else f"{num(v)} {u}".strip(); main = {}; coin = lambda u, show=None: {} if not u or SIGN.get(u.upper(), u) == "$" else {"unit": SIGN.get(u.upper(), u), **({"display": show} if show else {})}
    def totals(rs):
        """A sum in each coin; two coins are never added together."""
        by = {}
        for r in rs: by[r["unit"]] = by.get(r["unit"], 0) + r["n"]
        return listed([amount(v, u) for u, v in by.items()])
    dead = sum(r.get("failed", False) for r in ledger); ledger = [r for r in ledger if not r.get("failed")]; steps = []
    if all(re.match(r"\d{4}-\d\d-\d\d", r["when"]) for r in ledger): ledger = sorted(ledger[::-1] if ledger[0]["when"] > ledger[-1]["when"] else ledger, key=lambda r: r.get("at", r["when"]))   # a newest-first ledger is read from the bottom
    for r in ledger:
        g = steps[-1] if steps else None
        if g and len(g["rows"]) < 4 and g["rows"][0]["unit"] == r["unit"] and not g.get("swap") and (g["way"] != "out" and all(x["to"] == r["to"] for x in g["rows"]) or g["way"] != "in" and all(x["from"] == r["from"] and x["to"] != r["to"] for x in g["rows"])):
            g["rows"].append(r); g["way"] = "in" if all(x["to"] == r["to"] for x in g["rows"]) else "out"
        elif g and len(g["rows"]) == 1 and g["rows"][0]["unit"] != r["unit"] and (g["rows"][0]["to"], g["rows"][0]["from"]) == (r["from"], r["to"]): g["rows"].append(r); g["swap"] = True   # one coin in, another back: a swap
        else: steps.append({"rows": [r], "way": None})
    beats, turns, came, went, held = [], [], {}, {}, {}; ids = {}; name = lambda n: ids.setdefault(n, f"acct-{len(ids) + 1}")
    def beat(text, shot, **k): beats.append({"id": f"b{len(beats) + 1}", "narration": text, "assets": [], "shot": shot, "mood": "cold", "data_claims": [text], "narrative_role": "evidence", "visual_intent": "Follow the money from account to account", **k})
    def paper(text, lines, key): beat(text, "document"); beats[-1]["assets"] = [{"id": "record", "kind": "document", "medium": "photo", "role": "hero", "cue": " ".join(text.split()[:3]), "subject": "creased cream typed record lying flat, seen from above, with worn edges", "document": {"title": "", "lines": lines, "key_line": key, "key_cue": key}}]
    outside = [r for i, r in enumerate(ledger) if not any(x["to"] == r["from"] for x in ledger[:i])]; first = totals(outside); ends = [n for n in dict.fromkeys(r["to"] for r in ledger) if not any(r["from"] == n for r in ledger)]
    days = list(dict.fromkeys(day(r["when"]) for r in ledger if r["when"])); span = f"between {days[0]} and {days[-1]}" if len(days) > 1 else f"on {days[0]}" if days else "in this ledger"
    payers = len({r["from"] for r in outside}); lead = f"{first} left {payers} accounts {span}." if payers > 1 else f"{first} left {outside[0]['from']} {span}." if outside else f"{len(ledger)} payments were made {span}."
    ask = f"This ledger follows it through {len(ledger)} payments." + (f" {dead} more {'is' if dead == 1 else 'are'} marked as not completed, and moved nothing." if dead else ""); paper(f"{lead} {ask}", [lead], first if outside else f"{len(ledger)} payments")
    for g in steps:
        rs = g["rows"]; total = totals(rs); on = list(dict.fromkeys(day(r["when"]) for r in rs if r["when"])); when = f"From {on[0]} to {on[-1]}, " if len(on) > 1 else f"On {on[0]}, " if on else ""; a, z = rs[0]["from"], rs[0]["to"]
        if g.get("swap"): text = f"{when}{a} sent {amount(rs[0]['n'], rs[0]['unit'])} to {z} and got {amount(rs[1]['n'], rs[1]['unit'])} back."
        elif len(rs) == 1: text = f"{when}{a} sent {total} to {z}."
        elif g["way"] == "in": text = f"{when}{listed([r['from'] + ' sent ' + amount(r['n'], r['unit']) for r in rs])}. All of it went to {z}: {total}."
        else: text = f"{when}{a} split {total}: {listed([amount(r['n'], r['unit']) + ' to ' + r['to'] for r in rs])}."
        text = text[0].upper() + text[1:]
        for r in rs:
            for book, k in ((went, "from"), (came, "to")): book.setdefault(r[k], {}); book[r[k]][r["unit"]] = book[r[k]].get(r["unit"], 0) + r["n"]
        u = rs[0]["unit"]; stays = lambda n: came.get(n, {}).get(u, 0) - went.get(n, {}).get(u, 0)
        old = [n for n in dict.fromkeys([r["from"] for r in rs]) if came.get(n, {}).get(u) and stays(n) > 1e-9 and not g.get("swap") and not any(r["from"] == n and r["unit"] == u for h in steps[steps.index(g) + 1:] for r in h["rows"])]
        if old: text += f" {amount(stays(old[0]), u)} never left {old[0]}, and the ledger does not say why."
        notes = [n for n in dict.fromkeys(r["note"] for r in rs) if n and not re.fullmatch(r"(?:withdraw\w*|deposit\w*|transfer\w*|swap\w*|bridge\w*|send|sent|payment|confirmed|success\w*|ok|completed?|in|out)", n, re.I)]   # a note that only names the payment adds nothing
        nodes = {}
        for r in rs:
            for n in (r["from"], r["to"]):
                u = main.setdefault(n, r["unit"]); v = max(came.get(n, {}).get(u, 0), went.get(n, {}).get(u, 0))
                nodes[n] = {"id": name(n), "label": n, "value": v, "display": amount(v, u), **coin(u), **({"kind": kind(n)} if kind(n) else {})}
        beat(text, "flow", flow={"nodes": list(nodes.values()), "edges": [{"from": name(r["from"]), "to": name(r["to"]), "value": r["n"], **coin(r["unit"], amount(r["n"], r["unit"])), "cue": amount(r["n"], r["unit"])} for r in rs]})
        if notes and (g is steps[0] or g is steps[-1] or len(notes[0].split()) > 1 and notes[0] not in held): paper(f'Beside {"these payments" if len(rs) > 1 else "that payment"}, the ledger says: {notes[0]}.', [notes[0]], notes[0])
        for n in notes: held[n] = True
    payers = {}
    for r in ledger: payers.setdefault(r["to"], set()).add(r["from"])
    def upstream(n, stop):
        """Every account whose money could have reached this one without passing through `stop`."""
        got, todo = {n}, [n]
        while todo:
            for p in payers.get(todo.pop(), set()) - got - {stop}: got.add(p); todo.append(p)
        return got
    meets = next((n for n in came if len({r["from"] for r in ledger if r["to"] == n and not any(h.get("swap") and r in h["rows"] for h in steps)}) > 1 and all(any(x["to"] == r["from"] for x in ledger) for r in ledger if r["to"] == n) and set.intersection(*(upstream(r["from"], n) for r in ledger if r["to"] == n))), None)   # only money that parted can meet again
    if meets:
        b = next(b for b in beats if any(e["to"] == name(meets) for e in b.get("flow", {}).get("edges", [])) and b is [q for q in beats if any(e["to"] == name(meets) for e in q.get("flow", {}).get("edges", []))][-1])
        b["narration"] += f" So the separate trails met again at {meets}."; b["narrative_role"], b["mood"] = "turn", "tense"; turns.append({"scene": b["id"], "against": beats[1]["id"], "because": "what was split comes together again"})
    if ends:
        kept = [f"{e} received {listed([amount(v, u) for u, v in came[e].items()])}" for e in ends[:4]]; close = f"The trail ends there. {listed(kept)}. The ledger does not say who owns {'it' if len(ends) == 1 else 'them'}."; beat(close, "overview"); beats[-1]["narrative_role"] = "ending"
    if effects:
        for i, b in enumerate(beats): b["ground"] = "ledger"; b["colors"] = ["oxblood", "cream", "sage"] if b["narrative_role"] == "turn" else ["cream", "sage", "bone"]; b.update({"transition": "turn" if b["narrative_role"] == "turn" else "cut"} if i else {})
    return {"schema_version": "scene-plan-v1", "title": lead[:70], "topic_domain": "investigation", "source_type": "structured_data", "beats": beats}, {"scenes_without_a_picture": [], "turns": turns, "looked_for_and_not_found": []}
