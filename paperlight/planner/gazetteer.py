"""Countries, their regions and the cities of the world, from Natural Earth (public domain): what a place is called and where it lies."""
from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).parent / 'maps'


# words that prefix place names (don't trigger the person-name guard) vs
# honorifics that make a capitalized token a person, not a place
_GEO_PREFIX = {'new', 'north', 'south', 'east', 'west', 'old', 'fort', 'port',
               'lake', 'mount', 'mt', 'saint', 'st', 'san', 'santa', 'cape',
               'bay', 'point', 'isla', 'isle', 'city', 'little', 'great',
               'upper', 'lower', 'de', 'la', 'el', 'los', 'las', 'le', 'van',
               'der', 'den', 'del'}


_HONORIFICS = {'king', 'queen', 'prince', 'princess', 'president', 'sir',
               'lord', 'lady', 'dr', 'mr', 'mrs', 'ms', 'general', 'captain',
               'capitán', 'emperor', 'empress', 'pope', 'cardinal', 'senator',
               'minister', 'chancellor', 'governor', 'mayor', 'sheikh',
               'ayatollah', 'tsar', 'czar', 'sultan', 'shah', 'justice',
               'judge', 'professor', 'prof', 'father', 'brother', 'sister'}


# common English words that open sentences — these may precede a real place
# ('Visit Paris'); anything else capitalised is likely a person's first name
_COMMON_OPENERS = {
    'the', 'a', 'an', 'this', 'that', 'these', 'those', 'it', 'its', 'he',
    'she', 'they', 'we', 'i', 'you', 'but', 'and', 'or', 'so', 'yet', 'for',
    'with', 'without', 'about', 'like', 'if', 'though', 'although', 'because',
    'once', 'then', 'now', 'later', 'today', 'yesterday', 'tomorrow', 'soon',
    'finally', 'eventually', 'however', 'still', 'just', 'only', 'even',
    'also', 'here', 'there', 'meanwhile', 'afterwards', 'afterward', 'earlier',
    'in', 'at', 'on', 'by', 'from', 'to', 'near', 'across', 'through', 'into',
    'inside', 'outside', 'around', 'under', 'over', 'between', 'after',
    'before', 'during', 'while', 'when', 'where', 'as', 'since', 'until',
    'visit', 'visiting', 'see', 'explore', 'exploring', 'discover', 'reach',
    'leave', 'leaving', 'enter', 'cross', 'crossing', 'tour', 'touring',
    'sail', 'sailing', 'fly', 'flying', 'drive', 'driving', 'travel',
    'travelling', 'traveling', 'arrive', 'arriving', 'land', 'landing',
    'settle', 'march', 'marching', 'invade', 'invading', 'occupy', 'attack',
    'defend', 'capture', 'liberate', 'found', 'establish', 'build', 'destroy',
    'imagine', 'consider', 'remember', 'think', 'say', 'said', 'take', 'took',
    'give', 'gave', 'make', 'made', 'come', 'came', 'go', 'went', 'get',
    'got', 'put', 'let', 'back', 'again', 'far', 'long', 'many', 'much',
    'most', 'some', 'any', 'no', 'not', 'all', 'both', 'each', 'every',
    'either', 'neither', 'more', 'less', 'few', 'several', 'other', 'another',
    'such', 'same', 'different', 'first', 'last', 'next', 'previous',
    'following', 'one', 'two', 'three', 'four', 'five', 'six', 'seven',
    'eight', 'nine', 'ten', 'half', 'twice', 'once', 'together', 'apart',
    # era and regional descriptors: 'Ancient Rome', 'Medieval London',
    # 'Northern France' — the word after these is still a place
    'ancient', 'medieval', 'modern', 'early', 'late', 'colonial', 'imperial',
    'victorian', 'postwar', 'wartime', 'former', 'historic', 'historical',
    'classical', 'contemporary', 'present', 'greater', 'lesser', 'northern',
    'southern', 'eastern', 'western', 'central', 'independent', 'occupied',
    'divided', 'unified', 'mainland', 'insular', 'tiny', 'vast', 'whole',
    'neighbouring', 'neighboring', 'nearby', 'distant', 'faraway', 'native',
    'beloved', 'famed', 'famous', 'renowned', 'bustling', 'sleepy',
    'post', 'pre', 'mid', 'growing', 'rising', 'falling', 'booming',
    'war-torn', 'torn', 'battered', 'flooded', 'burning'}


@lru_cache(maxsize=1)
def countries() -> dict:
    """Country display name -> {polys, lon, lat, name}. Geometry kept as raw
    lon/lat rings for projection at whatever mid_lat the film picks."""
    d = json.loads((ASSETS / 'ne_110m_admin_0_countries.geojson').read_text())
    out = {}
    for f in d['features']:
        p = f['properties']
        name = p.get('NAME') or p.get('ADMIN')
        if not name:
            continue
        rings = _rings(f['geometry'])
        key = _norm(name)
        out[key] = {'name': name, 'rings': rings,
                    'lon': float(p.get('LABEL_X', 0) or 0), 'lat': float(p.get('LABEL_Y', 0) or 0)}
        for alt in (p.get('SOVEREIGNT'), p.get('ADM0_A3')):
            if alt:
                out.setdefault(_norm(alt), out[key])
    return out


@lru_cache(maxsize=1)
def admin1() -> dict:
    """State/province display name -> representative point and polygon rings.
    Natural Earth admin-1 is public-domain supporting geography. This fills the
    large gap between countries and cities: scripts routinely say Texas,
    Louisiana, Ontario, Bavaria or Queensland without naming a city."""
    fn = ASSETS / 'ne_50m_admin_1_states_provinces.geojson'
    if not fn.exists():
        return {}
    d = json.loads(fn.read_text())
    out = {}
    for f in d['features']:
        p = f['properties']
        name = p.get('name_en') or p.get('name')
        if not name:
            continue
        row = {'lon': float(p.get('longitude') or 0), 'lat': float(p.get('latitude') or 0),
               'name': name, 'kind': 'state', 'rings': _rings(f['geometry']),
               'country': p.get('admin') or '', 'adm1': name,
               'rank': int(p.get('scalerank') or 6), 'capital': False, 'mega': False}
        keys = {name, p.get('gn_name'), p.get('wikipedia')}
        for key in keys:
            if key:
                out.setdefault(_norm(str(key).replace('_', ' ')), row)
    return out


@lru_cache(maxsize=1)
def places() -> list:
    """Populated places: [{name, ascii, lon, lat, country, capital, megacity, rank}]."""
    d = json.loads((ASSETS / 'ne_10m_populated_places.geojson').read_text())
    out = []
    for f in d['features']:
        p = f['properties']
        lon, lat = f['geometry']['coordinates']
        out.append({'name': p['NAME'], 'ascii': p.get('NAMEASCII') or p['NAME'],
                    'alt': p.get('NAMEALT') or '', 'lon': float(lon), 'lat': float(lat),
                    'country': p.get('ADM0NAME') or '', 'adm1': p.get('ADM1NAME') or '',
                    'capital': bool(p.get('ADM0CAP')) or bool(p.get('CAPIN') == 'Yes'),
                    'mega': bool(p.get('MEGACITY')), 'rank': int(p.get('SCALERANK') or 10)})
    return out


def _rings(geom) -> list:
    if geom['type'] == 'Polygon':
        return [geom['coordinates']]
    return geom['coordinates']  # MultiPolygon


def _norm(s: str) -> str:
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


# Common names a script might use that differ from Natural Earth labels.
ALIASES = {
    'america': 'united states of america', 'usa': 'united states of america',
    'the us': 'united states of america', 'u s': 'united states of america',
    'united states': 'united states of america', 'us': 'united states of america',
    'uk': 'united kingdom', 'britain': 'united kingdom', 'great britain': 'united kingdom',
    'england': 'united kingdom', 'korea': 'south korea', 'north korea': 'north korea',
    'south korea': 'south korea', 'ivory coast': 'cote d ivoire', 'congo': 'democratic republic of the congo',
    'russia': 'russia', 'vietnam': 'vietnam', 'laos': 'laos', 'bolivia': 'bolivia',
    'syria': 'syria', 'iran': 'iran', 'venezuela': 'venezuela', 'tanzania': 'united republic of tanzania',
    'czech republic': 'czechia', 'turkey': 'turkiye', 'cape verde': 'cabo verde',
    'swaziland': 'eswatini', 'burma': 'myanmar', 'holland': 'netherlands',
    'the bahamas': 'bahamas', 'gambia': 'the gambia', 'uae': 'united arab emirates',
}


# Named regions scripts mention: representative centroids so 'Central
# America' lands in Mesoamerica instead of falling through to 'America' (USA).
# Deliberately absent: 'Amazon' (usually the company — a pin is worse than a
# miss) and 'Great Lakes region' (Africa vs North America is unresolvable
# from the name alone; 'the Great Lakes' alone means North America).
_REGIONS = {_norm(k): v for k, v in {
    'europe': (15.0, 50.0), 'asia': (90.0, 34.0), 'africa': (20.0, 2.0),
    'oceania': (140.0, -25.0), 'central america': (-88.6, 13.8), 'middle america': (-88.0, 17.0),
    'latin america': (-70.0, -10.0), 'south america': (-60.0, -15.0),
    'north america': (-100.0, 45.0), 'middle east': (43.0, 27.0),
    'west africa': (-6.0, 12.0), 'east africa': (38.0, 1.0),
    'north africa': (14.0, 24.0), 'southern africa': (24.0, -28.0),
    'central africa': (19.0, 0.0), 'horn of africa': (43.0, 8.0),
    'sahel': (6.0, 15.0), 'sahara': (12.0, 21.0),
    'southeast asia': (106.0, 4.0), 'south asia': (77.0, 22.0),
    'east asia': (116.0, 34.0), 'central asia': (66.0, 44.0),
    'eastern europe': (30.0, 52.0), 'western europe': (5.0, 47.0),
    'northern europe': (15.0, 58.0), 'southern europe': (15.0, 40.0),
    'central europe': (18.0, 50.0), 'scandinavia': (15.0, 62.0),
    'balkans': (21.5, 43.0), 'caribbean': (-75.0, 17.0),
    'northern ireland': (-6.5, 54.6), 'british isles': (-2.5, 54.0),
    'iberian peninsula': (-4.0, 40.0), 'low countries': (5.0, 52.0),
    'caucasus': (44.0, 42.5), 'great lakes': (-84.5, 44.5),
    'mediterranean': (17.0, 36.0), 'south pacific': (170.0, -15.0),
    'atlantic': (-30.0, 25.0), 'atlantic ocean': (-30.0, 25.0),
    'pacific': (-150.0, 0.0), 'pacific ocean': (-150.0, 0.0),
    'indian ocean': (78.0, -20.0), 'arctic ocean': (0.0, 78.0),
    'pacific islands': (170.0, -8.0), 'amazon rainforest': (-62.0, -4.0),
    'amazon basin': (-63.0, -5.0), 'amazon river': (-60.5, -3.0),
    'sub-saharan africa': (16.0, 6.0), 'west indies': (-75.0, 18.0),
    'far east': (118.0, 30.0), 'near east': (38.0, 33.0),
    'southern cone': (-64.0, -35.0), 'andean region': (-74.0, -5.0),
    'gulf region': (51.0, 25.5), 'persian gulf': (51.0, 26.5),
    'silicon valley': (-122.0, 37.37),
    # Major historical polities and physical macro-features appear constantly
    # in explainer scripts but are absent from modern administrative data.
    # These are representative evidence centroids, not claims of exact borders.
    'ottoman empire': (32.8, 39.0), 'roman empire': (12.5, 41.9),
    'byzantine empire': (29.0, 41.0), 'persian empire': (53.7, 32.4),
    'mongol empire': (106.9, 47.9), 'austro-hungarian empire': (16.4, 48.2),
    'soviet union': (37.6, 55.8), 'british empire': (-0.1, 51.5),
    'andes': (-70.0, -32.0), 'andes mountains': (-70.0, -32.0),
    'himalayas': (84.0, 28.0), 'himalaya': (84.0, 28.0),
    'alps': (10.0, 46.5), 'rocky mountains': (-110.0, 43.0),
    'nile river': (31.0, 26.5), 'amazon rainforest': (-62.0, -4.0),
    'sahara desert': (12.0, 21.0), 'gobi desert': (105.0, 42.0),
}.items()}


def find_place(name: str) -> dict | None:
    """Resolve a script place name to {'lon','lat','name','kind','rings?'}.
    Countries come back with polygon rings; cities return a point."""
    n = _norm(name)
    # the alias wins when it resolves ('congo' -> DRC), but the data uses the
    # plain name for some ('turkey', 'gambia') — fall back to what was said
    names = [ALIASES.get(n, n)]
    if names[0] != n:
        names.append(n)
    cs = countries()
    for n in names:
        if n in _REGIONS:
            lon, lat = _REGIONS[n]
            return {'lon': lon, 'lat': lat, 'name': name.title(),
                    'kind': 'region'}
        if n in cs:
            c = cs[n]
            return {'lon': c['lon'], 'lat': c['lat'], 'name': c['name'],
                    'kind': 'country', 'rings': c['rings']}
        a1 = admin1()
        if n in a1:
            return dict(a1[n])
        # city: prefer capitals/megacities and the best-scalerank match
        cands = [p for p in places() if _norm(p['name']) == n
                 or _norm(p['ascii']) == n
                 or n in {_norm(a) for a in p['alt'].split(',') if a}]
        if cands:
            cands.sort(key=lambda p: (not p['capital'], not p['mega'],
                                      p['rank']))
            p = cands[0]
            return {'lon': p['lon'], 'lat': p['lat'], 'name': p['name'],
                    'kind': 'city', 'country': p['country'],
                    'adm1': p['adm1'], 'rank': p['rank'],
                    'capital': p['capital'], 'mega': p['mega']}
    return None
