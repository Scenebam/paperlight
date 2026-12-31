"""Scenes built by code from the grammar of one passage, for whatever the director could not be asked or did not get right: amounts, causes, sides, choices,
owners, clues and dates. Every word on the table is copied from the passage, and what is denied, doubted or only alleged is not built."""
import re

import case_stage
import number_stage

DOUBT = re.compile(r"\b(?:not|never|no|nobody|nothing|neither|none|without|cannot|\w+n['’]t|allege\w*|accus\w*|suspect\w*|rumou?r\w*|claim\w*|might|may|perhaps|possibly|if|would|unless|supposed\w*|estimated)\b", re.I)
DENIED = re.compile(r"\b(?:not|never|no|nobody|none|without|cannot|\w+n['’]t)\b", re.I)
LEADS = {"cause", "trigger", "drive", "fuel", "spark", "feed", "create", "produce", "force", "push", "raise", "bring"}
FIGHT = {"sue", "fight", "oppose", "battle", "challenge", "confront", "resist", "defeat", "beat"}
WON = {"defeat", "beat"}
OPEN = set("it this that these those they them he she him her we us you i who which what everyone everything something someone one others another each both all".split())
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DATE = re.compile(rf"\b(?:{MONTH} \d{{1,2}}(?:st|nd|rd|th)?(?:, \d{{4}})?|\d{{1,2}} {MONTH}(?: \d{{4}})?|{MONTH} (?:1[5-9]|20)\d\d|(?<=in )(?:1[5-9]|20)\d\d)\b")


PAID = {"pay", "send", "transfer", "wire", "give"}
CLOCK = re.compile(r"\s*(?:o['’]clock|a\.?m\b|p\.?m\b|in the (?:morning|afternoon|evening)|at night)", re.I)


def phrase(t, most=6):
    """The thing a word stands for, as it is said, without what is hung on behind it."""
    if t.lower_ in OPEN or t.pos_ not in ("NOUN", "PROPN"): return None
    if t.pos_ == "NOUN" and (own := re.match(r",? (?:called|named|known as) ((?:[A-Z][\w&'’-]*)(?: [A-Z][\w&'’-]*){0,3})", t.doc.text[t.idx + len(t):])): return own[1]   # a company called Alpine is Alpine
    left = [q for q in t.lefts if q.dep_ in ("det", "amod", "compound", "nmod", "nummod", "poss", "quantmod")]; a = min([q.left_edge.i for q in left] + [t.i]); b = t.i + 1
    if left and left[0].dep_ == "det" and left[0].i == a and left[0].lower_ in ("a", "an", "some", "another"): a += 1
    of = next((q for q in t.rights if q.lower_ == "of" and q.i == b), None); one = of and next((q for q in of.children if q.dep_ == "pobj"), None)
    if one and one.i + 1 - a <= most: b = one.i + 1
    while b - a > most and a < t.i: a += 1
    words = t.doc[a:b].text.strip(" ,;:"); return words if len(words) <= 38 else None


def named(t):
    """The things of a list that begins with this one: "the market, the school and the hospital"."""
    heads = [t]
    for c in t.doc.noun_chunks:
        if c.start > heads[-1].i and re.fullmatch(r"\s*(?:,|and|or|&|\s)+", t.doc[max(phrase_end(heads[-1]), heads[-1].i + 1):c.start].text + " "): heads.append(c.root)
    return [p for q in heads if (p := phrase(q))]


def phrase_end(t):
    p = phrase(t); at = t.doc.text.find(p, max(0, t.idx - len(p))) if p else -1
    return next((q.i for q in t.doc if q.idx >= at + len(p)), len(t.doc)) if at >= 0 else t.i + 1


def doing(v):
    """What would be done, as it is said: "open the gates"."""
    o = part(v, "dobj"); b = phrase_end(o) if o is not None else v.i + 1; words = v.doc[v.i:b].text
    return words if len(words.split()) <= 6 and len(words) <= 38 else None


def part(v, *deps): return next((q for q in v.children if q.dep_ in deps), None)


def after(v, *preps):
    """What stands behind a preposition of this verb."""
    return next((o for p in v.children if p.dep_ in ("prep", "agent") and p.lower_ in preps for o in p.children if o.dep_ == "pobj"), None)


def rows(names): return [{"name": n} for n in names]


def scenes(doc, figures):
    """(shot, what the engine is told) for this passage, the strongest first."""
    text = doc.text; found = figures(text); clean = lambda v: not DOUBT.search(v.sent.text)
    small = [f for f in found if f["cur"] or f["n"] >= 13]
    whole = [f for f in small or found if f["n"] == int(f["n"]) and 0 < f["n"] < 10 ** 12 and not (not f["cur"] and re.fullmatch(r"(?:1[5-9]|20)\d\d", f["cue"])) and not CLOCK.match(text[f["end"]:])]
    if any(f["cur"] for f in whole): whole = [f for f in whole if f["cur"]]
    if out := re.search(r"\b([\w,]+) (?:out )?of (?:the |its |their |every )?([\w,]+)\b", text):
        a, b = (number_stage.amount(text, out[k]) for k in (1, 2))
        if a and b and a["at"] < b["at"] and a["n"] <= b["n"] <= 400: yield ("people" if b["n"] <= 40 and re.search(r"\b(?:people|men|women|workers|children|patients|passengers|voters|members|families|investors)\b", text, re.I) else "ratio"), {"numbers": {"hit": out[1], "total": out[2]}}
    paid = []
    for v in doc:
        if v.pos_ not in ("VERB", "AUX") or not clean(v): continue
        who, what, low = part(v, "nsubj", "nsubjpass"), part(v, "dobj", "attr"), v.lemma_.lower(); passive = who is not None and who.dep_ == "nsubjpass"
        if low in PAID and who is not None and not passive and phrase(who):
            end = next((q.i for q in doc if q.i > v.i and q.lemma_.lower() in PAID and q.pos_ == "VERB"), len(doc)); stop = doc[end].idx if end < len(doc) else len(text); sums = [f for f in found if v.idx < f["at"] < stop and (f["cur"] or f["n"] >= 13)]
            between = lambda a, z: [c.root for c in doc.noun_chunks if a <= c.start_char < z]   # "paid a mixer 290 coins", or "paid 290 coins to a mixer"
            to = sums and (next((t for t in between(v.idx + len(v), sums[0]["at"]) if phrase(t) and phrase(t) not in sums[0]["cue"]), None) or next((t for t in between(sums[0]["end"], stop) if t.dep_ == "pobj" and t.head.lower_ == "to" and phrase(t)), None))
            name = to and re.split(r"\s+[$£€]?\d", phrase(to))[0]
            if name and not re.match(r"[$£€]?\d", name): paid.append((phrase(who), name, sums[0]["cue"], v.text))
        if low == "lead": what = after(v, "to")
        if low in LEADS | {"lead"} and who is not None and what is not None:
            chain = [p for p in (phrase(who), phrase(what)) if p]; more = next((q for q in doc if q.dep_ in ("relcl", "conj", "advcl") and q.i > what.i and q.lemma_.lower() in LEADS | {"lead"}), None)
            last = more is not None and (after(more, "to") if more.lemma_.lower() == "lead" else part(more, "dobj")) or None
            if len(chain) == 2 and last is not None and (p := phrase(last)): chain.append(p)
            if passive: chain = []
            if len(chain) > 1: yield "gears", {"case": {"rows": rows(chain)}}
        if low in FIGHT and who is not None and not passive and what is not None and phrase(who) and phrase(what):
            two = [phrase(who), phrase(what)]; yield "tug", {"case": {"rows": rows(two), **({"pick": two[0], "cue": v.text} if low in WON else {})}}
        if (o := after(v, "against")) is not None and who is not None and phrase(who) and phrase(o): yield "tug", {"case": {"rows": rows([phrase(who), phrase(o)])}}
        if low == "belong" and who is not None and (o := after(v, "to")) is not None or passive and low in ("own", "control") and (o := after(v, "by")) is not None:
            if phrase(who) and phrase(o): yield "nest", {"case": {"rows": rows([phrase(o), phrase(who)])}}
        if low in ("freeze", "seize", "confiscate") and (m := next((f for f in found if f["cur"] and f["at"] > v.idx), None)): yield "seize", {"case": {"main": {"name": phrase(what) if what is not None and not re.search(r"\d", phrase(what) or "1") else None, "amount": m["cue"]}, "cue": v.text}}
        if low in ("spread", "reach", "sweep") and who is not None and not passive:
            start, to = after(v, "from"), after(v, "to", "through", "into", "across") if low != "reach" else what
            if start is not None and to is not None and phrase(start) and named(to): yield "spread", {"case": {"main": {"name": phrase(start)}, "rows": rows(named(to)[:6])}}
        if low in ("find", "discover", "uncover", "recover", "collect") and not passive and what is not None and len(named(what)) > 1:
            to = next((o for q in doc if q.lemma_.lower() in ("point", "lead", "link", "connect", "trace") and (o := after(q, "to")) is not None and phrase(o)), None)
            if to is not None: yield "board", {"case": {"main": {"name": phrase(to)}, "rows": rows(named(what)[:7])}}
        if low in ("choose", "decide", "pick") and who is not None and phrase(who) and what is not None and re.search(r"\bor\b", v.sent.text) and len(named(what)) in (2, 3): yield "fork", {"case": {"main": {"name": phrase(who)}, "rows": rows(named(what))}}
        if any(q.dep_ == "aux" and q.lower_ in ("could", "can", "must", "should") for q in v.children) and who is not None and phrase(who):   # or the other
            ways = [q for q in v.children if q.dep_ == "conj"]; both = [doing(v), *(doing(q) for q in ways)]
            if len(both) in (2, 3) and all(both) and any(q.dep_ == "cc" and q.lower_ == "or" for q in v.children): yield "fork", {"case": {"main": {"name": phrase(who)}, "rows": rows(both)}}
    if paid:
        bare = lambda n: re.sub(r"^(?:the|an?|one) ", "", n, flags=re.I).lower(); names = {}; [names.setdefault(bare(n), n) for q in paid for n in q[:2]]
        yield "flow", {"flow": {"stops": [{"name": n} for n in names.values()][:4], "moves": [{"from": names[bare(a)], "to": names[bare(z)], "amount": m, "cue": cue} for a, z, m, cue in paid]}}
    for p in doc:   # beneath the one thing was another
        if p.lower_ in ("beneath", "under", "underneath", "behind", "inside") and p.dep_ == "prep" and clean(p) and p.head.lemma_ in ("be", "lie", "sit", "hide", "stand") and (o := part(p, "pobj")) is not None and (s := part(p.head, "nsubj", "attr")) is not None and phrase(o) and phrase(s): yield "layers", {"case": {"rows": rows([phrase(o), phrase(s)])}}
    if said := re.search(r"\b(?i:newspapers?|papers|headlines?|the press)\b[^.!?]{0,20}?\b(?:said|read|declared|announced|reported)(?: that)? ([^.!?;,]{8,70})", text):
        yield "press", {"case": {"rows": [{"words": " ".join(said[1].split()[:9])}]}}
    kinds = [f["cur"] or f["unit"] for f in whole]
    if whole and not DENIED.search(text) and len(set(kinds)) == 1 and len(whole) <= 5 and max(f["n"] for f in whole) >= 13 and not re.search(r"\b(?:percent|per cent)\b|%", text):
        first = whole[0]; tail = next((t for t in doc if t.idx >= first["end"] and t.pos_ in ("NOUN", "PROPN")), None); name = phrase(tail) if tail is not None and not first["cur"] and tail.idx - first["end"] < 30 else None
        name = name and re.sub(r"^[\d,.]+\s+", "", name); yield "counter", {"numbers": {"rows": [{"amount": f["cue"]} for f in whole], **({"title": name} if name and first["cue"].lower() not in name.lower() else {})}}
    if days := list(DATE.finditer(text)): yield "calendar", {"case": {"rows": [{"name": m[0]} for m in days[:5]]}}


def scene_of(st, i, text, n):
    """The nth way of building this passage, as the director would have written it."""
    made = []
    for shot, told in scenes(st.look.r.nlp(text), st.look.figures):
        key = next(iter(told))
        if shot in [q for q, _ in made]: continue
        if key == "flow": made.append((shot, told)); continue   # the director's own desk checks a payment
        if key == "case": told = {"case": {k: v for k, v in told["case"].items() if v}}
        record, wrong = (number_stage.stage if key == "numbers" else case_stage.stage)(text, shot, told[key])
        if record and not wrong: made.append((shot, told))
    if n >= len(made): return None
    shot, told = made[n]
    return {"n": i, "changes": "what these words tell", "shot": shot, "mood": "tense", "cast": [], "act": [], **told}
