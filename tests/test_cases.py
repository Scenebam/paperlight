"""The investigation shots: every one of them, in every shape of picture."""
import copy
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1] / "paperlight")]
import cases
import film
import fit
import moves
import scenery
import stock
from lens import look, perspective
import test_paperlight as helpers
from test_paperlight import scenes

SHAPES = {"wide": 16 / 9, "square": 1, "upright": 9 / 16}
TOLD = {
    "trail": ("The hacker sent 500 coins to a mixer, then to wallet two, then to an exchange.", {"stops": [{"label": "The hacker", "kind": "person", "display": "500 coins", "cue": "hacker"}, {"label": "Mixer", "kind": "mixer", "cue": "a mixer", "keeps": {"label": "Fee"}}, {"label": "Wallet two", "cue": "wallet two"}, {"label": "Exchange", "kind": "exchange", "cue": "an exchange"}]}),
    "burst": ("The thief split the money across 80 wallets, and later one exchange took it all.", {"from": {"label": "The thief", "kind": "person"}, "count": 80, "to": "80 wallets", "cue": "split", "into": {"label": "One exchange", "kind": "exchange", "cue": "one exchange"}}),
    "globe": ("The money went from Sofia to Dubai and on to Hong Kong.", {"stops": [{"place": "Sofia", "lat": 42.7, "lon": 23.3, "cue": "Sofia"}, {"place": "Dubai", "lat": 25.2, "lon": 55.3, "cue": "Dubai"}, {"place": "Hong Kong", "lat": 22.3, "lon": 114.2, "cue": "Hong Kong"}]}),
    "seize": ("Investigators found $30 million and froze it, but $4 million was already gone.", {"held": {"label": "Found", "display": "$30 million", "cue": "$30 million"}, "by": "Frozen", "cue": "froze", "lost": {"label": "Gone", "display": "$4 million"}}),
    "chute": ("They placed the cash, layered it through shells, and bought houses.", {"steps": [{"label": "Placed", "cue": "placed"}, {"label": "Layered", "cue": "layered"}, {"label": "Houses", "cue": "houses"}], "result": {"label": "Clean money"}}),
    "pyramid": ("The founder had promoters, the promoters had recruits, and then the money stopped.", {"levels": [{"label": "Founder", "cue": "founder"}, {"label": "Promoters", "count": 5, "cue": "promoters"}, {"label": "Recruits", "count": 40, "cue": "recruits"}], "fall_cue": "stopped"}),
    "balloon": ("It was worth $20 billion, then $47 billion, and then it burst to $8 billion.", {"steps": [{"value": 20, "display": "$20 billion", "cue": "$20"}, {"value": 47, "display": "$47 billion", "cue": "$47"}], "ends": "pop", "end_cue": "burst", "after": {"display": "$8 billion"}}),
    "cards": ("It rested on a loan, a token and a promise, and the loan was called.", {"items": [{"label": "A loan", "cue": "a loan"}, {"label": "A token", "cue": "token"}, {"label": "A promise", "cue": "promise"}], "fall_cue": "was called"}),
    "rug": ("Buyers put in $8 million, and overnight the founders took it all.", {"on": {"label": "Buyers", "display": "$8 million", "cue": "Buyers"}, "cue": "took", "taken": {"label": "Taken"}, "left": {"label": "Left behind"}, "people": 24}),
    "nest": ("Alpine belonged to Harbor, Harbor to a trust, and inside was the brother.", {"layers": [{"label": "Alpine", "cue": "Alpine"}, {"label": "Harbor", "cue": "Harbor"}, {"label": "A trust", "cue": "a trust"}], "inside": {"label": "The brother", "kind": "person", "cue": "brother"}}),
    "match": ("312 coins went in and 312 coins came out five minutes later, and the two matched.", {"left": "Went in", "right": "Came out", "pairs": [{"label": "Amount", "left": "312", "right": "312", "cue": "312 coins"}, {"label": "Time", "left": "2:04", "right": "2:09", "cue": "five minutes"}], "cue": "matched", "verdict": "Matched"}),
    "roll": ("The hacker paid the mixer 500, the mixer paid wallet two 300.", {"rows": [{"from": "Hacker", "to": "Mixer", "amount": "500", "cue": "hacker"}, {"from": "Mixer", "to": "Wallet two", "amount": "300", "when": "2:04", "cue": "wallet two"}]}),
    "board": ("A phone number, a plane ticket, an email and a photo pointed to one person.", {"center": {"label": "One person", "cue": "one person"}, "clues": [{"label": "Phone number", "cue": "phone"}, {"label": "Plane ticket", "cue": "plane"}, {"label": "Email", "cue": "email"}, {"label": "Photo", "look": "photo", "cue": "photo"}]}),
    "chat": ("He wrote, move it tonight. She said, they are watching.", {"messages": [{"from": "He", "text": "Move it tonight.", "cue": "move it"}, {"from": "She", "text": "They are watching.", "cue": "they are"}]}),
    "calendar": ("She was last seen in October 2017, and charged in 2019.", {"days": [{"label": "October 2017", "what": "Last seen", "cue": "October"}, {"label": "2019", "what": "Charged", "cue": "2019"}]}),
    "gears": ("Cheap loans fed a building boom, the boom fed jobs, jobs fed more loans, until one bank stopped.", {"wheels": [{"label": "Cheap loans", "cue": "Cheap loans"}, {"label": "Building boom", "cue": "building boom"}, {"label": "Jobs", "cue": "jobs"}, {"label": "More loans", "cue": "more loans"}], "jam_cue": "stopped"}),
    "layers": ("On the surface it was a school. Beneath that was a printing press, and beneath the press was a tunnel.", {"sheets": [{"label": "A school", "cue": "a school"}, {"label": "A printing press", "cue": "a printing press"}, {"label": "A tunnel", "cue": "a tunnel"}]}),
    "mobile": ("The minister had a driver, a cousin, a banker and a lawyer, and in March the banker was cut loose.", {"top": {"label": "The minister"}, "parts": [{"label": "Driver", "cue": "a driver"}, {"label": "Cousin", "cue": "a cousin"}, {"label": "Banker", "cue": "a banker"}, {"label": "Lawyer", "cue": "a lawyer"}], "cut": "Banker", "cut_cue": "cut loose"}),
    "cycle": ("Prices rise, so people buy more, so stock runs out, so prices rise again, until the ships arrive.", {"steps": [{"label": "Prices rise", "cue": "Prices rise"}, {"label": "People buy more", "cue": "buy more"}, {"label": "Stock runs out", "cue": "runs out"}], "break_cue": "ships arrive"}),
    "fork": ("The captain could turn back to port, or push on through the ice. She pushed on.", {"who": {"label": "The captain"}, "roads": [{"label": "Turn back to port", "cue": "turn back"}, {"label": "Through the ice", "cue": "through the ice"}], "take": "Through the ice", "cue": "She pushed on"}),
    "spread": ("The fever began in the harbour, reached the market, then the school, and by winter the whole hill.", {"origin": {"label": "The harbour", "cue": "harbour"}, "reached": [{"label": "The market", "cue": "market"}, {"label": "The school", "cue": "school"}, {"label": "The whole hill", "cue": "whole hill"}]}),
    "tug": ("The miners wanted a raise and the owners wanted longer hours, and after nine weeks the miners won.", {"sides": [{"label": "The miners", "cue": "The miners"}, {"label": "The owners", "cue": "the owners"}], "wins": "The miners", "cue": "miners won"}),
    "press": ("The bridge is safe, the papers said. A week later, the bridge has fallen. Then, nobody was warned.", {"pages": [{"text": "The bridge is safe", "cue": "The bridge is"}, {"text": "The bridge has fallen", "cue": "the bridge has"}, {"text": "Nobody was warned", "cue": "nobody was"}]}),
    "versus": ("The old mill had 40 workers and one engine. The new mill had 6 workers and nine engines.", {"left": {"label": "The old mill", "cue": "old mill"}, "right": {"label": "The new mill", "cue": "new mill"}, "rows": [{"label": "Workers", "left": "40", "right": "6", "cue": "40 workers"}, {"label": "Engines", "left": "one", "right": "nine", "cue": "one engine"}]}),
    "streams": ("Of the $100 million, $60 million went to loans, $25 million to houses and $5 million to a plane.", {"from": {"label": "Donations", "display": "$100 million", "value": 100}, "parts": [{"label": "Loans", "display": "$60 million", "value": 60, "cue": "loans"}, {"label": "Houses", "display": "$25 million", "value": 25, "cue": "houses"}, {"label": "A plane", "display": "$5 million", "value": 5, "cue": "a plane"}]}),
    "reaction": ("The rains failed, so the harvest failed, so prices rose, so people marched, and the government fell.", {"steps": [{"label": "The rains failed", "cue": "rains failed"}, {"label": "The harvest failed", "cue": "harvest failed"}, {"label": "Prices rose", "cue": "prices rose"}, {"label": "People marched", "cue": "people marched"}, {"label": "The government fell", "cue": "government fell"}]}),
    "sift": ("Out of 1,200 patients, 300 had the gene, 45 fell ill, and 3 recovered.", {"stages": [{"label": "Patients", "display": "1,200", "value": 1200, "cue": "patients"}, {"label": "Had the gene", "display": "300", "value": 300, "cue": "the gene"}, {"label": "Fell ill", "display": "45", "value": 45, "cue": "fell ill"}, {"label": "Recovered", "display": "3", "value": 3, "cue": "recovered"}]}),
    "web": ("The minister called the banker, the banker paid the broker, the broker paid the driver, and the driver worked for the minister.", {"links": [{"from": "The minister", "to": "The banker", "cue": "called"}, {"from": "The banker", "to": "The broker", "cue": "paid the broker"}, {"from": "The broker", "to": "The driver", "cue": "paid the driver"}, {"from": "The driver", "to": "The minister", "cue": "worked for"}], "kinds": {"The minister": "person", "The banker": "bank", "The driver": "person"}, "center": {"label": "The minister"}}),
    "trial": ("In the group that took the drug, 8 of 100 fell ill. In the other group, 32 of 100 did.", {"groups": [{"label": "Took the drug", "hit": 8, "total": 100, "display": "8 of 100", "cue": "the drug"}, {"label": "The other group", "hit": 32, "total": 100, "display": "32 of 100", "cue": "other group"}]}),
    "weigh": ("For the accident theory there was the ice. Against it, a cut cable, a missing log and two witnesses.", {"left": {"label": "An accident"}, "right": {"label": "Not an accident"}, "points": [{"label": "The ice", "side": "left", "cue": "the ice"}, {"label": "A cut cable", "side": "right", "cue": "cut cable"}, {"label": "A missing log", "side": "right", "cue": "missing log"}, {"label": "Two witnesses", "side": "right", "cue": "two witnesses"}]}),
    "needle": ("The safe limit was 50. In March it read 38. By June it read 210.", {"limit": {"label": "Safe limit", "display": "50", "value": 50}, "readings": [{"label": "March", "display": "38", "value": 38, "cue": "38"}, {"label": "June", "display": "210", "value": 210, "cue": "210"}]}),
    "tape": ("At 9:02 the alarm rang. At 9:05 the guard called. Not until 11:40 did anyone come.", {"marks": [{"label": "9:02", "what": "The alarm", "at": 542, "cue": "9:02"}, {"label": "9:05", "what": "The guard called", "at": 545, "cue": "9:05"}, {"label": "11:40", "what": "Anyone came", "at": 700, "cue": "11:40"}]}),
    "claim": ("The company reported 4 million customers. The audit found 900,000.", {"said": {"label": "Reported", "display": "4 million", "value": 4000000, "cue": "4 million"}, "real": {"label": "The audit", "display": "900,000", "value": 900000, "cue": "900,000"}}),
    "snowball": ("The debt was $2,000, then $9,000, then $40,000.", {"steps": [{"label": "The debt", "display": "$2,000", "value": 2000, "cue": "$2,000"}, {"label": "Then", "display": "$9,000", "value": 9000, "cue": "$9,000"}, {"label": "At last", "display": "$40,000", "value": 40000, "cue": "$40,000"}]}),
    "ruled": ("It was not the engine, not the weather, and not the pilot. That left the fuel.", {"out": [{"label": "The engine", "cue": "engine"}, {"label": "The weather", "cue": "weather"}, {"label": "The pilot", "cue": "pilot"}], "left": {"label": "The fuel", "cue": "the fuel"}}),
    # ordinary life
    "play": ("The boy gave his dog a bone and laughed.", {"cast": [{"name": "boy", "look": "boy"}, {"name": "dog", "look": "dog"}], "things": [], "acts": [{"who": "boy", "do": "pet", "to": "dog", "cue": "gave"}, {"who": "boy", "do": "laugh", "cue": "laughed"}]}),
    "journey": ("She rode past the mill and the old church.", {"who": {"name": "woman", "look": "woman"}, "by": "bicycle", "stops": [{"label": "The mill", "look": "windmill", "cue": "mill"}, {"label": "The old church", "look": "church", "cue": "church"}]}),
    "together": ("The whole street danced around the tree.", {"people": [{"look": "man"}, {"look": "woman"}, {"look": "girl"}], "do": "dance", "end_cue": "tree", "middle": {"look": "tree"}}),
    "changed": ("Where the school stood there is now a tower.", {"then": {"label": "The school", "things": ["school"]}, "now": {"label": "A tower", "things": ["building"]}, "cue": "now"}),
    "thoughts": ("He dreamed of the sea and a red boat.", {"who": {"name": "boy", "look": "boy"}, "mind": "dream", "things": [{"look": "boat", "label": "A red boat", "cue": "boat"}]}),
    "climb": ("She passed the exam, then the interview, and then she fell.", {"who": {"name": "woman", "look": "woman"}, "steps": [{"label": "The exam", "cue": "exam"}, {"label": "The interview", "cue": "interview"}], "fall_cue": "fell"}),
    "heavens": ("The sun went down and the stars came out.", {"skies": [{"what": "sunset", "cue": "down"}, {"what": "stars", "cue": "stars"}], "who": [{"look": "man"}]}),
    "grow": ("The seed became a leaf, and the leaf a tree.", {"what": "tree", "stages": [{"label": "The seed", "cue": "seed"}, {"label": "A tree", "cue": "tree"}]}),
    "rooms": ("Mother slept in the attic and father worked in the kitchen.", {"rooms": [{"label": "The attic", "look": "woman", "do": "sleep", "cue": "attic"}, {"label": "The kitchen", "look": "man", "do": "work", "cue": "kitchen"}]}),
    "unlock": ("He opened the chest and found a map.", {"what": "chest", "inside": {"label": "A map", "look": "map"}, "cue": "found"}),
    "zoom": ("One house in one town in one wide world.", {"levels": [{"label": "One house", "look": "house", "cue": "house"}, {"label": "One wide world", "look": "world", "cue": "world"}]}),
    "small": ("He stood under the great mountain.", {"who": {"name": "boy", "look": "boy"}, "against": {"label": "The great mountain", "look": "mountain"}, "cue": "mountain"}),
    "threads": ("Ada met Ben, and then they parted.", {"lives": [{"label": "Ada"}, {"label": "Ben"}], "events": [{"what": "meet", "label": "Met", "cue": "met"}, {"what": "part", "label": "Parted", "cue": "parted"}]}),
    "album": ("There is my father, and there is my dog.", {"photos": [{"look": "man", "with": [], "label": "My father", "cue": "father"}, {"look": "dog", "with": [], "label": "My dog", "cue": "dog"}]}),
    "letter": ("She wrote, \"I will wait for you.\"", {"lines": [{"text": "I will wait for you.", "cue": "I will wait"}]}),
}


def plan(shot, ground=None, **more):
    said, told = TOLD[shot]; told = {**copy.deepcopy(told), **more}; return film.tidy({"beats": [{"id": "b1", "shot": shot, "mood": "tense", "ground": ground, "narration": said, "assets": [], shot: told}]})


WORDS = ("caption", "stamp", "case-name", "case-bubble", "case-clue", "case-num", "tally-tile"); BAKED = {}


def sizes(b):
    """The true proportions of everything with words on it."""
    made = {}
    for name, (kind, a) in cases.sheets(b).items():
        if kind not in WORDS: continue
        key = repr((kind, a))
        if key not in BAKED:
            with tempfile.TemporaryDirectory() as folder: BAKED[key] = film.bake((folder, name, kind, a))[0][1]
        made[name] = BAKED[key]
    return made


def staged(shot, shape, ground=None, **more):
    p = plan(shot, ground, **more); b = p["beats"][0]; real, any_ = helpers.staged, helpers.AnyAspect; true = any_(sizes(b)); helpers.AnyAspect = lambda: true
    def longer(q, clocks, kit): c = clocks[0]; c["end"] = max(c["end"], cases.hold(b, lambda x: c["cue"].get(x.get("cue"), c["start"]), c["start"])); return real(q, clocks, kit)
    helpers.staged = longer
    try: return scenes(p, shape)[0]
    finally: helpers.staged, helpers.AnyAspect = real, any_


def seen(view, points):
    p = np.column_stack([np.array(points, float), np.ones(len(points))]) @ (perspective(view.fov, view.aspect) @ look(view.eye, view.target, (math.sin(view.roll), math.cos(view.roll), 0))).T; return p[:, :2] / p[:, 3:]


def test_the_list_of_shots_and_what_is_told_of_them_agree():
    assert set(cases.SHOTS) == set(cases.SPEC) == set(TOLD); told = moves.table()["case_shots"]; assert set(told) == set(TOLD) and all(q["does"] for q in told.values())


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("shot", TOLD)
def test_every_moment_can_be_filmed_and_names_stay_in_the_picture(shot, shape):
    s = staged(shot, SHAPES[shape], {"nest": "mailroom", "rug": "stage"}.get(shot)); sheets = {*film.wanted({"beats": [s.b]}, ".")}; bare = 0
    for t in np.arange(s.start, s.end, .1):
        items, view = s.items(t), s.view(t); assert np.isfinite(view.eye).all() and all(np.isfinite(i.model()).all() for i in items)
        for i in items: assert i.tex in sheets or not i.tex.startswith(("b1", "tally:")), i.tex
        bare = 0 if any(i.tex.startswith("tally:b1:") for i in items) else bare + 1; assert bare < 12, f"nothing to see at {t:.1f}"
    t = s.end - .15; view = s.view(t); names = {i.tex for i in s.items(t)}
    for key, box in s.desk.where.items():
        if cases.case_kit.texture("b1", key) in names: assert np.abs(seen(view, box)).max() < 1.0, f"{key} is cut off"


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("shot", TOLD)
def test_no_two_names_lie_on_each_other(shot, shape):
    s = staged(shot, SHAPES[shape]); t = s.end - .15; view = s.view(t); names = {i.tex for i in s.items(t)}; boxes = {k: seen(view, q) for k, q in s.desk.where.items() if cases.case_kit.texture("b1", k) in names}; keys = list(boxes)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            (ax, ay), (aX, aY), (bx, by), (bX, bY) = boxes[a].min(0), boxes[a].max(0), boxes[b].min(0), boxes[b].max(0); over = max(0, min(aX, bX) - max(ax, bx)) * max(0, min(aY, bY) - max(ay, by)); assert over < .12 * min((aX - ax) * (aY - ay), (bX - bx) * (bY - by)), (a, b)


@pytest.mark.parametrize("shot, key, ways", [(k, name, ways) for k, q in cases.SPEC.items() for name, ways in q["optional"].items()])
def test_every_way_of_playing_a_shot_works(shot, key, ways):
    for way in ways:
        for shape in SHAPES.values(): s = staged(shot, shape, **{key: way}); [s.items(t) for t in np.linspace(s.start, s.end, 9)]


@pytest.mark.parametrize("shot", [k for k, q in cases.SPEC.items() if q["rows"]])
def test_the_fewest_and_the_most_things_fit(shot):
    key, least, most = cases.SPEC[shot]["rows"]; rows = TOLD[shot][1][key]
    for n in (least, most):
        for shape in SHAPES.values():
            s = staged(shot, shape, **{key: [{k: v for k, v in rows[i % len(rows)].items() if k != "cue"} for i in range(n)], **({"cut": rows[0]["label"]} if shot == "mobile" else {})}); t = s.end - .15; view = s.view(t); names = {i.tex for i in s.items(t)}
            for k, box in s.desk.where.items():
                if cases.case_kit.texture("b1", k) in names: assert np.abs(seen(view, box)).max() < 1.0, (n, shape, k)


@pytest.mark.parametrize("shot, more, said", [("trail", {"stops": []}, "2 to 7 stops"), ("burst", {"count": 1}, "whole number"), ("globe", {"stops": [{"place": "X", "lat": 99, "lon": 0}] * 2}, "not on the earth"), ("rug", {"on": None}, "needs on"), ("match", {"pairs": [{"left": "1"}]}, "needs right"), ("balloon", {"ends": "sinks"}, "pop, leak"), ("trail", {"stops": [{"label": "a", "kind": "ufo"}] * 2}, "no model"), ("board", {"center": {"label": "x" * 60}}, "too long")])
def test_a_plan_that_cannot_be_filmed_says_why(shot, more, said):
    with pytest.raises(SystemExit, match=said): plan(shot, **more)


def test_new_places_and_tables_can_be_printed():
    import backlots
    for g in backlots.PLACES:
        for i in (0, 1): img = scenery.bake(f"place:layer:{g}:{i}"); assert .15 < (img[..., 3] > 128).mean() < .98, g
    for g in ("corkboard", "cutting-mat", "world-map", "printout", "banknote-paper"): assert scenery.sheet(g).shape == (1500, 2300, 3)


def test_pages_leave_in_every_way_and_are_gone_at_the_end():
    from types import SimpleNamespace as N
    from lens import View
    for style in film.LEAVES:
        if style == "carry": continue
        stage = film.Stage.__new__(film.Stage); stage.scenes = [N(id="a", end=1.0, b={}), N(id="b", start=1.0, b={"transition": style})]; stage.taken = {0: ["page0l", "page0r"] if film.LEAVES[style][0] == "rip" else ["page0"]}; stage.lens = N(facing=lambda v, d: (np.eye(4), 8.0, 4.5)); long = film.LEAVES[style][1]; view = View(eye=(0, 0, 10), target=(0, 0, 0))
        for u in (0, .3, .7, .99): assert all(np.isfinite(i.model()).all() for i in stage.leaving(0, 1 + u * long, view)) and (u > .9 or stage.leaving(0, 1 + u * long, view))
        assert stage.leaving(0, 1 + long, view) == []


def test_every_word_a_shot_waits_for_is_heard():
    import voice
    for shot, (said, told) in TOLD.items():
        want = lambda x: [v for k, v in x.items() if k.endswith("cue")] + [c for v in x.values() for c in want(v)] if isinstance(x, dict) else [c for v in x for c in want(v)] if isinstance(x, list) else []
        b = plan(shot)["beats"][0]; assert sorted(voice.cues({k: v for k, v in b.items() if k != "set"})) == sorted(want(told)) and set(want(told)) <= set(voice.cues(b)), shot   # `set` holds what the sky and the faces wait for


@pytest.mark.parametrize("mind", ("dream", "memory", "wish", "fear"))
def test_every_kind_of_thought_has_its_paper(mind):
    for look in ("boy", "man", "old woman", "penguin", "ant"):
        s = staged("thoughts", 16 / 9, "home", mind=mind, who={"name": "one", "look": look}); sheets = {*film.wanted({"beats": [s.b]}, ".")}
        for t in np.linspace(s.start, s.end, 7): assert {i.tex for i in s.items(t)} <= sheets, (mind, look)


def test_a_bridge_is_walked_over_and_not_through():
    import life
    b = plan("play", "farm", cast=[{"name": "farmer", "look": "man"}, {"name": "sheep", "look": "sheep"}], things=[{"name": "bridge", "look": "bridge"}], acts=[{"who": "farmer", "do": "walk", "to": "bridge"}, {"who": "sheep", "do": "follow", "to": "farmer"}])["beats"][0]
    tr, _ = life.staged(b, lambda q: 0, 0); span = tr.find("bridge")
    for who in ("farmer", "sheep"):
        p = tr.find(who); at = [p.at(t)[0][0] for t in np.linspace(0, 30, 600)]; up = [p.raised(t, x) for t, x in zip(np.linspace(0, 30, 600), at)]
        assert at[0] < span.home[0] - span.r and at[-1] > span.home[0] + span.r and max(up) > .6 * span.H, who
        assert all(h > .2 for x, h in zip(at, up) if abs(x - span.home[0]) < span.r * .6) and max(abs(a - b) for a, b in zip(up, up[1:])) < .25, who   # up, over and down, with no step in it


def test_what_is_picked_up_lay_there_and_ends_in_the_hand():
    import life
    b = plan("play", "shop", cast=[{"name": "man", "look": "man"}], things=[{"name": "broom", "look": "broom"}], acts=[{"who": "man", "do": "take", "with": "broom"}])["beats"][0]; tr, _ = life.staged(b, lambda q: 0, 0)
    assert tr.find("broom") and tr.find("man").holds[-1][1] == "broom" and ("vanish" in [w for _, w in tr.find("broom").does])


def test_things_let_go_together_land_together_and_fall_slower_on_the_moon():
    import life, stage
    b = plan("play", "space", cast=[{"name": "astronaut", "look": "man", "wears": "astronaut"}], things=[{"name": "hammer", "look": "hammer"}, {"name": "feather", "look": "feather"}], acts=[{"who": "hammer", "do": "drop", "cue": "let go"}, {"who": "feather", "do": "drop", "cue": "let go"}])["beats"][0]; tr, _ = life.staged(b, lambda q: 2, 0)
    hammer, feather = tr.find("hammer"), tr.find("feather"); assert hammer.does == feather.does and not hammer.table and not feather.table
    assert stage.plunge(0, 1) == stage.DROP and stage.plunge(.7, 1) < .4 < 2 < stage.plunge(.7, .2) and stage.plunge(9, .2) == 0


def test_somebody_who_hides_goes_behind_it():
    import direct, life
    b = plan("play", "kitchen", cast=[{"name": "Bello", "look": "man"}], things=[{"name": "counter", "look": "counter"}, {"name": "bread", "look": "bread"}], acts=[{"who": "Bello", "do": "crouch", "to": "counter"}])["beats"][0]; tr, _ = life.staged(b, lambda q: 0, 0); man, counter = tr.find("Bello"), tr.find("counter")
    assert man.poses[-1][1] == "crouch" and abs(man.spot()[0] - counter.home[0]) < .05 and man.spot()[1] > counter.home[1]
    dark = lambda light: sum(direct.looks({"mood": "tense", "ground": "kitchen", "set": {"hour": "night", "light": light}})[2]); assert dark("noir") < .7 * dark("lamp")


def test_whoever_slept_is_still_lying_there():
    import life
    b = plan("play", "snowfield", cast=[{"name": "wolf", "look": "wolf"}, {"name": "boy", "look": "boy", "was": "sleep"}], things=[], acts=[{"who": "wolf", "do": "lie", "to": "boy"}])["beats"][0]; tr, _ = life.staged(b, lambda q: 0, 0)
    assert all(tr.find("boy").posed(t)[2] == "sleep" for t in (0, 2, 6))


def test_nobody_cries_behind_a_candle():
    import life
    b = plan("play", "harbor", cast=[{"name": "Mara", "look": "woman"}], things=[], acts=[{"who": "Mara", "do": "cry", "with": "candle"}])["beats"][0]; tr, _ = life.staged(b, lambda q: 0, 0); assert tr.find("Mara").holds[-1][1] is None


def test_every_new_place_and_thing_can_be_filmed():
    for ground in ("tower", "shop", "deck"):
        b = plan("play", ground, cast=[{"name": "man", "look": "man"}], things=[{"name": q, "look": q} for q in ("broom", "clock", "egg")], acts=[{"who": "man", "do": "work", "to": "clock"}])["beats"][0]; assert b["ground"] == ground
        s = staged("play", 16 / 9, ground, cast=b["play"]["cast"], things=b["play"]["things"], acts=b["play"]["acts"]); assert {i.tex for i in s.items(s.end - .2)} <= {*film.wanted({"beats": [s.b]}, ".")}


def test_a_storm_told_by_the_sky_falls():
    p = film.tidy({"beats": [{"id": f"b{i}", "shot": "play", "mood": "tense", "ground": g, "narration": n, "assets": [], "play": {"cast": [{"look": "man"}], "acts": [{"who": "man", "do": "wait"}]}} for i, (g, n) in enumerate((("beach", "By noon the sky had turned black."), ("deck", "He held on to the rope."), ("beach", "In the morning he was home.")))]})
    assert [q["set"].get("weather") for q in p["beats"]] == ["storm", "storm", None]


def test_a_missing_sheet_never_stops_a_film(tmp_path, monkeypatch):
    monkeypatch.delenv("PAPERLIGHT_STRICT", raising=False); assert film.Kit(tmp_path, {}, {}, {}).load("no:such").shape == (8, 8, 4)
