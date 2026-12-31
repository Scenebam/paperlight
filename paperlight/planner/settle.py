"""A film is always made: whatever scene cannot be staged or drawn becomes a page with its own words typed on it, and the rest of the film stays as it was directed."""
import copy
import json
import re

# What a director is asked to do better, but may be filmed as it is. Everything else that is sent back may say something untrue or show nothing.
TASTE = re.compile(r"nothing happens in this scene|does nothing to anything|one price is no line|is just who |has been on the table|one thing alone|the same picture as|scenes in a row|is said and never seen|is how it ends for them|"
                   r"pays or hands over|a second page of words|the same cut-out is in|the thread \"|has been seen already")
KEPT = ("id", "narration", "transition", "mood", "narrative_role", "data_claims")


def unsafe(refused):
    """The scenes, by number, that may not be filmed as they stand. `refused` is a list of "scene 3: why"."""
    return sorted({int(m[1]) for r in refused if (m := re.match(r"scene (\d+): ", r)) and not TASTE.search(r)})


def page(text):
    from mend import telling
    line, ring = telling(text)
    return {"id": "record", "kind": "document", "medium": "photo", "role": "hero", "cue": " ".join(line.split()[:3]), "subject": "creased cream typed record lying flat, seen from above, with worn edges",
            "document": {"title": "", "lines": [line[:1].upper() + line[1:]], "key_line": ring, "key_cue": ring}}


def pages(plan, ids):
    """The plan with these beats turned into pages. A picture first shown in one of them is handed on to the next beat that shows it."""
    plan = copy.deepcopy(plan)
    for n, b in enumerate(plan["beats"]):
        if b["id"] not in ids: continue
        for gone in b.get("assets") or []:
            name = f"{b['id']}/{gone['id']}"; art = {k: v for k, v in gone.items() if k not in ("id", "cue", "role")}; first = None
            for q in plan["beats"][n + 1:]:
                for a in q.get("assets") or []:
                    if a.get("same_as") != name: continue
                    a.pop("same_as")
                    if first: a["same_as"] = first
                    else: a.update({k: v for k, v in art.items() if k not in a}); first = art.get("same_as") or f"{q['id']}/{a['id']}"
        kept = {k: b[k] for k in KEPT if k in b}; b.clear(); b.update(kept, shot="document", visual_intent="The words themselves", assets=[page(kept["narration"])])
        if b.get("transition") == "carry": b["transition"] = "turn"
        if n + 1 < len(plan["beats"]) and plan["beats"][n + 1].get("transition") == "carry": plan["beats"][n + 1]["transition"] = "cut"
    return plan


def without(plan, output):
    """The plan without the pictures the engine could not get ("NO PICTURE b1/coins: why; ..."), and the scenes that cannot do without them."""
    gone = set(re.findall(r"(\bb\d+/[\w-]+): no usable", output)); plan = copy.deepcopy(plan); bad = set()
    for b in plan["beats"]:
        lost = [a for a in b.get("assets") or [] if f"{b['id']}/{a['id']}" in gone or a.get("same_as") in gone]
        if not lost: continue
        gone |= {f"{b['id']}/{a['id']}" for a in lost}; left = [a for a in b["assets"] if a not in lost]; names = {a["id"] for a in lost}
        acts = [q for q in (b.get("act") if isinstance(b.get("act"), list) else [b.get("act")]) if isinstance(q, dict) and not names & {q.get("from"), q.get("to"), q.get("what")}]   # what it did, and what was done to it, goes with it
        if b.pop("act", None) and acts: b["act"] = acts
        rest = json.dumps({k: v for k, v in b.items() if k not in KEPT and k != "assets"}) + json.dumps([{k: v for k, v in a.items() if k not in ("id", "subject", "same_as")} for a in left])
        if b["shot"] not in ("hero", "collage", "reveal") or not any(a.get("kind", "cutout") != "document" for a in left) or any(f'"{a["id"]}"' in rest for a in lost): bad.add(b["id"]); continue
        if not any(a.get("role") == "hero" for a in left): left[0]["role"] = "hero"
        b["assets"] = left
        if len(left) == 1: b["shot"] = "hero"
    return plan, bad


def words(script):
    """A whole film of pages, one for every sentence or two: what is left when nothing else can be planned."""
    said, beats = [q.strip() for q in re.split(r"(?<=[.!?…])\s+(?=[\"“‘']?[A-Z0-9$£€])", " ".join(script.split())) if q.strip()], []
    for q in said:
        if beats and len(beats[-1].split()) < 7: beats[-1] += " " + q
        else: beats.append(q)
    ways = ("turn", "cut", "flip", "tear", "fold")
    plan = {"schema_version": "scene-plan-v1", "title": beats[0][:70], "topic_domain": "investigation", "source_type": "plain_script",
            "beats": [{"id": f"b{i + 1}", "narration": q, "data_claims": [], "narrative_role": "development", **({"transition": ways[i % len(ways)]} if i else {})} for i, q in enumerate(beats)]}
    return pages(plan, {b["id"] for b in plan["beats"]})


def blamed(output, plan):
    """The beats an engine's last words are about; if they name none, those that show more than pictures; if there are none of those, all that are left."""
    said = [q for q in (output or "").splitlines() if q.strip()]; at = next((i for i, q in enumerate(said) if "pictures are missing" in q), len(said) - 1)
    left = {b["id"]: b["shot"] for b in plan["beats"] if b["shot"] != "document"}
    named = {w for w in re.findall(r"\bb\d+\b", "\n".join(said[max(at, 0):])) if w in left}
    return named or {i for i, shot in left.items() if shot not in ("hero", "collage", "reveal")} or set(left)
