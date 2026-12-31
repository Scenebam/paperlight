"""Where a sentence takes place: the places it names and the journeys it tells of. Paperlight's own; it shares no code with any other engine."""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path

import gazetteer

sys.path.append(str(Path(__file__).resolve().parents[1]))
from clippings import UA


@lru_cache(maxsize=1)
def _english():
    """The planner's small English model, to tell a town called Reading from someone reading."""
    try:
        import spacy
        return spacy.load("en_core_web_sm", disable=("ner",))
    except Exception:
        return None


WORD = re.compile(r"[^\W_'‘’]+(?:['‘’][^\W_'‘’]+)*")


CONNECTORS = {'of', 'the', 'and', 'de', 'del', 'la', 'le', 'van', 'von',
              'der', 'den', 'bin', 'al', 'el'}


HONORIFICS = gazetteer._HONORIFICS | {'president', 'chairman', 'chairwoman'}


COMMON_OPENERS = gazetteer._COMMON_OPENERS | {'in', 'at', 'on', 'by', 'for'}


# Function words that open English sentences. Capitalised only by position,
# they are never entities — 'Within fifty years...' must not birth an org
# called WITHIN. This is grammar, not a topic list: it generalises to every
# script because English prepositions and conjunctive adverbs are a closed
# class.
FUNCTION_WORDS = {
    'after', 'although', 'and', 'as', 'because', 'before', 'behind', 'beside',
    'between', 'beyond', 'but', 'despite', 'during', 'even', 'eventually',
    'finally', 'for', 'furthermore', 'however', 'if', 'in', 'indeed',
    'instead', 'just', 'meanwhile', 'moreover', 'nevertheless', 'next',
    'nonetheless', 'now', 'once', 'only', 'otherwise', 'over', 'since',
    'so', 'still', 'then', 'therefore', 'though', 'thus', 'today', 'under',
    'until', 'when', 'where', 'while', 'within', 'without', 'yet',
}


# Natural Earth contains many cities whose names are also common given names.
# They are valid places, but a bare mention is not strong enough evidence to
# move a camera. Context, a qualifier, or a non-personal grammatical frame can
# raise them later.
PERSON_NAME_CITIES = {
    'adelaide', 'alexandria', 'alice', 'austin', 'aurora', 'bethlehem',
    'charlotte', 'florence', 'georgia', 'helena', 'jackson', 'katherine',
    'lincoln', 'logan', 'madison', 'marie', 'victoria', 'savannah', 'sierra',
    'sydney', 'regina', 'richmond', 'roseau', 'saint george', 'san jose',
}


# Place names whose ordinary meaning is genuinely ambiguous even though the
# gazetteer contains one answer. The safe autonomous choice is to lower
# confidence unless the sentence supplies explicit geopolitical context.
AMBIGUOUS_GEOPOLITICAL = {
    'georgia': {
        'state': re.compile(r'\b(?:u\.?s\.?|usa|united states|american|state\s+of\s+georgia|atlanta)\b', re.I),
        'country': re.compile(r'\b(?:country\s+of\s+georgia|caucasus|tbilisi|europe\w*|asia\w*)\b', re.I),
    },
    'congo': {
        'state': re.compile(r'\b(?:brazzaville|republic\s+of\s+the\s+congo)\b', re.I),
        'country': re.compile(r'\b(?:drc|democratic\s+republic|kinshasa)\b', re.I),
    },
    'korea': {
        'state': re.compile(r'\b(?:north\s+korea|pyongyang)\b', re.I),
        'country': re.compile(r'\b(?:south\s+korea|seoul)\b', re.I),
    },
}


MOVEMENT_RE = re.compile(
    r'\b(?:route|journey|travel\w*|'
    r'moved?|moving|move|migration|migrate\w*|export\w*|import\w*|ship\w*|'
    r'left|leav\w*|depart\w*|arriv\w*|return\w*|headed?|relocat\w*|entered?|'
    r'flight\w*|flew|fly|fleeing|fled|escape\w*|visit\w*|supply\s+chain|trade|'
    r'transport\w*|cross\w*|sail\w*|expand\w*|spread\w*)\b', re.I)


SPORT_CONTEXT_RE = re.compile(
    r'\b(?:football|soccer|match|final|league|cup|season|goal[sd]?|score[sd]?|'
    r'fixture|derby|beat|defeated|drew|drawn|won|lost)\b', re.I)


POLYSEMOUS_MOVEMENT_RE = re.compile(
    r'\b(?:went|go(?:es|ing)?|run(?:s|ning)?|ran)\b', re.I)


ELECTORAL_CONTEXT_RE = re.compile(
    r'\b(?:election\w*|electoral|candidate\w*|campaign\w*|office|votes?|voters?|poll\w*|parliament)\b', re.I)


def _movement_evidence(context: str) -> bool:
    if MOVEMENT_RE.search(context):
        return True
    return bool(POLYSEMOUS_MOVEMENT_RE.search(context) and
                not ELECTORAL_CONTEXT_RE.search(context))


PRODUCT_MODEL_CONTEXT_RE = re.compile(
    r'\b(?:model|device|phone|smartphone|camera|rocket|aircraft|airliner|'
    r'car|truck|vehicle|chip|processor|console|version|generation|'
    r'released|launched|unveiled|announced|using|powered|bought)\b', re.I)


COMMON_ROLE_NOUNS = {
    'voter', 'voters', 'researcher', 'researchers', 'scientist', 'scientists',
    'engineer', 'engineers', 'doctor', 'doctors', 'worker', 'workers',
    'student', 'students', 'teacher', 'teachers', 'critic', 'critics',
    'witness', 'witnesses', 'resident', 'residents', 'official', 'officials',
    'investigator', 'investigators', 'consumer', 'consumers', 'user', 'users',
}


def wiki_summary(name: str):
    """Isolated lookup seam so tests and future offline entity banks can
    replace the live Wikipedia dependency without touching the analyzer."""
    try:
        import described
        return described._wiki_summary(name)
    except Exception:
        return None


GENERIC_CONCEPT_DESC_RE = re.compile(
    r'^(?:unit|type|form|kind|class|concept|term|process|practice|system|'
    r'operations?|total amount|person who)\b', re.I)


SOFTWARE_DESC_RE = re.compile(
    r'\b(?:neural network|language model|machine[- ]learning model|algorithm|software|programming language|'
    r'computing platform|parallel computing|application programming interface|operating system|'
    r'microarchitecture|graphics processing unit|file format|protocol)\b', re.I)


def _wiki_classes(name: str, summary: dict):
    try:
        import described
        desc = summary.get('description') or ''
        if described._looks_like_person(name, summary):
            return 'person', 0.93
        # Wikipedia redirects ordinary sentence-initial words to concept
        # articles ('Shares' -> 'Share (finance)'). Those articles describe a
        # class of thing, not a named organisation/product, and must not
        # produce false logo evidence.
        if GENERIC_CONCEPT_DESC_RE.search(desc.strip()):
            return None, 0.0
        if SOFTWARE_DESC_RE.search(desc):
            return 'thing', 0.86
        if described._ORG_HINTS.search(desc) and not described._is_work(desc):
            return 'org', 0.88
        if described._THING_HINTS.search(desc):
            return 'thing', 0.84
        # An exact Wikipedia article already resolves the dominant sense even
        # when it is neither a person/product nor an organisation. Treating
        # that as no evidence lets Wikidata fall through to a same-named
        # person ('Mona Lisa' -> actress, 'Persia' -> performer), which is a
        # much worse error than an unclassified visual subject.
        if described._NONPERSON.search(desc):
            return 'thing', 0.80
    except Exception:
        pass
    return None, 0.0


@lru_cache(maxsize=2048)
def wikidata_results(name: str) -> tuple:
    """Wikidata entity-search candidates. Wikidata's descriptions are much
    better disambiguation evidence than Wikipedia's exact-title endpoint:
    'Tesla' can be the company, unit, band or Nikola Tesla depending on the
    sentence. The raw search is cached; context scoring stays per sentence."""
    try:
        from clippings import kept, keep
        cached = kept('wikidata-search', name)
        if cached is not None:
            return tuple(cached.get('value') or ())
    except Exception:
        pass
    try:
        q = urllib.parse.urlencode({
            'action': 'wbsearchentities', 'search': name,
            'language': 'en', 'format': 'json', 'limit': 7})
        req = urllib.request.Request(
            'https://www.wikidata.org/w/api.php?' + q,
            headers=UA)
        data = json.loads(urllib.request.urlopen(req, timeout=10).read())
        rows = tuple({'label': x.get('label') or '',
                      'description': x.get('description') or '',
                      'qid': x.get('id') or ''}
                     for x in data.get('search', []))
    except Exception:
        # transient failure: answer empty for now, never cache it
        return ()
    try:
        from clippings import keep
        keep('wikidata-search', name, {'value': list(rows)})
    except Exception:
        pass
    return rows


@lru_cache(maxsize=2048)
def wikidata_sitelink_title(qid: str) -> str:
    """Canonical enwiki article title for a Wikidata item ('' when absent)."""
    if not qid:
        return ''
    try:
        q = urllib.parse.urlencode({'action': 'wbgetentities', 'ids': qid,
                                    'props': 'sitelinks', 'format': 'json'})
        req = urllib.request.Request('https://www.wikidata.org/w/api.php?' + q,
            headers=UA)
        data = json.loads(urllib.request.urlopen(req, timeout=6).read())
        return str((((data.get('entities') or {}).get(qid) or {})
                    .get('sitelinks') or {}).get('enwiki', {}).get('title') or '')
    except Exception:
        return ''


def _classify_description(desc: str) -> tuple[str | None, float]:
    try:
        import described
        # A biographical birth marker outweighs institutional words in an
        # office-holder description: 'General Secretary of ... Party ...
        # (born 1953)' is still a person, not the party. Works of art remain
        # excluded below because their descriptions do not carry birth facts.
        if re.search(r'\b(?:car model|sports car|convertible|automobile|aircraft|rocket|telescope|satellite|device|console|processor|chip)\b', desc, re.I):
            return 'thing', 0.87
        # Software and models are things, even when their descriptions say
        # 'network' or 'platform' the way a broadcaster's or company's would.
        if SOFTWARE_DESC_RE.search(desc):
            return 'thing', 0.86
        if re.search(r'\bborn\b|\(\d{3,4}[–-]\d{0,4}\)', desc, re.I):
            return 'person', 0.86
        if described._PERSON_HINTS.search(desc):
            if not described._NONPERSON.search(desc):
                return 'person', 0.86
        if re.search(r'\b(?:passenger train|train service|rail service|airline service|invented device|electronic device)\b', desc, re.I):
            return 'thing', 0.84
        if described._ORG_HINTS.search(desc) and not described._is_work(desc):
            return 'org', 0.84
        if described._THING_HINTS.search(desc):
            return 'thing', 0.80
    except Exception:
        pass
    return None, 0.0


def _kind_context_bonus(kind: str, context: str) -> float:
    c = context.lower()
    org = re.search(r'\b(?:company|corporation|stock|shares|ceo|earnings|'
                    r'warehouse|announced|released|launched|founded|acqui\w*|profit|revenue|'
                    r'investor\w*|employees|market share|valuation|football|soccer|'
                    r'club|team|match|league|season|goal[sd]?|stadium)\b', c)
    person = re.search(r'\b(?:he|she|his|her|born|said|wrote|invested|'
                       r'founded|led|became|died|brother|sister|mother|father|son|daughter|wife|husband)\b', c)
    thing = re.search(r'\b(?:device|model|released|launched|smartphone|rocket|'
                      r'car|console|chip|camera|product|using|version)\b', c)
    food = re.search(r'\b(?:fruit|food|tree|orchard|juice|crop|farm\w*|eat)\b', c)
    bonus = 0.0
    if kind == 'org' and org:
        bonus += 0.10
    if kind == 'person' and person:
        bonus += 0.08
    if kind == 'thing' and thing:
        bonus += 0.08
    # A food sentence is strong evidence AGAINST the technology-company
    # reading of a name like Apple. Absence of a hit is safer than a wrong card.
    if kind in {'org', 'thing'} and food and not thing:
        bonus -= 0.18
    if kind == 'person' and org and not person:
        bonus -= 0.08
    return bonus


@lru_cache(maxsize=1)
def _english_words() -> frozenset[str]:
    """System dictionary seam for recognising ordinary capitalised sentence
    openers. Missing dictionaries degrade to the closed function-word list;
    this never blocks named-entity resolution."""
    words = set()
    for fn in ('/usr/share/hunspell/en_US.dic', '/usr/share/dict/words'):
        try:
            with open(fn, encoding='utf-8', errors='ignore') as fh:
                for line in fh:
                    words.add(line.split('/', 1)[0].strip().lower())
        except Exception:
            continue
        if words:
            break
    return frozenset(words)


def _is_english_word(word: str) -> bool:
    words = _english_words()
    w = word.lower()
    return w in words or (w.endswith('s') and len(w) > 3 and w[:-1] in words)


# Town names that are also everyday English words. Used when neither a system
# dictionary nor the spaCy model is available, so the guard never silently
# disappears in a slim production image.
COMMON_WORD_TOWNS = frozenset(
    'young reading nice bath mobile orange sale wells hope liberty independence '
    'normal split mesa bend march deal ware early marion union progress plenty '
    'eureka paradise opportunity fortune cool sandy mission'.split())


def _common_word_opener(text: str, word: str) -> bool:
    w = word.casefold()
    if w in COMMON_WORD_TOWNS or _is_english_word(word):
        return True
    try:
        nlp = _english()
        if nlp is not None:
            doc = nlp(text[:200])
            for tok in doc:
                if tok.text == word:
                    return tok.pos_ in {'ADJ', 'VERB', 'ADV', 'NOUN', 'AUX'}
    except Exception:
        pass
    return False


def _sentence_initial(text: str, pos: int) -> bool:
    pre = text[:pos].rstrip()
    return not pre or pre.endswith(('.', '!', '?', '\n'))


# A name in the possessive that owns a venue is a business, not a person:
# "Denny's restaurant", "Joe's diner", "McDonald's outlet".
VENUE_NOUNS = (r'restaurant|diner|caf[eé]|coffee shop|bar|pub|bakery|store|shop|supermarket|garage|kitchen|hotel|'
               r'motel|inn|bistro|grill|steakhouse|pizzeria|chain|franchise|outlet|branch|brewery|club|cinema')


def _venue_possessive(name: str, context: str) -> bool:
    return bool(re.search(r'\b' + re.escape(name.strip()) + r"['’]s\s+(?:\w+\s+)?(?:" + VENUE_NOUNS + r')\b',
                          context or '', re.I))


def classify_entity(name: str, context: str = ''):
    """Return (kind, confidence, metadata); a possessive venue never resolves to a person."""
    kind, conf, meta = _classify_entity(name, context)
    if kind == 'person' and _venue_possessive(name, context):
        return 'org', 0.62, {'title': name.strip() + "'s", 'summary': 'business named in the script',
                             'qid': '', 'resolver': 'venue-possessive'}
    return kind, conf, meta


def _classify_entity(name: str, context: str = ''):
    """Return (kind, confidence, metadata). Wikipedia exact-title evidence is
    preferred for full names; Wikidata search resolves ambiguous short names.
    The returned name remains the script's spoken surface form upstream."""
    exact = wiki_summary(name)
    if exact:
        kind, conf = _wiki_classes(name, exact)
        if kind:
            # Exact-title Wikipedia evidence is strong, but a generic exact
            # title can still be the wrong sense in a sports report. Let
            # Wikidata's contextual club candidates compete in that case.
            if not (kind == 'thing' and SPORT_CONTEXT_RE.search(context or '')
                    and not SOFTWARE_DESC_RE.search(exact.get('description') or '')):
                return kind, conf, {'title': exact.get('title') or name,
                                    'summary': exact.get('description') or '',
                                    'qid': exact.get('wikibase_item') or '',
                                    'resolver': 'wikipedia-exact'}
    cands = []
    for rank, item in enumerate(wikidata_results(name)):
        label = item['label']
        # The candidate must lexically belong to the spoken name. This avoids
        # turning 'Apple' into an unrelated article merely because it mentions it.
        # A bare single word must match exactly: 'Revenue' is not evidence for
        # the longer article 'revenue service'.
        ln, nn = gazetteer._norm(label), gazetteer._norm(name)
        bare_single = ' ' not in nn
        bare_expansion = bare_single and ln != nn
        surname_candidate = False
        if ln != nn and not (ln.startswith(nn + ' ') or nn.startswith(ln + ' ')):
            # Wikidata often gives a person's full article label while natural
            # narration uses only their surname ('Tesla', 'Curie'). Admit that
            # suffix candidate here, then require person evidence below.
            if bare_single and len(nn) >= 4 and ln.endswith(' ' + nn):
                label_head = ln.split()[0] if ln.split() else ''
                product_context = bool(
                    label_head and re.search(r'\b' + re.escape(label_head) + r'\b', context or '', re.I)
                    and PRODUCT_MODEL_CONTEXT_RE.search(context or '')
                    and re.search(r'\b(?:car model|sports car|convertible|automobile|aircraft|rocket|telescope|satellite|device|console|processor|chip)\b',
                                  item.get('description') or '', re.I))
                surname_candidate = not product_context
                bare_expansion = False
            else:
                continue
        if bare_expansion:
            tail = ln[len(nn):].strip().split() if ln.startswith(nn + ' ') else []
            corporate_tail = bool(tail and tail[0] in {
                'inc', 'incorporated', 'company', 'co', 'corp', 'corporation',
                'ltd', 'limited', 'llc', 'group', 'motors', 'airlines',
                'records', 'studios', 'laboratories', 'labs'})
            sports_tail = bool(
                tail and SPORT_CONTEXT_RE.search(context or '') and all(
                    t in {'f', 'fc', 'c', 'cf', 'sc', 'ac', 'afc', 'club',
                          'united', 'city', 'town', 'rovers', 'wanderers',
                          'athletic', 'hotspur', 'sporting', 'real'}
                    for t in tail))
            if not corporate_tail and not sports_tail:
                continue
        kind, base = _classify_description(item['description'])
        if not kind:
            continue
        if surname_candidate and kind != 'person':
            continue
        # Kinship grammar is strong evidence that a bare first name refers to
        # a person even when Wikidata's exact lexical match is a ship, unit,
        # place or artwork. Never let that lexical collision become visual
        # evidence for the wrong class of object.
        esc_name = re.escape(name.strip())
        kinship = bool(re.search(r'\b(?:brother|sister|mother|father|son|daughter|wife|husband|sibling)\s+(?:named\s+)?' + esc_name + r'\b',
                                 context or '', re.I))
        if kinship and kind != 'person':
            continue
        context_bonus = _kind_context_bonus(kind, context)
        score = base + context_bonus - rank * 0.025
        if kinship and kind == 'person':
            score += 0.24
        if surname_candidate:
            # A surname-only reference needs personal grammar nearby. Direct
            # pronouns/possessives are stronger evidence than a nearby company
            # noun ('Tesla founded the company... his name').
            personal = re.search(r'\b(?:he|she|his|her|born|died)\b', context, re.I)
            score += 0.18 if personal else -0.18
        if bare_expansion:
            # A bare common noun may expand to an exact institution only when
            # the sentence itself talks like a company/product sentence. This
            # admits 'Apple released...' but keeps 'Revenue doubled...' from
            # becoming a government agency.
            score -= 0.08
            if context_bonus <= 0:
                score -= 0.18
        if gazetteer._norm(label) == gazetteer._norm(name):
            score += 0.04
        cands.append((score, kind, item))
    if not cands:
        # Not every legitimate documentary subject has a Wikipedia/Wikidata
        # entry. A two-part capitalised name with explicit role or life-event
        # grammar is still safer as a low-confidence person than as no entity.
        if ' ' in name.strip():
            esc = re.escape(name.strip())
            role_before = re.search(
                r'\b(?:architect|scientist|writer|artist|musician|singer|actor|actress|'
                r'director|engineer|designer|athlete|footballer|politician|journalist|'
                r'doctor|researcher|composer|filmmaker|photographer|poet|novelist|chef|'
                r'entrepreneur)\s+' + esc + r'\b', context or '', re.I)
            life_event = re.search(
                esc + r'\b[^.?!]{0,90}\b(?:was born|born|died|said|wrote|'
                r'painted|designed|composed|directed)\b', context or '', re.I)
            personal_milestone = re.search(
                esc + r'\b([^.?!]{0,24})\bbecame\s+(?:the\s+)?(?:first\s+)?(?:woman|man|person)\b',
                context or '', re.I)
            if personal_milestone and re.search(
                    r'\b(?:a|an|the)\s+(?:athlete|woman|man|person|scientist|writer|artist|'
                    r'politician|doctor|researcher|engineer|designer)s?\s*$',
                    personal_milestone.group(1), re.I):
                locative_frame = re.search(
                    r'\b(?:at|in|inside|within)\s+(?:the\s+)?' + esc + r'\s*,',
                    context or '', re.I)
                if locative_frame:
                    personal_milestone = None
            if role_before or life_event or personal_milestone:
                return 'person', 0.74, {'resolver': 'grammatical-person'}
        if exact:
            kind, conf = _wiki_classes(name, exact)
            if kind:
                return kind, conf * .92, {'title': exact.get('title') or name, 'summary': exact.get('description') or '',
                                         'qid': exact.get('wikibase_item') or '', 'resolver': 'wikipedia-exact'}
        return None, 0.0, {}
    exact_qid = str((exact or {}).get('wikibase_item') or '')
    if exact_qid:
        for pos, row in enumerate(cands):
            if row[2].get('qid') == exact_qid:
                cands[pos] = (row[0] + 0.30, row[1], row[2])
                break
    cands.sort(key=lambda x: -x[0])
    score, kind, item = cands[0]
    canonical_title = wikidata_sitelink_title(item.get('qid') or '') or item['label']
    return kind, max(0.0, min(0.93, score)), {
        'title': canonical_title, 'summary': item['description'],
        'qid': item['qid'], 'resolver': 'wikidata-search'}


def _tokens(text: str) -> list[dict]:
    """Word tokens with possessive `'s` split off. A possessive is grammar,
    not part of an entity name: Katherine Johnson's -> Katherine Johnson + 's."""
    out = []
    for m in WORD.finditer(text):
        tok = m.group(0)
        mm = re.match(r"^(.+?)(['’]s)$", tok, re.I)
        if mm and len(mm.group(1)) > 1:
            out.append({'text': mm.group(1), 'start': m.start(),
                        'end': m.start() + len(mm.group(1))})
            out.append({'text': mm.group(2), 'start': m.start() + len(mm.group(1)),
                        'end': m.end()})
        else:
            out.append({'text': tok, 'start': m.start(), 'end': m.end()})
    return out


def _capitalish(tok: str) -> bool:
    return bool(tok) and (tok[0].isupper() or tok.isupper()
                          or any(c.isupper() for c in tok[1:]))


def _proper_runs(ts: list[dict]) -> list[list[dict]]:
    runs = []
    i = 0
    while i < len(ts):
        tok = ts[i]['text']
        if not _capitalish(tok) or tok.lower() in COMMON_OPENERS | FUNCTION_WORDS:
            i += 1
            continue
        run = [ts[i]]
        j = i + 1
        while j < len(ts):
            t = ts[j]['text']
            if _capitalish(t):
                run.append(ts[j])
                j += 1
                continue
            if (t.lower() in CONNECTORS and j + 1 < len(ts)
                    and _capitalish(ts[j + 1]['text'])):
                run.append(ts[j])
                j += 1
                continue
            break
        runs.append(run)
        i = max(j, i + 1)
    return runs


def _variants(run: list[dict]) -> list[list[dict]]:
    """Candidate proper-name slices, longest first. Honorifics and mechanical
    sentence openers are stripped, but never interior meaningful words.
    Coordinated subjects ('Trump and Putin') also expose each coordinated
    name: the conjunction is grammar between two actors, not part of either
    person's name."""
    out = []
    for drop in range(0, min(3, len(run) - 1) + 1):
        part = run[drop:]
        if not part:
            continue
        first = part[0]['text'].lower()
        if drop == 0 and first in HONORIFICS | {'mr', 'mrs', 'ms', 'dr'}:
            continue
        if part not in out:
            out.append(part)
    split_at = None
    for i, tok in enumerate(run):
        if tok['text'].lower() in {'and', '&'} and 0 < i < len(run) - 1:
            split_at = i
            break
    if split_at is not None:
        for part in (run[:split_at], run[split_at + 1:]):
            if part and part not in out:
                out.append(part)
    return out


def _entity(run: list[dict], kind: str, confidence: float, source: str,
            data=None, display_name: str | None = None) -> dict:
    return {'name': display_name or ' '.join(t['text'] for t in run),
            'kind': kind,
            'span': (run[0]['start'], run[-1]['end']),
            'confidence': round(confidence, 3),
            'source': source,
            'data': data or {}}


CALENDAR_WORDS = {
    'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september',
    'october', 'november', 'december', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday',
    'saturday', 'sunday'}


NOT_NAME_LEAD = {
    'and', '&', 'or', 'of', 'hundreds', 'thousands', 'millions', 'billions', 'dozens', 'tens',
    'scores', 'many', 'most', 'some', 'several', 'few', 'all', 'both', 'each', 'every'}


def _scan_named_entities(text: str, ts: list[dict]) -> list[dict]:
    """Resolve contiguous proper-name runs through the local gazetteer first,
    then Wikipedia evidence for people/orgs/things. Longest non-overlapping
    wins; unsupported single ordinary words are ignored."""
    raw = []
    runs = []
    for run in _proper_runs(ts):
        # A comma list of names ('Jensen Huang, Chris Malachowsky and Curtis
        # Priem') is several candidates, never one seven-word name.
        cur = [run[0]]
        for prev, tok in zip(run, run[1:]):
            if ',' in text[prev['end']:tok['start']]:
                runs.append(cur)
                cur = [tok]
            else:
                cur.append(tok)
        runs.append(cur)
    for run in runs:
        # Dates and quantities are capitalised by position, not because they
        # are names: 'November 1869' is not a person and 'Thousands of
        # Egyptian labourers' is not someone called Thousands.
        def _dateish_lead(r):
            w = r[0]['text'].lower()
            if w in CALENDAR_WORDS:
                return len(r) == 1 or r[1]['text'][:1].isdigit()
            return w in NOT_NAME_LEAD or r[0]['text'][:1].isdigit()
        while run and _dateish_lead(run):
            run = run[1:]
        while run and (run[-1]['text'].lower() in NOT_NAME_LEAD or run[-1]['text'][:1].isdigit()):
            run = run[:-1]
        if not run:
            continue
        # one trailing model number belongs with a product/entity candidate:
        # iPhone 15, Gemini 3, Boeing 737. Sports scores and match numerals
        # are not part of the preceding club/person name merely because they
        # sit after it ('Chelsea 2-1' is a result, not a ship called Chelsea 2).
        end_i = ts.index(run[-1])
        extra = []
        if end_i + 1 < len(ts) and ts[end_i + 1]['text'].isdigit():
            digit = ts[end_i + 1]
            after_digit = text[digit['end']:min(len(text), digit['end'] + 8)]
            window = text[max(0, run[0]['start'] - 80):
                          min(len(text), digit['end'] + 80)]
            score_shape = bool(re.match(r'^[\s,.;:]*[-–—:]\s*\d', after_digit))
            productish = bool(PRODUCT_MODEL_CONTEXT_RE.search(window))
            sportish = bool(SPORT_CONTEXT_RE.search(window))
            long_model_number = len(digit['text']) >= 3
            if not score_shape and (productish or (long_model_number and not sportish)):
                extra = [digit]
        for part in _variants(run):
            # Keep the script's own surface punctuation inside a contiguous
            # proper-name span. Hyphens are evidence in real names
            # ('Bankman-Fried'); tokenisation may split words for grammar,
            # but it must not rename the person on the printed label.
            cand = ' '.join(text[part[0]['start']:part[-1]['end']].split())
            if extra:
                cand += ' ' + ' '.join(t['text'] for t in extra)
            if len(part) == 1:
                t = part[0]['text']
                tl = t.lower()
                sentence_initial = _sentence_initial(text, part[0]['start'])
                closed_initial = (sentence_initial
                                  and (tl in COMMON_OPENERS or tl in FUNCTION_WORDS))
                ordinary_initial = (sentence_initial and _is_english_word(tl))
                if closed_initial or len(t) < 3 or tl in COMMON_ROLE_NOUNS:
                    continue
                # A lone generic head noun inside a longer capitalised phrase
                # is not an organisation: Nobel Prize is an award, Solvay
                # Conference an event; bare 'Prize'/'Conference' must not
                # become a logo card just because Wikidata has a generic article.
                coordinated = any(tok['text'].lower() in {'and', '&'} for tok in run)
                if len(run) > 1 and not coordinated and _is_english_word(tl) \
                        and not (t.isupper() or any(c.isupper() for c in t[1:])):
                    continue
                if not (t.isupper() or any(c.isupper() for c in t[1:])
                        or len(t) >= 4):
                    continue
            context = text[max(0, part[0]['start'] - 100):
                           min(len(text), part[-1]['end'] + 160)]
            kind, conf, meta = classify_entity(cand, context)
            place = gazetteer.find_place(cand)
            if place:
                # Amazon-the-company and Amazon-the-place share one surface.
                # The gazetteer must not automatically erase the entity reading:
                # only a strong corporate/product/person context overrides it.
                prefix = text[max(0, part[0]['start'] - 18):part[0]['start']].lower()
                geo_object = bool(re.search(
                    r'\b(?:in|to|from|across|through|towards?|into|at)\W*$', prefix))
                if not kind or conf < 0.86 or \
                        _kind_context_bonus(kind, context) < 0.08 or geo_object:
                    continue  # places are scanned with spans and confidence below
            if not kind or conf < 0.66:
                continue
            # Dictionary words capitalised only because they open a sentence
            # need strong entity evidence. That admits 'Apple released...'
            # while rejecting generic-resolution noise like Revenue-as-agency.
            if len(part) == 1 and ordinary_initial:
                if conf < 0.84:
                    continue
                # Sentence-initial common words are especially dangerous as
                # people: Wikidata contains obscure athletes and performers
                # under names like "Costs". Without personal grammar in the
                # sentence itself, the ordinary-word reading wins.
                if kind == 'person' and not re.search(
                        r'\b(?:he|she|his|her|born|died|said|wrote|founded|led|became)\b',
                        context or '', re.I):
                    continue
                if meta.get('resolver') == 'wikipedia-exact':
                    title = re.sub(r'\s*\([^)]*\)$', '',
                                   str(meta.get('title') or ''), flags=re.I)
                    def lemma(x):
                        x = gazetteer._norm(x)
                        if x.endswith('ies') and len(x) > 4:
                            return x[:-3] + 'y'
                        if x.endswith(('ches', 'shes', 'sses', 'xes', 'zes', 'oes')) and len(x) > 4:
                            return x[:-2]
                        return x[:-1] if x.endswith('s') and len(x) > 3 else x
                    # 'Airlines' -> Airline and 'Shares' -> Share (finance)
                    # are concept articles, not proper organisations. Real
                    # common-word brands still survive through contextual
                    # Wikidata candidates rather than the generic exact page.
                    if title and lemma(title) == lemma(cand) and \
                            gazetteer._norm(title) != gazetteer._norm(cand):
                        continue
            use = part + extra
            raw.append(_entity(use, kind, conf, meta.pop('resolver', 'entity-search'),
                               meta, display_name=cand))
    # longest first, confidence second; overlapping shorter hits lose
    raw.sort(key=lambda e: (-(e['span'][1] - e['span'][0]),
                            -e['confidence'], e['span'][0]))
    picked = []
    for e in raw:
        if any(e['span'][0] < p['span'][1] and p['span'][0] < e['span'][1]
               for p in picked):
            continue
        picked.append(e)
    picked.sort(key=lambda e: e['span'][0])
    return picked


def _geoish_word(tok: str) -> bool:
    low = tok.lower()
    return (low in gazetteer._GEO_PREFIX or low in gazetteer._COMMON_OPENERS
            or low in HONORIFICS or gazetteer.find_place(tok) is not None)


def _proper_name_collision(text: str, ts: list[dict], i: int, n: int) -> bool:
    """A one-token city inside a longer capitalized name is not evidence for
    a place: Katherine Johnson, Paris Hilton, Victoria Beckham. A comma or a
    geo prefix can still make the same token a real place."""
    if n != 1:
        return False
    for j in (i - 1, i + 1):
        if j < 0 or j >= len(ts):
            continue
        t = ts[j]['text']
        if not _capitalish(t) or _geoish_word(t):
            continue
        # punctuation matters: 'Katherine, a city...' is not a person-name
        # collision, while 'Katherine Johnson' is.
        if j < i:
            gap = text[ts[j]['end']:ts[i]['start']]
        else:
            gap = text[ts[i]['end']:ts[j]['start']]
        if re.search(r'[,;:.!?]', gap):
            continue
        return True
    return False


# Maritime chokepoints that trade stories name constantly and that no
# populated-place gazetteer holds. Offline so a map never depends on a
# network lookup for the Suez Canal.
CHOKEPOINTS = {
    'suez canal': ('Suez Canal', 30.58, 32.27),
    'panama canal': ('Panama Canal', 9.08, -79.68),
    'strait of hormuz': ('Strait of Hormuz', 26.57, 56.25),
    'strait of malacca': ('Strait of Malacca', 2.50, 101.00),
    'malacca strait': ('Strait of Malacca', 2.50, 101.00),
    'bab el-mandeb': ('Bab el-Mandeb', 12.58, 43.33),
    'bab-el-mandeb': ('Bab el-Mandeb', 12.58, 43.33),
    'strait of gibraltar': ('Strait of Gibraltar', 35.97, -5.50),
    'bosphorus': ('Bosphorus', 41.12, 29.07),
    'english channel': ('English Channel', 50.20, -1.00),
    'cape of good hope': ('Cape of Good Hope', -34.36, 18.47),
    'taiwan strait': ('Taiwan Strait', 24.00, 119.50),
    'red sea': ('Red Sea', 20.00, 38.50),
    'black sea': ('Black Sea', 43.20, 34.00),
    'south china sea': ('South China Sea', 12.00, 113.00),
    'persian gulf': ('Persian Gulf', 26.50, 52.00),
}


def _chokepoint(name: str) -> dict | None:
    row = CHOKEPOINTS.get(re.sub(r'^the\s+', '', name.strip(), flags=re.I).lower())
    if not row:
        return None
    title, lat, lon = row
    return {'lon': lon, 'lat': lat, 'name': title, 'kind': 'feature',
            'country': '', 'adm1': '', 'rank': 1, 'capital': False, 'mega': False}


@lru_cache(maxsize=1024)
def _wiki_physical_place(name: str, context_text: str = '') -> dict | None:
    """Physical features absent from populated-place gazetteers (Mount Etna,
    Lake Tanganyika). Wikipedia coordinates are supporting evidence only: the
    exact title must match and the description must be physical geography."""
    prefixed = re.match(r'^(?:mount|mt|lake|cape|bay|point|isle|isla|island|river)\b',
                        name, re.I)
    suffixed = re.search(r'\b(?:mountains|hills|range|forest|desert|valley|'
                         r'canyon|islands|falls|glacier|peninsula)$', name, re.I)
    bare_context_feature = bool(re.search(
        r'\b(?:glaciers?|peaks?|slopes?|foothills?|mountain\w*|range|volcanic|'
        r'riverbank\w*|river|basin|watershed|desert|forest|rainforest)\b',
        context_text, re.I))
    if not prefixed and not suffixed and not bare_context_feature:
        return None
    words = name.split()
    if len(words) > 3 or not all(w[:1].isupper() for w in words[1:]):
        return None
    try:
        s = wiki_summary(name)
    except Exception:
        s = None
    if not s or not s.get('coordinates'):
        return None
    title = gazetteer._norm(s.get('title') or '')
    if title != gazetteer._norm(name):
        return None
    desc = (s.get('description') or '') + ' ' + (s.get('extract') or '')[:180]
    if not re.search(r'\b(?:volcano|mountain|mountain range|peak|lake|river|island|cape|bay|glacier|peninsula|forest|desert|valley|canyon|waterfall|falls|hills|range)\b', desc, re.I):
        return None
    co = s['coordinates']
    return {'lon': float(co['lon']), 'lat': float(co['lat']),
            'name': s.get('title') or name, 'kind': 'feature',
            'country': '', 'adm1': '', 'rank': 2,
            'capital': False, 'mega': False}


def _place_confidence(hit: dict, spoken: str, qualified=False,
                      collision=False, geo_context=False,
                      context_text='') -> tuple[float, list[str]]:
    reasons = []
    kind = hit.get('kind')
    if kind == 'country':
        conf = 0.96
        reasons.append('country-gazetteer')
    elif kind == 'state':
        conf = 0.88
        reasons.append('admin1-gazetteer')
    elif kind == 'region':
        conf = 0.92
        reasons.append('named-region')
    elif kind == 'feature':
        conf = 0.84
        reasons.append('physical-feature-coordinates')
    else:
        conf = 0.58
        reasons.append('city-gazetteer')
        if hit.get('capital'):
            conf += 0.18
            reasons.append('capital')
        if hit.get('mega'):
            conf += 0.12
            reasons.append('megacity')
        rank = int(hit.get('rank') or 10)
        if rank <= 3:
            conf += 0.08
            reasons.append('prominent-city')
        elif rank >= 8:
            conf -= 0.10
            reasons.append('minor-city')
    if qualified:
        conf += 0.16
        reasons.append('comma-qualified')
    norm = gazetteer._norm(spoken)
    if geo_context:
        conf += 0.24
        reasons.append('geographic-context')
    if norm in PERSON_NAME_CITIES and kind == 'city' and not geo_context and not qualified:
        conf = min(conf, 0.38)
        reasons.append('person-name-collision')
    if collision:
        conf = min(conf, 0.28)
        reasons.append('inside-capitalized-name')
    if norm in AMBIGUOUS_GEOPOLITICAL and kind in {'country', 'region'}:
        ctx = AMBIGUOUS_GEOPOLITICAL[norm]
        if ctx['state'].search(context_text):
            conf = min(conf, 0.24)
            reasons.append('ambiguous-geopolitical-alternate')
        elif not ctx['country'].search(context_text):
            conf = min(conf, 0.44)
            reasons.append('ambiguous-geopolitical')
    return max(0.0, min(0.99, conf)), reasons


def _scan_places(text: str, ts: list[dict], max_hits=6) -> list[dict]:
    hits = []
    i = 0
    while i < len(ts) and len(hits) < max_hits:
        found = None
        for n in (4, 3, 2, 1):
            if i + n > len(ts):
                continue
            cand = ' '.join(t['text'] for t in ts[i:i + n])
            if any(t['text'] in {"'s", '’s'} for t in ts[i:i + n]):
                continue
            if not any(t['text'][0].isupper() or t['text'].isupper()
                       for t in ts[i:i + n]):
                continue
            if n == 1 and len(cand) < 3:
                continue
            lookup = re.sub(r"(?:'|’)s$", "", cand, flags=re.I)
            rough_context = text[max(0, ts[i]['start'] - 80):
                                 min(len(text), ts[min(len(ts) - 1, i + n - 1)]['end'] + 100)]
            hit = _chokepoint(lookup) or gazetteer.find_place(lookup) or _wiki_physical_place(lookup, rough_context)
            if hit:
                found = (n, hit, cand)
                break
        if not found:
            i += 1
            continue
        n, hit, cand = found
        start_i, end_i = i, i + n
        qualified = False
        j = end_i
        # Comma-qualified city names are strong evidence: London, Ontario.
        if (hit.get('kind') == 'city' and j < len(ts)
                and ',' in text[ts[end_i - 1]['end']:ts[j]['start']]):
            for q in (3, 2, 1):
                if j + q > len(ts) or not ts[j]['text'][0].isupper():
                    continue
                qual = ' '.join(t['text'] for t in ts[j:j + q])
                if gazetteer.find_place(qual) is None:
                    continue
                qn = gazetteer._norm(qual)
                better = [p for p in gazetteer.places()
                          if gazetteer._norm(p['name']) == gazetteer._norm(hit['name'])
                          and qn in (gazetteer._norm(p['adm1']),
                                     gazetteer._norm(p['country']))]
                if not better:
                    # Paris, Warsaw is a list of cities, not a qualified
                    # Paris. Only consume the comma phrase when the gazetteer
                    # can actually resolve it as a region/country qualifier.
                    continue
                better.sort(key=lambda p: (not p['capital'],
                                           not p['mega'], p['rank']))
                p = better[0]
                hit = {'lon': p['lon'], 'lat': p['lat'],
                       'name': p['name'], 'kind': 'city',
                       'country': p['country'], 'adm1': p['adm1'],
                       'rank': p['rank'], 'capital': p['capital'],
                       'mega': p['mega']}
                qualified = True
                end_i += q
                n += q
                break
        collision = _proper_name_collision(text, ts, start_i, n)
        span = (ts[start_i]['start'], ts[end_i - 1]['end'])
        window = text[max(0, span[0] - 35):min(len(text), span[1] + 90)]
        geo_context = bool(re.search(
            r"\b(?:city|town|village|municipality|region|province|state|"
            r"capital|country|located|location|territory|island|port|"
            r"volcano|mountain|peak|lake|river|glacier)\b",
            window, re.I))
        conf, reasons = _place_confidence(hit, cand, qualified, collision,
                                          geo_context, window)
        # "Young couples", "Reading lists", "Nice weather": a sentence-initial
        # ordinary English word modifying a lowercase noun is an adjective or
        # gerund, not a minor town. Only minor single-token cities qualify;
        # countries, capitals and comma-qualified places are untouched.
        if (n == 1 and hit.get('kind') == 'city' and not qualified
                and not geo_context and not hit.get('capital')
                and not hit.get('mega')
                and _sentence_initial(text, ts[start_i]['start'])
                and _common_word_opener(text, cand)
                and end_i < len(ts) and ts[end_i]['text'][:1].islower()
                and not re.match(r'\s*,', text[ts[start_i]['end']:])):
            conf = min(conf, 0.30)
            reasons.append('sentence-initial-common-word')
        place = dict(hit)
        place.update({'spoken': text[span[0]:span[1]],
                      'span': span,
                      'confidence': round(conf, 3),
                      'evidence': reasons,
                      'role': 'context'})
        hits.append(place)
        i += n
    # Never keep a weak city inside a stronger multi-token place.
    out = []
    for p in hits:
        weak_inside = any(
            p is not q and p['span'][0] >= q['span'][0]
            and p['span'][1] <= q['span'][1]
            and p['confidence'] < q['confidence'] for q in hits)
        if not weak_inside:
            out.append(p)
    return out


def _overlaps(a, b) -> bool:
    return a['span'][0] < b['span'][1] and b['span'][0] < a['span'][1]


def _resolve_overlaps(named: list[dict], places: list[dict]) -> tuple[list[dict], list[dict]]:
    """Resolve the same characters competing as place vs person/org/product.
    A strong multiword geographic feature suppresses a shorter entity inside
    it ('Amazon' inside 'Amazon rainforest'), while a strong person suppresses
    a weak city inside their name ('Katherine' inside 'Katherine Johnson')."""
    keep_named = []
    for e in named:
        containing_geo = next(
            (p for p in places
             if p['span'][0] <= e['span'][0] and e['span'][1] <= p['span'][1]
             and p['span'] != e['span'] and p['confidence'] >= 0.70), None)
        exact_feature = next(
            (p for p in places
             if p['span'] == e['span'] and p.get('kind') == 'feature'
             and p['confidence'] >= 0.70), None)
        # Coordinate-backed physical geography is not a person merely because
        # an artwork/search candidate shares its exact title.
        if containing_geo or exact_feature:
            continue
        keep_named.append(e)
    keep_places = []
    for p in places:
        blocked = False
        for e in keep_named:
            if not _overlaps(p, e):
                continue
            exact = e['span'] == p['span']
            if p['kind'] == 'city' or not exact or e['confidence'] >= p['confidence']:
                blocked = True
                break
        if not blocked:
            keep_places.append(p)
    return keep_named, keep_places


def _copy_place(p: dict, role: str) -> dict:
    q = dict(p)
    q['role'] = role
    return q


RANGE_FROM_RE = re.compile(
    r'\b(?:centres|centers|customers|markets|offices|stores|shops|factories|countries|cities|states|'
    r'places|buyers|clients|labs|laboratories|hospitals|schools|plants|sites|campuses|warehouses|'
    r'airports|ports|universities|everywhere|anywhere|everything)\s+(?:\w+\s+){0,2}from\s+$|'
    r'\b(?:range[sd]?|ranging|stretch\w*|span\w*|vary|varies|varied)\s+from\s+$', re.I)


DISPATCH_RE = re.compile(
    r'\b(?:ship\w*|export\w*|sold|sell\w*|sent|send\w*|deliver\w*|suppl\w*|distribut\w*|'
    r'flown|fl[eo]w|trucked|carried|exported)\b', re.I)


def _dispatch_verb(text: str, start: int, end: int) -> bool:
    """A dispatch *verb* between origin and destination range. 'container
    ships' is a noun; the regex only proposes, the parser decides."""
    cands = [m for m in DISPATCH_RE.finditer(text) if start <= m.start() < end]
    if not cands:
        return False
    try:
        nlp = _english()
    except Exception:
        nlp = None
    if nlp is None:
        return True
    doc = nlp(text)
    for m in cands:
        tok = next((t for t in doc if t.idx <= m.start() < t.idx + len(t.text)), None)
        if tok is not None and tok.pos_ in {'VERB', 'AUX'}:
            return True
    return False


def extract_place_relations(text: str, places: list[dict]) -> list[dict]:
    """Extract directional movement or connection relationships. The renderer
    may draw a route only from one of these relations, never merely because
    two places happened to appear in nearby narration."""
    ps = sorted(places, key=lambda p: p['span'][0])
    relations = []
    fanned = set()
    for k, (a, b) in enumerate(zip(ps, ps[1:])):
        pre = text[max(0, a['span'][0] - 45):a['span'][0]].lower()
        between = text[a['span'][1]:b['span'][0]].lower()
        if RANGE_FROM_RE.search(pre) and re.fullmatch(r'\s*to\s+(?:the\s+)?', between):
            # 'shipped to data centres from Virginia to Saudi Arabia' is a
            # range of destinations, not a Virginia->Saudi journey. With a
            # dispatch verb and an earlier origin, it is a fan-out from that
            # origin ('made in Taiwan ... shipped to ...').
            origin = ps[k - 1] if k >= 1 else None
            lead = text[origin['span'][1]:a['span'][0]] if origin else ''
            if origin and _dispatch_verb(text, origin['span'][1], a['span'][0]):
                for dest in (a, b):
                    relations.append({
                        'kind': 'route',
                        'origin': _copy_place(origin, 'origin'),
                        'destination': _copy_place(dest, 'destination'),
                        'directional': True, 'confidence': 0.86, 'pattern': 'dispatch-fanout',
                        'text': text[max(0, origin['span'][0] - 20):min(len(text), b['span'][1] + 20)]})
                fanned.add(id(origin))
            else:
                relations.append({
                    'kind': 'connection',
                    'origin': _copy_place(a, 'endpoint'), 'destination': _copy_place(b, 'endpoint'),
                    'directional': False, 'confidence': 0.7, 'pattern': 'range-from-to',
                    'text': text[max(0, a['span'][0] - 20):min(len(text), b['span'][1] + 20)]})
            continue
        if id(a) in fanned or (k + 2 < len(ps) and RANGE_FROM_RE.search(
                text[max(0, b['span'][0] - 45):b['span'][0]].lower()) and _dispatch_verb(
                text, a['span'][1], b['span'][0])):
            # the origin->range-start pair is covered by the fan-out
            continue
        mid = text[a['span'][1]:b['span'][0]].lower()
        context = text[max(0, a['span'][0] - 70):min(len(text), b['span'][1] + 35)]
        mid_simple = re.sub(r'[\s,;()]+', ' ', mid).strip()
        rel = None
        ends_to = bool(re.search(r'\bto\s+(?:the\s+|a\s+|an\s+)?[,.;:]?$', mid, re.I))
        ends_toward = bool(re.search(r'\btowards?\s+(?:the\s+|a\s+|an\s+)?[,.;:]?$', mid, re.I))
        ends_for = bool(re.search(r'\bfor\s+(?:the\s+|a\s+|an\s+)?[,.;:]?$', mid, re.I))
        comparison_context = bool(re.search(
            r'\b(?:compar\w+|versus|vs\.?|contrast\w+)\b', context, re.I))
        if re.search(r'\bfrom\s+$', pre) and ends_to:
            rel = ('route', 0.96, 'explicit-from-to')
        elif ends_to and not comparison_context and _movement_evidence(context):
            rel = ('route', 0.84, 'movement-to')
        elif ends_toward and _movement_evidence(context):
            rel = ('route', 0.84, 'movement-toward')
        elif ends_for and _movement_evidence(context):
            rel = ('route', 0.88, 'movement-for')
        elif re.search(r'\bbetween\s+$', pre) and mid_simple == 'and':
            rel = ('connection', 0.88, 'between-and')
        elif re.search(r'^(?:and\s+then|then|and\s+later|later)(?:\s+(?:across|through|into|to|towards?)(?:\s+the)?)?$', mid_simple) \
                and _movement_evidence(context):
            rel = ('route', 0.78, 'route-chain')
        elif _movement_evidence(context) and re.search(
                r'\b(?:across|through|around|past|over|via|into|towards?)\b', mid_simple):
            # A movement preposition between two trusted places is one leg of
            # the journey even when the verb occurred earlier in the sentence.
            rel = ('route', 0.76, 'movement-leg')
        elif mid_simple in {'', 'the', 'and', 'and the'} and _movement_evidence(context) \
                and re.search(r'\b(?:cross\w*|flew|fly|flight\w*|travel\w*|journey|sail\w*|circled|voyage)\b', context, re.I) \
                and not re.search(r'\b(?:pipeline|rail\w*|road|highway|bridge|border\w*)\b', context, re.I):
            # An itinerary list after a movement verb is a chain of legs, not
            # a set of unrelated places: 'crossed the Atlantic, India and the
            # Pacific' must move across each leg in turn.
            rel = ('route', 0.70, 'movement-itinerary-chain')
        elif mid_simple in {'', 'and'} and re.search(
                r'\b(?:connect\w*|link\w*|joined|rail|railway|bridge|pipeline|road|highway|cross\w*|border\w*|'
                r'ally|alliance|partnership)\b', context, re.I):
            rel = ('connection', 0.82, 'explicit-connection')
        elif mid_simple in {'and', 'or', 'with'} and not _movement_evidence(context):
            rel = ('co-mention', 0.55, 'paired-places')
        if rel:
            kind, conf, pattern = rel
            directional = kind == 'route'
            relations.append({
                'kind': kind,
                'origin': _copy_place(a, 'origin' if directional else 'endpoint'),
                'destination': _copy_place(b, 'destination' if directional else 'endpoint'),
                'directional': directional,
                'confidence': conf,
                'pattern': pattern,
                'text': text[max(0, a['span'][0] - 20):min(len(text), b['span'][1] + 20)],
            })
    return relations


def _leader_home_place(entity: dict):
    """Infer a political leader's home country from verified biography text.

    This is deliberately narrow: it exists for travel grammar such as
    'Trump and Putin went to China', where the visual route is real editorial
    evidence but the script does not repeat the obvious origin countries.
    Corporate/fictional/artistic people are not given invented geography.
    """
    if entity.get('kind') != 'person':
        return None
    desc = str((entity.get('data') or {}).get('summary') or '')
    m = re.search(r'\b(?:president|leader|prime minister|chancellor)\s+of\s+(?:the\s+)?([^,;(]+?)(?:\s+since\b|\s*\(|$)',
                  desc, re.I)
    if not m:
        return None
    country = re.sub(r'\s+', ' ', m.group(1)).strip()
    country = {'russian federation': 'russia',
               'united states': 'united states of america'}.get(country.casefold(), country)
    place = gazetteer.find_place(country)
    if not place or place.get('kind') != 'country':
        return None
    p = dict(place)
    p.update({'spoken': place.get('name'), 'span': entity.get('span', (0, 0)),
              'confidence': 0.56, 'inferred': True,
              'evidence': ['leader-biography-origin'],
              'role': 'origin'})
    return p


def analyze_sentence(text: str) -> dict:
    """The places a sentence names, each with where it lies, and the journeys between them."""
    ts = _tokens(text)
    named = _scan_named_entities(text, ts)
    places = _scan_places(text, ts)
    named, places = _resolve_overlaps(named, places)
    relations = extract_place_relations(text, places)
    # Convergent political travel: when named leaders go/visit one trusted
    # destination, infer only well-evidenced origin countries from their
    # biographies. The inference is marked low-confidence and never replaces
    # an explicit route; it gives the renderer the necessary visual movement
    # instead of leaving a bare destination pin to carry the whole sentence.
    if not relations and len(places) == 1 and _movement_evidence(text):
        dest = places[0]
        pre = text[:dest['span'][0]].lower()
        if re.search(r'\b(?:went|go(?:es|ing)?|travel\w*|visit\w*|headed?)\s+to\s+$', pre):
            inferred = []
            seen_origins = {dest.get('name', '').casefold()}
            for ent in named:
                home = _leader_home_place(ent)
                if not home or home.get('name', '').casefold() in seen_origins:
                    continue
                seen_origins.add(home.get('name', '').casefold())
                inferred.append((ent, home))
            for ent, home in inferred[:2]:
                relations.append({
                    'kind': 'route',
                    'origin': _copy_place(home, 'origin'),
                    'destination': _copy_place(dest, 'destination'),
                    'directional': True,
                    'confidence': 0.62,
                    'pattern': 'leader-travel-origin-inference',
                    'text': text,
                    'inferred': True,
                    'actor': ent.get('name'),
                    'motive': (lambda mm: re.split(r'\b(?:beside|alongside|next\s+to|with)\b', ' '.join(mm.group(1).strip().split()[:7]), flags=re.I)[0].strip(' ,') if mm else '')(re.search(r'\b' + re.escape(str(ent.get('name') or '')) + r'\b\s+(?:wanted|sought|needed|hoped\s+for)\s+([^;:.]+)', text, re.I)),
                })
    role_by_span = {}
    for r in relations:
        if r['kind'] != 'route':
            continue
        role_by_span[r['origin']['span']] = 'origin'
        role_by_span[r['destination']['span']] = 'destination'
    for p in places:
        p['role'] = role_by_span.get(p['span'], 'context')
    return {"places": places, "relations": relations}


_SENTENCE_ABBREV_RE = re.compile(
    r'(?:^|\s)(?:dr|mr|mrs|ms|prof|st|vs|etc|inc|ltd|jr|sr|u\.s|u\.k|e\.g|i\.e)\.$', re.I)


def split_sentences(script: str) -> list[str]:
    """Offline sentence segmentation that protects abbreviations, initials and decimals."""
    text = re.sub(r'\s+', ' ', script or '').strip()
    if not text:
        return []
    out, start = [], 0
    for m in re.finditer(r'[.!?]+', text):
        end = m.end()
        if '.' in m.group(0) and end < len(text) and text[end].isdigit() and m.start() > 0 and text[m.start() - 1].isdigit():
            continue
        prefix = text[max(0, m.start() - 12):end]
        if _SENTENCE_ABBREV_RE.search(prefix) or re.search(r'\b[A-Z]\.$', prefix):
            continue
        nxt = text[end:].lstrip()
        if end < len(text) and nxt and not re.match(r'["“(\[]?(?:[A-Z0-9])', nxt):
            continue
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        start = end
    tail = text[start:].strip()
    if tail:
        out.append(tail)
    return out
