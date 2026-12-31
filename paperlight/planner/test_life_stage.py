"""Ordinary stories: who is in them, what they do, and that nothing is staged which the words do not say."""
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1])]
import life_stage as ls

KEY = ["When I was nine, my grandmother gave me a small brass key", "and told me never to lose it.", "She never said what it opened.", "For years it sat in a jar on my window sill.", "The summer she died, I went back to her house by the sea.", "Behind the wardrobe I found a door. The key turned.", "Inside was a box of letters, all of them addressed to me."]
VAN = ["I had two hundred dollars and a van that would not start.", "I drove north for three days, past forests and frozen lakes.", "On the fourth night the engine died on an empty road.", "I looked up, and the whole sky was moving.", "A stranger stopped his truck and handed me a cup of coffee.", "Ten years later, we are married."]
REPORT = ["In March 1990, two men dressed as police officers came to the Isabella Stewart Gardner Museum.", "The men restrained the guards.", "The theft remains unsolved."]
GIVEN = {
    "play": ("The boy gave his dog a bone and laughed.", {"cast": [{"name": "boy", "look": "boy"}, {"name": "dog", "look": "dog"}], "acts": [{"who": "boy", "do": "pet", "to": "dog", "cue": "gave"}, {"who": "boy", "do": "laugh", "cue": "laughed"}]}),
    "journey": ("She rode past the mill and the old church.", {"who": {"look": "woman"}, "by": "bicycle", "stops": [{"label": "the mill", "look": "windmill", "cue": "mill"}, {"label": "the old church", "look": "church", "cue": "church"}]}),
    "together": ("The whole street danced around the tree.", {"people": [{"look": "man"}, {"look": "woman"}, {"look": "girl"}], "middle": {"look": "tree"}, "do": "dance", "end_cue": "tree"}),
    "changed": ("Where the school stood there is now a tower.", {"then": {"label": "the school", "things": ["school"]}, "now": {"label": "a tower", "things": ["building"]}, "cue": "now"}),
    "thoughts": ("He dreamed of the sea and a red boat.", {"who": {"look": "boy"}, "mind": "dream", "things": [{"label": "a red boat", "look": "boat", "cue": "boat"}]}),
    "climb": ("She passed the exam, then the interview, and then she fell.", {"who": {"look": "woman"}, "steps": [{"label": "the exam", "cue": "exam"}, {"label": "the interview", "cue": "interview"}], "fall_cue": "fell"}),
    "heavens": ("The sun went down and the stars came out.", {"skies": [{"what": "sunset", "cue": "down"}, {"what": "stars", "cue": "stars"}], "who": [{"look": "man"}]}),
    "grow": ("The seed became a leaf, and the leaf a tree.", {"what": "tree", "stages": [{"label": "the seed", "cue": "seed"}, {"label": "a tree", "cue": "tree"}]}),
    "rooms": ("Mother slept in the attic and father worked in the kitchen.", {"rooms": [{"label": "the attic", "look": "woman", "do": "sleep", "cue": "attic"}, {"label": "the kitchen", "look": "man", "do": "work", "cue": "kitchen"}]}),
    "unlock": ("He opened the chest and found a map.", {"what": "chest", "inside": {"label": "a map", "look": "map"}, "cue": "found"}),
    "zoom": ("One house in one town in one wide world.", {"levels": [{"label": "one house", "look": "house", "cue": "house"}, {"label": "one wide world", "look": "world", "cue": "world"}]}),
    "small": ("He stood under the great mountain.", {"who": {"look": "boy"}, "against": {"label": "the great mountain", "look": "mountain"}, "cue": "mountain"}),
    "threads": ("Ada met Ben, and then they parted.", {"lives": [{"label": "Ada"}, {"label": "Ben"}], "events": [{"what": "meet", "label": "met", "cue": "met"}, {"what": "part", "label": "parted", "cue": "parted"}]}),
    "album": ("There is my father, and there is my dog.", {"photos": [{"look": "man", "label": "my father", "cue": "father"}, {"look": "dog", "label": "my dog", "cue": "dog"}]}),
    "letter": ('She wrote, "I will wait for you."', {"lines": [{"text": "I will wait for you."}]}),
}


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import script_plan
        r = script_plan.Reader(); cls.nlp, cls.wn = r.nlp, r.wn
        cls.key, cls.van = (ls.Story(t, cls.nlp, cls.wn) for t in (KEY, VAN))

    def first(self, story, i): shot, given = next(iter(ls.scenes(story, i))); made, wrong = ls.stage(story.texts[i], shot, given, story, i); self.assertIsNone(wrong); return shot, made

    def test_every_choice_exists_in_the_engine(self):
        import cutouts, life, scenery, stage, wonders
        self.assertEqual(ls.SHOTS, set(life.SHOTS) | set(wonders.SHOTS)); self.assertEqual(set(ls.SKIES), set(wonders.SKIES)); self.assertLessEqual(set(ls.THINGS), set(cutouts.THINGS)); self.assertLessEqual(ls.INHAND, set(stage.INHAND)); self.assertLessEqual(set(ls.WEARS), set(cutouts.WEARS))
        self.assertLessEqual(ls.PLACES | {k for k, _ in ls.GROUNDS} - {"home"} | set(ls.HABITAT.values()), set(scenery.PLACES)); self.assertLessEqual(set(ls.OBJECTS.values()), set(ls.THINGS)); self.assertLessEqual(set(ls.CREATURES.values()), set(ls.ANIMALS)); self.assertLessEqual(set(ls.JOBS.values()), set(ls.WEARS))

    def test_every_shot_is_one_the_engine_films(self):
        import cases
        self.assertEqual(set(GIVEN), ls.SHOTS); beats = []
        for shot, (text, given) in GIVEN.items(): made, wrong = ls.stage(text, shot, given); self.assertIsNone(wrong, shot); beats.append({"id": shot, "shot": shot, "narration": text, shot: made})
        cases.check({"beats": beats})

    def test_nothing_is_made_up(self):
        text = GIVEN["play"][0]
        for shot, given, why in (("journey", {"who": {"look": "boy"}, "stops": [{"label": "Paris"}]}, "not said"), ("letter", {"lines": [{"text": "Send money"}]}, "not what this scene says"), ("play", {"cast": [{"look": "dragon"}], "acts": []}, "no paper figure"), ("unlock", {"what": "box", "inside": {"label": "bone"}}, "needs a cue"), ("heavens", {"skies": [{"what": "purple"}]}, "needs skies"), ("play", None, "needs \"life\"")):
            made, wrong = ls.stage(text, shot, given); self.assertIsNone(made); self.assertIn(why, wrong)

    def test_the_narrator_grows_up_and_nobody_changes_clothes(self):
        self.assertTrue(self.key.ordinary); self.assertIn(self.key.look_of("I", 0)["look"], ("boy", "girl")); self.assertIn(self.key.look_of("I", 5)["look"], ("man", "woman")); self.assertEqual(self.key.look_of("I", 0)["seed"], self.key.look_of("I", 5)["seed"])
        self.assertEqual(len({a["seed"] % 9 for a in self.key.cast.values()}), len(self.key.cast))

    def test_words_become_deeds(self):
        shot, made = self.first(self.key, 0); act = made["acts"][0]; self.assertEqual((shot, act["who"], act["do"], act["to"], act["with"]), ("play", "grandmother", "give", "I", "key")); self.assertNotIn("key", [q["look"] for q in made["things"]])
        shot, made = self.first(self.key, 1); self.assertEqual((made["acts"][0]["who"], made["acts"][0]["to"]), ("grandmother", "I"))
        self.assertEqual(self.first(self.key, 2)[1]["acts"][0]["do"], "shrug"); self.assertIn("key", [a["who"] for a in self.first(self.key, 5)[1]["acts"]])
        shot, made = self.first(self.key, 6); self.assertEqual((shot, made["what"], made["inside"]["label"]), ("unlock", "door", "Box of letters"))
        self.assertEqual([self.first(self.van, i)[0] for i in range(6)], ["play", "journey", "play", "heavens", "play", "threads"])

    def test_a_death_is_never_played_but_an_engine_may_die(self):
        self.assertIsNotNone(self.key.dies(4)); self.assertLessEqual({s for s, _ in ls.scenes(self.key, 4)}, ls.GENTLE); self.assertIsNone(self.van.dies(2))

    def test_a_title_or_the_next_words_say_who_is_a_man(self):
        baker = ls.Story(["Somebody was stealing bread from the bakery.", "Every morning, one loaf was gone.", "So one night, Mr. Bello hid behind the counter and waited.", "At midnight, the door creaked open. In came a dog.", "An old brown dog, dripping with rain.", "It took one loaf and ran.", "Mr. Bello ran after it, past the market,", "past the church, all the way to the bridge.", "Under the bridge were three hungry puppies.", "Mr. Bello sat down in the rain and laughed.", "The next night, he left the door open."], self.nlp, self.wn)
        baba = ls.Story(["When Baba was seven, he planted a mango seed behind the house.", "Everybody laughed at him.", "So Baba sat beside his tree all night."], self.nlp, self.wn)
        aunt = ls.Story(["Aunt Bello opened the door.", "Aunt Bello laughed and hugged her dog."], self.nlp, self.wn)
        self.assertEqual((baker.cast["bello"]["look"], baba.cast["baba"]["look"], aunt.called("bello")), ("man", "man", "woman"))

    def test_a_report_is_not_acted_out(self):
        story = ls.Story(REPORT, self.nlp, self.wn); self.assertFalse(story.ordinary); self.assertEqual(ls.told(story), "")
        look = type("L", (), {"story": story}); st = type("S", (), {"look": look}); self.assertIsNone(ls.scene_of(st, 2, 0))

    def test_what_lives_in_water_is_seen_in_it(self):
        story = ls.Story(["Every whale sings, but this one sings alone.", "It swims thousands of miles.", "A crowd of people waited for it."], self.nlp, self.wn); self.assertIn(story.ground(1), ("undersea", "sea")); self.assertEqual(story.ground(2), "beach")
        self.assertIn(ls.Story(["I went home.", "My mother watched the lighthouse."], self.nlp, self.wn).ground(1), ls.OUTDOORS)
        self.assertEqual(ls.open_air("home"), "hills"); self.assertEqual(ls.open_air("beach"), "beach")



STORIES = {
    "baker": "In 1987 a baker named Tomas owed the bank forty thousand dollars. He had a wife, two daughters, and an oven that broke every Monday. One winter morning he found a boy asleep in the snow outside his shop. He gave him bread and asked for nothing. Then he picked up the broom.",
    "penguin": "Every winter, the male penguin stands on the ice with a single egg on his feet. The wind blows at a hundred kilometres an hour. He does not eat for four months. His partner is far away, fishing in the dark sea. So he waits.",
    "ants": "Under the garden, a million ants are building a city. Some carry leaves. Some guard the doors. The queen has not seen the sun for twelve years. When rain floods the tunnels, the ants hold on to each other and make a raft with their own bodies.",
}
REPORTS = {
    "bank": "In March 2008 the bank Bear Stearns collapsed. Investors lost billions of dollars. The government arranged a sale to a rival company within one weekend.",
    "coins": "The thief split the coins across 80 wallets within an hour. Then one wallet paid the exchange 290 coins, and police froze the account. Investigators found a phone number that pointed to one person. The thief was last seen in October 2017, and he was charged in 2019.",
}


class Tales(unittest.TestCase):
    """What makes a scene mean what its words mean."""
    @classmethod
    def setUpClass(cls):
        import director, script_plan
        cls.director, cls.reader = director, script_plan.Reader()

    def story(self, *texts): return ls.Story(list(texts), self.reader.nlp, self.reader.wn)
    def play(self, text, st=None, **given): made, wrong = ls.stage(text, "play", given, st, 0); self.assertIsNone(wrong); return made

    def test_a_tale_is_told_from_a_report(self):
        for k, v in STORIES.items(): self.assertTrue(self.director.tale(v, self.reader), k)
        for k, v in REPORTS.items(): self.assertFalse(self.director.tale(v, self.reader), k)

    def test_a_name_comes_before_a_look(self):
        made = self.play("The man picked up the broom.", cast=[{"name": "Tomas", "look": "man"}, {"name": "man", "look": "man"}], acts=[{"who": "man", "do": "take", "with": "broom", "cue": "picked up"}])
        self.assertEqual(made["acts"][0]["who"], "man")

    def test_an_egg_lies_at_the_feet_and_is_never_held_by_a_bird(self):
        made = self.play("He waits with his egg.", cast=[{"name": "penguin", "look": "penguin"}], acts=[{"who": "penguin", "do": "wait", "with": "egg", "cue": "waits"}])
        self.assertEqual((made["acts"][0].get("with"), made["acts"][0]["minds"], [q["look"] for q in made["things"]]), (None, "egg", ["egg"]))

    def carried(self, text, made, before=(), texts=None): ls.carry_on(made, list(before), list(texts or [text]), len(texts or [text]) - 1, text); return made

    def test_whoever_sleeps_sleeps_on(self):
        last = {"shot": "play", "play": {"cast": [{"name": "boy", "look": "boy"}], "things": [], "acts": [{"who": "boy", "do": "sleep"}]}}; lies = lambda: {"cast": [{"name": "wolf", "look": "wolf"}, {"name": "boy", "look": "boy"}], "things": [], "acts": [{"who": "wolf", "do": "lie", "to": "boy"}]}
        self.assertEqual(self.carried("The wolf lay down next to him.", lies(), [last])["cast"][1].get("was"), "sleep")
        self.assertNotIn("was", self.carried("The boy woke beside the wolf.", lies(), [last])["cast"][1])

    def test_children_grow_up_and_the_old_grow_old(self):
        girl = lambda: {"cast": [{"name": "Ada", "look": "girl"}], "things": [], "acts": [{"who": "Ada", "do": "write"}]}; last = {"shot": "play", "play": girl()}
        self.assertEqual(self.carried("When Ada grew up, she wrote a book.", girl(), [last])["cast"][0]["look"], "woman")
        self.assertEqual(self.carried("Thirty years later Ada came back.", girl(), [last])["cast"][0]["look"], "woman")
        self.assertEqual(self.carried("Ada wrote a book.", girl(), [last])["cast"][0]["look"], "girl")
        self.assertEqual(self.carried("Tom grew old.", {"cast": [{"name": "Tom", "look": "man"}], "things": [], "acts": [{"who": "Tom", "do": "sit"}]})["cast"][0]["look"], "old man")

    def test_what_the_words_break_is_broken(self):
        made = self.carried("On the coldest morning the egg cracks.", {"cast": [{"name": "penguin", "look": "penguin"}], "things": [{"name": "egg", "look": "egg"}], "acts": [{"who": "penguin", "do": "look_down"}]})
        self.assertIn(("egg", "break", "cracks"), [(a["who"], a["do"], a.get("cue")) for a in made["acts"]])

    def test_a_bridge_is_crossed(self):
        made = self.carried("Farmers crossed it.", {"cast": [{"name": "farmer", "look": "man"}], "things": [{"name": "bridge", "look": "bridge"}], "acts": [{"who": "farmer", "do": "walk"}]}); self.assertEqual(made["acts"][0]["to"], "bridge")

    def test_nobody_stands_on_the_sea(self):
        who = {"cast": [{"look": "man"}], "acts": [{"do": "wait"}]}; self.assertEqual([ls.dry("sea", who, t) for t in ("The captain waited on the ship.", "She waited by the water.", "He was thrown into the sea.")], ["deck", "beach", "undersea"])
        self.assertEqual(ls.dry("harbor", {"who": {"look": "man"}, "by": "boat"}, "A boat came in."), "sea")

    def test_a_ship_that_breaks_is_seen_from_outside(self):
        made = {"cast": [{"name": "captain", "look": "man"}], "things": [{"name": "boat", "look": "boat"}], "acts": [{"who": "boat", "do": "break"}, {"who": "captain", "do": "shake"}]}
        self.assertEqual(ls.aboard("deck", made), "sea"); self.assertEqual([q["look"] for q in made["cast"]], ["boat"]); self.assertEqual(len(made["acts"]), 1)

    def test_the_example_given_to_the_planner_stands(self):
        texts = [m for m in __import__("re").findall(r"^\s*(?:scene\s*)?\d+[.:)]\s*(.+)$", ls.SHOWN, __import__("re").M | __import__("re").I)]; self.assertGreaterEqual(len(texts), len(ls.ANSWER["scenes"]))
        for s in ls.ANSWER["scenes"]:
            if s["shot"] in GIVEN: made, wrong = ls.stage(texts[s["n"] - 1].split('" ')[0].strip('" '), s["shot"], s["life"], None, 0); self.assertIsNone(wrong, s)

    def test_what_is_planned_can_be_filmed(self):
        import cases
        for text, given in ((k, v) for k, v in (("The mast broke.", {"cast": [{"name": "captain", "look": "man"}], "things": [{"name": "boat", "look": "boat"}], "acts": [{"who": "boat", "do": "break", "cue": "broke"}]}),)):
            made = self.play(text, **given); ls.aboard("deck", made); self.assertTrue(1 <= len(made["cast"]) <= 5)


if __name__ == "__main__": unittest.main()
