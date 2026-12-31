"""A directed plan from a script: Claude Haiku reads the script and then directs its scenes.
    python direct.py script.txt plan.json --cents 2     asks Haiku, and stops before the calls in this folder's log could pass 2 cents
    python direct.py script.txt plan.json --replay dir  uses answers saved in dir; nothing is sent
    python direct.py script.txt plan.json --always      never refuses a script (see settle.py)
    python direct.py script.txt plan.json               sends nothing; says what the first call could cost at most
Set ANTHROPIC_API_KEY, or NEON_AI_GATEWAY_BASE_URL and NEON_AI_GATEWAY_TOKEN, which are used first when both are set.
Answers are kept beside the plan in plan.answers/, so the same reading is never paid for twice."""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "claude-haiku-5-5"
IN, OUT = .10e-6, .50e-6   # dollars a token, the rates earlier runs were counted at
ROOM = {"read": 9000, "direct": 12000}

TRIES = 3
AGAIN = "That was not one complete JSON object. Send the whole object again, shorter, and nothing else."


class Busy(Exception): """No answer this time; asking again may help."""


class Haiku:
    def __init__(self, folder, cents=0.0, replay=None, send=None, seconds=None, wait=time.sleep):
        self.folder, self.cap, self.replay, self.turn, self.wait = Path(folder), cents / 100, replay and Path(replay), {}, wait; self.until = seconds and time.time() + seconds; self.send = send or (lambda body: post(body, self.left()))
        self.log = self.folder / "calls.jsonl"

    def spent(self): return sum(json.loads(q)["cost"] for q in self.log.read_text().splitlines()) if self.log.exists() else 0.0

    def left(self): return min(240, self.until - time.time()) if self.until else 240

    def ask(self, stage, system, messages):
        """Its answer. A gateway that is busy or down for a moment is asked again, as long as there is time and the limit allows it."""
        for turn in range(TRIES):
            if self.left() < 15: raise SystemExit("There is no time left to ask")
            try: return self.once(stage, system, messages)
            except Busy as e:
                if turn == TRIES - 1: raise SystemExit(str(e))
                self.wait(3 * 3 ** turn)

    def once(self, stage, system, messages):
        n = self.turn[stage] = self.turn.get(stage, 0) + 1
        if self.replay:
            f = self.replay / f"{stage}-{n}.txt"
            if not f.exists(): raise SystemExit(f"No saved answer {f}")
            return f.read_text()
        key = hashlib.sha256(json.dumps([MODEL, system, messages]).encode()).hexdigest()[:16]; kept = self.folder / f"{stage}-{key}.txt"
        if kept.exists(): return kept.read_text()
        worst = (len(system) + sum(len(m["content"]) for m in messages)) / 2 * IN + ROOM[stage] * OUT; spent = self.spent()
        if spent + worst > self.cap: raise SystemExit(f"Nothing sent. {spent * 100:.2f} cents spent so far; this call could cost up to {worst * 100:.2f} cents and the limit is {self.cap * 100:.2f}. Raise it with --cents.")
        self.folder.mkdir(parents=True, exist_ok=True); row = {"at": time.strftime("%F %T"), "stage": stage, "cost": worst, "note": "no usage came back; counted at the most it could be"}; raw = {}; busy = False
        try:
            raw = self.send({"model": MODEL, "max_tokens": ROOM[stage], "output_config": {"effort": "medium"}, "system": system, "messages": messages}); u = raw["usage"]
            row.update(cost=IN * (u.get("input_tokens", 0) + 1.25 * (u.get("cache_creation_input_tokens") or 0) + .1 * (u.get("cache_read_input_tokens") or 0)) + OUT * u.get("output_tokens", 0), usage=u, stop=raw.get("stop_reason"), note="ok")
        except urllib.error.HTTPError as e: row.update(note=f"HTTP {e.code}", cost=worst if e.code in (502, 504) else 0); busy = e.code == 429 or e.code >= 500   # refused at the door, nothing was read; behind 502 and 504 somebody may have been working
        except (OSError, KeyError, ValueError) as e: row["note"] = type(e).__name__; busy = True
        with self.log.open("a") as f: f.write(json.dumps(row) + "\n")
        words = "".join(c.get("text", "") for c in raw.get("content") or [] if c.get("type") == "text")
        if row["note"] != "ok" or not words: raise (Busy if busy else SystemExit)(f"Haiku gave no answer: {row['note']}")
        if row["stop"] != "max_tokens": kept.write_text(words)
        return words


def door(env):
    """Where Haiku is asked and with which key, or None when this machine has no key."""
    base, token, key = (env.get(k, "").strip() for k in ("NEON_AI_GATEWAY_BASE_URL", "NEON_AI_GATEWAY_TOKEN", "ANTHROPIC_API_KEY"))
    if base and token: return base.rstrip("/") + "/anthropic/v1/messages", {"authorization": "Bearer " + token}
    return ("https://api.anthropic.com/v1/messages", {"x-api-key": key}) if key else None


def post(body, seconds=240):
    there = door(os.environ)
    if not there: raise SystemExit("Set ANTHROPIC_API_KEY, or NEON_AI_GATEWAY_BASE_URL and NEON_AI_GATEWAY_TOKEN, to ask Haiku.")
    q = urllib.request.Request(there[0], json.dumps(body).encode(), {"content-type": "application/json", "anthropic-version": "2023-06-01", "user-agent": "Paperlight/1.0", **there[1]})
    with urllib.request.urlopen(q, timeout=max(seconds, 1)) as r: return json.load(r)


def make(script, haiku, reader, wiki, library, rounds=2):
    import director
    import reading
    import script_plan as sp
    script = " ".join(script.split())
    if director.tale(script, reader): return director.plan(script, {"lines": []}, lambda system, talk: haiku.ask("direct", system, talk), reader, wiki, library, rounds=rounds)   # nobody's money has to be traced here, so all of the reading goes into the directing
    talk = [{"role": "user", "content": reading.numbered(sp.sentences(script))}]; said = None
    for _ in range(2):
        words = haiku.ask("read", reading.PROMPT, talk)
        try: said = json.loads(words[words.index("{"):words.rindex("}") + 1]); break
        except ValueError: talk += [{"role": "assistant", "content": words}, {"role": "user", "content": AGAIN}]
    if said is None: raise SystemExit("Haiku's reading is not a complete JSON object")
    return director.plan(script, said, lambda system, talk: haiku.ask("direct", system, talk), reader, wiki, library, rounds=rounds)


def always(script, haiku, reader, wiki, library, rounds=2):
    """A plan whatever happens: the director's, with only its unsafe scenes made into pages; or one staged by code alone, which asks nobody and costs nothing."""
    import director
    import settle
    try: made, notes = make(script, haiku, reader, wiki, library, rounds) if haiku else (None, {"tries": ["not asked"]})
    except (SystemExit, Exception) as e: made, notes = None, {"tries": [f"{type(e).__name__}: {e}"]}
    if not made and not notes.get("draft"):
        why = notes["tries"]; made, notes = director.plan(" ".join(script.split()), {"lines": []}, lambda *a: '{"scenes": []}', reader, wiki, library, rounds=1); notes["by_code"] = str(why)[-600:]
    if not made: notes["pages"] = [f"b{i}" for i in settle.unsafe(notes["refused"])]; made = settle.pages(notes["draft"], set(notes["pages"]))
    return made, notes


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("script", type=Path); p.add_argument("plan", type=Path); p.add_argument("--seconds", type=float, help="how long Haiku may take in all"); p.add_argument("--cents", type=float, default=0); p.add_argument("--replay", type=Path); p.add_argument("--rounds", type=int, default=2); p.add_argument("--always", action="store_true", help="never refuse: unsafe scenes become pages, and code stages the film if Haiku cannot"); p.add_argument("--free", action="store_true", help="with --always: ask nobody"); q = p.parse_args()
    if q.script.resolve() in (q.plan.resolve(), q.plan.with_suffix(".notes.json").resolve()): sys.exit("The plan would overwrite the script; give it another name.")
    import script_plan as sp
    asker = Haiku(q.plan.with_suffix(".answers"), q.cents, q.replay, seconds=q.seconds)
    made, notes = (always if q.always else make)(q.script.read_text(), None if q.always and q.free else asker, sp.Reader(), sp.Wiki(), json.loads(sp.LIBRARY.read_text()), q.rounds)
    if q.always and made: print("PLANNED", json.dumps({"by_code": notes.get("by_code"), "pages": notes.get("pages", []), "sent_back": notes.get("refused", [])[:12]}))
    q.plan.with_suffix(".notes.json").write_text(json.dumps(notes, indent=1, ensure_ascii=False))
    if not made: sys.exit("The plan was refused:\n" + "\n".join(notes.get("refused") or [str(notes["tries"])]))
    q.plan.write_text(json.dumps(made, indent=1, ensure_ascii=False))


if __name__ == "__main__": main()
