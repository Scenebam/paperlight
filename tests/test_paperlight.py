"""python -m pytest test  (no pictures, voice or network needed)"""
import types
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).parent
ENGINE = HERE.resolve().parent / "paperlight"
sys.path.insert(0, str(ENGINE))
import acts
import chart
import cutouts
import film
import frame
import scenery
import space
import moves
import stock
import tally
import travel
import voice
from direct import hash_of, scenes as staged
from lens import Item, Lens, View

PLANS = sorted(HERE.glob("*.json"))


class AnyAspect(dict):
    def __missing__(self, k): return 1.4
    def __contains__(self, k): return True


def scenes(plan, shape=16 / 9):
    clock, made = 0.0, []; [b.update(shape=shape) for b in plan["beats"]]
    atlas = {b["id"]: stock.Atlas(b["route"]["stops"]).at for b in plan["beats"] if b["route"]} | {b["id"]: [(.5, .5)] * (1 + len(b["points"]["places"])) for b in plan["beats"] if b.get("points")}; kit = film.Kit(".", AnyAspect(), {}, atlas); kit.shape = shape
    for b in plan["beats"]:
        words = b["narration"].split(); clean = lambda s: " ".join("".join(c if c.isalnum() else " " for c in s.lower()).split()); cue = {}
        for c in voice.cues(b):
            at = clean(b["narration"]).find(clean(c)); assert at >= 0, f"{c!r} is not in the narration of {b['id']}"
            cue[c] = clock + at / len(clean(b["narration"])) * len(words) * .38
        end = clock + len(words) * .38 + .5; made.append({"start": clock, "end": end, "cue": cue}); clock = end
    return staged(plan, made, kit)


@pytest.mark.parametrize("path", PLANS, ids=lambda p: p.stem)
def test_every_moment_can_be_filmed_and_is_never_bare(path):
    for s in scenes(film.tidy(json.loads(path.read_text()))):
        for t in np.arange(s.start, s.end, .1):
            items, view = s.items(t), s.view(t)
            assert np.isfinite(view.eye).all() and all(np.isfinite([i.x, i.y, i.z, i.w, i.h]).all() for i in items)
            if t > s.start + (1.9 if s.place_name else .8) and s.b["shot"] != "route": assert any("/" in i.tex or i.tex == "note" for i in items), f"{s.id} shows nothing at {t:.1f}"


@pytest.mark.parametrize("shape", [1, 9 / 16])
@pytest.mark.parametrize("path", PLANS, ids=lambda p: p.stem)
def test_a_square_and_an_upright_film_keep_the_story_in_view(path, shape):
    for s in scenes(film.tidy(json.loads(path.read_text())), shape):
        assert s.view(s.start).aspect == shape and (s.b["shot"] in ("route", "cluster") or not [t for t in frame.bare(s) if t > s.start + 1.9]), s.id   # a map is never bare
        if not s.laid: continue
        view = s.view(s.end - .1); cast = {q.tex for q in space.cast(s) if q.at < s.end - 1}
        for i in s.items(s.end - .1):
            if i.tex in cast: assert frame.seen(view, i) > .5, (s.id, i.tex)


NUMBERS = {
    "tank": {"unit": "$", "goal": 500000, "steps": [{"value": 120000, "display": "$120,000", "cue": "two", "label": "By March"}], "label": "Paid"},
    "receipt": {"unit": "$", "rows": [{"label": "Rent", "value": 900}, {"label": "Lawyer", "value": 2400, "cue": "two"}]},
    "people": {"total": 20, "hit": 7, "cue": "two", "label": "Workers"},
    "jar": {"items": [{"label": "Lagos", "value": 42}, {"label": "Kano", "value": 17, "cue": "two"}]},
    "flaps": {"rows": [{"label": "Lagos", "value": 128}, {"label": "Kano", "value": 64, "cue": "two"}]},
    "strokes": {"total": 47, "cue": "two", "label": "Days"},
    "abacus": {"steps": [{"value": 15846, "cue": "two", "label": "Recount"}], "label": "Votes"},
    "counter": {"unit": "$", "steps": [{"value": 1250000, "cue": "two", "label": "By nine"}]},
    "rank": {"items": [{"label": "A", "value": 3}, {"label": "B", "value": 1, "cue": "two"}]},
    "share": {"unit": "%", "parts": [{"label": "A", "value": 25}, {"label": "B", "value": 75, "cue": "two"}]},
    "ratio": {"hit": 6, "total": 10, "cue": "two"},
    "ledger": {"rows": [{"label": "A", "value": 3}, {"label": "B", "value": -3, "cue": "two"}], "total": {"value": 0, "cue": "worth"}},
    "gauge": {"unit": "%", "max": 100, "steps": [{"value": 92, "cue": "two"}], "label": "Pressure"},
}


@pytest.mark.parametrize("shape", [1, 9 / 16])
@pytest.mark.parametrize("shot", NUMBERS)
def test_a_figure_is_whole_and_large_in_every_shape(shot, shape, tmp_path):
    b = {"id": "b", "shot": shot, "narration": "First we hear one and then we hear two and finally it is worth all of this in the end.", shot: json.loads(json.dumps(NUMBERS[shot]))}
    plan = film.tidy({"beats": [b]}); b["shape"] = shape; jobs = film.wanted(plan, tmp_path); size = {}
    for n, (k, v) in jobs.items():
        if n.startswith(("count", "tally")): size |= {name: ratio for name, ratio, _ in film.bake((tmp_path, n, k, v))}
    for t in ("ground", "panel", "litter"): size |= {n: 1.4 for n in jobs if n.startswith(t)}
    kit = film.Kit(tmp_path, size, {}, {}); kit.shape = shape; s, = staged(plan, [{"start": 0, "end": 9, "cue": {"two": 2.5, "worth": 4}}], kit)
    view = s.view(8.9); mine = [i for i in s.items(8.9) if frame.told(i) and i.tex != "pin"]; p = np.concatenate([frame.shape(view, i) for i in mine]) / (frame.W, frame.H)
    assert p.min() > -.03 and p.max() < 1.03, (p.min(0), p.max(0))
    across, up = p.max(0) - p.min(0); assert max(across, up) > .7
    if shape < 1 and shot != "counter": assert up > .4


def travel_beat(shot, **fields):
    return {"id": "money", "shot": shot, "mood": "cold", "assets": [],
            "narration": "The first wire leaves, the second follows, and the fee goes aside.", shot: fields}


def stop(i, **fields):
    return {"id": i, "label": f"Account {i.upper()}", **fields}


def test_relay_orders_explicit_edges_furnishes_stops_and_skims_a_cut(tmp_path):
    b = travel_beat("relay", stops=[stop("b", value=8, kind="wallet", cut={"label": "Fee account", "value": 2, "cue": "fee"}),
                                  stop("a", unit="ETH", value=8), stop("c", asset="The recipient")],
                    edges=[{"from": "b", "to": "c"}, {"from": "a", "to": "b", "cue": "first wire"}])
    b["assets"] = [{"id": "recipient", "subject": "The recipient", "kind": "document", "document": {"title": "Receipt"}}]
    plan = film.tidy({"beats": [b]})
    assert [(q["id"], q["asset"]) for q in travel.nodes(b)] == [("a", None), ("b", "stop-b"), ("c", "recipient")]
    film.art.from_library(plan, tmp_path)
    jobs = film.wanted(plan, tmp_path)
    assert jobs["coin:ETH"] == ("coin", {"unit": "ETH"})
    assert jobs["money/travel/4"] == ("account", {"name": "Fee account", "amount": None})
    assert jobs["money/travel/4/amount"][1]["text"] == "2 ETH"
    for name in ("coin:ETH", "money/travel/4", "money/travel/4/amount"):
        [(baked, aspect, _)] = film.bake((tmp_path, name, *jobs[name]))
        assert baked == name and aspect > 0 and (tmp_path / (film.safe(name) + ".npy")).is_file()
    when = lambda q, dt: {"first wire": 1.6, "fee": 3.2}.get(q.get("cue"), dt)
    pieces, runs, land = travel.score(b, when, 0)
    assert [(a, z) for a, z, _ in runs] == [(0, 1), (1, 4), (1, 2)]
    assert runs[0][2] == 1.6 and runs[1][2] == 3.2 and runs[2][2] > land[4]
    assert len(pieces) == 9 and sum(p.legs[-1][3] == 4 for p in pieces) == 2


@pytest.mark.parametrize("shot", ["split", "gather"])
def test_travel_fans_preserve_proportion_units_and_landing_times(shot):
    row = [stop("a", value=10, unit="ETH", cue="second"), stop("b", value=40, unit="ETH", cue="first wire"),
           stop("c", value=20, unit="USD"), stop("d", value=0, unit="USD")]
    b = travel_beat(shot, **({"source": stop("hub"), "targets": row} if shot == "split" else {"target": stop("hub"), "sources": row}))
    film.tidy({"beats": [b]})
    when = lambda q, dt: {"first wire": 1, "second": 2.5}.get(q.get("cue"), dt)
    pieces, runs, landed = travel.score(b, when, 0)
    split = shot == "split"
    assert [sum(p.legs[0][3 if split else 2] == i for p in pieces) for i in range(1, 5)] == [2, 8, 8, 0]
    assert {p.unit for p in pieces} == {"", "ETH"}
    assert runs[0] == ((0, 2, 1) if split else (2, 0, 1))
    assert len(landed) == (3 if split else 1)
    assert all(len(p.legs) == 1 and p.legs[0][0] >= .85 for p in pieces)


def test_loop_closes_twice_and_siphons_only_once():
    b = travel_beat("loop", stops=[stop("a", cue="first wire"), stop("b", cue="second", unit="ETH")],
                    leak={"from": "b", "label": "Side pocket", "cue": "fee"})
    film.tidy({"beats": [b]})
    when = lambda q, dt: {"first wire": 1, "second": 2.7, "fee": 3.1}.get(q.get("cue"), dt)
    pieces, runs, land = travel.score(b, when, 0)
    assert b["loop"]["cycles"] == 2
    assert [(a, z) for a, z, _ in runs] == [(0, 1), (1, 3), (1, 0), (0, 1), (1, 0)]
    assert runs[1][2] == 3.1 and runs[2][2] > land[3]
    assert sum(p.legs[-1][3] == 3 for p in pieces) == 2
    a, z = (travel.layout(b)[i].pin for i in (0, 1))
    assert travel.route(a, z, 1, .5) != travel.route(z, a, 1, .5)


@pytest.mark.parametrize("shape", [16 / 9, 1, 9 / 16])
@pytest.mark.parametrize("shot,size", [("relay", 6), ("split", 6), ("gather", 6), ("loop", 5)])
def test_travel_labels_cutouts_and_pins_are_disjoint_and_in_frame(shot, size, shape):
    main = {"split": "source", "gather": "target"}.get(shot)
    row = [stop(str(i), asset=f"asset-{i}", value=i + 1) for i in range(size)]
    if shot == "relay":
        for q in row: q["cut"] = {"label": "Handling fee", "value": 1}
    if shot == "loop": extra = {"leak": {"from": "4", "label": "Side pocket", "value": 1}}
    else: extra = {}
    key = {"split": "targets", "gather": "sources"}.get(shot, "stops")
    b = travel_beat(shot, **{key: row}, **({main: stop("hub", asset="hub")} if main else {}), **extra)
    b["assets"] = [{"id": q["asset"], "subject": q["asset"], "medium": "photo"} for q in travel.nodes(b)]
    plan = film.tidy({"beats": [b]})
    when = lambda q, dt: dt
    end = travel.finish(b, when, 0)
    kit = film.Kit(".", AnyAspect(), {}, {}); kit.shape = b["shape"] = shape
    s, = staged(plan, [{"start": 0, "end": end, "cue": {}}], kit)
    for t in np.linspace(.1, end, 18):
        view = s.view(t)
        items = [i for i in s.items(t) if i.tex.startswith("money/") or i.tex == "pinhead"]
        boxes = [frame.corners(i)[:, :2] for i in items]
        for i, (it, p) in enumerate(zip(items, boxes)):
            assert frame.seen(view, it) > .985, (shot, t, it.tex)
            for k, other in enumerate(boxes[i + 1:], i + 1):
                gap = np.maximum(p.min(axis=0), other.min(axis=0)) - np.minimum(p.max(axis=0), other.max(axis=0))
                assert np.any(gap >= -.015), (shot, t, it.tex, items[k].tex, gap)


@pytest.mark.parametrize("shot,fields,error", [
    ("relay", {}, "needs 2"),
    ("relay", {"stops": [stop("a"), stop("a")]}, "unique"),
    ("relay", {"stops": [stop("a"), stop("b"), stop("c")], "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "a"}]}, "chain"),
    ("split", {"source": stop("a"), "targets": [stop("b"), stop("c", label=" ")]}, "label"),
    ("gather", {"target": stop("a"), "sources": [stop("b", value=float("nan")), stop("c")]}, "nonnegative"),
    ("loop", {"stops": [stop("a"), stop("b")], "cycles": 0}, "positive integer"),
    ("loop", {"stops": [stop("a"), stop("b")], "leak": {"from": "c", "label": "Fee"}}, "existing from stop"),
])
def test_invalid_travel_reports_the_beat_and_problem(shot, fields, error):
    with pytest.raises(SystemExit, match=f"money: {shot} .*{error}"):
        film.tidy({"beats": [travel_beat(shot, **fields)]})


def test_zero_split_has_named_slips_but_no_travel():
    b = travel_beat("split", source=stop("a"), targets=[stop("b", value=0), stop("c", value=0)])
    plan = film.tidy({"beats": [b]}); s, = scenes(plan)
    assert travel.score(b, s.when, s.start) == ([], [], {})
    visible = {i.tex for i in s.items(s.end)}
    assert {"money/travel/0", "money/travel/1", "money/travel/2"} <= visible
    assert not {"note", "thread"} & visible


def test_travel_is_discoverable_and_narration_holds_until_the_last_piece_lands(tmp_path, monkeypatch):
    import hashlib

    catalog = moves.table()["money_travel"]
    assert {k: v["field"] for k, v in catalog.items()} == {k: k for k in ("relay", "split", "gather", "loop")}
    assert all("label" in v["stop"] and v["fields"] for v in catalog.values())
    b = travel_beat("loop", stops=[stop("a", cue="first wire"), stop("b", cue="second")], cycles=3)
    after = {"id": "after", "shot": "hero", "narration": "That is all.", "assets": []}
    plan = film.tidy({"beats": [b, after]})
    monkeypatch.setenv("PAPERLIGHT_VOICE_CACHE", str(tmp_path))
    for q in plan["beats"]:
        line = " ".join(voice.aloud(q["narration"]))
        key = hashlib.sha1(("test|2|" + line).encode()).hexdigest()[:16]
        np.save(tmp_path / f"say-{key}.npy", np.full(voice.RATE, .08, dtype="f4"))
    (clock, _), _ = voice.narrate(plan, "test", tmp_path)
    assert {"first wire", "second"} <= clock["cue"].keys()
    finish = travel.finish(b, lambda q, dt: clock["cue"].get(q.get("cue"), dt), 0)
    assert clock["end"] == pytest.approx(finish)


def test_label_first_supplied_on_a_later_flow_beat_is_on_the_shared_board(tmp_path):
    beat = lambda i, ns, a, z: {"id": i, "shot": "flow", "narration": "It moves again.", "assets": [],
                                 "flow": {"nodes": ns, "edges": [{"from": a, "to": z, "value": 10}]}}
    plan = film.tidy({"beats": [beat("first", [{"id": "a"}, {"id": "b"}], "a", "b"),
                                 beat("second", [stop("b"), {"id": "c"}], "b", "c")]})
    jobs = film.wanted(plan, tmp_path)
    assert jobs["first/board/tag1"][1]["name"] == "Account B"
    assert any(q.tex == "first/board/tag1" for q in scenes(plan)[1].labels)


def test_words_are_placed_by_the_pauses_really_made():
    rate = 8000; talk = lambda s: np.sin(np.arange(int(s * rate)) * .3).astype("f4") * .5; quiet = np.zeros(int(.5 * rate), "f4")
    t = voice.place_words("One two three. Four five six.", np.concatenate([talk(1), quiet, talk(1)]), rate)
    assert abs(t[3][0] - 1.5) < .05 and t[2][1] < 1.05


def test_split_money_keeps_its_nodes_apart():
    n = lambda i: {"id": i, "display": "$1"}; e = lambda a, b: {"from": a, "to": b, "value": 1}
    plan = film.tidy({"beats": [{"id": "f", "shot": "flow", "mood": "cold", "narration": "Money splits in two and then it all meets again here", "assets": [], "money_flow": {"nodes": [n(i) for i in "abcd"], "edges": [e("a", "b"), e("a", "c"), e("b", "d"), e("c", "d")]}}]})
    s = scenes(plan)[0]; tags = [(i.x, i.y) for i in s.items(s.end + 3) if "/tag" in i.tex and "/name" not in i.tex]
    assert len(tags) == 4 and min(np.hypot(a[0] - b[0], a[1] - b[1]) for k, a in enumerate(tags) for b in tags[:k]) > 2


def test_paper_casts_a_shadow():
    white = np.full((32, 32, 4), 235, "u1"); lens = Lens((320, 180), lambda n: white)
    shot = lambda items: np.frombuffer(lens.draw(items, View(aperture=0)), "u1").reshape(180, 320, 3).astype(int)
    sheet = Item("ground", w=30, h=20, fibre=0); bare, covered = shot([sheet]), shot([sheet, Item("card", w=4, h=4, z=.8, fibre=0)])
    assert (bare - covered).max() > 60


def test_solid_paper_edge_keeps_its_lighting_when_normal_points_along_x():
    paper = np.full((32, 32, 4), 210, "u1")
    lens = Lens((160, 90), lambda name: paper)
    view = View(eye=(15, 0, 5), sun=(.8, .2, .6), aperture=0)
    box = Item("paper", mesh=tally.slab(4, 4, 4), fibre=0)
    rgb = np.frombuffer(lens.draw([box], view), "u1").reshape(90, 160, 3)
    assert np.median(rgb[40:50, 76:84]) > 30


@pytest.mark.parametrize(("ground", "back", "sky"), [
    ("city-night", "night", "night"),
    ("trading-floor", "hall", None),
    ("server-room", "tech", None),
    ("courtroom", "hall", None),
    ("vault", "vault", None),
    ("office", "office", None),
    ("harbor", "dawn", "clouds"),
    ("warehouse", "industrial", None),
    ("lab", "lab", None),
    ("desert", "desert", "day"),
])
def test_virtual_sets_bake_stage_and_film(ground, back, sky):
    plan = film.tidy({"ground": ground, "beats": [{"id": "s", "shot": "hero",
                      "narration": "A person stands here for a moment and looks around the room.",
                      "assets": [{"id": "person", "subject": "a person", "medium": "engraving"}]}]})
    s, = scenes(plan)
    names = scenery.sheets(ground)
    assert s.place_name == ground and ground in scenery.STANDS
    empty = {"beats": [dict(plan["beats"][0], assets=[])]}
    assert set(names) <= film.wanted(empty, ".").keys()
    assert [n for n in names if ":back:" in n] == [f"place:back:{back}"]
    assert [n for n in names if ":disc:" in n] == ([f"place:disc:{sky}"] if sky in ("day", "night") else [])
    assert bool([n for n in names if ":cloud:" in n]) == bool(sky)
    layers = [n for n in names if ":layer:" in n]
    assert len(layers) == 3
    baked = {n: scenery.bake(n) for n in names}
    for n, sheet in baked.items():
        assert sheet.dtype == np.uint8 and sheet.shape[2] == 4
        alpha = sheet[:, :, 3]
        if ":back:" in n:
            assert (alpha == 255).all()
        else:
            assert alpha.min() == 0 and alpha.max() == 255 and ((alpha > 0) & (alpha < 255)).any()
    t = s.end - .2
    items = s.items(t)
    subject = next(i for i in items if i.tex == "s/person")
    placed = {i.tex for i in items if i.tex.startswith("place:")}
    assert placed == set(names)
    depths = [max(i.z for i in items if i.tex == n) for n in layers]
    assert depths[0] < depths[1] < depths[2] and depths[1] < subject.z < depths[2]
    assert frame.seen(s.view(t), subject) > .85
    red = np.full((96, 134, 4), (208, 38, 49, 255), "u1")
    white = np.full((32, 32, 4), 235, "u1")
    lens = Lens((192, 108), lambda n: baked.get(n, red if n == subject.tex else white))
    view = s.view(t)
    shot = lambda q: np.frombuffer(lens.draw(q, view), "u1").reshape(108, 192, 3).astype(int)
    bare, filmed = shot([i for i in items if i is not subject]), shot(items)
    assert filmed.std() > 15 and (np.abs(filmed - bare).max(axis=2) > 35).mean() > .12


def test_every_recorded_case_is_on_the_map(tmp_path):
    plan = film.tidy(json.loads((HERE / "cholera-1854.json").read_text())); art = tmp_path
    for b in plan["beats"]:
        for a in b["assets"]: (art / f"{b['id']}-{a['id']}.png").touch()
    job = film.wanted(plan, art)["b3/map"][1]; m = stock.Atlas(job["stops"], pad=job["pad"]); at = np.array([m.spot(*p) for p in job["points"]])
    assert ((at > .01) & (at < .99)).all() and sum(p[2] for p in plan["beats"][2]["points"]["places"]) == 489


def test_a_thing_shown_twice_in_one_beat_is_one_picture():
    a = {"subject": "a coin", "medium": "photo", "kind": "cutout"}; plan = film.tidy({"beats": [{"id": "b", "narration": "x", "assets": [{"id": "1", **a}, {"id": "2", **a}]}]}); b = plan["beats"][0]
    assert film.art.twin(plan, b, b["assets"][1])[1] is b["assets"][0]


def test_money_is_neither_made_nor_lost():
    node = lambda i, v: {"id": i, "value": v, "display": f"${v:,}"}; pay = lambda a, b, v: {"from": a, "to": b, "value": v}; beat = lambda i, nodes, edges: {"id": i, "shot": "flow", "mood": "cold", "narration": "Money splits in two and then it all meets again here", "assets": [], "money_flow": {"nodes": nodes, "edges": edges}}
    plan = film.tidy({"beats": [beat("one", [node("a", 1000), node("b", 1000), node("c", 700), node("d", 10)], [pay("a", "b", 1000), pay("b", "c", 700), pay("b", "d", 10)]), beat("two", [node("b", 1000), node("e", 290)], [pay("b", "e", 290)])]})
    assert plan["beats"][1]["flow"]["held"]["b"] == 290 and plan["beats"][1]["flow"]["nodes"][0]["display"] == "$290"
    width = lambda s, t: sum(i.w for i in s.items(t) if i.tex == "note"); s = scenes(plan)[0]
    assert abs(width(s, s.start + 1.2) - width(s, s.end + 6)) < .15


def test_goods_are_not_booked_as_money_and_piles_stay_countable():
    node = lambda i, v, a=None: {"id": i, "value": v, "display": f"${v}", "asset": a}; box = {"id": "box", "subject": "a box", "medium": "photo", "kind": "cutout"}; beat = lambda i, nodes, edge, assets: {"id": i, "shot": "flow", "mood": "cold", "narration": "It moves from one to another and then stops right here", "assets": assets, "money_flow": {"nodes": nodes, "edges": [edge]}}
    plan = film.tidy({"beats": [beat("goods", [node("a", 9), node("b", 9)], {"from": "a", "to": "b", "value": 9, "carrier": "box"}, [box]), beat("cash", [node("a", 1), node("b", 1)], {"from": "a", "to": "b", "value": 900000}, [])]})
    assert "held" not in plan["beats"][0]["flow"] and plan["beats"][1]["flow"]["held"] == {"a": 900000, "b": 0}
    assert sum(i.tex == "note" for i in scenes(plan)[1].items(99)) <= 27


def test_an_even_split_pays_everyone_the_same():
    node = lambda i, v=None: {"id": i, "value": v}; plan = film.tidy({"beats": [{"id": "b", "shot": "flow", "mood": "cold", "narration": "It splits three ways and that is all of it", "assets": [], "money_flow": {"nodes": [node("a")] + [node(i, 100) for i in "xyz"], "edges": [{"from": "a", "to": i, "value": 100} for i in "xyz"]}}]})
    s = scenes(plan)[0]; notes = [i for i in s.items(99) if i.tex == "note"]; total = sum(i.w for i in notes); piles = {}
    for i in notes: piles[round(i.y / 2)] = piles.get(round(i.y / 2), 0) + i.w
    assert abs(total - sum(i.w for i in s.items(s.start + 1.05) if i.tex == "note")) < .05 and len(piles) >= 3


def test_a_one_time_movement_finishes_before_the_page_turns():
    a = {"id": "door", "subject": "a door", "medium": "photo", "kind": "cutout", "role": "hero", "cue": "right at the end", "poses": ["1", "2", "3"], "poses_play": "once"}
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "reveal", "mood": "cold", "narration": "Nothing at all is said about it until right at the end", "assets": [a]}]}))[0]; s.k.poses["b/door"] = 3
    seen = lambda t: [i.tex for i in s.items(t) if i.tex.startswith("b/door")]
    assert seen(s.start + .1) == ["b/door"] and seen(s.end - .1) == ["b/door~3"]


def test_no_scene_opens_on_an_empty_page_or_travels_over_one():
    import frame
    P = [{"when": "2019", "value": 5000, "display": "$5,000"}, {"when": "2020", "value": 11000, "display": "$11,000"}]
    plan = film.tidy({"beats": [{"id": "a", "shot": "trend", "narration": "Daniel opened an account with five thousand dollars.", "trend": {"points": [{**P[0], "cue": "five"}]}}, {"id": "b", "shot": "trend", "narration": "In a year it had grown to eleven thousand.", "trend": {"points": [P[0], {**P[1], "cue": "eleven"}]}},
        {"id": "c", "shot": "route", "narration": "It was bought very cheaply over there in Italy and sold on in Boston.", "route": {"stops": [{"place": "Italy", "lat": 41.9, "lon": 12.5, "cue": "Italy"}, {"place": "Boston", "lat": 42.4, "lon": -71.1, "cue": "Boston"}]}}]})
    for s in scenes(plan): assert not [t for t in frame.bare(s) if t > s.start + 1.2], s.id


def test_the_camera_keeps_a_moving_thing_whole():
    import frame
    a = {"id": "w", "subject": "a wallet", "medium": "photo", "kind": "cutout", "role": "hero", "cue": "paid", "poses": ["1", "2"], "poses_play": "once"}
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "mood": "tense", "narration": "He paid his broker every single month for years until in the end there was nothing at all left to pay him with", "assets": [a]}]}))[0]
    for t in np.arange(s.start + 1.5, s.end, .3): assert all(frame.seen(s.view(t), i) > .9 for i in s.items(t) if i.tex.startswith("b/w"))


def test_one_later_figure_brings_the_chart_before_it():
    beat = lambda n, p: {"id": n, "shot": "trend", "narration": "Up it goes.", "trend": {"points": p}}
    plan = film.tidy({"beats": [beat("a", [dict(q) for q in POINTS[:3]]), beat("b", [{**POINTS[1], "cue": "Up"}])]}); assert [q.get("cue") for q in plan["beats"][1]["trend"]["points"]] == [None, "Up"]


def test_a_thing_with_outcomes_stays_as_it_is_unless_asked(tmp_path):
    import art
    art.from_library({"beats": [{"id": "b", "assets": [{"id": "w", "library": "dpla-leather-strap-wallet"}]}]}, tmp_path); assert [f.name for f in tmp_path.glob("b-w*")] == ["b-w.png"]


def lone(i, stop, value, cue, words, **k): return {"id": i, "shot": "flow", "mood": "calm", "narration": words, "assets": [], "flow": {"nodes": [{"id": stop, "value": value, "unit": "ETH", "cue": cue, **k}], "edges": []}}


def test_a_stop_on_its_own_fills_and_is_found_empty():
    plan = film.tidy({"beats": [lone("a", "v", 12000, "twelve", "One vault held in all some twelve thousand ether.", kind="vault", display="12,000 ETH"), lone("b", "v", 0, "nothing", "When they looked in the vault there was nothing at all left.", kind="vault")]})
    a, b = scenes(plan); coins = lambda s, t: sum(i.tex == "coin:ETH" for i in s.items(t))
    assert coins(a, a.when("twelve") - .1) == 0 and coins(a, a.end) == 30 and coins(b, b.start + 1.1) == 30 and coins(b, b.end) == 0
    assert plan["beats"][1]["flow"]["alone"]["was"] == "12,000 ETH" and len(plan["beats"][1]["assets"][0]["poses"]) == 2


def test_a_tank_drains_and_a_stop_never_seen_full_has_no_amount():
    import money
    plan = film.tidy({"beats": [lone("a", "p", 0, "empty", "By the next morning the pool was empty.", kind="pool")]}); b = plan["beats"][0]
    assert money.levels(b) == [1, .75, .5, .25, 0] and b["flow"]["alone"]["was"] is None and money.vessel("pool", ["ETH"], level=0).shape == money.vessel("pool", ["ETH"]).shape


def test_what_a_lone_stop_holds_carries_into_the_payments_that_follow():
    plan = film.tidy({"beats": [lone("a", "v", 10000, "ten", "It held ten thousand.", display="10,000 ETH"), {"id": "b", "shot": "flow", "narration": "Then most of it went out.", "assets": [], "flow": {"nodes": [{"id": "v"}, {"id": "w"}], "edges": [{"from": "v", "to": "w", "value": 8000, "cue": "went"}]}}]})
    f = plan["beats"][1]["flow"]; assert f["held"]["v"] == 10000 and f["left"]["v"] == "2,000 ETH" and f["units"]["w"] == "ETH"


def test_a_kept_picture_ends_the_way_the_plan_now_says(tmp_path):
    import art
    name = "commons-new-hampshire-vault-door"; e = json.loads((art.LIBRARY / "index.json").read_text())[name]
    def lay(how): art.from_library({"beats": [{"id": "b", "assets": [{"id": "v", "library": name, **({"poses": e["outcomes"][how]} if how else {})}]}]}, tmp_path); return [f.read_bytes() for f in sorted(tmp_path.glob("b-v~*.png"))]
    full, empty = lay("full"), lay("empty"); assert len(full) == len(empty) == 2 and full[0] == empty[0] and full[1] != empty[1] and lay(None) == []


def test_a_map_pins_its_first_place_at_once_but_leaves_on_its_word():
    plan = film.tidy({"beats": [{"id": "c", "shot": "route", "narration": "It was bought very cheaply over there in sunny Italy and then sold on again at a profit in Boston.", "route": {"stops": [{"place": "Italy", "lat": 41.9, "lon": 12.5, "cue": "Italy"}, {"place": "Boston", "lat": 42.4, "lon": -71.1, "cue": "Boston"}]}}]})
    s = scenes(plan)[0]; there = lambda t: {i.tex for i in s.items(t)}; assert "c/place0" in there(s.start + .8) and "thread" not in there(s.when("Italy") - .05)


def test_one_later_figure_can_be_where_the_chart_breaks():
    beat = lambda n, p, **k: {"id": n, "shot": "trend", "narration": "Down it goes.", "trend": {"points": p, **k}}
    plan = film.tidy({"beats": [beat("a", [dict(q) for q in POINTS[:3]]), beat("b", [{**POINTS[2], "cue": "Down"}], turn=0)]}); assert plan["beats"][1]["trend"]["turn"] == 2


def test_money_goes_into_a_vault_and_comes_out_of_it():
    pay = {"id": "b", "shot": "flow", "narration": "Eight thousand of them were then moved into a contract.", "assets": [], "flow": {"nodes": [{"id": "v", "kind": "vault"}, {"id": "k", "kind": "contract"}], "edges": [{"from": "v", "to": "k", "value": 8000, "unit": "ETH", "cue": "moved"}]}}
    plan = film.tidy({"beats": [lone("a", "v", 12000, "twelve", "One vault held in all some twelve thousand ether.", kind="vault", display="12,000 ETH"), pay, lone("c", "v", 0, "nothing", "When they looked in the vault there was nothing at all left.", kind="vault")]})
    a, b, c = scenes(plan); coins = lambda s, t: [i for i in s.items(t) if i.tex == "coin:ETH"]
    door = next(i for i in a.items(a.end) if i.tex.startswith("a/stop-v")); lie = coins(a, a.end); assert len(lie) == 30 and all(door.x < i.x < door.x + door.w / 2 and abs(i.y - door.y) < door.h / 2 for i in lie)
    paper = next(i for i in b.items(b.end + 4) if i.tex.startswith("b/stop-k")); moved = [i for i in coins(b, b.end + 4) if abs(i.x - paper.x) < paper.w / 2]; assert moved and all(i.z < paper.z for i in moved)
    assert plan["beats"][2]["flow"]["alone"] == {"had": 4000, "was": "4,000 ETH", "most": 12000} and len(coins(c, c.start + 1.3)) == 10 and not coins(c, c.end + 1)


def test_a_second_kind_of_money_drains_from_its_own_amount():
    say = "It held a thousand and in the end it had nothing."; plan = film.tidy({"beats": [lone("a", "v", 1000, "thousand", say, display="1,000 ETH"), {**lone("b", "v", 9000, "thousand", say, display="9,000 USDC")}, lone("c", "v", 0, "nothing", say)]})
    assert plan["beats"][1]["flow"]["alone"]["had"] == 1000
    two = [lone("a", "v", 1000, "thousand", say, display="1,000 ETH"), lone("b", "v", 9000, "thousand", say, display="9,000 USDC"), lone("c", "v", 0, "nothing", say)]
    for q in two[1:]: q["flow"]["nodes"][0]["unit"] = "USDC"
    was = [b["flow"]["alone"]["was"] for b in film.tidy({"beats": two})["beats"]]; assert was == [None, None, "9,000 USDC"]


def test_a_nearly_empty_tank_still_shows_its_coins():
    import money
    full, low, none = (money.vessel("pool", ["ETH"], level=v).astype("f4") for v in (1, .05, 0)); assert np.abs(low - none).mean() > .5 and np.abs(full - none).mean() > np.abs(low - none).mean()


def test_a_library_picture_that_opens_or_fills_does_so_once():
    a = lambda n: film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "He signed up.", "assets": [{"id": "x", "library": n, "subject": n, "medium": "engraving"}]}]})["beats"][0]["assets"][0]
    assert a("hand-opening-ledger")["poses_play"] == "once" and "poses_play" not in a("hands-signing-paper")
    form = json.loads((film.art.LIBRARY / "index.json").read_text())["hands-filling-form"]; beat = lambda i, **q: {"id": i, "shot": "collage", "narration": "He signed up.", "assets": [{"id": "x", "poses": form["moves"], **q}]}
    plan = film.tidy({"beats": [beat("a", subject=form["subject"], medium=form["medium"]), beat("b", same_as="a/x")]}); assert [b["assets"][0].get("poses_play") for b in plan["beats"]] == ["once", "once"]
    plan = film.tidy({"beats": [beat("a", subject=form["subject"], medium=form["medium"]), beat("b", same_as="a/x", doing="holds it up", poses=["the hand rises"]), beat("c", same_as="b/x", poses=["the hand rises"])]}); assert [b["assets"][0].get("poses_play") for b in plan["beats"]] == ["once", None, None]
    q = beat("a", subject=form["subject"], medium=form["medium"]); q["assets"][0]["id"] = "form.v1"; assert film.tidy({"beats": [q]})["beats"][0]["assets"][0]["poses_play"] == "once"


def test_what_a_stop_already_holds_is_there_as_soon_as_it_can_be_seen():
    pay = {"id": "b", "shot": "flow", "narration": "After a long while eight thousand of them were moved into a contract.", "assets": [], "flow": {"nodes": [{"id": "v", "kind": "vault"}, {"id": "k", "kind": "contract"}], "edges": [{"from": "v", "to": "k", "value": 8000, "unit": "ETH", "cue": "moved"}]}}
    for s in scenes(film.tidy({"beats": [lone("a", "v", 12000, "twelve", "One vault held in all some twelve thousand ether.", kind="vault"), pay, lone("c", "v", 0, "nothing", "When they looked in the vault there was nothing at all left.", kind="vault")]}))[1:]:
        s.k.poses[f"{s.id}/stop-v"] = 2; lie = lambda t: sum(i.tex == "coin:ETH" for i in s.items(t)); wide = lambda t: any(i.tex.endswith("stop-v~2") for i in s.items(t)); opened = next(t for t in np.arange(s.start, s.end, .02) if wide(t))
        assert not lie(opened - .03) and lie(opened + .001) == lie(opened + .3) > 0, s.id


def test_a_tank_in_a_payment_fills_and_runs_dry():
    pay = {"id": "b", "shot": "flow", "narration": "Six thousand went into the pool, and much later that night all of it went out to one wallet.", "assets": [], "flow": {"nodes": [{"id": "v"}, {"id": "p", "kind": "pool"}, {"id": "w"}], "edges": [{"from": "v", "to": "p", "value": 6000, "unit": "ETH", "cue": "went into"}, {"from": "p", "to": "w", "value": 6000, "unit": "ETH", "cue": "all of it"}]}}
    s = scenes(film.tidy({"beats": [pay]}))[0]; tank = next(q for q in s.things if q.tex == "b/stop-p"); assert [tank.steps(t) for t in (s.start, s.when("all of it"), s.end + 4)] == [4, 0, 4]


def test_a_tank_follows_its_balance_and_is_still_without_one():
    edge = lambda a, b, cue: {"from": a, "to": b, "value": 6000, "unit": "ETH", "cue": cue}; nodes = [{"id": "p", "kind": "pool"}, {"id": "w"}]
    say = "All of it went out of the pool in one single night, and for a long while the pool stayed empty until the money came back to it one day."
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "flow", "narration": say, "assets": [], "flow": {"nodes": nodes, "edges": [edge("p", "w", "went out"), edge("w", "p", "came back")]}}]}))[0]; tank = next(q for q in s.things if q.tex == "b/stop-p")
    assert [tank.steps(t) for t in (s.start, s.when("came back") - .1, s.end + 5)] == [0, 4, 0]
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "flow", "narration": say, "assets": [], "flow": {"nodes": [{"id": "p", "kind": "pool"}, {"id": "w"}], "edges": [{"from": "p", "to": "w", "cue": "went out"}]}}]}))[0]
    assert {q.steps(t) for q in s.things if q.tex == "b/stop-p" for t in np.arange(s.start, s.end, .3)} == {0}


def test_a_small_change_after_a_large_one_still_moves_coins():
    say = "First it held a million, then one, and then three."; plan = film.tidy({"beats": [lone("a", "v", 1e6, "million", say), lone("b", "v", 1, "one", say), lone("c", "v", 3, "three", say)]}); s = scenes(plan)[2]; coins = lambda t: sum(i.tex == "coin:ETH" for i in s.items(t))
    assert coins(s.end + 2) > coins(s.start + .5) > 0


def test_close_shots_keep_the_amounts_whole():
    say = "After a long wait six thousand ether were sent into one small contract, and there the money stayed for days."
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "flow", "narration": say, "assets": [], "flow": {"nodes": [{"id": "v", "label": "Vault", "kind": "vault", "value": 9000, "display": "9,000 ETH"}, {"id": "k", "label": "Contract", "kind": "contract", "value": 6000, "display": "6,000 ETH"}], "edges": [{"from": "v", "to": "k", "value": 6000, "unit": "ETH", "cue": "sent into"}]}}]}))[0]
    names = {q.tex for q in s.labels}; assert names
    for t in np.arange(s.start + .5, s.end, .2): assert not any(frame.cut(s.view(t), i) for i in s.items(t) if i.tex in names), t


def test_the_camera_leaves_a_vault_once_its_door_is_open():
    pay = lambda i, a, b, kind, say, cue: {"id": i, "shot": "flow", "narration": say, "assets": [], "flow": {"nodes": [a, {"id": b, "kind": kind}], "edges": [{"from": a["id"], "to": b, "value": 6000, "unit": "ETH", "cue": cue}]}}
    plan = film.tidy({"beats": [pay("a", {"id": "v", "kind": "vault"}, "k", "contract", "Six thousand ether were sent into a contract that day.", "sent into"), pay("b", {"id": "k", "kind": "contract"}, "w", "wallet", "Then all six thousand of them left the contract for one wallet.", "left"), pay("c", {"id": "w", "kind": "wallet"}, "m", "mixer", "The wallet paid every one of them into a mixer that night.", "paid")]})
    for s in scenes(plan)[1:]:
        assert s.hold is None or max(s.hold(t)[0] for t in np.arange(s.start + 1, s.end, .2)) < .5, s.id


def test_the_last_position_waits_for_its_words():
    a = {"id": "purse", "subject": "a purse", "medium": "photo", "kind": "cutout", "role": "hero", "cue": "paid", "poses": ["1", "2", "3"], "poses_play": "once", "poses_cue": "nothing"}
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "mood": "cold", "narration": "He paid them every month for as long as he could until there was nothing left at all", "assets": [a]}]}))[0]; s.k.poses["b/purse"] = 3
    seen = lambda t: [i.tex for i in s.items(t) if i.tex.startswith("b/purse")]; said = s.when("nothing", -9)
    assert said > s.start and seen(said - .1) == ["b/purse~2"] and seen(said + .1) == ["b/purse~3"]


def test_a_position_of_another_shape_is_fitted_whole():
    tall = np.ones((900, 300, 4), "f4"); got = stock.within(tall, 600, 400)
    assert got.shape == (400, 600, 4) and got[0, 300, 3] == got[-1, 300, 3] == 1 and got[200, 10, 3] == 0


def test_only_see_through_things_lose_their_green(tmp_path):
    img = np.zeros((600, 800, 3), "u1"); img[:] = (0, 230, 0); img[150:450, 250:550] = (90, 90, 90); img[220:380, 320:480] = (60, 105, 60); f = tmp_path / "x.png"; stock.cv2.imwrite(str(f), img)
    solid, glass = stock.lift(f)[300, 400], stock.lift(f, clear=True)[300, 400]
    assert solid[3] == 1 and solid[1] > solid[0] + .1 and glass[3] < .95 and glass[1] < glass[0] + .05
    assert film.art.clear({"subject": "Glass water jug"}) and not film.art.clear({"subject": "one black smartphone with a green call button"})


def story():
    n = lambda i, v: {"id": i, "label": i.upper(), "value": v, "display": f"${v:,}"}; e = lambda a, b, v, cue: {"from": a, "to": b, "value": v, "cue": cue}; words = "First the money leaves here and then it all lands over there while everybody watches it go by"
    return film.tidy({"beats": [
        {"id": "a", "shot": "hero", "narration": words, "assets": [{"id": "box", "subject": "a closed box", "role": "hero"}]},
        {"id": "b", "shot": "flow", "narration": words, "assets": [], "flow": {"nodes": [n("x", 900), n("y", 900)], "edges": [e("x", "y", 900, "the money leaves")]}},
        {"id": "c", "shot": "closer", "narration": words, "closer": {"node": "y", "cue": "lands over", "crowd": True}},
        {"id": "d", "shot": "flow", "narration": words, "assets": [], "flow": {"nodes": [n("y", 900), n("z", 400)], "edges": [e("y", "z", 400, "the money leaves")]}},
        {"id": "e", "shot": "hero", "narration": words, "assets": [{"id": "box", "same_as": "a/box", "change": "it is open", "change_cue": "lands over", "role": "hero"}]},
        {"id": "f", "shot": "overview", "narration": words}]})


def test_a_story_stays_on_its_table():
    a, b, c, d, e, f = scenes(story()); spot = lambda s, t, n: next((i.x, i.y, i.tex.split(":")[-1]) for i in s.items(t) if i.tex == n)
    assert c.joined and d.joined and not e.joined and np.allclose(b.framing(b.end), c.framing(c.start)) and np.allclose(c.framing(c.end), d.framing(d.start))
    for s in (c, d, f): assert spot(s, s.end - .1, "b/board/tag1") == spot(b, b.end - .1, "b/board/tag1")
    box = lambda s, n: next(i for i in s.items(s.end) if i.tex.startswith(n)); was, now = box(a, "a/box"), box(e, "e/box")
    assert abs(was.x - now.x) < .1 and abs(was.h - now.h) < .1 and now.tex == "e/box~after"
    assert film.needs(story()) == {"a": [], "b": ["a"], "c": ["a", "b"], "d": ["a", "b", "c"], "e": ["a", "b", "c", "d"], "f": ["a", "b", "c", "d", "e"]}


def test_an_overview_without_money_shows_the_cast():
    p = story(); s = scenes(film.tidy({"beats": [{**b, "flow": None} for b in p["beats"] if b["id"] in "aef"]}))[-1]
    assert any(i.tex == "e/box~after" for i in s.items(s.end))


def test_an_account_without_a_name_can_be_filmed():
    p = film.tidy({"beats": [{"id": "b", "shot": "flow", "narration": "money moves on from here to there today", "assets": [], "flow": {"nodes": [{"id": "x"}, {"id": "y", "value": 5, "display": "$5"}], "edges": [{"from": "x", "to": "y", "value": 5}]}}]})
    s = scenes(p)[0]; used = {i.tex for i in s.items(s.end + 3)}; assert "b/tag0" not in used and "b/tag1" in used and p["beats"][0]["flow"]["nodes"][1]["shown"]


def money(*beats, **top):
    """Beats of money moving: each is (id, {account: total}, [(from, to, how much)])."""
    words = "First the money leaves here and then it all lands over there while everybody watches it go by"
    return {**top, "beats": [b if isinstance(b, dict) else {"id": b[0], "shot": "flow", "narration": words, "assets": [], "flow": {"nodes": [{"id": i, "label": i, "value": v, "display": f"${v}"} for i, v in b[1].items()], "edges": [{"from": a, "to": c, "value": v, "cue": "the money leaves"} for a, c, v in b[2]]}} for b in beats]}


def test_an_account_that_joins_later_brings_its_own_money():
    a, b = scenes(film.tidy(money(("a", {"x": 900, "y": 900}, [("x", "y", 900)]), ("b", {"y": 900, "w": 300, "z": 1200}, [("y", "z", 900), ("w", "z", 300)]))))
    notes = lambda s: sum(i.w for i in s.items(s.end) if i.tex == "note")
    assert a.joined is False and b.joined and abs(notes(b) / notes(a) - 4 / 3) < .06


def test_a_later_payment_is_never_smaller_than_the_plan_says():
    p = film.tidy(money(("a", {"x": 100, "y": 100}, [("x", "y", 100)]), ("b", {"y": 500, "z": 500}, [("y", "z", 500)]))); board = p["beats"][1]["flow"]["board"]
    assert board["held"]["y"] == 400 and board["full"]["y"] == 500 and board["full"]["z"] == 500


def test_an_overview_shows_the_cast_when_the_board_is_not_there():
    box = story()["beats"][0]; look = {"id": "o", "shot": "overview", "narration": box["narration"]}; first = ("a", {"x": 900, "y": 900}, [("x", "y", 900)]); second = ("b", {"y": 900, "z": 900}, [("y", "z", 900)])
    early = film.tidy(money(dict(box, id="k"), dict(look), first)); scenes(early); assert early["beats"][1]["cast"] and not (early["beats"][1].get("flow") or {}).get("board")
    p = film.tidy(money(dict(box, id="k"), first, second, dict(look), board="separate")); scenes(p); assert not any((b.get("flow") or {}).get("board") for b in p["beats"]) and p["beats"][3]["cast"]


def test_an_overview_of_nothing_but_papers_shows_the_papers():
    words = "First the paper is read here and then we look at it all again"; beat = {"id": "a", "shot": "document", "narration": words, "assets": [{"id": "memo", "kind": "document", "role": "hero", "document": {"title": "Memo", "lines": ["one", "two"]}}]}
    s = scenes(film.tidy({"beats": [beat, {"id": "o", "shot": "overview", "narration": words}]}))[-1]; assert any(i.tex == "a/memo" for i in s.items(s.end))


def test_an_account_seen_doing_something_new_is_shown_doing_it():
    p = money(("a", {"x": 900, "y": 900}, [("x", "y", 900)]), ("b", {"y": 900, "z": 900}, [("y", "z", 900)]), ("c", {"z": 900, "w": 900}, [("z", "w", 900)]), {"id": "o", "shot": "overview", "narration": "Then all of it is seen again from further away"})
    p["beats"][0]["assets"] = [{"id": "man", "subject": "a man in a coat"}]; p["beats"][0]["flow"]["nodes"][1]["asset"] = "man"
    p["beats"][1]["assets"] = [{"id": "man", "same_as": "a/man", "doing": "counts notes", "cue": "over there"}]; p["beats"][1]["flow"]["nodes"][0]["asset"] = "man"
    a, b, c, o = scenes(film.tidy(p)); seen = lambda s, t: {i.tex for i in s.items(t) if "/man" in i.tex}
    assert seen(a, a.end) == {"a/man"} == seen(b, b.start + .1) and seen(b, b.end) == {"b/man"} == seen(c, c.start + .1) == seen(o, o.end)


def test_the_pump_loses_its_handle_beside_the_map():
    s = scenes(film.tidy(json.loads((HERE / "cholera-1854.json").read_text())))[3]; seen = {i.tex for i in s.items(s.end)}
    assert s.place == "b3" and "b3/map" in seen and "bead" in seen


def test_an_accounts_first_picture_waits_for_its_cue():
    p = money(("a", {"x": 900, "y": 900}, [("x", "y", 900)]), ("b", {"y": 900, "z": 900}, [("y", "z", 900)]))
    p["beats"][1]["assets"] = [{"id": "man", "subject": "a man in a coat", "cue": "over there"}]; p["beats"][1]["flow"]["nodes"][0]["asset"] = "man"
    b = scenes(film.tidy(p))[1]; seen = lambda t: any(i.tex == "b/man" for i in b.items(t)); assert not seen(b.cue["over there"] - .2) and seen(b.end)


@pytest.fixture
def no_buying(monkeypatch, tmp_path):
    import art
    monkeypatch.setenv("NEON_AI_GATEWAY_TOKEN", "x"); monkeypatch.setenv("NEON_AI_GATEWAY_BASE_URL", "http://127.0.0.1:9"); monkeypatch.setattr(art, "LIBRARY", tmp_path / "library"); monkeypatch.setattr(art, "promised", [0.0])
    monkeypatch.setattr(art.urllib.request, "urlopen", lambda *a, **k: pytest.fail("a picture was bought")); return art


def test_a_film_never_buys_past_its_limit(no_buying, tmp_path):
    with pytest.raises(SystemExit) as e: no_buying.draw(film.tidy(json.loads((HERE / "stolen-phones.json").read_text())), tmp_path / "art")
    assert "b2/detective" in str(e.value) and "pictures are missing" in str(e.value)


def test_a_later_film_uses_the_pictures_of_an_earlier_one(no_buying, tmp_path):
    one = {"beats": [{"id": "a", "shot": "hero", "narration": "He waits", "assets": [{"id": "man", "subject": "A man in a coat", "poses": ["he nods"]}]}]}; first = tmp_path / "one"; first.mkdir()
    for n in ("a-man.png", "a-man~1.png"): stock.cv2.imwrite(str(first / n), np.full((40, 40, 3), (0, 255, 0), "u1"))
    assert no_buying.bank(one, first) == 1 and no_buying.bank(one, first) == 0; name = next(iter(json.loads((no_buying.LIBRARY / "index.json").read_text())))
    two = {"beats": [{"id": "x", "shot": "hero", "narration": "He waits", "assets": [{"id": "m", "subject": "a man in a coat"}, {"id": "n", "subject": "someone else", "library": name}, {"id": "k", "same_as": "m"}]}]}
    no_buying.draw(two, tmp_path / "two"); assert (tmp_path / "two/x-m.png").exists() and (tmp_path / "two/x-n.png").exists() and (tmp_path / "two/x-m~1.png").exists()


def test_a_green_button_stays_green_and_a_hole_stays_a_hole(tmp_path):
    c = np.full((400, 400, 3), (0, 255, 0), "u1"); c[80:320, 120:280] = (150, 60, 20); c[120:150, 150:180] = (70, 185, 87); c[220:260, 180:220] = (0, 255, 0); stock.cv2.imwrite(str(tmp_path / "p.png"), c)
    q = stock.lift(tmp_path / "p.png"); assert q[135, 165, 3] > .9 and q[135, 165, 1] > q[135, 165, 0] + .3 and q[240, 200, 3] < .05


def test_a_person_moves_without_a_new_picture_and_a_thing_does_not():
    import move
    lib = ENGINE / "library"; q = stock.lift(lib / "crypto-trader.jpg", 700); made = move.stirred(q)
    assert len(made) == 2 and all(m.shape == q.shape and .002 < (np.abs(m - q).max(2) > .15).mean() < .3 for m in made)
    assert np.allclose(made[1][-20:, :60], q[-20:, :60], atol=.05) and move.stirred(stock.lift(lib / "drawn-coin-tank.jpg", 700)) == []


def shelf(art, **entry):
    art.LIBRARY.mkdir(exist_ok=True); index = art.LIBRARY / "index.json"; have = json.loads(index.read_text()) if index.exists() else {}; n = f"p{len(have)}"; entry = {"subject": "A man in a coat", "medium": "engraving", "moves": ["he nods"], "files": [f"{n}.png", f"{n}~1.png"], **entry}
    for f in entry["files"]: stock.cv2.imwrite(str(art.LIBRARY / f), np.full((40, 40, 3), (0, 255, 0), "u1"))
    index.write_text(json.dumps({**have, n: entry})); return n


def test_the_library_never_replaces_a_pose_that_was_supplied(no_buying, tmp_path):
    shelf(no_buying); mine = tmp_path / "a-man~1.png"; mine.write_bytes(b"mine")
    no_buying.from_library({"beats": [{"id": "a", "assets": [{"id": "man", "subject": "a man in a coat"}]}]}, tmp_path); assert (tmp_path / "a-man.png").exists() and mine.read_bytes() == b"mine"


def test_one_picture_kept_under_two_descriptions_stays_two_entries(no_buying, tmp_path):
    for f in ("a-x.png", "a-y.png"): stock.cv2.imwrite(str(tmp_path / f), np.full((40, 40, 3), (0, 255, 0), "u1"))
    assert no_buying.bank({"beats": [{"id": "a", "assets": [{"id": "x", "subject": "a clerk"}, {"id": "y", "subject": "a banker"}]}]}, tmp_path) == 2


def test_the_library_does_not_answer_one_movement_with_another(no_buying, tmp_path):
    shelf(no_buying); plan = lambda i, *poses: {"beats": [{"id": i, "assets": [{"id": "man", "subject": "a man in a coat", "poses": list(poses)}]}]}
    no_buying.from_library(plan("a", "he waves"), tmp_path); no_buying.from_library(plan("b", "He nods."), tmp_path)
    assert (tmp_path / "a-man.png").exists() and not (tmp_path / "a-man~1.png").exists() and (tmp_path / "b-man~1.png").exists()


def test_movement_the_budget_refuses_is_reported(no_buying, tmp_path, capsys):
    shelf(no_buying); no_buying.draw({"beats": [{"id": "a", "shot": "hero", "narration": "He waves", "assets": [{"id": "man", "subject": "a man in a coat", "poses": ["he waves"]}]}]}, tmp_path / "art")
    assert "a/man" in capsys.readouterr().err


def test_a_print_is_never_filled_with_a_cut_out(no_buying, tmp_path):
    n = shelf(no_buying); one = lambda **a: {"beats": [{"id": "a", "assets": [{"id": "man", "subject": "a man in a coat", "kind": "print", **a}]}]}
    no_buying.from_library(one(), tmp_path); assert not list(tmp_path.glob("a-man*"))
    with pytest.raises(SystemExit): no_buying.from_library(one(library=n), tmp_path)


def test_library_poses_never_join_a_supplied_picture_of_someone_seen_before(no_buying, tmp_path):
    n = shelf(no_buying); stock.cv2.imwrite(str(tmp_path / "b-man.png"), np.zeros((40, 40, 3), "u1"))
    no_buying.from_library({"beats": [{"id": "a", "assets": [{"id": "man", "subject": "a man in a coat"}]}, {"id": "b", "assets": [{"id": "man", "same_as": "a/man", "library": n}]}]}, tmp_path)
    assert (tmp_path / "a-man~1.png").exists() and not (tmp_path / "b-man~1.png").exists()


def test_a_movement_the_library_has_is_kept_when_another_is_new(no_buying, tmp_path):
    shelf(no_buying); no_buying.from_library({"beats": [{"id": "a", "assets": [{"id": "man", "subject": "a man in a coat", "poses": ["he nods", "he waves"]}]}]}, tmp_path)
    assert (tmp_path / "a-man~1.png").exists() and not (tmp_path / "a-man~2.png").exists()


def test_a_banked_movement_keeps_its_own_words_when_an_earlier_one_is_missing(no_buying, tmp_path):
    for k in ("", "~2"): stock.cv2.imwrite(str(tmp_path / f"a-man{k}.png"), np.zeros((40, 40, 3), "u1"))
    no_buying.bank({"beats": [{"id": "a", "assets": [{"id": "man", "subject": "a man in a coat", "poses": ["he waves", "he nods"]}]}]}, tmp_path)
    (entry,) = json.loads((no_buying.LIBRARY / "index.json").read_text()).values(); assert entry["moves"] == ["he nods"] and len(entry["files"]) == 2


def test_a_real_person_is_laid_down_whole_when_the_cut_loses_part_of_them(monkeypatch):
    import real
    from PIL import Image
    import clippings
    photo = Image.fromarray(np.full((400, 300, 3), 120, "u1")); kept = {"ok": True, "license": "Public domain"}; mask = np.zeros((400, 300), "u1"); mask[40:360, 80:180] = 255
    monkeypatch.setattr(clippings, "portrait", lambda name: (photo, kept))
    def cut(img, pad): out = img.convert("RGBA"); out.putalpha(Image.fromarray(mask)); return out
    monkeypatch.setattr(clippings, "cutout", cut); img, meta = real.person("A Person"); assert not meta.get("whole") and tuple(img[2, 2]) == (0, 255, 0)
    mask[200:260, 220:280] = 255; img, meta = real.person("A Person"); assert meta["whole"] and img is photo


def test_no_real_picture_is_used_without_a_cleared_licence(monkeypatch, tmp_path):
    import real
    monkeypatch.setattr(real, "named", lambda title: (None, {"reason": "licence-not-commercially-safe"}))
    with pytest.raises(SystemExit, match="licence"): real.fetch({"beats": [{"id": "a", "assets": [{"id": "x", "archive": "File:X.jpg"}]}]}, tmp_path)


def test_real_pictures_follow_the_plan_and_keep_their_credits(monkeypatch, tmp_path):
    import art, real
    from PIL import Image
    import clippings
    asked = []; photo = Image.fromarray(np.full((40, 30, 3), 120, "u1")); kept = {"license": "Public domain"}
    def named(title): asked.append(title); return (None, {"reason": "gone"}) if title == "File:Gone.jpg" else (photo, {"file_title": title, "license": "Public domain"})
    monkeypatch.setattr(real, "named", named); monkeypatch.setattr(clippings, "portrait", lambda name: (photo, kept)); monkeypatch.setattr(clippings, "cutout", lambda img, pad: None)
    x = {"id": "x", "archive": "File:A.jpg"}; plan = {"beats": [{"id": "a", "assets": [x, {"id": "y", "archive": "File:Gone.jpg"}]}]}
    with pytest.raises(SystemExit): real.fetch(plan, tmp_path)
    assert json.loads((tmp_path / "credits.json").read_text())["a-x"]["file_title"] == "File:A.jpg"
    plan["beats"][0]["assets"].pop(); real.fetch(plan, tmp_path); assert asked.count("File:A.jpg") == 1
    x["archive"] = "File:B.jpg"; assert real.fetch(plan, tmp_path)["a-x"]["file_title"] == "File:B.jpg"
    who = {"id": "p", "person": "A Person"}; again = {"id": "q", "same_as": "p"}; plan["beats"][0]["assets"] += [who, again]; real.fetch(plan, tmp_path)
    assert (tmp_path / "a-p.print.png").exists() and art.living(plan, plan["beats"][0], again) and not art.living(plan, plan["beats"][0], x)


def test_archive_words_keep_short_numbers_and_other_scripts():
    import real
    assert real.WORDS("Cafe\u0301") == real.WORDS("Caf\u00e9") and not real.WORDS("Apollo 8 Луна") <= real.WORDS("File:Apollo 11.jpg") and real.WORDS("Apollo 8") <= real.WORDS("File:Apollo 8 crew.jpg")


def acting(verb, ground=None, **more):
    a = [{"id": "one", "subject": "a box", "medium": "photo", "cue": "First"}, {"id": "two", "subject": "a man", "medium": "engraving", "cue": "second"}]
    return film.tidy({"beats": [{"id": "s", "shot": "collage", "ground": ground, "narration": "First a box and the second thing beside it, and then something happens here.", "assets": a, "act": {"verb": verb, "from": "one", "to": "two", "cue": "happens"}, **more}]})


@pytest.mark.parametrize("verb", acts.LASTS)
@pytest.mark.parametrize("ground", [None, "night", "sea", "ledger"])
def test_every_act_moves_something_and_can_be_filmed(verb, ground):
    s, = scenes(acting(verb, ground)); look = lambda t: sorted((i.tex, round(i.x, 3), round(i.y, 3), round(i.w, 3), round(i.rz, 3), round(i.ry, 3), i.wipe, str(i.curl)) for i in s.items(t) if "place:" not in i.tex or "cover" in i.tex)
    began, ended = s.acted[0]; assert ended <= s.end
    for t in np.arange(s.start, s.end, .1): assert all(np.isfinite([i.x, i.y, i.z, i.w, i.h, i.rz]).all() for i in s.items(t)) and np.isfinite(s.view(t).eye).all()
    assert len({str(look(t)) for t in np.linspace(began, ended, 6)}) > 3


def test_what_the_renderer_does_not_know_is_left_out_and_said(capsys):
    p = acting("juggle", "moon", transition="explode", colors=["pink"]); s, = scenes(p); said = capsys.readouterr().err
    assert all(w in said for w in ("juggle", "moon", "explode", "pink")) and not s.acted and not s.place_name


def test_a_carried_thing_is_the_one_from_the_scene_before():
    one = {"id": "a", "shot": "hero", "narration": "Here is the first box of all.", "assets": [{"id": "box", "subject": "a box", "medium": "photo", "cue": "first"}]}
    two = {"id": "b", "shot": "collage", "transition": "carry", "narration": "Now the same box is over here.", "assets": [{"id": "again", "same_as": "a/box", "cue": "over"}, {"id": "new", "subject": "a man", "medium": "engraving", "cue": "Now"}]}
    a, b = scenes(film.tidy({"beats": [one, two]})); mine, old = b.carried
    assert (mine.tex, old.tex) == ("b/again", "a/box") and mine.item(b.start, b.k) and not any(i.tex == "a/box" for i in a.items(a.end, old))


def test_tape_stays_on_the_paper_it_holds():
    p = acting("pass"); p["beats"][0]["assets"][0]["kind"] = "print"; s, = scenes(p); end = s.end - .05; paper = next(i for i in s.items(end) if i.tex == "s/one"); tape = [i for i in s.items(end) if i.tex == "tape"]
    assert len(tape) == 2 and all(abs(i.x - paper.x) < paper.w and abs(i.y - paper.y) < paper.h for i in tape)


def test_handing_over_money_moves_the_money_and_not_the_giver():
    p = acting("pass"); p["beats"][0]["act"]["what"] = "money"; s, = scenes(p); at = lambda t: next(i.x for i in s.items(t) if i.tex == "s/one"); began, ended = s.acted[0]
    assert abs(at(began) - at(ended)) < .05 and any(i.tex == "note" for i in s.items((began + ended) / 2))


def test_a_carried_thing_stays_in_focus():
    one = {"id": "a", "shot": "hero", "narration": "Here is the first box of all.", "assets": [{"id": "box", "subject": "a box", "medium": "photo", "cue": "first"}]}
    two = {"id": "b", "shot": "hero", "transition": "carry", "narration": "Now the same box is over here.", "assets": [{"id": "again", "same_as": "a/box", "cue": "Now"}]}
    made = scenes(film.tidy({"beats": [one, two]})); stage = film.Stage.__new__(film.Stage); stage.scenes, stage.kit, stage.taken, seen = made, made[0].k, {}, []
    stage.leaving = lambda *a: []; stage.lens = type("L", (), {"draw": lambda self, items, v, **k: seen.append(v.aperture)})()
    stage.frame(made[1].start + .3, 0); stage.frame(made[1].start + .9, 0); stage.frame(made[1].end - .1, 0); assert seen[:2] == [0, 0] and seen[2] > 0


def test_a_sentence_on_a_record_is_typed_large_enough_to_read():
    line = "The king was away with his army in Poland, sending letters that told them to hurry."; rows = stock.wrapped([line], "them to hurry")
    assert " ".join(rows) == line and max(map(len, rows)) <= 26 and any("them to hurry" in q for q in rows)
    _, spot = stock.record("", [line], "them to hurry"); assert spot[3] > .05


def test_a_headline_is_in_the_picture_while_it_is_said():
    a = [{"id": "one", "subject": "a ship", "medium": "photo", "cue": "First"}]
    s, = scenes(film.tidy({"beats": [{"id": "s", "shot": "hero", "ground": "sea", "narration": "First the ship goes under the water and then she lies about 1,300 metres out.", "headline": {"text": "ABOUT 1,300 METRES", "cue": "1,300", "style": "torn"}, "assets": a, "act": {"verb": "sink", "from": "one", "cue": "goes under"}}]}))
    q = next(q for q in s.things if q.tex == "s/head"); x, y, d, *_ = s.framing(q.at + .6); assert y + d * .296 > q.y + q.h / 2


def test_a_thing_handed_on_twice_reaches_the_first_one_too():
    a = [{"id": i, "subject": f"thing {i}", "medium": "photo", "cue": c} for i, c in (("one", "First"), ("two", "second"), ("three", "third"), ("note", "note"))]; h = lambda x, y, c: {"verb": "pass", "from": x, "to": y, "what": "note", "cue": c}
    b = {"id": "s", "shot": "collage", "narration": "First and second and third people with a note that is handed over once and then after a while it is given again to somebody else now.", "assets": a}
    def end(*q):
        s, = scenes(film.tidy({"beats": [{**b, "act": list(q)}]})); at = {i.tex: np.array((i.x, i.y)) for i in s.items(s.acted[0][1] + .01)}; return at["s/note"] - at["s/two"]
    assert np.allclose(end(h("one", "two", "handed")), end(h("one", "two", "handed"), h("two", "three", "given")), atol=.05)


def test_a_carried_thing_does_not_leave_to_make_an_entrance():
    one = {"id": "a", "shot": "hero", "narration": "Here is the first plane of all.", "assets": [{"id": "jet", "subject": "a plane", "medium": "photo", "cue": "first"}]}
    two = {"id": "b", "shot": "hero", "ground": "sky", "transition": "carry", "narration": "Now the plane that we saw is on its way.", "assets": [{"id": "again", "same_as": "a/jet", "cue": "on its"}], "act": {"verb": "fly", "from": "again", "cue": "on its"}}
    _, b = scenes(film.tidy({"beats": [one, two]})); assert all(abs(next(i.x for i in b.items(t) if i.tex == "b/again")) < 6 for t in np.arange(b.start, b.end, .2))


def test_a_return_to_a_torn_thing_shows_it_changed_and_still_acts():
    one = {"id": "a", "shot": "hero", "narration": "Here is the letter and it is ripped apart.", "assets": [{"id": "l", "subject": "a letter", "medium": "photo", "cue": "Here"}], "act": {"verb": "break", "from": "l", "cue": "ripped"}}
    two = {"id": "b", "shot": "hero", "narration": "Later the letter was mended and then it shook a little more.", "assets": [{"id": "l", "same_as": "a/l", "change": "mended", "change_cue": "mended", "cue": "Later"}], "act": {"verb": "shake", "from": "l", "cue": "shook"}}
    _, b = scenes(film.tidy({"beats": [one, two]})); assert b.acted and not any("torn" in i.tex for t in np.arange(b.start, b.end, .2) for i in b.items(t))


def test_dark_clothes_the_matte_missed_stay_part_of_the_person(monkeypatch):
    import real
    from PIL import Image
    import clippings
    a = np.zeros((600, 400), "u1"); a[60:, 80:320] = 255; a[500:, 180:240] = 0; img = Image.fromarray(np.full((600, 400, 3), 90, "u1")); cut = img.convert("RGBA"); cut.putalpha(Image.fromarray(a))
    monkeypatch.setattr(clippings, "portrait", lambda n: (img, {})); monkeypatch.setattr(clippings, "cutout", lambda i, pad: cut)
    made, meta = real.person("Someone"); q = np.asarray(made); assert not meta.get("whole") and tuple(q[-40, 24 + 210, :3]) != (0, 255, 0) and tuple(q[-40, 30, :3]) == (0, 255, 0)


def test_wrapping_a_record_changes_no_words_and_loses_none():
    line = "He asked for $200,000 (in cash) and the thirty-seventh floor, \u201cwithout delay\u201d, or else he would leave for good and never come back to any of them."
    for key in ("", "seven", "$200,000 (in", line[:47]): assert " ".join(stock.wrapped([line], key)) == line
    assert any(line[:47] in q for q in stock.wrapped([line], line[:47]))
    dotted = "İİİİİİ wrote again and again from the city to say end"; assert " ".join(stock.wrapped([dotted], "end")) == dotted
    many = [f"This is sentence number {i} of a record that runs on for longer than one typed row." for i in range(8)]; _, spot = stock.record("", many, "number 7"); assert spot and spot[1] < 1


def test_a_shaken_thing_still_starts_from_the_givers_hands():
    p = acting("pass"); b = p["beats"][0]; b["assets"].append({"id": "note", "subject": "a note", "medium": "photo", "cue": "beside"}); give = {"verb": "pass", "from": "one", "to": "two", "what": "note", "cue": "happens"}; at = lambda s: next(q.now for q in s.things if q.tex == "s/note"); start = lambda s: next((q.x, q.y) for q in s.things if q.tex == "s/note")
    b["act"] = [give]; one, = scenes(film.tidy(p)); b["act"] = [{"verb": "shake", "from": "note", "cue": "beside"}, give]; two, = scenes(film.tidy(p)); assert np.allclose(start(one), start(two)) and np.allclose(at(one), at(two))


def test_a_thing_returned_to_does_not_come_in_again():
    one = {"id": "a", "shot": "hero", "narration": "Here is the ship as she was then.", "assets": [{"id": "l", "subject": "a ship", "medium": "photo", "cue": "Here"}]}
    two = {"id": "b", "shot": "hero", "narration": "Then the ship was painted a deep red all over.", "assets": [{"id": "l", "same_as": "a/l", "change": "red", "change_cue": "painted", "cue": "painted"}], "act": {"verb": "rise", "from": "l", "cue": "painted"}}
    _, b = scenes(film.tidy({"beats": [one, two]})); assert all(any(i.tex.startswith("b/l") for i in b.items(t)) for t in np.arange(b.start, b.end, .1))


POINTS = [{"when": "2017", "value": 20e9, "display": "$20 billion"}, {"when": "January 2019", "value": 47e9, "display": "$47 billion"}, {"when": "October 2019", "value": 8e9, "display": "$8 billion"}, {"when": "2023", "value": 0, "display": "nothing"}]


def test_a_trend_can_open_on_its_first_point_when_a_later_beat_carries_it_on():
    beat = lambda n, k: {"id": n, "shot": "trend", "narration": "It is worth twenty now.", "trend": {"points": [{**POINTS[j], **({"cue": "twenty"} if j == k - 1 else {})} for j in range(k)]}}
    plan = film.tidy({"beats": [beat("a", 1), beat("b", 2)]}); a, b = (q["trend"] for q in plan["beats"])
    assert a["top"] == b["top"] and len(a["whole"]) == len(b["whole"]) == 2


def test_a_trend_keeps_its_scale_and_its_pins_across_beats_and_breaks_at_the_turn():
    one = {"id": "a", "shot": "trend", "narration": "It is worth twenty and by January it is forty for everyone.", "trend": {"points": [{**POINTS[0], "cue": "twenty"}, {**POINTS[1], "cue": "forty"}]}}
    two = {"id": "b", "shot": "trend", "narration": "Then it is worth eight in October and in the end there is nothing left.", "trend": {"turn": 2, "points": [*POINTS[:2], {**POINTS[2], "cue": "eight"}, {**POINTS[3], "cue": "nothing"}]}}
    a, b = scenes(film.tidy({"beats": [one, two]})); at = lambda s, t, n: next(((i.x, i.y) for i in s.items(t) if i.tex == n), None)
    assert np.allclose(at(a, a.end, "a/worth1"), at(b, b.start + .1, "b/worth1"), atol=.6) and at(b, b.start + .1, "b/worth2") is None and at(b, b.end, "b/worth3")
    whole = lambda t: sum(i.tex == "b/graph" for i in b.items(t)); assert whole(b.start + .2) == 1 and whole(b.end) == 2


@pytest.mark.parametrize("points", [POINTS[:1], [POINTS[0], {**POINTS[1], "value": -4}], [POINTS[0], {"when": "2020"}]])
def test_a_trend_that_cannot_be_drawn_says_so(points):
    with pytest.raises(SystemExit): film.tidy({"beats": [{"id": "a", "shot": "trend", "narration": "Words.", "trend": {"points": points}}]})


def test_two_different_measures_do_not_share_a_scale():
    beat = lambda n, unit, top: {"id": n, "shot": "trend", "narration": "Up it goes.", "trend": {"unit": unit, "points": [{"when": "2019", "value": 0, "display": "0"}, {"when": "2020", "value": top, "display": "x", "cue": "Up"}]}}
    plan = film.tidy({"beats": [beat("a", "$", 9e9), beat("b", "staff", 800)]}); assert [b["trend"]["top"] for b in plan["beats"]] == [9e9, 800]


def swap():
    ends = [{"id": "k", "label": "Contract", "kind": "contract", "value": 8000, "display": "8,000 ETH", "unit": "ETH"}, {"id": "w", "label": "Wallet", "kind": "wallet", "value": 6000, "display": "6,000 ETH"}]
    one = {"id": "a", "shot": "flow", "narration": "Eight thousand sit in the contract until six thousand leave.", "assets": [], "flow": {"nodes": ends, "edges": [{"from": "k", "to": "w", "value": 6000, "unit": "ETH", "cue": "six thousand"}]}}
    two = {"id": "b", "shot": "flow", "narration": "In a pool they are swapped for eighteen million digital dollars.", "assets": [], "flow": {"nodes": [{"id": "w", "label": "Wallet"}, {"id": "p", "label": "Pool", "kind": "pool"}], "edges": [{"from": "w", "to": "p", "value": 6000, "unit": "ETH", "cue": "In a pool"}, {"from": "p", "to": "w", "value": 18e6, "unit": "USDC", "cue": "eighteen"}]}}
    return {"beats": [one, two]}


def test_two_coins_on_one_board_are_never_added_together():
    plan = film.tidy(swap()); a, b = (q["flow"] for q in plan["beats"]); assert a["left"] == {"k": "2,000 ETH"} and b["full"]["w|USDC"] == 18e6 and b["full"]["w"] == 6000 and b["full"]["p"] == 6000
    s = scenes(plan)[1]; coins = lambda t, u: [i for i in s.items(t) if i.tex == f"coin:{u}"]; side = lambda t, u: np.mean([i.x for i in coins(t, u)])
    done = s.end + 4; first = next(t for t in np.arange(s.start, done, .1) if coins(t, "USDC")); assert side(done, "USDC") < side(first, "USDC") and not any(i.tex == "note" for i in s.items(done)) and any(i.tex == "b/said1" for i in s.items(done))   # its page is held until the last coin is in


def test_a_stop_with_a_kind_gets_its_picture_and_one_with_its_own_keeps_it():
    plan = swap(); plan["beats"][0]["assets"] = [{"id": "mine", "subject": "a lock", "medium": "photo"}]; plan["beats"][0]["flow"]["nodes"][0]["asset"] = "mine"; plan["beats"][0]["flow"]["nodes"][1]["kind"] = "castle"
    k, w = film.tidy(plan)["beats"][0]["flow"]["nodes"]; assert k["asset"] == "mine" and not w.get("asset")


def test_every_kind_of_stop_has_a_picture_in_the_library():
    import art, money
    index = json.loads((art.LIBRARY / "index.json").read_text()); assert all((art.LIBRARY / index[k]["files"][0]).exists() for k in money.KINDS.values())


def test_a_new_amount_hides_the_old_one():
    old = stock.account("Vault", "10,000 ETH", 1).shape[1] - 110; new = stock.strip("9 ETH", 1, size=130, over="10,000 ETH").shape
    assert new[1] / new[0] * 1.05 > old / 268 * 1.55


def test_a_pool_holds_the_coins_that_pass_through_it():
    pool = next(a for a in film.tidy(swap())["beats"][1]["assets"] if a["id"] == "stop-p"); assert pool["vessel"] == "pool" and pool["units"] == ["ETH", "USDC"]


def test_an_emptied_amount_stays_crossed_out_and_what_is_left_of_the_other_coin_is_written():
    plan = swap(); plan["beats"].append({"id": "c", "shot": "flow", "narration": "Then nine million go into a mixer and are gone from sight.", "assets": [], "flow": {"nodes": [{"id": "w", "label": "Wallet"}, {"id": "m", "label": "Mixer", "kind": "mixer"}], "edges": [{"from": "w", "to": "m", "value": 9e6, "unit": "USDC", "cue": "nine"}]}})
    plan = film.tidy(plan); assert plan["beats"][2]["flow"]["edges"][0]["rest"][1] == "9,000,000 USDC"
    s = scenes(plan)[2]; seen = lambda t: {i.tex for i in s.items(t)}; assert "strike" in seen(s.start + .05) and "b/said1" in seen(s.start + .05) and {"c/rest0"} <= seen(s.end) and "b/said1" not in seen(s.end)


def test_a_relay_pays_on_the_coin_it_was_given():
    plan = {"beats": [{"id": "a", "shot": "flow", "narration": "Ether goes in and then it goes out.", "assets": [], "flow": {"nodes": [{"id": "v", "unit": "ETH", "value": 9}, {"id": "r"}, {"id": "x"}], "edges": [{"from": "r", "to": "x", "value": 5, "cue": "out"}, {"from": "v", "to": "r", "value": 5, "cue": "in"}]}}]}
    f = film.tidy(plan)["beats"][0]["flow"]; assert f["units"] == {"v": "ETH", "r": "ETH", "x": "ETH"} and f["held"]["r"] == 0


def test_a_balance_in_a_second_coin_is_kept_beside_the_first():
    plan = swap(); w, p = plan["beats"][1]["flow"]["nodes"]; w |= {"unit": "USDT", "value": 500, "display": "500 USDT"}; plan = film.tidy(plan); f = plan["beats"][1]["flow"]; assert f["held"]["w|USDT"] == 500 and f["held"]["w"] == 6000
    s = scenes(plan)[1]; assert any(i.tex == "coin:USDT" for i in s.items(s.end)) and any(i.tex == "b/open0" for i in s.items(s.end))


def test_a_coin_named_only_on_the_payer_is_struck_even_when_goods_move_too():
    plan = {"beats": [{"id": "a", "shot": "flow", "narration": "Coins go one way and a crate the other.", "assets": [{"id": "crate", "subject": "a crate", "medium": "photo"}], "flow": {"nodes": [{"id": "v", "unit": "ETH"}, {"id": "r"}], "edges": [{"from": "v", "to": "r", "value": 5, "cue": "Coins"}, {"from": "r", "to": "v", "carrier": "crate", "cue": "crate"}]}}]}
    s = scenes(film.tidy(plan))[0]; assert any(i.tex == "coin:ETH" for t in np.arange(s.start, s.end, .1) for i in s.items(t))


def changing(*values, first_said=0):
    said = ["one", "two", "three", "four", "five", "six"]
    return {"beats": [{"id": "a", "shot": "figure", "narration": "Here come one two three four five six in a rush.", "assets": [], "figure": {"label": "Worth", "unit": "$", "steps": [{"value": v, "when": str(2000 + i), **({"cue": said[i]} if i >= first_said else {})} for i, v in enumerate(values)]}}]}


def test_a_changing_figure_rises_is_ripped_away_and_shows_only_real_values():
    s = scenes(film.tidy(changing(5, 9, 0, first_said=1)))[0]; big = lambda t: {i.tex for i in s.items(t) if "/leaf" in i.tex and i.h > 3}
    assert big(s.start) == {"a/leaf0"} and big(s.end) == {"a/leaf2"} and any("a/leaf1~torn-l" in big(t) for t in np.arange(s.start, s.end, .1))
    assert {i.tex for i in s.items(s.end) if i.h < 3 and "/leaf" in i.tex} == {"a/leaf0", "a/leaf1"}


@pytest.mark.parametrize("values", [(5,), (5, -1), (5, None), tuple(range(7))])
def test_a_figure_that_cannot_be_drawn_is_refused(values):
    plan = changing(5, 6); plan["beats"][0]["figure"]["steps"] = [{"value": v} for v in values]
    with pytest.raises(SystemExit): film.tidy(plan)


def test_a_second_coin_says_what_it_comes_to_after_every_payment_in_the_order_told():
    plan = swap(); b = plan["beats"][1]; b["narration"] = "In a pool eighteen arrive, then two more, then five leave and three follow."
    edge = lambda a, z, v, cue: {"from": a, "to": z, "value": v, "unit": "USDC", "cue": cue}
    b["flow"]["edges"] = [b["flow"]["edges"][0], edge("w", "p", 3, "three"), edge("p", "w", 18, "eighteen"), edge("p", "w", 2, "two more"), edge("w", "p", 5, "five")]
    plan = film.tidy(plan); e = plan["beats"][1]["flow"]["edges"]; assert [e[2]["said"][1], e[3]["said"][1], e[4]["rest"][1], e[1]["rest"][1]] == ["18 USDC", "20 USDC", "15 USDC", "12 USDC"]
    s = scenes(plan)[1]; seen = {i.tex for i in s.items(s.end + 9)}; assert "b/rest1" in seen and not seen & {"b/rest4", "b/said2", "b/said3"}


def test_a_balance_in_a_second_coin_is_not_there_before_it_is_told():
    plan = swap(); plan["beats"][1]["flow"]["nodes"][0] |= {"unit": "USDT", "value": 500}; one, two = scenes(film.tidy(plan)); has = lambda s, t: {"coin:USDT", "b/open0"} & {i.tex for i in s.items(t)}
    assert not any(has(one, t) for t in np.arange(one.start, one.end, .2)) and has(two, two.end) == {"coin:USDT", "b/open0"}




def test_a_person_is_shown_as_they_were_in_the_year_told_and_alone(monkeypatch):
    import real
    import clippings
    page = lambda title, when, w=900, about="": {"title": title, "imageinfo": [{"width": w, "height": w, "mime": "image/jpeg", "extmetadata": {"DateTimeOriginal": {"value": when}, "ImageDescription": {"value": about}}}]}
    pages = [page("File:Ann Lee 2005.jpg", ""), page("File:Ann Lee on stage.jpg", "2014-09-08"), page("File:Ann Lee and Bo.jpg", "2016-01-01"), page("File:Ann Lee old.jpg", "3 May 2016 (original upload date)"), page("File:Ann Lee tiny.jpg", "2016", 200), page("File:Her book.jpg", "2016"), page("File:Ann Lee at the 2016 awards.jpg", "1999-01-01"), page("File:Event.jpg", "2020", about="<b>Ann</b> Lee speaks")]
    monkeypatch.setattr(clippings, "read_json", lambda url, **k: {"query": {"pages": dict(enumerate(pages[4:], 4))}} if "gcmcontinue" in url else {"query": {"pages": dict(enumerate(pages[:4]))}, "continue": {"gcmcontinue": "x"}})
    assert [t for t, _ in real.dated("Ann Lee", 2016)] == ["File:Ann Lee and Bo.jpg", "File:Ann Lee on stage.jpg", "File:Event.jpg", "File:Ann Lee 2005.jpg", "File:Ann Lee at the 2016 awards.jpg"]
    monkeypatch.setattr(real, "person", lambda name, file=None, whole=False: ("img", {"file": file, **({"whole": True} if whole or file and " and " in file else {})}))
    assert real.in_year("Ann Lee", 2016, whole=True)[1] == {"file": "File:Ann Lee on stage.jpg", "taken": 2014, "whole": True}
    assert real.in_year("Ann Lee", 2016)[1] == {"file": "File:Ann Lee on stage.jpg", "taken": 2014} and real.in_year("Ann Lee", 2004)[1]["taken"] == 2005
    monkeypatch.setattr(clippings, "read_json", lambda *a, **k: 1 / 0); assert real.in_year("Ann Lee", 2016)[1] == {"file": None}


def test_a_stamped_verdict_is_never_half_out_of_the_picture():
    plan = {"beats": [{"id": "a", "shot": "hero", "narration": "She is found guilty of fraud, and then the picture is torn in two.", "assets": [{"id": "p", "role": "hero", "subject": "a woman", "medium": "photo"}], "headline": {"text": "GUILTY", "style": "stamp", "cue": "guilty"}, "act": {"verb": "break", "from": "p", "cue": "torn"}}]}
    s = scenes(film.tidy(plan))[0]; q = next(q for q in s.things if q.tex == "a/head"); w = q.h * s.k.aspect[q.tex] / 2
    for t in np.arange(q.born + .4, s.end, .1): x, y, d = s.framing(t)[:3]; assert x - d * .53 < q.x - w and x + d * .53 > q.x + w


def test_the_same_person_in_another_year_is_another_picture():
    who = lambda i, year: {"id": i, "person": "Ann Lee", "when": year, "subject": "Ann Lee", "medium": "photo"}
    plan = {"beats": [{"id": f"b{k}", "shot": "hero", "narration": "Here she is.", "assets": [who("p", y)]} for k, y in enumerate(("2003", "2014", "2014"))]}
    assert [b["assets"][0].get("same_as") for b in film.tidy(plan)["beats"]] == [None, None, "b1/p"]


def test_a_second_coin_paid_out_before_it_arrives_is_not_counted_twice():
    plan = swap(); b = plan["beats"][1]; b["narration"] = "In a pool five leave, then eighteen arrive."
    b["flow"]["edges"] = [b["flow"]["edges"][0], {"from": "w", "to": "p", "value": 5, "unit": "USDC", "cue": "five"}, {"from": "p", "to": "w", "value": 18, "unit": "USDC", "cue": "eighteen"}]
    f = film.tidy(plan)["beats"][1]["flow"]; assert f["edges"][2]["said"][1] == "13 USDC"


def test_an_overview_shows_a_person_once_as_they_last_looked():
    who = lambda year: {"id": "p" + year, "person": "Ann Lee", "when": year, "subject": "Ann Lee", "medium": "photo"}
    beats = [{"id": f"b{y}", "shot": "hero", "narration": "Here she is.", "assets": [who(y)]} for y in ("2003", "2014")]
    plan = film.tidy({"beats": beats + [{"id": "o", "shot": "overview", "narration": "This was her whole story."}]})
    assert [c["sheet"] for c in plan["beats"][-1]["cast"]] == ["b2014/p2014"]


def test_every_library_picture_can_be_searched_and_is_on_disk():
    lib = ENGINE / "library"
    for name, v in json.loads((lib / "index.json").read_text()).items():
        assert all((lib / f).exists() for f in v["files"]) and len(v["moves"]) in (0, len(v["files"]) - 1), name
        assert v["era"] and v["does"] + v["with"] and all(isinstance(v[k], list) for k in ("does", "who", "with")) and isinstance(v["place"], str), name


def test_a_library_picture_that_needs_a_credit_leaves_it_with_the_film(tmp_path):
    import art
    have = json.loads((art.LIBRARY / "index.json").read_text())
    for name, v in have.items():
        if (v.get("license") or "").startswith("CC BY"): assert v["artist"] and v["license_url"] and v["changed"], name
    art.from_library({"beats": [{"id": "a", "assets": [{"id": "g", "library": "gavel-striking"}]}]}, tmp_path)
    book = tmp_path / "credits.json"; assert json.loads(book.read_text())["a-g"]["artist"] == "Chris Potter"
    book.unlink(); art.from_library({"beats": [{"id": "a", "assets": [{"id": "g", "library": "gavel-striking"}]}]}, tmp_path)
    assert json.loads(book.read_text())["a-g"]["artist"] == "Chris Potter"   # already laid out, still credited
    assert (tmp_path / "a-g~1.png").exists(); (tmp_path / "a-g.png").unlink(); (tmp_path / "a-g~mine.png").write_bytes((tmp_path / "a-g~1.png").read_bytes())
    art.from_library({"beats": [{"id": "a", "assets": [{"id": "g", "library": "courtroom-trial-1870s"}, {"id": "h", "file": "a-g~2.png"}]}]}, tmp_path)
    assert "a-g" not in json.loads(book.read_text()) and sorted(f.name for f in tmp_path.glob("a-g~*")) == ["a-g~2.png", "a-g~mine.png"]


def test_a_book_that_opens_keeps_every_position(tmp_path):
    import art
    a = {"id": "l", "library": "hand-opening-ledger", "medium": "engraving"}; plan = {"beats": [{"id": "b", "assets": [a]}]}; art.from_library(plan, tmp_path); path = tmp_path / "b-l.png"
    assert art.whole(plan, path) and not art.whole({"beats": [{"id": "b", "assets": [{"id": "l", "library": "handshake-close"}]}]}, path)
    film.bake((tmp_path, "b/l", "picture", {"path": str(path), "medium": "engraving", "whole": True, "most": 600, "poses": [str(tmp_path / f"b-l~{k}.png") for k in (1, 2)]}))
    assert len(list(tmp_path.glob("*~[12].npy"))) == 2
    odd = tmp_path / "odd.png"; art.cv2.imwrite(str(odd), art.cv2.resize(art.cv2.imread(str(path)), (900, 700)))
    film.bake((tmp_path, "b/m", "picture", {"path": str(path), "medium": "engraving", "whole": True, "most": 600, "poses": [str(odd)]}))   # a supplied position of another size


def test_the_list_of_moves_is_the_engine_s_own():
    import acts, moves, money as cash
    t = moves.table(); assert set(t["act"]) == set(moves.MEANS) == set(acts.ALONE + acts.BETWEEN); assert set(t["library"]) == set(json.loads((film.art.LIBRARY / "index.json").read_text())); assert set(t["money_kinds"]) == set(cash.KINDS)


def number_beat(shot, data):
    return {"id": "b", "shot": shot, "narration": "First we hear one and then we hear two and finally worth.", shot: data}


def tag(piece):
    return tally.texture("b", piece)


@pytest.mark.parametrize("shot,data,key", [
    ("share", {"unit": "%", "parts": [{"label": "A", "value": 25}, {"label": "B", "value": 75, "cue": "two", "highlight": True}]}, "wedge1"),
    ("rank", {"items": [{"label": "A", "value": 1}, {"label": "B", "value": 3, "cue": "two", "highlight": True}]}, "name0"),
    ("ratio", {"hit": 6, "total": 10, "cue": "two", "display": "6 in 10"}, "fraction"),
    ("ledger", {"rows": [{"label": "A", "value": 3}, {"label": "B", "value": -3, "cue": "two"}],
                "total": {"value": 0, "cue": "worth"}}, "entry1"),
])
def test_number_shots_have_prepared_sheets_and_cued_actions(shot, data, key, tmp_path):
    plan = film.tidy({"beats": [number_beat(shot, data)]}); s, = scenes(plan)
    early, cue = s.start, s.cue["two"]; name = tag(key)
    assert name not in {i.tex for i in s.items(cue - .01)}
    assert name in {i.tex for i in s.items(cue + .01)}
    wanted = film.wanted(plan, tmp_path)
    assert {i.tex for i in s.items(s.end + 2)} <= wanted.keys()
    board = next(i for i in s.items(early) if i.tex == tag("tally"))
    assert frame.seen(s.view(early), board) > .98 and not frame.bare(s)
    for key in (tag("tally"), name):
        kind, spec = wanted[key]; assert film.bake((tmp_path, key, kind, spec))[0][0] == key
        png = np.load(tmp_path / (film.safe(key) + ".npy"))
        assert png.shape[2] == 4 and png[..., 3].max() > 0
    if shot == "share":
        assert wanted[tag("part1")][1]["value"] == "75%"
        p = next(i for i in s.items(cue + .22) if i.tex == name)
        rest = next(i for i in s.items(cue + .7) if i.tex == name)
        assert p.z > rest.z and (p.x, p.y) != (rest.x, rest.y)
        assert s.jolts and any(sound == "rip" for _, sound, _ in s.sounds)
    if shot == "rank":
        bars = {i.tex: i for i in s.items(s.end) if i.tex in ("panel:teal:0", "panel:oxblood:0") and i.h < 1}
        assert bars["panel:oxblood:0"].w == pytest.approx(3 * bars["panel:teal:0"].w)
        assert bars["panel:oxblood:0"].y > bars["panel:teal:0"].y
    if shot == "ledger":
        assert wanted[name][1]["red"] and wanted[tag("balance")][1]["red"]
        assert tag("rule") not in {i.tex for i in s.items(s.cue["worth"] - .01)}
        assert tag("balance") in {i.tex for i in s.items(s.end)}
        assert any(sound == "thud" for _, sound, _ in s.sounds)


@pytest.mark.parametrize("shot,data", [
    ("share", {}), ("share", {"parts": [{"label": "A", "value": 0}] * 2}),
    ("share", {"parts": [{"label": "A", "value": 1}] * 7}),
    ("rank", {"items": []}), ("rank", {"items": [{"label": "A", "value": -1}] * 2}),
    ("rank", {"items": [{"label": "A", "value": float("nan")}] * 2}),
    ("ratio", None), ("ratio", {"hit": 2, "total": 1}), ("ratio", {"hit": 0, "total": 0}),
    ("ratio", {"hit": True, "total": 2}), ("ratio", {"hit": 1.5, "total": 2}),
    ("ledger", {"rows": [{}, {}]}), ("ledger", {"rows": [{"label": "A", "value": 1}] * 2, "total": 2}),
])
def test_number_shots_reject_bad_data(shot, data):
    with pytest.raises(SystemExit, match=f"b: {shot} "): film.tidy({"beats": [number_beat(shot, data)]})


@pytest.mark.parametrize("hit,total,marks", [(0, 4, 0), (6, 6, 6), (35, 100, 35), (300, 1000, 30)])
def test_ratio_keeps_exact_words_and_marks_only_its_share(hit, total, marks, tmp_path):
    data = {"hit": hit, "total": total, "cue": "two"}
    plan = film.tidy({"beats": [number_beat("ratio", data)]}); s, = scenes(plan)
    token = lambda t: sum(i.tex == tag("token") for i in s.items(t))
    assert token(s.cue["two"] - .01) == 0 and token(s.end + 2) == marks
    if marks > 1: assert token(s.cue["two"] + .01) == 1
    assert film.wanted(plan, tmp_path)[tag("fraction")][1]["value"] == f"{hit:,} / {total:,}"
    assert len(tally.cells(tally.counts(data)[1])[1]) == min(total, 100)


def test_number_shots_keep_the_beat_open_until_the_actions_land(tmp_path):
    items = [{"label": str(i), "value": i, "cue": "two"} for i in range(7)]
    beats = [number_beat("ratio", {"hit": 100, "total": 100, "cue": "worth"}),
             number_beat("ledger", {"rows": items, "total": {"value": 21, "cue": "two"}}),
             number_beat("rank", {"items": items}), number_beat("share", {"parts": items[-6:]})]
    for i, b in enumerate(beats): b["id"] += str(i)
    plan = film.tidy({"beats": beats})
    line = beats[0]["narration"]; key = voice.hashlib.sha1(("offline|2|" + line).encode()).hexdigest()[:16]
    np.save(tmp_path / f"say-{key}.npy", np.full(voice.RATE, .2, "f4"))
    clocks, _ = voice.narrate(plan, "offline", tmp_path)
    for b, clock in zip(beats, clocks):
        s = staged({"beats": [b]}, [clock], film.Kit(".", AnyAspect(), {}, {}))[0]
        at = max(tally.times(b, s.when, s.start))
        assert clock["end"] >= at + (tally.cascade(100) + 1.4 if b["shot"] == "ratio" else 1.9) - 1e-6


def test_number_shots_are_discoverable_by_the_planner():
    import moves
    number_shots = moves.table()["number_shots"]
    assert set(number_shots) == {"trend", "figure", "scale", *tally.SHOTS}
    assert all(name == spec["field"] and spec["does"] and spec["required"] for name, spec in number_shots.items())


def test_tally_texture_namespace_cannot_be_claimed_by_a_beat_asset(tmp_path):
    b = number_beat("ratio", {"hit": 3, "total": 10}) | {"id": "tally/sub", "assets": [{"id": "token", "subject": "a phone"}]}
    (tmp_path / "tally").mkdir(); (tmp_path / "tally/sub-token.png").touch()
    plan = film.tidy({"beats": [b]}); s, = scenes(plan)
    wanted = film.wanted(plan, tmp_path)
    internal = tally.texture(b["id"], "token"); asset = "tally/sub/token"
    assert wanted[internal][0] == "tally-tile" and wanted[asset][0] == "picture"
    assert "/" not in internal and {asset, internal} <= {i.tex for i in s.items(s.end)}


def test_a_layered_place_never_covers_the_ledger_balance(tmp_path):
    rows = [{"label": "In", "value": 5}, {"label": "Out", "value": -7}]
    b = number_beat("ledger", {"rows": rows, "total": {"value": -2}, "source": "Books"}) | {"ground": "sea"}
    plan = film.tidy({"beats": [b]}); s, = scenes(plan); balance = s.items(s.end)
    assert not any(i.tex.startswith("place:") for i in balance)
    assert not any(n.startswith("place:layer:sea") for n in film.wanted(plan, tmp_path))
    slip = next(i for i in balance if i.tex == tag("balance"))
    assert frame.seen(s.view(s.end), slip) > .98
    y = tally.H / 2 - (slip.y - slip.h / 2) * tally.W / 13.1
    assert tally.H - 47 - y > 42


@pytest.mark.parametrize("shot,data", [
    ("balance", {}), ("balance", {"left": {"label": "A", "value": -1}, "right": {"label": "B", "value": 1}}),
    ("tower", {"items": [{"label": "A", "value": 0}]}),
    ("tower", {"items": [{"label": "A", "value": 1, "drop_cue": 5}] * 2}),
    ("gauge", {"max": 10, "redline": 11, "steps": [{"value": 0}]}),
    ("gauge", {"max": 10, "steps": [{"value": 11}]}),
    ("gauge", {"max": 0, "steps": [{"value": 0}]}),
    ("measure", {"items": []}), ("measure", {"items": [{"label": "A", "value": float("inf")}]}),
])
def test_physical_numbers_reject_impossible_inputs(shot, data):
    with pytest.raises(SystemExit, match=f"b: {shot} "): film.tidy({"beats": [number_beat(shot, data)]})


def physical_plan(shot):
    rows = [{"label": "One", "value": 20}, {"label": "Two", "value": 100, "cue": "two"}]
    if shot == "balance": data = {"left": rows[0], "right": rows[1]}
    elif shot == "gauge": data = {"max": 100, "redline": 80, "steps": [{"value": 10}, {"value": 70, "cue": "two"}]}
    elif shot == "tower": data = {"items": [rows[0], rows[1] | {"drop_cue": "worth"}]}
    else: data = {"items": rows}
    return film.tidy({"beats": [number_beat(shot, data)]})


@pytest.mark.parametrize("shot", tally.PHYSICAL)
def test_physical_numbers_use_baked_solids_in_the_picture(shot, tmp_path):
    plan = physical_plan(shot); s, = scenes(plan)
    wanted = film.wanted(plan, tmp_path)
    for t in (s.start, s.cue["two"] + .3, s.end):
        items = s.items(t); props = [i for i in items if i.mesh is not None]
        assert props and any(frame.seen(s.view(t), i) > .9 for i in props) and set(i.tex for i in items) <= wanted.keys()
        assert all(np.isfinite(i.model()).all() and np.all(np.ptp(i.mesh[0], axis=0) > 0) for i in props)
    assert not frame.bare(s)
    for key, (kind, spec) in wanted.items():
        if key == tag("dial") or key == tag("frame"):
            assert film.bake((tmp_path, key, kind, spec))[0][0] == key


def test_the_balance_moves_after_impact_toward_the_heavier_side():
    s, = scenes(physical_plan("balance")); cue = s.cue["two"]
    beam = lambda t: next(i for i in s.items(t) if i.tex == tag("frame") and np.ptp(i.mesh[0][:, 0]) > 8)
    assert not any(i.tex == tag("weight1") for i in s.items(cue - .01))
    assert beam(cue + .01).ry == pytest.approx(beam(cue - .01).ry)
    assert beam(cue + 2).ry > .24 and s.jolts
    assert tally.falling(tally.impact(2) + .1, 2) > 0


def test_towers_are_proportional_and_topple_after_the_requested_words():
    plan = physical_plan("tower"); s, = scenes(plan)
    blocks = lambda t, n: [i for i in s.items(t) if i.tex == tag(f"weight{n}")]
    assert not blocks(s.cue["two"] - .01, 1)
    crash = tally.topples(tally.entries(s.b), tally.times(s.b, s.when, s.start), s.when, s.start)[1]
    assert crash >= s.cue["worth"]
    one, two = (blocks(crash - .01, j) for j in (0, 1))
    thickness = lambda props: sum(np.ptp(i.mesh[0][:, 2]) for i in props)
    assert thickness(two) == pytest.approx(5 * thickness(one))
    assert all(i.rx == 0 for i in two)
    after = blocks(crash + 1.3, 1)
    assert max(i.z for i in after) < max(i.z for i in two)
    assert all(i.rx < -1.4 for i in after) and s.jolts
    for t in np.linspace(s.cue["two"], crash - .01, 18):
        bounds = [(i.z + i.mesh[0][:, 2].min(), i.z + i.mesh[0][:, 2].max()) for i in blocks(t, 1)]
        assert all(a[1] <= b[0] + 1e-9 for a, b in zip(bounds, bounds[1:]))


def test_the_gauge_overshoots_and_a_redline_crossing_is_heard():
    s, = scenes(physical_plan("gauge")); cue = s.cue["two"]
    pointer = lambda t: next(i.model()[:3, 0] for i in s.items(t) if i.tex == tag("pointer"))
    assert np.allclose(pointer(cue - .1), pointer(cue))
    assert not np.allclose(pointer(cue), pointer(cue + .33))
    assert pointer(cue + .33)[0] > pointer(cue + 2)[0]
    assert any(t > cue and sound == "tap" for t, sound, _ in s.sounds) and s.jolts


def test_caliper_opens_then_fits_the_proportional_diameter():
    s, = scenes(physical_plan("measure")); cue = s.cue["two"]
    jaws = lambda t: [i for i in s.items(t) if i.tex == tag("frame")]
    aperture = lambda t: max(i.x for i in jaws(t)) - min(i.x for i in jaws(t)) - .51
    assert aperture(cue - .01) == pytest.approx(.2 * 4.52)
    assert aperture(cue + .52) > aperture(cue + 2.5)
    assert aperture(cue + 2.5) == pytest.approx(4.52, abs=.01)


def test_narration_waits_for_the_physical_reveal_and_late_tower_collapse(tmp_path):
    shots = ("balance", "tower", "gauge", "measure")
    beats = [physical_plan(shot)["beats"][0] | {"id": shot} for shot in shots]
    line = beats[0]["narration"]; key = voice.hashlib.sha1(("offline|2|" + line).encode()).hexdigest()[:16]
    np.save(tmp_path / f"say-{key}.npy", np.full(voice.RATE, .2, "f4"))
    clocks, _ = voice.narrate({"beats": beats}, "offline", tmp_path)
    assert "worth" in clocks[1]["cue"]
    for b, clock in zip(beats, clocks):
        when = lambda q: clock["cue"].get(q["cue"], clock["start"])
        assert clock["end"] >= tally.hold(b, when, clock["start"]) - 1e-6


@pytest.mark.parametrize("shot", tally.PHYSICAL)
def test_a_zero_reading_never_creates_a_degenerate_physical_weight(shot):
    zero = {"label": "None", "value": 0}
    if shot == "balance": data = {"left": zero, "right": zero}
    elif shot == "gauge": data = {"max": 1, "steps": [zero]}
    else: data = {"items": [zero | {"collapse": True}, zero]}
    s, = scenes(film.tidy({"beats": [number_beat(shot, data)]}))
    items = s.items(s.end)
    assert any(i.tex.startswith(tag("reading")) for i in items)
    assert not any(i.tex.startswith(tag("weight")) for i in items)
    assert not s.jolts


def test_payments_of_no_stated_size_move_without_made_up_figures():
    say = "They held the coins, then most of it was seized by the police one morning, and later the account ran dry"; n = lambda i, **q: {"id": i, "label": i, **q}
    b = lambda i, nodes, *edges: {"id": i, "shot": "flow", "narration": say, "assets": [], "flow": {"nodes": nodes, "edges": list(edges)}}
    plan = film.tidy({"beats": [b("a", [n("x", value=119754, display="119,754 BTC", unit="BTC"), n("h", display="119,754 BTC", unit="BTC")], {"from": "x", "to": "h", "value": 119754, "unit": "BTC", "cue": "They held"}),
                                b("b", [n("h"), n("j")], {"from": "h", "to": "j", "unit": "BTC", "display": "$3.6 billion", "cue": "was seized"}),
                                b("c", [n("i"), n("k")], {"from": "i", "to": "k", "cue": "seized"}), b("d", [n("k", value=0, cue="ran dry")])]})
    f = plan["beats"][1]["flow"]; e = f["edges"][0]; assert e["unit"] == "BTC" and 0 < e["value"] < 119754 and not f["left"]; j = f["nodes"][1]; assert j["display"] == "$3.6 billion" and j["shown"]
    assert f["board"]["id"] == "a/board" and not plan["beats"][2]["flow"].get("board"); assert plan["beats"][3]["flow"]["alone"]["had"] > 0
    jobs = film.wanted(plan, "/nowhere"); said = [str(v[1].get("amount") or v[1].get("text") or "") for k, v in jobs.items() if "/tag" in k or "/left" in k or "/said" in k or "/rest" in k]; assert {q for q in said if any(c.isdigit() for c in q)} == {"119,754 BTC", "$3.6 billion"}


def test_unstated_payments_keep_what_was_stated():
    say = "The money goes over there and stays for a good long while"; n = lambda i, **q: {"id": i, "label": i, **q}; b = lambda i, nodes, *edges, **q: {"id": i, "shot": "flow", "narration": say, "assets": [], "flow": {"nodes": nodes, "edges": [{"cue": "goes over", **e} for e in edges]}, **q}
    btc = lambda v: {"value": v, "unit": "BTC", "display": f"{v} BTC"}; x = b("a", [n("x", **btc(10)), n("h", **btc(10))], {"from": "x", "to": "h", "value": 10, "unit": "BTC"}); flow = lambda p, i: film.tidy({"beats": p})["beats"][i]["flow"]; new = lambda: json.loads(json.dumps(x))
    e = flow([new(), b("b", [n("h"), n("j")], {"from": "h", "to": "j", "value": 500, "unit": "$", "display": "$500"})], 1)["edges"][0]; assert e["unit"] == "" and e["value"] == 500   # real dollars stay dollars
    f = flow([new(), b("b", [n("h"), n("j", value=70, unit="$", display="$70")], {"from": "h", "to": "j", "unit": "BTC"})], 1); assert f["held"]["j"] == 70 and f["held"]["j|BTC"] == 0 and f["edges"][0]["gets"] == "j|BTC"
    f = flow([new(), b("b", [n("x"), n("j", **btc(5))], {"from": "j", "to": "x", "value": 2, "unit": "BTC"}), b("c", [n("h"), n("j")], {"from": "h", "to": "j", "unit": "BTC", "display": "$9 million"})], 2); assert f["left"] == {"j": "+ $9 million"}
    p = film.tidy({"beats": [new(), b("b", [n("h"), n("j")], {"from": "h", "to": "j", "unit": "BTC"}), b("c", [n("h", value=4, unit="BTC", display="4 BTC", cue="stays")]), b("d", [n("h"), n("j")], {"from": "h", "to": "j", "value": 1, "unit": "BTC"})]}); assert p["beats"][3]["flow"]["left"]["h"] == "3 BTC"
    p = film.tidy({"beats": [new(), b("b", [n("p", value=5), n("q", value=5)], {"from": "p", "to": "q", "value": 5}), {"id": "c", "shot": "closer", "narration": say, "assets": [], "closer": {"node": "h", "cue": "stays"}}]}); assert p["beats"][2]["flow"]["board"]["id"] == "a/board"


def test_dollars_out_of_an_account_of_coins_are_its_coins_and_nothing_shows_early():
    n = lambda i, **q: {"id": i, "label": i, **q}; b = lambda i, nodes, e: {"id": i, "shot": "flow", "narration": "The bitcoin goes over there and stays for a good long while", "assets": [], "flow": {"nodes": nodes, "edges": [{"cue": "goes over", **e}]}}
    plan = film.tidy({"beats": [b("a", [n("x", value=10, unit="BTC", display="10 BTC"), n("h", value=10, unit="BTC", display="10 BTC")], {"from": "x", "to": "h", "value": 10, "unit": "BTC"}), b("b", [n("h"), n("j", value=3.6e9, display="$3.6 billion")], {"from": "h", "to": "j", "value": 3.6e9, "unit": "$", "display": "$3.6 billion"})]})
    assert plan["beats"][1]["flow"]["edges"][0]["unit"] == "BTC" and set(plan["beats"][0]["flow"]["board"]["held"]) == {"x", "h", "j"} and plan["beats"][0]["flow"]["board"]["held"]["j"] == 0
    s = scenes(plan)[0]; at = lambda t: {i.tex for i in s.items(t)}; land = next(q.at for q in s.things if q.tex.endswith("/tag1")); assert "a/board/tag1/name" in at(land - .1) and "a/board/tag1" not in at(land - .1) and "a/board/tag1" in at(land + .1)


def test_a_figure_on_the_table_can_be_read():
    say = "He paid the whole sum for it and then he went home again"; n = lambda i, **q: {"id": i, "label": i, "value": 80000, "display": "$80,000", **q}
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "flow", "narration": say, "assets": [], "headline": {"text": "US$80,000", "style": "stamp", "cue": "whole sum"}, "flow": {"nodes": [n("a"), n("c")], "edges": [{"from": "a", "to": "c", "value": 80000, "cue": "paid"}]}}]}))[0]; assert not any(q.tex == "b/head" for q in s.things)
    beat = lambda text: scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": say, "assets": [{"id": "x", "subject": "a hand"}], "headline": {"text": text, "style": "stamp", "cue": "whole sum"}}]}))[0]; assert all(not next(q for q in beat(t).things if q.tex == "b/head").look.get("ink") for t in ("STOLEN", "C$28.65"))


def test_what_is_sent_goes_up_to_the_other_and_both_stay_in_view():
    import frame
    for verb in ("send", "join"):
        s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "First the one and then the other came along and stood there for quite some time", "assets": [{"id": "x", "subject": "a man", "cue": "First"}, {"id": "y", "subject": "a woman", "cue": "the other"}], "act": {"verb": verb, "from": "x", "to": "y", "cue": "came along"}}]}))[0]
        x, y = (next(i for i in s.items(s.end - .3) if i.tex.split("~")[0] == f"b/{k}") for k in "xy"); assert abs(x.x - y.x) > .8 * (x.w + y.w) / 2 and min(frame.seen(s.view(s.end - .3), i) for i in (x, y)) > .9
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "First the one and then the others came along and stood there for quite some time", "assets": [{"id": k, "subject": k, "cue": "First"} for k in "abcde"], "act": {"verb": "send", "from": "a", "to": "b", "cue": "stood"}}]}))[0]
    q, to = (next(i for i in s.items(s.end - .1) if i.tex.split("~")[0] == f"b/{k}") for k in "ab"); assert abs(q.y - to.y) > 2.5


def test_only_the_very_same_figure_is_left_out_of_a_headline():
    n = lambda i: {"id": i, "label": i, "value": 5, "display": "$5"}; flow = lambda text: scenes(film.tidy({"beats": [{"id": "b", "shot": "flow", "narration": "He paid the whole sum for it and then he went home again", "assets": [], "headline": {"text": text, "style": "stamp", "cue": "whole sum"}, "flow": {"nodes": [n("a"), n("c")], "edges": [{"from": "a", "to": "c", "value": 5, "cue": "paid"}]}}]}))[0]
    assert [any(q.tex == "b/head" for q in flow(t).things) for t in ("$5", "US$5", "C$5", "$5 million")] == [False, False, True, True]


def test_what_coins_were_worth_is_written_when_those_coins_land():
    btc = lambda i, v: {"id": i, "label": i, "value": v, "unit": "BTC", "display": f"{v} BTC"}; b = lambda i, nodes, *edges: {"id": i, "shot": "flow", "narration": "First the coins were seized there and then, much later on, some more of them came in at last", "assets": [], "flow": {"nodes": nodes, "edges": list(edges)}}
    s = scenes(film.tidy({"beats": [b("a", [btc("x", 9), btc("j", 5)], {"from": "x", "to": "j", "value": 1, "unit": "BTC", "cue": "seized"}), b("c", [{"id": "x"}, {"id": "j"}], {"from": "x", "to": "j", "unit": "BTC", "display": "$9 million", "cue": "seized"}, {"from": "x", "to": "j", "unit": "BTC", "cue": "came in"})]}))[1]
    assert next(q.at for q in s.things if q.tex == "c/left-j") < s.when("came in") + 1
    n = lambda i, v: {"id": i, "label": i, "value": v, "display": f"+${v}"}; s = scenes(film.tidy({"beats": [b("a", [n("x", 100), n("j", 20)], {"from": "x", "to": "j", "value": 20, "cue": "came in"})]}))[0]
    assert next(q.at for q in s.things if q.tex == "a/left-x") > s.when("came in")


def test_a_payment_is_seen_even_when_the_payee_is_named_later():
    say = "The firm paid a large sum of money for its first stake in what was then a jungle claim on the island"; at = lambda s, k: next(q for q in s.things if q.tex == f"b/{k}").at
    for shot, verb in (("collage", "send"), ("reveal", "join")):
        s = scenes(film.tidy({"beats": [{"id": "b", "shot": shot, "narration": say, "assets": [{"id": "x", "subject": "a hand", "cue": "The firm", "role": "hero"}, {"id": "y", "subject": "a jungle", "cue": "the island"}], "act": {"verb": verb, "from": "x", "to": "y", "cue": "paid", **({"what": "money"} if verb == "send" else {})}}]}))[0]
        assert at(s, "y") < s.when("the island") - .5 and s.acted[0][0] < s.when("the island")


def test_a_picture_carries_its_caption_and_a_chart_its_notes():
    plan = film.tidy({"beats": [{"id": "a", "shot": "hero", "narration": "They walked into the jungle.", "assets": [{"id": "x", "subject": "a jungle", "medium": "photo", "role": "hero", "caption": "Jungle in Cambodia, not Busang"}]},
        {"id": "b", "shot": "trend", "narration": "Each share split ten for one and then fell.", "trend": {"points": [{"when": "1996", "value": 200}, {"when": "1997", "value": 28.65, "cue": "fell", "note": "C$20 after the split"}], "between": [{"after": 0, "text": "1 share becomes 10", "cue": "ten for one"}]}}]})
    a, b = scenes(plan); pic, tag = (next(q for q in a.things if q.tex == n) for n in ("a/x", f"caption/{hash_of('Jungle in Cambodia, not Busang')}")); assert tag.on is pic and tag.y < pic.y and "b/note1" in chart.sheets(plan["beats"][1])
    note, gap, worth = (next(q for q in b.things if q.tex == n) for n in ("b/note1", "b/between0", "b/worth1")); assert note.at > worth.at and abs(note.y - worth.y) >= (note.h + worth.h) / 2 and abs(gap.at - b.when("ten for one")) < .05
    bad = {"beats": [{**plan["beats"][1], "trend": {"points": [{"value": 1}, {"value": 2}], "between": [{"after": 1, "text": "x"}]}}]}
    with pytest.raises(SystemExit): film.tidy(bad)


def test_a_caption_stays_with_its_picture_and_a_note_without_a_cue_is_already_there():
    pic = lambda n, **k: {"id": n, "shot": "hero", "narration": "They walked into the jungle.", "assets": [{"id": "x", "role": "hero", **k}]}
    plan = film.tidy({"beats": [pic("a", subject="a jungle", medium="photo", caption="Not Busang"), pic("b", same_as="a/x"), pic("c", same_as="b/x", caption=""), pic("d", subject="a jungle", medium="photo"),
        {"id": "e", "shot": "trend", "narration": "Then it fell.", "trend": {"points": [{"value": 200}, {"value": 28, "cue": "fell"}], "between": [{"after": 0, "text": "1 share becomes 10"}]}}]})
    tag = lambda s: [q for q in s.things if q.tex.startswith("caption/")]; made = scenes(plan); assert [len(tag(s)) for s in made] == [1, 1, 0, 1, 0]
    assert any(i.tex == "e/between0" for i in made[4].items(made[4].start))


def test_a_caption_comes_in_with_a_picture_that_rises():
    plan = film.tidy({"beats": [{"id": "a", "shot": "hero", "narration": "The mine rose out of the jungle in a year.", "assets": [{"id": "x", "subject": "a mine", "medium": "photo", "kind": "print", "role": "hero", "cue": "The mine", "caption": "Not Busang"}], "act": {"verb": "rise", "from": "x", "cue": "rose"}}]})
    s = scenes(plan)[0]; pic = next(q for q in s.things if q.tex == "a/x"); assert pic.born_by_act
    a, b = (next(i for i in s.items(s.end - .1) if i.tex == n) for n in ("a/x", f"caption/{hash_of('Not Busang')}")); assert abs(a.x - b.x) < .3 and a.y - a.h / 2 < b.y < a.y


def test_the_tape_is_heard_when_an_early_paper_lands():
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "The firm paid a large sum of money for its first stake in what was then a jungle claim on the island", "assets": [{"id": "x", "subject": "a hand", "cue": "The firm", "role": "hero"}, {"id": "y", "subject": "a jungle", "medium": "photo", "kind": "print", "cue": "the island"}, {"id": "z", "subject": "a mine", "medium": "photo", "kind": "print", "cue": "the island"}], "act": {"verb": "send", "from": "x", "to": "y", "cue": "paid", "what": "money"}}]}))[0]
    tapes = sorted(q.born for q in s.things if q.tex == "tape"); assert len(tapes) == 4 and tapes == pytest.approx(sorted(q[0] for q in s.sounds if q[1] == "tap"))


def test_a_captioned_account_picture_shown_again_finds_its_caption():
    flow = lambda *e: {"nodes": [{"id": k, "label": k, "asset": "p"} if k == "bank" else {"id": k, "label": k} for k in ("fund", "bank")], "edges": [{"from": a, "to": b, "cue": c} for a, b, c in e]}
    pic = {"id": "p", "subject": "a bank", "medium": "photo", "caption": "Not the real bank"}
    plan = film.tidy({"beats": [{"id": "a", "shot": "flow", "narration": "The fund paid the bank.", "assets": [pic], "flow": flow(("fund", "bank", "paid"))}, {"id": "b", "shot": "flow", "narration": "Then the bank paid it back.", "flow": flow(("bank", "fund", "paid"))}]})
    made = scenes(plan); assert [[q.tex for q in s.things if "caption" in q.tex] for s in made] == [[f"caption/{hash_of('Not the real bank')}"]] * 2


def test_amounts_are_spelled_out_for_the_voice_word_for_word():
    from say import spoken
    for text, said in {
        "paid US$80,000 for its first": "paid eighty thousand US dollars for its first",
        "past C$200 on": "past two hundred Canadian dollars on",
        "reached C$28.65,": "reached twenty-eight Canadian dollars and sixty-five cents,",
        "over C$6 billion in": "over six billion Canadian dollars in",
        "a $50 million fraud": "a fifty million dollar fraud",
        "lost $4.5bn.": "lost four point five billion dollars.", "took $18,400,000 in": "took eighteen million four hundred thousand dollars in", "past C$200, then": "past two hundred Canadian dollars, then",
        "held 119,754 BTC in 1996": "held one hundred nineteen thousand seven hundred fifty-four BTC in 1996",
        "a $500-a-month job for $1": "a five hundred dollars a month job for one dollar",
        "70.95 million ounces in 2016": "70.95 million ounces in 2016",
        "the A Team said US gold": "the A Team said US gold",
    }.items():
        assert " ".join(spoken(text)) == said and len(spoken(text)) == len(text.split())


@pytest.mark.parametrize("who,what", [("x", "y"), ("y", "x")])
def test_what_someone_takes_does_not_cover_them(who, what):
    pic = {"x": {"id": "x", "subject": "a geologist", "cue": "The geologist"}, "y": {"id": "y", "subject": "a jungle", "medium": "photo", "kind": "print", "cue": "jungle"}}
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "The geologist walked into the jungle and then he took all of it for himself", "assets": [pic[who], pic[what]], "act": {"verb": "take", "from": "x", "to": "y", "cue": "took"}}]}))[0]
    a, b = (next(q for q in s.things if q.tex == f"b/{n}") for n in "xy"); wa, wb = (q.h * s.k.aspect[q.tex] for q in (a, b))
    assert abs(a.now[0] - b.now[0]) > (wa + .8 * wb) * .5 * .7


def test_what_is_taken_from_another_row_comes_to_the_one_taking_it():
    from types import SimpleNamespace as N
    import acts

    for x in (0, 4.5, -4.5):
        a = object.__new__(acts.Act); a.q, a.to = N(now=[x, 2.0], h=4), N(now=[x, -2.0], h=4); a.wide = lambda q: 4.0; a.look = a.sound = lambda *k: None; went = []
        a.go = lambda q, x, y, **k: went.append((x, y)); a.take()
        assert abs(went[0][0] - x) > 3 and abs(went[0][1] - 2.0) < 1 and abs(went[0][0]) < 9


@pytest.mark.parametrize("verb", ["chase", "take", "walk", "shake"])
def test_nothing_runs_into_anything_it_is_not_meant_to_touch(verb):
    import space

    a = [{"id": i, "subject": f"a {i}", "medium": "photo", "cue": c} for i, c in (("boat", "boat"), ("crate", "crate"), ("lamp", "lamp"))]
    act = {"verb": verb, "from": "boat", "cue": "slowly"} | ({"to": "crate"} if verb != "shake" else {})
    s, = scenes(film.tidy({"beats": [{"id": "s", "shot": "collage", "narration": "A boat and a crate and a lamp were all there when it slowly began to happen that night", "assets": a, "act": act, "headline": {"text": "1912", "cue": "night"}}]}))
    ts = np.arange(s.start + 2.5, s.end, .2); p = [space.path(s, q, ts) for q in space.cast(s)]
    for i in range(3):
        for j in range(i): ox, oy = space.over(p[i].T, p[j].T); assert not np.any((ox > .4) & (oy > .4)), (verb, i, j)


def test_things_the_plan_puts_together_still_meet():
    a = [{"id": i, "subject": f"a {i}", "medium": "photo", "cue": i} for i in ("stamp", "contract")]
    s, = scenes(film.tidy({"beats": [{"id": "s", "shot": "collage", "narration": "The stamp and the contract and then it was blocked at last for good", "assets": a, "act": {"verb": "block", "from": "stamp", "to": "contract", "cue": "blocked"}}]}))
    x = {i.tex: i for i in s.items(s.end - .05)}; assert abs(x["s/stamp"].x - x["s/contract"].x) < x["s/contract"].w * .5


def test_a_picture_that_lands_after_the_headline_is_still_filmed():
    import frame
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "First he took the money and then much later in the year the whole company went under for good", "assets": [{"id": "x", "subject": "a man", "cue": "First"}, {"id": "y", "subject": "a bank", "cue": "company"}], "headline": {"text": "THE MONEY", "cue": "the money"}}]}))[0]
    y = next(i for i in s.items(s.end - .2) if i.tex.split("~")[0] == "b/y"); assert frame.seen(s.view(s.end - .2), y) > .9


def test_a_wrapper_keeps_its_size_when_something_else_crosses_it():
    import space
    box = lambda x: np.array([[x, 0, 4, 4]] * 3, float); _, size = space.solve([box(0), box(.5), box(1)], [True] * 3, {frozenset((0, 1))}, firm=[0]); assert size[0] == 1 and size[2] < 1


def test_a_pinned_question_and_a_lone_sums_name_keep_to_their_own_room():
    import riddle
    from lens import View, look, perspective
    for asp in (16 / 9, 1, 9 / 16):
        v = View(eye=(0, -2.2, 14.8), target=(0, 0, 0), aspect=asp); wide = .3; x, y, unit, _ = riddle.place(v, (asp, 1), -.67, .8, 1.5); m = perspective(v.fov, asp) @ look(v.eye, v.target)
        seen = [(lambda p: p[0] / p[3])(m @ np.array([x + k * wide * unit, y, 1.5, 1])) for k in (-1, 1)]; assert np.allclose(seen, (-.97, -.37), atol=.01)


def test_a_lost_sound_costs_the_sound_and_not_the_film(monkeypatch, tmp_path):
    import voice
    monkeypatch.setattr(voice, "MUSIC", tmp_path); monkeypatch.setitem(voice.SOUNDS, "slap", ("no-such-sound", 1)); t = np.arange(voice.RATE * 2) / voice.RATE
    scene = types.SimpleNamespace(sounds=[(.5, "slap", 1), (1, "tap", 1)], start=0, end=2, joined=False); voice.mix({}, [scene], (.2 * np.sin(t * 900)).astype("f4"), 2, tmp_path, 0)
    assert np.abs(voice.read(tmp_path / "mix.wav")).max() > .1


def test_a_portrait_refused_at_first_is_asked_for_again(monkeypatch, tmp_path):
    import clippings, io, urllib.error
    from PIL import Image
    monkeypatch.setattr(clippings, "STORE", tmp_path); monkeypatch.setattr(clippings, "PATIENCE", [90.0]); monkeypatch.setattr(clippings.time, "sleep", lambda s: None); turned = []; jpg = io.BytesIO(); Image.new("RGB", (300, 400), (90, 90, 90)).save(jpg, "JPEG")
    def answer(q, timeout):
        url = q.full_url
        if turned.count(url) < 3: turned.append(url); raise urllib.error.HTTPError(url, 429, "", {}, None)
        if "page/summary" in url: return io.BytesIO(json.dumps({"type": "standard", "title": "Ann Lee", "originalimage": {"source": "https://upload.wikimedia.org/wikipedia/commons/a/ab/Ann_Lee.jpg"}}).encode())
        if "generator=search" in url: return io.BytesIO(b"{}")
        if "api.php" in url: assert "Ann_Lee.jpg" in url; return io.BytesIO(json.dumps({"query": {"pages": {"1": {"imageinfo": [{"extmetadata": {"LicenseShortName": {"value": licence}}}]}}}}).encode())
        return io.BytesIO(jpg.getvalue())
    monkeypatch.setattr(clippings.urllib.request, "urlopen", answer); import described; monkeypatch.setattr(described, "_SUMMARIES", {})
    licence = "CC BY-NC 2.0"; assert clippings.portrait("Ann Lee")[0] is None
    licence = "CC BY-SA 4.0"; img, meta = clippings.portrait("Ann Lee"); assert img.size == (300, 400) and meta["file_title"] == "File:Ann_Lee.jpg" and meta["license"] == licence


def sky(*rows, **settings):
    """What the sky does over some beats told as (ground, words)."""
    import weather
    plan = {"settings": settings, "beats": [{"id": f"b{i}", "narration": words, "shot": "play", "ground": g, "set": {"weather": settings.get("weather"), "hour": settings.get("hour")}, "settings": {}} for i, (g, words) in enumerate(rows)]}; weather.listen(plan); return [b["set"] for b in plan["beats"]]


def test_it_rains_when_the_story_says_so_and_until_it_says_it_stops():
    a, b, c, d = sky(("road", "It was a quiet morning, and then the rain began to fall."), ("village", "She walked on."), ("village", "She waited a long while. At last the rain stopped."), ("village", "She went home."))
    assert a["weather"] == b["weather"] == c["weather"] == "rain" and a["turns"] == [{"cue": "rain", "on": True}] and c["turns"] == [{"cue": "stopped", "on": False}] and not d["weather"]
    a, b = sky(("harbor", "Thunder rolled over the harbor."), ("home", "She listened to it from her chair.")); assert a["weather"] == "storm" and not b["weather"] and b["beyond"] == "storm"
    a, b = sky(("forest", "Snow fell on the forest."), ("forest", "Years later the forest was gone.")); assert a["weather"] == "snow" and not b["weather"]
    assert [q["hour"] for q in sky(("road", "One night the engine died."), ("road", "Nobody came."), ("road", "By morning she had fixed it."))] == ["night", "night", "day"]


@pytest.mark.parametrize("words", ("The scandal raised a storm of protest.", "He took the world by storm.", "They saved for a rainy day.", "Money rained down on them.", "It never rains here, no rain at all.", "They built a wind farm.", "She stopped before the storm.", "Shares fell like rain."))
def test_a_manner_of_speaking_is_no_weather(words): assert not sky(("city", words))[0]["weather"]


def test_what_a_place_is_dressed_with_is_drawn_and_never_what_the_story_is_about():
    import cutouts, dressing
    for g, row in dressing.DRESS.items(): assert g in scenery.PLACES and all(k in dressing.OWN or k in cutouts.THINGS for some in row for k, _ in some)
    b = {"id": "b", "ground": "park", "shot": "play", "set": {}, "play": {"cast": [{"look": "man"}], "things": [{"look": "tree"}], "acts": []}}; assert "roundtree" not in {k for row in dressing.chosen(b) for k, _ in row}
    lot = dressing.laid("forest", dressing.DRESS["forest"], 7); assert lot == dressing.laid("forest", dressing.DRESS["forest"], 7) and all(y > 1 or y < -1.5 for _, _, y, *_ in lot)   # nobody walks into it


def test_a_face_changes_on_the_word_and_a_thing_in_the_hand_is_not_on_the_floor_too():
    import life, weather
    assert weather.feel({"narration": "He laughed, until his mother died."}) == [{"cue": "laughed", "mood": "happy"}, {"cue": "died", "mood": "sad"}] and not weather.feel({"narration": "She was not afraid."})
    b = {"id": "b", "ground": "home", "shot": "play", "narration": "x", "set": {"feels": [{"cue": "died", "mood": "sad"}]}, "play": {"cast": [{"name": "Ann", "look": "woman"}, {"name": "Ben", "look": "boy"}], "things": [{"look": "key"}, {"look": "book"}], "acts": [{"who": "Ann", "do": "give", "to": "Ben", "with": "key", "cue": "gave"}]}}
    tr, _ = life.staged(b, lambda q: {"gave": 1.0, "died": 6.0}.get(q.get("cue"), 0) if isinstance(q, dict) else 0, 0); looks = [p.look for p in tr.all]; assert "key" not in looks and "book" in looks
    book, ann = (next(p for p in tr.all if p.look == k) for k in ("book", "woman")); assert book.table and book.H < .5 * ann.H and ann.moods[ann.last(ann.moods, 7)][1] == "sad"
    plan = {"beats": [{"id": "a", "narration": "I went back to her house by the sea. It was raining.", "shot": "heavens", "ground": "home", "set": {}}]}; weather.listen(plan); assert plan["beats"][0]["ground"] == "beach" and plan["beats"][0]["set"]["weather"] == "rain"


@pytest.mark.parametrize("part", range(6))
def test_every_thing_there_is_can_be_cut_out(part):
    for look in list(cutouts.THINGS)[part::6]:  # a colour or a shape that does not exist would stop a whole film
        got = cutouts.thing({"look": look}, 1)
        assert np.asarray(got[0] if isinstance(got, tuple) else got).size, look
