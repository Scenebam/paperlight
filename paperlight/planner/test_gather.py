import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import case_stage
import director
import gather
import script_plan as sp

ONE = {   # each of these is one picture, and only one
    "claim": ("The firm reported 9,000 wells. Auditors found only 1,100.", ["9,000", "1,100"]),
    "streams": ("Of the $40 million, $6 million was spent on wells, $11 million on salaries, and $19 million went to a building firm called Corvane.", ["wells", "salaries", "Corvane"]),
    "trial": ("In the first group, 8 of 100 saw it return. In the second group, 80 of 100 did.", ["the first group", "the second group"]),
    "needle": ("The ferry was built to carry 300 passengers. That night it carried 870.", ["built to carry", "That night"]),
    "tape": ("At 9:15 it left the harbour. At 9:40 it turned sharply. Ten minutes later the lights went out. The first boat came at 1:30 in the morning.", ["the lights went out", "The first boat came"]),
    "ruled": ("They ruled out the engine, and they ruled out the steering. That left the weight.", ["the engine", "the steering", "the weight"]),
    "web": ("The founder hired Corvane, Corvane paid a consultant, and the consultant was the founder's brother.", ["Corvane", "consultant"]),
    "sift": ("Researchers screened 12,000 compounds. Only 340 slowed the virus, 12 were safe in mice, and 1 reached patients.", ["compounds", "slowed the virus"]),
    "snowball": ("In January the debt was $2 million. By March it had grown to $9 million, and then it reached $70 million.", ["$2 million", "$70 million"]),
    "reaction": ("The rains failed, so the harvest failed, so prices rose, and so people marched.", ["prices rose"])}


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.reader = sp.Reader()

    def read(self, text): return gather.together(sp.sentences(text), self.reader.nlp, sp.figures)

    def test_what_is_one_picture_stays_one_scene(self):
        self.assertEqual({*ONE}, {*gather.READERS})
        for shot, (text, words) in ONE.items():
            got = self.read("The street was quiet. " + text + " Nobody spoke of it again."); built = [(t, o) for t, o in got if o]; self.assertEqual([(t, o[0]) for t, o in built], [(text, shot)]); self.assertEqual(" ".join(t for t, _ in got), "The street was quiet. " + text + " Nobody spoke of it again.")
            told = json.dumps(built[0][1][1], ensure_ascii=False); [self.assertIn(w, told, shot) for w in words]; made, wrong = case_stage.stage(text, *built[0][1]); self.assertIsNone(wrong)

    def test_what_is_not_certain_is_left_to_the_director(self):
        for text in ("She said she had 3 cats. The neighbours never saw them.", "The firm reported 9,000 wells. Auditors found 40 trucks.", "It is alleged that the mayor paid the broker, the broker paid the judge, and the judge called the mayor.", "In 1986 it opened. In 1991 it closed.",
                     "Of the $10 million, $8 million went to loans and $7 million to houses.", "The lift was built to carry 8 people. That night it carried 5.", "At noon he ate. Before that, at 9:00, he slept.", "12 patients died in the first group and 40 patients died in the second group."):
            self.assertEqual([o for _, o in self.read(text) if o], [], text)

    def test_the_built_scene_is_in_the_film_whatever_the_director_says(self):
        from test_script_plan import NoWiki
        text = "A charity called Bright Wells raised money to dig wells in dry villages. Its yearly report claimed 9,000 wells. Auditors who drove there found only 1,100. In March 2019 the board was warned. Not until November 2021 did anyone call the police. The villages are still waiting for water."; asked = []
        for answer in ('{"scenes": []}', json.dumps({"thread": {"id": "wells"}, "scenes": [{"n": 2, "shot": "counter", "mood": "cold", "ground": "village", "numbers": {"rows": [{"amount": "9,000"}]}}]})):
            made, notes = director.plan(text, {"lines": []}, lambda system, talk: asked.append(talk[-1]["content"]) or answer, self.reader, NoWiki(), {}, rounds=1); plan = made or notes["draft"]; shots = {b["shot"]: b for b in plan["beats"]}
            self.assertEqual(" ".join(b["narration"] for b in plan["beats"]), text); self.assertEqual((shots["claim"]["claim"]["said"]["value"], shots["claim"]["claim"]["real"]["value"]), (9000, 1100)); self.assertEqual([q["label"] for q in shots["tape"]["tape"]["marks"]], ["March 2019", "November 2021"])
        self.assertIn("ALREADY BUILT as claim", asked[0])

    def test_a_small_number_is_not_found_inside_a_large_one(self):
        self.assertEqual(case_stage.at("Of 12,000 compounds, 12 were safe.", "12"), 21)

    def test_a_pronoun_is_told_as_who_it_means(self):
        for text, who in (("Corvane paid a consultant, and the consultant was the founder's brother.", "the founder's brother"), ("The baker met the judge.", None)): self.assertEqual(gather.meant(self.reader.nlp(text)), who)

    def test_who_was_wrong_is_not_crossed_out(self):
        for text, cleared in (("Investigators first blamed the weather, but the sea was flat.", False), ("The guard was cleared.", True), ("The manager was fired.", True)): self.assertEqual(bool(director.CLEARED.search(text)), cleared)


if __name__ == "__main__": unittest.main()
