"""What an encyclopaedia says a name is: a person, an organisation or a thing."""
from __future__ import annotations

import re
import unicodedata
import urllib.parse

from clippings import keep, kept, read_json

_SUMMARIES = {}


# a Wikipedia description that looks like a real person
_PERSON_HINTS = re.compile(
    r'\b(politician|president|minister|activist|actor|actress|singer|musician|'
    r'footballer|athlete|player|journalist|writer|author|poet|artist|painter|'
    r'scientist|astronomer|physicist|chemist|biologist|mathematician|naturalist|geologist|archaeologist|economist|banker|businessman|businesswoman|entrepreneur|'
    r'philanthropist|general|officer|soldier|criminal|gangster|fraudster|'
    r'king|queen|prince|princess|emperor|chief|pastor|imam|cleric|monarch|leader|'
    r'ruler|dictator|revolutionary|engineer|inventor|founder|CEO|comedian|'
    r'boxer|wrestler|racer|driver|pilot|astronaut|explorer|chef|model|'
    r'presenter|broadcaster|historian|lawyer|judge|professor|teacher|educator|librarian|philosopher|educator|librarian|philosopher|'
    r'whistleblower|whistle-blower|dissident|spy|hacker|physicist|'
    r'biologist|chemist|mathematician|philosopher|architect|surgeon|'
    r'diplomat|senator|governor|mayor|congressman|congresswoman|'
    r'sergeant|lieutenant|captain|admiral|marshal|chancellor)\b',
    re.I)


def _wiki_summary(name: str):
    """en.wikipedia REST summary for the exact article, else None.
    Positive and negative answers are disk-cached: entity evidence should not
    be refetched for every aspect, QA revision or production retry."""
    if name in _SUMMARIES:
        return _SUMMARIES[name]
    cached = kept('wikipedia-summary', name)
    if cached is not None:
        s = cached.get('value')
        _SUMMARIES[name] = s
        return s
    try:
        q = urllib.parse.quote(name.replace(' ', '_'))
        d = read_json(f'https://en.wikipedia.org/api/rest_v1/page/summary/{q}')
        s = d if d.get('type') == 'standard' else None
    except Exception as exc:
        # Only a definitive 404 is a cacheable "no such article". A timeout,
        # rate limit or proxy error must not permanently erase a real person
        # ('Jensen Huang') from every later film.
        if getattr(exc, 'code', None) != 404:
            return None
        s = None
    keep('wikipedia-summary', name, {'value': s})
    _SUMMARIES[name] = s
    return s


# works, not people: a "spy thriller TV series" or a "crime film" must not
# earn a portrait just because its description names an occupation
_NONPERSON = re.compile(
    r'\b(tv|television|film|movie|series|show|album|novel|book|comic|'
    r'manga|anime|band|song|album|video game|game|franchise|play|musical|'
    r'minibreak|documentary|podcast|magazine|newspaper|journal|company|'
    r'corporation|organisation|organization|team|club|party|family|empire|'
    r'kingdom|dynasty|country|nation|republic|war|battle|treaty|painting|'
    r'sketch|drawing|sculpture|photograph|artwork|print|mountain|mountains|'
    r'mountain range|river|lake|forest|desert|valley|island|islands)\b',
    re.I)


def _looks_like_person(name: str, summary: dict) -> bool:
    title = (summary.get('title') or '').lower()
    honorifics = {'mr', 'mrs', 'ms', 'miss', 'dr', 'doctor', 'president',
                  'senator', 'chairman', 'chairwoman', 'professor', 'sir',
                  'dame', 'king', 'queen', 'prince', 'princess'}
    words = [w for w in name.split()
             if w.lower().strip('.') not in honorifics] or list(name.split())
    fold = lambda x: unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode().lower()
    title = fold(title)
    if not all(fold(w).rstrip("'s") in title for w in words):
        return False
    desc = (summary.get('description') or '')
    text = (desc + ' ' + (summary.get('extract') or ''))[:400]
    if _NONPERSON.search(desc):
        # "British spy thriller TV series" — only a real biography survives
        return bool(re.search(r'\bborn\b', text))
    if _PERSON_HINTS.search(desc):
        return True
    return bool(re.search(r'\bborn\b', text))


# organisation/brand articles: companies, teams, outlets the story names
_ORG_HINTS = re.compile(
    r'\b(company|corporation|manufacturer|automaker|airline|agency|'
    r'organization|organisation|institute|university|college|club|team|'
    r'league|party|newspaper|magazine|broadcaster|network|label|studio|'
    r'brand|retailer|bank|exchange|foundation|museum|church|hospital)\b',
    re.I)


# a company can also make films/games — but a film is never an entity
_WORKS = re.compile(
    r'\b(film|movie|series|show|album|novel|book|comic|manga|anime|band|'
    r'song|video game|franchise|musical|documentary|podcast)\b', re.I)


# products, models and machines the story names — get an image card
_THING_HINTS = re.compile(
    r'\b(smartphone|phone|device|product|software|application|app\b|'
    r'website|chatbot|language model|AI model|aircraft|airliner|rocket|'
    r'satellite|spacecraft|ship|vessel|submarine|tank|weapon|missile|'
    r'car model|automobile|sports car|convertible|truck|motorcycle|console|processor|chip|'
    r'drug|vaccine|medication|virus|operating system|search engine|'
    r'social network|camera|telescope|supercomputer)', re.I)


def _is_work(desc: str) -> bool:
    """The article IS a creative work — unless an org noun follows the
    works word ('film production company', 'video game studio')."""
    wm = _WORKS.search(desc)
    return bool(wm) and _ORG_HINTS.search(desc, wm.end()) is None
