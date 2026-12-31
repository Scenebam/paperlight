"""Sentences that are one picture, kept together and built by code: what was claimed and what was found, a sum and where it went, two groups counted alike, a limit and how far past it, hours or years laid side by side, what was ruled out, who is tied to whom, so many and then so few, one thing knocking on into the next.
The script is cut into scenes before anybody directs it, and a comparison cut in two can no longer be seen as one. Every word shown is the script's own; a passage that cannot be read with certainty is left to the director."""
import re

import case_stage
import flow_stage
from built import DATE, phrase
from flow_stage import moment

SAYS = {"claim", "report", "promise", "say", "declare", "tell", "advertise", "boast", "state", "announce", "list", "record"}
FINDS = {"find", "count", "show", "reveal", "discover", "confirm", "locate", "prove", "deliver", "exist", "receive", "see", "trace"}
EXPECT = {"expect", "estimate", "hope", "plan", "predict", "want"}
LIMIT = re.compile(r"\b(?:built to (?:carry|hold|take)|designed to (?:carry|hold|take)|designed for|made for|licen[cs]ed (?:for|to carry)|(?:safe|legal|speed|official|weight|daily|recommended|normal)?\s?(?:limit|maximum|capacity|threshold)|(?:safe|legal|normal) level|no more than|allowed)\b", re.I)
TIES = {"hire", "pay", "call", "marry", "introduce", "know", "own", "employ", "fund", "advise", "meet", "bribe", "email", "text", "phone", "represent", "back", "finance", "recruit", "appoint", "visit", "contact", "supply", "run", "control", "found", "lead", "sign", "direct"}
FIRM = {"hire", "pay", "own", "employ", "fund", "bribe", "marry", "finance", "supply", "recruit", "appoint", "represent"}
GROWS = re.compile(r"\b(?:grew|grown|growing|doubled|tripled|swelled|ballooned|climbed|rose|risen|soared|became|then|reached|jumped)\b", re.I)
WAITS = re.compile(r"\b(?:later|until|waited|delay\w*|still|finally|at last)\b", re.I)
THEN = re.compile(r",? (?:and )?(?:so|which led to|which caused|which meant|which triggered|which sent|leading to|causing|triggering) |[.;] (?:So|As a result,|That led to|That caused|Because of that,) ")
OUT = re.compile(r"\b(?:ruled out|excluded|eliminated|(?:it|that|this|the cause) (?:was|is) not|(?:it|that|this) (?:wasn['’]t|isn['’]t)|(?<=, )(?:and )?not)\s+", re.I)
LEFT = re.compile(r"\b(?:[Tt]hat (?:only )?left|(?:[Oo]nly one (?:thing|explanation|possibility) was left:?)|[Ww]hat remained was|(?<=[.] )It was(?! not)|[Oo]nly)\s+")
NO = re.compile(r"\b(?:never|nobody|nothing|neither|cannot|may|might|perhaps|possibly|would|could|alleg\w*|accus\w*|suspect(?:ed|s)?|rumou?r\w*|supposed\w*)\b", re.I)
NOUNISH = ("NOUN", "PROPN")
MOST = 46


def few(text, most=6): return 0 < len(text.split()) <= most and len(text) <= 40


def thing(t):
    """What a word stands for, as it is said, and never the thing without its name."""
    p = phrase(t) if t is not None else None; return p if p and few(p) else None


def subject(v): return next((q for q in v.children if q.dep_ in ("nsubj", "nsubjpass")), None)


def head_noun(doc, f):
    """What an amount counts: the wells of "9,000 wells"."""
    t = next((t for t in doc if t.idx >= f["end"] and not t.is_space), None); n = 0
    while t is not None and t.pos_ in ("ADJ", "DET", "ADV") and n < 3 and t.i + 1 < len(doc): t = t.nbor(); n += 1
    return t.lemma_.lower() if t is not None and t.pos_ in NOUNISH else None


def same(doc, a, b):
    """Whether two amounts are of one kind and count one thing."""
    if (a["cur"] or a["unit"]) != (b["cur"] or b["unit"]): return False
    x, y = head_noun(doc, a), head_noun(doc, b); return a["cur"] or a["unit"] or not x or not y or x == y


def event(sent, time=""):
    """What happens in a sentence, in a few of its own words: "the lights went out". The time it happened is told beside it."""
    v = sent.root; s = subject(v)
    if s is None or v.pos_ not in ("VERB", "AUX"): return None
    a = s.left_edge.i; clock = sent.text.find(time) + sent.start_char if time else -1; ends = [v.i + 1] + [q.right_edge.i + 1 for q in v.rights if q.dep_ in ("dobj", "prt", "acomp", "attr", "advmod", "agent", "neg", "prep", "xcomp")]
    if any(q.dep_ == "aux" and q.i < s.i for q in v.children): a = v.i   # "did anyone call the police"
    for z in sorted(set(ends), reverse=True):
        words = sent.doc[a:z].text.strip(" ,;:.")
        if few(words) and z > v.i and not (clock >= 0 and sent.doc[a].idx <= clock < sent.doc[a].idx + len(words)): return words
    return None


def when(sent, before):
    """The time a sentence gives, in its own words, and when that was."""
    t = sent.text
    for q in (r"\b(?:\w+) (?:second|minute|hour|day|week|month|year)s? later\b", r"\b\d{1,2}:\d\d(?:\s?[ap]\.?m\b\.?| in the (?:morning|afternoon|evening)| at night)?", r"\b\d{1,2}\s?(?:[ap]\.?m\b\.?|o['’]clock)", r"\b(?:noon|midnight|midday)\b"):
        if (m := re.search(q, t, re.I)) and (at := moment(m[0], before)): return m[0].strip(), at
    if (m := DATE.search(t)) and re.search(r"\d{4}|^\d|\b\d{1,2}\b", m[0]) and (at := moment(m[0], before)): return m[0], at
    return None


# --- each reader looks at one passage and gives what the engine is told, or nothing

def streams(doc, found):
    if NO.search(doc.text) or len(found) < 3: return None
    kinds = [f["cur"] or f["unit"] for f in found]
    if len(set(kinds)) > 1: return None
    whole = max(found, key=lambda f: f["n"]); parts = [f for f in found if f is not whole]; percent = kinds[0] == "%"
    if percent: parts = found; whole = None
    elif not whole["cur"] and re.search(r"\b(?:only|left|remained|survived)\b", doc.text): return None
    if len(parts) < 2 or sum(f["n"] for f in parts) > (100 if percent else whole["n"]) * 1.02 or whole and whole["at"] > parts[0]["at"]: return None
    rows = []
    for k, f in enumerate(parts):
        stop = parts[k + 1]["at"] if k + 1 < len(parts) else len(doc.text); p = next((t for t in doc if f["end"] <= t.idx < stop and t.dep_ in ("prep", "dative") and t.lower_ in ("on", "to", "for", "into")), None); o = next((q for q in p.children if q.dep_ == "pobj"), None) if p is not None else None; name = thing(o)
        if not name: return None
        rows.append({"name": name, "amount": f["cue"]})
    if percent:
        m = re.search(r"\b[Oo]f ((?:every|each|the|all) (?:[\w$]+ ?){1,3}?)(?=,| that| it| they| the| a| he| she| his| her)", doc.text)
        if not m: return None
        return {"main": {"name": m[1].strip()}, "rows": rows}
    return {"main": {"amount": whole["cue"]}, "rows": rows}


def claim(doc, found):
    if len(found) != 2 or NO.search(doc.text): return None
    a, b = found
    if a["n"] == b["n"] or not same(doc, a, b) or b["unit"] == "%" and False: return None
    says = [v for v in doc if v.lemma_.lower() in SAYS and v.pos_ == "VERB" and v.idx < b["at"]]; finds = [v for v in doc if v.lemma_.lower() in FINDS and v.pos_ == "VERB" and v.idx > a["at"]]
    if not says or not finds or any(q.dep_ == "neg" for v in (says[0], finds[-1]) for q in v.children): return None
    who, by = thing(subject(says[0])), thing(subject(finds[-1])); who = who or says[0].text; by = by or finds[-1].text
    if who.lower() == by.lower(): return None
    return {"main": {"name": who, "amount": a["cue"], "cue": a["cue"]}, "after": {"name": by, "amount": b["cue"], "cue": b["cue"]}}


def trial(doc, found):
    pairs = [m for m in re.finditer(r"\b([\w,]+) (?:out )?of (?:the |its |every )?([\d,]+|\w+)\b", doc.text) if (m[1][0].isdigit() or m[1].lower() in flow_stage.COUNT and m[1].lower() not in ("a", "an")) and (m[2][0].isdigit() or m[2].lower() in flow_stage.COUNT)]; percents = [f for f in found if f["unit"] == "%"]; lot = pairs if len(pairs) == 2 else percents if len(percents) == 2 and len(found) == 2 else None
    if not lot: return None
    rows, used = [], set(); start = lambda q: q.start() if hasattr(q, "start") else q["at"]
    for k, q in enumerate(lot):
        lo, hi = (0 if not k else start(lot[0]) + 3), (start(lot[1]) if not k else len(doc.text)); names = [t for t in doc if lo <= t.idx < hi and (t.dep_ == "pobj" and t.head.lower_ in ("in", "among", "for", "with") or re.search(r"group|patients|volunteers|schools|towns|class|team|side", t.lower_)) and thing(t)]; name = next((thing(t) for t in names if thing(t).lower() not in used and not re.search(r"\d", thing(t)) and t.idx < (start(q) if not k else hi)), None)
        if not name: return None
        used.add(name.lower()); rows.append({"name": name, **({"hit": q[1], "total": q[2]} if hasattr(q, "start") else {"hit": q["cue"]})})
    return {"rows": rows}


def needle(doc, found):
    lot = list(LIMIT.finditer(doc.text)); m = min(lot, key=lambda m: min((abs(f["at"] - m.end()) for f in found), default=0)) if lot else None
    if not m or len(found) != 2 or NO.search(doc.text) or not same(doc, *found): return None
    lim = min(found, key=lambda f: abs(f["at"] - m.end()) + (40 if f["at"] < m.start() else 0)); got = next(f for f in found if f is not lim); part = next((s for s in doc.sents if s.start_char <= got["at"] < s.end_char), None)
    if got["n"] <= lim["n"]: return None   # a thing within its limit is no event
    t = re.match(r"(?:By|In|On|At|One|That|This) (?:the )?((?:\w+ ?){1,3}?)(?=,| (?:it|the|they|there|he|she|a)\b)", part.text) if part else None; lead = t and (t[0] if t[0].split()[0] in ("That", "This", "One") else t[1]); v = next((t for t in reversed(list(doc)) if t.idx < got["at"] and t.pos_ == "VERB"), None); who = thing(subject(v)) if v is not None and subject(v) is not None else None; name = lead or who or (v.text if v is not None else None); noun = next((t for t in doc if t.idx < m.end() <= t.idx + len(t) and t.pos_ in NOUNISH), None); label = noun is not None and thing(noun) or m[0].strip(); label = label if not re.search(r"\d", label) else m[0].strip()
    if not name or m[0].lower() == "allowed" and not re.search(r"\bonly|up to|limit", doc.text): return None
    return {"main": {"name": label, "amount": lim["cue"]}, "rows": [{"name": name.strip(), "amount": got["cue"]}]}


def tape(doc, found):
    rows, before = [], None
    if any(f["cur"] for f in found) or re.search(r"\b(?:before that|earlier|previously|(?:hours|days|weeks|months|years) before)\b", doc.text, re.I): return None   # told out of its order
    for s in doc.sents:
        at = when(s, before)
        if not at: continue
        words, now = at
        if before and (now[0] != before[0] or now[1] <= before[1]): return None
        what = event(s, words)
        if not what: return None
        if words.lower() in what.lower(): what = None
        rows.append({"name": words, **({"what": what} if what else {})}); before = now
    if len(rows) > 6 or len(rows) < 2 or len(rows) < 3 and not (WAITS.search(doc.text) and all(q.get("what") for q in rows)) or sum("what" in q for q in rows) < len(rows) - 1: return None
    return {"rows": rows}


def ruled(doc, found):
    rows, last = [], 0
    for m in OUT.finditer(doc.text):
        t = next((c.root for c in doc.noun_chunks if 0 <= c.start_char - m.end() < 2), None); name = thing(t) if t is not None else None
        if name and name.lower() not in [q["name"].lower() for q in rows]: rows.append({"name": name}); last = m.end()
    if len(rows) < 2: return None
    m = LEFT.search(doc.text, last); t = next((c.root for c in doc.noun_chunks if m and 0 <= c.start_char - m.end() < 2), None); name = thing(t) if t is not None else None
    return {"rows": rows, **({"after": {"name": name}} if name else {})}


def sift(doc, found):
    if len(found) < 3 or len(found) > 5 or any(f["cur"] or f["unit"] for f in found) or any(a["n"] <= b["n"] for a, b in zip(found, found[1:])) or not re.search(r"\b(?:only|of (?:them|those|these)|out of|just|left|remained|survived|of the|passed|made it)\b", doc.text, re.I): return None
    rows = []
    for k, f in enumerate(found):
        stop = found[k + 1]["at"] if k + 1 < len(found) else len(doc.text); tail = re.split(r"[,.;:]| and | but | of (?:them|those|these)\b", doc.text[f["end"]:stop])[0].strip(); words = tail.split()
        if not words: return None
        name = " ".join(words[:5]); rows.append({"name": name, "amount": f["cue"]})
        if len(words) > 5 or not few(name): return None
    return {"rows": rows}


def bare(n): return re.sub(r"^(?:the|an?|one|his|her|its|their) ", "", n, flags=re.I).lower()


def web(doc, found):
    if NO.search(doc.text): return None
    names, rows = {}, []
    def one(t, sure=False): n = thing(t); return names.setdefault(bare(n), n) if n and (sure or t.pos_ == "PROPN" or re.search("|".join(flow_stage.MODELS.values()), n, re.I) or t.ent_type_ in ("PERSON", "ORG") or re.search(r"(?:ant|er|or|ist|man|woman)$", t.lemma_)) else None
    for v in doc:
        if v.pos_ not in ("VERB", "AUX") or any(q.dep_ == "neg" for q in v.children): continue
        s = subject(v); s = s if s is not None else subject(v.head) if v.dep_ == "conj" else None
        if s is None: continue
        if v.lemma_ in TIES: o = next((q for q in v.children if q.dep_ in ("dobj", "attr")), None); passive = s.dep_ == "nsubjpass"; by = next((q for p in v.children if p.dep_ == "agent" for q in p.children if q.dep_ == "pobj"), None); a, z = (s, o) if not passive else (by, s); cue = v.text
        elif v.lemma_ == "be": at = next((q for q in v.children if q.dep_ == "attr"), None); own = next((q for q in at.children if q.dep_ == "poss" and q.pos_ in NOUNISH), None) if at is not None else None; a, z, cue = s, own, at.text if at is not None else ""
        elif v.lemma_ == "work": a = s; z = next((q for p in v.children if p.dep_ == "prep" and p.lower_ in ("for", "with") for q in p.children if q.dep_ == "pobj"), None); cue = v.text
        else: continue
        if a is None or z is None: continue
        sure = v.lemma_ in FIRM; whose = next((q for q in z.children if q.dep_ == "poss" and q.pos_ in NOUNISH), None); a, z = one(a, sure), one(z, sure)
        if a and z and a != z: rows.append({"from": a, "to": z, "cue": cue})
        if z and whose is not None and (own := one(whose, sure)) and own != z and v.lemma_ != "be": rows.append({"from": z, "to": own, "cue": cue})   # whose cousin it is ties them too
    if len(rows) < 3 and not (len(rows) == 2 and {rows[0]["from"], rows[0]["to"]} & {rows[1]["from"], rows[1]["to"]} and len(doc.text.split()) < 24): return None
    joined = {rows[0]["from"], rows[0]["to"]}
    for q in rows[1:]:
        if not joined & {q["from"], q["to"]}: return None
        joined |= {q["from"], q["to"]}
    lot = [n for q in rows for n in (q["from"], q["to"])]; hub = max(joined, key=lot.count); back = rows[0]["from"] if rows[-1]["to"] == rows[0]["from"] and len(rows) > 2 else hub if lot.count(hub) > 2 else None
    return {"rows": rows[:8], **({"main": {"name": back}, "cue": rows[-1]["cue"]} if back else {})}


def snowball(doc, found):
    if len(found) < 3 or len(found) > 5 or len({f["cur"] or f["unit"] for f in found}) > 1 or found[0]["unit"] == "%" or any(a["n"] >= b["n"] for a, b in zip(found, found[1:])) or not GROWS.search(doc.text) or NO.search(doc.text) or not all(same(doc, a, b) for a, b in zip(found, found[1:])): return None
    rows, lo = [], 0
    for k, f in enumerate(found):
        hi = found[k + 1]["at"] if k + 1 < len(found) else len(doc.text); lead = doc.text[lo:f["at"]]; day = next((m[0] for m in DATE.finditer(lead)), None) or next((m[0] for m in re.finditer(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b", lead)), None); lo = f["end"]; rows.append({"amount": f["cue"], **({"name": day} if day else {})})
    s = next((thing(subject(v)) for v in doc if v.pos_ in ("VERB", "AUX") and subject(v) is not None and thing(subject(v))), None)
    if s: rows[0]["name"] = s
    return {"rows": rows}


def reaction(doc, found):
    if NO.search(doc.text): return None
    parts = [p.strip(" ,.;") for p in THEN.split(doc.text)]
    parts = [re.sub(r"^(?:Then|And|When|First),? ", "", p) for p in parts]
    return {"rows": [{"name": p} for p in parts]} if 3 <= len(parts) <= 5 and all(few(p) for p in parts) else None


READERS = {"ruled": (ruled, 3), "streams": (streams, 2), "claim": (claim, 2), "trial": (trial, 2), "needle": (needle, 2), "sift": (sift, 3), "web": (web, 3), "snowball": (snowball, 3), "reaction": (reaction, 3), "tape": (tape, 5)}
DEAD = re.compile(r"\b(?:die[sd]?|dead|deaths?|kill\w*|murder\w*|drown\w*|bod(?:y|ies)|victims?|suicide)\b", re.I)


def together(lines, nlp, figures):
    """The script as passages: (words, None) for what is still to be cut and directed, (words, (shot, case)) for what is one picture and already built."""
    out, i, seen = [], 0, {}
    while i < len(lines):
        best = None
        for shot, (read, most) in READERS.items():
            if seen.get(shot, 0) >= (2 if shot in case_stage.OFTEN else 1): continue
            for n in range(min(most, len(lines) - i), 0, -1):
                text = " ".join(lines[i:i + n]); long = len(text.split())
                if long > (MOST if shot != "tape" else 58) or long < 6 or DEAD.search(text) and shot not in case_stage.PLAIN: continue
                if shot in flow_stage.SUMS and not figures(lines[i]): break   # it begins with the first amount
                doc = nlp(text); found = figures(text); case = read(doc, found)
                if not case: continue
                if n > 1 and (read(nlp(" ".join(lines[i + 1:i + n])), figures(" ".join(lines[i + 1:i + n]))) == case or read(nlp(" ".join(lines[i:i + n - 1])), figures(" ".join(lines[i:i + n - 1]))) == case): continue   # a sentence that adds nothing to it is not part of it
                if case_stage.stage(text, shot, case)[1]: continue
                best = (n, shot, case, text); break
            if best: break
        if best: n, shot, case, text = best; out.append((text, (shot, case))); seen[shot] = seen.get(shot, 0) + 1; i += n
        else: out.append((lines[i], None)); i += 1
    return out


PRONOUNS = {"he", "him", "she", "her", "they", "them", "it"}


def meant(doc):
    """Who the next sentence means by "him": whoever this one ends by naming ("the consultant was the founder's brother"), or the only one in it. Nobody, where it could be two."""
    last = [q for v in doc if v.lemma_ == "be" for q in v.children if q.dep_ == "attr" and q.pos_ in NOUNISH and thing(q)]
    if last and last[-1].i >= doc[-1].i - 3: return thing(last[-1])
    lot = {thing(c.root).lower(): thing(c.root) for c in doc.noun_chunks if thing(c.root) and c.root.pos_ in NOUNISH}; return [*lot.values()][0] if len(lot) == 1 else None


def put(whole, built, texts):
    """The direction, with every built scene in its place. The director's own way of telling it stands where it is the same picture and nothing is wrong with it."""
    given = {s.get("n"): s for s in whole.get("scenes") or [] if isinstance(s, dict)}
    for i, (shot, case) in built.items():
        s = given.get(i) or {"n": i, "changes": "what these words tell", "mood": "tense"}
        if s.get("shot") == shot and not case_stage.stage(texts[i - 1], shot, s.get("case"))[1]: continue
        given[i] = {**{k: v for k, v in s.items() if k in ("n", "changes", "mood", "ground", "setting")}, "shot": shot, "cast": [], "act": [], "case": case}
    return {**whole, "scenes": [given[k] for k in sorted(k for k in given if isinstance(k, int))]}
