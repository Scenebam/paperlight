"""Everything a plan can make happen, read from the engine itself: python moves.py prints it as JSON."""
import json
from pathlib import Path

import acts
import case_kit
import cases
import money
import scenery
import settings
import weather
from travel import MONEY_TRAVEL_SHOTS, SIDE, STOP

MEANS = {
    "fly": "comes in through the air and hovers, or goes over to `to`", "drive": "rolls in, or rolls up to `to`", "walk": "the whole cutout bobs along step by step, legs do not move; stops beside `to` if given",
    "fall": "drops off the table, or down onto `to`", "sink": "goes down out of sight, leaning", "rise": "comes up from below", "shake": "jolts for a moment", "spin": "turns once about its upright axis, like a card",
    "rock": "sways about its foot and settles", "tip": "leans over about its foot and stays there", "open": "a paper cover over it rolls back; the thing itself does not open", "break": "is torn in two",
    "drain": "banknotes stream out of it, to `to` if given", "pile": "copies of it heap up, on `to` if given", "cross_out": "is struck through twice in marker",
    "pass": "hands `what` to `to` at table height; the arms do not move", "send": "the same, thrown in a high arc", "take": "pulls `to` over to itself", "join": "the two slide together", "part": "the two slide apart",
    "block": "slides in front of `to` and stops it", "wrap": "lays itself over `to` and covers it", "chase": "runs after `to` and closes the gap", "circle": "goes once round `to`",
    "drop": "falls from above, lands with its own weight, bounces and settles; things nearby jump", "drift": "comes down through the air like a sheet of paper, swaying", "topple": "stands as a stack of itself that is struck and falls over", "knock": "slides into `to` and sends it skidding away, with anything in its path"}
MOTION = {"buzz": "vibrates like a ringing phone", "ride": "rolls forward", "spin": "keeps turning, for a lone wheel, gear or coin"}
NUMBER_SHOTS = {
    "trend": {"does": "shows a series over time on a pin-and-thread graph", "field": "trend",
              "required": {"points": "two to eight {when, value, display?, cue?, note?}; one only if another beat carries the chart on"}, "optional": ["unit", "source", "turn", "between"]},
    "figure": {"does": "shows changes to one figure as sheets laid down or ripped away", "field": "figure",
               "required": {"steps": "two to six {value, when?, display?, cue?}"}, "optional": ["label", "unit", "source"]},
    "scale": {"does": "compares two amounts as proportional piles", "field": "scale",
              "required": {"items": "two {value, display?, cue?, asset_id?}"}},
    "share": {"does": "shows parts of one whole as slices of a cut-paper wheel", "field": "share",
              "required": {"parts": "two to six {label, value, display?, cue?, highlight?}; nonnegative values, positive whole"}, "optional": ["label", "unit", "source"]},
    "rank": {"does": "compares categories by the length of descending torn-paper bars", "field": "rank",
             "required": {"items": "two to seven {label, value, display?, cue?, highlight?}; nonnegative values"}, "optional": ["label", "unit", "source"]},
    "ratio": {"does": "counts how many in a sample are marked; uses a 100-square grid above 100", "field": "ratio",
              "required": {"hit": "integer between zero and total", "total": "positive integer"}, "optional": ["label", "display", "cue", "source"]},
    "ledger": {"does": "shows a sequence of additions and deductions on ruled paper, with an optional bottom line", "field": "ledger",
               "required": {"rows": "two to seven {label, value, display?, cue?}; signed values"},
               "optional": ["label", "unit", "source", "total: {value, label?, display?, cue?}"]},
    "balance": {"does": "weighs two amounts on a spring-damped tabletop balance; the heavier side falls", "field": "balance",
                "required": {"left": "{label, value, display?, cue?}; nonnegative value", "right": "{label, value, display?, cue?}; nonnegative value"},
                "optional": ["label", "unit", "source"]},
    "tower": {"does": "drops paper slabs into towers of proportional height; an optional cue topples a tower", "field": "tower",
              "required": {"items": "two to five {label, value, display?, cue?, collapse?, drop_cue?}; nonnegative values"},
              "optional": ["label", "unit", "source"]},
    "gauge": {"does": "moves a sprung needle around a physical dial; an optional redline rings a warning", "field": "gauge",
              "required": {"max": "positive number", "steps": "one to five {value, display?, cue?}; between zero and max"},
              "optional": ["label", "unit", "source", "redline (above zero, at most max)"]},
    "measure": {"does": "uses a moving paper caliper to compare physical diameters", "field": "measure",
                "required": {"items": "one to four {label, value, display?, cue?}; nonnegative values"},
                "optional": ["label", "unit", "source"]},
}


def table():
    import film
    lib = json.loads((Path(__file__).parent / "library" / "index.json").read_text()); most = {}
    for name, e in lib.items():
        ends = e.get("outcomes")
        most[name] = {"subject": e["subject"], "medium": e["medium"], "does": e.get("does") or [], "who": e.get("who") or [], "place": e.get("place") or "", "era": e.get("era"),
                      "moves": ends or e.get("moves") or [], "plays": "once, with one of its lists of moves copied into poses; the last can wait for poses_cue" if e.get("whole") else "in a loop, with its moves copied into poses" if len(e["files"]) > 1 else "still; use act or motion"}
    return {"act": {v: {"does": MEANS[v], "to": "required" if v in acts.BETWEEN else "optional" if v in ("fly", "drive", "walk", "fall", "drain", "pile") else "none", "seconds": acts.LASTS[v]} for v in acts.ALONE + acts.BETWEEN},
            "motion": MOTION, "ground": {"tables": list(scenery.SHEETS), "places": list(scenery.PLACES)}, "money_kinds": {k: "money goes in and comes out of it" if k in money.DENS else "money stacks beside it" for k in money.KINDS},
            "money_travel": {shot: {**q, "field": shot, "stop": STOP, **({"side_slip": SIDE} if shot in ("relay", "loop") else {})} for shot, q in MONEY_TRAVEL_SHOTS.items()},
            "library": most,
            "number_shots": NUMBER_SHOTS, "case_shots": {k: {"does": q["does"], "field": k, "rows": q["rows"], "each": q.get("each", ()), "parts": {n: "required" if must else "optional" for n, must in q["parts"].items()}, "choices": q["optional"], "optional": q["row_optional"]} for k, q in cases.SPEC.items()}, "case_models": list(case_kit.KINDS), "transitions": [k for k in film.LEAVES if k != "carry"], "settings": settings.MEANS, "weather": {"does": weather.MEANS, "places": list(weather.OUTSIDE)}}


if __name__ == "__main__": print(json.dumps(table(), indent=1, ensure_ascii=False))
