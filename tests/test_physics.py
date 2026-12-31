import numpy as np

import physics


def laid(x, y, w=1, h=1, **more): return {"x": x, "y": y, "w": w, "h": h, **more}


def deepest(track, bodies):
    import cv2
    box = lambda n: cv2.boxPoints(((float(track.rows[-1][n][0]), float(track.rows[-1][n][1])), (bodies[n]["w"], bodies[n]["h"]), float(np.degrees(track.rows[-1][n][2])))).astype("f4"); worst = 0
    for a in range(len(bodies)):
        for b in range(a): worst = max(worst, cv2.intersectConvexConvex(box(a), box(b))[0])
    return worst


def test_a_heavy_thing_bounces_less_than_a_wooden_one_and_both_lie_flat():
    up = {}
    for w in (3.0, 1.0): t = physics.run(0, 3, [laid(0, 9, 2, 1, weight=w)], 0, 34.0); y = t.rows[:, 0, 1]; first = int(np.flatnonzero(y < .53)[0]); up[w] = y[first:].max(); assert abs(y[-1] - .5) < .05 and t.still < 2.5
    assert up[1.0] > up[3.0] + .3


def test_what_lands_in_a_heap_lies_on_the_rest_and_not_inside_it():
    import random
    b = [laid(0, 0, 2, 1)] * 11; t = physics.heap(0, 0, 0, 2, 1, 11, 1.5, 1.0, random.Random(4)); assert deepest(t, b) < .06 and t.rows[-1][:, 1].min() > .4 and t.rows[-1][:, 1].max() > 1.2


def test_what_is_struck_skids_away_and_what_struck_it_never_goes_through():
    b = [laid(-3, 0, 2, 2, vx=22), laid(1, 0, 2, 2), laid(4, 0, 2, 2)]; t = physics.run(0, 3, b, drag=20.0, walls=(-8, -5, 12, 5)); x = t.rows[..., 0]
    assert x[-1, 1] > 1.5 and x[-1, 2] > 4.2 and (np.diff(x, axis=1) > 1.95).all() and t.hits and t.still < 2.6


def test_the_same_movement_comes_out_the_same_each_time():
    go = lambda: physics.run(0, 2, [laid(0, 9, 2, 1, rz=.1), laid(.3, 12, 2, 1)], 0).rows; assert (go() == go()).all()


def test_weight_is_read_from_what_the_thing_is():
    assert [physics.heft({"subject": q}) for q in ("two gold bars", "a cardboard parcel", "a signed letter", "a paper map of a gold mine", "a gold certificate", "a stack of gold bars")] == [3.0, 1.0, .3, .3, .3, 3.0] and physics.heft({"subject": "a gold leaf", "weight": "light"}) == .3


def test_nothing_lies_in_front_of_what_falls():
    import acts
    import film
    from test_paperlight import scenes
    for verb in ("topple", "pile"):
        s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "The boxes stood there for years until one push brought them all down again", "assets": [{"id": "x", "subject": "a cardboard box", "cue": "boxes"}], "act": {"verb": verb, "from": "x", "cue": "one push"}}]}))[0]
        made = s.items(s.end - .2); lie = [i for i in made if i.tex == "b/x" and i.order]; front = [i for i in made if i.tex.startswith("scrap:") and i.z > 1.5]; assert len(lie) > 3
        assert not any(abs(i.x - o.x) < (i.w + o.w) * .4 and abs(i.y - o.y) < (i.h + o.h) * .4 for i in lie for o in front)


def test_all_of_a_pile_is_in_the_picture_whatever_shape_its_things_are(monkeypatch):
    import film
    import frame
    import test_paperlight as T
    for wide in (.5, 1.0, 1.8, 2.6):
        class Shape(dict):
            def __missing__(self, k): return wide if k == "b/x" else 1.4
            def __contains__(self, k): return True
        monkeypatch.setattr(T, "AnyAspect", Shape)
        s = T.scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "The parcels came in one after another until nobody in the office could count them any more at all", "assets": [{"id": "x", "subject": "a cardboard parcel", "cue": "parcels"}], "act": {"verb": "pile", "from": "x", "cue": "one after"}}]}))[0]
        for t in (s.end - 1.2, s.end - .1): lie = [i for i in s.items(t) if i.tex == "b/x"]; seen = sorted(round(float(frame.seen(s.view(t), i)), 2) for i in lie); assert len(lie) > 8 and seen[0] > .95, (wide, t, seen[:4])


def test_a_stack_takes_its_caption_with_it():
    import film
    from test_paperlight import scenes
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "The boxes stood there for years until one push brought them all down again", "assets": [{"id": "x", "subject": "a cardboard box", "cue": "boxes", "caption": "Not the real box"}], "act": {"verb": "topple", "from": "x", "cue": "one push"}}]}))[0]
    assert [s.items(t) for t in np.arange(s.start, s.end, .1)]


def test_what_strikes_draws_back_smoothly_first():
    import film
    from test_paperlight import scenes
    s = scenes(film.tidy({"beats": [{"id": "b", "shot": "collage", "narration": "The parcel sat beside the phone for years until one of them was knocked right off the table that day", "assets": [{"id": "x", "subject": "a parcel", "cue": "parcel"}, {"id": "y", "subject": "a phone", "cue": "phone"}], "act": {"verb": "knock", "from": "y", "to": "x", "cue": "knocked"}}]}))[0]
    at = s.when(s.b["act"], 1.0); x = [next(i.x for i in s.items(t) if i.tex.split("~")[0] == "b/y") for t in np.arange(at - .6, at + .001, .025)]; assert abs(x[-1] - x[0]) > 1 and np.abs(np.diff(x)).max() < .3
