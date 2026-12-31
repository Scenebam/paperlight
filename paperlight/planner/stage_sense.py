"""How a scene moves, what it lies on, its colours and how it is entered, worked out from the words. A scene whose words ask for nothing gets nothing."""
import functools
import json
import re

# what the words say happens -> what the paper does; the second value is whether it needs two things on the table
VERBS = {
    "pass": ("pass hand give deliver", True), "send": ("send ship mail post transmit pay wire transfer supply", True), "take": ("take steal snatch seize grab rob collect confiscate", True),
    "join": ("join meet merge connect marry partner attach", True), "part": ("separate split divorce detach", True), "block": ("block stop prevent refuse reject silence ignore jam", True),
    "wrap": ("wrap cover seal conceal", True), "chase": ("chase pursue hunt follow track", True), "circle": ("orbit circle surround", True),
    "fly": ("fly soar", False), "drive": ("drive ride race", False), "walk": ("walk run jog march flee escape", False), "fall": ("fall drop plunge tumble crash", False), "sink": ("sink drown founder", False),
    "rise": ("rise climb soar ascend lift raise", False), "shake": ("shake tremble rattle vibrate ring hit strike", False), "rock": ("rock roll sway wobble buffet dance float", False), "tip": ("tilt lean tip topple capsize list heel", False), "spin": ("spin rotate whirl", False), "open": ("open unlock unseal", False),
    "break": ("break crack shatter collapse burst split rupture", False), "drain": ("drain leak empty dwindle", False), "pile": ("pile accumulate stack heap", False), "cross_out": ("cancel ban void forbid abolish scrap", False)}
DOES = {w: (v, two) for v, (ws, two) in reversed(VERBS.items()) for w in ws.split()}
# what kind of action a verb is, by the nearest of these it is a way of doing: to swap is to exchange, to scatter is to separate
KINDS = {"exchange.v.01": ("pass", True), "give.v.03": ("pass", True), "transport.v.02": ("send", True), "transport.v.04": ("send", True), "take.v.08": ("take", True), "seize.v.01": ("take", True), "get_rid_of.v.01": ("part", True), "let_go_of.v.01": ("part", True), "separate.v.02": ("part", True), "separate.v.07": ("part", True),
         "attach.v.01": ("join", True), "enclose.v.03": ("wrap", True), "rush.v.02": ("chase", True), "travel.v.01": ("walk", False), "move.v.04": ("walk", False), "steal.v.02": ("walk", False), "hit.v.03": ("shake", False), "change_integrity.v.01": ("break", False), "increase.v.02": ("rise", False), "defeat.v.01": ("block", True)}
VAGUE = set("go come move turn get have be do make put set start begin stand land lead stay cross round trip reach settle happen find".split())


@functools.lru_cache(maxsize=None)
def deed(verb):
    """What a verb does on the table and whether it takes two things, or None. A verb nobody listed is known by the kind of action it is."""
    if verb in DOES or verb in VAGUE: return DOES.get(verb)
    from nltk.corpus import wordnet
    at = wordnet.synsets(verb, "v")[:1]
    while at:
        if at[0].name() in KINDS: return KINDS[at[0].name()]
        at = at[0].hypernyms()[:1]


def goes(t):
    """How the thing a word names gets about: a crowd walks, a lorry drives, and a price does neither."""
    from nltk.corpus import wordnet
    if t.pos_ == "PRON" or t.ent_type_ == "PERSON": return "walk"
    sort = wordnet.synsets(t.lemma_.lower(), "n")[:1]; up = {h.name() for p in sort[0].hypernym_paths() for h in p} if sort else set()
    return "drive" if "vehicle.n.01" in up else "walk" if up & {"person.n.01", "animal.n.01", "social_group.n.01", "animal_group.n.01"} else None


GROUND = [("sea-chart", "lifeboat iceberg atlantic pacific crew ship liner voyage sail harbour harbor port ocean sailor captain fleet"), ("case-file", "police bribe official fraud secret detective suspect arrest prison murder thief robbery theft heist evidence stolen crime"),
          ("ledger", "account bank payment invoice loan debt profit investor transfer bribe audit"), ("blueprint", "engineer engine bridge machine software design aircraft fuselage spacecraft reactor"),
          ("field-notes", "scientist laboratory experiment species patient disease doctor sample"), ("newsprint", "newspaper reporter headline journalist press")]
SCENERY = [("sky", "aircraft airliner plane flight pilot jet balloon"), ("sea", "ocean sea ship iceberg wave"), ("forest", "forest jungle wood"), ("hills", "mountain hill valley"), ("night", "midnight night star"), ("city", "street city downtown")]
COLORS = {"sea-chart": ["teal", "cream", "navy"], "case-file": ["kraft", "cream", "charcoal"], "ledger": ["cream", "sage", "bone"], "blueprint": ["navy", "bone", "cream"], "field-notes": ["cream", "sage", "kraft"],
          "newsprint": ["newsprint", "charcoal", "cream"], "sky": ["teal", "bone", "cream"], "sea": ["navy", "teal", "bone"], "night": ["navy", "charcoal", "bone"], "forest": ["sage", "kraft", "cream"], "hills": ["sage", "mustard", "cream"], "city": ["kraft", "charcoal", "cream"]}
LATER = re.compile(r"^(?:(?:\w+ )?(?:years?|months?|weeks?|days?|hours?|minutes?|decades?) later|later|in (?:1[5-9]|20)\d\d|by (?:1[5-9]|20)\d\d|the next|eventually|on \d)", re.I)


TABLES = [("case-file", re.compile(r"\b(?:police|arrest\w*|charged|indict\w*|warrant|jury|court|convict\w*|sentenced|prison|jail\w*|prosecutors?|detectives?|FBI|fraud|heist)\b", re.I)),
          ("newsprint", re.compile(r"\b(?:published|reported that|reporter|journalists?|newspapers?|headlines?|magazine)\b", re.I)), ("blueprint", re.compile(r"\b(?:machines?|engineers?|database|software|blockchain|prototype|device|computers?|code)\b", re.I)),
          ("ledger", re.compile(r"\b(?:accounts?|valued|valuation|worth|invest\w*|bankrupt\w*|deposits?|profits?|debts?|owe[sd]?|loans?|shares|invoices?|dollars|tokens?|coins?)\b", re.I))]
# what a stand-in does when the words say the thing it stands for happened
NATURE = [("house of cards", "break", r"bankrupt\w*|collapsed?"), ("bank cards", "drain", r"not there|empty|emptied|gone|missing|hole|dropped|fell"), ("wallet full", "drain", r"lost|spent|gone|vanished|empty"),
          ("document folder", "open", r"published|read|revealed|reported|leaked"), ("steel safe", "open", r"left|drained|emptied|stolen|empty"), ("gavel", "fall", r"convicted|found|sentenced|ruled"), ("heap of coins", "pile", r"poured|paid in|grew|raised|collected"),
          ("white van", "drive", r"drove|delivered|delivering|drivers"), ("blue truck", "drive", r"drove|hauled|carried"), ("dice", "spin", r"bet|gambled|risked|doubled"), ("alarm clock", "shake", r"woke|woke up|midnight came|rang"),
          ("pair of handcuffs", "fall", r"arrested|detained"), ("envelope", "fly", r"sent|posted|mailed|wrote to"), ("smartphone", "shake", r"text message|messages?|posted|called|rang"), ("coil of rope", "shake", r"tied"),
          ("soap bubble", "break", r"burst|popped"), ("dominoes", "fall", r"collapsed?|spread|one after another"), ("hot air balloon", "rise", r"rose|soared|grew"), ("light bulb", "rise", r"idea|invented"), ("fountain pen", "tip", r"signed|wrote"),
          ("open laptop", "open", r"opened|logged in|traded|trading"), ("fire engine", "drive", r"rushed|arrived|raced"), ("police car", "drive", r"arrived|came|chased|rushed"), ("ambulance", "drive", r"arrived|rushed|came"), ("cargo ship", "drive", r"sailed|carried|shipped|left"),
          ("magnifying glass", "rock", r"looked|examined|audited|found|noticed|checked|investigated"), ("suitcase", "fly", r"fled|left|disappeared|vanished"), ("rubber stamp", "fall", r"banned|approved|rejected|censored"), ("excavator", "shake", r"dug|scratched|demolished"), ("rocket at", "rise", r"launched|lifted off")]


def table(text):
    """The table a scene is laid on, from its own business: a court, a newsroom, a workshop or the books."""
    hits = [(len(p.findall(text)), -i, g) for i, (g, p) in enumerate(TABLES)]; best = max(hits); return best[2] if best[0] else None


def lemmas(doc): return {t.lemma_.lower() for t in doc if t.pos_ in ("NOUN", "PROPN", "VERB", "ADJ")}


def ground(doc, options, least):
    words = lemmas(doc); best = max(options, key=lambda g: len(words & set(g[1].split()))); return best[0] if len(words & set(best[1].split())) >= least else None


PLACES = {"sea": "sea ocean wave seabed harbour harbor bay", "forest": "forest jungle woods", "hills": "mountain hill valley countryside", "city": "street city town downtown square", "sky": "sky air"}


def stands_in(doc):
    """Where the words put us: a place somebody is in, at or going to, not one merely mentioned."""
    for t in doc:
        if t.dep_ == "pobj" and t.text.islower() and t.head.lower_ in ("in", "into", "at", "on", "across", "through", "under", "beneath", "by", "to", "from"):
            at = next((g for g, ws in PLACES.items() if t.lemma_.lower() in ws.split()), None)
            if at: return at


def unseen(doc, moves):
    """The things the words say happened that nothing on the table does."""
    cues = " ".join(m["cue"].lower() for m in moves)
    return [t.text for t in doc if t.pos_ == "VERB" and deed(t.lemma_.lower()) and stated(t) and t.lower_ not in cues.split() and not any(c.dep_ == "neg" for c in t.children)]


VESSEL = re.compile(r"\b(?:\w*ships?|liner|ferry|yacht|schooner|frigate|submarine|vessel|tanker|trawler)\b", re.I)


UNREAL = {"demo", "fake", "forgery", "sham", "hoax", "counterfeit", "worthless", "illegal", "forbidden", "lie", "fiction"}

FALLEN = re.compile(r"\b(?:resigned|filed for bankruptcy|went bankrupt|was (?:convicted|found guilty|sentenced)|pleaded guilty|was forced out|stepped down in disgrace)\b", re.I)
DENIAL = re.compile(r"\b(?:never|not|no|nearly|almost|if|would|could|might)\s+(?:\w+\s+)?$", re.I)



def fell_to(doc, at, name, story=""):
    """Whether the ruin came to the one pictured, or to a firm of theirs, and not to someone else in the same sentence."""
    v = next((t for t in doc if t.idx <= at < t.idx + len(t.text)), None)
    while v is not None and v.pos_ != "VERB" and v.head is not v: v = v.head
    who = next((c for x in (v, v.head) for c in x.children if c.dep_ in ("nsubj", "nsubjpass")), None) if v is not None else None
    return who is not None and (who.lower_ in ("he", "she", "it") or who.text in name.split() or "bankrupt" in doc.text[max(0, at - 12):at + 1].lower() and who.pos_ == "PROPN" and any(who.text in x and name.split()[-1:] and name.split()[-1] in x for x in re.split(r"(?<=[.!?])\s+", story)))


def happens(doc, at):
    """Whether a word tells of something happening: "a trading firm" does not trade."""
    t = next((t for t in doc if t.idx <= at < t.idx + len(t.text)), None)
    return t is None or not (t.dep_ in ("amod", "compound", "nmod") and t.tag_ in ("VBG", "VBN", "NN", "NNS", "JJ") or t.lower_.endswith("ing") and t.pos_ in ("NOUN", "PROPN", "ADJ"))


def stated(v):
    """Whether the words say it outright, not that somebody thinks so or that it could be."""
    return not any(c.dep_ == "neg" or c.dep_ == "mark" and c.lower_ in ("if", "unless", "whether") or c.lemma_ in ("may", "might", "could", "would", "should", "can") or c.tag_ == "MD" and c.lower_ in ("will", "'ll", "wo", "shall") for c in v.children) and not (v.dep_ == "ccomp" and v.head.lemma_ in ("say", "claim", "think", "believe", "allege", "insist", "argue", "suspect", "fear", "wonder", "ask"))


def does_it(doc, at, key):
    """Whether a word's own clause is about this thing: a man driving away does not move the van left behind."""
    t = next((t for t in doc if t.idx <= at < t.idx + len(t.text)), None); last = key.lower().split()[-1]
    return t is not None and (t.lemma_.lower() == last or any(x.lemma_.lower() == last or x.lower_ == last for x in t.subtree))


def by_ship(v): return not any(c.dep_ == "dobj" and c.pos_ == "NOUN" for c in v.children)


BURSTS = ("shoot", "burst", "explode", "rupture", "snap", "pop")
BLOWS = BURSTS + ("knock", "hit", "strike", "smash", "slam", "destroy", "crush", "shake")


def acts(doc, found, cue):
    """What one thing on the table does, or does to another. Denied, wished for or merely possible acts are not shown as having happened."""
    out, by = [], {}
    for f in found:   # what stands for a false thing is struck out with it
        t = f.get("stands") and next((t for t in doc if t.idx == f["at"]), None)
        if t and t.dep_ == "nsubj" and t.head.lemma_ == "be" and (sham := next((c for c in t.head.children if c.dep_ in ("attr", "acomp") and c.lemma_.lower() in UNREAL), None)) and stated(t.head): out.append({"verb": "cross_out", "from": f["asset"]["id"], "cue": cue(doc.text, sham.idx)})
    found = [f for f in found if not f.get("stands")]; aboard = {f["asset"]["id"] for f in found if f["key"] in ("she", "her")} if VESSEL.search(str(doc) + " ".join(str(f.get("shows", "")) for f in found)) else set()   # a stethoscope standing for a doctor does not walk
    for f in found:
        if f.get("thing"): by.update({t.i: f["asset"]["id"] for t in doc if t.pos_ in ("NOUN", "PROPN") and t.lemma_ == f["thing"]["tok"].lemma_})
    for f in found:   # a name is held by its last word
        if not f.get("thing"):
            t = next((t for t in doc if t.idx <= f["at"] + len(f["key"]) - 1 < t.idx + len(t.text)), None)
            if t is not None: by.setdefault(t.i, f["asset"]["id"])
    for f in found:
        same = {"she": {"she", "her"}, "her": {"she", "her"}, "he": {"he", "him"}, "him": {"he", "him"}, "his": {"he", "him"}, "they": {"they"}, "it": {"it"}}.get(f["key"], ())
        by.update({t.i: f["asset"]["id"] for t in doc if t.lower_ in same and t.dep_ != "poss"})
    heroes = [f["asset"]["id"] for f in found if not f["asset"].get("person")]
    if len(heroes) == 1 and not any(t.pos_ == "NOUN" and t.i in by and by[t.i] != heroes[0] for t in doc):   # with one thing on the table, "it" is that thing, and so is a ship called "she"
        likened = any(t.i in by and t.dep_ == "pobj" and t.head.lower_ in ("as", "like") for t in doc)   # as tall as a building is not a building
        if not likened: by.update({t.i: heroes[0] for t in doc if t.lower_ == "it"})
    flat = {f["asset"]["id"] for f in found if f["asset"].get("kind") == "print"}; folk = {f["asset"]["id"] for f in found if f["asset"].get("person") or f["key"] in ("he", "she", "they")}
    for v in doc:
        if v.lemma_ == "be" and stated(v) and any(c.dep_ in ("attr", "acomp") and c.lemma_.lower() in UNREAL for c in v.children):
            sham = next((by[c.i] for c in v.children if c.dep_ in ("nsubj", "expl") and c.i in by), None)
            if sham and sham not in folk: out.append({"verb": "cross_out", "from": sham, "cue": cue(doc.text, next(c.idx for c in v.children if c.lemma_.lower() in UNREAL))})
        if v.lemma_ == "die" and v.pos_ == "VERB" and not any(c.dep_ in ("neg", "aux") and c.lemma_ != "have" for c in v.children):
            out += [{"verb": "fall", "from": by[t.i], "cue": cue(doc.text, v.idx)} for c in v.children if c.dep_ == "nsubj" for t in [c, *c.conjuncts] if t.i in by and by[t.i] not in folk]
        if v.pos_ == "VERB" and stated(v):
            thing = next((by[c.i] for c in v.children if c.dep_ == "nsubj" and c.pos_ == "NOUN" and c.i in by and by[c.i] not in folk), None); goods = next((by[c.i] for c in v.children if c.dep_ in ("dobj", "nsubjpass") and c.i in by and by[c.i] not in folk), None); scene = next((f["asset"]["id"] for f in found if f["key"] == "scene"), None)
            if v.lemma_ in BURSTS and thing and not goods: out.append({"verb": "shake", "from": thing, "cue": cue(doc.text, v.idx)}); continue
            if v.lemma_ in BLOWS and scene and not goods: out.append({"verb": "shake", "from": scene, "cue": cue(doc.text, v.idx)}); continue   # the photograph of the street takes the blow
            if v.lemma_ in ("sell", "pawn", "auction") and goods and not (v.dep_ == "xcomp" and v.head.lemma_ in ("try", "attempt", "want", "plan", "hope", "fail", "refuse", "expect", "promise", "need", "offer", "agree", "decide", "threaten", "intend", "like") or v.dep_ == "acl" and v.tag_ == "VB"): out.append({"verb": "cross_out", "from": goods, "cue": cue(doc.text, v.idx)}); continue   # sold: struck off what she owns
        if v.lower_ == "leave" and v.pos_ == "NOUN" and v.head.lemma_ in ("watch", "see") and (gone := next((by[t.i] if t.i in by else next(iter(aboard), None) for t in v.children if t.dep_ == "poss" and aboard), None)): out.append({"verb": "drive", "from": gone, "cue": cue(doc.text, v.idx)}); continue   # read as a noun: "to watch her leave"
        if v.pos_ == "VERB" and v.lemma_.lower() in ("leave", "sail", "depart") and stated(v) and not any(c.dep_ == "dobj" and c.ent_type_ not in ("GPE", "LOC") and c.lemma_.lower() not in ("harbour", "harbor", "port", "dock", "quay") for c in v.children) and (gone := next((by[c.i] for c in v.children if c.dep_ == "nsubj" and c.i in by and by[c.i] in aboard), None)): out.append({"verb": "drive", "from": gone, "cue": cue(doc.text, v.idx)}); continue   # a ship that leaves is seen under way
        if v.pos_ != "VERB" or not deed(v.lemma_.lower()) and not (v.lemma_.lower() in ("push", "knock", "blow") and any(c.lower_ == "over" for c in v.children)): continue
        begun = v.head.head if v.dep_ == "xcomp" and v.head.dep_ == "conj" and not any(c.dep_ == "nsubj" for c in v.head.children) else None   # she left and began to walk
        near = list(v.children) + (list(begun.children) if begun is not None and v.head.lemma_ in ("begin", "start", "continue", "manage") else []) + (list(v.head.children) if (v.dep_ in ("conj", "advcl") or v.dep_ == "xcomp" and v.head.lemma_ in ("begin", "start", "continue", "manage")) and v.head.pos_ == "VERB" and not any(c.dep_ in ("nsubj", "nsubjpass") for c in v.children) else [])
        if any(c.dep_ == "neg" or c.dep_ == "mark" and c.lower_ in ("if", "unless") or c.lemma_ in ("may", "might", "could", "would", "should") for c in v.children) or v.dep_ == "xcomp" and v.head.lemma_ in ("begin", "start", "continue", "manage") and not stated(v.head) or v.dep_ == "xcomp" and v.head.lemma_ in ("try", "want", "plan", "hope", "fail", "refuse", "expect", "promise", "need"): continue
        doer = next((by[c.i] for c in near if c.dep_ == "nsubj" and c.i in by), None); done = next((by[c.i] for c in v.children if c.dep_ in ("dobj", "nsubjpass") and c.i in by), None)
        other = next((by[t.i] for c in v.children if c.dep_ in ("prep", "dative", "agent") for t in [c, *c.children] if t.i in by), None)
        if other is None: other = next((by[t.i] for c in v.children if c.dep_ == "dobj" for t in c.subtree if t.dep_ == "pobj" and t.i in by), None)
        if v.lemma_ in ("take", "seize", "confiscate", "repossess", "grab", "snatch"): doer = doer or by.get(v.i)   # the hand that reaches in
        verb, two = deed(v.lemma_.lower()) or ("tip", False)
        if verb == "walk" and v.lemma_.lower() not in DOES:
            verb = next((goes(c) for c in near if c.dep_ == "nsubj" and c.i in by), None)
            if verb is None: continue
        if v.lemma_.lower() in ("push", "knock", "blow") and any(c.lower_ == "over" for c in v.children): verb, two = "tip", False
        a, b = (doer or done, (done if doer else other) or other) if two else (done or doer, None)
        if not two and done is None and any(c.dep_ == "dobj" and c.pos_ in ("NOUN", "PROPN") for c in v.children): continue   # he broke the law; he did not break
        if not two and verb == "walk" and doer is None and not any(c.dep_ == "nsubjpass" for c in v.children): continue
        if verb == "wrap" and other: a, b = other, done   # the cover closes over the thing covered
        if verb == "send" and b is None and a is not None and done == a: verb, two = "drive" if VESSEL.search(doc.text) and by_ship(v) else "fly", False   # sent away, to somewhere not on the table
        if a in flat and verb in ("walk", "drive", "fly"): continue   # a flat photograph of a street does not walk through it
        if a is None or two and (b is None or a == b): continue
        out.append({"verb": verb, "from": a, **({"to": b} if b else {}), "cue": cue(doc.text, v.idx)})
    seen = set(); return [x for x in out if not (x["from"], x["verb"]) in seen and not seen.add((x["from"], x["verb"]))][:4]


def dress(plan, docs, found, turns, cue):
    """Adds the optional fields to a finished plan, scene by scene."""
    from spacy.tokens import Doc
    whole = ground(Doc.from_docs(docs), GROUND, 2) or "plain"; plan["ground"] = whole; turned = {t["scene"]: t for t in turns}; before, missed = None, []
    for i, (b, doc) in enumerate(zip(plan["beats"], docs)):
        kept = {a["id"] for a in b["assets"]}; here = [f for f in found[b["id"]] if f["asset"]["id"] in kept]
        if b["shot"] in ("hero", "collage", "reveal", "document"):
            moves = acts(doc, here, cue)
            for f in here:   # a house of cards falls when the company does
                sort = next((n for n in NATURE if n[0] in str(f.get("shows", ""))), None); m = sort and re.search(rf"\b(?:{sort[2]})\b", b["narration"], re.I)
                denied = m and re.search(r"\b(?:never|not|no|nearly|almost|if|would|could|might)\s+(?:\w+\s+)?$", b["narration"][:m.start()], re.I)
                if m and not denied and happens(doc, m.end() - 1) and (sort[1] != "drive" or does_it(doc, m.end() - 1, f["key"])) and len(moves) < 4 and not any(a["from"] == f["asset"]["id"] for a in moves): moves.append({"verb": sort[1], "from": f["asset"]["id"], "cue": cue(b["narration"], m.start())})
            face = next((a["id"] for a in b["assets"] if a.get("person") or a.get("same_as") and any(f["asset"] is a and f.get("face") for f in here)), None); ruin = FALLEN.search(b["narration"])
            if face and ruin and len(moves) < 4 and not any(a["from"] == face for a in moves) and fell_to(doc, ruin.end() - 1, next(str(x.get("person") or "") for x in b["assets"] if x["id"] == face), " ".join(q["narration"] for q in plan["beats"][:i + 1])) and not DENIAL.search(b["narration"][:ruin.start()]): moves.append({"verb": "break", "from": face, "cue": cue(b["narration"], ruin.start())})
            if moves: b["act"] = moves
        lies = (stands_in(doc) or ground(doc, SCENERY, 2)) if b["shot"] in ("hero", "collage") else None
        if lies: b["ground"] = lies
        swims = {a["verb"] for a in b.get("act", [])}; wet = re.search(r"\b(?:sea|ocean|water|harbou?r|lake|river|seabed)\b", b["narration"], re.I)
        if "sink" in swims and (wet or whole == "sea-chart") or "rise" in swims and wet: b["ground"] = lies = "sea"
        laid_on = None if lies else table(b["narration"])
        if laid_on and laid_on != whole and (whole in ("plain", "ledger", "case-file") or "colors" in b): b["ground"] = laid_on
        colors = COLORS.get(lies or b.get("ground") or whole)
        if "colors" in b and not lies: pass   # the story's rise and fall has already chosen
        elif b["id"] in turned: b["colors"] = ["oxblood", *(colors or ["cream"])[:2]]
        elif colors: b["colors"] = colors[i % 2:] + colors[:i % 2]
        lost = unseen(doc, b.get("act", [])) if b["shot"] not in ("route", "flow", "trend", "figure") else []
        if lost: missed.append({"scene": b["id"], "verbs": lost})
        if i:
            prior = plan["beats"][i - 1]["id"]; old = [a["same_as"].split("/")[0] for a in b["assets"] if a.get("same_as")]; t = turned.get(b["id"])
            b["transition"] = "return" if t and t["why" if "why" in t else "because"].startswith("it comes back") else "turn" if t else "tear" if b["shot"] == "reveal" else "later" if LATER.match(b["narration"]) else "carry" if prior in old else "return" if old and before not in old and len(old) == len(b["assets"]) else "cut"
            before = prior
    end = plan["beats"][-1]; cast = {json.dumps(a.get("library") or a.get("archive") or a.get("person")) for q in plan["beats"] for a in q["assets"] if not a.get("same_as") and "document" not in a}
    if len(plan["beats"]) > 3 and len(cast) > 2 and end["shot"] == "hero" and not end.get("act") and "headline" not in end and all(a.get("same_as") and not a.get("motion") for a in end["assets"]):   # nothing new to see at the end: draw back over everyone it was about
        end["shot"] = "overview"; end["assets"] = []; end.pop("transition", None)
    return missed
