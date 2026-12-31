"""A scene plan from a finished script, in plain code: no AI model, no key, nothing to pay.

    python script_plan.py script.txt plan.json

The narration is the script's own words, in its own order, so nothing in it can be made up. What is worked out here is where the
scenes break, what each one shows and when each thing lands. A picture is used only when it is in the library or has a cleared
licence on Wikipedia; what cannot be shown is listed in plan.notes.json instead of being replaced with something else.
"""
import functools
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
LIBRARY = HERE.parent / "library/index.json"
SHOWN = {"noun.artifact", "noun.animal", "noun.person", "noun.object", "noun.food", "noun.plant", "noun.substance"}
VAGUE = set("thing man woman people person men women one air line way part side place world country city land water area group body member owner winner runner time front back top corner home surface ground material piece unit system structure product item stock step track crack crowd helper supplier expert customer figure character passenger board opening network trail trade contractor source name metal".split())
HEAPS = set("pile heap roll pair cluster stack row hundred dozen".split())
SAID = re.compile(r"\b(?:labels?|signs?|box(?:es)?|notes?|letters?|tickets?|forms?|invoices?|receipts?|pages?|crates?|files?|records?)\b[^.!?]{0,40}\b(?:said|read|marked|labelled|labeled)\s+(?:only\s+|simply\s+)?([a-z][^.,;:!?]{2,50})(?=[.!?])")
MOVES = set("collect buy take receive carry ship send sell deliver transport smuggle drive fly pass hand give bring move haul snatch steal pay wire transfer".split())
OPENS_ON = re.compile(r"^(?:it|its|they|their|them|he|his|she|her|this|that|these|those|inside|every one|each|no|none|both)\b", re.I)
TURN = re.compile(r"^(?:(?:\w+ ){1,2}(?:years?|months?|weeks?|days?|hours?|minutes?) later|but|then|later|after|when|under|from|to stop|in (?:1[5-9]|20)\d\d|on \d|by|meanwhile|finally|and it all|the real)\b", re.I)
GRIM = re.compile(r"\b(?:died|dead|killed|death|stolen|suspect\w*|destroyed|lost|collapse\w*|broke|prison|arrest\w*|fraud|wrapped|crash\w*|split|murder\w*|poison\w*)\b", re.I)
COLD = re.compile(r"\b(?:shipped|bound for|sent|transfer\w*|warehouse|software|account|figures?|data|metal|tank|machine|engine|atmosphere|ice)\b", re.I)
SMALL = dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(1, 20)), **dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10))))
BIG = {"thousand": 10**3, "million": 10**6, "billion": 10**9}
_W = "|".join([*SMALL, "hundred", *BIG])
NUMBER = re.compile(rf"(?P<cur>(?:(?<![A-Za-z])(?:US|CA|C|AU|A|HK|NZ|S|R))?\$|[£€])?(?:(?P<dig>\d[\d,]*(?:\.\d+)?)(?:\s+(?P<mul>thousand|million|billion))?|\b(?P<wrd>(?:{_W})(?:[\s-]+(?:and\s+)?(?:{_W}))*)\b)(?:\s+(?P<unit>pounds?|dollars?|euros?|per ?cent|percent|kilometres?|kilometers?|miles?|years?|months?|days?|hours?|metres?|meters?|feet)\b|(?P<pc>%))?", re.I)
DENIED = re.compile(r"\b(?:(?:not|never)(?! (?:stop|paus|rest|slow))|neither|nor|cancel\w*|instead of|refused|failed to|without (?:ever )?(?:(?:going|leaving|travel|reach|sail|fly|arriv)\w*|(?:send|ship|mov|tak|carry|deliver|driv|cross|transport|bring)\w*(?=[^.!?]*\bfrom\b[^.!?]*\bto\b)))\b|n['’]t\b(?! (?:stop|paus|rest|slow))", re.I)
VESSEL = re.compile(r"\b(?:war|steam|flag|battle|air)?ships?\b|\b(?:liner|ferry|yacht|schooner|frigate|submarine|vessel|tanker|trawler|galleon)\b", re.I)
WOMAN = re.compile(r"\b(?:wom[ae]n|girls?|mother|wife|widow|sister|daughter|queen|princess|duchess|actress|lady|mrs|ms|miss)\b", re.I)
COINS = {"BTC", "ETH", "USDT", "USDC", "BUSD", "DAI", "SOL", "BNB", "XRP", "TRX", "DOGE", "SHIB", "ADA", "DOT", "AVAX", "MATIC", "LTC", "BCH", "XMR", "LINK", "UNI", "AAVE", "CRV", "LUNA", "UST", "FTT", "WETH", "WBTC", "STETH", "ARB", "OP", "TON", "EOS", "XLM", "ETC", "ATOM", "NEAR", "FTM", "MKR", "COMP", "SUSHI", "CAKE", "PEPE"}
COIN_WORDS = {"bitcoin": "BTC", "ether": "ETH", "ethereum": "ETH", "dogecoin": "DOGE", "litecoin": "LTC", "monero": "XMR", "tether": "USDT"}
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"


def spelled(words):
    total = group = 0
    for w in re.findall(r"[a-z]+", words.lower()):
        if w in SMALL: group += SMALL[w]
        elif w == "hundred": group = max(group, 1) * 100
        elif w in BIG: total += max(group, 1) * BIG[w]; group = 0
    return total + group


def figures(text):
    """Every amount said, with the unit it was said in. Calendar days and years are dates, not amounts."""
    out = []
    for m in NUMBER.finditer(text):
        n = float(m["dig"].rstrip(",").replace(",", "")) * BIG.get((m["mul"] or "").lower(), 1) if m["dig"] else spelled(m["wrd"])
        unit = (m["unit"] or m["pc"] or "").lower().rstrip("s").replace("per cent", "%").replace("percent", "%")
        cur = m["cur"] or {"pound": "£", "dollar": "$", "euro": "€"}.get(unit, "")
        dated = re.match(rf"\s*{MONTH}\b", text[m.end():]) or re.search(rf"\b{MONTH}\s*$", text[:m.start()])
        year = m["dig"] and not (cur or unit or m["mul"]) and re.fullmatch(r"1[0-9]\d\d|20\d\d", m["dig"].rstrip(",")) and not ((tick := re.match(r"\s+([A-Z]{2,6})\b", text[m.end():])) and tick[1] in COINS and not re.search(r"\b(?:in|since|by|until|before|after|from)\s*$", text[:m.start()], re.I))
        if dated or year or re.match(r":\d\d\b", text[m.end():]) or re.search(r"\d:$", text[:m.start()]): continue   # dates and times of day
        minus = "-" if m["dig"] and re.search(r"(?:^|[\s(])[-−]$", text[:m.start()]) else ""
        n = int(n) if n == int(n) else n; short = next((f"{n / v:g} {k}" for k, v in reversed(BIG.items()) if v > 1000 and n >= v), f"{n:,}")
        if out and not (unit or cur) and out[-1]["unit"] not in ("", "money", "%") and re.search(r"\b(?:above|below|over|under|roughly|about|only|just|next)\s*$", text[:m.start()]) and not re.search(r"[.!?]\s", text[out[-1]["end"]:m.start()]) and not re.match(r"\s+[a-z]{4,}", text[m.end():]): unit = out[-1]["unit"]
        coin = re.match(r"\s+([A-Z]{2,6}|[a-z]+?)s?\b(?:\s+(?:tokens?|coins?)\b)?", text[m.end():]) if not (cur or unit) else None
        name = coin and (coin[1] if coin[1] in COINS or coin[1].isupper() and re.search(rf"(?:token|coin|cryptocurrency|stablecoin)s?,?(?: called| named)? {coin[1]}\b|\b{coin[1]}(?:,? (?:a|its|the|is a)(?: \w+)?)? (?:token|coin)s?\b", text) else COIN_WORDS.get(coin[1]))
        if name: out.append({"n": n, "unit": name, "coin": True, "cur": "", "display": f"{short} {name}", "cue": text[m.start():m.end()].strip(), "at": m.start(), "end": m.end() + coin.end()}); continue
        out.append({"n": -n if minus else n, "unit": "money" if cur else unit, "cur": cur, "display": minus + cur + short + ("%" if unit == "%" else ""), "cue": text[m.start("wrd") if m["wrd"] else m.start("cur") if m["cur"] else m.start("dig"):m.end("wrd") if m["wrd"] else m.end("mul") if m["mul"] else m.end("dig")].rstrip(","), "at": m.start(), "end": m.end()})
    return out


def scenes(sentences):
    """Where one scene stops and the next begins: about 19 words each, never cutting off a sentence that leans on the one before."""
    n = [len(s.split()) for s in sentences]; best = [(0.0, 0)] + [(1e9, 0)] * len(n)
    for j in range(1, len(n) + 1):
        for i in range(max(0, j - 5), j):
            w = sum(n[i:j]); c = ((w - 19) / 7) ** 2 + (60 if w < 7 else 0) + .35
            if i: c += 2.2 if OPENS_ON.match(sentences[i]) else -1.1 if TURN.match(sentences[i]) else 0
            c += 1.6 * sum(bool(TURN.match(s)) for s in sentences[i + 1:j])
            if best[i][0] + c < best[j][0]: best[j] = (best[i][0] + c, i)
    cut, j = [], len(n)
    while j: cut.append((best[j][1], j)); j = best[j][1]
    return [sentences[i:j] for i, j in reversed(cut)]


def sentences(text):
    """Whole sentences, with "Mt." and its like kept joined to the name they shorten."""
    import whereabouts
    out = []
    for s in whereabouts.split_sentences(text):
        if out and re.search(r"\b(?:Mt|St|Dr|Mr|Mrs|Ms|Prof|Gen|Col|Capt|Lt|Sgt|vs|Jr|Sr)\.$|\bNo\.$(?=\Z)", out[-1]) and not (out[-1].endswith("No.") and not s[:1].isdigit()): out[-1] += " " + s
        else: out.append(s)
    return out


class Reader:
    """What a scene's words name that a camera could look at."""
    def __init__(self):
        import nltk
        import spacy
        nltk.data.path.append(str(HERE.parent / "nltk_data"))
        from nltk.corpus import wordnet
        self.nlp, self.wn = spacy.load("en_core_web_sm"), wordnet

    def senses(self, lemma):
        """The everyday meaning first: emus are birds before they are electromagnetic units."""
        found = self.wn.synsets(lemma.replace(" ", "_"), "n")
        return sorted(found, key=lambda s: s.lexname() == "noun.quantity") if len(found) > 1 and found[0].lexname() == "noun.quantity" and any(s.lexname() in ("noun.animal", "noun.plant") for s in found) else found

    def solid(self, lemma):
        senses = self.senses(lemma) or next((s for i in range(3, len(lemma) - 2) if (s := self.wn.synsets(f"{lemma[:i]}_{lemma[i:]}", "n"))), [])   # a trapdoor is a trap door
        return bool(senses) and senses[0].lexname() in SHOWN

    def object(self, lemma):
        """Something small enough to lie on the table. A stranger's face or one real building would stand for someone or somewhere the script never named."""
        senses = self.senses(lemma)
        return bool(senses) and senses[0].lexname() in SHOWN - {"noun.person", "noun.object"} and not {h.name() for path in senses[0].hypernym_paths() for h in path} & {"structure.n.01", "area.n.05", "way.n.06", "room.n.01"}

    def things(self, doc):
        out = []
        for c in doc.noun_chunks:
            head = c.root; lemma = head.lemma_.lower()
            if head.pos_ not in ("NOUN", "PROPN") or (head.pos_ == "PROPN" and not re.fullmatch(r"i?phones?", lemma)) or lemma in VAGUE or not (self.solid(lemma) or lemma.endswith("phone")) or (head.i + 1 < len(doc) and doc[head.i + 1].pos_ == "NOUN" and doc[head.i + 1].dep_ != "ROOT"): continue
            if head.dep_ == "pobj" and head.head.lower_ in ("as", "like") and any(t.pos_ in ("ADJ", "ADV", "VERB", "AUX") for t in head.head.ancestors): continue   # as tall as a building: there is no building
            mods = [t for t in c if t.i < head.i and t.pos_ in ("NOUN", "ADJ", "PROPN") and t.i >= head.i - 2]
            said = doc[(mods[0].i if mods else head.i):head.i + 1].text
            pair = next((f"{t.lemma_.lower()} {lemma}" for t in reversed(mods) if t.pos_ == "NOUN" and t.i == head.i - 1), None)
            out.append({"head": lemma, "pair": pair, "said": said, "at": head.idx, "agent": head.dep_ in ("nsubj", "agent") or (head.dep_ == "pobj" and head.head.dep_ == "agent"), "plural": head.tag_ == "NNS", "tok": head})
        for t in doc:   # a beetle problem is beetles
            if t.dep_ == "compound" and t.pos_ == "NOUN" and t.head.pos_ == "NOUN" and not self.solid(t.head.lemma_.lower()) and any(s.lexname() == "noun.animal" for s in self.wn.synsets(t.lemma_.lower(), "n")[:1]): out.append({"head": t.lemma_.lower(), "pair": None, "said": t.text, "at": t.idx, "agent": False, "plural": False, "tok": t})
        return out

    def names(self, doc):
        """People and named things. Wikipedia has the last word on what a name is."""
        out = []
        for e in doc.ents:
            if e.root.dep_ in ("compound", "amod", "nmod") and e.label_ in ("LOC", "FAC", "ORG", "PRODUCT"): continue   # "a Mediterranean villa" is about the villa
            if e.label_ != "PERSON" and NUMBERED.match(doc.text[e.end_char:]): continue   # Silver Rule 7 is not the Silver Rule
            name = re.sub(r"^(?:the|a|an|nasa's)\s+|['’]s$", "", e.text, flags=re.I)
            if e.label_ == "PERSON" and len(name.split()) > 1: out.append({"name": name, "person": True, "at": e.start_char, "cue": name})
            elif not (e.label_ == "PERSON" and len(name.split()) == 1) and e.label_ in ("PRODUCT", "FAC", "LOC", "ORG", "WORK_OF_ART", "EVENT", "PERSON") and len(name) > 3: out.append({"name": name, "person": False, "at": e.start_char, "cue": name})
        for m in re.finditer(r"\b[A-Z][a-zà-ÿ]+(?: [A-Z][a-zà-ÿ]+)+\b", doc.text):   # a full name the reader took for something else
            first = next((t for t in doc if t.idx == m.start()), None)
            if first is not None and first.pos_ == "PROPN" and not NUMBERED.match(doc.text[m.end():]) and first.ent_type_ not in ("GPE", "DATE", "PERSON") and not any(m[0] in n["name"] or n["name"] in m[0] for n in out): out.append({"name": m[0], "person": False, "at": m.start(), "cue": m[0]})
        return out


NUMBERED = re.compile(r"\s+(?:\d+|[IVX]+)\b(?![.,]?\d)")


class Wiki:
    """The lead picture of an article whose title is exactly what was said, when its licence allows commercial use."""
    def __init__(self): self.known, self.article, self.taken = {}, None, {}

    def ask(self, host, **q):
        import urllib.parse
        from clippings import read_json
        return read_json(f"https://{host}/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, **q}))["query"]

    def lead(self, title):
        key = title.lower()
        if key not in self.known:
            try: self.known[key] = self.look(title)
            except (OSError, KeyError, ValueError) as e: self.known[key] = {"why": f"could not be looked up ({type(e).__name__})"}
        return self.known[key]

    def look(self, title):
        from clippings import verdict as licence
        page = self.ask("en.wikipedia.org", titles=title[0].upper() + title[1:], redirects=1, prop="pageimages|description|pageprops", piprop="name", pilicense="free")["pages"][0]
        if page.get("missing") or "disambiguation" in page.get("pageprops", {}): return {"why": "no single article"}
        if not page.get("pageimage"): return {"why": "its article has no free picture"}
        file = "File:" + page["pageimage"].replace("_", " "); about = page.get("description", "")
        if not re.search(r"\.(?:jpe?g|png|tiff?)$", file, re.I) or DRAWN.search(file): return {"why": "its article's picture is a drawing or logo"}
        if MANY.search(file) and not (file := self.other(page["title"], about)): return {"why": "its picture shows many kinds side by side, too small to know at a glance"}
        if self.strays(file, page["title"], about) and not (file := self.other(page["title"], about)): return {"why": "its picture has an animal in it that is not what the article is about"}
        verdict = licence(file)
        if not verdict.get("ok"): return {"why": "its picture is not cleared for commercial use"}
        info = self.ask("commons.wikimedia.org", titles=file, prop="imageinfo", iiprop="extmetadata", iiextmetadatafilter="DateTimeOriginal|DateTime")["pages"][0]["imageinfo"][0]["extmetadata"]
        taken = re.search(r"\b(1[89]\d\d|20\d\d)\b", re.sub(r"<[^>]+>", " ", (info.get("DateTimeOriginal") or {}).get("value", "")))
        return {"file": file, "title": page["title"], "about": about, "taken": int(taken[1]) if taken else None}


    def filed(self, file):
        """What its own page files a photograph under."""
        key = ("filed", file)
        if key not in self.known:
            try: self.known[key] = [c["title"][9:] for c in self.ask("commons.wikimedia.org", titles=file, prop="categories", cllimit=50)["pages"][0].get("categories", [])]
            except (OSError, KeyError, ValueError): self.known[key] = []
        return self.known[key]

    def strays(self, file, title, about=""):
        """The living thing a photograph is also filed under, when the article is about something else: a bird on a tray of rock cores."""
        from nltk.corpus import wordnet as wn
        first = lambda w: next((s.lexname() for s in wn.synsets(w.replace(" ", "_"), "n")[:1]), None); alive = ("noun.animal", "noun.plant")
        if first(title.lower()) in alive or re.search(r"\b(?:species|genus|breed|animals?|birds?|fish|plants?|trees?|insects?|mammals?)\b", f"{title} {about}", re.I): return None
        def living(c):
            if re.fullmatch(r"[A-Z][a-z]+ [a-z]+", c) and not wn.synsets(c.split()[1]) and first(c.split()[0].lower()) in (None, *alive) and re.search(r"(?:us|a|um|is|ii|ae|ens|ans|or|es)$", c): return True   # a Latin name
            return first(re.split(r" (?:in|of|on|at|with|by)\b", c)[0].lower()) == "noun.animal"
        return next((c for c in self.filed(file) if living(c)), None)

    def other(self, title, about):
        """Another photograph in the same article, filed under exactly what the article is about."""
        from nltk.corpus import wordnet as wn
        same = lambda c: (wn.morphy(c.lower().split()[-1], "n") or c.lower().split()[-1], c.lower().split()[:-1])
        files = [i["title"] for i in self.ask("en.wikipedia.org", titles=title, prop="images", imlimit=60)["pages"][0].get("images", []) if re.search(r"\.(?:jpe?g|png|tiff?)$", i["title"], re.I) and not DRAWN.search(i["title"]) and not MANY.search(i["title"])]
        return next((f for f in files if any(same(c)[0] == same(title)[0] and set(same(title)[1]) <= set(same(c)[1]) for c in self.filed(f)) and not self.strays(f, title, about) and self.large(f) and self.cleared(f)), None)

    def large(self, file):
        """Whether it can fill a print: not tiny, and not a sliver."""
        size = self.ask("commons.wikimedia.org", titles=file, prop="imageinfo", iiprop="size")["pages"][0]["imageinfo"][0]; w, h = size["width"], size["height"]; return min(w, h) >= 500 and max(w, h) <= 2.2 * min(w, h)

    def country(self, file, wn):
        """Where a photograph was taken, as far as its own page says."""
        key = ("country", file)
        if key not in self.known:
            try: page = self.ask("commons.wikimedia.org", titles=file, prop="categories", cllimit=50)["pages"][0]; said = " ; ".join(c["title"][9:] for c in page.get("categories", []))
            except (OSError, KeyError, ValueError): said = ""
            lands = {l.name().replace("_", " ") for kind in ("country.n.02", "island.n.01") for s in wn.synset(kind).closure(lambda s: s.hyponyms() + s.instance_hyponyms()) if s.instance_hypernyms() for l in s.lemmas() if len(l.name()) > 3 and l.name()[0].isupper()}
            hits = [m[0] for m in re.finditer(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)*\b", said) if m[0] in lands] or [w for w in re.findall(r"\b[A-Z][a-z]+\b", said) if w in lands]; self.known[key] = hits[0] if hits else None
        return self.known[key]

    def tells(self, title, name, script):
        """Whether somebody's article speaks of what this story is about, or of three other things it names. One shared name is not enough: a basketball player has played in a hall called after a telephone company. None when it could not be read."""
        key = ("tells", title)
        if key not in self.known:
            try: self.known[key] = self.ask("en.wikipedia.org", titles=title, redirects=1, prop="extracts", explaintext=1)["pages"][0].get("extract", "")
            except (OSError, KeyError, ValueError): self.known[key] = None
        if not self.known[key]: return None
        own = set(re.findall(r"\w+", f"{name} {title}".lower())); common = {"american", "america", "united", "states", "european", "british", "english", "french", "german", "york", "state", "national", "justice", "department", "federal", *(m.lower() for m in MONTH[3:-1].split("|"))}
        told = {m[1] for m in re.finditer(r"(?<![.!?\"] )(?<!^)\b([A-Z][A-Za-z\-]{3,})\b", script)} | {w for w in re.findall(r"\b[A-Z]\w*[A-Z]\w*\b", script)}
        told = {w for w in told if w.lower() not in own | common and len(w) > 3}; often = {w: len(re.findall(rf"\b{re.escape(w)}\b", script)) for w in told}; most = max(often.values(), default=0)
        if not told:   # the story names nobody else: what the person is known for must be in it
            about = {w for w in re.findall(r"[a-z]{4,}", re.sub(r"\(.*?\)|\b[A-Z]\w*", " ", (self.lead(title).get("about") or "")).lower())} - common - {"born", "died", "former", "known", "from", "with", "person", "people", "early", "late", "best"}; return bool(about & set(re.findall(r"[a-z]{4,}", script.lower())))
        met = {w for w in told if re.search(rf"\b{re.escape(w)}\b", self.known[key])}
        return bool(met & {w for w in told if often[w] == most and most > 1}) or len(met) >= min(3, max(1, len(told)))

    def topic(self, script, doc):
        """The article about these very events: it must hold most of the story's names and its year, or there is none. Its pictures were chosen by its editors."""
        names = list(dict.fromkeys(t.text for t in doc if t.pos_ == "PROPN" and len(t.text) > 3)); year = re.search(r"\b(?:1[5-9]|20)\d\d\b", script)
        self.article = None
        if len(names) < 3 or not year: return []
        try:
            noun = next((t.text for t in doc if t.pos_ == "NOUN" and t.dep_ in ("nsubj", "nsubjpass")), "")
            for query in (f"{year[0]} {' '.join(names[:3])} {noun}", f"{' '.join(names[:3])}", f"{year[0]} {names[0]} {noun}"):
                for hit in self.ask("en.wikipedia.org", list="search", srsearch=query, srlimit=4)["search"]:
                    page = self.ask("en.wikipedia.org", titles=hit["title"], prop="extracts|images", explaintext=1, imlimit=60)["pages"][0]; text = page.get("extract", "")
                    if year[0] in text and sum(n in text for n in names) >= max(3, .6 * len(names)): self.article = page["title"]; return [t for t in dict.fromkeys([i["title"] for i in page.get("images", [])] + self.kept(page["title"], int(year[0]))) if re.search(r"\.(?:jpe?g|png|tiff?)$", t, re.I) and not DRAWN.search(t)]
        except (OSError, KeyError, ValueError): pass
        return []

    def kept(self, title, year):
        """What Commons keeps under the article's own subject, beyond what its editors placed on the page."""
        import urllib.request
        try:
            item = self.ask("en.wikipedia.org", titles=title, prop="pageprops")["pages"][0]["pageprops"]["wikibase_item"]
            with urllib.request.urlopen(urllib.request.Request(f"https://www.wikidata.org/wiki/Special:EntityData/{item}.json", headers={"User-Agent": "SceneBam/1.0"}), timeout=20) as r: name = json.load(r)["entities"][item]["claims"]["P373"][0]["mainsnak"]["datavalue"]["value"]
            files = [m["title"] for m in self.ask("commons.wikimedia.org", list="categorymembers", cmtitle=f"Category:{name}", cmtype="file", cmlimit=50)["categorymembers"]]
            told = lambda p: re.search(r"\b(1[5-9]\d\d|20\d\d)\b", re.sub(r"<[^>]+>", " ", (((p.get("imageinfo") or [{}])[0].get("extmetadata") or {}).get("DateTimeOriginal") or {}).get("value", "")))
            return [p["title"] for p in self.ask("commons.wikimedia.org", titles="|".join(files), prop="imageinfo", iiprop="extmetadata", iiextmetadatafilter="DateTimeOriginal")["pages"] if year >= 1990 or (d := told(p)) and not self.taken.update({p["title"]: int(d[1])})] if files else []   # nobody promised these are of the time: each scene checks
        except (OSError, KeyError, ValueError, IndexError): return []

    def whole(self, name):
        """A ship seen whole against a plain background, which can be cut out: the scale models of her that Commons keeps, never passed off as the ship herself."""
        import io, urllib.parse, urllib.request
        from PIL import Image
        if not self.article or name.lower() not in self.article.lower(): return
        try:
            item = self.ask("en.wikipedia.org", titles=self.article, prop="pageprops")["pages"][0]["pageprops"]["wikibase_item"]
            with urllib.request.urlopen(urllib.request.Request(f"https://www.wikidata.org/wiki/Special:EntityData/{item}.json", headers={"User-Agent": "SceneBam/1.0"}), timeout=20) as r: kept = json.load(r)["entities"][item]["claims"]["P373"][0]["mainsnak"]["datavalue"]["value"]
            files = [m["title"] for m in self.ask("commons.wikimedia.org", list="categorymembers", cmtitle=f"Category:Models of {kept}", cmlimit=40)["categorymembers"] if re.search(r"\.(?:jpe?g|png)$", m["title"], re.I)]
            best = (1, None)
            for page in self.ask("commons.wikimedia.org", titles="|".join(files[:40]), prop="imageinfo", iiprop="url", iiurlwidth=330)["pages"] if files else ():
                with urllib.request.urlopen(urllib.request.Request(page["imageinfo"][0]["thumburl"], headers={"User-Agent": "SceneBam/1.0"}), timeout=20) as r: im = Image.open(io.BytesIO(r.read())).convert("L")
                wide = im.width / im.height; small = im.resize((60, 60)); at = small.getpixel; edge = [at((x, y)) for x in range(60) for y in range(60) if min(x, y, 59 - x, 59 - y) < 4]; mid = sorted(edge)[len(edge) // 2]
                body = [(x, y) for x in range(60) for y in range(60) if abs(at((x, y)) - mid) > 40]
                if len(body) < 200 or sum(abs(v - mid) < 22 for v in edge) < .7 * len(edge): continue
                across, up = (sorted(b[k] for b in body)[int(.97 * len(body))] - sorted(b[k] for b in body)[int(.03 * len(body))] for k in (0, 1))
                if across * wide < 1.25 * up: continue   # end on, or only a part of her
                fine = im.resize((120, 120)).getpixel; ring = [(x, y) for x in range(2, 117) for y in range(2, 117) if min(x, 119 - x, y) < 14]
                busy = sum(max(abs(fine((x, y)) - fine((x + 1, y))), abs(fine((x, y)) - fine((x, y + 1)))) > 14 for x, y in ring) / len(ring)
                if busy < min(best[0], .3) and self.cleared(page["title"]): best = (busy, page["title"])
            return best[1]
        except (OSError, KeyError, ValueError, IndexError): return

    def cleared(self, file):
        from clippings import verdict as licence
        if file not in self.known: self.known[file] = bool(licence(file).get("ok"))
        return self.known[file]

    def who(self, name, year, script):
        """A person whose own name is shared by others: the one who was alive then and whose article speaks of the same things."""
        try:
            for hit in self.ask("en.wikipedia.org", list="search", srsearch=f"{name} {year}", srlimit=5)["search"]:
                found = self.lead(hit["title"])
                if name.split()[-1].lower() in hit["title"].lower() and name.split()[0][:3].lower() in hit["title"].lower() and found.get("file") and alive(found, year): return found
        except (OSError, KeyError, ValueError): pass
        return {"why": "nobody of that name and time has a free picture"}


ALTERED = re.compile(r"\b(?:back of|wrapped|torn|cracked|smashed|shattered|broken|burnt|burned|bent|crushed|half-buried|dismantled)\b", re.I)   # not how the thing usually looks
MANY = re.compile(r"\b(?:evolution|comparison|compared|collection|collage|assort(?:ed|ment)|various|timeline|line-?up|types|varieties|generations|size chart)\b", re.I)   # a file named for a row of different things
DRAWN = re.compile(r"\b(?:logo|map|flag|diagram|icon|chart|seal|symbol|montage|ambox|edit|question|commons|wiki\w*|gnome|crystal|padlock|stub|portal|star|medal|rings|pictogram)\b", re.I)


def alive(hit, year):
    span = re.search(r"\(?(1\d{3}|20\d\d)[–-](1\d{3}|20\d\d)", hit.get("about", "")); born = re.search(r"born (\d{4})", hit.get("about", ""))
    return bool(span and int(span[1]) < year <= int(span[2]) + 5 or born and int(born[1]) < year)


NEWER = re.compile(r"\b(?:smartphones?|phones?|laptop|computer|electric|price candles)\b", re.I)   # what gives the year away
PRINTED = set("certificate cheque check letter report bill statement contract newspaper card receipt ticket form document filing sign poster invoice map".split())   # a photograph of one names whoever it was made out to
PLACES = set("mine site quarry field well claim factory farm port harbour".split())
HUES = set("white black red blue green yellow brown grey gray orange pink purple silver gold".split())


DRAWN = re.compile(r"\b(?:logo|map|flag|diagram|icon|chart|seal|symbol|montage)\b", re.I)
BROKEN = {"break": "broken", "shatter": "shattered", "smash": "smashed"}


class Pictures:
    """Chooses what stands for a word: something seen before, then the library, then a cleared photograph."""
    def __init__(self, reader, wiki, year, library):
        self.r, self.wiki, self.year, self.library, self.seen, self.lacks = reader, wiki, year, library, {}, {}; self.told = set()
        self.nouns = {k: self.read(e["subject"]) for k, e in library.items()}; self.props = json.loads((HERE / "props.json").read_text()); self.senses = json.loads((HERE / "senses.json").read_text())

    @functools.lru_cache(maxsize=None)
    def read(self, subject):
        doc = self.r.nlp(subject); chunks = [c.root for c in doc.noun_chunks]; head = chunks[0] if chunks else None
        many = head is not None and head.lemma_.lower() in HEAPS
        if many: head = next((c for c in chunks if c.lemma_.lower() not in HEAPS), head)
        grip = re.match(r"(?:an?|two)? ?(?:pair of )?hands? (?:\w+ing|held|cuffed|clasped)\b", subject, re.I)   # a hand holding up a phone is a picture of a hand
        return "hand" if grip else head.lemma_.lower() if head is not None else "", {t.lemma_.lower() for t in doc if t.pos_ in ("NOUN", "ADJ", "VERB", "PROPN")} | ({"#many"} if many else set())

    def fits(self, era):
        years = [int(y) for y in re.findall(r"\d{4}", era)]
        if era == "today": return self.year >= 2005
        return len(years) and min(years) - 5 <= self.year <= max(years) + 15

    def suits(self, e): return not (re.search(r"\b(?:corded|desk) (?:tele)?phone\b", e["subject"], re.I) and self.year > 2000) and (self.fits(e["era"]) or e["era"] == "today" and self.year >= 1980 and not NEWER.search(re.sub(r"\b(?:corded|desk|old) (?:tele)?phone\b", "", e["subject"], flags=re.I)))

    def shelf(self, thing, words):
        """A library picture of the thing itself: its head noun must be the one said, and more shared words win."""
        best = (0, None)
        if thing["head"] == "iphone": thing = {**thing, "head": "phone"}
        for k, e in self.library.items():
            head, all_ = self.nouns[k]; same = thing["head"] == head or (thing["head"] in all_ and thing["agent"] and self.r.wn.synsets(thing["head"], "n")[0].lexname() == "noun.person")
            if not (same or self.same(thing["head"], head)) or not self.fits(e["era"]): continue
            trade = re.search(rf"\b(\w+) (?:market )?{re.escape(thing['head'])}\b", e["subject"].lower()) if self.r.wn.synsets(thing["head"], "n") and self.r.wn.synsets(thing["head"], "n")[0].lexname() == "noun.person" else None
            if trade and self.r.wn.synsets(trade[1], "n") and not self.r.wn.synsets(trade[1], "a") and trade[1] not in self.told: continue   # a man selling phones is not a currency trader
            early = sum(w in all_ for w in self.told - words)   # a picture that gives away what the script only says elsewhere
            score = 1.01 - .5 * early + .5 * (thing["plural"] and "#many" in all_) + sum(w in all_ for w in words if w != thing["head"]) - .4 * (k in {a.get("library") for a in self.seen.values()})
            if score > best[0] or best[1] is None: best = (score, k)
        return best[1]

    def deed(self, thing, goods):
        """A person nobody named, shown by what they do: whoever stands over the goods this one deals in."""
        t = thing["tok"]; v = t.head
        if t.dep_ != "nsubj" or v.lemma_.lower() not in MOVES or not self.r.wn.synsets(thing["head"], "n") or self.r.wn.synsets(thing["head"], "n")[0].lexname() != "noun.person": return
        for k, e in self.library.items():
            head, all_ = self.nouns[k]
            if head in ("man", "woman", "person") and self.fits(e["era"]) and {thing["head"], "person"} & set(e.get("who") or [thing["head"]]) and k not in self.seen and any(self.same(g, w) for g in goods for w in all_) and not re.search(r"\b(?:cuff\w*|police|alarm|grief)\b", e["subject"], re.I): return {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}

    def doing(self, doc, named):
        """Somebody unnamed doing what the words say is done, with the thing they say it is done with."""
        from stage_sense import stated
        for v in doc:
            if v.pos_ != "VERB" or not stated(v) or v.dep_ == "xcomp" and (not stated(v.head) or v.head.lemma_ not in ("begin", "start", "continue", "keep", "help")): continue   # who stopped paying, or tried to, is not seen paying
            by = next((c for c in v.children if c.dep_ in ("nsubj", "nsubjpass")), None) or next((c for c in v.head.children if v.dep_ in ("conj", "xcomp") and c.dep_ in ("nsubj", "nsubjpass")), None)
            if by is None or by.pos_ == "PROPN" or by.ent_type_ in ("PERSON", "ORG") or by.lower_ in ("i", "it", "this", "that", "which") or by.lower_ in ("he", "she", "who") and named: continue   # a stranger never stands in for somebody named
            def called(t):   # his own name, not that of the firm he works for
                while t.head.i != by.i:
                    if t.dep_ in ("prep", "poss") and not (t.lower_ == "as" and t.head.lemma_ in ("know", "name", "identify")): return False
                    t = t.head
                return t.dep_ in ("acl", "appos", "relcl")
            if any(t.pos_ == "PROPN" and t.i != by.i and called(t) for t in by.subtree): continue   # a woman called Frau Troffea has a name
            if by.pos_ == "NOUN" and not any(s.lexname() in ("noun.person", "noun.group") for s in self.r.wn.synsets(by.lemma_.lower(), "n")[:1]): continue
            goods = {t.lemma_.lower() for c in v.children if c.dep_ in ("dobj", "nsubjpass", "prep") for t in c.subtree if t.pos_ == "NOUN" and t.i != by.i} or ({"cash"} if v.lemma_ in ("pay", "bribe") else set()); best = (0, None)
            for k, e in self.library.items():
                if v.lemma_.lower() not in e.get("does", ()) or not e.get("who") or e.get("place") in ("hall", "office", "bank", "court") and e.get("many") or not self.fits(e["era"]) or re.match(r"(?:two|three|four|five|six)\b", e["subject"], re.I): continue
                books = any(t.lemma_.lower() == "ledger" or t.lemma_.lower() in ("book", "account", "record") and t.tag_ == "NNS" or t.lemma_.lower() == "book" and any(g.lemma_.lower() in ("account", "ledger", "cash") for g in t.subtree if g.i != t.i) for c in v.children if c.dep_ in ("dobj", "nsubjpass") for t in [c])
                if "ledger" in e.get("with", ()) and not books or v.lemma_ == "open" and "form" in e.get("with", ()) and not goods & {"account", "form", "application"} or v.lemma_ == "open" and "form" in e.get("with", ()) and books: continue   # opening a door, or a shop, is neither
                if by.lower_ in ("he", "man", "men") and "woman" in e["who"] or by.lower_ in ("she", "woman", "women") and "man" in e["who"]: continue
                score = 2 * any(self.same(g, w) or g == w for g in goods for w in e.get("with", ())) + (by.lemma_.lower() in e["who"]) - .4 * (k in {a.get("library") for a in self.seen.values()})
                if score > max(best[0], .9): best = (score, k)
            if best[1]: e = self.library[best[1]]; yield v, {"library": best[1], "subject": e["subject"], "medium": e["medium"], "kind": "cutout", **({"poses": list(e["moves"]), "poses_play": "once"} if "ledger" in e.get("with", ()) and e.get("moves") else {})}

    def crowd(self, doc):
        """A room or a line full of people, only when a crowd is what the words give: customers after their own money in the days of the long lines outside banks, or a room being promised something."""
        from stage_sense import stated
        FOLK = {"customer", "depositor", "saver", "investor", "user", "client", "member", "people", "buyer", "crowd", "staff", "employee", "worker", "shareholder", "audience", "trader"}
        falling = any(t.lemma_.lower() in ("fall", "drop", "crash", "collapse", "lose", "plunge", "sink", "shrink") for t in doc)
        for v in doc:
            if v.pos_ != "VERB": continue
            does = v.lemma_.lower(); by = next((c for c in v.children if c.dep_ == "nsubj"), None)
            if by is None and v.dep_ in ("xcomp", "advcl", "conj"): by = next((c for c in v.head.children if c.dep_ == "nsubj"), None)
            told = [t for c in v.children if c.dep_ in ("dobj", "dative", "prep") for t in [c, *(c.children if c.dep_ != "dobj" else ())]]
            if does in ("queue", "withdraw", "rush"):
                asked = v.dep_ == "xcomp" and v.head.lemma_ in ("rush", "ask", "try", "want", "begin", "start", "race", "demand")   # they wait their turn whether or not it is paid
                bank = does == "queue" or does == "withdraw" or any(t.lemma_.lower() == "withdraw" for t in v.subtree)
                what = [t.lemma_.lower() for w in (v, *v.subtree) if w.lemma_ == "withdraw" for c in w.children if c.dep_ == "dobj" for t in c.subtree]
                if what and not set(what) & {"money", "saving", "savings", "deposit", "fund", "cash", "coin", "dollar", "pound", "euro", "balance"}: continue   # support withdrawn is no run on a bank
                if by is None or by.lemma_.lower() not in FOLK or by.tag_ not in ("NNS", "NN") or by.tag_ == "NN" and by.lower_ not in ("people", "crowd", "staff") or not bank or not stated(v.head if asked else v): continue
                does = "queue"
            elif does in ("pitch", "present", "promise", "persuade", "announce", "tell"):
                if falling or not stated(v) or not any(t.lemma_.lower() in FOLK and (t.tag_ == "NNS" or t.lower_ in ("people", "crowd", "staff", "audience")) for t in told): continue
            else: continue
            k = next((k for k, e in self.library.items() if e.get("many") and e.get("place") == ("bank" if does == "queue" else "office") and does in e.get("does", ()) and self.fits(e["era"])), None)
            if k: e = self.library[k]; yield v, {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}

    def court(self, doc):
        """The room where it was decided, and the gavel on the word that decided it. Never on a charge, a denial or a sentence still to come."""
        from stage_sense import stated
        at_law = any(t.lemma_.lower() in ("jury", "trial", "judge", "courtroom", "lawsuit", "court", "tribunal") for t in doc)
        for v in doc:
            does = v.lemma_.lower()
            if does == "find" and any(c.lower_ == "guilty" for c in v.subtree if not any(n.dep_ == "neg" or n.lower_ == "not" for n in c.children) and (not c.i or c.nbor(-1).lower_ != "not")): does = "convict"
            if does == "convict" and v.lemma_ == "find":   # no evidence that he was guilty is not a verdict of guilty
                def verdict(g):
                    while g.i != v.i and g.dep_ not in ("acl", "relcl"): g = g.head
                    return g.i == v.i
                if not any(verdict(c) for c in v.subtree if c.lower_ == "guilty"): continue
            if v.pos_ == "VERB" and v.dep_ == "xcomp" and v.head.lemma_ not in ("begin", "start", "continue", "manage"): continue   # going to be sentenced
            if v.pos_ != "VERB" or not stated(v) or not (does in ("convict", "sentence", "sue", "testify") or at_law and does in ("rule", "try", "accuse", "argue", "plead")): continue
            if does == "try" and not any(c.dep_ in ("nsubjpass", "auxpass") for c in v.children): continue   # tried to leave is not tried for fraud
            for room in (True, False):
                k = next((k for k, e in self.library.items() if e.get("place") == "court" and bool(e.get("who")) == room and does in e.get("does", ()) and self.fits(e["era"])), None)
                if k: e = self.library[k]; yield v, room, {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}

    def dealer(self, doc, things):
        """The price a thing fetches stands beside someone who sells such things."""
        goods = {t["head"] for t in things if not t["agent"]}
        def price(v, f):   # what the verb itself governs: a phone fetched by someone who owes money is not a price
            t = next((t for t in doc if t.idx <= f["at"] < t.idx + len(t.text_with_ws)), None)
            if t is not None and not (f["unit"] or f.get("coin")) and any(a.dep_ in ("nummod", "compound") and a.head.pos_ == "NOUN" and a.i != v.i for a in [t, t.head]) or any(c.dep_ == "dobj" and c.pos_ == "NOUN" and c.lemma_.lower() not in goods and not any(d.pos_ in ("NUM", "SYM") for d in c.children) for c in v.children): return False   # 500 shares are a count, and shares are not phones
            while t is not None and t.i != v.i and t.head.i != t.i and t.pos_ not in ("VERB", "AUX") and t.lemma_.lower() not in goods: t = t.head
            return t is not None and t.i == v.i
        # a thing fetches a price; a person fetches a thing
        m = next((v for v in doc if v.lemma_.lower() in ("fetch", "resell", "sell") and not (v.lemma_.lower() == "fetch" and any(c.dep_ == "nsubj" and (c.lower_ in ("he", "she", "i", "we", "you", "who") or c.pos_ == "PROPN" or (s := self.r.wn.synsets(c.lemma_.lower(), "n")) and s[0].lexname() == "noun.person") for c in v.children)) and any(f["at"] > v.idx and (f["unit"] in ("money", "") or f.get("coin")) and price(v, f) for f in figures(doc.text))), None)
        if m is None: return
        for k, e in self.library.items():
            if self.nouns[k][0] == "trader" and self.fits(e["era"]) and any(self.same(g, w) for g in goods for w in self.nouns[k][1]): return m, {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}

    def cuffed(self, text):
        """Those the words say are locked up: as many as are said, or only the handcuffs."""
        m = re.search(r"\b(two|three|four|five|six|[2-6]) (men|women|people|suspects|members)\s+(?:(?:are|were|was|is|have|has|had|been|now|later|also|all|both|still|today|since|then|being|currently|presently|already|recently|immediately|quickly|finally|eventually|subsequently|initially|formally|publicly)\s+)*(?:in prison|in jail|jailed|imprisoned|arrested|locked up)\b", text, re.I)
        if not m: return
        many = {"2": "two", "3": "three", "4": "four", "5": "five", "6": "six"}.get(m[1], m[1].lower()); who = m[2].lower() if m[2].lower() in ("men", "women") else "(?:men|women|people)"
        for k, e in self.library.items():
            if re.match(rf"{many} {who}\b.*\bcuffed\b", e["subject"], re.I) and self.fits(e["era"]): return m, {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}

    def same(self, a, b):
        x, y = (self.r.wn.synsets(w, "n")[:1] for w in (a, b))
        return bool(x and y) and x == y or min(len(a), len(b)) > 4 and (a.endswith(b) or b.endswith(a))

    def of(self, thing, words):
        k = self.shelf(thing, words)
        if k: e = self.library[k]; return {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}
        why = "no true picture in the library, and a stranger or a real building would mislead"
        made_of = any(c.dep_ in ("compound", "nmod") for c in thing["tok"].children)   # a salami sandwich is not any sandwich
        named = self.sort_of(thing["head"])
        for title in filter(None, () if not self.r.object(thing["head"]) else (thing["pair"], named, None if named or made_of else thing["head"] if self.r.senses(thing["head"])[0].lexname() in ("noun.food", "noun.plant", "noun.animal") else None)):
            one = self.r.wn.morphy(title, "n") or title; hit = self.wiki.lead(one)
            living = self.r.senses(thing["head"])[0].lexname() in ("noun.animal", "noun.plant", "noun.food", "noun.body") and not re.match(r"(?:process|act|activity|practice)\b", hit.get("about") or "", re.I)   # a toad looks the same in any year
            if hit.get("file") and (living or self.dated(hit)) and (self.of_it(hit, title) or self.of_it(hit, one)): return self.photo(hit, title if title == named else thing["said"])
            why = hit.get("why") or ("its photograph is from another time" if not self.dated(hit) else "its article is about something else")
        self.lacks.setdefault(thing["said"].lower(), why)

    def meant_by(self, s, script, text):
        """A picture of what the reader says these words mean: the person's own, the thing's own article, or the plain object that was there."""
        if s["sort"] == "person": return look if (name := s.get("who")) and (look := self.named({"name": name, "person": True}, script)) else self.plain(s, text)
        title = s.get("article") or ""
        if s["sort"] == "object" and title[1:].islower() and (art := self.plain({**s, "object": s.get("object") or title}, text)) and art.get("library"): return art   # an everyday thing: the clean picture on the shelf, not whatever leads its article
        if title and s["sort"] != "idea":
            hit = self.wiki.lead(title); asks, called = ({w for w in re.findall(r"[a-zà-ÿ0-9]+", n.lower()) if w not in ("the", "of", "and")} for n in (title, hit.get("title", "")))
            if hit.get("file") and called and (asks <= called or called <= asks) and self.dated(hit) and not re.search(r"screenshot|screen shot|logo", hit["file"], re.I): return self.photo(hit, s["words"])
            self.lacks.setdefault(title, hit.get("why") or "its article is about something else, or its photograph is from another time")
        if (art := self.plain(s, text)) or s["sort"] != "place": return art
        return next((a for t in self.r.nlp(f"{s['words']}. {re.split(r' (?:where|that|which|who|when|whose|used|behind|near|for) ', s.get('is') or '')[0]}") if t.pos_ == "NOUN" and self.r.wn.synsets(t.lemma_.lower(), "n") and self.r.wn.synsets(t.lemma_.lower(), "n")[0].lexname() in ("noun.location", "noun.artifact", "noun.object", "noun.plant", "noun.group") and (a := self.plain({**s, "object": t.lemma_}, text))), None)

    def plain(self, s, text):
        """The plain thing that was there: a picture must hold its noun and whatever kind of it was said. A gift card is not any card."""
        thing = re.sub(r"^(?:an? |the |some )?(?:(?:stack|pile|heap|set|pair|bundle) of )?", "", s.get("object") or "", flags=re.I)
        if not thing: self.lacks.setdefault(s["words"], "nothing that was there can be pictured"); return
        core = [t for t in self.r.nlp(re.split(r" (?:showing|with|of|on|in|at|behind|from|holding)\b", thing)[0]) if t.pos_ in ("NOUN", "PROPN", "ADJ", "VERB")]
        if not core: return
        head, kinds = core[-1].lemma_.lower(), [t.lemma_.lower() for t in core[:-1] if t.pos_ in ("NOUN", "PROPN")]
        own = {t.lemma_.lower() for t in core}
        if head in ("phone", "telephone", "cellphone") and self.year >= 2005: kinds = [k for k in kinds if k not in ("mobile", "cell", "smart")]; own = own - {"mobile", "cell", "smart", head} | {"smartphone"}   # the everyday one
        best = (0, None)
        if s["sort"] == "place" and self.r.wn.synsets("storey", "n")[0] in self.r.wn.synsets(head, "n"): self.lacks.setdefault(s["words"], "one storey of a building cannot be told from another, and the boards under foot are not it"); return
        person = any(x.lexname() == "noun.person" for x in self.r.senses(head)[:1]); said = {t.lower_ for t in self.r.nlp(s["words"]) if t.pos_ in ("ADJ", "VERB")}
        for k, e in self.library.items():
            h, held = self.nouns[k]; held = held | {w for x in e.get("with", ()) for w in x.split()}; used = s["sort"] in ("crowd", "person") and h == "hand" and head in held   # what they are using is in somebody's hands
            if (h == head or self.same(h, head) or used) and (not kinds or kinds[-1] in held) and self.suits(e) and (n := 1 + len(own & held) + used - 2 * (k in self.seen) - .5 * bool(ALTERED.search(e["subject"]) and not ALTERED.search(s["words"]))) > best[0]:
                best = (n, {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout", **({"poses": list(e["moves"])} if used and e.get("moves") else {})})
        for p in self.props:
            h, held = self.read(p["subject"]); held = held | set(p["for"]); near = (h == head or self.same(h, head) or head in p["for"] and not person) and (not kinds or kinds[-1] in held)
            if (near or s["sort"] == "object" and said & set(p["for"])) and p["from"] <= self.year <= p["to"] and (n := 1 + len(own & held)) > best[0]: best = (n, self.purse(head, p, text) or {"archive": p["archive"], "subject": p["subject"], "medium": "photo", "kind": "cutout"})
        if best[1]: return best[1]
        if PRINTED & {head, *kinds}: self.lacks.setdefault(thing, "a photographed one would carry somebody else's name"); return
        told = [w for w in (sorted(self.told) if self.r.wn.morphy(head, "n") else ()) if len(w) > 2 and any(x.lexname() == "noun.substance" for x in self.r.wn.synsets(w, "n")[:4])] if not kinds or head in PLACES else []
        whole = [t.lemma_.lower() for t in core]; ways = [thing.lower(), *(" ".join(whole[a:z]) for a in range(len(whole)) for z in range(len(whole), a, -1) if z - a > 1), *(f"{w} {x}" for w in told for x in whole if x in PLACES), *([head] if len(whole) == 1 or head in PLACES else [])]
        for way in () if person else dict.fromkeys(ways):
            hit = self.wiki.lead(self.r.wn.morphy(way, "n") or way)
            if hit.get("file") and self.dated(hit) and (self.of_it(hit, way) or self.speaks(hit, way)) and not self.elsewhere(hit, way, s, text) and not re.search(r"\b(?:company|city|town|district|regency|village|film|album|song|band|novel)\b", hit["about"], re.I): return self.photo(hit, way)
        self.lacks.setdefault(thing, "no true picture of it")

    def sort_of(self, head):
        """The birds are emus once the story has said which birds."""
        top = self.r.wn.synsets(head, "n")[:1]
        if not top or top[0].lexname() not in ("noun.animal", "noun.plant"): return
        return next((w for w in sorted(self.told) if w != head and (s := self.r.senses(w)[:1]) and s[0].lexname() == top[0].lexname() and any(top[0] in p for p in s[0].hypernym_paths())), None)

    def purse(self, word, prop, said=""):
        """The wallet that opens: paid out, bare, or full, as the word has it. It holds old banknotes, so it is never a coin's wallet."""
        coins = self.told & {"token", "crypto", "blockchain", "cryptocurrency", "bitcoin", "stablecoin", "defi", "mixer", "coin"}; door = self.library.get("commons-new-hampshire-vault-door") or {}
        if "safe" in prop["subject"] and door.get("outcomes") and self.year >= 1900 and word in ("vault", "deposit", "treasury", "safe"):
            how = "empty" if re.search(r"\b(?:empty|bare|nothing (?:in|inside|there))\b", said, re.I) else "emptied" if re.search(r"\b(?:drained|emptied|cleared out|stolen)\b", said, re.I) else "full"
            if coins and how != "empty": return None
            return {"library": "commons-new-hampshire-vault-door", "subject": door["subject"], "medium": door["medium"], "kind": "cutout", "poses": list(door["outcomes"][how]), "poses_play": "once"}
        e = self.library.get("dpla-leather-strap-wallet") or {}
        if "wallet" not in prop["subject"] or not e.get("outcomes") or coins or not self.fits(e["era"]): return None
        how = "spent" if word in ("pay", "spend", "lose", "buy", "repay", "bribe") else "empty" if word in ("owe", "debt", "broke", "poor", "penniless", "poverty") else "full"
        return {"library": "dpla-leather-strap-wallet", "subject": e["subject"], "medium": e["medium"], "kind": "cutout", "poses": list(e["outcomes"][how]), "poses_play": "once"}

    def stands(self, doc, taken):
        """Plain objects that stand for what the words speak of, when nothing named has a true picture: a stethoscope for a doctor. Never for something the words say was not there."""
        from stage_sense import stated
        out = []
        for t in doc:
            w = t.lemma_.lower(); w = "examine" if w in ("look", "stare", "peer") and t.pos_ == "VERB" and any(c.lower_ in ("closely", "carefully", "again") for c in t.children) else "report" if w == "account" and t.head.lemma_ in ("read", "audit", "publish", "examine", "check", "file", "inspect") else w   # the books, not a bank account
            if t.pos_ not in ("NOUN", "VERB") and not (t.pos_ == "PROPN" and not self.r.wn.synsets(w)) and not (t.pos_ == "ADJ" and t.dep_ in ("appos", "dobj", "pobj", "nsubj")) or t.is_stop or t.i in taken or t.ent_type_ in ("MONEY", "PERSON"): continue
            if any(c.dep_ == "neg" or c.lower_ in ("no", "without") for c in t.children) or t.head.lower_ == "without" or t.dep_ == "dobj" and any(c.dep_ == "nsubj" and c.lower_ in ("neither", "nobody", "none") or c.dep_ == "nsubj" and any(g.lower_ in ("no", "neither") for g in c.children) for c in t.head.children) or t.pos_ == "NOUN" and any(c.dep_ == "neg" for c in t.head.children): continue
            if w == "spend" and any(c.dep_ in ("dobj", "npadvmod") and (s := self.r.wn.synsets(c.lemma_.lower(), "n")) and (s[0].lexname() == "noun.time" or c.lemma_.lower() in ("time", "life")) for c in t.children): continue   # time spent is not money
            if t.dep_ == "pobj" and t.head.lower_ == "like": continue   # shot out like bullets: there were none
            if w == "sign" and t.pos_ == "NOUN": continue   # a sign on a gate is not a signature
            if w == "arrest" and not (t.pos_ == "VERB" and t.tag_ in ("VBN", "VBD")): continue   # a warrant for her arrest is not an arrest
            pair = t.nbor(-1).lower_ + " " + w if t.i and t.nbor(-1).pos_ in ("NOUN", "ADJ") else None
            if t.dep_ in ("nsubj", "nsubjpass", "dobj") and t.head.lemma_ in BROKEN and not (t.dep_ == "nsubj" and any(c.dep_ == "dobj" for c in t.head.children)) and stated(t.head): pair = f"{BROKEN[t.head.lemma_]} {w}"   # "the plate shattered" is a shattered plate
            if w == "liquidator": w = "auditor"   # the dictionary's first liquidator is a murderer
            for p in self.props:
                near = pair in p["for"] or w in p["for"] and self.meant(t, w) or t.pos_ == "NOUN" and any(self.kind(w, x) for x in p["for"])
                if not near or set(p.get("not", ())) & self.told and pair not in p["for"] or not p["from"] <= self.year <= p["to"] or p["archive"] in self.seen: continue
                used_as = t.pos_ == "VERB" and any(h.name() in ("tool.n.01", "fastener.n.02") for s in self.r.wn.synsets(w, "n") if s.lexname() == "noun.artifact" for path in s.hypernym_paths() for h in path) and any(any(s.lexname() == "noun.artifact" for s in self.r.wn.synsets(c.lemma_.lower(), "n")[:2]) for c in [*t.children, *(g for k in t.children if k.dep_ == "ccomp" for g in k.children)] if not (c.lower_.endswith("ing") and any(s.lexname() == "noun.act" for s in self.r.wn.synsets(c.lower_, "n"))) and c.dep_ in ("dobj", "nsubjpass") or c.dep_ == "nsubj" and c.head.i != t.i)
                if t.pos_ == "VERB" and not used_as and re.search(rf"\b{re.escape(w)}s?\b", p["subject"]): continue   # a computer that booted wore no boots
                hues = HUES & {c.lower_ for c in t.children}
                if hues and HUES & set(p["subject"].split()) - hues: continue   # a white car is not shown as a red one
                literal = t.pos_ == "NOUN" and w in p["for"][:3] and self.r.wn.synsets(w, "n")[0].lexname() in ("noun.artifact", "noun.communication") or w in p["subject"].split() or w in re.sub(r"s\b", "", p["subject"]).split()
                out.append((3 * literal + (t.dep_ in ("nsubj", "nsubjpass", "dobj", "ROOT")) + .5 * (w in p["for"]) + .3 * (t.pos_ == "NOUN"), t, p, literal and t.pos_ != "VERB"))
        return sorted(out, key=lambda x: -x[0])

    def meant(self, t, w):
        """Whether the sentence uses the word the way its object shows it: a cut of the takings is no pair of scissors. Words with one plain meaning are not listed."""
        if w not in self.senses: return True
        rule = self.senses[w]; said = {x.lemma_.lower() for x in t.sent if x.i != t.i}
        if rule is None or rule.get("pos") and t.pos_ != rule["pos"] and not (rule["pos"] == "NOUN" and t.pos_ == "PROPN"): return False
        return not rule.get("with") or bool(said & set(rule["with"]))

    @functools.lru_cache(maxsize=None)
    def kind(self, a, b):
        """Whether a is a kind of b, one or two steps up: a surgeon is a doctor."""
        x, y = (self.r.wn.synsets(w.replace(" ", "_"), "n")[:1] for w in (a, b))
        if not x or not y or x[0].lexname() != "noun.person": return False
        up = x[0].hypernyms(); return y[0] in up or any(y[0] in h.hypernyms() for h in up)

    def elsewhere(self, hit, asked, s, text):
        """Whether a photograph is of another named place than the one these words name: New York's floor is not Toronto's."""
        if s["sort"] not in ("organization", "place") or not re.search(r"\b[A-Z]", s["words"]): return False
        name = hit["file"][5:].rsplit(".", 1)[0]; near = f"{asked} {text} {hit['title']}".lower(); town = lambda w: any(x.instance_hypernyms() and x.lexname() == "noun.location" for x in self.r.wn.synsets(w, "n"))
        return any(w.lower() not in near and (w.isupper() and w not in ("DSC", "IMG", "DSCF") or town(w)) for w in re.findall(r"\b(?:[A-Z]{3,}|[A-Z][a-z]{3,})\b", name))

    def speaks(self, hit, asked):
        """An article under another name that is plainly about what was asked: a drill rig is a drilling rig."""
        told = re.findall(r"[a-z]+", f"{hit['title']} {hit['about']}".lower()); words = [w for w in re.findall(r"[a-z]+", asked.lower()) if len(w) > 2]
        return len(words) > 1 and all(any(t.startswith(w[:max(3, len(w) - 2)]) for t in told) for w in words)

    def of_it(self, hit, title):
        """Its article must be called what was said, not something the encyclopedia sends the words on to."""
        plain = lambda t: [w.lemma_.lower() for w in self.r.nlp(t.lower())]
        return plain(hit["title"]) == plain(title)

    def dated(self, hit): return self.year >= 1990 and (not hit.get("taken") or hit["taken"] >= self.year - 60) or bool(hit.get("taken")) and self.year - 40 <= hit["taken"] <= self.year + 20

    def photo(self, hit, said): return {"archive": hit["file"], "subject": f"{said}: {hit['about'] or hit['title']}", "medium": "photo", "kind": "print"}

    def named(self, name, script):
        asked = {w for w in re.findall(r"[a-z]+", name["name"].lower())}
        for k, e in self.library.items():
            if len(asked) > 1 and asked <= set(re.findall(r"[a-z]+", e["subject"].lower())) and self.fits(e["era"]): return {"library": k, "subject": e["subject"], "medium": e["medium"], "kind": "cutout"}
        if name["name"].isdigit(): return
        hit = self.wiki.lead(name["name"])
        if name["person"] and not hit.get("file"): hit = self.wiki.who(name["name"], self.year, script)
        if not hit.get("file"): self.lacks.setdefault(name["name"], hit["why"]); return
        if re.search(r"screenshot|screen shot", hit["file"], re.I): self.lacks.setdefault(name["name"], "its article's picture is a screenshot"); return
        if not name["person"] and " " not in name["name"] and any(name["name"].lower() in s.lemma_names() for s in self.r.wn.synsets(name["name"].lower(), "n")) and all(not s.instance_hypernyms() for s in self.r.wn.synsets(name["name"].lower(), "n")) and not {w for w in re.findall(r"[a-z]{4,}", hit["about"].lower())} & set(re.findall(r"[a-z]{4,}", script.lower())): self.lacks.setdefault(name["name"], "it is also an everyday word, and the article is about something else"); return
        if not name["person"] and " " not in name["name"] and any(not s.instance_hypernyms() for s in self.r.wn.synsets(name["name"].lower(), "n")) and re.search(r"\b(?:species|genus|bird|animal|plant|fruit|tree|insect|fish|mammal|common name|astronomical|natural|celestial|mineral|food)\b", hit["about"], re.I): self.lacks.setdefault(name["name"], "it is also an everyday word, and the picture would show that instead"); return   # Kestrel the company is not a bird
        asks, title = ({w for w in re.findall(r"[a-zà-ÿ0-9]+", n.lower()) if w not in ("the", "of", "and")} for n in (name["name"], hit["title"]))
        if not name["person"] and not (asks <= title or title <= asks or name["name"].lower() == "".join(w[0] for w in hit["title"].lower().split() if w not in ("of", "the", "and", "for"))): self.lacks.setdefault(name["name"], f"the encyclopedia answers with {hit['title']}, which is something else"); return
        about = {w for w in re.findall(r"[a-z]{4,}", hit["about"].lower())}; name["person"] = name["person"] or bool(re.search(r"\(\d{4}[–-]\d{4}\)|\bborn \d{4}|\(born ", hit["about"]))   # its article gives a life
        if name["person"] and name["name"].split()[-1].lower() not in hit["title"].lower() and not re.search(r"\(\d{4}[–-]\d{4}\)|\bborn \d{4}|\(born ", hit["about"]):
            shows = set(re.findall(r"[a-zà-ÿ]{4,}", hit["file"][5:].lower())) & (asks | set(re.findall(r"[a-zà-ÿ]{4,}", hit["title"].lower())) | {w.lower() for w in re.findall(r"\b[A-Z][a-z]{3,}", script)})
            if self.year >= 1850 and not shows: self.lacks.setdefault(name["name"], f"only {hit['title']} has a picture, and it does not show who is named"); return
            return self.photo(hit, name["name"])   # her name leads to the event she is known for
        if name["person"]:
            if not alive(hit, self.year) and not about & {t for t in re.findall(r"[a-z]{4,}", script.lower())}: self.lacks.setdefault(name["name"], f"Wikipedia's {hit['title']} ({hit['about']}) may be someone else"); return
            if hasattr(self.wiki, "tells") and self.wiki.tells(hit["title"], name["name"], script) is not True: self.lacks.setdefault(name["name"], f"Wikipedia's {hit['title']} ({hit['about']}) has nothing to do with this story"); return
            return {"person": hit["title"], "subject": hit["title"], "medium": "photo", "kind": "cutout"}
        if re.search(r"\b(?:agency|company|corporation|organi[sz]ation|bank|newspaper|police|manufacturer|city|town|airport|district)\b", hit["about"], re.I): return
        return self.photo(hit, name["name"])


VOW = re.compile(r"\b(?:unsinkable|harmless|(?:most|more) powerful(?:ly)?|strongest|largest ever|foolproof|fireproof|indestructible|impossible|infallible|safest|perfectly safe|completely safe|guarante\w+|promis\w+|assur\w+|swore|vowed|insisted|never fail|would never|could never|too big to fail|most secure)\b", re.I)


def bears(t):
    """What an action is done by and to, or what a quality is said of."""
    near = [*t.children, *([t.head] if t.dep_ in ("amod", "acomp", "attr") else []), *(t.head.children if t.dep_ in ("acomp", "attr", "conj") else ())]
    return {c.lemma_.lower() for c in near if c.pos_ in ("NOUN", "PROPN") and c.dep_ not in ("npadvmod",)}


# what people were told or thought -> what then happened; the gap between the two is the story's irony
GAPS = [(r"locked|secure[ds]?|untouchable|nobody could (?:ever )?|no one could (?:ever )?|risk-free|guarantee\w*|safe(?:ly)?\b(?! house)", r"moved|stole|stolen|hacked|leaked|withdrew|drained|vanished|disappeared|emptied|robbed|broke in|gone"),
        (r"free|cheap|no cost|for nothing|interest-free", r"owed|had paid|paid back|in debt|repossess\w*|took the|seized"),
        (r"laugh\w*|refused|insulted|ignored|mocked|turned (?:it|him|her|them) down|dismissed|rejected|ridiculed|fired|not interested|lost his job|sent (?:him|her|them) away", r"bankrupt\w*|worth (?:more|over|about)|(?:was|were|been) right|proved|closed|collapsed|won the|begged|apologi[sz]ed"),
        (r"would (?:crash|fail|stop|think|collapse|end|fall)|predicted|feared|warned|panic\w*|doomed|end of the world", r"(?:almost |absolutely )?nothing happened|never came|still (?:there|standing|running)|was fixed"),
        (r"supposed to|meant to|designed to|to stop|to protect|to help|to save", r"could not|did not|died|killed|made (?:it|things) worse|instead|spread|poison\w*"),
        (r"perfect\b|flawless|spotless|model (?:employee|citizen|student)|trusted|respected|(?:most|best) (?:honest|loyal|respected|admired|powerful|advanced|powerfully)", r"fake|forged|empty|missing|stole|fraud|sank|lied|had been|crashed|arrested|confessed")]
GAPS = [(re.compile(rf"\b(?:{a})", re.I), re.compile(rf"\b(?:{b})\b", re.I)) for a, b in GAPS]


def gap(doc, told, aired):
    """A belief from the last three scenes, or this scene's own earlier sentence, that these words undo."""
    for a, b in GAPS:
        came = b.search(doc.text)
        if not came: continue
        for name, old in reversed(told if a.pattern.startswith("\\b(?:perfect") else told[-3:]):   # a boast is remembered longer than a remark
            was = a.search(old.text)
            if not was or name in aired: continue
            nouns = lambda d: {t.lemma_.lower() for t in d if t.pos_ in ("NOUN", "PROPN") and t.ent_type_ not in ("DATE", "TIME", "MONEY", "CARDINAL")}
            linked = nouns(old) & nouns(doc) or any(t.pos_ == "PRON" and t.dep_ in ("nsubj", "nsubjpass", "dobj", "poss", "pobj") for t in doc)
            if linked or name == told[-1][0] and "laugh" in a.pattern: return {"scene": name, "at": came.start(), "gap": True, "why": f"\"{came[0]}\" undoes \"{was[0].strip()}\""}
    return None


def against(doc, told, aired=()):
    """Where a scene turns against an earlier one: a promise and what came of it, or the same thing said with the opposite word. Tone alone is beyond this."""
    from nltk.corpus import wordnet as wn
    sign = next((m for m in re.finditer(r"\b(?:but|yet|however|instead|in fact|turned out|the real|actually|except|only|therefore misread|not|never|no)\b", doc.text, re.I)), None)
    mine = {t.lemma_.lower(): t for t in doc if t.pos_ in ("NOUN", "VERB", "ADJ") and not t.is_stop}
    echo = re.search(r"\bstill (\w+ing)\b", doc.text)
    if echo:
        act = next(t for t in doc if t.idx == echo.start(1)).lemma_.lower(); first = next((n for n, old in told if any(t.lemma_.lower() == act for t in old)), None)
        if first: return {"scene": first, "at": echo.start(), "why": f"it comes back to \"{echo[1]}\""}
    fell = re.search(r"\b(?:sank|sunk|fell|fall out|missing|hit|died|killed|collapsed|failed|crashed|broke|burned|exploded|destroyed|arrested|bankrupt|lost|stole|stolen|escaped|vanished)\b", doc.text, re.I)
    for name, old in told if fell else ():
        vow = VOW.search(old.text); both = {t.lemma_ for t in old if t.pos_ == "PROPN"} & {t.lemma_ for t in doc if t.pos_ == "PROPN"} | ({t.lemma_ for t in old if t.pos_ == "NOUN"} & {t.lemma_ for t in doc if t.pos_ == "NOUN"})
        if not vow: continue
        t = next((t for t in doc if t.idx == fell.start()), None); struck = [c for c in (t.children if t is not None else ()) if c.dep_ in ("nsubj", "nsubjpass", "dobj")]
        told_of = {x.lemma_ for x in old if x.idx > old.text.index(vow[0])} if re.match(r"promis|guarante|assur|swore|vowed|insist", vow[0], re.I) else both   # a promise is about what was promised, not about who made it
        same = both & told_of and (any(c.pos_ == "PRON" or c.lemma_ in both & told_of for c in struck))
        near = re.match(r"harmless|safest|perfectly safe|completely safe", vow[0], re.I) and re.match(r"fall out|died|killed|broke", fell[0], re.I) and len(told) - [n for n, _ in told].index(name) <= 3   # called safe, and then people were hurt
        same = same or vow[0].lower() == "unsinkable" and re.match(r"sank|sunk", fell[0], re.I) and any(c.pos_ == "PRON" for c in struck)
        line = next(s.text for s in old.sents if vow[0] in s.text)
        if (same or near) and line not in aired: return {"scene": name, "at": fell.start(), "claim": line, "key": vow[0], "cue": words_at(doc.text, fell.start(), 2), "why": f"\"{fell[0]}\" against the claim \"{vow[0]}\""}
    for name, old in reversed(told):
        theirs = {t.lemma_.lower() for t in old if t.pos_ in ("NOUN", "VERB", "ADJ") and not t.is_stop}; shared = theirs & set(mine)
        for w, t in mine.items():
            opposite = {a.name().lower() for x in wn.synsets(w)[:4] for l in x.lemmas() if l.name().lower() == w for a in l.antonyms()} & theirs
            if opposite and bears(t) & {x for o in old if o.lemma_.lower() in opposite for x in bears(o)}: return {"scene": name, "at": t.idx, "why": f"\"{t.text}\" against \"{min(opposite)}\""}
        vow = re.search(r"\b(?:promis\w*|guarante\w*|supposed|expected|to stop|to copy|unsinkable|safest?|secur\w*|cheer\w*|swore|vow\w*|claim\w*|insist\w*|assur\w*|needed to|warned|said (?:it|he|she|they))\b", old.text, re.I)
        if sign and shared and (vow or sign[0].lower() in ("but", "the real", "in fact", "turned out", "instead")): return {"scene": name, "at": sign.start(), "why": f"\"{sign[0]}\" turns on " + ", ".join(sorted(shared)[:2]) + (f" after \"{vow[0]}\"" if vow else "")}
    return None


def tells(file, text, script, year, sofar=None):
    """Whether one of the article's pictures may stand here: it names something of this story, comes from its time and gives nothing away."""
    name = file[5:].rsplit(".", 1)[0]; words = set(re.findall(r"[A-Za-z]{4,}", name.lower())); dates = [int(y) for y in re.findall(r"(?<!\d)(1[89]\d\d|20\d\d)(?!\d)", name)]
    own = {w.lower() for w in re.findall(r"(?<![.!?] )(?<!^)\b[A-Z][a-z]{3,}", script)}
    own -= {m[1].lower() for m in re.finditer(r"\b([A-Z][a-z]+) (?:[A-Z][\w.]* )?([A-Z][a-z]+)\b", script) if m[2].lower() not in name.lower()}   # another John is not this John
    if not words & own or year < 1990 and dates and min(dates) > year + 20: return False
    if year < 1840 and not any(int(y) > 1840 for y in re.findall(r"\b(1[89]\d\d|20\d\d)\b", text)) and not re.search(r"\b(?:paint|engrav|draw|etch|portrait|map|chart|illustrat|woodcut|litho|print)", name, re.I): return False   # no camera saw it
    if year < 1960 and not any(d <= year + 20 for d in dates) and re.search(r"\b(?:deck|interior|inside|cabin|room|hall|corridor|office|kitchen|cell)s?\b", name, re.I): return False   # an old place as it is lit and fitted out today
    if re.search(r"\b(?:certificate|grave|tomb\w*|memorial|monument|cartoon|stamp|banner|superimposed|model|replica|parks?|plaque|poster|signature|exhibit\w*|cemetery)\b", name, re.I): return False
    if re.search(r"\bbridge\b", name, re.I) and not re.search(r"\bbridge\b", script, re.I): return False
    if re.search(r"\bmus[eé]+\w*", name, re.I) and not re.search(r"\bmuseum\b", script, re.I): return False   # where it is kept today is not where it happened
    HIT = r"\b(?:knock\w*|explo\w+|burst|collaps\w+|sank|crash\w*|struck|hit|burn\w*|flood\w*|kill\w*|died|destroy\w*|broke|shot|swept|quake)\b"; come = re.search(HIT, text if sofar is None else sofar, re.I)
    def days(s): return [(int(m[5] or 0), "JanFebMarAprMayJunJulAugSepOctNovDec".index((m[2] or m[3])[:3]) // 3, int(m[1] or m[4])) for m in re.finditer(rf"\b(?:(\d{{1,2}})(?:st|nd|rd|th)? ({MONTH[3:-1]})|({MONTH[3:-1]}|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.? (\d{{1,2}})(?:st|nd|rd|th)?)\b(?:,? (\d{{4}}))?", s)]
    struck = [d for s in sentences(script) if re.search(HIT, s, re.I) for d in days(s)]; out = days(name); early = struck and out and min(struck)[0] and 0 < out[0][0] and out[0] < min(struck)   # printed before any day it could have happened, year and all
    if not come and (re.search(r"\b(?:disaster|flood|damage\w*|rubble|ruins|destr\w+|collapsed?|post)\b", name, re.I) or re.search(rf"\b{MONTH[:-1] + '|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)'}\.? \d{{1,2}}, \d{{4}}", name) and not early and re.search(HIT, script, re.I)): return False   # the wreckage, and the next day's paper, wait for the wreck
    return not {w for w in words if re.match(r"(?:sink|sank|aftermath|wreck|death|dead|crash|ruin|fire|explo|arrest|debris)", w)} - set(re.findall(r"[a-z]+", text.lower()))


def words_at(text, start, most=3):
    """The words spoken from here, for a cue: only as many as stay inside the phrase."""
    m = re.match(r"[^\s,.;:!?]+(?:\s+[^\s,.;:!?]+){0,%d}" % (most - 1), text[start:]); return m[0].strip("\"'“”‘’") if m else ""


def a_ship(name, about, script):
    """Whether the script or the picture's own article says this name is a ship. A harbour or a bridge near one is not."""
    n, v = re.escape(name), rf"(?:{VESSEL.pattern})(?!\s+(?:port|terminal|dock|yard|museum|company|line|operator|canal|route|crossing|service)s?\b)"
    if re.search(v, about, re.I) or re.search(rf"{v}(?:,? (?:called|named))?,? (?:the )?{n}\b|\b{n},?(?: is| was)? an? (?:\w+ ){{0,3}}?{v}", script, re.I): return True
    return bool(re.search(rf"\b{n}\b[^.!?]{{0,60}}?{v}|{v}(?:(?! as | like | than )[^.!?]){{0,30}}?\b{n}\b", script, re.I)) and not re.search(r"\b(?:bridge|tower|harbou?r|port|river|sea|ocean|canal|island|street|museum|palace|building|statue|stadium|hotel|field)\b", name, re.I)


GONE = re.compile(r"\b(?:sank|sunk|foundered|shattered|exploded|burned down|burnt down|was destroyed|were destroyed|blew up)\b", re.I)
BACK = re.compile(r"\b(?:rais\w+|lifted|salvag\w+|recover\w+|found|repair\w*|rebuil\w+|restor\w+|museum|wreck\w*|today|before|earlier|had been|had sailed)\b", re.I)


def short(line, key):
    """The part of a sentence worth typing: the clause that holds its key words. A page that repeats the voice word for word is a caption."""
    parts = [p.strip(" ,;:") for p in re.split(r"[,;:]\s+(?:and |but |so |then )?|,?\s+(?:because|so that|while)\s+|,\s+(?:which|who)\s+", line.rstrip(".!?"))]
    held = [p for p in parts if key and key.lower() in p.lower() and len(p.split()) > 4 and not re.match(r"(?:his|her|their|its|a|an) (?:\w+ ){1,8}(?:that|firm|company)\b", p, re.I) and not re.fullmatch(r"(?:(?:in|on|by|at|after|every|within|about)\s+)?(?:\w+\s+){0,3}(?:years?|months?|weeks?|days?|hours?|minutes?|later|ago|\d{4})(?:\s+later)?", p, re.I)]
    return min(held, key=len) if held and len(line.split()) > 9 else line


def quoted(text): return next((m for m in re.finditer(r"[\"“]([^\"”]{6,90})[\"”]", text)), None)


def plan(script, reader=None, wiki=None, library=None, effects=True, reading=None):
    """`reading` is one reader's account of the script (see reading.py). Without it the words are read by rule alone."""
    import whereabouts
    import money_sense, rise_sense, stage_sense
    if ledger := money_sense.rows(script): return money_sense.story(ledger, effects)
    script = re.sub(r"\s+", " ", script).strip(); reader = reader or Reader()
    if library is None: library = json.loads(LIBRARY.read_text()) if LIBRARY.exists() else {}
    years = [int(y) for y in re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", script)]; year = min(years) if years else 2020
    look = Pictures(reader, wiki or Wiki(), year, library); beats, thin, people, told, turns, who, laid, known, ship, aired, trail, gone = [], [], {}, [], [], None, {}, {}, None, set(), money_sense.Trail(figures, reader.nlp), set(); course, sure_of = rise_sense.Course(figures), []; look.told = {t.lemma_.lower() for t in reader.nlp(script) if t.pos_ in ("NOUN", "VERB") and not t.is_stop}; wiki = look.wiki; files = wiki.topic(script, reader.nlp(script)) if hasattr(wiki, "topic") else []
    whole = scenes(sentences(script)); room = [len(re.findall(r"[^\W_]+(?:[.,’'\-][^\W_]+)*", script)) // 15 - len(whole)]   # ten scenes a minute is as fast as a film may go
    waits, lines, script_end = [], {}, whole[-1][-1]
    if reading is not None:
        from reading import Reading
        reading = Reading(reading, sentences(script), script, figures)
    def parted(group):
        """A payment is drawn as money moving, which leaves no room for anything else: what else is seen in the same breath gets its own scene."""
        def pays(part): said = " ".join(part); doc = reader.nlp(said); return money_sense.Trail(figures, reader.nlp).scene(doc, lambda t, at: words_at(t, at, 2)) or any(f["unit"] == "money" for f in figures(said)) and any(t.pos_ == "VERB" and t.lemma_ in ("pay", "repay", "lend", "send", "borrow", "transfer") for t in doc)
        def seen(part): return not any(f["unit"] == "money" or f.get("coin") for f in figures(" ".join(part))) and any(t.pos_ == "NOUN" for _, t, _, literal in look.stands(reader.nlp(" ".join(part)), set()) if literal)
        if reading and len(group) == 1 and room[0] > 0 and (cut := reading.breaks(group[0])): room[0] -= 1; return [[group[0][:cut].rstrip()], [group[0][cut:]]]
        when = re.search(r"\b(1[5-9]\d\d|20\d\d)s?\b", " ".join(group)); look.year = int(when[1]) if when else look.year   # what could be seen then
        for k in range(1, len(group)):
            a, b = group[:k], group[k:]
            if room[0] > 0 and min(len(" ".join(p).split()) for p in (a, b)) >= 8 and (pays(a) and seen(b) and not pays(b) or pays(b) and seen(a) and not pays(a)): room[0] -= 1; return [a, b]
        return [group]
    for i, group in enumerate(part for group in whole for part in parted(group)):
        text = " ".join(group); doc = reader.nlp(text); figs = [f for f in figures(text) if not re.search(r"[A-Za-z]/$", text[:f["at"]])]; b = {"id": f"b{i + 1}", "narration": text, "assets": []}
        words = {t.lemma_.lower() for t in doc if t.pos_ in ("NOUN", "ADJ", "VERB")}; found = []
        of_then = lambda file: year >= 1990 or getattr(wiki, "taken", {}).get(file, 0) <= year + 20
        sofar = lambda text: " ".join([q["narration"] for q in beats] + [text])
        dated = re.search(r"\b(1[5-9]\d\d|20\d\d)s?\b", text); now = re.search(r"\b(?:today|nowadays|these days)\b", text, re.I)
        look.year = year = int(dated[1]) if dated else 2025 if now else year   # a story that runs for years has a year of its own in each scene
        def put(key, art, cue, at, thing=None):
            if not art or len(b["assets"]) > 3 or any(f["key"] == key for f in found) or not cue: return
            pic = art.get("library") or art.get("archive") or art.get("person"); old = look.seen.get(pic)
            if any(f["pic"] == pic for f in found) or pic in gone and not BACK.search(text): return   # what sank stays sunk until the story brings it back
            said_when = next((int(m[1]) for m in reversed(list(re.finditer(r"\b(1[5-9]\d\d|20\d\d)s?\b", text[:at]))) if not re.match(r"\s+[A-Z]{2,6}\b", text[m.end():]) and (re.search(rf"\b(?:in|since|by|until|from|before|after|during|of|{MONTH}(?: \d{{1,2}}(?:st|nd|rd|th)?,?)?)\s+$", text[:m.start()], re.I) or not re.match(r"\s+(?:[a-z]+\s+)?[a-z]+s\b", text[m.end():]))), year); aged = old and dated and old.get("person") and (not old.get("when") or abs(said_when - int(old["when"])) >= 3); old = None if aged or art.get("poses") and old and art["poses"] != old.get("poses") else old   # years later, the same person is shown anew
            if dated and art.get("person"): art = {**art, "when": str(said_when)}
            tag = re.sub(r"\W+", "-", key.lower())[:24].strip("-") or "thing"; tag += f"-{len(found)}" if tag == "record" or any(a["id"] == tag for a in b["assets"]) else ""
            a = {"id": tag, "cue": cue, "role": "support", **({"same_as": old["at"]} if old else {k: v for k, v in art.items() if k not in ("at", "was", "face")})}
            b["assets"].append(a); found.append({"key": key, "pic": pic, "at": at, "asset": a, "thing": thing, "new": not old, "shows": (old or art).get("subject", "")}); art = old or art; look.seen[pic] = {**art, "at": f"{b['id']}/{a['id']}", "was": old and old["at"]}
        for n in reader.names(doc):
            if n["person"]: people[n["name"].split()[-1]] = n["name"]
        for s in reading.of(text, "shows") if reading else ():
            if len(found) < 3: put(s["words"], look.meant_by(s, script, text), words_at(text, s["at"]), s["at"])
        for n in [n for n in reader.names(doc) if not reading or not any(n["name"].lower() in s["words"].lower() or s["words"].lower() in n["name"].lower() for s in reading.of(text, "shows"))] + [{"name": full, "person": True, "at": m.start(), "cue": m[0]} for last, full in people.items() if full not in text for m in [re.search(rf"\b{re.escape(last)}\b", text)] if m]:
            put(n["name"], look.named(n, script), n["cue"], n["at"])
            if n["person"]: people.setdefault(n["name"].split()[-1], n["name"])
        for last, (pic, full) in () if reading else known.items():   # "the tower" is the Eiffel Tower once that has been named, "two Comets" are more of the same
            def other_name(m): w = re.search(r"\b([A-Z][\w'’-]*)\s+$", text[:m.start()]); return w and w[1].lower() not in full and not doc.vocab[w[1].lower()].is_stop   # Tokyo Tower is not the Eiffel Tower
            m = next((m for m in re.finditer(rf"\b{re.escape(last)}s?\b", text, re.I) if not other_name(m)), None)
            if m and pic in look.seen and not any(f["pic"] == pic for f in found): put(last, look.seen[pic], words_at(text, m.start(), 2), m.start())
        for f in found:
            if not f["asset"].get("person") and not look.seen[f["pic"]].get("person") and len(f["key"].split()) > 1: known.setdefault(f["key"].split()[-1].lower(), (f["pic"], f["key"].lower().split()))
        things = [] if reading else reader.things(doc)
        for t in things:
            if text[t["at"]].isupper() and t["at"] and text[t["at"] - 2:t["at"] - 1] not in ".!?": continue   # Harbor the lending pool is not a harbour
            if not any(t["head"] in f["key"].lower().split() for f in found): put(t["pair"] or t["head"], look.of(t, words) or t["agent"] and look.deed(t, {x["head"] for x in things if not x["agent"]}), words_at(text, t["at"]), t["at"], t)
        faces = any(f["asset"].get("person") or look.seen[f["pic"]].get("person") for f in found)
        for v, room, art in look.court(doc):   # somebody named keeps their own face, and only the gavel joins it
            if room and (faces or art["library"] in look.seen) or len(found) > 2: continue
            spot = next((t for t in doc if room and t.lemma_.lower() in ("jury", "judge", "court", "trial", "courtroom")), v); held = len(found); put("court" if room else "verdict", art, words_at(text, spot.idx, 2), spot.idx)
            found[held:] = [{**f, "deed": {v.i} | {t.i for t in doc if t.lemma_.lower() in ("court", "judge", "jury", "trial", "sentence", "convict", "guilty")}} for f in found[held:]]
            if room and len(found) > held: found[-1]["asset"]["role"] = "hero"
        for v, art in look.crowd(doc):
            if len(found) > 2 or art["library"] in {a.get("library") for a in look.seen.values()} or any(f["at"] == v.idx for f in found): continue
            held = len(found); put("crowd", art, words_at(text, v.idx, 2), v.idx); found[held:] = [{**f, "deed": {v.i}} for f in found[held:]]
            if len(found) > held and not faces: found[-1]["asset"]["role"] = "hero"
        for v, art in look.doing(doc, bool(people)):
            if len(found) < 3 and not any(f["at"] == v.idx for f in found): held = len(found); put(v.lemma_.lower(), art, words_at(text, v.idx, 2), v.idx); found[held:] = [{**f, "deed": {t.i for c in v.children if c.dep_ in ("dobj", "nsubjpass") for t in c.subtree}} for f in found[held:]]
        if sold := look.dealer(doc, things): put("seller", sold[1], words_at(text, sold[0].idx), sold[0].idx)
        if held := look.cuffed(text): put("prisoners", held[1], words_at(text, held[0].start()), held[0].start())
        said = sorted((m.start(), full) for full in people.values() for m in re.finditer(rf"\b{re.escape(full.split()[-1])}\b", text))
        back = re.search(r"\b(he|she|him|his|her)\b", text, re.I)
        other = any(t.pos_ == "PROPN" and t.ent_type_ not in ("ORG", "GPE") and t.dep_ in ("nsubj", "nsubjpass") and back and t.idx < back.start() for t in doc)
        her = VESSEL.search(script) and re.search(r"\b(?:she|her)\b", text, re.I)
        if back and her:
            back = None if not re.search(r"\b(?:he|him|his)\b", text, re.I) else back
            if back: back = re.search(r"\b(?:he|him|his)\b", text, re.I)
        if back and not reading and not said and not other and who and look.seen.get(who): put(back[0].lower(), look.seen[who], words_at(text, back.start()), back.start())
        if said: who = next((f["pic"] for f in found if said[-1][1].split()[-1].lower() in f["key"].lower() and f["asset"].get("person", look.seen[f["pic"]].get("person"))), None)   # no picture of him means no picture, never the man before him
        if her and ship in look.seen and not WOMAN.search(script): put(her[0].lower(), look.seen[ship], words_at(text, her.start()), her.start())   # a ship is "she"; with a woman in the story it could be either, so neither is shown
        m = VESSEL.search(script) and hasattr(wiki, "whole") and not ship and next((m for m in re.finditer(r"\bthe ([A-Z][a-z]{3,})\b", text) if not any(m[1].lower() in f["key"].lower() for f in found)), None)
        if m and (file := wiki.whole(m[1])): put(m[1].lower(), {"archive": file, "subject": f"a scale model of the {m[1]}, the whole ship seen against a plain background", "medium": "photo", "kind": "cutout"}, words_at(text, m.start(1), 1), m.start(1))
        for file in files:
            mine = {w for w in re.findall(r"[a-z]{4,}", file.lower())} & {w.lower() for w in re.findall(r"[A-Za-z]{4,}", text) if w[0].isupper() or w.lower() in words}
            mine -= {w for w in mine if w.capitalize() in MONTH} | {w.lower() for e in doc.ents if e.label_ in ("GPE", "NORP") for w in e.text.split()}   # a photograph of the ship is not a picture of Sweden
            mine -= {m[1].lower() for m in re.finditer(r"\b([A-Z][a-z]+) (?:[A-Z][\w.]* )?([A-Z][a-z]+)\b", script) if m[2].lower() not in file.lower()}   # another John is not this John
            mine -= {n.split()[-1].lower() for n in people.values() if (m := re.search(rf"([A-Z][\w.]*)[ _]{re.escape(n.split()[-1])}\b", file)) and not any(m[1].lower() in full.lower().split() for full in people.values())}   # the brothers' father is not the brothers
            mine -= {w for f in found for w in re.findall(r"[a-z]+", f["key"].lower())}
            who_in = [n for n in people.values() if n.split()[-1].lower() in file.lower()]
            if who_in and (any(f["asset"].get("person") or look.seen[f["pic"]].get("person") for f in found) or not any(n.split()[-1] in text for n in who_in)): continue   # he is on the table already, or these words are not about him
            if mine and len(found) < 2 and file not in look.seen and of_then(file) and tells(file, text, script, year, sofar(text)) and wiki.cleared(file): word = max(mine, key=len); face = any(n.split()[-1].lower() in file.lower() for n in people.values()); m = re.search(rf"\b{word}\w*", text, re.I); run = re.match(r"[A-Z]\w+(?: [A-Z]\w+)*", text[m.start():]); word = run[0].lower() if run else word; put(word, {"archive": file, "subject": file[5:].rsplit(".", 1)[0], "medium": "photo", "kind": "print"}, words_at(text, m.start()), m.start()); look.seen.get(file, {}).update({"face": True} if face else {})
        if (not found if reading else sum("deed" not in f for f in found) < 2 and len(found) < 3):   # a lone picture is given company from the same words
            taken = {t.i for f in found for t in doc if f["at"] <= t.idx < f["at"] + len(f["key"]) or t.i in f.get("deed", ())}; used = set()
            for _, t, p, literal in look.stands(doc, taken):
                if reading and t.pos_ != "VERB" or len(found) > 1 + any("deed" in f or f["asset"].get("person") or look.seen[f["pic"]].get("person") for f in found) or t.i in used or p["archive"] in {f["pic"] for f in found}: continue
                used.add(t.i); purse = look.purse(t.lemma_.lower(), p, text)
                if purse and look.seen.get(purse["library"], {}).get("poses") == purse["poses"]: continue
                held = len(found); put(t.lemma_.lower(), purse or {"archive": p["archive"], "subject": p["subject"], "medium": "photo", "kind": "cutout"}, words_at(text, t.idx, 2), t.idx); found[held:] = [{**f, "stands": not literal} for f in found[held:]]
        for v in doc:   # strangers take a thing: a hand reaches in for it; what holds together bursts: the thing we were looking at shakes
            by = next((c for h in (v, v.head) if h is v or v.dep_ == "conj" for c in h.children if c.dep_ == "nsubj"), None)
            if by is None or v.pos_ != "VERB" or not stage_sense.stated(v): continue
            goods = next((f for c in v.children if c.dep_ == "dobj" for f in found if (f.get("thing") and f["thing"]["tok"].i == c.i or c.idx <= f["at"] + len(f["key"]) - 1 < c.idx + len(c.text)) and not f.get("stands") and not look.seen[f["pic"]].get("person")), None); hand = look.library.get("hand-held-out")
            if v.lemma_ in ("take", "seize", "confiscate", "repossess", "grab", "snatch") and goods and hand and look.fits(hand["era"]) and len(found) < 3 and by.pos_ == "NOUN" and any(s.lexname() == "noun.person" for s in reader.wn.synsets(by.lemma_.lower(), "n")[:1]):
                held = len(found); put(v.lemma_, {"library": "hand-held-out", "subject": hand["subject"], "medium": hand["medium"], "kind": "cutout"}, words_at(text, v.idx, 1), v.idx); found[held:] = [{**f, "deed": {v.i}} for f in found[held:]]
            if v.lemma_ in stage_sense.BURSTS and by.pos_ == "NOUN" and beats and len(found) < 3 and not any(c.dep_ == "dobj" for c in v.children) and any(h.name() in ("fastener.n.02", "joint.n.03", "joint.n.05", "seam.n.01") for s in reader.wn.synsets(by.lemma_.lower(), "n")[:2] for path in s.hypernym_paths() for h in path) and not any(by.idx <= f["at"] + len(f["key"]) - 1 < by.idx + len(by.text) for f in found):
                whole_of = {f["pic"] for f in laid.get(beats[-1]["id"], []) if f["pic"] in look.seen and not f.get("stands") and not look.seen[f["pic"]].get("person")}; pic = next(iter(whole_of)) if len(whole_of) == 1 else None   # rivets and seams belong to the thing they hold together
                if pic: put(by.lower_, look.seen[pic], words_at(text, by.idx, 2), by.idx)
        if not found:   # the ship, again: what the words name has been on the table before
            for t in doc:
                pic = t.pos_ == "NOUN" and t.dep_ in ("nsubj", "nsubjpass", "dobj") and any(c.lower_ in ("the", "its", "his", "her", "their") for c in t.children) and next((f["pic"] for q in reversed(list(laid.values())) for f in q if f["key"].rstrip("s") == t.lemma_.lower() and not f.get("stands") and f["pic"] in look.seen and not look.seen[f["pic"]].get("person")), None)
                if pic: put(t.lemma_.lower(), look.seen[pic], words_at(text, t.idx, 2), t.idx); break
        said_it = next((t for t in doc if t.lower_ == "it" and t.dep_ == "nsubj" and t.i < 2), None)
        if said_it is not None and beats and found and len(found) < 3:   # "it was tall, and it leaked": the thing we were just looking at
            was = next((t.lemma_.lower() for t in told[-1][1] if t.dep_ in ("nsubj", "nsubjpass") and t.head.dep_ == "ROOT" and t.pos_ == "NOUN"), None) if told else None
            pic = next((f["pic"] for f in laid.get(beats[-1]["id"], []) if was and f["pic"] in look.seen and not look.seen[f["pic"]].get("person") and re.search(rf"\b{re.escape(was)}\b", look.seen[f["pic"]].get("subject", ""), re.I)), None)
            if pic: put("it", look.seen[pic], words_at(text, said_it.idx, 2), said_it.idx)
        for f in found:   # ships are named with "the"
            m = re.search(rf"\bthe ({re.escape(f['key'])})\b", text, re.I)
            if m and m[1][0].isupper() and not look.seen[f["pic"]].get("person") and a_ship(m[1], look.seen[f["pic"]]["subject"], script): ship = f["pic"]
        turn, claim = against(doc, told, aired), None
        if not turn or not turn.get("claim"): turn = gap(doc, told, aired) or turn
        if turn and turn.get("gap"): aired.add(turn["scene"])   # a claim is held against the story once
        if turn and turn.get("claim"): aired.add(turn["claim"])
        if turn:
            old = next((f for q in reversed(beats) if q["id"] == turn["scene"] for f in q["assets"]), None); pic = old and (old.get("library") or old.get("archive") or old.get("person") or next((k for k, v in look.seen.items() if v["at"] == old.get("same_as")), None))
            if turn.get("claim"): claim = turn
            elif pic and len(found) < 3: put("before", look.seen[pic], words_at(text, turn["at"]), turn["at"])
            turns.append({"scene": b["id"], "against": turn["scene"], "because": turn["why"]})
        told.append((b["id"], doc)); found.sort(key=lambda f: f["at"]); b["assets"] = [f["asset"] for f in found]; shape(b, text, doc, figs, found, things, whereabouts, not reading)
        if claim and "route" not in b:
            for k in ("scale", "flow"): b.pop(k, None)
            b["assets"] = [a for a in b["assets"] if "document" not in a][:2]; paper(b, claim["claim"], text, claim["key"], claim["cue"])
        elif i and not turn and b["assets"] and "headline" not in b and b["shot"] in ("hero", "collage") and all("same_as" in a for a in b["assets"]) and beats[-1]["shot"] != "document" and group[-1] != script_end and not any(f["pic"] == ship for f in found):
            paper(b, min(group, key=lambda s: abs(len(s.split()) - 9)), text)   # a face already seen has nothing new to say; the words do
        board = reading.board(text, trail, lambda t, at: words_at(t, at, 2)) if reading else trail.scene(doc, lambda t, at: words_at(t, at, 2))
        if board and "route" not in b and not claim:
            for k in ("scale", "headline"): b.pop(k, None)
            b["assets"] = [a for a in b["assets"] if "document" not in a][:2]; b["shot"] = "flow"; b["flow"] = board
            for q in board["nodes"]:
                face = next((f for f in found if f["asset"] in b["assets"] and not f.get("stands") and q["label"].lower().split()[-1] in f["key"].lower().split()), None)
                if face: q["asset"] = face["asset"]["id"]
            b["assets"] = [a for a in b["assets"] if any(q.get("asset") == a["id"] for q in board["nodes"])]; lead(b)
        chart = reading.chart(text) if reading else course.scene(text, group); lead_man = next((v for v in look.seen.values() if v.get("person")), None)
        if chart and not {"route", "flow"} & set(b) and not any(f["key"] in ("court", "verdict") for f in found):   # a verdict is seen given, whatever the sum
            if not any(f["asset"].get("person") or look.seen[f["pic"]].get("person") for f in found): b["assets"] = b["assets"][:3]; put("beside", lead_man, words_at(text, 0), 0)   # whose rise and fall it is
            folk = {f["asset"]["id"] for f in found if look.seen[f["pic"]].get("person")}; b["assets"].sort(key=lambda a: a["id"] not in folk)
            for k in ("scale", "headline"): b.pop(k, None)
            b["assets"] = [a for a in b["assets"] if "document" not in a][:1]; b["shot"] = "figure" if "figure" in chart else "trend"; b[b["shot"]] = chart.get("figure", chart); lead(b)
        elif course.alone and not {"route", "flow"} & set(b): waits.append((b, course.alone))
        if b.get("trend") and course.drawn: lines[b["id"]] = course.drawn
        legal = [(s, k) for s in group if (k := rise_sense.standing(s))]; sure_of += [{"scene": b["id"], "says": s, "standing": k} for s, k in legal]
        open_ = next((s for s, k in legal if k in ("alleged", "charged", "denied")), None)
        if open_: b["assets"] = [a for a in b["assets"] if not any(f["asset"] is a and (f.get("stands") or "deed" in f) for f in found)]   # a baited trap beside a man not yet tried says he did it
        if open_ and not {"route", "flow", "trend", "figure"} & set(b):   # what nobody has proved is shown as somebody's words, never as a thing that happened
            for k in ("scale", "headline"): b.pop(k, None)
            b["assets"] = [a for a in b["assets"] if "document" not in a][:1]; m = next(p.search(open_) for k, p in rise_sense.SURE if p.search(open_)); paper(b, open_, text, m[0])
        if not b["assets"] and not {"route", "flow", "trend", "figure"} & set(b):
            here = {t.lemma_.lower() for t in doc if t.pos_ in ("NOUN", "PROPN", "VERB") and len(t.lemma_) > 3} | {t.lower_ for t in doc if len(t.text) > 3 and t.pos_ in ("NOUN", "PROPN")}
            here |= {n.split()[-1].lower() for n in people.values()} if re.search(r"\b(?:he|she|him|her|his)\b", text, re.I) else set(); props = {f["pic"] for q in laid.values() for f in q if f.get("stands")}
            spare = next((f for f in files if f not in look.seen and here & set(re.findall(r"[a-zà-ÿ]+", f[5:].lower())) and of_then(f) and tells(f, text, script, year, sofar(text)) and not any(n.split()[-1].lower() in f.lower() for n in people.values() if n.split()[-1] not in text and not re.search(r"\b(?:he|she|him|her|his)\b", text, re.I)) and wiki.cleared(f)), None)
            count = lambda art: sum(m.lower() in script.lower() for m in [art["subject"]]) + sum(a.get("same_as") == art["at"] for q in beats for a in q["assets"])
            back = (look.seen.get(ship) if ship not in gone or BACK.search(text) else None) or max((v for k, v in look.seen.items() if not v.get("person") and not v.get("face") and k not in gone and k not in props), key=count, default=None)
            key = max(group, key=lambda s: (len(figures(s)), -abs(len(s.split()) - 9)))
            before = " ".join(q["narration"] for q in beats).lower()
            stranger = her and ship not in look.seen or any(t.pos_ == "PROPN" and t.dep_ in ("nsubj", "nsubjpass") and t.text.lower() not in before for t in doc) or any(n["name"].lower() not in before and any(n["at"] <= t.idx < n["at"] + len(n["name"]) and t.dep_ in ("nsubj", "nsubjpass") for t in doc) for n in reader.names(doc))
            own = lead_man and not stranger and re.search(r"\b(?:it|its|the (?:company|firm|business|startup|machine|exchange|app|coin))\b", text, re.I) and rise_sense.arc([" ".join(s) for s in scenes(sentences(script))])
            if own and (b.get("headline") or not figures(key)): back = lead_man; spare = None
            if not back or stranger or figures(key) and not b.get("headline"): paper(b, key, text)
            elif spare: put("scene", {"archive": spare, "subject": spare[5:].rsplit(".", 1)[0], "medium": "photo", "kind": "print"}, words_at(text, 0), 0); b["assets"][0]["role"] = "hero"; b["shot"] = "hero"
            else:
                goer = next((t for t in doc if t.lower_ in ("he", "she", "they") and t.dep_ == "nsubj" and t.head.lemma_.lower() in ("walk", "march", "run", "flee", "escape", "ride", "fly")), None); face = beats and next((look.seen[p] for p in (f["pic"] for f in laid.get(beats[-1]["id"], [])) if p in look.seen and look.seen[p].get("person")), None)
                if goer is not None and face: back = face   # who walked is whoever we were just with
                b["assets"] = [{"id": "again", "cue": words_at(text, 0), "role": "hero", "same_as": back["at"]}]; b["shot"] = "hero"
                found.append({"key": goer.lower_ if goer is not None and face else "it", "pic": next(k for k, v in look.seen.items() if v is back), "at": -10, "asset": b["assets"][0], "thing": None, "new": False, "shows": back.get("subject", "")})
            thin.append({"scene": b["id"], "says": text, "why": "none of its words has a true picture"})
        mood(b, text, i)
        if turns and turns[-1]["scene"] == b["id"]: b["mood"] = "tense"
        if GONE.search(text) and not DENIED.search(text):
            lost = {f["pic"] for f in found if not f["asset"].get("person") and re.search(rf"\b{'(?:she|her)' if f['key'] in ('she', 'her') else re.escape(f['key'].split()[-1])}\b[^.!?,]{{0,40}}?(?:{GONE.pattern})", text, re.I)}; gone |= lost
        laid[b["id"]] = found; kept = {a["id"] for a in b["assets"]}
        for f in found:
            if f["asset"]["id"] not in kept:   # never laid on the table, so nothing later can come back to it
                if f["new"]: look.seen.pop(f["pic"], None)
                else: look.seen[f["pic"]]["at"] = look.seen[f["pic"]]["was"]
        b["data_claims"] = [s for s in group if figures(s)]
        b["narrative_role"] = "opening" if not i else "turn" if turns and turns[-1]["scene"] == b["id"] else "evidence" if b["data_claims"] else "development"
        b["visual_intent"] = {"route": "Follow the journey the words describe on a surveyed map", "scale": "Weigh the two amounts against each other", "document": "Read the script's own words on paper", "flow": "Follow what passes from hand to hand", "trend": "Watch the number rise and fall", "figure": "See one number become another"}.get(b["shot"], "See the things named as they are named")
        beats.append(b)
    stages = {}; made = {"schema_version": "scene-plan-v1", "title": re.split(r"[.,;:]", script)[0][:70], "topic_domain": "investigation", "source_type": "plain_script", "beats": beats}
    for b, stage in zip(beats, rise_sense.arc([q["narration"] for q in beats])):
        b["mood"], colors = rise_sense.LOOK[stage]; stages[b["id"]] = stage
        if effects: b["colors"] = colors
    for b, one in waits:   # the first amount opens the chart that a later scene goes on with
        goes_on = any(q.get("trend") and (line := lines.get(q["id"], ("", None)))[0] == one["key"][0] and None in (line[1], one["key"][1], *([None] if line[1] == one["key"][1] else [])) and q["trend"].get("unit", "") == one["unit"] and all(q["trend"]["points"][0][k] == one["point"][k] for k in ("when", "value")) for q in made["beats"][made["beats"].index(b) + 1:])
        used = {a.get("same_as") for q in made["beats"] for a in q["assets"]}
        if goes_on and not any(f"{b['id']}/{a['id']}" in used for a in b["assets"] if not a.get("person")) and b["shot"] in ("hero", "collage", "document") and not b.get("document"):
            b.pop("headline", None); b["assets"] = [a for a in b["assets"] if a.get("person")][:1]; b["shot"] = "trend"; b["trend"] = {"unit": one["unit"], "points": [one["point"]]}
    if effects: missed = stage_sense.dress(made, [d for _, d in told], laid, turns, lambda text, at: words_at(text, at, 2))
    if effects and reading:
        for b in made["beats"]:
            if b.get("act") or b["shot"] not in ("hero", "collage", "reveal"): continue
            kept = {a["id"] for a in b["assets"]}; here = [f for f in laid[b["id"]] if f["asset"]["id"] in kept]
            does = reading.acts(b["narration"], here, {f["asset"]["id"] for f in here if look.seen.get(f["pic"], f["asset"]).get("kind") == "print"}, lambda t, at: words_at(t, at, 2))
            if does: b["act"] = does
    return made, {**({"read_but_not_in_the_words": reading.unheld} if reading else {}), "stages": stages, "how_sure": sure_of, "said_but_not_shown": missed if effects else [], "scenes_without_a_picture": thin, "turns": turns, "looked_for_and_not_found": look.lacks}


def paper(b, line, text, key=None, key_cue=None):
    """The script's own sentence, typed, with its telling words ringed."""
    if b["assets"]:
        for a in b["assets"]: a["role"] = "support"
    key = key or next((f["cue"] for f in figures(line)), None) or " ".join(re.sub(r"[.!?]$", "", line).split()[-3:])
    b["assets"].insert(0, {"id": "record", "kind": "document", "medium": "photo", "role": "hero", "cue": key_cue or words_at(text, text.index(line)), "subject": "creased cream typed record lying flat, seen from above, with worn edges",
                           "document": {"title": "", "lines": [(typed := line if key_cue else short(line, key))[0].upper() + typed[1:]], "key_line": key, "key_cue": key_cue or key}}); b["shot"] = "document"


def shape(b, text, doc, figs, found, things, whereabouts, weigh=True):
    """What kind of shot the evidence itself asks for, strongest claim first; a plain look at the things named is the fallback."""
    spots, routes, gone = {}, [], []
    for one in sentences(text):
        at = text.index(one); read = whereabouts.analyze_sentence(one)
        for p in [*read["places"], *(r[k] for r in read["relations"] for k in ("origin", "destination"))]:
            if "span" in p and not p.get("moved"): p["span"] = (p["span"][0] + at, p["span"][1] + at); p["moved"] = True
        spots.update({p["name"]: p for p in read["places"]})
        if not DENIED.search(one): routes += [r for r in read["relations"] if r["kind"] == "route"]; gone.append(one)
    for a, z in ((a, z) for a in spots.values() for z in spots.values() if not routes and a is not z):
        if re.search(rf"\bfrom {re.escape(text[slice(*a['span'])])}\b[^.!?]*\b(?:to|for|into|towards?) (?:the )?{re.escape(text[slice(*z['span'])])}\b", " ".join(gone), re.I): routes = [{"origin": a, "destination": z}]
    for road in routes:
        for k in ("origin", "destination"):
            if road[k]["name"] == "New York" and not re.search(r"New York State|upstate", text): road[k] = {**road[k], "lat": 40.713, "lon": -74.006}   # the gazetteer answers with the middle of the state
    if routes:
        stops = []
        for r in routes:
            if stops and r["origin"]["name"] != stops[-1]["place"]: continue   # a second, separate trip is not another leg of the first
            for p in (r["origin"], r["destination"]):
                if not any(p["name"] == s["place"] for s in stops): stops.append({"place": p["name"], "lat": round(p["lat"], 3), "lon": round(p["lon"], 3), "cue": text[p["span"][0]:p["span"][1]] if "span" in p else p["name"]})
        b["shot"] = "route"; b["assets"] = b["assets"][:1]; b["route"] = {"stops": stops, **({"carrier": b["assets"][0]["id"]} if b["assets"] else {})}; return lead(b)
    q = SAID.search(text) or quoted(text)
    if q:
        line = q[1]; bearer = [f for f in found if f["thing"] and f["at"] <= q.start() <= f["at"] + len(f["key"])] if len(found) > 2 else []   # the page is the label, so the box that wore it can go; what was really inside stays
        b["assets"] = [a for a in b["assets"] if not any(a is f["asset"] for f in bearer)][:2]; paper(b, line, text); return
    money = [f for f in figs if f["unit"] == "money" and f["n"] > 0] + [f for f in figs if not f["unit"] and any(g["unit"] == "money" for g in figs) and re.search(r"\b(?:fetch|cost|worth|sell for|pay|paid|get)\W+(?:\w+\W+)?$", text[:f["at"]], re.I)]
    pair = sorted(money, key=lambda f: f["at"])[:2]; alike = [[g for g in figs if g["unit"] == u] for u in sorted({f["unit"] for f in figs} - {"money", "", "year", "month", "day"}) if not u.isupper()]; gauge = next((k for k in alike if len({f["n"] for f in k}) > 1), None)
    if gauge: b["assets"] = b["assets"][:2]; return paper(b, next((s for s in sentences(text) if gauge[0]["cue"] in s and gauge[1]["cue"] in s), text), text)
    if weigh and len(pair) > 1 and pair[0]["n"] != pair[1]["n"] and found:
        cur = next((f["cur"] for f in pair if f["cur"]), ""); [p.update(display=cur + p["display"]) for p in pair if not p["cur"]]; near = [min(found, key=lambda f: abs(f["at"] - p["at"])) for p in pair]
        if near[0] is near[1] and len(found) > 1: near[1] = next(f for f in found if f is not near[0])
        b["shot"] = "scale"; b["scale"] = {"items": [{"label": n["key"].capitalize() if near[0] is not near[1] else p["display"], "value": p["n"], "display": p["display"], "cue": p["cue"], "asset_id": n["asset"]["id"]} for p, n in zip(pair, near)]}
        return lead(b)
    hands = [(f, next((v for v in [f["thing"]["tok"].head] if v.pos_ == "VERB" and v.lemma_.lower() in MOVES), None)) for f in found if f["thing"] and f["thing"]["agent"]]
    hands = [(f, v) for f, v in hands if v is not None]
    if len(hands) > 1:
        goods = next((f for f in found if f["thing"] and not f["thing"]["agent"]), None); ids = [f["asset"]["id"] for f, _ in hands]
        b["shot"] = "flow"; b["flow"] = {"nodes": [{"id": x, "asset": x, "cue": f["asset"]["cue"]} for x, (f, _) in zip(ids, hands)],
            "edges": [{"from": x, "to": y, "value": 1, **({"carrier": goods["asset"]["id"]} if goods else {}), "cue": words_at(text, v.idx, 2)} for x, y, (_, v) in zip(ids, ids[1:], hands[1:])]}
        return lead(b)
    count = next((f for f in figs if not f["unit"] and f["n"] >= 40 and any(g["thing"] and g["thing"]["plural"] and 0 <= g["at"] - f["end"] < 22 for g in found)), None)
    if count:
        b["shot"] = "multiply"; item = next(g for g in found if g["thing"] and g["thing"]["plural"] and 0 <= g["at"] - count["end"] < 22); item["asset"].update(role="hero", count=count["n"])
        for a in b["assets"]:
            if a is not item["asset"] and a.get("role") == "hero": a["role"] = "support"
    else: b["shot"] = "reveal" if re.search(r"\b(?:inside|hidden|beneath|under|behind|found|discovered|revealed|turned out|secret)\b", text, re.I) and len(found) > 1 else "hero" if len(found) == 1 else "collage"
    tell = count or max((f for f in figs if f["n"] > 12 or f["unit"] in ("money", "%") or f.get("coin")), key=lambda f: (f["unit"] == "money" or f.get("coin", False), f["n"]), default=None)
    if tell:
        after = re.match(r"\s*(?:[a-z]+\s)?", text[tell["end"]:]); unit = {"mile": " MILES", "kilometre": " KM", "kilometer": " KM", "year": " YEARS", "month": " MONTHS", "day": " DAYS", "metre": " METRES"}.get(tell["unit"], "")
        b["headline"] = {"text": sure(text, tell) + unit, "cue": tell["cue"], "style": "torn"}
    else:
        stamp = re.search(r"\b(stolen|dead|arrested|guilty|banned|missing|cancelled|collapsed|destroyed|fake|forged)\b(?=[^\w]*$)", text, re.I)
        import rise_sense
        if stamp and stamp[1].lower() == "guilty" and rise_sense.standing(text) != "convicted" or stamp and DENIED.search(text): stamp = None   # nobody is stamped guilty on a charge
        if stamp: b["headline"] = {"text": stamp[1].upper(), "cue": stamp[1], "style": "stamp"}
    lead(b, found)


def sure(text, f):
    """The amount as firmly as the script says it, and of what."""
    before = re.search(r"\b(more than|over|up to|at least|about|around|roughly|nearly|almost)\s+$", text[:f["at"]], re.I); of = re.match(r"\s+([a-z]+s)\b(?! of)", text[f["end"]:])
    fall = re.match(r"\s+to\s+([$£€]?\d[\d,]*(?:\.\d+)?(?:\s+(?:thousand|million|billion|trillion|cents?))?)(?![\d.]*\d)", text[f["end"]:], re.I)
    return ((before[1] + " ") if before else "").upper() + f["display"].upper() + (" TO " + fall[1].upper() if fall else " " + of[1].upper() if of and not f["unit"] else "")


def lead(b, found=()):
    if b["assets"] and not any(a["role"] == "hero" for a in b["assets"]): next((f["asset"] for f in found if f["new"]), b["assets"][0])["role"] = "hero"
    for a in b["assets"]:
        if re.search(rf"\b(?:rang|ringing|rings|buzz\w*)\b", b["narration"]) and "phone" in a["id"]: a["motion"] = "buzz"


def mood(b, text, i): b["mood"] = "tense" if GRIM.search(text) else "cold" if COLD.search(text) else "warm" if i % 2 else "calm"


if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit("Usage: python script_plan.py script.txt plan.json")
    source = Path(sys.argv[1])
    if source.resolve() in (Path(sys.argv[2]).resolve(), Path(sys.argv[2]).with_suffix(".notes.json").resolve()): sys.exit("The plan would overwrite the script; give it another name.")
    import money_sense
    if source.suffix.lower() in (".csv", ".tsv", ".json") and not money_sense.rows(source.read_text()): sys.exit("These rows cannot be read as payments. The planner needs who paid, who was paid and how much, in one currency.")
    made, notes = plan(source.read_text(), effects=True); out = Path(sys.argv[2]); out.write_text(json.dumps(made, indent=1, ensure_ascii=False)); out.with_suffix(".notes.json").write_text(json.dumps(notes, indent=1, ensure_ascii=False))
