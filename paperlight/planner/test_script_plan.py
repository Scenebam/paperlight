import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rise_sense
import script_plan as sp

SCRIPT = ("A stolen phone started ringing in a warehouse. Its owner had tracked it there. Police opened nine boxes and found more than eight hundred phones. "
          "To stop anyone tracking them, the gang wrapped the phones in foil. The boxes in the basement said dried goods. "
          "From London, the parcels were bound for Hong Kong. It all came apart because one phone was still ringing.")
BANK = {"plain": {"subject": "one black smartphone seen straight on", "medium": "photo", "era": "today"}, "foil": {"subject": "a smartphone wrapped in crinkled foil", "medium": "photo", "era": "today"},
        "box": {"subject": "an open cardboard box of parts", "medium": "photo", "era": "today"}, "pump": {"subject": "an iron street pump", "medium": "photo", "era": "1800s to 1920s"}}


class NoWiki:
    def lead(self, title): return {"why": "offline"}
    def who(self, *a): return {"why": "offline"}


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.reader = sp.Reader(); cls.plan, cls.notes = sp.plan(SCRIPT, cls.reader, wiki=NoWiki(), library=BANK)

    def test_the_narration_is_the_script(self): self.assertEqual(" ".join(b["narration"] for b in self.plan["beats"]), SCRIPT)

    def test_every_cue_is_spoken(self):
        for b in self.plan["beats"]:
            for x in [*b["assets"], b.get("headline"), *(b.get("route") or {}).get("stops", [])]:
                if x: self.assertIn(x["cue"].lower(), b["narration"].lower())

    def test_the_foil_is_not_given_away_early(self): self.assertNotIn("foil", [a.get("library") for a in self.plan["beats"][0]["assets"]])

    def test_a_label_is_typed_in_its_own_words(self): self.assertIn(["Dried goods"], [a["document"]["lines"] for b in self.plan["beats"] for a in b["assets"] if "document" in a])

    def test_the_ending_comes_back_to_the_start(self): self.assertEqual((self.notes["turns"][-1]["scene"], self.notes["turns"][-1]["against"]), (self.plan["beats"][-1]["id"], "b1"))

    def test_figures(self):
        self.assertEqual([f["display"] for f in sp.figures("In 1954, on 23 September, 1,200 people paid five hundred pounds, or $2.5 million, up 40 per cent.")], ["1,200", "£500", "$2.5 million", "40%"])

    def test_a_loss_keeps_its_minus(self): self.assertEqual(sp.figures("It closed at -$500.")[0]["display"], "-$500")

    def test_only_journeys_that_happened_and_only_real_legs(self):
        def stops(text): b = sp.plan(text, self.reader, NoWiki(), BANK)[0]["beats"][0]; return [s["place"] for s in b.get("route", {}).get("stops", [])]
        self.assertEqual(stops("The parcels did not go from London to Hong Kong."), [])
        self.assertEqual(stops("The shipment travelled from London to Paris without stopping."), ["London", "Paris"])
        self.assertEqual(stops("The parcels went from London to Hong Kong. A van drove from Paris to Berlin."), ["London", "Hong Kong"])

    def test_what_things_do_comes_from_the_words(self):
        def verbs(text): b = sp.plan("The phones were new. " * 3 + text, self.reader, NoWiki(), BANK, True)[0]["beats"][-1]; return [a["verb"] for a in b.get("act", [])]
        self.assertEqual(verbs("One phone was still ringing in the dark on the long table by the door."), ["shake"])
        self.assertEqual(verbs("The phone did not ring in the dark on the long table by the door."), [])

    def test_another_tower_is_another_picture(self):
        class Towers:
            def lead(self, title): return {"file": f"File:{title}.jpg", "title": title, "about": "tower", "year": 1958, "license": "PD"} if title == "Eiffel Tower" else {"why": "offline"}
            def who(self, *a): return {"why": "offline"}
            def cleared(self, file): return True
        text = "In 1958 the engineers went to look at the Eiffel Tower in Paris and measured it for a whole week. Then the Tokyo Tower was built in Japan, and it was painted orange and white for the pilots."
        self.assertFalse(any("same_as" in a for a in sp.plan(text, self.reader, Towers(), BANK)[0]["beats"][-1]["assets"]))

    def test_a_ship_is_she_and_the_king_is_not(self):
        class Two:
            def lead(self, title): return {"file": f"File:{title}.jpg", "title": title, "about": "King from 1594-1632" if "Gustavus" in title else "ship", "year": 1628, "license": "PD"}
            def who(self, *a): return {"why": "offline"}
            def cleared(self, file): return True
        text = "In 1628 Sweden sent the Vasa, a new warship, out to sea. King Gustavus Adolphus had ordered many guns for her, and he wrote letters from Poland every week. She sank in the harbour while the crowds were watching from the shore on a calm day."
        plan = sp.plan(text, self.reader, Two(), BANK, True)[0]; owner = {}
        for b in plan["beats"]:
            for a in b["assets"]: owner[f"{b['id']}/{a['id']}"] = owner.get(a.get("same_as"), a.get("person") or a.get("archive"))
        self.assertIn("Gustavus Adolphus", owner.values())
        last = plan["beats"][-1]; ship = next(a for a in last["assets"] if a["id"] == "she")
        self.assertIn("Vasa", owner[f"{last['id']}/{ship['id']}"]); self.assertEqual([(x["verb"], x["from"]) for x in last["act"]], [("sink", "she")])

    def test_an_upper_amount_is_whole(self):
        text = "It was worth $2.5 million to 3.5 million."; self.assertEqual(sp.sure(text, sp.figures(text)[0]), "$2.5 MILLION TO 3.5 MILLION")

    def test_an_answered_claim_is_the_only_document(self):
        text = "The owners said the Titanic was unsinkable, and they told every newspaper in the city so that spring. Then the Titanic sank, and one survivor said \"we heard the band play\" to the reporters who were waiting."
        for b in sp.plan(text, self.reader, NoWiki(), BANK)[0]["beats"]:
            self.assertLessEqual(sum("document" in a for a in b["assets"]), 1); self.assertFalse(b["shot"] == "document" and "scale" in b)

    def test_a_loss_elsewhere_breaks_no_promise(self):
        doc = self.reader.nlp
        def turn(a, b): return sp.against(doc(b), [("b1", doc(a))])
        self.assertIsNone(turn("The airline promised refunds to its passengers.", "The airline lost a baggage cart in the rain."))
        self.assertEqual(turn("The Titanic was called unsinkable.", "The Titanic hit an iceberg.")["key"], "unsinkable")
        self.assertEqual(turn("They were told the paint was harmless.", "Then their teeth began to fall out.")["key"], "harmless")

    def test_a_ship_is_not_the_bridge_beside_it(self):
        class Bridge:
            def lead(self, title): return {"file": f"File:{title}.jpg", "title": title, "about": "bridge", "year": 1937, "license": "PD"} if title == "Golden Gate Bridge" else {"why": "offline"}
            def who(self, *a): return {"why": "offline"}
            def cleared(self, file): return True
        text = "In 1940 the ship passed the Golden Gate Bridge near San Francisco on a cold grey morning in winter. She sank in the bay the next morning after the storm had grown much worse overnight."
        self.assertFalse(any("same_as" in a for a in sp.plan(text, self.reader, Bridge(), {})[0]["beats"][-1]["assets"]))

    def test_a_joined_number_does_not_stop_the_plan(self):
        self.assertTrue(sp.plan("They met in a quiet house that evening and talked for hours about the plan. Marbury wrote No.10 on the paper and nobody ever asked him why he had done it.", self.reader, NoWiki(), {})[0]["beats"])

    def test_parcels_never_sent_have_no_map(self):
        self.assertNotIn("route", sp.plan("The firm billed its client for the whole job without sending the parcels from London to Paris.", self.reader, NoWiki(), {})[0]["beats"][0])

    def test_she_sank_answers_unsinkable(self):
        doc = self.reader.nlp; self.assertEqual(sp.against(doc("She sank before dawn."), [("b1", doc("The liner was called unsinkable."))])["key"], "unsinkable")

    def test_a_ledger_is_told_only_from_its_rows(self):
        made, notes = sp.plan("date,from,to,amount_usd\n2026-01-02,Ann,Pot,200\n2026-01-02,Ben,Pot,50\n2026-01-03,Pot,Left,150\n2026-01-03,Pot,Right,100\n2026-01-04,Left,Vault,150\n2026-01-05,Right,Vault,100\n2026-01-06,Vault,Ann,40\n")
        self.assertIn("$250 left 2 accounts", made["beats"][0]["narration"]); self.assertTrue(notes["turns"])
        for b in made["beats"]:
            for e in b.get("flow", {}).get("edges", []): self.assertIn(e["cue"], b["narration"])

    def test_payments_only_asked_for_do_not_move(self):
        import money_sense; doc = self.reader.nlp("He refused to send 500 dollars to the bank.")
        self.assertIsNone(money_sense.Trail(sp.figures).scene(doc, lambda t, a: sp.words_at(t, a, 2)))

    def test_a_split_that_meets_again_shares_its_accounts(self):
        beats = sp.plan("In May, 900 people put 2 million dollars into the Harlow Fund that year. Then Harlow Fund moved half of it to an exchange in Dubai and the other half to a second wallet. An hour later, both amounts landed in the same account.", self.reader, NoWiki(), {})[0]["beats"]
        boards = [b["flow"] for b in beats if "flow" in b]; self.assertEqual(len(boards[-1]["edges"]), 2); self.assertEqual({e["from"] for e in boards[-1]["edges"]}, {e["to"] for e in boards[-2]["edges"]})

    def test_a_trip_made_without_luggage_keeps_its_map(self):
        self.assertIn("route", sp.plan("In May the courier drove from London to Paris without bringing any luggage at all.", self.reader, NoWiki(), {})[0]["beats"][0])

    def test_a_ferry_port_is_not_a_ship(self):
        self.assertFalse(sp.a_ship("Port of Dover", "ferry port in England", "The Port of Dover is a ferry port.")); self.assertTrue(sp.a_ship("Ocean Viking", "rescue vessel", ""))

    def test_what_was_believed_is_held_against_what_happened(self):
        doc = self.reader.nlp
        for was, came in (("He said the deposits were locked.", "Then he moved them abroad."), ("The bosses laughed at him.", "Ten years later they were bankrupt."), ("People feared the machines would stop.", "They waited, and nothing happened.")):
            self.assertIsNotNone(sp.gap(doc(came), [("b1", doc(was))], set()), came)
        self.assertIsNone(sp.gap(doc("The train left at nine."), [("b1", doc("The bosses laughed at him."))], set()))

    def test_opposite_words_about_different_things_are_no_turn(self):
        doc = self.reader.nlp; self.assertIsNone(sp.against(doc("She sold the chairs."), [("b1", doc("She borrowed money to buy a machine."))]))

    def test_a_plain_object_never_stands_for_what_was_not_there(self):
        look = sp.Pictures(self.reader, NoWiki(), 2015, {}); doc = self.reader.nlp
        self.assertTrue(look.stands(doc("The doctor waited."), set())); self.assertFalse(look.stands(doc("There was no doctor."), set()))

    def test_a_man_who_breaks_the_law_does_not_break(self):
        import stage_sense; doc = self.reader.nlp("Gandhi had broken the law."); f = {"key": "Gandhi", "at": 0, "thing": None, "asset": {"id": "g", "person": "Mahatma Gandhi"}}
        self.assertEqual(stage_sense.acts(doc, [f], lambda t, a: "x"), [])

    def test_what_sank_does_not_come_back_whole(self):
        self.assertTrue(sp.GONE.search("She sank after a mile.")); self.assertTrue(sp.BACK.search("In 1961 she was lifted from the sea.")); self.assertFalse(sp.BACK.search("About thirty people died."))

    def trail(self, *scenes):
        import money_sense; t = money_sense.Trail(sp.figures, self.reader.nlp); out = []
        for text in scenes:
            b = t.scene(self.reader.nlp(text), lambda x, a: sp.words_at(x, a, 2)); name = {q["id"]: q["label"] for q in b["nodes"]} if b else {}
            out.append([(name[e["from"]], name[e["to"]], e["value"], e.get("unit", "$")) for e in b["edges"]] if b else [])
        return out

    def test_coins_keep_their_own_unit_through_a_swap_and_a_bridge(self):
        swap, split = self.trail("The attacker swapped 4,000 ETH for 10 million USDC. A bridge carried 10 million USDC to another chain.", "Half went into a mixer, and the other half went to an exchange.")
        self.assertEqual([(n, u) for _, _, n, u in swap], [(4000, "ETH"), (10000000, "USDC"), (10000000, "USDC"), (10000000, "USDC")]); self.assertEqual([(b, n) for _, b, n, _ in split], [("Mixer", 5000000), ("Exchange", 5000000)])

    def test_a_stop_is_counted_in_one_coin_and_dollars_carry_no_unit(self):
        import money_sense; t = money_sense.Trail(sp.figures, self.reader.nlp); cue = lambda x, a: sp.words_at(x, a, 2)
        t.scene(self.reader.nlp("The hacker withdrew 700 ETH from the contract."), cue); b = t.scene(self.reader.nlp("The hacker converted 700 ETH to 1.4 million USDT on Uniswap."), cue)
        self.assertEqual({q["unit"] for q in b["nodes"]}, {"ETH"}); self.assertEqual({q["display"] for q in b["nodes"]}, {"700 ETH"}); self.assertEqual([e["display"] for e in b["edges"]], ["700 ETH", "1.4 million USDT"])
        paid = money_sense.Trail(sp.figures, self.reader.nlp).scene(self.reader.nlp("Oakline sent 12 million dollars to a property company."), cue); self.assertFalse(any("unit" in x for x in [*paid["nodes"], *paid["edges"]]))

    def test_an_alleged_payment_is_not_drawn(self): self.assertEqual(self.trail("Prosecutors allege that the founder sent 3 million dollars to his brother."), [[]])

    def test_a_value_is_charted_from_scene_to_scene(self):
        import rise_sense; c = rise_sense.Course(sp.figures); a, b = "In March 2016, the company was valued at 16 billion dollars. In July 2017, it was valued at 20 billion.", "In January 2019, SoftBank put in 2 billion dollars more, at a valuation of 47 billion."
        c.scene(a, sp.sentences(a)); chart = c.scene(b, sp.sentences(b)); self.assertEqual([p["value"] for p in chart["points"]], [16 * 10**9, 20 * 10**9, 47 * 10**9]); self.assertEqual(["cue" in p for p in chart["points"]], [False, False, True])

    def test_one_number_with_no_dates_is_a_figure_that_changes(self):
        import rise_sense; c = rise_sense.Course(sp.figures); a = "The coin fell from 1 dollar to 62 cents, then to 9 cents."; got = c.scene(a, sp.sentences(a))["figure"]
        self.assertEqual([q["value"] for q in got["steps"]], [1, .62, .09]); self.assertTrue(all(q["cue"] in a for q in got["steps"]), got["steps"]); self.assertEqual([q["display"] for q in got["steps"]], ["$1", "62 cents", "9 cents"])

    def test_a_founder_grows_older(self):
        class One:
            def lead(self, title): return {"file": "File:Holmes.jpg", "title": "Elizabeth Holmes", "about": "American former businesswoman (born 1984)", "year": 2013, "license": "PD"} if "Holmes" in title else {"why": "none"}
            def who(self, *a): return {"why": "offline"}
            def cleared(self, file): return True
        text = "In 2003, Elizabeth Holmes left her university and founded a company that would test blood in a new way. In 2004, Elizabeth Holmes hired her first engineers and rented a small basement near the campus. In 2015, Elizabeth Holmes stood in front of the cameras and defended the machine she had promised."
        faces = [a for b in sp.plan(text, self.reader, One(), {})[0]["beats"] for a in b["assets"] if a.get("person") or a.get("same_as")]
        self.assertEqual([a.get("when") or a["same_as"][:2] for a in faces], ["2003", "b1", "2015"])
        faces = lambda text: [a for b in sp.plan(text, self.reader, One(), {})[0]["beats"] for a in b["assets"] if a.get("person") or a.get("same_as")]
        self.assertEqual([a.get("when") for a in faces("Elizabeth Holmes left her university and founded a company that would test blood in a new way. In 2015, Elizabeth Holmes stood in front of the cameras and defended the machine she had promised.")], [None, "2015"])
        self.assertEqual(faces("The company opened in 2003 with very little money, and in 2015 Elizabeth Holmes stood before the cameras to defend it.")[0]["when"], "2015")
        for said in ("On 12 May 2015 investigators interviewed", "In 2015 2000 workers met"): self.assertEqual(faces(f"The company opened in 2003 with very little money and a rented room. {said} Elizabeth Holmes about it.")[0]["when"], "2015", said)

    def test_only_what_is_said_outright_moves(self):
        import stage_sense
        nlp = self.reader.nlp; one = lambda key, at, **k: [{"key": key, "pic": key, "at": at, "asset": {"id": key, **k}, "thing": None, "shows": ""}]; cue = lambda text, at: text[at:].split()[0]
        for text, moves in (("She did not start to walk.", []), ("She started to walk.", ["walk"])): self.assertEqual([a["verb"] for a in stage_sense.acts(nlp(text), one("she", 0, person="Ann Lee"), cue)], moves, text)
        for text, moves in (("The account was a demo.", ["cross_out"]), ("Priya thought the account was a demo.", []), ("The account could be fake.", [])):
            self.assertEqual([a["verb"] for a in stage_sense.acts(nlp(text), [{**one("account", text.index("account"))[0], "stands": True}], cue)], moves, text)
        t = "Zippa filed for bankruptcy."; self.assertFalse(stage_sense.fell_to(nlp(t), len(t) - 2, "Adam Neumann", t)); self.assertTrue(stage_sense.fell_to(nlp(t), len(t) - 2, "Adam Neumann", "Neumann founded Zippa. " + t))
        t = "A volunteer drove past the site, where a van stood."; self.assertFalse(stage_sense.does_it(nlp("A volunteer drove home. The van stood still."), 14, "van"))

    def test_only_those_said_to_be_locked_up_are_in_handcuffs(self):
        pic = lambda who: {"era": "today", "medium": "photo", "subject": f"three {who} seen from behind with hands cuffed"}
        look = sp.Pictures(self.reader, NoWiki(), 2024, {"m": pic("men")})
        for text, shown in (("Three men are now in prison.", True), ("3 men were later jailed.", True), ("Three men are currently in prison.", True), ("Three men are presently in prison.", True), ("Three men were nearly arrested.", False), ("Three men testified after the boss was arrested.", False), ("Three women were jailed.", False), ("Three men were not arrested.", False)): self.assertEqual(bool(look.cuffed(text)), shown, text)

    def test_a_hand_holding_a_phone_is_not_the_phone(self):
        look = sp.Pictures(self.reader, NoWiki(), 2024, {"h": {"era": "today", "medium": "engraving", "subject": "a hand holding up a black smartphone, its back to us, close up"}}); look.told = set()
        self.assertIsNone(look.shelf({"head": "phone", "agent": False, "plural": False}, set())); self.assertEqual(look.read("a hand drill on a bench")[0], "drill")

    def test_an_alleged_act_is_not_acted_out(self):
        art = {"w": {"era": "today", "medium": "photo", "subject": "a thief on a bicycle", "does": ["flee", "ride"], "who": ["thief"], "with": []}}
        for b in sp.plan("Prosecutors allege that the money was moved. The thief fled at night.", self.reader, NoWiki(), art)[0]["beats"]: self.assertFalse([a for a in b["assets"] if a.get("library") == "w"])

    def test_a_computer_that_booted_wore_no_boots(self):
        def shown(text): look = sp.Pictures(self.reader, NoWiki(), 2000, {}); return [p["subject"] for _, t, p, _ in look.stands(self.reader.nlp(text), set())]
        self.assertTrue([s for s in shown("He hammered the door shut.") if "hammer" in s]); self.assertTrue([s for s in shown("They nailed the door shut.") if "nail" in s]); self.assertFalse(shown("There was a sign.")); self.assertTrue([s for s in shown("They nailed the siding in place.") if "nail" in s]); self.assertFalse(shown("Neither of them had an office.")); self.assertFalse(shown("The rivets shot out like bullets.")); self.assertFalse([s for s in shown("The company axed 300 jobs.") if "axe" in s])
        self.assertFalse([s for s in shown("The pilot nailed the landing.") if "nail" in s]); self.assertFalse(any(l for _, t, _, l in sp.Pictures(self.reader, NoWiki(), 2000, {}).stands(self.reader.nlp("They nailed the door shut."), set()) if t.lower_ == "nailed"))
        self.assertFalse([s for s in shown("The computer booted slowly.") if "boots" in s]); self.assertTrue([s for s in shown("He left his boots by the door.") if "boots" in s])

    def test_a_crowd_is_shown_only_when_there_was_one(self):
        art = {"line": {"era": "today", "medium": "engraving", "subject": "a long line of people", "does": ["queue", "withdraw", "rush"], "who": ["customer"], "with": [], "place": "bank", "many": True}, "room": {"era": "today", "medium": "engraving", "subject": "a man before a room", "does": ["pitch", "tell", "promise"], "who": ["investor"], "with": [], "place": "office", "many": True}}
        look = sp.Pictures(self.reader, NoWiki(), 2024, art); shown = lambda said: [a["library"] for _, a in look.crowd(self.reader.nlp(said))]
        for said in ("Customers rushed to withdraw their money.", "Investors asked to withdraw their savings."): self.assertIn("line", shown(said), said)
        for said in ("The hacker withdrew 700 ETH.", "Water rushed in through the ports.", "Customers did not withdraw their money.", "Customers could withdraw their money.", "Investors withdrew their support."): self.assertEqual(shown(said), [], said)
        self.assertEqual(shown("She told investors it would be bigger than Bitcoin."), ["room"])
        for said in ("She told investors that the price had crashed.", "He told him to hurry.", "He told his friends he could not lose."): self.assertEqual(shown(said), [], said)
        art["line"]["place"] = "hall"; self.assertEqual(shown("Customers rushed to withdraw their money."), [], "a line in a hall is not a run on a bank")
        self.assertEqual([a for _, a in sp.Pictures(self.reader, NoWiki(), 1912, art).crowd(self.reader.nlp("Customers rushed to withdraw their money."))], [])

    def test_a_court_is_shown_only_for_what_was_decided(self):
        look = sp.Pictures(self.reader, NoWiki(), 2024, {"room": {"era": "today", "medium": "engraving", "subject": "three judges", "does": ["convict", "sentence", "try"], "who": ["judge"], "with": [], "place": "court"}, "gavel": {"era": "today", "medium": "photo", "subject": "a gavel", "does": ["convict", "sentence"], "who": [], "with": [], "place": "court"}})
        for said, shown in (("A court sentenced him to six years.", 2), ("A jury found Holmes guilty of fraud.", 2), ("A jury found him not guilty.", 0), ("The court did not convict him.", 0), ("He could be sentenced to ten years.", 0), ("Everyone tried to leave the court.", 0), ("He was charged with fraud.", 0), ("The jury found no evidence that he was guilty.", 0), ("The jury found that he was guilty.", 2), ("Prosecutors managed to convict the dealer.", 2), ("The jury, which heard that others were guilty, found him guilty.", 2), ("The judge will sentence him next week.", 0), ("He is going to be sentenced by the court.", 0)):
            self.assertEqual(len(list(look.court(self.reader.nlp(said)))), shown, said)

    def test_a_verdict_with_a_count_has_one_hero(self):
        art = {"room": {"era": "today", "medium": "engraving", "subject": "three judges", "does": ["convict"], "who": ["judge"], "with": [], "place": "court"}, "phones": {"era": "today", "medium": "photo", "subject": "a smartphone", "does": [], "who": [], "with": []}}
        b = sp.plan("In 2024 the court convicted the dealer over 800 phones.", self.reader, NoWiki(), art)[0]["beats"][0]
        self.assertEqual((b["shot"], len(b["assets"]), sum(a["role"] == "hero" for a in b["assets"])), ("multiply", 2, 1), b)

    def test_a_named_bridge_may_be_shown(self):
        for script, ok in (("In 1940 the Tacoma Bridge opened.", True), ("In 1940 Tacoma was a quiet town.", False)): self.assertEqual(sp.tells("File:Tacoma Bridge 1940.jpg", script, script, 1940), ok, script)

    def test_the_wreckage_waits_for_the_wreck(self):
        script = "In January 1919 a tank stood in Boston. People complained. A wave knocked down a firehouse in Boston."; name = "File:Boston 1919 molasses disaster.jpg"
        self.assertFalse(sp.tells("File:Boston Daily Globe Jan. 16, 1919.png", "People complained in Boston.", script, 1919, "People complained in Boston."))
        dated = "On 15 January 1919 a wave knocked down a firehouse in Boston."
        for paper, ok in (("File:Boston Daily Globe Jan. 10, 1919.png", True), ("File:Boston Daily Globe Jan. 16, 1919.png", False)): self.assertEqual(sp.tells(paper, "People complained in Boston.", dated, 1919, "People complained in Boston."), ok, paper)
        for told, paper in (("An inquiry on 5 March 1919 found that a wave knocked down a firehouse in Boston on 15 January 1919.", "Feb. 1, 1919"), ("In January 1920 people in Boston mourned. On 15 December 1919 a wave had knocked down a firehouse in Boston.", "Jan. 2, 1920"), ("An inquiry on 5 March 1919 found that a wave knocked down a firehouse in Boston on 15 January.", "Feb. 1, 1919")):
            self.assertFalse(sp.tells(f"File:Boston Daily Globe {paper}.png", "People complained in Boston.", told, 1919, "People complained in Boston."), told)
        self.assertFalse(sp.tells(name, "People complained in Boston.", script, 1919, "In January 1919 a tank stood in Boston. People complained.")); self.assertTrue(sp.tells(name, "A wave knocked down a firehouse in Boston.", script, 1919, script))

    def test_what_is_seen_beside_a_payment_gets_its_own_scene(self):
        told = "By December she had paid back 540 dollars. In January, two men came to her door and took the sewing machine."
        self.assertEqual(len(sp.plan(told, self.reader, NoWiki(), {})[0]["beats"]), 1)   # too few words to be cut twice
        beats = sp.plan(told + " Nobody in the village said a word about it for the rest of that long winter, and nobody ever came back to ask her how she was.", self.reader, NoWiki(), {})[0]["beats"]
        self.assertEqual(len(beats), 3); self.assertTrue(any("sewing" in a.get("subject", "") for a in beats[1]["assets"]), beats[1])

    def test_a_loss_that_grows_is_one_chart(self):
        beats = sp.plan("In 2006, Tomas lost 80,000 euros on a single bet, and he was afraid to tell his boss about it. By June, the hidden account held a loss of 9 million euros, and he went on betting every night.", self.reader, NoWiki(), {})[0]["beats"]
        self.assertEqual([p["value"] for p in beats[-1]["trend"]["points"]], [80000, 9000000])

    def test_the_wallet_opens_as_the_word_has_it(self):
        art = {"dpla-leather-strap-wallet": {"era": "today", "medium": "photo", "subject": "a tan leather wallet", "outcomes": {"full": ["a"], "spent": ["a", "b"], "empty": ["b"]}}}; look = sp.Pictures(self.reader, NoWiki(), 2024, art); look.told = set(); prop = {"subject": "a wallet full of notes"}
        for word, poses in (("pay", ["a", "b"]), ("owe", ["b"]), ("money", ["a"])): self.assertEqual(look.purse(word, prop)["poses"], poses)
        look.told = {"token"}; self.assertIsNone(look.purse("pay", prop))

    def test_a_broken_plate_is_only_for_one_that_broke(self):
        look = sp.Pictures(self.reader, NoWiki(), 2000, {}); seen = lambda said: any("plate" in p["subject"] for _, t, p, _ in look.stands(self.reader.nlp(said), set()))
        for said, ok in (("The plate shattered.", True), ("She smashed the plate.", True), ("The plate shattered the window.", False), ("She set a clean plate on the table.", False), ("The plate did not break.", False)): self.assertEqual(seen(said), ok, said)

    def test_the_first_amount_opens_the_chart(self):
        beats = sp.plan("In 2004, the company was valued at 30 million dollars, and nobody outside the office had heard of it yet. By 2014, the company was valued at 9 billion dollars, and everybody wanted to hear the founder speak.", self.reader, NoWiki(), {})[0]["beats"]
        self.assertEqual([[p["value"] for p in b.get("trend", {}).get("points", [])] for b in beats], [[30e6], [30e6, 9e9]])

    def test_two_losses_and_a_share_price_stay_apart(self):
        got = lambda *lines: [c and [p["value"] for p in c.get("points") or c["figure"]["steps"]] for course in [rise_sense.Course(sp.figures)] for c in [course.scene(l, [l]) for l in lines]]
        self.assertEqual(got("In 2006, Alpha Fund lost 5 million dollars.", "In 2007, Beta Fund lost 9 million dollars."), [None, None])
        self.assertEqual(got("In 2006, Alpha Fund lost 5 million dollars.", "In 2007, Alpha Fund lost 9 million dollars."), [None, [5e6, 9e6]])
        self.assertEqual(got("In 2005, the share price was 9 dollars.", "In 2006, the fund lost 5 million dollars and its shares fell to 3 dollars."), [None, [9, 3]])

    def test_hands_reach_in_only_for_strangers(self):
        hand = {"hand-held-out": {"era": "today", "medium": "engraving", "subject": "a hand held out", "does": ["offer"], "who": ["person"], "with": []}}
        acts = lambda said: [a["verb"] for b in sp.plan(said, self.reader, NoWiki(), hand)[0]["beats"] for a in b.get("act", [])]
        self.assertEqual(acts("In 2020, two men came to her door and took the sewing machine."), ["take"]); self.assertEqual(acts("In 2020, he took the sewing machine."), [])

    def test_a_ship_that_leaves_something_stays(self):
        import stage_sense
        for said, ok in (("The ship was called Vasa. She left the harbour.", True), ("The ship was called Vasa. She left an oil slick without moving.", False)):
            at = said.index("She"); found = [{"key": "she", "at": at, "asset": {"id": "she", "kind": "cutout"}, "shows": "a ship"}]
            self.assertEqual([a["verb"] for a in stage_sense.acts(self.reader.nlp(said), found, lambda text, i: text[i:i + 4])], ["drive"] if ok else [], said)

    def test_what_was_paid_is_not_a_price_and_a_new_coin_starts_nothing(self):
        course = rise_sense.Course(sp.figures); course.scene("In 2005, the share price was 9 dollars.", ["In 2005, the share price was 9 dollars."])
        line = "In 2006, the fund lost 5 million dollars, its shares fell to 3 dollars, and it paid a fine of 2 million dollars."
        self.assertEqual([p["value"] for p in course.scene(line, [line])["points"]], [9, 3])
        course = rise_sense.Course(sp.figures); course.scene("In 2005, the coin was worth 9 dollars.", ["In 2005, the coin was worth 9 dollars."]); line = "In 2006, the fund lost 5 million dollars, spent months in court, and the coin fell to 3 dollars."
        self.assertEqual([p["value"] for p in course.scene(line, [line])["points"]], [9, 3])
        for line in ("In 2006, the fund lost 5 million dollars, the coin fell to 3 dollars, and it paid a bitcoin exchange 2 million dollars.", "In 2006, the fund lost 5 million dollars, and investors spent months selling stock before the share price fell to 3 dollars.", "In 2006, the fund lost 5 million dollars, and its share price fell to the level early buyers paid of 3 dollars."):
            course = rise_sense.Course(sp.figures); course.scene("In 2005, the share price was 9 dollars.", ["In 2005, the share price was 9 dollars."])
            self.assertEqual([p["value"] for p in course.scene(line, [line])["points"]], [9, 3])
        course = rise_sense.Course(sp.figures); course.scene("In 2005, the company was valued at $9 million.", ["In 2005, the company was valued at $9 million."]); course.scene("In 2006, the company was valued at £7 million.", ["In 2006, the company was valued at £7 million."])
        self.assertIsNone(course.alone)

    def test_what_was_bought_carries_one_price_line(self):
        course = rise_sense.Course(sp.figures); lines = ["In 1979, two brothers began buying huge amounts of raw copper.", "Within a year they had a third of it, driving the price from $6 an ounce to nearly $50 in January 1980.", "On March 27, 1980, copper crashed to $10.80, triggering a $100 million margin call.", "On March 28, 1980, sales fell to $3."]
        drawn = [course.scene(x, [x]) for x in lines]
        self.assertEqual([(p["when"], p["value"]) for p in drawn[1]["points"]], [("1979", 6), ("January 1980", 50)]); self.assertEqual([p["value"] for p in drawn[2]["points"]], [6, 50, 10.8]); self.assertEqual(drawn[2]["turn"], 2); self.assertIsNone(drawn[3])

    def test_a_loss_does_not_open_a_valuation_chart(self):
        beats = sp.plan("In 2004, Alpha Fund lost 30 million dollars, and nobody outside the office had heard of it yet. In 2004, the company was valued at 30 million dollars. By 2014, the company was valued at 9 billion dollars, and everybody wanted to hear the founder speak.", self.reader, NoWiki(), {})[0]["beats"]
        self.assertNotIn("trend", beats[0])

    def test_an_unlisted_verb_moves_by_the_kind_of_action_it_is(self):
        import stage_sense
        self.assertEqual([(stage_sense.deed(v) or [None])[0] for v in ("swap", "scatter", "release", "withdraw", "strip", "migrate", "think", "go")], ["pass", "part", "part", "walk", "take", "walk", None, None])
        doc = self.reader.nlp("The truck returned to the yard and the price returned to normal."); self.assertEqual([stage_sense.goes(t) for t in doc if t.lower_ in ("truck", "price")], ["drive", None])

    def test_an_attempted_sale_crosses_nothing_out(self):
        import stage_sense
        for said, ok in (("She sold the piano.", True), ("She tried to sell the piano.", False), ("She offered to sell the piano.", False)):
            found = [{"key": "piano", "at": said.index("piano"), "asset": {"id": "piano", "kind": "cutout"}, "shows": "a piano"}]
            self.assertEqual([a["verb"] for a in stage_sense.acts(self.reader.nlp(said), found, lambda text, i: text[i:i + 4])], ["cross_out"] if ok else [], said)

    def test_a_named_cargo_ship_is_shown_whatever_else_sails(self):
        look = sp.Pictures(self.reader, None, 2010, {}); look.told = {"deck"}
        shows = lambda said: [p["subject"] for _, _, p, _ in look.stands(self.reader.nlp(said), set())]
        self.assertIn("a loaded cargo ship", shows("The cargo ship left at dawn.")); self.assertNotIn("a loaded cargo ship", shows("The ship left at dawn."))

    def test_a_date_is_not_a_payer(self):
        import money_sense
        trail = money_sense.Trail(sp.figures, self.reader.nlp); trail.called(self.reader.nlp("A company called Next Step opened in 2019.")); self.assertEqual(trail.names["company"], "Next Step")
        trail = money_sense.Trail(sp.figures, self.reader.nlp); trail.called(self.reader.nlp("Last Christmas, the exchange paid 5 million dollars to a broker.")); self.assertNotIn("exchange", trail.names)
        flow = sp.plan("The exchange froze 20,000 SOL. In July, the team returned 20,000 SOL to users.", self.reader, NoWiki(), {})[0]["beats"][0]["flow"]
        self.assertEqual([q["label"] for q in flow["nodes"]], ["Team", "Users"])

    def test_books_are_opened_and_accounts_applied_for(self):
        art = {"form": {"era": "today", "medium": "engraving", "subject": "a pair of hands filling in a form", "moves": ["starting", "all the way"], "does": ["open", "apply"], "who": ["trader", "customer"], "with": ["form", "account"]}, "book": {"era": "today", "medium": "engraving", "subject": "a hand opening an account book", "moves": ["halfway", "open"], "does": ["open", "examine"], "who": ["liquidator", "auditor"], "with": ["ledger", "book", "accounts"]}}
        look = sp.Pictures(self.reader, NoWiki(), 2024, art); got = lambda said: [(a["library"], a.get("poses"), a.get("poses_play")) for _, a in look.doing(self.reader.nlp(said), False)]
        self.assertEqual(got("The liquidators opened the books."), [("book", ["halfway", "open"], "once")]); self.assertEqual(got("The liquidator opened an account book."), [("book", ["halfway", "open"], "once")]); self.assertEqual(got("The trader opened an account."), [("form", None, None)])
        for said in ("The trader opened the door.", "The customer opened a shop.", "The auditor examined the tank.", "Daniel opened an account."): self.assertEqual(got(said), [], said)

    def test_time_spent_is_not_money(self):
        def shown(text): look = sp.Pictures(self.reader, NoWiki(), 2024, {}); return [p["subject"] for _, t, p, _ in look.stands(self.reader.nlp(text), set()) if t.lemma_ == "spend"]
        for span in ("afternoon", "summer", "weekend", "two days"): self.assertFalse(shown(f"They spent the {span} together."), span)
        self.assertTrue(shown("They spent the money."))

    def test_a_picture_not_laid_marks_nothing(self):
        for text in ("Police say he broke the wallet. The wallet was lost and gone. He spent the money.", "He was charged with theft. The money was lost. The money was spent."): self.assertTrue(sp.plan(text, self.reader, NoWiki(), {})[0]["beats"])

    def test_a_stranger_is_shown_doing_it_but_never_for_somebody_named(self):
        look = sp.Pictures(self.reader, NoWiki(), 2024, {"w": {"era": "today", "medium": "photo", "subject": "a person at a desk", "does": ["count"], "who": ["clerk"], "with": ["cash", "money"]}})
        for said, named, shown in (("A clerk counted the money.", False, 1), ("They counted the money.", False, 1), ("Anna Reed counted the money.", True, 0), ("He counted the money.", True, 0), ("Nobody says the clerk could count the money.", False, 0), ("The clerk did not count the money.", False, 0), ("They counted the votes.", False, 0), ("The clerks stopped counting the money.", False, 0), ("The clerk failed to count the money.", False, 0), ("The clerks began counting the money.", False, 1), ("A clerk called Anna Reed counted the money.", False, 0), ("A clerk known as Anna Reed counted the money.", False, 0), ("A clerk at Lehman Brothers counted the money.", False, 1)):
            self.assertEqual(len(list(look.doing(self.reader.nlp(said), named))), shown, said)

    def test_fetching_a_phone_is_not_a_price(self):
        look = sp.Pictures(self.reader, NoWiki(), 2024, {"t": {"era": "today", "medium": "photo", "subject": "a trader inspecting a smartphone"}}); things = [{"head": "phone", "agent": False}]
        self.assertTrue(look.dealer(self.reader.nlp("A phone could fetch five thousand pounds."), things)); self.assertIsNone(look.dealer(self.reader.nlp("She fetched a phone to call for help."), things)); self.assertIsNone(look.dealer(self.reader.nlp("She fetched a phone worth five thousand pounds."), things))
        self.assertIsNone(look.dealer(self.reader.nlp("She fetched the phone because he owed her five thousand pounds."), things)); self.assertTrue(look.dealer(self.reader.nlp("Each phone sells for 2 ETH."), things))
        for said in ("They bought phones and sold 500 shares.", "They bought phones and sold shares for 900 dollars."): self.assertIsNone(look.dealer(self.reader.nlp(said), things), said)
        self.assertTrue(look.dealer(self.reader.nlp("Each phone sells for, according to the police in London, five thousand pounds."), things))

    def test_a_label_names_its_box_and_leaves_what_is_beside_it(self):
        pics = {k: {"era": "today", "medium": "photo", "subject": f"a {k} seen from above"} for k in ("phone", "note", "table", "box")}
        def ids(text): return [a["id"] for b in sp.plan(text, self.reader, NoWiki(), pics)[0]["beats"] for a in b["assets"]]
        self.assertIn("phone", ids("The phone was on the table. The note beside the phone read keep refrigerated."))
        said = ids("Beside the phone on the table lay a record of every call that he had made that week."); self.assertEqual(len(said), len(set(said)))

    def test_a_price_police_quote_accuses_nobody(self):
        import rise_sense
        self.assertIsNone(rise_sense.standing("In China, police say it could fetch five thousand."))
        self.assertEqual(rise_sense.standing("Police say he stole phones worth 5,000 pounds."), "alleged")

    def test_the_phone_story_has_its_people(self):
        text = "Thieves on bikes snatched the phones. A buyer collected them from across London. Three men are now in prison."; library = sp.json.loads(sp.LIBRARY.read_text()) if sp.LIBRARY.exists() else None
        if not library: self.skipTest("the picture library is not in this checkout")
        shown = [a.get("library") for b in sp.plan(text, self.reader, NoWiki(), library)[0]["beats"] for a in b["assets"]]
        self.assertTrue(any(k and "phone" in library[k]["subject"] for k in shown), shown)
        for k in ("crypto-influencer", "crypto-scam-victim"): self.assertNotIn(k, shown)   # holding a phone does not make somebody a thief or a buyer
        men = {**library, "three-men": {"subject": "three men seen from behind walking away with their hands cuffed", "medium": "engraving", "era": "today", "files": [], "who": ["prisoner"], "does": []}}
        self.assertIn("three-men", str(sp.plan(text, self.reader, NoWiki(), men)[0]))

    def test_a_likeness_is_not_a_thing(self):
        self.assertEqual([t["head"] for t in self.reader.things(self.reader.nlp("The tank was as tall as a five-storey building."))], ["tank"])

    def test_what_is_not_so_does_not_move(self):
        import stage_sense
        nlp = self.reader.nlp
        for text, word, yes in (("The trading firm lost it all.", "trading", False), ("He traded all night.", "traded", True)):
            self.assertEqual(stage_sense.happens(nlp(text), text.index(word)), yes, text)
        for text, yes in (("Adam Neumann was the founder, and he resigned.", True), ("The lawyer for Neumann resigned.", False), ("Neumann resigned.", True)):
            self.assertEqual(stage_sense.fell_to(nlp(text), text.index("resigned"), "Adam Neumann"), yes, text)

    def test_review_cases(self):
        import money_sense, rise_sense
        self.assertTrue(sp.plan("In 2019 the police took him from his house in the early morning. A year later the jury acquitted him of every count and he walked out.", self.reader, NoWiki(), {})[0]["beats"])
        self.assertEqual(sp.figures("The wallet sent 2000 ETH away.")[0]["display"], "2,000 ETH"); self.assertEqual(sp.figures("It began in 2000 when prices rose."), [])
        lead = lambda t: money_sense.story(money_sense.rows(t))[0]["beats"]; head = "date,from,to,amount_usd,status\n"
        self.assertIn("$100 left Ann", lead(head + "2026-01-02 15:00,Mid,End,100,ok\n2026-01-02 09:00,Ann,Mid,100,ok\n")[0]["narration"])
        told = lead(head + "2026-01-02,Ann,Mid,100,ok\n2026-01-03,Mid,End,100,ok\n2026-01-04,Mid,End,900,failed\n"); self.assertIn("1 more is marked", told[0]["narration"]); self.assertNotIn("900", str(told))
        self.assertEqual(money_sense.rows('[{"from":"a","to":"b","amount":0.0000001,"asset":"BTC"}]')[0]["n"], 1e-7)
        self.assertFalse(money_sense.rows("date,from,to,amount_usd,memo,status\n2026-01-01,A,B,10,Pending,completed\n2026-01-02,B,C,10,Rent,completed\n")[0]["failed"])
        self.assertIn("0.000000001 ETH", lead('[{"from":"a","to":"b","amount":0.000000001,"asset":"ETH"}]')[0]["narration"])
        hops = [("A", "B0"), ("A", "C0")] + [(f"{s}{i}", f"{s}{i + 1}") for i in range(40) for s in "BC" for _ in "xy"] + [("B40", "Z"), ("C40", "Z")]
        self.assertIn("met again at Z", str(lead("from,to,amount_usd\n" + "".join(f"{a},{b},5\n" for a, b in hops))))
        apart = lead(head + "2026-01-01,A,B,10,ok\n2026-01-01,C,D,20,ok\n2026-01-03,B,E,10,ok\n2026-01-03,D,E,20,ok\n"); self.assertNotRegex(apart[-1]["narration"], r"again|parted|met")
        c = rise_sense.Course(sp.figures); s = "In 2015, Alder was valued at 2 billion dollars. In 2019, Birch was valued at 9 billion dollars."
        self.assertIsNone(c.scene(s, sp.sentences(s))); s = "In 2021, Birch was valued at 1 billion dollars."; self.assertEqual([p["value"] for p in c.scene(s, [s])["points"]], [9e9, 1e9])

    def test_a_charge_is_not_a_conviction(self):
        from rise_sense import standing
        self.assertEqual([standing(s) for s in ("Police have charged the founder.", "She pleaded not guilty.", "A jury found her guilty.", "Prosecutors allege he knew.")], ["charged", "denied", "convicted", "alleged"])

    def test_a_ledger_never_adds_two_coins_together(self):
        import money_sense; text = money_sense.story(money_sense.rows("from,to,amount,token\nVault,Wallet,9,ETH\nWallet,Pool,9,ETH\nPool,Wallet,200,USDC\n"))[0]
        self.assertIn("sent 9 ETH to Pool and got 200 USDC back", " ".join(b["narration"] for b in text["beats"]))

    def test_no_is_an_answer(self):
        self.assertEqual(len(sp.sentences("Did it go to Paris? No. The van went from Rome to Milan.")), 3)
        self.assertEqual(sp.sentences("They met at No. 10 that night.")[0], "They met at No. 10 that night.")

    def test_an_answered_claim_does_not_hide_another(self):
        doc = self.reader.nlp; told = [("b1", doc("The Titanic was called unsinkable.")), ("b2", doc("The vault was called foolproof."))]
        self.assertEqual(sp.against(doc("The vault failed."), told, {"The Titanic was called unsinkable."})["key"], "foolproof")
        self.assertIsNone(sp.against(doc("The lid broke."), [("b1", doc("The lid fitted perfectly."))]))

    def test_whatever_comes_back_was_there_before(self):
        there = {f"{b['id']}/{a['id']}" for b in self.plan["beats"] for a in b["assets"]}
        for b in self.plan["beats"]:
            self.assertEqual(len({a["id"] for a in b["assets"]}), len(b["assets"]))
            for a in b["assets"]: self.assertIn(a.get("same_as", next(iter(there))), there)

    def test_a_reading_is_used_only_where_the_words_hold_it(self):
        text = ("In March 2019, thieves broke into Coinhall and took 4,000 Bitcoin, worth $16 million at the time. For two years the coins sat in one wallet while their value climbed to $200 million. "
                "Then Ana Ruiz, an aging clerk with an old AS/400 terminal, sent the coins on to a mixer. In June 2022, police seized coins worth $90 million from her.")
        said = {"lines": [{"n": 1, "shows": [{"words": "thieves", "is": "hackers", "sort": "crowd", "object": "a black smartphone"}, {"words": "dragons", "is": "x", "sort": "object", "object": "a pump"}],
                           "payments": [{"from": "Coinhall", "to": "Thieves", "from_kind": "exchange", "to_kind": "", "amount": "4,000", "words": "took"}, {"from": "Coinhall", "to": "Someone", "amount": "$9 billion", "words": "took"}], "values": [{"of": "the coins", "amount": "$16 million", "when": "March 2019"}]},
                          {"n": 2, "shows": [{"words": "wallet", "is": "a crypto wallet address", "sort": "digital", "object": ""}], "values": [{"of": "the coins", "amount": "$200 million", "when": "a Tuesday"}]},
                          {"n": 3, "payments": [{"from": "Thieves", "to": "Mixer", "to_kind": "mixer", "amount": "", "words": "sent the coins"}]},
                          {"n": 4, "values": [{"of": "The coins", "amount": "$90 million", "when": "June 2022"}]}]}
        made, notes = sp.plan(text, self.reader, NoWiki(), BANK, True, said); board = made["beats"][0]["flow"]; out = str(made)
        self.assertEqual([(q["label"], q.get("kind"), q["display"]) for q in board["nodes"]], [("Coinhall", "exchange", "4,000 BTC"), ("Thieves", None, "4,000 BTC")])
        self.assertEqual([e["value"] for e in board["edges"]], [4000]); self.assertEqual(len(notes["read_but_not_in_the_words"]), 3)
        self.assertEqual([[p["value"] for p in b["trend"]["points"]] for b in made["beats"] if "trend" in b][-1], [16000000, 200000000, 90000000])
        later = next(b["flow"] for b in made["beats"][1:] if "flow" in b); self.assertEqual((later["nodes"][0]["id"], "value" in later["edges"][0]), (board["nodes"][1]["id"], False))
        self.assertNotIn("wallet full", out); self.assertNotIn("'400'", out)
        self.assertEqual(" ".join(b["narration"] for b in made["beats"]), text)

    def test_a_directed_scene_is_held_to_the_words_and_the_shelf(self):
        import json
        import director
        text = "In March 2019, thieves broke into Coinhall and took 4,000 Bitcoin from its vault. In June 2022, police seized $90 million in Bitcoin from the thieves. It is alleged that Ana Ruiz paid them $5 million in cash."
        said = {"lines": [{"n": 1, "shows": [{"words": "thieves", "is": "hackers", "sort": "crowd", "object": "a laptop"}], "payments": [{"from": "Coinhall", "to": "Thieves", "from_kind": "exchange", "amount": "4,000 Bitcoin", "words": "took"}]},
                          {"n": 2, "payments": [{"from": "Thieves", "to": "Police", "amount": "$90 million", "words": "seized"}]}, {"n": 3, "shows": [{"words": "Ana Ruiz", "is": "a woman", "sort": "person", "who": "Ana Ruiz"}]}]}
        shelf = {"hands": {"subject": "a pair of hands typing on a laptop", "medium": "engraving", "era": "today", "who": ["person"], "moves": ["the hands move"]}, "pump": BANK["pump"], "badge": {"subject": "a police officer holding up a badge", "medium": "engraving", "era": "today", "who": ["police"]}}
        first = {"thread": {"id": "thief", "pays_off": "x"}, "scenes": [
            {"n": 1, "changes": "coins leave", "shot": "flow", "mood": "cold", "cast": [{"id": "thief", "pic": "hands-typing-laptop", "cue": "thieves"}, {"id": "ghost", "pic": "dragon", "cue": "Coinhall"}], "flow": {"stops": [{"name": "Coinhall", "kind": "exchange"}, {"name": "Thieves", "cast": "thief"}], "moves": [{"from": "Coinhall", "to": "Thieves", "amount": "4,000 Bitcoin", "cue": "took"}]}},
            {"n": 2, "changes": "coins are seized", "shot": "flow", "mood": "tense", "cast": [{"id": "thief", "cue": "the thieves"}, {"id": "police", "pic": "police-officer-holding-up", "cue": "police"}], "flow": {"stops": [{"name": "Thieves", "cast": "thief"}, {"name": "Police", "cast": "police"}], "moves": [{"from": "Thieves", "to": "Police", "amount": "$90 million", "cue": "seized"}]}},
            {"n": 3, "changes": "she pays", "shot": "hero", "mood": "cold", "cast": [{"id": "thief", "cue": "Ana Ruiz"}, {"id": "police", "cue": "alleged"}], "act": [{"verb": "walk", "from": "police", "cue": "paid them"}]}]}
        asked = []
        def ask(system, talk): asked.append(talk[-1]["content"]); return json.dumps(first)
        made, notes = director.plan(text, said, ask, self.reader, NoWiki(), shelf); self.assertTrue(made or notes["refused"]); made = made or notes["draft"]; a, b, *_ = made["beats"]
        self.assertEqual(" ".join(q["narration"] for q in made["beats"]), text); self.assertEqual(a["flow"]["edges"][0]["value"], 4000)
        self.assertEqual({k: b["flow"]["edges"][0].get(k) for k in ("unit", "display", "value")}, {"unit": "BTC", "display": "$90 million", "value": None})   # the coins leave whoever held them
        for why in ("dragon", "Ana Ruiz", "alleged"): self.assertIn(why, asked[1])
        self.assertEqual(b["assets"][0].get("same_as") or b["assets"][1].get("same_as"), "b1/thief")

    def test_a_bad_scene_is_staged_again_or_the_plan_is_refused(self):
        import json
        import director
        import mend
        self.assertEqual([(f["cue"], f["display"]) for f in sp.figures("It paid US$80,000, then shares hit C$28.65.")], [("US$80,000", "US$80,000"), ("C$28.65", "C$28.65")])
        text = "In May 1993, Orlex shares climbed past C$200, split ten-for-one in 1996, and reached C$28.65. Days later, the shares plunged 80 percent in minutes. Ana Ruiz died after falling from a helicopter, a death officials called a suicide."
        said = {"lines": [{"n": 1, "values": [{"of": "share price", "amount": "C$200"}, {"of": "share price", "amount": "C$28.65"}]}, {"n": 2}, {"n": 3, "shows": [{"words": "Ana Ruiz", "is": "a woman", "sort": "person", "who": "Ana Ruiz"}]}]}
        shelf = {"grief": {"subject": "a man with his face buried in both hands", "medium": "engraving", "era": "today", "who": ["person", "victim"], "moves": ["his head sinks"], "does": ["despair", "lose"]}, "pump": BANK["pump"]}
        lines = sp.sentences(text); cut = director.cut(lines, self.reader.nlp); first = {"thread": {"id": "man", "pays_off": "x"}, "scenes": [{"n": n, "changes": "he falls", "shot": "hero", "mood": "cold", "cast": [{"id": "man", "pic": "man-face-buried-both", "cue": t.split()[0]}], "act": [{"verb": "fall", "from": "man", "cue": t.split()[0]}]} for n, t in enumerate(cut, 1)]}
        plan, notes = director.plan(text, said, lambda *a: json.dumps(first), self.reader, NoWiki(), shelf, rounds=1); made = plan or notes["draft"]; beats = made["beats"]
        self.assertEqual(plan is None, bool(notes["refused"]))
        self.assertFalse([a for b in beats for a in b["assets"] if a.get("library") == "grief" or "same_as" in a])   # nobody plays her, or anybody the words do not ask for
        self.assertFalse([b for b in beats if mend.DEATH.search(b["narration"]) and b.get("act")]); page = beats[-1]["assets"][-1]["document"]; self.assertIn("officials called", page["lines"][0])
        price = [b["trend"]["points"] for b in beats if b.get("trend", {}).get("unit") == "C$"][-1]; self.assertEqual([(p["value"], p["display"]) for p in price], [(20, "C$200"), (28.65, "C$28.65")])   # ten shares for one: it rose, and is not drawn falling
        self.assertEqual([p["value"] for b in beats if b.get("trend", {}).get("unit") == "%" for p in b["trend"]["points"]], [100, 20])

    def test_a_namesake_is_never_shown(self):
        class Two(sp.Wiki):
            def ask(self, host, **q): return {"pages": [{"extract": {"Ann Cole": "Ann Cole is a basketball player who won a title at the Orbtel Center.", "Joe Hart": "Joe Hart ran Orbtel and was convicted."}[q["titles"]]}]}
        script = "In 1999, Joe Hart built Orbtel. In 2002, auditor Ann Cole opened the books at Orbtel, near Sprinfield and Denvers. Hart fell."
        w = Two(); self.assertTrue(w.tells("Joe Hart", "Joe Hart", script)); self.assertFalse(Two().tells("Ann Cole", "Ann Cole", script.replace("Orbtel", "Zenphone").replace("near", "near Orbtel,")))

    def test_only_the_company_that_split_is_redrawn(self):
        from reading import Reading
        lines = ["Orlex shares split ten-for-one after they hit $200.", "Brill shares went from $20 to $25."]; script = "Brill shares were at $18. " + " ".join(lines)
        said = {"lines": [{"n": 1, "values": [{"of": "Brill shares", "amount": "$18"}]}, {"n": 2, "values": [{"of": "Orlex shares", "amount": "$200"}]}, {"n": 3, "values": [{"of": "Brill shares", "amount": "$25"}]}]}
        r = Reading(said, sp.sentences(script), script, sp.figures); charts = [r.chart(x, script) for x in sp.sentences(script)]
        self.assertEqual([p["value"] for p in charts[-1]["points"]], [18, 25])

    def test_costs_move_only_when_the_script_says_they_did(self):
        from reading import Reading
        paid = lambda line, *p: Reading({"lines": [{"n": 1, "payments": list(p)}]}, [line], line, sp.figures).entries[0]["payments"]
        self.assertEqual([(p["from"], p["to"]) for p in paid("They moved $3.8 billion out of expenses and booked them as capital costs.")], [("expenses", "capital costs")])
        self.assertEqual(paid("Auditors asked whether they moved $3.8 billion out of expenses and booked them as capital costs."), [])
        self.assertEqual(len(paid("It paid $5 million in cash for the stock purchase.", {"from": "Orlex", "to": "Brill", "amount": "$5 million", "words": "for the stock purchase"})), 1)

    def test_a_range_of_years_stays_in_one_scene(self):
        import director
        self.assertTrue(any("1995–2001" in x for x in director.cut(["The company quietly hid its growing losses during the years 1995–2001 while its managers told investors everything was going very well."], self.reader.nlp)))

    def test_books_shares_and_dashes(self):
        import director; from reading import Reading
        paid = lambda line, *p: Reading({"lines": [{"n": 1, "payments": list(p)}]}, [line], line, sp.figures).entries[0]["payments"]
        self.assertEqual(len(paid("According to audited accounts, they moved $3.8 billion out of expenses and booked them as capital costs, not as fees.")), 1)
        self.assertEqual(paid("They never moved $3.8 billion out of expenses and booked them as capital costs."), [])
        deal = {"from": "Orlex", "to": "Brill", "amount": "$5 million", "words": "bought"}
        self.assertEqual(paid("Orlex bought Brill for $5 million, paid entirely in shares.", deal), []); self.assertEqual(paid("Orlex bought Brill for $5 million in an all-stock merger, and no cash changed hands.", deal), [])
        self.assertEqual(len(director.cut(["The company quietly lost a very large sum of money during 2001–nobody outside the building was told anything about it at all."], self.reader.nlp)), 2)

    def test_a_split_is_explained_on_the_chart(self):
        from reading import Reading
        lines = ["Shares climbed past $200.", "They split ten-for-one and reached $28."]; script = " ".join(lines)
        r = Reading({"lines": [{"n": 1, "values": [{"of": "shares", "amount": "$200"}]}, {"n": 2, "values": [{"of": "shares", "amount": "$28"}]}]}, lines, script, sp.figures); r.chart(lines[0], script); c = r.chart(lines[1], script)
        self.assertEqual(c["points"][0]["note"], "= $20 after the split"); self.assertEqual(c["between"], [{"after": 0, "text": "1 share becomes 10", "cue": "ten-for-one"}])

    def test_broke_is_not_broke_into(self):
        from mend import BROKE
        self.assertFalse(BROKE.search("Thieves broke into the room.")); self.assertTrue(BROKE.search("The firm went broke.")); self.assertTrue(BROKE.search("It filed for bankruptcy."))

    def test_only_a_real_ruin_empties_the_purse(self):
        from mend import BROKE
        for line in ("He never went broke.", "It narrowly avoided bankruptcy.", "They didn't go broke.", "He left the office and broke the lock.", "The vault door's left hinge broke off.", "The left hinge broke."): self.assertIsNone(BROKE.search(line), line)
        for line in ("He was left broke.", "It left the investors broke.", "Critics never listened, and the firm went broke.", "It went broke in 2008.", "The firm went broke and closed its doors."): self.assertIsNotNone(BROKE.search(line), line)

    def test_a_storey_is_not_floorboards(self):
        look = sp.Pictures.__new__(sp.Pictures); look.r, look.lacks = self.reader, {}
        self.assertIsNone(look.plain({"sort": "place", "words": "seventeenth floor", "object": "an office floor"}, "")); self.assertIn("seventeenth floor", look.lacks)

    def test_a_laptop_is_not_bitcoin(self):
        import director; from types import SimpleNamespace as N
        st = director.Staging.__new__(director.Staging); st.script = "They stole Bitcoin. The coins sat."; st.look = N(lacks={}, meant_by=lambda *a: {"subject": "an open laptop"})
        self.assertIsNone(st.meaning({"words": "The coins", "sort": "digital", "object": "a laptop"}, "The coins sat.")); self.assertIsNotNone(st.meaning({"words": "a spreadsheet", "sort": "digital", "object": "a laptop"}, "a spreadsheet"))

    def test_a_view_of_a_place_is_not_left_out_for_a_third_scene(self):
        import director; from types import SimpleNamespace as N
        beats = [{"assets": [{"id": "m"}]} for _ in range(4)]; words = {3: [], 4: [{"words": "the mine"}]}
        st = N(settings=["mine"], laid={1: {"mine"}, 2: {"mine"}, 3: {"mine"}, 4: {"mine"}}, beats=beats, better=lambda t, w: "mine", reading=N(of=lambda t, k: words[t]))
        self.assertTrue(director.Staging.worn(st, 3, 3, "mine")); self.assertFalse(director.Staging.worn(st, 4, 4, "mine")); self.assertFalse(director.Staging.worn(st, 3, 3, "gold"))
        st.laid[1] = {"port"}; self.assertFalse(director.Staging.worn(st, 3, 3, "mine"))

    def test_pages_change_in_ways_that_suit_what_happens(self):
        import director; from types import SimpleNamespace as N
        beats = [{"id": "b1", "shot": "hero", "narration": "He dug a mine.", "assets": [{"id": "mine", "kind": "print"}]}, {"id": "b2", "shot": "collage", "narration": "It held gold.", "assets": [{"id": "m", "same_as": "b1/mine"}, {"id": "g", "subject": "gold"}], "act": [{"verb": "block", "from": "g", "to": "m", "cue": "gold"}]},
                 {"id": "b3", "shot": "collage", "narration": "while flying home,", "assets": [{"id": "c", "subject": "a helicopter", "kind": "cutout"}, {"id": "bag", "subject": "a bag", "kind": "cutout"}], "act": [{"verb": "rise", "from": "c", "cue": "flying"}]}, {"id": "b4", "shot": "hero", "narration": "Days later, it closed.", "assets": [{"id": "bag2", "cue": "closed", "same_as": "b3/bag"}]},
                 {"id": "b5", "shot": "hero", "narration": "He flew again.", "assets": [{"id": "c2", "same_as": "b3/c"}, {"id": "bag3", "same_as": "b3/bag"}], "act": [{"verb": "rise", "from": "c2", "cue": "flew"}]},
                 {"id": "b6", "shot": "collage", "narration": "A gate stopped the truck.", "assets": [{"id": "gate", "subject": "a gate", "kind": "cutout"}, {"id": "truck", "subject": "a truck", "kind": "cutout"}], "act": [{"verb": "block", "from": "gate", "to": "truck", "cue": "stopped"}]},
                 {"id": "b7", "shot": "hero", "narration": "He flew home.", "assets": [{"id": "photo", "subject": "helicopter: x", "kind": "print"}], "act": [{"verb": "rise", "from": "photo", "cue": "flew"}]}]
        director.Staging.pages(N(beats=beats, pics={}, shelf={}, look=N(r=self.reader)))
        self.assertEqual([b.get("transition") for b in beats][:4], [None, "carry", "cut", "later"]); self.assertEqual(beats[1]["act"][0]["verb"], "join")
        self.assertEqual((beats[2]["ground"], beats[2]["act"][0]["verb"], len(beats[2]["assets"]), beats[2]["assets"][0]["kind"]), ("sky", "fly", 1, "cutout"))
        self.assertEqual(beats[3]["assets"][0], {"id": "bag2", "cue": "closed", "subject": "a bag", "kind": "cutout"})   # what left the sky is still there later
        self.assertEqual([beats[4]["act"][0]["verb"], beats[5]["act"][0]["verb"], beats[6]["act"][0]["verb"]], ["fly", "block", "rise"])

    def test_another_photograph_is_never_a_diagram(self):
        from script_plan import Wiki
        w = Wiki(); w.known.update({("filed", f"File:{f}.jpg"): ["Core samples"] for f in ("Core diagram", "Core tray")}); w.ask = lambda *a, **k: {"pages": [{"images": [{"title": "File:Core diagram.jpg"}, {"title": "File:Core tray.jpg"}]}]}; w.large = w.cleared = lambda f: True
        self.assertEqual(w.other("Core sample", ""), "File:Core tray.jpg")

    def test_a_photo_with_a_stray_animal_in_it_is_refused(self):
        from script_plan import Wiki
        w = Wiki(); w.known.update({("filed", "a"): ["Core samples", "Cracticus nigrogularis"], ("filed", "b"): ["Core samples", "Granite in Montana", "Self-published work", "Stillwater igneous complex"], ("filed", "c"): ["Dogs in Peru"]})
        self.assertTrue(w.strays("a", "Core sample")); self.assertIsNone(w.strays("b", "Core sample")); self.assertTrue(w.strays("c", "Gold mine")); self.assertIsNone(w.strays("c", "Dog"))

    def test_where_coins_are_kept_is_not_the_coins(self):
        import director; from types import SimpleNamespace as N
        st = N(script="He moved Ethereum from an Ethereum wallet."); kind = lambda w: director.Staging.digital_coin(st, {"words": w, "sort": "digital"})
        self.assertFalse(kind("an Ethereum wallet")); self.assertTrue(director.Staging.digital_coin(N(script="Bitcoin"), {"words": "the Bitcoin held by the exchange", "sort": "digital"})); self.assertTrue(kind("119,754 Bitcoin"))

    def test_a_drawn_person_acts_on_what_is_there(self):
        import mend; from types import SimpleNamespace as N
        man = {"who": True, "art": {}, "entry": {"subject": "a man running", "who": ["investor"], "does": ["rush", "chase"]}}; gold = {"who": False, "art": {}, "entry": {}}; st = N(shelf={"m": man, "g": gold}); cast = [{"id": "m", "pic": "m", "cue": "Investors"}, {"id": "g", "pic": "g", "cue": "gold"}]
        did = mend.reach(st, self.reader.nlp("Investors rushed at gold and shares climbed."), cast); self.assertEqual((did["verb"], did["from"], did["to"], did["cue"]), ("chase", "m", "g", "climbed"))
        self.assertEqual(mend.reach(st, self.reader.nlp("Investors flocked to gold and shares climbed."), cast)["verb"], "chase")
        self.assertEqual(mend.reach(st, self.reader.nlp("Investors saw gold and shares climbed."), cast)["verb"], "take")
        self.assertIsNone(mend.reach(st, self.reader.nlp("Investors rushed in."), cast[:1])); self.assertFalse(mend.drawn({"entry": {"subject": "two hands clasped", "who": ["partner"]}}))

    def test_a_split_told_in_its_own_scene_is_still_on_the_chart(self):
        from reading import Reading
        lines = ["Shares climbed past $200.", "They split ten-for-one.", "They reached $28."]; script = " ".join(lines)
        r = Reading({"lines": [{"n": 1, "values": [{"of": "shares", "amount": "$200"}]}, {"n": 3, "values": [{"of": "shares", "amount": "$28"}]}]}, lines, script, sp.figures); c = [r.chart(x, script) for x in lines][-1]
        self.assertEqual(c["between"], [{"after": 0, "text": "1 share becomes 10"}])


class Wondering(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.nlp = sp.Reader().nlp

    def film(self, *lines):
        from wonder import wonder
        beats = [{"id": f"b{i}", "narration": x, "assets": []} for i, x in enumerate(lines, 1)]; return beats, wonder(beats, self.nlp)

    THEFT = ("In August 2016, hackers breached the exchange Bitfinex", "and stole 119,754 Bitcoin.", "For years, the coins sat untouched.", "Behind the theft were Ilya Lichtenstein and Heather Morgan.", "Agents traced the transfers.", "In February 2022, the Justice Department seized $3.6 billion in Bitcoin.")

    def test_a_question_stands_open_from_the_first_scene_and_the_next_begins_before_it_is_settled(self):
        beats, asked = self.film(*self.THEFT)
        self.assertEqual([(a["question"], a["answer"]) for a in asked], [("Who were the hackers?", "Lichtenstein and Morgan"), ("Where did the Bitcoin go?", "Seized $3.6 billion in Bitcoin")])
        self.assertIn("question", beats[0]); self.assertLess(int(asked[1]["asked"][1:]), int(asked[0]["settled"][1:]))

    def test_every_answer_is_in_the_words_of_the_scene_that_settles_it(self):
        for lines in (self.THEFT, ("In 1912 the liner Titanic left Southampton.", "The owners called her unsinkable.", "The ship struck ice.", "Within three hours the Titanic sank.")):
            beats, asked = self.film(*lines); self.assertTrue(asked)
            for a, b in ((a, next(b for b in beats if b["id"] == a["settled"])) for a in asked):
                self.assertTrue(all(w.lower() in b["narration"].lower() for w in a["answer"].split() if w != "and"), a); self.assertIn(b["answer"]["cue"], b["narration"]); self.assertLessEqual(len(a["question"].split()), 6)

    def test_two_stories_do_not_open_on_the_same_question_and_an_unsolved_one_says_so(self):
        _, bees = self.film("In 2006 a beekeeper opened 400 hives.", "The hives were empty.", "Scientists blamed mites.", "No single cause was ever found.")
        self.assertEqual((bees[0]["question"], bees[0]["answer"]), ("What was the cause?", "Never found")); self.assertNotEqual(bees[0]["question"], self.film(*self.THEFT)[1][0]["question"])

    def test_a_scene_of_three_things_settles_one_question_with_no_other_standing(self):
        from wonder import ask
        docs = [self.nlp(x) for x in self.THEFT]; self.assertEqual(len(ask(docs)), 2); self.assertEqual(len(ask(docs, {3})), 1)

    def test_nothing_is_asked_when_the_script_settles_nothing(self): self.assertEqual(self.film("The shop opened at nine.", "It sold bread.", "People came daily.")[1], [])

if __name__ == "__main__": unittest.main()
