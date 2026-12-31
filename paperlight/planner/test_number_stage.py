import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import number_stage as ns


class Test(unittest.TestCase):
    def test_a_promise_kept_in_part_is_a_tank(self):
        text = "The insurance company promised $500,000, but by March it had paid only $120,000."
        made, wrong = ns.stage(text, "tank", ns.short(text))
        self.assertIsNone(wrong); self.assertEqual((made["goal"], made["rows" if "rows" in made else "steps"][0]["value"]), (500000, 120000))
        for no in ("Lagos paid $500 and Kano paid $200.", "He promised $500 and paid 20 phones.", "They promised $500."): self.assertIsNone(ns.short(no), no)

    def test_an_everyday_phone_is_the_clean_one_on_the_shelf(self):
        import script_plan as sp
        look = sp.Pictures(sp.Reader(), None, 2020, json.loads(sp.LIBRARY.read_text())); say = lambda **s: look.meant_by({"words": "1,900 phones", "sort": "object", **s}, "", "Thieves took 1,900 phones.")
        for s in ({"object": "a stack of mobile phones", "article": "Mobile phone"}, {"object": "", "article": "Mobile phone"}, {"object": "cell phones"}): self.assertEqual(say(**s)["library"], "drawn-ringing-phone", s)
        self.assertIn("box", say(object="a box of mobile phones")["subject"])
        self.assertTrue(sp.MANY.search("File:Mobile Phone Evolution 1992 - 2014.jpg")); self.assertFalse(sp.MANY.search("File:WalletMpegMan.jpg"))

    def test_amounts_and_names_come_from_the_words(self):
        text = "Lagos lost 128 phones, and Kano lost 64 phones."
        made, wrong = ns.stage(text, "jar", {"rows": [{"name": "Lagos", "amount": "128"}, {"name": "Kano", "amount": "64"}]}); self.assertIsNone(wrong)
        self.assertEqual([(q["label"], q["value"]) for q in made["items"]], [("Lagos", 128), ("Kano", 64)])
        self.assertIn("not said", ns.stage(text, "jar", {"rows": [{"name": "Jos", "amount": "64"}]})[1]); self.assertIn("not an amount", ns.stage(text, "jar", {"rows": [{"name": "Kano", "amount": "900"}]})[1])

    def test_different_units_are_never_set_side_by_side(self):
        self.assertIn("side by side", ns.stage("The van cost $900 and drove 40 miles.", "balance", {"rows": [{"name": "van", "amount": "$900"}, {"name": "drove", "amount": "40 miles"}]})[1])

    def test_a_goal_must_be_said(self):
        text = "They raised $120,000 of the $500,000 goal."; self.assertEqual(ns.stage(text, "tank", {"rows": [{"amount": "$120,000"}], "goal": "$500,000"})[0]["goal"], 500000); self.assertIsNone(ns.stage(text, "tank", {"rows": [{"amount": "$120,000"}]})[0])

    def test_weather_and_hour_are_only_what_is_said(self):
        self.assertEqual(ns.setting("It rained all night.", {"weather": "rain", "hour": "night", "light": "noir"}), {"weather": "rain", "hour": "night", "light": "noir"})
        for text in ("He faced a storm of criticism.", "There was no storm."): self.assertEqual(ns.setting(text, {"weather": "storm"}), {})

    def test_every_choice_exists_in_the_engine(self):
        import counters, scenery, settings, tally
        self.assertLessEqual(ns.SHOTS, {*counters.SHOTS, *tally.SHOTS}); self.assertLessEqual(ns.PLACES, set(scenery.PLACES)); self.assertEqual(set(ns.SAID["weather"]), set(settings.WEATHER)); self.assertEqual(set(ns.SAID["hour"]), set(settings.HOURS))
        for k, names in (("light", settings.LIGHTS), ("camera", settings.CAMERA), ("gravity", settings.GRAVITY), ("bounce", settings.BOUNCE), ("pace", settings.PACE)): self.assertLessEqual(ns.LOOKS[k], set(names))

    def test_every_number_scene_is_one_the_engine_films(self):
        import counters, tally
        text = "Lagos lost $120 and Kano lost $64 of the $500 fund, and 7 of 20 people never got theirs."; rows = [{"name": "Lagos", "amount": "$120"}, {"name": "Kano", "amount": "$64"}]; beats = []
        for shot in sorted(ns.SHOTS):
            made, wrong = ns.stage(text, shot, {"title": "never got theirs", "rows": rows, "goal": "$500", "hit": "7", "total": "20"}); self.assertIsNone(wrong, shot); self.assertEqual(made["label"], "Never got theirs"); beats.append({"id": shot, "shot": shot, "narration": text, shot: made})
        counters.check({"beats": beats}); tally.check({"beats": beats})

    def test_nothing_is_sent_without_a_limit_that_covers_it(self):
        import direct
        sent = []; answer = lambda body: sent.append(body) or {"usage": {"input_tokens": 1000, "output_tokens": 1000}, "stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}]}; talk = [{"role": "user", "content": "x"}]
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit): direct.Haiku(d, 0, send=answer).ask("direct", "s", talk)
            self.assertFalse(sent); h = direct.Haiku(d, 1, send=answer); h.ask("direct", "s", talk); h.ask("direct", "s", talk); self.assertEqual(len(sent), 1); self.assertAlmostEqual(h.spent(), .0006)
            with self.assertRaises(SystemExit): direct.Haiku(d, .62, send=answer).ask("direct", "s", [{"role": "user", "content": "y"}])
            self.assertEqual(len(sent), 1)


if __name__ == "__main__": unittest.main()
