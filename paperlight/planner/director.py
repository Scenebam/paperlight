"""One director's staging of a script: who is on the table in each scene, what they do to each other and what is different at the end of it.
The director may only choose pictures that exist and movements the film engine has. What it sends back is checked against the script and against itself before it becomes a plan."""
import json
import re
from pathlib import Path

import case_stage
import gather
import life_stage
import number_stage
from wonder import fallen, loop, pieces, wonder

ONCE = ("hands-filling-form", "hand-opening-ledger", "official-halting", "bookkeeper-moving-costs")   # done once and left that way
CRYPTO = re.compile(r"\b(?:bitcoins?|crypto\w*|tokens?|blockchain)\b", re.I)
from mend import CRAFT, CRIME, DEATH, FLOWN, ENDS, SAID_BY, VIOLENT, mend, plays, BROKE, drawn, cast_for

HERE = Path(__file__).resolve().parent
CLEARED = re.compile(r"\b(?:clear(?:ed|s)|innocent|fired|sacked|dismissed|banned|barred|suspended|removed|replaced|resigned|quit|ousted|ruled out|eliminated|acquitted|crossed (?:out|off)|no longer|was not|wasn['’]t|were not|weren['’]t|gone)\b", re.I)
LIBRARY_ACTS = {"fly", "drive", "walk", "fall", "sink", "rise", "shake", "spin", "rock", "tip", "open", "break", "drain", "pile", "cross_out", "pass", "send", "take", "join", "part", "block", "wrap", "chase", "circle"}
BETWEEN = {"pass", "send", "take", "join", "part", "block", "wrap", "chase", "circle"}
GOES = {"walk", "drive", "fly", "chase"}
SHOTS = {"hero", "collage", "reveal", "document", "flow", "route", "scale", "trend", "multiply", "overview"} | number_stage.SHOTS | case_stage.SHOTS | life_stage.SHOTS
LAID = number_stage.SHOTS | case_stage.SHOTS | life_stage.SHOTS   # these fill the table themselves
KINDS = {"vault", "contract", "pool", "bridge", "mixer", "exchange", "wallet", "bank"}
GROUNDS = {"sea-chart", "case-file", "newsprint", "ledger", "blueprint", "field-notes", "plain", "sky", "night", "sea", "hills", "forest", "city"} | number_stage.PLACES | case_stage.TABLES | life_stage.PLACES
FAINT = {"40f69f8e42", "d4a537e8b6", "d515e64bca", "3eac4966e7", "d2f982b9eb", "831ac9baed"}   # their drawn positions are too alike to be seen moving
MOODS = {"calm", "tense", "warm", "cold"}

# part of a film that worked, asked for and answered in the same shape. Its pictures are numbered apart from the real ones, so none can be borrowed
SHOWN = """SCENES
1. "Just before Christmas, a stolen iPhone started ringing, inside a sealed parcel, in a warehouse near Heathrow."
2. "Its owner had tracked it there. Police opened nine boxes, and found more than eight hundred phones."
3. "Thieves on bikes snatched the phones. A buyer collected them from across London. Then they were packed, and shipped out."
   PASSES: thieves -> buyer; buyer -> warehouse
4. "To stop anyone tracking them, the gang wrapped the phones in kitchen foil."
5. "Three men are now in prison. And it all came apart, because one phone was still ringing."

PICTURES
e1: a black smartphone, its screen lit by a call
e2: a sealed brown parcel
e3: a cargo warehouse
e4: a young woman looking in alarm at a laptop | can be: victim, owner | gesture: her hand rises to her mouth
e5: an open box packed with phones
e6: a detective in a long overcoat | can be: police
e7: a hooded thief on a bicycle | can be: thief | gesture: the wheels turn
e8: a man behind a table of phones | can be: buyer | gesture: his hand lifts a phone
e9: a roll of kitchen foil
e10: three men in handcuffs seen from behind | can be: prisoners"""
ANSWER = {"thread": {"id": "phone", "pays_off": "it rings alone at the start, and at the end its ringing is what caught them"}, "scenes": [
    {"n": 1, "changes": "a phone wakes up and the sealed parcel around it jolts", "shot": "hero", "mood": "tense", "cast": [{"id": "phone", "pic": "e1", "cue": "a stolen iPhone", "motion": "buzz"}, {"id": "parcel", "pic": "e2", "cue": "a sealed parcel"}, {"id": "warehouse", "pic": "e3", "cue": "in a warehouse"}], "act": [{"verb": "shake", "from": "parcel", "cue": "a sealed parcel"}]},
    {"n": 2, "changes": "the detective pulls a whole box of phones over to himself", "shot": "collage", "mood": "warm", "cast": [{"id": "owner", "pic": "e4", "cue": "Its owner"}, {"id": "detective", "pic": "e6", "cue": "Police"}, {"id": "box", "pic": "e5", "cue": "nine boxes"}], "act": [{"verb": "take", "from": "detective", "to": "box", "cue": "found more"}], "tag": {"words": "more than eight hundred", "style": "torn"}},
    {"n": 3, "changes": "the phones pass from the thief to the buyer to the warehouse", "shot": "flow", "mood": "cold", "cast": [{"id": "thief", "pic": "e7", "cue": "Thieves", "motion": "ride"}, {"id": "phone", "cue": "the phones"}, {"id": "buyer", "pic": "e8", "cue": "A buyer"}, {"id": "warehouse", "cue": "packed"}], "flow": {"stops": [{"name": "Thieves", "cast": "thief"}, {"name": "Buyer", "cast": "buyer"}, {"name": "Warehouse", "cast": "warehouse"}], "moves": [{"from": "Thieves", "to": "Buyer", "carrier": "phone", "cue": "collected them"}, {"from": "Buyer", "to": "Warehouse", "carrier": "phone", "cue": "packed"}]}},
    {"n": 4, "changes": "foil closes over the phone and it goes silent", "shot": "reveal", "mood": "tense", "cast": [{"id": "phone", "cue": "the phones"}, {"id": "foil", "pic": "e9", "cue": "kitchen foil"}], "act": [{"verb": "wrap", "from": "foil", "to": "phone", "cue": "kitchen foil"}]},
    {"n": 5, "changes": "the men are led away and the first phone rings again", "shot": "hero", "mood": "calm", "cast": [{"id": "men", "pic": "e10", "cue": "Three men"}, {"id": "phone", "cue": "one phone", "motion": "buzz"}], "act": [{"verb": "walk", "from": "men", "cue": "in prison"}]}]}

PROMPT = """You direct a short narrated film made of paper cut-outs on a table. You get a script, what each line means, and every picture and movement you may use. Someone who hears nothing should still follow the story from what the cut-outs do.

HOW A GOOD SCENE WORKS
- One thing happens in it: somebody does something to something, and the table is different afterwards. "changes" says what, and the acts must really show that.
- Two or three cut-outs, each landing on its own word. A scene with one lone thing is only for a short, heavy moment.
- People act the story out. Prefer people and hands from the list over objects. A person with no photo is played by hands or a drawn figure, cued on what they DO, never on their name.
- Show people the way they really did it: a hacker is hands at a laptop, an inspector is a hand opening the books. An object stands for what the words mean, never for a word it shares; bank cards are not gift cards. If nothing fits, show who does it instead.
- Money and goods travel between the people who really passed them. What is seized or stolen leaves the one who had it. Paid coins are counted in coins; what they were worth in dollars goes in a tag or a trend.
- One object, the thread, is an ordinary cast member. It enters early, comes back at least twice with something new happening to it, and matters in the last scene.
- The kind of shot changes from scene to scene. Never the same cast doing the same thing twice.
- What is only alleged, promised, planned or denied is never acted out as if it happened: show who said it, or use "document".

SCENES
The script is already cut into numbered scenes. Direct every one of them, in order, and add none. Each is:
{"n": its number, "changes": what is different at the end, "shot": one of the shots, "mood": calm|tense|warm|cold, "cast": [...], "act": [...], and what the shot needs}
"FITS" under a scene names the pictures that are true to its words. Use those first; another scene's picture may come back when the story comes back to it. A picture that fits nothing in the scene is sent back.
"PASSES" under a scene is something that really changes hands there: show it with a flow, or with pass, send, take or drain. "CAN BE A TREND" means its amount was measured before.
Every "cue" is words copied from its own scene, in the order they are spoken. Every "pic" is an id from PICTURES; there are no others.
- "cast": {"id": your short name, "pic": id from PICTURES, "cue": exact words of this scene on which it lands}. The first time a cut-out appears give "pic"; later use the same "id" without "pic". Optional: "outcome" (only for pictures that list outcomes), "done_on" (exact words on which its once-only gesture finishes), "motion" (buzz|ride|spin).
- "act": {"verb", "from": cast id, "to": cast id where needed, "what": cast id or "money" for pass and send, "cue": exact words}. At most three. Flat photos cannot walk, drive, fly or chase.
- "tag" (optional): {"words": one to four exact words of this scene, usually the figure, "style": "torn" or "stamp"}.
- "ground" (optional): a printed table (sea-chart, case-file, newsprint, ledger, blueprint, field-notes) or a place (sky, night, sea, hills, forest, city).

SHOTS
- hero, collage, reveal (the sheet rips open over what was hidden): cast with acts.
- flow: who passes what to whom. "flow": {"stops": [{"name": label, "cast": cast id, or "kind": vault|contract|pool|bridge|mixer|exchange|wallet|bank}], "moves": [{"from": name, "to": name, "amount": exact words or "", "unit": coin such as BTC when coins move, "carrier": cast id when an object moves, "cue": exact words}]}. Two to four stops. Use the same name for the same holder all through the film.
- trend: one measured thing over time, drawn from the script's own amounts. Only where the scene says CAN BE A TREND. It needs nothing more than one cast member to stand beside it.
- scale: two amounts side by side. "scale": [{"cast": id, "amount": exact words}, {...}].
- multiply: one thing becomes so many they bury the table. First cast member is the thing; add a tag.
- route: a journey on a map. "route": {"stops": [place names], "carrier": cast id}.
- document: a page in the script's own words. "document": {"line": up to twelve exact words, "ring": exact words inside it}. At most one in the film.
- overview: pulls back over everything so far; no cast. Only as the last scene.
%s
MOVEMENTS (verb: what is seen)
%s

Reply with one JSON object only: {"thread": {"id": cast id, "pays_off": "..."}, "scenes": [...]}""" % (number_stage.BRIEF + case_stage.BRIEF + life_stage.BRIEF,
    "\n".join(["alone: fly comes in through the air; drive rolls in; walk bobs along; fall drops off the table or onto `to`; sink goes under; rise comes up from below; shake jolts; spin turns like a card; rock sways; tip leans over and stays; open has a paper cover rolled back; break is torn in two; drain has banknotes stream out of it, to `to` if given; pile heaps up copies of it; cross_out is struck through",
               "between two: pass hands `what` to `to`; send throws `what` to `to`; take pulls `to` over to itself; join slide together; part slide apart; block stops `to`; wrap covers `to`; chase runs after `to`; circle goes round `to`"]))


def slug(subject, taken):
    """A picture's name says what it shows, so that it cannot be mistaken for its neighbour in the list."""
    words = [w for w in re.findall(r"[a-z0-9]+", subject.lower()) if w not in ("a", "an", "the", "of", "in", "on", "at", "with", "and", "its", "his", "her", "one", "pair", "present", "day", "seen", "from")]
    n = 4
    while (s := "-".join(words[:n])) in taken and n < len(words): n += 1
    return s if s not in taken else f"{s}-{len(taken)}"


def catalogue(library, props, fits, year, real):
    """Every picture there is for these years, one line each: people and hands first, since they can act."""
    out = {}; rows = []
    for k, e in library.items():
        if fits(e["era"]): rows.append((not e.get("who"), not e.get("moves") or k in FAINT, e["subject"], (f" | can be: {', '.join(e['who'])}" if e.get("who") else "") + (f" | gesture: {'; '.join(e['moves'])}" if e.get("moves") and not e.get("outcomes") and k not in FAINT else "") + (f" | outcomes: {', '.join(e['outcomes'])}" if e.get("outcomes") else ""), {"who": bool(e.get("who")), "art": {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}, "entry": e}))
    for a, b, subject, more, item in sorted(rows, key=lambda x: x[:2]): k = slug(subject, out); out[k] = {"line": f"{k}: {subject}{more}", **item}
    for art in real: k = slug("photo " + art["of"], out); out[k] = {"line": f"{k}: real photo of {art['of']}" + (" (flat photo)" if art["art"].get("kind") == "print" else ""), "who": False, "real": art["of"], "art": art["art"], "entry": {}}
    for p in props:
        if p["from"] <= year <= p["to"]: k = slug(p["subject"], out); out[k] = {"line": k if k.replace("-", " ") in p["subject"] else f"{k}: {p['subject']}", "who": False, "art": {"archive": p["archive"], "subject": p["subject"], "medium": "photo", "kind": "cutout"}, "entry": {}}
    return out


def brief(parts, reading, shelf, missing, look, script, ready={}):
    """What the director is given to work from."""
    out, sized, fit = [], {}, set(); nlp = look.r.nlp; same = lambda art: next((k for k, x in shelf.items() if any(x["art"].get(q) and x["art"].get(q) == art.get(q) for q in ("library", "archive", "person"))), None)
    for i, text in enumerate(parts, 1):
        if i in ready: out.append(f'{i}. "{text}"\n   ALREADY BUILT as {ready[i][0]}. Give only n, changes, mood and, if it stands somewhere, ground.'); continue
        out.append(f'{i}. "{text}"'); has, none, shows = [], [], reading.of(text, "shows")
        for s in shows:
            art = look.meant_by(s, script, text); k = art and (same(art) or slug(art["subject"].split(":")[0], shelf))
            if k: shelf.setdefault(k, {"line": f"{k}: photo of {art['subject'].split(':')[0]}" + (" (flat photo)" if art.get("kind") == "print" else ""), "who": False, "art": art, "entry": {}}); has.append(f"{s['words']}: {k}"); fit.add(k)
            else: none.append(s["words"])
        cast = sorted(((plays(x, nlp(text), shows, nlp), k) for k, x in shelf.items() if x["who"] or x["entry"].get("who")), reverse=True)[:3]; cast = [k for n, k in cast if n >= 1.5]; fit |= set(cast)
        if reading.of(text, "payments"): fit |= {k for k, x in shelf.items() if {"pay", "give", "offer"} & set(x["entry"].get("does", ()))}
        has = "; ".join(has + ([f"people and hands: {', '.join(cast)}"] if cast else [])); tail = (f"   FITS: {has}" if has else "   NOTHING FITS: use what an earlier scene had, or a document") + (f". No picture of: {', '.join(none)}" if none and has else ""); means = [f"{s['words']} = {s['is']}" for s in reading.of(text, "shows")]
        if means: out.append("   " + "; ".join(means))
        said = number_stage.said(text)
        if said: tail = tail.replace("use what an earlier scene had, or a document", "use a number scene, what an earlier scene had, or a document") + "\n   AMOUNTS: " + "; ".join(said)
        if could := case_stage.hints(text): tail += "\n   COULD BE: " + ", ".join(could)
        out.append(tail); paid = [f"{p['from']} -> {p['to']}" + (f" ({p['amount']})" if p.get("amount") else "") for p in reading.of(text, "payments")]
        if paid: out.append("   PASSES: " + "; ".join(paid))
        for v in reading.of(text, "values"):
            k = v["of"].lower(); sized[k] = sized.get(k, 0) + 1
            if sized[k] == 2: out.append(f"   CAN BE A TREND: {v['of']}")
    return life_stage.told(look.story) + "SCENES\n" + "\n".join(out) + "\n\n" + (f"NO PHOTO EXISTS OF: {', '.join(missing)}. Hands or a drawn figure play them, cued on what they do.\n\n" if missing else "") + "PICTURES\n" + "\n".join(x["line"] for k, x in shelf.items() if k in fit or x.get("real"))


def find(text, words, start=0):
    if not isinstance(words, str) or not words.strip(): return -1
    m = re.compile(rf"(?<!\w){re.escape(words.strip().rstrip('.,;:!?'))}(?!\w)", re.I).search(text, start); return m.start() if m else -1


def cut(lines, nlp, least=7, most=16):
    """The script in scenes: whole short sentences, and long ones parted where a clause ends. Together they are the script, word for word."""
    parts = []
    for line in lines:
        doc = nlp(line); size = lambda a, z: len(line[a:z].split()); at = [0]
        turns = [t.left_edge.idx if t.dep_ in ("advcl", "relcl") else t.idx for t in doc if t.i and (t.dep_ == "cc" and any(c.dep_ == "conj" and c.pos_ in ("VERB", "AUX") for c in t.head.children) and t.head.pos_ in ("VERB", "AUX") or t.dep_ in ("advcl", "relcl", "conj") and t.pos_ in ("VERB", "AUX") and t.left_edge.i and doc[t.left_edge.i - 1].text in (",", ";", ":"))]
        turns = sorted({x for x in turns if x} | {m.end() for m in re.finditer(r"[;:] |—(?=\w)|(?<!\d)–(?=\w)|(?<=\d)–(?=[^\W\d])(?!present|now|today)", line)}); commas = [m.end() for m in re.finditer(r", (?!\d{4})", line)]
        late = [t.left_edge.idx for t in doc if t.dep_ == "relcl" and t.left_edge.lower_ in ("who", "which", "where", "that")]
        for more, room in ((turns, most), (commas, most), (late, most + 4)):
            while True:   # two sums are two things to show
                ends = [*at, len(line)]; long = next(((a, z) for a, z in zip(ends, ends[1:]) if size(a, z) > room), None)
                fit = long and [x for x in more if long[0] < x < long[1] and size(long[0], x) >= least and size(x, long[1]) >= least and x not in at]
                if not fit: break
                at = sorted([*at, min(fit, key=lambda x: abs(size(long[0], x) - size(x, long[1])))])
        from script_plan import figures
        sums = [f["at"] for f in figures(line) if f["cur"]]
        for a, z in list(zip(at, [*at[1:], len(line)])):
            mine = [x for x in sums if a <= x < z]; fit = [x for x in commas if len(mine) > 1 and mine[0] < x <= mine[-1] and size(a, x) >= least and size(x, z) >= least - 1]
            if fit: at = sorted([*at, fit[-1]])
        parts += [line[a:z].strip() for a, z in zip(at, [*at[1:], len(line)])]
    out = []
    for p in parts:
        if out and (len(p.split()) < least - 1 or len(out[-1].split()) < least - 1) and len((out[-1] + " " + p).split()) <= most + 4: out[-1] += " " + p
        else: out.append(p)
    return out




class Staging:
    """Turns a direction into a scene plan, and says in plain words what is wrong with it. `wrong` maps a scene's number to what must change there."""
    def __init__(self, direction, texts, script, reading, shelf, people, show, look):
        self.said, self.script, self.reading, self.shelf, self.people, self.show = direction, script, reading, shelf, people, show; self.look = look; self.texts = texts
        self.charts, self.counted, self.tried = {}, {}, []; self.settings = self.places(texts)
        self.asked = {}; self.laid = {}   # which pictures each scene really held; a name may mean another picture later
        self.wrong, self.first, self.pics, self.names, self.holds, self.beats = {}, {}, {}, {}, {}, []
        given = {s.get("n"): s for s in direction.get("scenes") or [] if isinstance(s, dict)}; reading.drawn = {}
        for i, text in enumerate(texts, 1):
            if i not in given: self.no(i, "this scene was not directed")
            self.beats.append(self.scene(i, given.get(i, {"shot": "collage"}), text)); self.laid[i] = {self.pics.get(a["id"]) for a in self.beats[-1]["assets"]}
        self.whole()

    def places(self, texts):
        """Where the story happens and what is done there, as far as it can be seen."""
        if not hasattr(self.look, "settings"):
            found = [self.better(t, s["words"]) for t in texts for s in self.reading.of(t, "shows") if s["sort"] == "place"]; self.look.settings = list(dict.fromkeys(k for k in found if k))
        return self.look.settings

    def no(self, i, why): self.wrong.setdefault(i, []).append(why)

    def cue(self, i, text, x, of):
        words = x.get("cue")
        if find(text, words) < 0: self.no(i, f"the cue \"{words}\" for {of} is not in this scene's words"); return None
        at = find(text, words); return " ".join(text[at:at + len(words.strip())].split()[:4]).strip(".,;:!?")

    def fits(self, text, cue, item):
        """Whether an object is what the words mean where it lands. People and hands are chosen for what they do, so they are not asked."""
        nlp = self.look.r.nlp
        if item.get("real"): return True
        if item["who"] or item["entry"].get("who"):
            at = find(text, cue); shows = self.reading.of(text, "shows"); near = [s for s in shows if s["at"] <= at < s["at"] + len(s["words"]) or at <= s["at"] < at + len(cue)]; paid = any(find(text, p["words"]) >= 0 for p in self.reading.of(text, "payments")); done = set(item["entry"].get("does", ()))
            return paid and bool(done & {"pay", "give", "offer", "deposit"}) or plays(item, nlp(text), [{"words": cue, "sort": "crowd"}, *(near or [s for s in shows if s["sort"] in ("person", "crowd")])] if near or not set(cue.split()) & {w for p in self.people for w in p.split()} else [s for s in shows if s["sort"] in ("person", "crowd")], nlp) >= 1.5
        if item["entry"].get("moves") and not item["entry"].get("outcomes"): return True
        lemmas = lambda s: {t.lemma_.lower() for t in nlp(s) if t.pos_ in ("NOUN", "PROPN", "VERB", "ADJ")}; at = find(text, cue)
        near = [s for s in self.reading.of(text, "shows") if s["at"] <= at < s["at"] + len(s["words"]) or at <= s["at"] < at + len(cue)]
        prop = next((p for p in self.look.props if p["archive"] == item["art"].get("archive")), {}); held = lemmas(item["art"]["subject"]) | set(prop.get("for", ())) | set(item["entry"].get("does", ())) | {w for x in item["entry"].get("with", ()) for w in x.split()}
        for s in near:   # any card is not a gift card
            kinds = [t.lemma_.lower() for t in nlp(re.sub(r"^(?:an?|the|some) ", "", s.get("object") or "")) if t.dep_ == "compound" or t.pos_ == "ADJ" and t.lemma_.lower() == "gift"]
            if kinds and kinds[-1] not in held and any(t.head.pos_ in ("NOUN", "PROPN") and t.head.lemma_.lower() in held for t in nlp(s.get("object") or "") if t.dep_ in ("compound", "amod")): return False
        from script_plan import COIN_WORDS
        asked = lemmas(cue) | {w for s in near for w in lemmas(f"{s.get('object') or ''}. {re.split(r' (?:used|that|who|which|where|to|from|for|behind|by) ', s.get('is') or '')[0]}")}; crypto = asked & {*COIN_WORDS, "crypto", "cryptocurrency", "blockchain"} or re.search(r"\b(?:coins?|tokens?)\b", cue, re.I) and set(COIN_WORDS) & {w.lower() for w in re.findall(r"\w+", self.script)} and not any("metal" in (s.get("is") or "") or "gold" in s["words"].lower() for s in near)
        if crypto and "coin" in held and item["art"].get("archive") or any(self.digital_coin(s) for s in near) and not CRYPTO.search(item["art"]["subject"]): return False   # nobody mined these out of metal, and a laptop is not what is inside it
        asked |= {"coin", "cryptocurrency"} if crypto else set()
        return bool(held & asked) or any(self.fitting(text, s) == item["art"].get("archive") for s in near)

    def fitting(self, text, s): return (self.meaning(s, text) or {}).get("archive", "")

    def meaning(self, s, text):
        known = self.look.__dict__.setdefault("meanings", {}); key = (s["words"], s.get("object"), text)
        if key not in known:
            art = self.look.meant_by(s, self.script, text); wrong = self.digital_coin(s) and art and not CRYPTO.search(art["subject"])
            if wrong: self.look.lacks.setdefault(s["words"], "nothing here shows digital coins; a computer or a metal coin is another thing")
            known[key] = None if wrong else art
        return known[key]

    def digital_coin(self, s):
        """Whether these words are money that only exists as numbers."""
        from script_plan import COIN_WORDS
        said = {w.lower() for w in re.findall(r"[A-Za-z]+", s["words"])}; told = {w.lower() for w in re.findall(r"[A-Za-z]+", self.script)}
        if re.search(r"\b(?:wallets?|exchanges?|accounts?|address(?:es)?|keys?|platforms?|apps?|websites?)$", re.split(r" (?:of|in|on|at|with|for|holding|from|inside|behind|by|to|held|kept|stored|locked|taken|stolen|moved|sent|that|which)\b", s["words"])[0].strip(), re.I): return False   # where it is kept is not the money
        return s["sort"] == "digital" and bool(said & {*COIN_WORDS, "crypto", "cryptocurrency"} or said & {"coin", "coins", "token", "tokens"} and told & {*COIN_WORDS, "crypto", "cryptocurrency", "blockchain"})

    def speaking_of(self, i, text):
        """Whoever this scene is about and has a photograph: by name, or as he or she. With the word it is said on."""
        for p in self.people:
            m = re.search(rf"\b{re.escape(p.split()[-1])}\b", text)
            if m and self.portrait(p): return p, m[0]
        m = re.search(r"\b(?:he|she|his|her)\b", text, re.I); before = self.script[:max(0, self.script.find(text))]; last = max(((before.rfind(p.split()[-1]), p) for p in self.people), default=(-1, None))
        if m and last[0] >= 0 and self.portrait(last[1]): return last[1], m[0]
        line = self.line_of(text); first = next((p for p in self.people if re.match(rf"(?:\w+ ){{0,6}}{re.escape(p.split()[-1])}\b", line) or re.search(rf"\b(?:he|she)\b", line)), None) if line != text and re.match(r"(?:that|who|which|and)\b", text) else None
        verb = first and next((t for t in self.look.r.nlp(text) if t.pos_ == "VERB"), None)
        return (first, verb.text) if verb is not None and first and self.portrait(first) else None

    def rooted(self, pic): return self.look.read(self.shelf[pic]["art"]["subject"])[0] in ("hand", "monitor", "screen", "building", "book", "folder", "box", "mine", "field", "tower")

    def worn(self, i, text, pic):
        """Whether the same view of a place would now be on the table for a third scene running, though these words do not name it."""
        if pic not in self.settings or any(self.better(text, s["words"]) == pic for s in self.reading.of(text, "shows")): return False
        return all(pic in self.laid.get(n, ()) for n in (i - 1, i - 2))

    def recurs(self, pic):
        """Whether the story comes back to this thing in at least three scenes, so that it may stay when the words move on."""
        prop = next((p for p in self.look.props if p["archive"] == self.shelf[pic]["art"].get("archive")), None); means = set(prop["for"][:1]) | {self.look.read(prop["subject"])[0]} if prop else {self.look.read(self.shelf[pic]["art"]["subject"].split(":")[0])[0]}
        lines = {e["line"] for e in self.reading.entries}; return sum(any(t.lemma_.lower() in means for t in self.look.r.nlp(l)) for l in lines) >= 3

    def shelf_of_thread(self):
        t = re.sub(r"\W+", "-", str((self.said.get("thread") or {}).get("id") or "").lower()).strip("-")[:24]; return self.pics.get(t)

    def line_of(self, text): return next((e["line"] for e, _ in self.reading.within(text)), text)

    def stays(self, i, text, cue, pic):
        """Whether it is still there: the place the story is in, or what the same sentence has just shown. Never on a word that names something else."""
        if any(find(text, cue) in range(s["at"], s["at"] + len(s["words"])) for s in self.reading.of(text, "shows")) and pic not in self.settings: return False
        if BROKE.search(cue) and "empty" in (self.shelf[pic]["entry"].get("outcomes") or {}): return True   # an empty purse
        if FLOWN.search(cue) and CRAFT.search(self.shelf[pic]["art"]["subject"]): return True
        if pic == self.shelf_of_thread() or self.shelf[pic]["who"] and re.fullmatch(CRIME, cue): return True
        if i > 1 and not self.shelf[pic]["who"] and not self.shelf[pic]["entry"] and pic in self.laid.get(i - 1, ()) and (self.recurs(pic) or self.line_of(self.beats[i - 2]["narration"]) == self.line_of(text)): return True   # the thing the scene before was about has not gone away
        line = self.line_of(text); return pic in self.settings or any(self.pics.get(a["id"]) == pic for b in self.beats for a in b["assets"] if self.line_of(b["narration"]) == line) or any(self.better(line, s["words"]) == pic for e, start in self.reading.within(text) for s in e["shows"] if start + self.reading.find(e["line"], s["words"]) < len(text))

    def drop(self, text): return self.reading.drop(text)

    def better(self, text, cue):
        """The picture the free code would have put there itself, by its name on the shelf."""
        at = find(text, cue); s = next((s for s in self.reading.of(text, "shows") if s["at"] <= at < s["at"] + len(s["words"]) or at <= s["at"] < at + len(cue)), None)
        art = s and self.meaning(s, text); key = art and (art.get("library") or art.get("archive") or art.get("person"))
        if not key: return None
        k = next((k for k, x in self.shelf.items() if key in (x["art"].get("library"), x["art"].get("archive"), x["art"].get("person"))), None) or slug(art["subject"], self.shelf)
        self.shelf.setdefault(k, {"line": f"{k}: {art['subject']}", "who": False, "art": art, "entry": {}}); return k

    def portrait(self, name): return next((k for k, x in self.shelf.items() if x.get("real") and x["art"].get("person") and x["real"].split()[-1].lower() == name.split()[-1].lower()), None)

    def money(self, text, words):
        """An amount the scene really says: how much, in what, and how it is written."""
        at = find(text, words)
        if at < 0: return None
        f = self.reading.figure(text, at, len(words)); return f

    def scene(self, i, s, text):
        b = {"id": f"b{i}", "narration": text, "assets": [], "shot": s.get("shot"), "mood": s.get("mood") if s.get("mood") in MOODS else "calm", "visual_intent": str(s.get("changes") or "")[:160]}
        chart = self.reading.chart(text, self.script) or self.reading.drop(text)
        if b["shot"] not in SHOTS: self.no(i, f"\"{b['shot']}\" is not a shot"); b["shot"] = "collage"
        here, dried = {}, {}
        for c in [c for c in s.get("cast") or [] if isinstance(c, dict) and c.get("id")][:4]:
            name = re.sub(r"\W+", "-", str(c["id"]).lower()).strip("-")[:24]; pic = c.get("pic") or self.pics.get(name); cue = self.cue(i, text, c, name)
            if pic not in self.shelf: self.no(i, f"{name}: \"{pic}\" is not in PICTURES" if pic else f"{name} has not appeared before, so it needs a \"pic\""); continue
            if cue is None or name in here: continue
            named = next((p for p in self.people if p.split()[-1].lower() in cue.lower().split()), None)
            if named and self.portrait(named) and not self.shelf[pic].get("real"): pic = self.portrait(named)   # there is a photograph of him, so nobody plays him
            if not self.fits(text, cue, self.shelf[pic]) and not self.stays(i, text, cue, pic):
                other = self.better(text, cue)
                if not other: self.no(i, f"{name}: {pic} is not what \"{cue}\" means here; show who does it instead"); continue
                pic = other
            if self.shelf[pic]["who"] and not self.shelf[pic].get("real"):   # somebody else on the shelf may play it far better
                doc, shows = self.look.r.nlp(text), [q for q in self.reading.of(text, "shows") if find(text, cue) in range(q["at"], q["at"] + len(q["words"]))]; score = lambda k: plays(self.shelf[k], doc, shows, self.look.r.nlp)
                best = max((k for k, x in self.shelf.items() if x["who"] and not x.get("real")), key=score) if shows else pic
                if score(best) >= score(pic) + 1: pic = best
            if pic in [self.pics[k] for k in here]: continue
            item = self.shelf[pic]; art = dict(item["art"]); entry = item["entry"]; hit = next((p for p in self.people if p.split()[-1].lower() in cue.lower().split()), None)
            if item.get("real") and hit and hit.split()[-1].lower() not in item["real"].lower(): self.no(i, f"{name} shows {item['real']}, not {hit}")
            if hit and not item.get("real") and (item["who"] or entry.get("moves")) and (did := next((t for t in self.look.r.nlp(text) if t.pos_ == "VERB" and t.idx > find(text, cue) and t.dep_ != "amod"), None)) is not None: cue, hit = did.text, None   # hands may do what he did, never carry his name
            if hit and not item.get("real") and (item["who"] or entry.get("moves")): self.no(i, f"{name} is a stranger and must not land on the name {hit}; cue it on what is done")
            if self.first.get(pic) and (name in self.pics or pic in self.pics.values()) and not c.get("outcome") and not (entry.get("outcomes") and BROKE.search(text)): a = {"id": name, "cue": cue, "role": "support", "same_as": self.first[pic]}
            else:
                a = {"id": name, "cue": cue, "role": "support", **art}
                if entry.get("outcomes"):
                    dry = BROKE.search(text); how = next(x for x in ("empty", "emptied", "spent") if x in entry["outcomes"]) if dry and {"empty", "emptied", "spent"} & set(entry["outcomes"]) else c.get("outcome") or "full"; c = {**c, "done_on": c.get("done_on") or dry and dry[0]}
                    if dry and how in entry["outcomes"]: how = max((k for k, v in entry["outcomes"].items() if v[-1:] == entry["outcomes"][how][-1:]), key=lambda k: len(entry["outcomes"][k])); dried[name] = dry[0]   # the money is seen before it goes
                    if how in entry["outcomes"]: a.update(poses=list(entry["outcomes"][how]), poses_play="once"); self.first.pop(pic, None)   # from here on it is seen as this scene leaves it
                    elif how: self.no(i, f"{name} has no outcome \"{how}\"")
                elif entry.get("moves"): a["poses"] = list(entry["moves"]); a.update({"poses_play": "once"} if art.get("library") in ONCE else {})
                if art.get("library") in ONCE[2:] and (halt := next((t for t in self.look.r.nlp(text) if t.pos_ == "VERB" and t.lemma_.lower() in entry["does"]), None)) is not None: a["poses_cue"] = halt.text
                if a.get("poses_play") and c.get("done_on") and find(text, c["done_on"]) > find(text, cue): a["poses_cue"] = c["done_on"].strip(".,;:!?")
            if c.get("motion") in ("buzz", "ride", "spin"): a["motion"] = c["motion"]
            self.pics[name] = pic; here[name] = a
        for p in self.people:   # whoever the words name and has a photograph is seen
            m = re.search(rf"\b{re.escape(p.split()[-1])}\b", text); k = self.portrait(p)
            if m and k and len(here) < 3 and k not in [self.pics[x] for x in here]: name = re.sub(r"\W+", "-", p.split()[-1].lower()); here[name] = {"id": name, "cue": m[0], "role": "support", **({"same_as": self.first[k]} if self.first.get(k) else self.shelf[k]["art"])}; self.pics[name] = k
        b["assets"] = sorted(here.values(), key=lambda a: find(text, a["cue"]))
        if b["assets"]: b["assets"][0]["role"] = "hero"
        acts = []
        for x in [x for x in s.get("act") or [] if isinstance(x, dict)][:3]:
            v, a, z = x.get("verb"), re.sub(r"\W+", "-", str(x.get("from") or "").lower()).strip("-")[:24], re.sub(r"\W+", "-", str(x.get("to") or "").lower()).strip("-")[:24]; cue = self.cue(i, text, x, f"the movement {v}")
            if v not in LIBRARY_ACTS: self.no(i, f"\"{v}\" is not a movement"); continue
            if a not in here or v in BETWEEN and (z not in here or z == a): self.no(i, f"{v} needs {'two different' if v in BETWEEN else 'a'} cast member{'s' if v in BETWEEN else ''} of this scene"); continue
            if v in GOES and self.shelf[self.pics[a]]["art"].get("kind") == "print": self.no(i, f"{a} is a flat photo and cannot {v}"); continue
            if v in GOES and self.rooted(self.pics[a]): self.no(i, f"{a} has neither legs nor wheels and cannot {v}"); continue
            if cue is None: continue
            if v == "cross_out" and self.somebody(a) and not CLEARED.search(text): continue   # what they thought was wrong, and not they
            what = x.get("what"); acts.append({"verb": v, "from": a, **({"to": z} if z in here and z != a else {}), **({"what": what} if v in ("pass", "send") and (what == "money" or what in here and what not in (a, z)) else {}), "cue": cue})
        for k, w in dried.items():   # it is there before the word, full, and has time to empty
            if k not in here: continue
            doc = self.look.r.nlp(text); at = find(text, w); owner = next((q for q in doc if q.idx < find(text, here[k]["cue"]) and q.pos_ in ("PROPN", "NOUN") and text.find(q.text) == q.idx and not any(set(q.text.lower().split()) & set(x["cue"].lower().split()) for x in here.values())), None)
            if owner is not None: dried[k] = next((w for w in re.findall(r"[\w$'-]+", here[k]["cue"]) if len(w) > 2 and w.lower() not in ("the", "his", "her", "its", "their") and find(text, w) >= find(text, here[k]["cue"])), here[k]["cue"])
            self.asked[i, k] = here[k]["cue"]   # what it was put there for
            if owner is not None: here[k]["cue"] = text[owner.idx:].split()[0].strip(".,;:!?")
            late = next((q for q in doc if q.idx > at + len(w) and q.pos_ in ("NOUN", "ADV", "VERB", "ADJ") and text.find(q.text) == q.idx), None)
            if len(text[:at].split()) < 6 and late is not None: here[k]["poses_cue"] = late.text
        b["assets"] = sorted(here.values(), key=lambda a: find(text, a["cue"]))
        moved = {a["from"] for a in acts if a["verb"] in ("pass", "send") and a.get("to")}   # what is emptied into something else is seen going there
        acts = [a for a in acts if a["from"] not in dried or a["from"] in moved] + [{"verb": "drain", "from": k, "cue": w} for k, w in dried.items() if k in here and k not in moved]
        for a in acts:   # what is still being looked for has not been found
            if a["verb"] in ("take", "join", "open") and a.get("to") and number_stage.SOUGHT.search(a["cue"]) and self.shelf[self.pics[a["from"]]]["art"].get("kind") != "print" and not self.rooted(self.pics[a["from"]]): a["verb"] = "chase"
        if acts: b["act"] = acts[-3:]
        t = s.get("tag")
        if isinstance(t, dict) and t.get("words"):
            if find(text, t["words"]) < 0 or len(t["words"].split()) > 6: self.no(i, f"the tag \"{t['words']}\" must be a few exact words of this scene")
            else: b["headline"] = {"text": re.sub(r"\s+(?:percent|per cent)\b", "%", t["words"].strip(".,;:!?"), flags=re.I).upper(), "cue": t["words"].strip(".,;:!?"), "style": "stamp" if t.get("style") == "stamp" else "torn"}
        if s.get("ground") in GROUNDS: b["ground"] = s["ground"]
        if chosen := number_stage.setting(text, s.get("setting")): b["settings"] = chosen
        if (b.get("settings") or {}).get("weather") and "ground" not in b and b["shot"] not in LAID: b["ground"] = "night" if b["settings"].get("hour") == "night" else "sky"   # weather needs open air
        if self.look.story.ordinary and b["shot"] not in life_stage.SHOTS | number_stage.SHOTS: self.no(i, f"{b['shot']} shows a picture of something else; let the people, animals and things of this story act it out, in \"life\"")
        special = self.on_number if b["shot"] in number_stage.SHOTS else self.on_case if b["shot"] in case_stage.SHOTS else self.on_life if b["shot"] in life_stage.SHOTS else getattr(self, "on_" + b["shot"], None)
        self.chart = self.charts[i] = chart
        if special and special(i, s, text, b, here) is False: b["shot"] = "collage" if len(here) > 1 else "hero"
        if b["shot"] in ("hero", "collage", "reveal", "flow", "multiply") and "headline" not in b:   # a sum the words give and nothing shows is laid down as they give it
            shown = json.dumps(b.get("flow", "")); from script_plan import figures
            f = next((m for m in re.finditer(r"\b\d[\d.,]*(?: to \d[\d.,]*)? ?(?:%|percent|per cent)", text)), None); g = next((f for f in figures(text) if (f["unit"] == "money" or f["n"] >= 100 and not re.search(r"[A-Za-z]/$", text[:f["at"]])) and f["display"] not in shown), None)
            words = f[0] if f else g and g["cue"]
            if words: b["headline"] = {"text": re.sub(r"\s+(?:percent|per cent)\b", "%", words, flags=re.I).upper(), "cue": words, "style": "torn"}
        for a in b["assets"]:   # only what was really laid down can be come back to
            if a["id"] in here: self.first.setdefault(self.pics[a["id"]], f"b{i}/{a['id']}")
        return b

    def dry(self, text):
        """An account the money went through before, which these words say has nothing left."""
        m = re.search(r"\b(?:ran dry|runs? dry|was empty|were empty|was emptied|ran out|had nothing left|was drained)\b", text, re.I); before = text[:m.start()].lower() if m else ""
        k = m and next((k for k in self.names if set(re.findall(r"\w{5,}", k)) & set(re.findall(r"\w{5,}", re.split(r"[,;]", before.rstrip(" ,"))[-1]))), None)
        return (k, m[0]) if k else None

    def on_flow(self, i, s, text, b, here):
        if s.get("dry") and self.dry(text):
            k, cue = self.dry(text); old = next((q for v in reversed(self.beats) for q in v.get("flow", {}).get("nodes", []) if q["id"] == self.names[k]), {"id": self.names[k], "label": k.capitalize()})
            b["flow"] = {"nodes": [{**{x: old[x] for x in ("id", "label", "kind") if x in old}, "value": 0, "cue": cue, **({"unit": self.holds[k]["unit"]} if self.holds.get(k) else {})}], "edges": []}; b["assets"] = []; b.pop("act", None); return
        worth = s.get("worth")
        if isinstance(worth, dict):   # what something was said to be worth, heaped up where it can be seen
            m = self.money(text, worth.get("amount"))
            if not m: self.no(i, "the amount is not in this scene's words"); return False
            k = str(worth.get("of") or "Worth"); b["flow"] = {"nodes": [{"id": "worth-" + (re.sub(r"\W+", "-", k.lower()).strip("-")[:28] or str(i)), "label": k[:1].upper() + k[1:], "value": m["n"], "display": m["text"], "unit": "$" if m["u"].endswith("$") else m["u"], "cue": m["cue"], **({"asset": b["assets"][0]["id"]} if b["assets"] else {})}], "edges": []}
            b["assets"] = b["assets"][:1]; b.pop("act", None); b.pop("headline", None); return
        f = s.get("flow") if isinstance(s.get("flow"), dict) else {}; stops = [q for q in f.get("stops") or [] if isinstance(q, dict) and q.get("name")][:4]; by = {q["name"].lower(): q for q in stops}; nodes, edges = {}, []
        for q in stops:
            k = q["name"].lower(); face = re.sub(r"\W+", "-", str(q.get("cast") or "").lower()).strip("-")[:24]; nodes[k] = {"id": self.names.setdefault(k, "acct-" + (re.sub(r"\W+", "-", k).strip("-")[:28] or str(len(self.names)))), "label": q["name"][:1].upper() + q["name"][1:]}
            if face not in here: face = next((x for x in here if x in re.split(r"\W+", k) or k.rstrip("s") == x.rstrip("s") or x in k.replace(" ", "-")), "")
            if face in here: nodes[k]["asset"] = face
            stop = next((x for p in self.reading.of(text, "payments") for n, x in ((p["from"], p.get("from_kind")), (p["to"], p.get("to_kind"))) if x in KINDS and (n.lower() in k or k in n.lower())), None) or (q.get("kind") if q.get("kind") in KINDS else None)
            stop = stop or face not in here and next((o["kind"] for v in self.beats for o in v.get("flow", {}).get("nodes", []) if o["id"] == nodes[k]["id"] and o.get("kind")), None)   # it is what it was the last time
            if stop and not (face in here and self.shelf[self.pics[face]]["who"]): nodes[k].pop("asset", None); nodes[k]["kind"] = stop
        for e in [e for e in f.get("moves") or [] if isinstance(e, dict)][:4]:
            a, z, cue = str(e.get("from") or "").lower(), str(e.get("to") or "").lower(), self.cue(i, text, e, "the payment")
            if a not in by or z not in by or a == z: self.no(i, "each payment goes between two of the stops named in this scene"); continue
            if cue is None: continue
            row = {"from": nodes[a]["id"], "to": nodes[z]["id"], "cue": cue}; carrier = e.get("carrier"); carrier = None if carrier in {q.get("asset") for q in nodes.values()} else carrier; held = self.holds.get(a); read = next((p for p in self.reading.of(text, "payments") if p.get("amount") and p["from"].lower() == a and p["to"].lower() == z), None); unit = str(e.get("unit") or "").upper()
            if carrier in here and not held and not read: row.update(value=1, carrier=carrier); edges.append(row); continue
            e = {**e, "amount": e.get("amount") or read and read["amount"] or ""}; m = self.money(text, e["amount"]) if e["amount"] else None
            if e.get("amount") and not m: self.no(i, f"the amount \"{e['amount']}\" is not in this scene's words")
            if held and m and m["u"] != held["unit"]: row.update(unit=held["unit"], display=m["text"]); paid = held["unit"]   # what leaves is what they held; its worth is only said
            elif m: row.update(value=m["n"], unit="$" if m["u"].endswith("$") else m["u"], display=self.show(m["n"], m["u"])); paid = m["u"]
            else: paid = held["unit"] if held else re.fullmatch(r"[A-Z]{2,5}", unit) and unit
            if paid: row.setdefault("unit", paid); self.holds[z] = {"unit": paid}
            edges.append(row)
        if not edges: self.no(i, "a flow needs a payment or something carried from one stop to another"); return False
        used = {e[k] for e in edges for k in ("from", "to")}
        for q in nodes.values():
            mine = [e for e in edges if q["id"] in (e["from"], e["to"]) and "value" in e and "carrier" not in e]
            if mine and all("value" in e for e in edges):
                top = max(sum(e["value"] for e in mine if e[k] == q["id"]) for k in ("from", "to")); q.update(value=top, display=mine[0]["display"] if len(mine) == 1 or top == mine[0]["value"] else self.show(top, mine[0]["unit"]), **({"unit": mine[0]["unit"]} if mine[0]["unit"] != "$" else {}))
        if any("value" not in e for e in edges) and any("value" in e for e in edges):
            for e in edges: e.pop("value", None)
        b["flow"] = {"nodes": [q for q in nodes.values() if q["id"] in used], "edges": edges}; keep = {q.get("asset") for q in nodes.values()} | {e.get("carrier") for e in edges}; b["assets"] = [a for a in b["assets"] if a["id"] in keep]; b.pop("act", None)

    def on_trend(self, i, s, text, b, here):
        if not self.chart: self.no(i, "nothing here was measured before, so there is no trend to draw"); return False
        b["trend"] = self.chart; b["assets"] = b["assets"][:1]; b.pop("act", None); b.pop("headline", None)

    def on_number(self, i, s, text, b, here):
        made, wrong = number_stage.stage(text, b["shot"], s.get("numbers"))
        if wrong: self.no(i, wrong); return False
        self.counted[i] = s["numbers"]; b[b["shot"]] = made; b["assets"] = b["assets"][:1] if b["shot"] in number_stage.BESIDE else []; b.pop("act", None); b.pop("headline", None)

    def somebody(self, a): one = self.shelf.get(self.pics.get(a)) or {}; return bool(one.get("who") or (one.get("entry") or {}).get("who") or one.get("art", {}).get("person"))

    def on_case(self, i, s, text, b, here):
        shot = b["shot"]
        if DEATH.search(text) and shot not in case_stage.PLAIN: self.no(i, "a death is told here; lay out a record or show the place, and build no spectacle"); return False
        if sum(q["shot"] == shot for q in self.beats) >= (2 if shot in case_stage.OFTEN else 1): self.no(i, f"{shot} has been seen already; tell this one another way"); return False
        def places(t):
            import whereabouts
            return whereabouts.analyze_sentence(t)["places"]
        made, wrong = case_stage.stage(text, shot, s.get("case"), places)
        if wrong: self.no(i, wrong); return False
        for q in [q for q in made.values() if isinstance(q, dict) and str(q.get("label", "")).lower() in gather.PRONOUNS]:   # "him" is no name to put on a card
            if i > 1 and (n := gather.meant(self.look.r.nlp(self.texts[i - 2]))): q["label"] = case_stage.cased(n)
        self.counted[i] = [made, s["case"]]; b[shot] = made; b["assets"] = []; b.pop("act", None); b.pop("headline", None)
        if shot not in case_stage.STANDS and b.get("ground") in number_stage.PLACES: b.pop("ground")   # it lies on a table, wherever that is
        if shot == "board": b.setdefault("ground", "corkboard")
        if shot in case_stage.flow_stage.SHOTS: b["ground"] = case_stage.flow_stage.ground(shot, self.script, b.get("ground"))

    def on_life(self, i, s, text, b, here):
        import rise_sense
        shot, story = b["shot"], self.look.story
        if story.dies(i - 1) is not None and shot not in life_stage.GENTLE: self.no(i, "a death is told here; show the sky, a photograph, a letter or the empty rooms, and let nobody play it"); return False
        if not story.ordinary and rise_sense.standing(text): self.no(i, "this is only alleged, charged or denied, so paper figures must not act it out"); return False
        if sum(q["shot"] == shot for q in self.beats) >= life_stage.TIMES.get(shot, 1): self.no(i, f"{shot} has been seen already; tell this one another way"); return False
        made, wrong = life_stage.stage(text, shot, s.get("life"), story, i - 1)
        if wrong: self.no(i, wrong); return False
        self.counted[i] = [made, s["life"]]; b[shot] = made; b["assets"] = []; b.pop("act", None); b.pop("headline", None)
        if shot in life_stage.FLAT and b.get("ground") in number_stage.PLACES | life_stage.PLACES: b.pop("ground")
        elif shot not in life_stage.FLAT: b.setdefault("ground", story.ground(i - 1))
        if story.ordinary and b.get("ground"): b["ground"] = life_stage.dry(b["ground"], made, text)
        if story.ordinary and shot == "play": b["ground"] = life_stage.aboard(b.get("ground"), made)
        if story.ordinary: life_stage.carry_on(made, self.beats, story.texts, i - 1, text)
        if shot == "play" and story.ordinary: life_stage.stays_broken(made, self.beats, text)
        if shot == "heavens":   # the sky is out of doors, and turns on its own
            b["ground"] = life_stage.open_air(b["ground"]); b.pop("settings", None)
            if any(q["what"] == "storm" for q in made["skies"]): b["settings"] = {"weather": "storm"}

    def on_scale(self, i, s, text, b, here):
        two = [(x, self.money(text, x.get("amount"))) for x in s.get("scale") or [] if isinstance(x, dict)][:2]
        if len(two) < 2 or not all(m and x.get("cast") in here for x, m in two) or two[0][1]["u"] != two[1][1]["u"]: self.no(i, "a scale needs two amounts of the same money, said in this scene, each beside a cast member"); return False
        b["scale"] = {"items": [{"label": x["cast"].replace("-", " ").capitalize(), "value": m["n"], "display": m["text"], "cue": m["cue"], "asset_id": x["cast"]} for x, m in two]}; b.pop("act", None); b.pop("headline", None)

    def on_document(self, i, s, text, b, here):
        d = s.get("document") if isinstance(s.get("document"), dict) else {}; line, ring = str(d.get("line") or "").strip(" .,;:"), str(d.get("ring") or "").strip(" .,;:")
        if find(text, line) < 0 or find(line, ring) < 0 or len(line.split()) > 14: self.no(i, "a document needs up to twelve exact words of this scene, and the words to ring inside them"); return False
        b["assets"] = b["assets"][:2]; b["assets"].append({"id": "record", "kind": "document", "medium": "photo", "role": "hero", "cue": " ".join(line.split()[:3]), "subject": "creased cream typed record lying flat, seen from above, with worn edges", "document": {"title": "", "lines": [line[:1].upper() + line[1:]], "key_line": ring, "key_cue": ring}})

    def on_route(self, i, s, text, b, here):
        import whereabouts
        r = s.get("route") if isinstance(s.get("route"), dict) else {}; known = {p["name"].lower(): p for p in whereabouts.analyze_sentence(self.script)["places"]}; stops = [(q, known.get(str(q).lower())) for q in r.get("stops") or []]
        if len(stops) < 2 or not all(p and find(text, q) >= 0 for q, p in stops): self.no(i, "a route needs two or more places on the map, each named in this scene"); return False
        b["route"] = {"stops": [{"place": p["name"], "lat": round(p["lat"], 3), "lon": round(p["lon"], 3), "cue": q} for q, p in stops], **({"carrier": r["carrier"]} if r.get("carrier") in here else {})}; b["assets"] = [a for a in b["assets"] if a["id"] == r.get("carrier")]; b.pop("act", None)

    def on_multiply(self, i, s, text, b, here):
        if not b["assets"]: self.no(i, "a multiply needs the thing there are so many of"); return False
        sums = self.look.figures(text); many = [a for a in b["assets"] if any(f["at"] < find(text, a["cue"]) + len(a["cue"]) and f["end"] > find(text, a["cue"]) for f in sums)]
        b["assets"] = (many or b["assets"])[:1]; b["assets"][0]["role"] = "hero"; b.pop("act", None)   # only what is counted is repeated, never who took it

    def on_overview(self, i, s, text, b, here): b["assets"] = []; b.pop("act", None)

    def whole(self):
        """What no scene shows on its own: standing still, saying the same thing twice, and showing what the words deny."""
        import rise_sense
        lone = lambda b: b["shot"] in ("hero", "collage", "reveal", "document") and len(b["assets"]) < 2
        for i, b in enumerate(self.beats, 1):
            before = self.beats[i - 2] if i > 1 else None; n = len(b["narration"].split()); cast = {self.pics.get(a["id"]) for a in b["assets"]}
            moves = b.get("act") or b.get("flow") or b.get("trend") or b.get("scale") or b.get("route") or b["shot"] in LAID or b["shot"] in ("multiply", "overview", "document", "reveal") or any(a.get("poses") for a in b["assets"])
            if not b["assets"] and b["shot"] in ("hero", "collage", "reveal"): self.no(i, "nobody and nothing is on the table")
            elif not moves: self.no(i, "nothing happens in this scene; give it an act that shows what changes")
            if b["shot"] in ("hero", "collage", "reveal"):
                for a in b["assets"]:
                    if drawn(self.shelf.get(self.pics.get(a["id"])) or {}) and a.get("library") != "bookkeeper-moving-costs" and not any(a["id"] in (x["from"], x.get("to")) and x.get("to") for x in b.get("act", [])): self.no(i, f"{a['id']} does nothing to anything; give them something to act on, and an act with a from and a to")
            on = [self.shelf.get(self.pics.get(a["id"])) or {} for a in b["assets"]]
            if len((b.get("trend") or {}).get("points", [])) == 1 and i < len(self.beats) and any(drawn(x) for x in on): self.no(i, "one price is no line yet; let whoever moved it act here, and draw the line in the next scene")
            if b["shot"] not in ("flow", "trend", "route", "overview", *LAID) and not DEATH.search(b["narration"]) and not any(drawn(x) or x.get("real") for x in on):
                for s in self.reading.of(b["narration"], "shows"):
                    if (s["sort"] == "crowd" or s["sort"] == "person" and not s.get("who")) and (one := cast_for(self, b["narration"], s)): self.no(i, f"{one} is just who \"{s['words']}\" are; show them doing it"); break
            for k in self.laid[i]:
                if k in self.shelf and self.worn(i, b["narration"], k): self.no(i, f"{k} has been on the table for two scenes already and these words do not name it; show something else")
            if lone(b) and n > (14 if b.get("act") else 12): self.no(i, f"one thing alone for {n} words; bring in who does it or what it is done to, or cut the scene")
            if before and cast and cast == {self.pics.get(a["id"]) for a in before["assets"]} and b["shot"] == before["shot"] and b.get("act") == before.get("act"): self.no(i, "the same picture as the scene before; show what is new")
            if i > 2 and len({q["shot"] for q in self.beats[i - 3:i]}) == 1 and not (b["shot"] == "play" and self.look.story.ordinary): self.no(i, f"three {b['shot']} scenes in a row; use another kind of shot")
            unsure = rise_sense.standing(b["narration"]) if not self.look.story.ordinary else None
            if b["shot"] in life_stage.SHOTS: continue   # its own words were gone through when it was staged
            dying = DEATH.search(b["narration"]) and any(s["sort"] == "person" for s in self.reading.of(b["narration"], "shows"))
            if unsure in ("alleged", "denied") and not dying and b["shot"] not in {"calendar", *case_stage.flow_stage.SAID} and (b.get("flow") or b.get("act") or b["shot"] in LAID): self.no(i, "this is only alleged or denied, so it must not be acted out; use a document or show who said it")
            if b.get("flow") and self.bought(b["narration"]): self.no(i, "the script never says who was paid; " + ("show what was paid against what was promised, with a tank" if number_stage.short(b["narration"]) else "show the money going to what it bought"))
            shown = json.dumps([b.get(k) for k in ("headline", "flow", "trend", "scale")] + [a.get("document") for a in b["assets"]] + [self.counted.get(i)], ensure_ascii=False).lower()
            for f in self.look.figures(b["narration"]):
                if f["cur"] and f["cue"].lower() not in shown and f["display"].lower() not in shown: self.no(i, f"{f['cue']} is said and never seen")
            for a in b.get("act", []):
                if a["verb"] != "cross_out" and re.search(rf"\b(?:never|not|didn't|neither|without)\b(?: \w+){{0,2}} ?{re.escape(a['cue'])}|^(?:never|not|without)\b", b["narration"] if not re.match(r"(?:never|not|without)\b", a["cue"], re.I) else a["cue"], re.I): self.no(i, f"\"{a['cue']}\" did not happen, so nothing may act it out")
            end = ENDS.search(b["narration"])
            if end and unsure is None and not dying and end[0].lower() not in shown and not any(b["narration"].lower().find(a["cue"].lower()) >= end.start() - 25 for a in [*b["assets"], *b.get("act", [])] if a.get("cue")): self.no(i, f"\"{end[0]}\" is how it ends for them, and nothing shows it")
            for p in self.reading.of(b["narration"], "payments"):
                if b["shot"] in LAID and p.get("amount") and p["amount"].lower() in shown: continue   # the amount paid is what is counted
                if b["shot"] in {*case_stage.MOVES, "web"} and (p["from"].lower() in shown or p["to"].lower() in shown): continue
                if not b.get("flow") and not any(a["verb"] in ("pass", "send", "take", "drain") for a in b.get("act", [])) and unsure is None: self.no(i, f"{p['from']} pays or hands over to {p['to']} here, and it is not shown; use a flow, or pass, send, take or drain")
            if dying:   # a real death is told, never played
                if any(self.shelf.get(self.pics.get(a["id"]), {}).get("who") or self.shelf.get(self.pics.get(a["id"]), {}).get("entry", {}).get("who") for a in b["assets"]): self.no(i, "nobody plays a person who died; show the place or the thing, or the words themselves")
                if any(a["verb"] in VIOLENT for a in b.get("act", [])): self.no(i, "a real death is never acted out")
                if SAID_BY.search(b["narration"]) and b["shot"] != "document": self.no(i, "the script only says who called it that; type those words, so nothing more is claimed")
        if sum(b["shot"] == "document" for b in self.beats) > max(1, -(-len(self.beats) // 6)): self.no(next(i for i, b in reversed(list(enumerate(self.beats, 1))) if b["shot"] == "document"), "a second page of words; act this one out")
        seen = [(self.pics.get(a["id"]), i) for i, b in enumerate(self.beats, 1) for a in b["assets"]]
        for pic in {p for p, _ in seen if p}:
            at = [i for p, i in seen if p == pic]
            if len(at) > 4 and len(at) > len(self.beats) / 2: self.no(at[-2], f"the same cut-out is in {len(at)} scenes; let someone or something else carry this one")
        thread = re.sub(r"\W+", "-", str((self.said.get("thread") or {}).get("id") or "").lower()).strip("-")[:24]; money = re.search(r"\b(?:coins?|bills?|notes|cash)\b", self.shelf.get(self.pics.get(thread), {}).get("line", "")); thread = thread if thread in self.pics else next((k for k in self.pics if k.split("-")[-1] == thread.split("-")[-1]), thread); at = [i for i, b in enumerate(self.beats, 1) if any(a["id"] == thread or self.pics.get(a["id"]) == self.pics.get(thread, "") for a in b["assets"]) or money and (b.get("flow") or b.get("trend") or b["shot"] in case_stage.MOVES)]; self.thread = {"id": thread, "scenes": at}
        named = {re.findall(r"\w+", a["cue"].lower())[-1] for b in self.beats for a in b["assets"] if self.pics.get(a["id"]) == self.pics.get(thread, "") and re.search(r"\w", a.get("cue") or "")}
        at = sorted({*at, *(i for i in self.counted if self.beats[i - 1]["shot"] in LAID and named & set(re.findall(r"\w+", self.beats[i - 1]["narration"].lower())))}); self.thread = {"id": thread, "scenes": at}   # a scene that counts the thing is about it
        sums = [i for i, b in enumerate(self.beats, 1) if b.get("flow") or b.get("trend") or b["shot"] in case_stage.MOVES]
        if (len(at) < 3 or at[-1] not in self.close()) and len(sums) > 2 and sums[-1] in self.close(): at = sums; self.thread = {"id": "the money", "scenes": at}   # the same money is followed from start to end
        proof = [i for i, b in enumerate(self.beats, 1) if b["shot"] in case_stage.flow_stage.SHOTS]
        if (len(at) < 3 or at[-1] not in self.close()) and len(proof) > 1: at = sorted({*proof, *([len(self.beats)] if len(proof) < 3 or proof[-1] not in self.close() else [])}); at = at if len(at) > 2 else [1, *at]; self.thread = {"id": "the evidence", "scenes": proof}   # what holds an inquiry together is what it finds
        lives = [i for i, b in enumerate(self.beats, 1) if b["shot"] in life_stage.SHOTS]
        if (len(at) < 3 or at[-1] not in self.close()) and len(lives) > 2 and (self.look.story.ordinary or lives[-1] in self.close()): at = lives; self.thread = {"id": "the people in it", "scenes": at}   # the same people carry it from start to end
        if len(self.beats) > 2 and (len(at) < 3 or at[-1] not in self.close()) and not (at is lives and self.look.story.ordinary): self.no(len(self.beats), f"the thread \"{thread}\" must be in at least three scenes and matter in the last one; it is in {at or 'none'}")

    def close(self):
        """The scenes of the last sentence: how the film ends."""
        last = self.line_of(self.beats[-1]["narration"]); return {i for i, b in enumerate(self.beats, 1) if i == len(self.beats) or self.line_of(b["narration"]) == last}

    def bought(self, text):
        """What a payment bought, when nobody says who was paid and the thing itself can be seen."""
        paid = self.reading.of(text, "payments")
        if len(paid) != 1 or paid[0].get("to_kind") or all(re.search(rf"\b{re.escape(w)}", self.script, re.I) for w in re.findall(r"\w+", paid[0]["to"])): return None
        return next((s for s in self.reading.of(text, "shows") if s["at"] > paid[0]["at"] and s["sort"] in ("place", "object") and self.better(text, s["words"])), None)

    def fill(self):
        """A scene left with nobody in it gets what its own words name, or else the words themselves."""
        from script_plan import paper, sentences, words_at
        for i, b in enumerate(self.beats, 1):
            if b["assets"] or b["shot"] not in ("hero", "collage", "reveal"): continue
            for s in self.reading.of(b["narration"], "shows"):
                k = len(b["assets"]) < 2 and self.better(b["narration"], s["words"])
                if k and k not in [self.pics.get(a["id"]) for a in b["assets"]]:
                    name = re.sub(r"\W+", "-", s["words"].lower()).strip("-")[:24]; self.pics[name] = k; b["assets"].append({"id": name, "cue": words_at(b["narration"], s["at"]), "role": "support", **({"same_as": self.first[k]} if self.first.get(k) and int(self.first[k][1:].split("/")[0]) < i else self.shelf[k]["art"])}); self.first.setdefault(k, f"b{i}/{name}")
            if b["assets"]: b["assets"][0]["role"] = "hero"; b["shot"] = "collage" if len(b["assets"]) > 1 else "hero"
            else: paper(b, b["narration"], b["narration"])

    def captions(self):
        """A true photograph of the kind of place it was, not of the place itself, says so the first time it is seen."""
        for b in self.beats:
            for a in b["assets"]:
                pic = self.pics.get(a["id"]); item = self.shelf.get(pic) or {}
                if not a.get("archive") or a.get("kind") != "print": continue
                craft = CRAFT.search(a["subject"])
                if item.get("real") and not (craft and re.match(r"an? ", a["subject"])): continue   # "a helicopter" is any helicopter
                what = re.split(r"[:,]", a["subject"])[0].strip(); what = re.sub(r"^(?:an?|the) ", "", what); what = what[:1].upper() + what[1:]
                if pic not in self.settings and not craft: continue
                line = self.line_of(b["narration"]); spots = [t.text for t in self.look.r.nlp(line).ents if t.label_ in ("GPE", "LOC", "FAC")] ; own = [s["words"] for e in self.reading.entries for s in e["shows"] if s["sort"] == "place"]
                land = self.look.wiki.country(a["archive"], self.look.r.wn) if hasattr(self.look.wiki, "country") else None
                sites = [m[0] for w in own for m in re.finditer(r"\b[A-Z][a-z]{2,}\b", w)]; named = next((s for s in [*(s for s in sites if s in line), *reversed(spots), *sites] if s and s != land), None)
                if craft: a["caption"] = f"Not the real {what.lower()}"[:32]
                else: a["caption"] = f"{what}{' in ' + land if land else ''}, not {named or 'the real place'}"
                if len(a["caption"]) > 32: a["caption"] = next((c for c in (f"{what}, not {named}" if named else "", f"Not {named}" if named else "") if c and len(c) <= 32), "Not the real place")

    def staff(self):
        """Whole drawn people do the work where a close-up of hands or a photograph of a machine stood for it, and ruin has somebody losing what is there."""
        cast = {k: x for k, x in self.shelf.items() if drawn(x)}
        for i, b in enumerate(self.beats):
            if b["shot"] not in ("hero", "collage", "reveal") or DEATH.search(b["narration"]) or any(self.pics.get(a["id"]) in cast for a in b["assets"]): continue
            for a in b["assets"]:
                x = self.shelf.get(self.pics.get(a["id"])) or {}; entry = x.get("entry") or {}
                if a.get("same_as") or a.get("person") or any(o.get("same_as") == f"{b['id']}/{a['id']}" for q in self.beats for o in q["assets"]): continue
                hands = re.match(r"(?:a|an|two) (?:\w+ )*hands?\b", a.get("subject", "")); doing = set(entry.get("does", ())) if hands else {self.look.r.wn.morphy(q.lower_, "v") or q.lemma_.lower() for q in self.look.r.nlp(a["cue"]) if q.pos_ == "VERB" or q.text.endswith("ing")} if a.get("kind") == "print" else set()
                many = bool(re.search(r"\btwo\b|handshake|shaking", a.get("subject", ""))); k = max(cast, key=lambda k: (len(doing & set(cast[k]["entry"].get("does", ()))), (cast[k]["entry"].get("count", 1) > 1) == many or not hands), default=None)
                if k is None or not doing & set(cast[k]["entry"].get("does", ())) or hands and (cast[k]["entry"].get("count", 1) > 1) != many: continue
                role, cue, name = a["role"], a["cue"], a["id"]; self.pics[name] = k; a.clear(); a.update({"id": name, "cue": cue, "role": role, **cast[k]["art"], "poses": list(cast[k]["entry"].get("moves", ()))}); b["act"] = [q for q in b.get("act", []) if q["from"] != name or q.get("to")]; break
            else:
                if not (lost := BROKE.search(b["narration"])) or not 0 < len(b["assets"]) < 3: continue
                k = next((k for k, x in cast.items() if {"ruin", "lose"} <= set(x["entry"].get("does", ()))), None); words = [t for t in self.look.r.nlp(b["narration"]) if t.pos_ in ("NOUN", "VERB", "ADJ", "ADV", "PROPN") and len(t.text) > 2 and b["narration"].find(t.text) == t.idx]; first = min(find(b["narration"], a["cue"]) for a in b["assets"]); free = [t for t in words if t.idx > first]
                gone = next((a for a in b["assets"] if a.get("same_as") and not any(q["from"] == a["id"] for q in b.get("act", []))), None)
                if k is None or gone is None or len(free) < 3: continue
                b["assets"].append({"id": "ruined", "cue": free[0].text, "role": "support", **cast[k]["art"], "poses": list(cast[k]["entry"].get("moves", ()))}); self.pics["ruined"] = k; gone["cue"] = free[1].text
                b["act"] = [*b.get("act", []), {"verb": "part", "from": "ruined", "to": gone["id"], "cue": free[-1].text}][-3:]; b["assets"].sort(key=lambda a: find(b["narration"], a["cue"])); b["shot"] = "collage"
            if not b.get("act"): b.pop("act", None)

    def pages(self):
        """How each scene is entered and what it lies on: the thing two scenes share stays while the page goes from under it, time jumps by calendar leaves, a blow tears the page away, and what flies has sky moving past it. Things keep clear of each other."""
        from stage_sense import LATER, PLACES, stands_in
        shares = lambda a, b: {x.get("same_as") or f"{b['id']}/{x['id']}" for x in a["assets"]}
        made = {f"{b['id']}/{a['id']}": a for b in self.beats for a in b["assets"]}; origin = lambda a: made.get(a.get("same_as"), a)
        for i, b in enumerate(self.beats):
            up = next((a for a in b["assets"] if CRAFT.search((whole := origin(a)).get("subject", "")) and not whole.get("person")), None); act = next((x for x in b.get("act", []) if up and x["from"] == up["id"] and x["verb"] in ("rise", "fly", "drive")), None)
            if act and FLOWN.search(b["narration"]) and origin(up).get("kind") == "cutout":   # alone in the air; a photograph loses its rotors when cut out, so it only rises
                for gone in b["assets"]:
                    if gone is up: continue
                    name, art = f"{b['id']}/{gone['id']}", {k: v for k, v in gone.items() if k not in ("id", "cue", "role")}; later = [(q["id"], a) for q in self.beats[i + 1:] for a in q["assets"] if a.get("same_as") == name]
                    for n, (at, a) in enumerate(later): a.pop("same_as"); a.update(art if not n else {"same_as": art.get("same_as") or f"{later[0][0]}/{later[0][1]['id']}"})
                act["verb"] = "fly"; act.pop("to", None); b["ground"] = "sky"; b["shot"] = "hero"; b["assets"] = [{**up, "role": "hero"}]; b["act"] = [act]
            elif b["shot"] in ("hero", "collage") and "act" in b and (lies := stands_in(self.look.r.nlp(b["narration"]))) in PLACES: b["ground"] = lies
            for x in b.get("act", []):   # one picture is not laid over another
                if x["verb"] == "block" and any(a["id"] == x.get("to") and origin(a).get("kind") == "print" for a in b["assets"]) and not (self.shelf.get(self.pics.get(x["from"])) or {}).get("who") and not drawn(self.shelf.get(self.pics.get(x["from"])) or {}): x["verb"] = "join"
            if not i: continue
            old = self.beats[i - 1]; was = old.get("transition"); text = b["narration"]; shared = shares(old, old) & {a.get("same_as") for a in b["assets"]}
            blow = b["shot"] in ("reveal", "flow") or BROKE.search(text) or any(x["verb"] in ("cross_out", "break", "drain", "topple") for x in b.get("act", []))
            fell = old["shot"] in ("rug", "cards", "balloon", "pyramid"); laid = b["shot"] in LAID
            ways = ("shatter", "tear", "cut") if fell or b["shot"] in ("seize", "burst") else ("drain", "cut", "tear") if any(x["verb"] == "drain" for x in old.get("act", [])) else ("flip", "turn", "cut") if laid and b["shot"] in number_stage.SHOTS | {"roll", "calendar", "globe"} else ("fold", "turn", "cut") if laid else ("tear", "cut", "turn") if blow else ("cut", "turn", "tear")
            b["transition"] = "later" if (LATER.match(text) or re.match(r"over the next\b", text, re.I)) and was != "later" else "carry" if shared and was != "carry" else next(k for k in ways if k != was)

    def plan(self, title):
        self.fill(); self.staff(); self.captions(); self.wonders = wonder(self.beats, self.look.r.nlp); self.loop = loop(self.beats, self.look.r.nlp); fallen(self.beats); self.pages(); self.torn = pieces(self.beats)
        for i, b in enumerate(self.beats): b["data_claims"] = []; b["narrative_role"] = "opening" if not i else "ending" if i == len(self.beats) - 1 else "development"
        return {"schema_version": "scene-plan-v1", "title": title, "topic_domain": "investigation", "source_type": "plain_script", "beats": self.beats}


def again(staging):
    """What the director is told when scenes are sent back."""
    return 'These scenes do not work. Send {"scenes": [...]} with only these scenes, put right; all the others stay as they are.\n' + "\n".join(f"- scene {i}: {'; '.join(w)}" for i, w in sorted(staging.wrong.items()))


SECOND = """Now watch your film without sound, as somebody who does not know the story. These scenes may leave them guessing. Read each one's words again, settle what they mean in this story, and direct it better. Where it was right as it stood, leave it out. Send {"scenes": [...]} with only the scenes you change, each one whole.
"""


def real_photos(script, reading, look):
    """The free photographs there are of the people, places and things the story names, and who has none."""
    found, missing, seen = [], [], set()
    for e in reading.entries:
        for s in e["shows"]:
            name = s.get("who") if s["sort"] == "person" else s.get("article")
            if not name or name.lower() in seen: continue
            seen.add(name.lower()); art = look.meant_by({**s, "object": ""}, script, e["line"])
            if art and (art.get("archive") or art.get("person")): found.append({"of": art.get("person") or f"{name}, {s['words']}" if name.lower() != s["words"].lower() else name, "art": art})
            elif s["sort"] == "person": missing.append(name)
    return found, missing


def needs(texts, made):
    """What the script names that no picture fits, said plainly."""
    return [f"{s['words']} ({s.get('object') or s.get('is')})" for t in texts for s in made.reading.of(t, "shows") if s["sort"] != "idea" and not made.better(t, s["words"]) and not any(plays(x, made.look.r.nlp(t), [s], made.look.r.nlp) >= 1.5 for x in made.shelf.values() if x["who"])]


ROBOT = re.compile(r"\b(?:robot\w*|A\.?I\.?|artificial intelligence|android|chatbots?|machines?|automat\w+|algorithms?)\b", re.I)


def whole_thoughts(texts):
    """A beginning that says nothing yet ("On the day it was to close,") belongs to what it leads up to."""
    out = []
    for t in texts:
        if out and len(out[-1].split()) < 9 and re.match(r"(?:on|in|at|by|when|while|after|before|as|if|until|every|one)\b", out[-1], re.I) and out[-1].endswith(",") and len((out[-1] + t).split()) < 26: out[-1] += " " + t
        else: out.append(t)
    return out


def tale(script, reader):
    """Whether this is a story about somebody, or something, and not a report."""
    import script_plan as sp
    return life_stage.Story(cut(sp.sentences(script), reader.nlp), reader.nlp, reader.wn).ordinary


def plan(script, said, ask, reader, wiki, library, effects=True, rounds=2):
    """A directed plan. `ask(system, messages)` returns the director's words; who that is, and what it costs, is the caller's business."""
    import money_sense
    import script_plan as sp
    from reading import Reading
    script = re.sub(r"\s+", " ", script).strip(); lines = sp.sentences(script); reading = Reading(said, lines, script, sp.figures)
    years = [int(y) for y in re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", script)]; year = max(years) if years else 2020; look = sp.Pictures(reader, wiki, year, library)
    fits = lambda e: look.suits(e) and ("robot" not in (e.get("who") or ()) or ROBOT.search(script))   # a robot never stands in for a person
    look.told = {t.lemma_.lower() for t in reader.nlp(script) if t.pos_ == "NOUN"}; look.figures = sp.figures
    real, missing = real_photos(script, reading, look); shelf = catalogue({k: e for k, e in library.items() if fits(e)}, look.props, lambda era: True, year, real)
    people = list(dict.fromkeys([s["who"] for e in reading.entries for s in e["shows"] if s["sort"] == "person" and s.get("who")])); trail = money_sense.Trail(sp.figures, reader.nlp)
    texts = cut(lines, reader.nlp); texts = whole_thoughts(texts) if life_stage.Story(texts, reader.nlp, reader.wn, people, len(real)).ordinary else texts; look.story = life_stage.Story(texts, reader.nlp, reader.wn, people, len(real)); tale = look.story.ordinary; ready = {}
    if not tale:   # what is one picture is one scene, and is built from its own words
        texts = []
        for words, one in gather.together(lines, reader.nlp, sp.figures):
            texts += [words] if one else cut([words], reader.nlp)
            if one: ready[len(texts)] = one
        joined, ready_ = [], {}
        for i, words in enumerate(texts, 1):   # a scrap of a sentence goes with the one before it, unless that is already whole
            if joined and i not in ready and len(joined) not in ready_ and (len(words.split()) < 6 or len(joined[-1].split()) < 6) and len((joined[-1] + " " + words).split()) <= 20: joined[-1] += " " + words
            else:
                joined.append(words)
                if i in ready: ready_[len(joined)] = ready[i]
        texts, ready = joined, ready_
        if ready: look.story = life_stage.Story(texts, reader.nlp, reader.wn, people, len(real)); look.story.ordinary = False
    prompt = life_stage.direction() if tale else PROMPT
    talk = [{"role": "user", "content": life_stage.SHOWN if tale else SHOWN}, {"role": "assistant", "content": json.dumps(life_stage.ANSWER if tale else ANSWER, ensure_ascii=False)}, {"role": "user", "content": "Another film. Nothing from the last one belongs in it.\n\n" + (life_stage.scenes_told(look.story) if tale else brief(texts, reading, shelf, missing, look, script, ready))}]; best, tries, whole = None, [], None; stage = lambda d: Staging(gather.put(d, ready, texts), texts, script, reading, shelf, people, trail.show, look)
    for _ in range(rounds):
        try: words = ask(prompt, talk)
        except (SystemExit, OSError) as e:
            if best is None: raise
            tries.append({"sent_back": [f"not asked again: {e}"]}); break   # what was already staged is kept
        try: said = json.loads(words[words.index("{"):words.rindex("}") + 1])
        except (ValueError, TypeError): tries.append({"sent_back": ["not a complete JSON object"]}); talk += [{"role": "assistant", "content": words}, {"role": "user", "content": "That was not one complete JSON object. Send the whole object again, shorter, and nothing else."}]; continue
        if whole: new = {s.get("n"): s for s in said.get("scenes") or [] if isinstance(s, dict)}; whole = {**whole, **({"thread": said["thread"]} if said.get("thread") else {}), "scenes": [new.pop(s.get("n"), s) for s in whole["scenes"]] + list(new.values())}
        else: whole = said
        made = stage(whole); count = sum(len(w) for w in made.wrong.values()); tries.append({"sent_back": [f"scene {i}: {w}" for i, ws in sorted(made.wrong.items()) for w in ws]})
        if best is None or count <= best[0]: best = (count, made, whole)
        if not count: break
        talk += [{"role": "assistant", "content": words}, {"role": "user", "content": again(made)}]
    if best and tale and (asked := life_stage.doubts(look.story, best[1].beats)):   # one more look at what would leave a viewer without sound guessing
        try:
            words = ask(prompt, [*talk[:3], {"role": "assistant", "content": json.dumps(best[2], ensure_ascii=False)}, {"role": "user", "content": SECOND + "\n".join(f"- scene {i}: {'; '.join(w)}" for i, w in sorted(asked.items()))}]); said = json.loads(words[words.index("{"):words.rindex("}") + 1])
            new = {s.get("n"): s for s in said.get("scenes") or [] if isinstance(s, dict)}; tries.append({"asked_again": [f"scene {i}: {w}" for i, ws in sorted(asked.items()) for w in ws], "changed": sorted(k for k in new if isinstance(k, int))}); count, made, whole = best
            for n in sorted(k for k in new if k in asked):   # each is kept only if it stands
                trial = {**whole, "scenes": [new[n] if s.get("n") == n else s for s in whole["scenes"] if isinstance(s, dict)]}; m = stage(trial); left = sum(len(w) for w in m.wrong.values())
                if left <= count and len(life_stage.doubts(look.story, m.beats).get(n, [])) <= len(asked[n]): count, made, whole = left, m, trial
            best = (count, made, whole)
        except (SystemExit, OSError, ValueError, TypeError) as e: tries.append({"asked_again": [f"no second look: {e}"]})
    if best is None: return None, {"tries": tries}
    whole, made, again_by_code = mend(best[2], stage); refused = [f"scene {i}: {w}" for i, ws in sorted(made.wrong.items()) for w in ws]; out = made.plan(re.split(r"[.,;:]", script)[0][:70])
    notes = {"tries": tries, "staged_by_code": again_by_code, "refused": refused, "questions": made.wonders, "loop": made.loop, "torn_picture": made.torn, "needs": needs(texts, made), "tried": [str(t) for t in made.tried], "thread": {**made.thread, "pays_off": (whole.get("thread") or {}).get("pays_off")}, "changes": [b["visual_intent"] for b in out["beats"]], "no_photo_of": missing, "photos": [r["of"] for r in real]}
    return (None, {**notes, "draft": out}) if refused else (out, notes)
