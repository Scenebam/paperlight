import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import case_stage as cs

ENGINE = HERE.parent


def cues(x): return [v for k, v in x.items() if k in ("cue", "fall_cue", "end_cue", "jam_cue", "cut_cue", "break_cue", "center_cue")] + [c for v in x.values() for c in cues(v)] if isinstance(x, dict) else [c for v in x for c in cues(v)] if isinstance(x, list) else []


def filmed(plan):
    """The engine reads the plan in its own process, as it does on the machine that films: both sides have a module called direct."""
    code = "import json, sys, film, voice; p = film.tidy(json.load(sys.stdin)); film.wanted(p, '.'); assert all(b.get('transition') in (None, *film.LEAVES) for b in p['beats']); print(len([c for b in p['beats'] for c in voice.cues(b)]))"
    return subprocess.run([sys.executable, "-c", code], cwd=ENGINE, input=json.dumps(plan), capture_output=True, text=True)


PLACES = lambda text: [{"name": n, "lat": a, "lon": b} for n, a, b in (("Sofia", 42.7, 23.3), ("Dubai", 25.2, 55.3)) if n in text]
TOLD = {
    "trail": ("The hacker sent 500 coins to a mixer, then to an exchange.", {"rows": [{"name": "hacker", "amount": "500 coins", "kind": "person"}, {"name": "mixer", "kind": "mixer"}, {"name": "exchange", "kind": "exchange"}], "by": "plane"}),
    "burst": ("The thief split it across 80 wallets, and one exchange took it all.", {"main": {"name": "The thief"}, "count": "80", "cue": "split", "after": {"name": "one exchange", "kind": "exchange"}}),
    "globe": ("The money left Sofia for Dubai.", {"rows": [{"name": "Sofia"}, {"name": "Dubai"}]}),
    "seize": ("Police found $30 million in one wallet and froze it.", {"main": {"name": "one wallet", "amount": "$30 million"}, "cue": "froze"}),
    "chute": ("They placed the cash, layered it, and bought houses.", {"rows": [{"name": "placed"}, {"name": "layered"}], "after": {"name": "houses"}}),
    "pyramid": ("The founder had 5 promoters, who had 400 recruits, until the money stopped.", {"rows": [{"name": "founder"}, {"name": "promoters", "amount": "5"}, {"name": "recruits", "amount": "400"}], "cue": "stopped"}),
    "balloon": ("It was valued at $20 billion, then $47 billion, and then it burst to $8 billion.", {"rows": [{"amount": "$20 billion"}, {"amount": "$47 billion"}], "cue": "burst", "after": {"amount": "$8 billion"}}),
    "cards": ("It rested on a loan and a token, and the loan was called.", {"rows": [{"name": "a loan"}, {"name": "a token"}], "cue": "was called"}),
    "rug": ("Buyers put in $8 million, and overnight the founders vanished with it.", {"main": {"name": "Buyers", "amount": "$8 million"}, "cue": "vanished"}),
    "nest": ("Alpine belonged to Harbor, and inside was the brother.", {"rows": [{"name": "Alpine"}, {"name": "Harbor"}], "after": {"name": "the brother", "kind": "person"}}),
    "match": ("312 coins went in and 312 coins came out, and the two matched.", {"rows": [{"left": "312 coins went in", "right": "312 coins came out"}], "cue": "matched"}),
    "roll": ("The hacker paid the mixer 500 coins.", {"rows": [{"from": "hacker", "to": "mixer", "amount": "500 coins"}]}),
    "board": ("A phone number and a plane ticket pointed to one person.", {"rows": [{"name": "phone number"}, {"name": "plane ticket"}], "main": {"name": "one person"}}),
    "chat": ("He wrote, \"Move it tonight.\"", {"rows": [{"name": "He", "words": "Move it tonight"}]}),
    "calendar": ("She was last seen in October 2017, and charged in 2019.", {"rows": [{"name": "October 2017", "what": "last seen"}, {"name": "2019", "what": "charged"}]}),
    "gears": ("Cheap loans fed a boom, the boom fed jobs, until one bank stopped.", {"rows": [{"name": "Cheap loans"}, {"name": "boom"}, {"name": "jobs"}], "cue": "stopped"}),
    "layers": ("It looked like a school, but beneath was a printing press, and under that a tunnel.", {"rows": [{"name": "a school"}, {"name": "a printing press"}, {"name": "a tunnel"}]}),
    "mobile": ("The minister had a driver and a banker, and in March the banker was cut loose.", {"main": {"name": "The minister"}, "rows": [{"name": "driver"}, {"name": "banker"}], "pick": "banker", "cue": "cut loose"}),
    "cycle": ("Prices rise, so people buy more, so stock runs out.", {"rows": [{"name": "Prices rise"}, {"name": "people buy more"}, {"name": "stock runs out"}]}),
    "fork": ("The captain could turn back, or push through the ice. She pushed on.", {"main": {"name": "The captain"}, "rows": [{"name": "turn back"}, {"name": "through the ice"}], "pick": "through the ice", "cue": "pushed on"}),
    "spread": ("The fever left the harbour, reached the market, then the school.", {"main": {"name": "the harbour"}, "rows": [{"name": "the market"}, {"name": "the school"}]}),
    "tug": ("The miners wanted a raise and the owners wanted longer hours, and the miners won.", {"rows": [{"name": "The miners"}, {"name": "the owners"}], "pick": "the miners", "cue": "won"}),
    "press": ("The papers said the bridge was safe.", {"rows": [{"words": "the bridge was safe"}]}),
    "versus": ("The old mill had 40 workers, while the new mill had 6 workers.", {"main": {"name": "The old mill"}, "after": {"name": "the new mill"}, "rows": [{"name": "workers", "left": "40", "right": "6"}]}),
    "streams": ("Of the $100 million, $60 million went to loans and $25 million to houses.", {"main": {"name": "the $100 million", "amount": "$100 million"}, "rows": [{"name": "loans", "amount": "$60 million"}, {"name": "houses", "amount": "$25 million"}]}),
    "reaction": ("The rains failed, so the harvest failed, which led to hunger.", {"rows": [{"name": "The rains failed"}, {"name": "the harvest failed"}, {"name": "hunger"}]}),
    "sift": ("Of 1,200 patients, 300 had the gene, and only 3 recovered.", {"rows": [{"name": "patients", "amount": "1,200"}, {"name": "had the gene", "amount": "300"}, {"name": "recovered", "amount": "3"}]}),
    "web": ("The minister called the banker, and the banker paid the broker. It all led back to the minister.", {"rows": [{"from": "The minister", "to": "the banker", "cue": "called"}, {"from": "the banker", "to": "the broker", "cue": "paid"}], "main": {"name": "the minister"}, "cue": "led back"}),
    "trial": ("In the treated group, 8 of 100 fell ill, while in the control group 32 of 100 did.", {"rows": [{"name": "the treated group", "hit": "8", "total": "100"}, {"name": "the control group", "hit": "32", "total": "100"}]}),
    "weigh": ("The ice pointed to an accident. A cut cable and a missing log were evidence of sabotage.", {"main": {"name": "an accident"}, "after": {"name": "sabotage"}, "rows": [{"name": "The ice", "side": "left"}, {"name": "A cut cable", "side": "right"}, {"name": "a missing log", "side": "right"}]}),
    "needle": ("The safe limit was 50. By June the water measured 210.", {"main": {"name": "safe limit", "amount": "50"}, "rows": [{"name": "June", "amount": "210"}]}),
    "tape": ("At 9:02 the alarm rang. Three minutes later the guard called. Help came at 11:40.", {"rows": [{"name": "9:02", "what": "the alarm rang"}, {"name": "Three minutes later", "what": "the guard called"}, {"name": "11:40", "what": "Help came"}]}),
    "claim": ("The company reported 4 million customers. The audit found only 900,000.", {"main": {"name": "reported", "amount": "4 million"}, "after": {"name": "The audit found", "amount": "900,000"}}),
    "snowball": ("The debt was $2,000. It grew to $9,000, and then to $40,000.", {"rows": [{"name": "The debt", "amount": "$2,000"}, {"name": "grew", "amount": "$9,000"}, {"name": "then", "amount": "$40,000"}]}),
    "ruled": ("It was not the engine, and it was not the weather. That left the fuel.", {"rows": [{"name": "the engine"}, {"name": "the weather"}], "after": {"name": "the fuel"}}),
}


class Test(unittest.TestCase):
    def test_every_choice_exists_in_the_engine(self):
        import case_kit, cases, scenery
        import life_stage; self.assertEqual(cs.SHOTS | life_stage.SHOTS, set(cases.SHOTS)); self.assertEqual(cs.KINDS, set(case_kit.KINDS)); self.assertLessEqual(cs.TABLES, set(scenery.SHEETS))
        for shot, (least, most) in cs.ROWS.items(): self.assertEqual((cs.KEYS[shot], least, most), cases.SPEC[shot]["rows"])
        for shot, (key, ways) in cs.WAYS.items(): self.assertEqual(ways, set(cases.SPEC[shot]["optional"][key]))

    def test_every_scene_is_one_the_engine_films_on_words_that_are_said(self):
        import cases
        self.assertEqual(set(TOLD), cs.SHOTS); beats = []
        for shot, (text, given) in TOLD.items():
            made, wrong = cs.stage(text, shot, given, PLACES); self.assertIsNone(wrong, shot); beats.append({"id": shot, "shot": shot, "narration": text, shot: made})
            for cue in cues(made): self.assertGreaterEqual(cs.at(text, cue), 0, (shot, cue))
        cases.check({"beats": beats})

    def test_nothing_is_made_up(self):
        for shot, given, why in (("trail", {"rows": [{"name": "hacker"}, {"name": "Binance"}]}, "not said"), ("trail", {"rows": [{"name": "hacker", "amount": "900 coins"}, {"name": "mixer"}]}, "not an amount"), ("trail", {"rows": [{"name": "hacker"}]}, "2 to 7"), ("burst", {"main": {"name": "hacker"}}, "count"), ("globe", {"rows": [{"name": "hacker"}, {"name": "mixer"}]}, "not a place"),
                                 ("chat", {"rows": [{"words": "to a mixer"}]}, "quotes"), ("calendar", {"rows": [{"name": "mixer"}]}, "not a date"), ("rug", {"main": {"name": "hacker"}}, "needs a cue"), ("board", {"rows": [{"name": "hacker"}, {"name": "mixer"}]}, "needs main"), ("roll", {"rows": [{"from": "hacker", "to": "mixer", "amount": "1"}]}, "not an amount"), ("trail", None, "2 to 7")):
            made, wrong = cs.stage(TOLD["trail"][0], shot, given, PLACES); self.assertIsNone(made); self.assertIn(why, wrong)

    def test_no_moving_scene_shows_a_size_the_script_does_not_give(self):
        S = cs.stage; A = "Of $10 million, $8 million went to loans and $7 million to houses, 30 percent in 2019."
        for shot, text, given, why in (("streams", A, {"main": {"name": "Of $10 million", "amount": "$10 million"}, "rows": [{"name": "loans", "amount": "$8 million"}, {"name": "houses", "amount": "$7 million"}]}, "more than the whole"),
                ("streams", A, {"main": {"name": "loans"}, "rows": [{"name": "houses", "amount": "$7 million"}, {"name": "loans", "amount": "30 percent"}]}, "one scale"), ("sift", A, {"rows": [{"name": "houses", "amount": "$7 million"}, {"name": "loans", "amount": "$8 million"}]}, "largest first"),
                ("snowball", A, {"rows": [{"name": "loans", "amount": "$8 million"}, {"name": "houses", "amount": "$7 million"}]}, "keep growing"), ("claim", A, {"main": {"name": "loans", "amount": "$8 million"}, "after": {"name": "houses"}}, "needs an amount"), ("trial", A, {"rows": [{"name": "loans", "hit": "$8 million"}, {"name": "houses", "hit": "30 percent"}]}, "hit and total"),
                ("tape", "Later the guard slept. At 9:02 it rang.", {"rows": [{"name": "Later"}, {"name": "9:02"}]}, "measured"), ("web", A, {"rows": [{"from": "loans", "to": "loans"}]}, "two different"), ("needle", A, {"rows": [{"name": "loans", "amount": "$8 million"}]}, "the limit"), ("weigh", A, {"main": {"name": "loans"}, "rows": [{"name": "houses"}]}, "two sides")):
            made, wrong = S(text, shot, given); self.assertIsNone(made, shot); self.assertIn(why, wrong)
        made, wrong = S("Of every dollar, 60 percent went to fees and 10 percent to research.", "streams", {"main": {"name": "every dollar"}, "rows": [{"name": "fees", "amount": "60 percent"}, {"name": "research", "amount": "10 percent"}]}); self.assertIsNone(wrong); self.assertEqual((made["from"]["value"], [q["value"] for q in made["parts"]]), (100, [60, 10]))

    def test_times_are_as_far_apart_as_they_were(self):
        m = cs.flow_stage.moment; a = m("9:02"); self.assertEqual(m("ten minutes later", a), ("clock", 552.0)); self.assertEqual(m("1:15", ("clock", 700.0)), ("clock", 795.0)); self.assertEqual(m("midnight", ("clock", 1380.0)), ("clock", 1440.0)); self.assertEqual(m("2 a.m.", ("clock", 1380.0)), ("clock", 1560.0))
        d = m("March 2019"); self.assertAlmostEqual((m("March 2021", d)[1] - d[1]) / cs.flow_stage.SPAN["year"], 2); self.assertAlmostEqual((m("two years later", d)[1] - d[1]) / cs.flow_stage.SPAN["year"], 2); self.assertGreater(m("January", d)[1], d[1]); self.assertIsNone(m("soon after")); self.assertIsNone(m("two days later"))

    def test_what_is_told_out_of_order_waits_for_its_turn(self):
        made, wrong = cs.stage("The exchange got it from a mixer.", "trail", {"rows": [{"name": "mixer"}, {"name": "exchange"}]}); self.assertIsNone(wrong); self.assertEqual(["cue" in q for q in made["stops"]], [True, False])

    def test_scenes_are_given_ideas_that_suit_them(self):
        for shot in ("burst", "seize", "pyramid", "balloon", "cards", "nest", "match", "rug", "board", "chat", "calendar", "trail", *cs.flow_stage.SHOTS): self.assertIn(shot, cs.hints(TOLD[shot][0]), shot)
        self.assertEqual(cs.hints("The baker opened her shop at dawn."), [])

    def test_a_whole_film_of_them_is_planned_and_can_be_filmed(self):
        import director, script_plan as sp
        from test_script_plan import NoWiki
        reader = sp.Reader(); text = "The thief split the coins across 80 wallets within an hour. Then one wallet paid the exchange 290 coins, and police froze the account. Investigators found a phone number and a plane ticket that pointed to one person. The thief was last seen in October 2017, and he was charged in 2019."
        lines = director.cut(sp.sentences(text), reader.nlp); given = [("burst", {"main": {"name": "The thief", "kind": "person"}, "count": "80", "cue": "split"}), ("roll", {"rows": [{"from": "one wallet", "to": "the exchange", "amount": "290 coins"}]}), ("board", {"rows": [{"name": "phone number"}, {"name": "plane ticket"}], "main": {"name": "one person"}}), ("calendar", {"rows": [{"name": "October 2017", "what": "last seen"}, {"name": "2019", "what": "charged"}]})]
        pick = lambda t: next((q for q in given if all(cs.at(t, w) >= 0 for w in ([q[1]["rows"][0].get("name") or q[1]["rows"][0]["amount"]] if q[1].get("rows") else ["80"]))), None); scenes = [{"n": i, "changes": "x", "mood": "tense", "shot": q[0], "case": q[1]} for i, t in enumerate(lines, 1) if (q := pick(t))]; self.assertEqual(len(scenes), 4)
        said = {"lines": [{"n": n} for n in range(1, 5)]}; asked = []
        def ask(system, talk): asked.append((system, talk[-1]["content"])); return json.dumps({"thread": {"id": "coins", "pays_off": "x"}, "scenes": scenes})
        made, notes = director.plan(text, said, ask, reader, NoWiki(), {}, rounds=1); plan = made or notes["draft"]; shots = [b["shot"] for b in plan["beats"]]
        for shot in ("burst", "roll", "board", "calendar"): self.assertIn(shot, shots, notes)
        self.assertIn("COULD BE: ", asked[0][1]); self.assertLess(len(asked[0][0]) / 3.6 * .10e-6, .001)   # what is always sent costs under a tenth of a cent
        done = filmed({**plan, "beats": [b for b in plan["beats"] if b["shot"] in cs.SHOTS]}); self.assertEqual(done.returncode, 0, done.stderr[-900:]); self.assertGreater(int(done.stdout.split()[-1]), 7)

    def test_a_script_is_never_refused(self):
        import tempfile
        import direct, script_plan as sp, settle
        from test_script_plan import NoWiki
        reader = sp.Reader(); text = "At 2 in the morning, someone drained 4,000 coins from an exchange. Within an hour, the thief split the coins across 80 wallets. Behind the account was a company called Alpine. In March 2023, police froze $30 million in one wallet. It is alleged that Ana Ruiz paid them."
        with tempfile.TemporaryDirectory() as temp:
            def haiku(*answers):
                said = iter(answers)
                def send(body):
                    words = next(said, None)
                    if words is None: raise OSError("no answer")
                    return {"usage": {"input_tokens": 1, "output_tokens": 1}, "content": [{"type": "text", "text": words}], "stop_reason": "end_turn"}
                return direct.Haiku(tempfile.mkdtemp(dir=temp), 9, send=send)
            scenes = json.dumps({"scenes": [{"n": 2, "changes": "x", "shot": "burst", "mood": "tense", "case": {"main": {"name": "the thief"}, "count": "80", "cue": "split"}}, {"n": 3, "changes": "x", "shot": "nest", "mood": "cold", "case": {"rows": [{"name": "Binance"}]}}]})
            for asked, by_code, burst in ((None, True, False), (haiku(), True, False), (haiku("nonsense", "nonsense"), True, False), (haiku('{"lines": []}', scenes), False, True)):
                plan, notes = direct.always(text, asked, reader, NoWiki(), {})
                self.assertEqual(" ".join(b["narration"] for b in plan["beats"]), text); self.assertEqual(bool(notes.get("by_code")), by_code)
                self.assertEqual("burst" in [b["shot"] for b in plan["beats"]], burst); done = filmed(plan); self.assertTrue(not done.returncode or "No picture for" in done.stderr, done.stderr[-600:])   # pictures are fetched later
        plan = settle.words(text); self.assertEqual(" ".join(b["narration"] for b in plan["beats"]), text); self.assertEqual(filmed(plan).returncode, 0)

    def test_a_picture_outlives_the_scene_it_was_first_in(self):
        import settle
        beats = [{"id": f"b{i}", "narration": f"The gold was seen {i} times.", "shot": "hero", "transition": "carry", "assets": [{"id": "gold", "cue": "gold", **({"subject": "a bar", "library": "bar"} if i == 1 else {"same_as": "b1/gold"})}]} for i in (1, 2, 3)]
        made = settle.pages({"beats": beats}, {"b1"})["beats"]; self.assertEqual([b["shot"] for b in made], ["document", "hero", "hero"])
        self.assertEqual((made[1]["assets"][0]["library"], made[2]["assets"][0]["same_as"], made[1]["transition"]), ("bar", "b2/gold", "cut")); self.assertEqual(beats[0]["shot"], "hero")
        self.assertEqual(settle.unsafe(["scene 1: three hero scenes in a row; use another kind of shot", "scene 2: a real death is never acted out", "scene 3: the thread \"x\" must be"]), [2])

    def test_a_missing_picture_costs_one_picture(self):
        import settle, script_plan as sp
        A = lambda i, **k: {"id": i, "cue": i, "role": "support", **k}
        beats = [{"id": "b1", "narration": "Coins and a wallet.", "shot": "collage", "act": [{"verb": "take", "from": "wallet", "to": "coins"}], "assets": [A("coins", role="hero", archive="x"), A("wallet", library="w")]}, {"id": "b2", "narration": "The coins again.", "shot": "hero", "assets": [A("coins", same_as="b1/coins")]}, {"id": "b3", "narration": "A map.", "shot": "map", "assets": []}]
        plan, bad = settle.without({"beats": beats}, "NO PICTURE b1/coins: no usable real picture (busy)")
        self.assertEqual((plan["beats"][0]["shot"], [(a["id"], a["role"]) for a in plan["beats"][0]["assets"]], bad), ("hero", [("wallet", "hero")], {"b2"})); self.assertNotIn("act", plan["beats"][0])
        cleared = json.loads((sp.LIBRARY.parents[1] / "cleared.json").read_text()); self.assertEqual({p["archive"] for p in json.loads((sp.HERE / "props.json").read_text())} - set(cleared), set())


if __name__ == "__main__": unittest.main()
