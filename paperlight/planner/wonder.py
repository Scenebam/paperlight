"""What the viewer is left wondering. Reads the finished scenes for things the script only settles later, asks about each one early, and pays it off in the script's own words."""
import copy
import re

DOER = re.compile(r"\b(hackers|thieves|robbers|burglars|attackers|smugglers|forgers|gunmen|kidnappers|arsonists|killers|hacker|thief|robber|burglar|attacker|smuggler|forger|gunman|kidnapper|arsonist|killer|gang|culprits?)\b", re.I)
NAMED = re.compile(r"\bbehind (?:the|it|this)\b|\bturned out to be\b|\bidentified as\b|\bconfessed\b|\bunmasked\b|\bmastermind", re.I)
SHAM = {"fake", "faked", "false", "forged", "phony", "fictitious", "counterfeit", "bogus", "sham", "fabricated"}
SHUT = re.compile(r"\b(?:behind|inside|in|into) (?:an? |the |his |her |their )?((?:locked|sealed|closed|hidden|secret|unmarked) \w+)", re.I)
ENDS = {"collapse", "vanish", "sink", "explode", "bankrupt", "close", "burn", "crash", "fold", "disappear", "resign"}
FILED = re.compile(r"\bfil(?:ed|es) for (?:chapter \d+ )?bankruptcy\b|\bwent (?:bankrupt|broke)\b", re.I)
TAKE = {"steal", "loot", "smuggle", "embezzle", "snatch", "lose", "hide", "bury"}; BACK = {"seize", "recover", "find", "retrieve", "trace", "discover", "return", "unearth"}
TAMPER = {"salt", "fake", "alter", "doctor", "forge", "rig", "swap", "poison", "tamper", "switch", "falsify", "fabricate", "plant"}
LIMIT = 6; OPEN = 2
WORTH = {"who": 6, "sham": 5, "none": 5, "lost": 5, "secret": 4, "why": 4, "hide": 4, "shut": 3, "open": 6, "size": 2, "fate": 1}


def short(text): return len(text.split()) <= LIMIT


def said(tokens):
    """A run of the script's own words, without what hangs loose at either end."""
    t = list(tokens)
    while t and (t[0].is_punct or t[0].lower_ in ("the", "and", "but")): t.pop(0)
    while t and (t[-1].is_punct or t[-1].pos_ in ("ADP", "CCONJ", "DET")): t.pop()
    return "".join(x.text_with_ws for x in t).strip()


def clue(doc, before=None):
    """The last word that carries meaning and is said once, to hang a cue on."""
    text = doc.text.lower()
    for t in reversed(doc[:before] if before else doc):
        if t.pos_ in ("NOUN", "VERB", "PROPN", "ADJ", "NUM", "ADV") and t.is_alpha and len(t) > 2 and len(re.findall(rf"\b{re.escape(t.lower_)}\b", text)) == 1 and text.find(t.lower_) == t.idx: return t.text


def upper(s): return s[:1].upper() + s[1:]


def riddles(docs):
    """Everything the script settles: what could be asked, where it is settled, and the words that settle it."""
    out = []; add = lambda kind, at, ask, answer, cue, about="", since=0: out.append({"kind": kind, "at": at, "text": ask, "answer": upper(answer), "cue": cue, "about": about, "since": since}) if answer and short(ask) and short(answer) else None
    first = lambda word, till: next((i for i, d in enumerate(docs[:till]) if any(t.lemma_.lower() == word for t in d)), None)
    for j, d in enumerate(docs):
        doer = next((m for q in docs[:j] for m in [DOER.search(q.text)] if m), None); people = [e for e in d.ents if e.label_ == "PERSON"]
        if doer and people and NAMED.search(d.text):
            run = re.search(rf"(?:(?:[A-Z][\w'-]+ )+[A-Z][\w'-]+(?:,? and |, ))?{re.escape(people[0].text)}", d.text); names = [*(x.split()[-1] for x in re.split(r",? and |, ", run[0])), *(e.text.split()[-1] for e in people)][:2]; word = doer[1].lower()
            add("who", j, f"Who {'were' if word.endswith('s') or word == 'thieves' or word.endswith('men') else 'was'} the {word}?", " and ".join(dict.fromkeys(names)), names[0], word)
        for t in d:
            kids = {c.dep_: c for c in t.children}; low = t.lemma_.lower()
            if t.lower_ in SHAM and t.head.pos_ == "NOUN" and t.dep_ == "amod":
                n = t.head; full = " ".join([*(c.text for c in n.lefts if c.dep_ == "compound")][-1:] + [n.text]); add("sham", j, f"{'Are' if n.tag_ == 'NNS' else 'Is'} the {full} real?", next((x for x in (said(d[t.i:n.i + 1]), f"{t.text} {n.text}") if short(x)), ""), t.text, n.lemma_)
            if t.lower_ in ("no", "insignificant", "zero") and t.head.tag_ == "NN" and t.head.pos_ == "NOUN" and (i := first(t.head.lemma_.lower(), j - 1)) is not None:
                n = t.head; start = t.i - 1 if t.i and d[t.i - 1].lower_ in ("almost", "virtually", "practically") else t.i
                add("none", j, f"How much {n.text} is there?", said(d[start:n.i + 1]), n.text if len(re.findall(rf"\b{n.text}\b", d.text)) == 1 else t.text, n.lemma_, i)
            if t.lower_ == "never" and t.head.pos_ == "VERB" and (o := next((c for c in t.head.children if c.dep_ == "dobj" and any(q.lower_ in ("single", "one") for q in c.children)), None)) is not None:
                s = next((c for c in t.head.children if c.dep_ == "nsubj"), None)
                if s is not None and s.pos_ in ("PROPN", "NOUN"): add("none", j, f"How many {o.lemma_}s did {s.text} {t.head.lemma_}?", said(d[t.i:o.i + 1]), o.text, o.lemma_)
            if t.pos_ == "VERB" and t.tag_ == "VBN" and "nsubjpass" in kids and {"had", "been"} <= {c.lower_ for c in t.children}:
                s = kids["nsubjpass"]; tail = next((c for c in t.children if c.dep_ == "prep"), None)
                if s.pos_ == "NOUN": add("secret", j, f"Can the {s.text} be trusted?" if low in TAMPER else f"What happened to the {s.text}?", next((x for x in (said(d[t.i:max(q.i for q in tail.subtree) + 1]) if tail is not None else "", t.text) if x and short(x)), ""), t.text, s.lemma_)
            if low in BACK and t.pos_ == "VERB" and "dobj" in kids:
                o = kids["dobj"]; own = {q.lemma_.lower() for q in o.subtree if q.pos_ in ("NOUN", "PROPN")}
                for i, q in enumerate(docs[:j]):
                    v = next((c for x in q if x.lemma_.lower() in TAKE and x.pos_ == "VERB" for c in x.children if c.dep_ == "dobj" and c.pos_ in ("NOUN", "PROPN") and c.lemma_.lower() in own), None)
                    if v is not None: add("lost", j, f"Where did the {v.text} go?", next((x for x in (said(d[t.i:max(q.i for q in o.subtree) + 1]), said(d[t.i:o.i + 1])) if short(x)), ""), t.text, v.lemma_, i); break
            if low in ("hide", "conceal", "disguise") and "dobj" in kids and any(c.lower_ == "to" for c in t.children):
                o = kids["dobj"]
                for k in range(j + 1, min(j + 4, len(docs))):
                    v = next((x for x in docs[k] if x.pos_ == "VERB" and any(c.lower_ == "as" for c in x.children)), None)
                    if v is not None: a = next(c for c in v.children if c.lower_ == "as"); add("hide", k, f"How do they hide the {o.text}?", f"{v.text} {said(q for q in a.subtree if q.lower_ != 'instead')}", v.text, o.lemma_, j); break
            if t.lower_ == "because" and t.head.pos_ in ("VERB", "AUX") or t.lower_ == "due" and t.i + 1 < len(d) and d[t.i + 1].lower_ == "to":
                v = t.head.head if t.lower_ == "because" else t.head; s = next((c for c in v.children if c.dep_ in ("nsubj", "nsubjpass")), None) if v.pos_ == "VERB" else None; end = next((q.i for q in d[t.i:] if q.is_punct), len(d))
                if s is not None and s.pos_ in ("NOUN", "PROPN"): add("why", j, f"Why did the {s.text} {v.lemma_}?" if s.pos_ == "NOUN" else f"Why did {s.text} {v.lemma_}?", said(d[t.i + (1 if t.lower_ == "because" else 2):end]), clue(d[:end].as_doc()) or t.text, s.lemma_)
            if low in ("find", "identify", "solve", "explain", "catch", "know", "establish") and t.tag_ == "VBN" and "nsubjpass" in kids and kids["nsubjpass"].pos_ == "NOUN" and re.search(r"\bnever\b|\bno\b.*\bever\b", d.text, re.I):
                s = kids["nsubjpass"]; person = bool(DOER.fullmatch(s.text)); add("open", j, f"{'Who' if person else 'What'} {'were' if s.tag_ == 'NNS' else 'was'} the {s.text}?", f"Never {t.text}", t.text, s.lemma_)
            if j >= len(docs) - 2 and low in ENDS and t.pos_ == "VERB" and "nsubj" in kids and kids["nsubj"].pos_ in ("NOUN", "PROPN"):
                s = kids["nsubj"]; add("fate", j, f"What becomes of {'' if s.pos_ == 'PROPN' else 'the '}{s.text}?", next((x for x in (said(d[t.i:t.i + 2]), t.text) if x), ""), t.text, s.lemma_)
        if (m := SHUT.search(d.text)) and j + 1 < len(docs):
            nxt = docs[j + 1]; o = next((t for t in nxt if t.dep_ == "dobj"), None)
            if o is not None: add("shut", j + 1, f"What is behind the {m[1]}?", next((x for x in (said(q for q in o.subtree if q.i <= o.i and q.lower_ != "completely"), o.text) if short(x)), ""), o.text, m[1].split()[-1], j)
        if j >= len(docs) - 2 and (m := FILED.search(d.text)):
            s = re.search(r"((?:[A-Z][\w'&-]*\s)*[A-Z][\w'&-]*)\s(?:had |has |then |finally )?$", d.text[:m.start()])
            if s: add("fate", j, f"What becomes of {s[1]}?", m[0], m[0].split()[-1], s[1])
        if j >= len(docs) - 2 and (m := re.search(r"((?:[Tt]he )?[A-Z][\w'-]+) (sank|collapsed|vanished|exploded|disappeared|crashed)\b", d.text)): add("fate", j, f"What becomes of {m[1].replace('The ', 'the ')}?", m[2], m[2], m[1].split()[-1])
        if (m := re.search(r"((?:US|C|A|HK)?[$£€][\d.,]+ (?:million|billion|trillion))(?: \w+)? (fraud|hole|theft|heist|scam|empire|loss|debt)\b", d.text)): add("size", j, f"How big is the {m[2]}?", m[0], m[2], m[2])
    return out


def ask(docs, full=()):
    """Which of them the film asks, and when. One is open from the first scene, the next is asked before the last is settled, and never more than two stand at once. `full` scenes hold three things: one may settle a question, with no other standing."""
    best = {}
    for r in riddles(docs):
        k = (r["kind"], r["about"]); best.setdefault(k, r)
    pool = [r for r in best.values() if r["at"] >= 2]
    fits = lambda i, r, rest: not any(k < r["at"] or any(q["ask"] <= k <= q["at"] for q in rest) for k in full if i <= k <= r["at"]) and not any(i <= q["at"] <= r["at"] for q in rest if q["at"] in full)
    late = lambda r: len(docs[r["at"]].text[:docs[r["at"]].text.find(r["cue"])].split()) >= 5   # time to read what was asked at the end of the scene before
    known = lambda r: r["kind"] == "open" or r["kind"] in ("who", "lost") and r["since"] == 0 or r["kind"] == "none" and r["text"].startswith("How much") or all(w.lower() in docs[0].text.lower() for w in re.findall(r"\b[A-Z][\w'&-]+", r["text"][1:]) or [r["about"]])   # nobody can wonder about what they have not been shown
    opens = [r for r in pool if known(r) and fits(0, r, [])]
    lead = max(opens, key=lambda r: (WORTH[r["kind"]], -abs(r["at"] / len(docs) - .55)), default=None); out = [{**lead, "ask": 0}] if lead else []
    load = lambda i, more=(): sum(q["ask"] <= i <= q["at"] for q in [*out, *more])
    for r in sorted((r for r in pool if r is not lead), key=lambda r: (-WORTH[r["kind"]], r["at"])):
        if len(out) > len(docs) // 3 or any(q["about"] == r["about"] or q["at"] == r["at"] for q in out): continue
        gap = 1 if r["kind"] == "shut" else 2; named = next((i for i, d in enumerate(docs) if r["about"].lower() in d.text.lower()), r["at"])
        spots = [i for i in range(max(1, r["since"]), r["at"] - gap + 1) if (r["at"] - i > 1 or late(r)) and fits(i, r, out) and all(load(k) < OPEN for k in range(i, r["at"] + 1)) and not any(q["ask"] == i or q["at"] == i for q in out)]
        if not spots: continue
        idle = lambda i: sum(not load(k, [{"ask": i, "at": r["at"]}]) for k in range(len(docs)))
        crossed = lambda i: any(q["ask"] < i < q["at"] < r["at"] for q in out)   # asked while another still stands
        out.append({**r, "ask": min(spots, key=lambda i: (named < r["at"] and i < named, not crossed(i), idle(i), abs(i - min(named, r["at"] - gap)), i))})
    return sorted(out, key=lambda r: r["ask"])


def lighten(beats, i):
    """Two things at most beside a standing question: what does nothing and is not seen again leaves."""
    b = beats[i]; used = {a.get("same_as") for q in beats for a in q["assets"]}; busy = {x.get(k) for x in b.get("act", []) for k in ("from", "to")}
    while len(b["assets"]) > 2:
        loose = next((a for a in reversed(b["assets"]) if a["id"] not in busy and f"{b['id']}/{a['id']}" not in used and a.get("role") != "hero" and not a.get("document")), None)
        if loose is None: return False
        b["assets"].remove(loose)
    return True


def wonder(beats, nlp):
    """Puts the questions on the scenes. Returns what a viewer is asked and when it is settled."""
    docs = [nlp(b["narration"]) for b in beats]; full = {i for i in range(len(beats)) if not lighten(copy.deepcopy(beats), i)}; asked = ask(docs, full)
    for n, r in enumerate(asked, 1):
        r["id"] = f"q{n}"; hang = clue(docs[r["ask"]]); beats[r["ask"]]["question"] = {"id": r["id"], "text": r["text"], "cue": hang}; beats[r["at"]]["answer"] = {"to": r["id"], "text": r["answer"], "cue": r["cue"]}; beats[r["at"]].pop("headline", None)   # they would share the same strip
        for i in range(r["ask"], r["at"]): lighten(beats, i)
        for a in beats[r["at"]]["assets"]:   # what the answer is about stays under cover until the word that settles it
            words = nlp(a["cue"]); root = a.get("same_as")
            if r["about"] not in [t.lemma_ for t in words] or root or any(x["from"] == a["id"] and x["verb"] in ("cross_out", "break", "drain") for x in beats[r["at"]].get("act", [])): continue
            if beats[r["at"]]["narration"].find(a["cue"]) < beats[r["at"]]["narration"].find(r["cue"]): a["cover"] = {"with": "paper", "label": "?", "off_cue": r["cue"]}
        beats[r["at"]]["hold"] = {"cue": r["cue"], "seconds": round(.4 + .1 * min(WORTH[r["kind"]], 5), 1)}   # the bigger the answer, the longer the breath before it
    return [{"question": r["text"], "asked": beats[r["ask"]]["id"], "answer": r["answer"], "settled": beats[r["at"]]["id"]} for r in asked]


def root(b, a): return a.get("same_as") or f"{b['id']}/{a['id']}"


def whole(beats, name): return next((a for b in beats for a in b["assets"] if f"{b['id']}/{a['id']}" == name), {})


def pieces(beats):
    """A photograph seen again and again while a question stands comes together a piece at a time, and is only whole the last time before the answer."""
    spans = [(i, next((k for k, q in enumerate(beats) if q.get("answer", {}).get("to") == b["question"]["id"]), i)) for i, b in enumerate(beats) if "question" in b]
    for lo, hi in sorted(spans, key=lambda s: s[0] - s[1]):
        seen = {}
        for i, b in enumerate(beats):
            for a in b["assets"]: seen.setdefault(root(b, a), []).append((i, a))
        for name, at in seen.items():
            full = whole(beats, name); inside = [(i, a) for i, a in at if i <= hi]
            if full.get("kind") != "print" or at[0][0] < lo or not 3 <= len(inside) <= 6 or any("cover" in a for _, a in at) or any(x["from"] == a["id"] or x.get("to") == a["id"] and x["verb"] == "take" for i, a in inside for x in beats[i].get("act", [])): continue
            for n, (_, a) in enumerate(inside, 1): a["pieces"] = {"of": len(inside), "show": n, "cue": a["cue"]}
            return {"picture": full["subject"], "scenes": [beats[i]["id"] for i, _ in inside]}


def fallen(beats):
    """What was piled up on somebody's word topples when the word turns out empty."""
    piled = set()
    for b in beats:
        for x in b.get("act", []):
            a = next((a for a in b["assets"] if a["id"] == x["from"]), None)
            if a is None: continue
            if x["verb"] == "pile": piled.add(root(b, a))
            elif x["verb"] == "cross_out" and root(b, a) in piled and "answer" in b:
                words = [m for m in re.finditer(r"[A-Za-z]{4,}", b["narration"]) if b["narration"].find(m[0]) == m.start()]; ahead = [m for m in words if 4 <= len(b["narration"][m.start():].split()) and m.start() <= b["narration"].find(x["cue"])]
                if ahead and "poses" not in a: x["verb"] = "topple"; x["cue"] = ahead[-1][0]; a["cue"] = next((m[0] for m in words if m.start() < ahead[-1].start()), ahead[-1][0])


def loop(beats, nlp):
    """The film ends on what it opened with. Where the last scene can be laid out as the first was, it is, so the change is what is seen."""
    first, last = beats[0], beats[-1]; old = [(first, a) for a in first["assets"]]
    if len(beats) < 4 or last["shot"] not in ("hero", "collage") or first["shot"] not in ("hero", "collage", "reveal"): return None
    back = next((root(first, a) for _, a in old if root(first, a) in {root(last, q) for q in last["assets"]}), None)
    if back is None and len(last["assets"]) < min(3, max(2, len(old))) and old:
        thing = next((a for _, a in old if a.get("kind") == "print"), None) or next((a for _, a in old if not a.get("poses") and not a.get("person")), None); cue = clue(nlp(last["narration"]))
        if thing and cue and cue not in {a["cue"] for a in last["assets"]}: back = root(first, thing); last["assets"].append({"id": "opening", "cue": cue, "role": "support", "same_as": back}); last["shot"] = "collage" if len(last["assets"]) > 1 else last["shot"]
    if back and last["shot"] == first["shot"] and len(last["assets"]) == len(old): last["echo"] = first["id"]
    return back and {"object": whole(beats, back).get("subject", back), "echo": "echo" in last}
