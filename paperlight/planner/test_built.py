"""python3 test_built.py    what code builds from the grammar of a passage, and how the director is asked again; nothing is sent."""
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import built
import case_stage
import direct
import number_stage
import script_plan as sp

READER = sp.Reader()
TOLD = {
    "gears": "Cheap power led to a building boom, which fuelled a housing bubble.", "tug": "For years, the farmers of the valley fought the owners of the upper dam.", "spread": "The water spread from the reservoir to the market, the school and the hospital.",
    "fork": "The mayor could open the gates or save the bridge.", "layers": "Beneath the dam was a forgotten tunnel.", "press": "Newspapers said the wall would hold.", "ratio": "Engineers found that 3 of 9 gates were stuck.", "calendar": "In March 2011 the rain came.",
    "nest": "Alpine belonged to a company called Harbor.", "seize": "In March 2023, police froze $30 million in one wallet.", "board": "Investigators found a phone number, a plane ticket and a reused password that pointed to one person.", "counter": "At 2 in the morning, someone drained 4,000 coins from an exchange.",
    "flow": "One wallet paid a mixer 290 coins, and the mixer paid a second exchange 289 coins."}


def scenes(text): return list(built.scenes(READER.nlp(text), sp.figures))


class Built(unittest.TestCase):
    def test_what_the_words_say_of_each_other_is_built(self):
        for shot, text in TOLD.items():
            told = dict(scenes(text)); self.assertIn(shot, told, text)
            if shot == "flow": continue
            key = next(iter(told[shot])); record, wrong = (number_stage if key == "numbers" else case_stage).stage(text, shot, {k: v for k, v in told[shot][key].items() if v}); self.assertFalse(wrong, (shot, wrong)); self.assertTrue(record)

    def test_names_and_amounts_are_the_ones_said(self):
        self.assertEqual([r["name"] for r in dict(scenes(TOLD["nest"]))["nest"]["case"]["rows"]], ["Harbor", "Alpine"])
        self.assertEqual([r["name"] for r in dict(scenes(TOLD["spread"]))["spread"]["case"]["rows"]], ["the market", "the school", "the hospital"])
        self.assertEqual(dict(scenes(TOLD["counter"]))["counter"]["numbers"]["rows"], [{"amount": "4,000"}])   # two in the morning is no amount
        self.assertEqual([(m["from"], m["to"], m["amount"]) for m in dict(scenes(TOLD["flow"]))["flow"]["flow"]["moves"]], [("One wallet", "mixer", "290"), ("mixer", "second exchange", "289")])

    def test_what_is_denied_or_alleged_is_not_built(self):
        for text in ("The dam did not cause the flood.", "The company never sued the bank.", "He did not pay the bank $3 million."): self.assertEqual(scenes(text), [], text)
        self.assertEqual([k for k, _ in scenes("Police allegedly froze $30 million.")], ["counter"])   # the amount is shown, what is only alleged is not

    def test_the_film_code_makes_alone_is_more_than_pages(self):
        class Nobody(sp.Wiki):
            def ask(self, *a, **k): raise OSError("offline")
        script = " ".join(TOLD[k] for k in ("tug", "gears", "spread", "ratio", "fork", "layers"))
        plan, notes = direct.always(script, None, READER, Nobody(), json.loads(sp.LIBRARY.read_text())); shots = [b["shot"] for b in plan["beats"]]
        self.assertGreaterEqual(len(set(shots) & {"tug", "gears", "spread", "ratio", "fork", "layers"}), 5, shots)


class Asked(unittest.TestCase):
    def haiku(self, *answers, cents=2.0, **more):
        left = list(answers); self.sent = []; self.waits = []
        def send(body):
            self.sent.append(body); a = left.pop(0)
            if isinstance(a, Exception): raise a
            return {"content": [{"type": "text", "text": a}], "usage": {"input_tokens": 10, "output_tokens": 10}, "stop_reason": "end_turn"}
        return direct.Haiku(tempfile.mkdtemp(), cents, send=send, wait=self.waits.append, **more)

    def test_a_busy_gateway_is_asked_again(self):
        busy = lambda code: urllib.error.HTTPError("x", code, "", {}, None)
        h = self.haiku(busy(429), TimeoutError(), "fine"); self.assertEqual(h.ask("read", "s", [{"role": "user", "content": "q"}]), "fine"); self.assertEqual(self.waits, [3, 9])
        for faults, asked in (([busy(503)] * 3, 3), ([busy(401)], 1)):
            h = self.haiku(*faults)
            with self.assertRaises(SystemExit): h.ask("read", "s", [{"role": "user", "content": "q"}])
            self.assertEqual(len(self.sent), asked)

    def test_the_limit_holds_however_often_it_is_asked(self):
        h = self.haiku(*[TimeoutError()] * 9, cents=.7)   # one reading that fails may have cost up to .45 of a cent
        with self.assertRaisesRegex(SystemExit, "Nothing sent"): h.ask("read", "s", [{"role": "user", "content": "q"}])
        self.assertEqual(len(self.sent), 1); self.assertLessEqual(h.spent(), .007)

    def test_it_stops_when_there_is_no_time(self):
        with self.assertRaisesRegex(SystemExit, "no time"): self.haiku("x", seconds=5).ask("read", "s", [{"role": "user", "content": "q"}])
        self.assertEqual(self.sent, [])

    def test_either_key_opens_a_door_and_the_gateway_goes_first(self):
        mine, gate = {"ANTHROPIC_API_KEY": "k"}, {"NEON_AI_GATEWAY_BASE_URL": "https://g.test/", "NEON_AI_GATEWAY_TOKEN": "t"}
        self.assertEqual(direct.door(mine), ("https://api.anthropic.com/v1/messages", {"x-api-key": "k"}))
        self.assertEqual(direct.door({**mine, **gate}), ("https://g.test/anthropic/v1/messages", {"authorization": "Bearer t"}))
        self.assertIsNone(direct.door({"NEON_AI_GATEWAY_TOKEN": "t"}))


if __name__ == "__main__": unittest.main()
