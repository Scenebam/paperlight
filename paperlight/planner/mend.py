"""What code does with a direction that does not hold up: each bad scene is staged again from what the script says and the pictures that fit it. A scene nothing can put right is never passed on."""
import copy
import math
import re

import built
import life_stage
import number_stage
from stage_sense import NATURE, deed

DEATH = re.compile(r"\b(?:died|dies|dead|death|deaths|killed|suicide|murdered|drowned|hanged|shot dead|found dead|body was found|took his own life|took her own life)\b", re.I)
SAID_BY = re.compile(r"\b(?:called|ruled|said|says|claim\w*|believ\w*|report\w*|conclud\w*|alleg\w*|suspect\w*|officials?|police|coroner|according to)\b", re.I)
VIOLENT = {"fall", "sink", "break", "tip", "cross_out", "shake", "drain", "spin", "chase", "take", "part"}
ENDS = re.compile(r"\b(?:bankruptcy|bankrupt|liquidat\w+|convicted|sentenced|pleaded guilty|arrested|jailed|imprisoned|shut down|delisted|repossessed|disbanded|banned|impeached|resigned)\b", re.I)   # how it ends for somebody is never left out
CRAFT = re.compile(r"\b(?:helicopter|aircraft|plane|airliner|jet|balloon|rocket)\b", re.I); FLOWN = re.compile(r"\b(?:flying|flew|took off|flown|launched)\b", re.I)
CRIME = re.compile(r"\b(?:theft|heist|hack|robbery|break-in|burglary|fraud|scam|raid)\b", re.I); CULPRIT = re.compile(r"\b(?:hackers?|thie(?:f|ves)|robbers?|burglars?|gang|fraudsters?|scammers?)\b", re.I)
class Broke:
    """Finds where somebody ends with nothing. What never happened, or was only feared or escaped, does not count."""
    WORDS = re.compile(r"\b(?:bankruptcy|bankrupt|insolven\w+|penniless|(?:went|go|goes|going|gone|flat|was|were|is|are|been|being|left) broke(?! into\b)|(?<!\bthe )(?<!\ba )(?<!\bits )(?<!\bhis )(?<!\bher )(?<!\btheir )(?<!['’]s )left(?: (?!(?:and|but|then|who|that|which)\b)[\w'’]+){1,4} broke(?! (?:into|the|an?|up|down|out|in(?! \d{4})|off|through|even|his|her|its|their|new)\b)|wiped out|lost everything|ran dry|runs? dry|empt(?:y|ied)|drained|ran out|nothing left|cleaned out)\b", re.I)
    DENIED = re.compile(r"(?:\b(?:never|not|no|nor|neither|without|avoid\w*|escap\w*|avert\w*|den(?:y|ied|ies|ying)|fear\w*|threat\w*|nearly|almost|brink of|verge of|would|could|might|may|if|unless)\b|n['’]t\b)(?:(?!\b(?:but|and|then|until|before)\b)[^,.;:!?]){0,40}$", re.I)
    def search(self, text): return next((m for m in self.WORDS.finditer(text) if not self.DENIED.search(text[:m.start()])), None)


BROKE = Broke()   # a purse is empty from here on
GUESS = {"estimate", "forecast", "projection", "target", "guidance", "outlook", "claim"}; GRIEF = {"despair", "grieve", "cry"}
NONE_OF = r"(?:almost no|hardly any|no|insignificant|negligible|barely any|zero|worthless)"
# what a drawn hand does -> how scripts say it, where the plain word differs
SAID_AS = {"agree": {"sign on", "team up", "partner", "strike a deal", "merge"}, "invest": {"buy in", "invest", "back", "fund"}, "rush": {"rush", "rush in", "pour in", "pile in", "flock", "scramble"}, "advise": {"advise", "brief", "consult"}, "explain": {"explain", "advise", "brief", "instruct"}, "drill": {"drill", "bore"}, "file": {"file", "file for", "submit", "lodge"}, "hack": {"breach", "break into", "infiltrate", "hack"}, "pay": {"buy", "purchase", "pay", "spend", "bribe"}, "arrest": {"arrest", "catch", "detain", "seize"}, "steal": {"steal", "snatch", "rob", "loot"},
           "audit": {"audit", "examine", "inspect", "review", "check"}, "speak": {"announce", "promise", "boast", "pitch", "claim", "report publicly"}, "withdraw": {"withdraw", "demand back", "pull out"}, "sign": {"sign", "approve", "authorize"}}
LOOSE = {"take", "find", "see", "work", "hold", "show", "move", "leave", "open", "read", "write", "send", "look", "call", "sit", "search", "meet", "lose", "fail", "store", "join", "shake", "rule", "order", "hear", "try", "tell", "ask", "collect", "part", "record", "hand", "wait"}   # too many things are found or taken for the word alone to pick a picture
ALIKE = {"geologist": "", "auditor": "accountant", "inspector": "investigator", "regulator": "investigator", "agent": "investigator", "cop": "police", "robber": "thief", "burglar": "thief", "coder": "programmer", "depositor": "customer", "client": "customer", "shareholder": "investor"}


def verbs(doc):
    """Every action in these words, with its particle: to sign on is not to sign."""
    out = set()
    for t in doc:
        if t.pos_ != "VERB" or any(c.dep_ == "neg" for c in t.children): continue
        out.add(t.lemma_.lower()); out |= {f"{t.lemma_.lower()} {c.lower_}" for c in t.children if c.dep_ in ("prt", "advmod", "prep") and len(c.lower_) < 5}
        if any(c.dep_ in ("dobj", "nsubjpass") and c.lemma_.lower() in GUESS for c in t.children): out.add("announce")   # a forecast is raised by saying so
        if any(c.dep_ == "prt" or c.lower_ == "on" and c.dep_ == "prep" for c in t.children): out.discard(t.lemma_.lower())
    return out | ({"merge"} if any(t.lemma_.lower() in ("takeover", "merger", "acquisition") and t.pos_ == "NOUN" for t in doc) and not re.search(r"\b(?:blocked|rejected|failed|collapsed|hostile)\b", doc.text, re.I) else set())


def plays(item, doc, shows, nlp):
    """How well a person or a pair of hands plays this part: by what they do, who they can be, or what they hold. Nothing scores when only the picture is handy."""
    e = item["entry"]; done, kinds, held = set(e.get("does", ())), set(e.get("who", ())) - {"person", "man", "woman"}, {w for x in e.get("with", ()) for w in x.split()} - {"money"}
    said = verbs(doc); acts = {d for d in done if d in said and d not in LOOSE or SAID_AS.get(d, set()) & said}
    loose = done & LOOSE & said
    who = set(); things = set()
    for s in shows:
        if s["sort"] not in ("person", "crowd", "organization"): things |= {t.lemma_.lower() for t in nlp(s.get("object") or "") if t.pos_ == "NOUN"}; continue
        for t in nlp(f"{s['words']}. {s.get('is') or ''}"):
            if t.pos_ == "NOUN" and t.dep_ in ("ROOT", "conj", "nsubj", "attr", "compound"): who |= {t.lemma_.lower(), ALIKE.get(t.lemma_.lower(), "")}
        things |= {t.lemma_.lower() for t in nlp(s.get("object") or "") if t.pos_ == "NOUN"}
    said |= {t.lemma_.lower() for t in doc if t.tag_ == "NN" and t.text.endswith("ing")}; acts |= {d for d in done if SAID_AS.get(d, {d}) & said and d not in LOOSE}; hands = re.match(r"(?:an? |two |a pair of |a man's )?(?:open )?hands?\b", e.get("subject", ""), re.I)
    if GRIEF & done and not acts and not BROKE.search(doc.text) and not said & {"lose", "ruin", "collapse", "plunge", "fail"}: return 0
    return 2 * bool(acts) + (.6 if hands and who & kinds else 2.1 * bool(who & kinds)) + 1.5 * bool(held & things) + .4 * bool(loose) - .3 * bool(hands)   # a whole person can be somebody; a hand can only do something


HANDS = re.compile(r"(?:an? |two |a pair of |a man's )?(?:open )?hands?\b", re.I)
# what a drawn person is said to do, and is drawn doing -> what that does to the thing in front of them; otherwise they only draw it closer
REACH = (({"block", "stop", "halt", "ban", "freeze", "refuse"}, "block"), ({"run", "rush", "chase", "flee"}, "chase"))


def drawn(item):
    """A whole drawn person, who can be seen to do something: not a pair of hands, a crowd or a photograph of somebody."""
    e = item.get("entry") or {}; return bool(e.get("who") and not e.get("many") and not item.get("real") and not HANDS.match(e.get("subject", "")))


def reach(st, doc, cast):
    """The drawn person does something to what else is there, once both are on the table."""
    who = next((c for c in cast if drawn(st.shelf[c["pic"]])), None); what = next((c for c in sorted(cast, key=lambda c: c["id"].startswith(("still-", "place-"))) if c is not who and not st.shelf[c["pic"]]["who"] and not st.shelf[c["pic"]]["entry"].get("who")), None)
    if not who or not what: return None
    said = verbs(doc) | {t.lemma_.lower() for t in doc if t.pos_ == "NOUN"}; does = {d for d in st.shelf[who["pic"]]["entry"].get("does", ()) if d in said or SAID_AS.get(d, set()) & said}; low = doc.text.lower(); both = max(low.find(c["cue"].lower()) + len(c["cue"]) for c in (who, what))
    when = next((t for t in doc if t.idx >= both and t.pos_ == "VERB"), None) or next((t for t in doc if t.idx >= both and t.pos_ in ("NOUN", "PROPN", "ADJ")), None)
    return {"verb": next((v for kinds, v in REACH if kinds & does), "take"), "from": who["id"], "to": what["id"], "cue": when.text if when is not None and low.find(when.lower_) == when.idx else max((who, what), key=lambda c: low.find(c["cue"].lower()))["cue"]}


def cast_for(st, text, s):
    """The drawn person who is just what these words call somebody: an auditor for the auditors."""
    nlp = st.look.r.nlp; said = {t.lemma_.lower() for t in nlp(s["words"]) if t.pos_ == "NOUN"}; said |= {ALIKE.get(w, "") for w in said}
    many = any(t.tag_ == "NNS" for t in nlp(s["words"])); named = sum(bool(re.search(rf"\b{re.escape(p.split()[-1])}\b", text)) for p in st.people); want = max(2, named) if many else 1   # two geologists are not one man
    right = lambda x: .5 * ((n := x["entry"].get("count", 1)) == want) - .5 * ((n > 1) != many)
    best = max(((plays(x, nlp(text), [s], nlp) + right(x), k) for k, x in st.shelf.items() if drawn(x) and x["entry"].get("moves") and said & set(x["entry"]["who"])), default=(0, None))
    if best[1] and many and named > 1 and st.shelf[best[1]]["entry"].get("count", 1) != named: st.look.lacks.setdefault(s["words"], f"{named} people are named and only one can be drawn; a picture of {named} together is needed")
    return best[1] if best[0] >= 1.6 and st.fits(text, s["words"], st.shelf[best[1]]) else None


def somebody(t, wn):
    """Whether this word is a person, so that no object may land on it."""
    return t.pos_ in ("NOUN", "PROPN") and (t.pos_ == "PROPN" or any(s.lexname() == "noun.person" for s in wn.synsets(t.lemma_.lower(), "n")[:1]))


def loose_word(doc, shows, cast, wn):
    """A word of the scene that names nothing else on the table, for what is simply still there."""
    taken = {n for s in shows for n in range(s["at"], s["at"] + len(s["words"]))}; words = {w for c in cast for w in c["cue"].split()}
    return next((t for t in doc if t.pos_ in ("NOUN", "VERB") and len(t.text) > 2 and not somebody(t, wn) and t.idx not in taken and t.text not in words and doc.text.lower().find(t.lower_) == t.idx), None)


def telling(text):
    """The words worth typing on a page: a clause of at most fourteen, the one that says who said so or how much."""
    parts = [p.strip(" ,;:.") for p in re.split(r"(?<!\d)[,;:]\s+|\.\s+|[—–]|\s+(?=because|while|which|who|where)\b", text)]; parts = [p for p in parts if 3 <= len(p.split()) <= 14] or [" ".join(text.split()[-12:]).strip(" .,;:")]
    line = max(parts, key=lambda p: (3 * bool(DEATH.search(text) and SAID_BY.search(p)) + 2 * bool(re.search(r"\d", p)) + bool(SAID_BY.search(p)), len(p.split())))
    ring = SAID_BY.search(line) if DEATH.search(text) else re.search(r"[$£€A-Z]*[$£€]?\d[\d.,]*(?: (?:percent|million|billion|thousand))?", line)
    if DEATH.search(text) and (m := re.search(r"\b(?:officials?|police|coroner)\b(?: \w+)?", line, re.I)): ring = m
    return line, (ring[0].strip(" .,") if ring and ring[0].strip(" .,") else " ".join(line.split()[-2:]))


def scene_of(st, i, text, spare, banned=()):
    """A scene staged from the script itself: who and what it names, as far as pictures of them exist, and what is said to happen to them."""
    nlp = st.look.r.nlp; shows = st.reading.of(text, "shows"); doc = nlp(text); beat = st.beats[i - 1]; cast, used = [], set()
    kept = {a["id"]: st.pics.get(a["id"]) for a in beat["assets"] if a["id"] != "record"} if spare else {}
    def add(name, pic, cue):
        if pic and pic not in used and pic not in banned and not st.worn(i, text, pic) and len(cast) < 3 and cue and not any(set(c["cue"].lower().split()) & set(cue.lower().split()) - {"the", "a", "of", "in"} for c in cast): used.add(pic); cast.append({"id": name, "pic": pic, "cue": cue})
    line = st.line_of(text); there = [k for e, _ in st.reading.within(text) for s in e["shows"] if (k := st.better(line, s["words"]))]   # what the whole sentence speaks of
    up = FLOWN.search(text); craft = up and next((k for k in there if CRAFT.search(st.shelf[k]["art"]["subject"])), None)
    if craft: add("craft", craft, up[0])
    for a in beat["assets"]:
        if a["id"] in kept: add(a["id"], kept[a["id"]], st.asked.get((i, a["id"]), a["cue"]))
    for s in sorted(shows, key=lambda s: (s["sort"] in ("idea",), s["at"])):
        k = st.better(text, s["words"])
        if s["sort"] in ("crowd", "person") and not (k and (st.shelf[k].get("real") or st.shelf[k]["art"].get("person"))) and not DEATH.search(text):   # somebody who is just that comes before a thing of theirs
            one = cast_for(st, text, s)
            if one and one not in banned and not any(drawn(st.shelf[c["pic"]]) for c in cast): add("who-" + one[:18].strip("-"), one, " ".join(s["words"].split()[-4:])); continue
        if k and s["sort"] == "person" and s.get("who") and not st.shelf[k].get("real") and not st.shelf[k]["art"].get("person"):   # no photograph of him: the tool he used, on what he did
            verb = next((t for t in doc if t.pos_ == "VERB" and t.idx > s["at"] and t.dep_ != "amod"), None)
            if verb is not None and not DEATH.search(text): add("tool", k, verb.text)
            continue
        add(re.sub(r"\W+", "-", s["words"].lower()).strip("-")[:24], k if k and st.fits(text, s["words"], st.shelf[k]) else None, " ".join(s["words"].split()[-4:]) if len(s["words"].split()) > 4 else s["words"])
    hero = st.speaking_of(i, text)
    if hero: add(re.sub(r"\W+", "-", hero[0].split()[-1].lower()), st.portrait(hero[0]), hero[1])
    if len(cast) < 3 and not hero and not any(st.shelf[p]["who"] or st.shelf[p]["entry"].get("moves") for p in used) and not DEATH.search(text):
        mourned = DEATH.search(st.script); again = lambda k: .3 * sum(st.pics.get(a["id"]) == k for n, b in enumerate(st.beats, 1) if n != i for a in b["assets"])   # where somebody died, a figure in grief says whose grief it is
        best = max(((plays(x, doc, shows, nlp) - again(k), k) for k, x in st.shelf.items() if not (mourned and GRIEF & set(x["entry"].get("does", ()))) and (x["who"] or x["entry"].get("who")) and k not in banned), default=(0, None))
        if best[0] >= 1.3:
            names = {w.lower() for p in st.people for w in p.split()}; on = next((t for t in doc if t.pos_ == "VERB" and t.lower_ not in names), None)
            word = next((s["words"] for s in shows if s["sort"] in ("crowd",) or s["sort"] == "person" and not s.get("who")), on.text if on is not None else None)
            called = next((t.text for t in doc if t.pos_ == "NOUN" and {t.lemma_.lower(), ALIKE.get(t.lemma_.lower(), "")} & set(st.shelf[best[1]]["entry"].get("who", ()))), None)   # on the word for what he is, never on a name
            word = next((w for w in (called, word) if w and st.fits(text, w, st.shelf[best[1]])), None)
            if word: add("who-" + best[1][:18].strip("-"), best[1], word)
    if len(cast) < 2 and CRIME.search(text) and not DEATH.search(text):   # whoever did it is seen again when the words come back to it
        did = next((st.pics.get(a["id"]) for b in st.beats[:i - 1] for a in b["assets"] if CULPRIT.search(a["cue"]) and st.shelf.get(st.pics.get(a["id"]), {}).get("who")), None); m = CRIME.search(text)
        if did: add("culprit", did, m[0])
    if len(cast) < 2 and not DEATH.search(text):
        for _, t, p, _ in st.look.stands(doc, set()):   # an object that stands for a word of its own: a house of cards for a bankruptcy
            k = next((k for k, x in st.shelf.items() if x["art"].get("archive") == p["archive"]), None)
            if k and len(cast) < 2 and st.fits(text, t.text, st.shelf[k]): add(re.sub(r"\W+", "-", t.text.lower())[:24], k, t.text)
    acting = any(drawn(st.shelf[c["pic"]]) for c in cast)
    if len(cast) < 2 and acting and not DEATH.search(text):   # somebody at work has the place or the thing it is all about before them
        near = [st.pics.get(a["id"]) for b in reversed(st.beats[:i - 1]) for a in b["assets"]]; seen = [k for k in dict.fromkeys(near) if k in st.shelf and not st.shelf[k]["who"] and not st.shelf[k]["entry"].get("who") and not st.shelf[k]["entry"].get("outcomes") and st.shelf[k]["art"].get("archive")]
        for k in [k for k in seen if k not in st.settings and i > 1 and (k in there or st.recurs(k) or st.line_of(st.beats[i - 2]["narration"]) == line) and any(st.pics.get(a["id"]) == k for a in st.beats[i - 2]["assets"])] + [k for k in seen if k in st.settings] + there + [k for k in st.settings if k not in seen]:
            free = loose_word(doc, shows, cast, st.look.r.wn)
            if k not in used and free is not None and len(cast) < 2 and (k in st.settings or k in there or k in seen): add("place-" + k[:18].strip("-"), k, free.text)
    if len(cast) < 2 and not DEATH.search(text):   # what this sentence has just shown is still there
        for k in [st.pics.get(a["id"]) for b in st.beats[max(0, i - 3):i - 1] if st.line_of(b["narration"]) == line for a in b["assets"]] + there:
            free = loose_word(doc, shows, cast, st.look.r.wn)
            if k and (not st.shelf[k]["who"] or k in there) and free is not None and len(cast) < 2: add("still-" + k[:18].strip("-"), k, free.text)
    counted = st.charts.get(i) or any(f["cur"] for f in st.look.figures(text)) or ENDS.search(text)
    if len(cast) < 2 and not DEATH.search(text) and not counted:   # where it happened, once the story has said where
        for k, fresh in [(k, f) for f in (True, False) for k in st.settings]:
            if k not in used and (not fresh or k not in {st.pics.get(a["id"]) for b in st.beats[max(0, i - 2):i - 1] for a in b["assets"]}) and sum(any(st.pics.get(a["id"]) == k for a in b["assets"]) for b in st.beats) < 4 and len(cast) < 2:
                free = loose_word(doc, shows, cast, st.look.r.wn)
                if free is not None: add("place-" + k[:18].strip("-"), k, free.text)
    s = {"n": i, "changes": text[:150], "mood": beat["mood"], "cast": cast}; ids = {c["id"]: c for c in cast}
    if spare and beat.get("act"): s["act"] = [a for a in beat["act"] if a["from"] in ids and a.get("to", a["from"]) in ids]
    if not s.get("act") and not DEATH.search(text):
        s["act"] = []
        for c in cast:
            head = c["cue"].split()[-1]
            if re.search(rf"\b{NONE_OF} (?:\w+ )?{re.escape(head)}\b", text, re.I) or re.match(NONE_OF, c["cue"], re.I): s["act"].append({"verb": "cross_out", "from": c["id"], "cue": c["cue"]})
        for m in st.reading.of(text, "moves"):
            who, what = (next((c["id"] for c in cast if w and (w.lower() in c["cue"].lower() or c["cue"].lower() in w.lower())), None) for w in (m["who"], m.get("what")))
            if who and not any(a["from"] == who for a in s["act"]): s["act"].append({"verb": m["does"], "from": who, **({"to": what} if what and what != who else {}), "cue": m["words"]})
        for c in cast:   # what this very object does when that happens to whom it stands for
            for name, verb, when in NATURE:
                if name in st.shelf[c["pic"]]["art"]["subject"] and (m := re.search(rf"\b(?:{when})\b", text, re.I)) and not any(a["from"] == c["id"] for a in s["act"]): s["act"].append({"verb": verb, "from": c["id"], "cue": m[0]})
        for t in doc:
            if t.pos_ != "VERB" or len(s["act"]) >= 2 or not (d := deed(t.lemma_.lower())): continue
            near = {k: next((c["id"] for c in cast if any(k == q.dep_ and q.lower_ in c["cue"].lower().split() for q in t.children)), None) for k in ("nsubj", "nsubjpass", "dobj")}
            a = near["nsubj"] or (near["dobj"] or near["nsubjpass"] if not d[1] else None); z = near["dobj"] if a != near["dobj"] else None
            if a and (z or not d[1]) and not any(x["from"] == a for x in s["act"]): s["act"].append({"verb": d[0], "from": a, **({"to": z} if d[1] else {}), "cue": t.text})
        if re.search(r"\b(?:again and again|over and over|repeatedly|more and more)\b", text, re.I) and (c := next((c for c in cast if not st.shelf[c["pic"]]["who"] and not st.shelf[c["pic"]]["entry"].get("who")), None)): s["act"] = [a for a in s["act"] if a["from"] != c["id"]] + [{"verb": "pile", "from": c["id"], "cue": re.search(r"again and again|over and over|repeatedly|more and more", text, re.I)[0]}]
        grown = re.search(r"\b(?:reach(?:ed|ing)?|climb(?:ed|ing)?|grew|growing|r[oi]s(?:e|ing)|swell(?:ed|ing)?|swollen|topp(?:ed|ing))\b", text, re.I)   # so much of a thing heaps up as it is counted
        whole = lambda c: re.match(r"reach|topp", grown[0], re.I) and not any(x.lexname() == "noun.quantity" for x in st.look.r.wn.synsets(nlp(c["cue"])[-1].lemma_.lower(), "n")[:1])   # to reach twelve containers is to get to them, to reach twelve ounces is to add up to them
        if grown and re.search(r"\d", text[grown.end():]) and not s["act"] and (c := next((c for c in cast if not whole(c) and re.search(r"\d", c["cue"]) and st.shelf[c["pic"]]["art"].get("kind") != "print" and not st.shelf[c["pic"]]["who"] and text.lower().find(c["cue"].lower()) > grown.start()), None)): s["act"] = [{"verb": "pile", "from": c["id"], "cue": c["cue"]}]
        craft = next((c for c in cast if CRAFT.search(st.shelf[c["pic"]]["art"]["subject"])), None)
        if craft and up: s["act"] = [{"verb": "rise" if st.shelf[craft["pic"]]["art"].get("kind") == "print" else "fly", "from": craft["id"], "cue": up[0]}]
        s["act"] = [{**a, "verb": {"fly": "rise"}.get(a["verb"], a["verb"])} if st.shelf[ids[a["from"]]["pic"]]["art"].get("kind") == "print" else a for a in s["act"]]; s["act"] = [a for a in s["act"] if not (a["verb"] in ("walk", "drive", "chase", "fly") and (st.shelf[ids[a["from"]]["pic"]]["art"].get("kind") == "print" or st.rooted(ids[a["from"]]["pic"])))]
        if (did := reach(st, doc, cast)) and not any(did["from"] in (a["from"], a.get("to")) and a.get("to") for a in s["act"]): s["act"] = [did, *(a for a in s["act"] if a["from"] != did["from"])][:3]
        for t in doc:   # what was put into a thing goes to it
            z = next((c for q in t.children if q.dep_ in ("nsubjpass", "dobj") for c in cast if q.lower_ in c["cue"].lower().split()), None); a = next((c for w in t.children if w.lower_ == "with" for q in w.children if q.dep_ == "pobj" for c in cast if q.lower_ in c["cue"].lower().split()), None)
            if t.pos_ == "VERB" and a and z and a is not z and not any(drawn(st.shelf[c["pic"]]) or st.shelf[c["pic"]]["who"] for c in (a, z)) and len(s["act"]) < 3 and not any(x["from"] == a["id"] for x in s["act"]) and not any(q.dep_ == "neg" for q in t.children): s["act"].append({"verb": "block", "from": a["id"], "to": z["id"], "cue": a["cue"]})   # the engine lays it on top
    end = ENDS.search(text)
    if end and not any(end[0].lower() in c["cue"].lower() for c in cast) or end and not any(f["cur"] for f in st.look.figures(text)): s["tag"] = {"words": end[0], "style": "stamp"}
    last = [b["shot"] for b in st.beats[max(0, i - 3):i - 1]]; still = not s.get("act"); s["shot"] = next(k for k in (("reveal", "collage", "hero") if still else ("collage", "reveal", "hero") if len(cast) > 1 else ("hero", "reveal", "collage")) if last.count(k) < 2)
    if st.charts.get(i) and not (len(st.charts[i]["points"]) == 1 and i < len(st.beats) and any(a["verb"] in ("take", "chase", "block") for a in s.get("act") or [])): s["shot"] = "trend"   # one point is no line yet: whoever moved the price is seen first
    paid = [p for p in st.reading.of(text, "payments")]
    cash = [f for f in st.look.figures(text) if f["cur"]]; got = st.bought(text); bought = got and next((c for c in cast if c["pic"] == st.better(text, got["words"])), None)
    payer = next((k for k, x in st.shelf.items() if "pay" in x["entry"].get("does", ()) and "give" in x["entry"].get("does", ())), None)
    if not paid and st.dry(text): s["shot"] = "flow"; s["dry"] = True
    elif bought and payer:   # nobody named who was paid, so the money goes to the thing it bought
        s["cast"] = [{"id": "payer", "pic": payer, "cue": paid[0]["words"].split()[0]}, *[c for c in cast if c["pic"] != payer and not st.shelf[c["pic"]]["who"]][:2]]; s["act"] = [{"verb": "send", "from": "payer", "to": bought["id"], "what": "money", "cue": paid[0]["words"]}]
        s["shot"] = "collage"; s.pop("tag", None)
        if paid[0].get("amount"): s["tag"] = {"words": paid[0]["amount"], "style": "stamp"}
    elif not paid and s["shot"] != "trend" and cash and re.search(r"\b(?:worth|value|valued|valuation|fortune)\b", text, re.I): s["shot"] = "flow"; s["worth"] = {"of": next((v["of"] for v in st.reading.of(text, "values")), "worth"), "amount": cash[-1]["cue"]}
    elif paid and not s["shot"] == "trend":
        names = list(dict.fromkeys(n for p in paid for n in (p["from"], p["to"])))[:4]; face = lambda n: next((c["id"] for c in cast if set(re.findall(r"\w{4,}", n.lower())) & set(re.findall(r"\w{4,}", c["cue"].lower() + " " + c["id"]))), None)
        s["shot"] = "flow"; s["flow"] = {"stops": [{"name": n, **({"cast": f} if (f := face(n)) else {})} for n in names], "moves": [{"from": p["from"], "to": p["to"], "amount": p.get("amount") or "", "cue": p["words"]} for p in paid if p["from"] in names and p["to"] in names]}
    return s


def tank_of(st, i, text):
    return {"n": i, "changes": "what came of what was promised", "shot": "tank", "mood": "cold", "cast": [], "act": [], "numbers": number_stage.short(text)}


BUILT = [lambda st, i, text, n=n: built.scene_of(st, i, text, n) for n in range(3)]   # its amounts, causes, sides or dates, laid out by what the words say of each other


def page_of(st, i, text):
    s = scene_of(st, i, text, True); line, ring = telling(text)
    return {**s, "shot": "document", "act": [], "document": {"line": line, "ring": ring}, "cast": s["cast"][:2]}


def carried(st):
    """What could run through the whole film: a thing the words come back to in at least three scenes and in the last one, and that has a true picture."""
    nlp = st.look.r.nlp; docs = [nlp(b["narration"]) for b in st.beats]; out = []
    for k, x in list(st.shelf.items()):
        if x["who"] or x["entry"].get("who"): continue
        if x["art"].get("person"):   # the one it is all about can carry it too
            at = {n: w[1] for n, b in enumerate(st.beats, 1) if (w := st.speaking_of(n, b["narration"])) and st.portrait(w[0]) == k}; have = set()
            if len(at) >= 3: out.append((0, len(at), k, at))
            continue
        prop = next((p for p in st.look.props if p["archive"] == x["art"].get("archive")), None); means = set(prop["for"][:1]) | {st.look.read(prop["subject"])[0]} if prop else {st.look.read(x["art"]["subject"].split(":")[0])[0]}; means -= {"hand", ""}
        at = {n: t.text for n, d in enumerate(docs, 1) for t in reversed(d) if t.lemma_.lower() in means and t.pos_ in ("NOUN", "PROPN")}
        have = {n for n, b in enumerate(st.beats, 1) if any(st.pics.get(a["id"]) == k for a in b["assets"])}
        if len(at) >= 3 and st.close() & set(at): out.append((len(at), len(have), k, at))
    for k in {st.pics.get(a["id"]) for b in st.beats for a in b["assets"]} - {None, *(q[2] for q in out)}:   # or what has simply been there all along
        have = {n: next(a["cue"] for a in b["assets"] if st.pics.get(a["id"]) == k) for n, b in enumerate(st.beats, 1) if any(st.pics.get(a["id"]) == k for a in b["assets"])}
        if len(have) >= 2 and k not in st.settings: out.append((-1, len(have), k, have))
    out = [q for q in out if len(q[3]) >= 2]
    for _, _, k, at in out:   # the last sentence may not name him, but it is still his story
        if len(st.beats) not in at and (w := loose_word(docs[-1], st.reading.of(st.beats[-1]["narration"], "shows"), [{"cue": st.asked.get((len(st.beats), a["id"]), a["cue"])} for a in st.beats[-1]["assets"] if not a["id"].startswith(("still-", "place-"))], st.look.r.wn)) is not None: at[len(st.beats)] = w.text
    return [(k, at) for _, _, k, at in sorted(out, key=lambda q: q[:2], reverse=True)]


def mend(direction, make):
    """The direction with its bad scenes staged again, kept only where that leaves less wrong. `make` checks a whole direction."""
    direction = copy.deepcopy(direction); st = make(direction); n = len(st.beats); size = lambda m: sum(len(w) for w in m.wrong.values()); done = []
    def put(d, *new):
        by = {s["n"]: s for s in new}; return {**d, "scenes": [by.pop(s.get("n"), s) for s in d.get("scenes") or [] if isinstance(s, dict)] + list(by.values())}
    def settle(ways, only=None):
        nonlocal direction, st
        for i in only or range(1, n + 1) if only is None or only else ():
            for way in ways:
                bad = [w for w in st.wrong.get(i, []) if "thread" not in w]
                if not bad: break
                if way is tank_of and not number_stage.short(st.beats[i - 1]["narration"]): continue
                new = way(st, i, st.beats[i - 1]["narration"])
                if not new: continue
                was = next((s for s in direction.get("scenes") or [] if isinstance(s, dict) and s.get("n") == i), {}); new = {**{k: was[k] for k in ("setting", "ground") if was.get(k)}, **new}
                if new.get("shot") == "document" and sum(b["shot"] == "document" for b in st.beats) >= pages: continue
                trial = put(direction, new); m = make(trial); left = [w for w in m.wrong.get(i, []) if "thread" not in w]
                st.tried.append((i, new.get("shot"), [c["pic"] for c in new["cast"]], left, {k: [w for w in ws if w not in st.wrong.get(k, [])] for k, ws in m.wrong.items() if k != i})); m.tried = st.tried
                if size(m) >= size(st) and len(left) < len(bad):   # a scene that leaned on this one is put right with it
                    for k in [k for k, ws in m.wrong.items() if k != i and set(ws) - set(st.wrong.get(k, []))]: both = put(trial, scene_of(m, k, m.beats[k - 1]["narration"], False)); trial, m = (both, m2) if size(m2 := make(both)) < size(m) else (trial, m)
                    m.tried = st.tried; left = [w for w in m.wrong.get(i, []) if "thread" not in w]
                if size(m) < size(st) and len(left) < len(bad): direction, st = trial, m; done.append(i)
    pages = max(1, math.ceil(n / 6)); real = {i for i, b in enumerate(st.beats, 1) if DEATH.search(b["narration"])}; story = st.look.story; own = [lambda s, i, t: scene_of(s, i, t, True), lambda s, i, t: scene_of(s, i, t, False)]
    if story.ordinary: settle([*life_stage.WAYS, tank_of, *BUILT, *own])   # somebody's life is acted out; pictures of other things would only stand in its way
    else: settle([page_of], real); settle([tank_of, *BUILT, *own, *life_stage.WAYS])
    if any("thread" in w for ws in st.wrong.values() for w in ws):
        for pic, at in carried(st):
            name = next((k for k, p in st.pics.items() if p == pic), re.sub(r"\W+", "-", pic)[:24]); new = []; trial = {**direction, "thread": {"id": name, "pays_off": "it is there from early on and in the last scene"}}
            for i, word in at.items():
                s = copy.deepcopy(next(q for q in direction["scenes"] if q.get("n") == i)); cast = [c for c in s.get("cast") or [] if isinstance(c, dict)]; b = st.beats[i - 1]
                if any(st.pics.get(a["id"]) == pic for a in b["assets"]) or s.get("shot") == "flow": continue
                old = {c.get("id") for c in cast if word.lower() in str(c.get("cue")).lower().split()}; s["act"] = [{**a, **{k: name for k in ("from", "to") if a.get(k) in old}} for a in s.get("act") or [] if isinstance(a, dict)]   # it is the same gold, so it does what the other picture of it did
                live = {a["id"] for a in b["assets"]}; cast = [c for c in cast if c.get("id") in live and not (len(live) > 1 and str(c.get("id")).startswith(("still-", "place-"))) and word.lower() not in str(c.get("cue")).lower().split()][:2]; mine = {"id": name, "pic": pic, "cue": word}; s["cast"] = [mine, *cast] if s.get("shot") == "trend" else [mine, *sorted(cast, key=lambda c: (bool(re.search(r"\b(?:folder|file|paper|document)\b", st.shelf[st.pics[c["id"]]]["art"]["subject"])) if st.pics.get(c.get("id")) in st.shelf else True))[:1]] if s.get("shot") == "document" else [*cast, mine]
                if re.search(rf"\b{NONE_OF} (?:\w+ )?{re.escape(word)}\b", b["narration"], re.I) and len(s.get("act") or []) < 3 and s.get("shot") in ("hero", "collage", "reveal"): s["act"] = [*(s.get("act") or []), {"verb": "cross_out", "from": name, "cue": word}]
                new.append(s)
            bare, trial = trial, put(trial, *new); m = make(trial); clash = {i for i, ws in m.wrong.items() if set(ws) - set(st.wrong.get(i, []))}
            if clash: new = [s for s in new if s["n"] not in clash]; trial = put(bare, *new); m = make(trial)   # it comes back only where there is room for it
            if size(m) < size(st): direction, st = trial, m; done += [s["n"] for s in new]; break
            st.tried.append((pic, at, {i: [w for w in ws if w not in st.wrong.get(i, [])] for i, ws in m.wrong.items()}))
    settle([lambda s, i, t: scene_of(s, i, t, True), page_of])
    if st.wrong.get(n) and not any(len(b.get("flow", {}).get("nodes", [])) == 1 for b in st.beats): settle([lambda s, i, t: {"n": i, "changes": "everything that happened, seen together", "shot": "overview", "mood": "calm", "cast": []}], [n])
    return direction, st, sorted(set(done))
