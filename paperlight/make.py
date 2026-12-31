#!/usr/bin/env python3
"""A script in, a narrated paper film out, planned the way SceneBam plans one.

    python -m paperlight script.txt out/                    wide, square and tall
    python -m paperlight script.txt out/ --shapes 16x9 --voice amara
    python -m paperlight plan.json out/                     films a plan you already have

What goes wrong costs a scene and not the film: the director's plan, then that plan with its bad scenes typed on pages, then a plan
staged by code alone, then pages throughout. The director is Claude Haiku, asked with ANTHROPIC_API_KEY
(or NEON_AI_GATEWAY_BASE_URL and NEON_AI_GATEWAY_TOKEN), and may spend 2 cents a film. Without a key code stages the film and nothing is spent."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE
PLANNER = HERE / "planner"
RATE = 48000
SIZES = {"16x9": "1280x720", "1x1": "720x720", "9x16": "720x1280"}
MOST_SECONDS = 5100   # the worker stops an order at 5300
MOST_PLANNING = 420
MOST_TRIES = 6
MOST_CENTS = 2.0
STAND_IN = "daniel"   # reads the film when the voice that was ordered will not speak


def shapes(params):
    asked = {str(a).replace(":", "x") for a in params.get("aspects") or []}
    return [s for s in SIZES if s in asked] or list(SIZES)


def say(*words): print("PAPERLIGHT:", *words, flush=True)


def progress(job, phase, step, detail):
    (job / "progress.json").write_text(json.dumps({"phase": phase, "step": step, "steps": 5, "percent": 20 * step, "detail": detail}))


def quiet(env):
    """The same machine without the director's keys: only the director may spend, and only within its limit."""
    return {k: v for k, v in env.items() if not k.startswith("NEON_AI_GATEWAY_") and k != "ANTHROPIC_API_KEY"}


def lines(plan, env):
    """What is said in each scene, as the engine will ask for it."""
    code = ("import json,sys; from say import spoken; "
            "print(json.dumps([' '.join(s) if (s := spoken(t)) != t.split() else t for t in json.load(sys.stdin)]))")
    said = subprocess.run([sys.executable, "-c", code], input=json.dumps([b["narration"] for b in plan["beats"]]), cwd=ENGINE,
                          env=env, text=True, stdout=subprocess.PIPE, check=True)
    return json.loads(said.stdout)


def narrate(plan, voice, speed, folder, env):
    """Speaks every scene in the order's own voice, into the store the engine looks in before it would speak for itself."""
    import numpy as np
    sys.path.insert(0, str(HERE / "speaker"))
    import cast_voice
    folder.mkdir(parents=True, exist_ok=True)
    for beat, line in zip(plan["beats"], lines(plan, env)):
        kept = folder / ("say-" + hashlib.sha1((voice + "|2|" + line).encode()).hexdigest()[:16] + ".npy")
        if kept.exists(): continue
        wav = folder / "line.wav"
        for reader in (voice, voice, STAND_IN):
            try: cast_voice.synth_cast_voice(line, wav, reader, speed=speed, read=beat.get("read")); break
            except Exception as error: say(f"{reader} did not speak:", str(error)[:300]); failed = error
        else: raise failed
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ar", str(RATE), "-ac", "1", "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
        np.save(kept, np.frombuffer(raw, "<f4"))


def film(plan, voice, speed, work, movies, until, env, workers=8):
    """One plan and one narration, filmed once for every shape."""
    work.mkdir(parents=True, exist_ok=True)
    env = {**env, "PAPERLIGHT_PICTURE_CENTS": "0", "PAPERLIGHT_VOICE_CACHE": str(work / "voice")}
    narrate(plan, voice, speed, work / "voice", env)
    written = work / "film-plan.json"; written.write_text(json.dumps(plan))
    took = 0; left = [s for s, m in movies.items() if not m.is_file()]
    for n, shape in enumerate(left):
        movie = movies[shape]; began = time.time()
        if took * (len(left) - n) > until - began: env["PAPERLIGHT_FPS"] = "12"; say("time is short, so what is left is filmed at 12 pictures a second")
        movie.parent.mkdir(parents=True, exist_ok=True); part = movie.with_name("part.mp4")
        done = subprocess.run([sys.executable, str(ENGINE / "film.py"), str(written), str(part), "--art", str(work / "art"), "--voice", voice, "--size", SIZES[shape], "--workers", str(workers)],
                              cwd=ENGINE, env=env, timeout=max(until - time.time(), 1), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(done.stdout[-3000:], flush=True)
        if done.returncode: raise Unfilmed(done.stdout[-3000:])
        part.replace(movie); took = max(took, time.time() - began)
    return {shape: proof(movie, SIZES[shape]) for shape, movie in movies.items()}


def proof(movie, size):
    seen = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height", "-of", "json", str(movie)],
                                     stdout=subprocess.PIPE, text=True, check=True).stdout)
    kinds = {s["codec_type"]: s for s in seen["streams"]}; picture = kinds.get("video", {})
    if picture.get("codec_name") != "h264" or "audio" not in kinds or f"{picture.get('width')}x{picture.get('height')}" != size or float(seen["format"]["duration"]) < 2:
        movie.unlink(); raise Unfilmed(f"the film is not a {size} movie with sound")
    return {"status": "CERTIFIED", "checks": {"video_stream": True, "audio_stream": True, "geometry": True}, "duration": float(seen["format"]["duration"])}


class Unfilmed(RuntimeError): """The engine could not film this plan; its words say why."""


def planned(script, work, env, until):
    """A plan, whatever happens. The words typed on pages are the last thing left."""
    out = work / "plan.json"
    has_director = bool(env.get("ANTHROPIC_API_KEY") or env.get("NEON_AI_GATEWAY_TOKEN") and env.get("NEON_AI_GATEWAY_BASE_URL"))
    if not has_director: say("there is no AI director on this machine, so code stages the film")
    for free in ([False, True] if has_director else [True]):
        try:
            subprocess.run([sys.executable, str(PLANNER / "direct.py"), str(script), str(out), "--always", *(["--free"] if free else ["--cents", str(MOST_CENTS), "--seconds", str(MOST_PLANNING - 90)])],
                           cwd=PLANNER, env=env, timeout=max(min(MOST_PLANNING if not free else 240, until - time.time()), 1), check=True)
            return json.loads(out.read_text())
        except (subprocess.SubprocessError, OSError, ValueError) as error: say("staging by code failed:" if free else "the director failed:", error)
    return pages().words(script.read_text())


def pages():
    sys.path.insert(0, str(PLANNER))
    import settle
    return settle


def filmed(plan, voice, speed, work, movies, until, env):
    """The film. A scene the engine cannot draw becomes a page and the film is tried again; at the end every scene is one."""
    for n in range(MOST_TRIES):
        try: return plan, film(plan, voice, speed, work, movies, until, env)
        except Unfilmed as error:
            settle = pages(); left = {b["id"] for b in plan["beats"] if b["shot"] != "document"}
            if not left:   # a film of pages has nothing left to give up; the machine may only have stumbled
                say("trying the pages once more, more gently"); return plan, film(plan, voice, speed, work, movies, until, env, workers=2)
            if n < MOST_TRIES - 2 and "NO PICTURE " in str(error):
                say("not to be had:", str(error)[str(error).rindex("NO PICTURE ") + 11:].strip()[:500]); plan, bad = settle.without(plan, str(error)[str(error).rindex("NO PICTURE "):])
            else: bad = left if n >= MOST_TRIES - 2 else settle.blamed(str(error), plan)
            if bad: say("typed on a page instead:", ", ".join(sorted(bad))); plan = settle.pages(plan, bad)
            for movie in movies.values(): movie.unlink(missing_ok=True)   # every shape shows the same film
    raise Unfilmed("no plan could be filmed")


def paperlight(job, params):
    if str(params.get("voiceFile") or "").strip(): say("a documentary is read by one of the site's voices; the recording was not used")
    until = time.time() + MOST_SECONDS; work = job / "paperlight"; work.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ); plan = params.get("plan")
    if not plan:
        script = work / "script.txt"; script.write_text(str(params["script"]))
        progress(job, "direction", 1, "Directing the scenes")
        plan = planned(script, work, env, until)
    progress(job, "render", 3, "Filming the paper scenes")
    movies = {s: job / "out" / s / "film.mp4" for s in shapes(params)}
    plan, quality = filmed(plan, str(params.get("voice") or "daniel"), float(params.get("speed") or 1), work, movies, until, quiet(env))
    say("filmed", json.dumps([b["shot"] for b in plan["beats"]]))
    progress(job, "packaging", 5, "Packaging outputs")
    credits = work / "art/credits.json"
    (job / "out/manifest.json").write_text(json.dumps({
        "schema": "PaperlightDocumentaryDeliveryV1", "engine": "paperlight", "outputs": {s: str(m) for s, m in movies.items()}, "format_quality": quality,
        "certification": {"status": "CERTIFIED"},
        "artifacts": [{"name": "picture-credits.json", "kind": "PICTURE_CREDITS_JSON", "mimeType": "application/json", "path": str(credits)}] if credits.is_file() else [],
    }, indent=1) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("script", type=Path); p.add_argument("out", type=Path)
    p.add_argument("--voice", default="daniel", help="one of the cast in speaker/voices.json"); p.add_argument("--speed", type=float, default=1); p.add_argument("--shapes", nargs="+", choices=SIZES, default=list(SIZES)); q = p.parse_args()
    q.out.mkdir(parents=True, exist_ok=True); text = q.script.read_text()
    paperlight(q.out.resolve(), {**({"plan": json.loads(text)} if q.script.suffix == ".json" else {"script": text}), "voice": q.voice, "speed": q.speed, "aspects": q.shapes})


if __name__ == "__main__": main()
