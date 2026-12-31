"""Speaks the plan, finds when each cue word is said, and lays the paper sounds and music under it."""
import hashlib
import os
import re
import subprocess
from pathlib import Path

import numpy as np

import acts
import cases
import counters
import figure
import money
import tally
import travel
from direct import payday
from say import spoken as aloud

HERE = Path(__file__).parent
RATE = 48000
MUSIC = HERE / "music"
VOICES = HERE / "voices"   # a short clean recording here, NAME.mp3 or NAME.wav, is a narrator called NAME
SOUNDS = {"slap": ("paper-floppy", .5), "slide": ("paper-flutter-2", .42), "flap": ("paper-flutter-1", .5), "unroll": ("page-turn-2", .5), "thud": ("paper-tap-1", .9), "tap": ("paper-tap-2", .8), "stamp": ("rubber-stamp", .95), "rip": ("paper-scraps", 1.0),
          "marker": ("felt-line-1", .7), "pin": ("pin-cork-push", .8), "string": ("felt-line-2", .16), "flick": ("paper-tap-2", .4), "clack": ("paper-tap-1", .45), "whoosh": ("paper-flutter-1", .3), "page": ("page-turn-1", .75)}


def read(path, rate=RATE):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4").copy()


def heard(*paths):
    """The first of these recordings that can be read. A lost sound is only that; the film is made without it."""
    for p in paths:
        try:
            if len(a := read(p)): return a
        except (subprocess.CalledProcessError, OSError): pass
    print(f"NO SOUND {Path(paths[0]).name}" if paths else "NO SOUND", flush=True); return np.zeros(RATE, "f4")


def weight(word):
    """Rough spoken length: syllables count, digits are read out."""
    w = re.sub(r"[^\w]", "", word); return max(1, len(re.findall(r"[aeiouy]+", w.lower())) + 2 * len(re.findall(r"\d", w))) + .09 * len(w)


def place_words(text, audio, rate, said=None):
    """Word times from the pauses the voice really made at punctuation, evened out by syllables between them."""
    hop = rate // 100; e = np.array([np.sqrt(np.mean(audio[i:i + hop] ** 2)) for i in range(0, len(audio) - hop, hop)]); loud = e > max(e.max() * .035, 1e-4); on = np.flatnonzero(loud)
    first, last = on[0] / 100, (on[-1] + 1) / 100; gaps, i = [], on[0]
    while i < on[-1]:
        if not loud[i]:
            j = i
            while not loud[j]: j += 1
            if j - i >= 9: gaps.append((i / 100, j / 100))
            i = j
        i += 1
    words = text.split(); w = np.array([sum(weight(y) for y in x.split()) for x in said or words]); ends = np.cumsum(w) / w.sum(); marks = [(first, 0)]; quiet = sum(b - a for a, b in gaps); talk = last - first - quiet; used = 0
    spoken = lambda t: t - first - sum(min(b, t) - a for a, b in gaps if a < t); cuts = [i for i, x in enumerate(words[:-1]) if re.search(r"[.,;:?!]$", x)]; anchor = {}
    for i in cuts:
        near = [(abs(spoken(a) - ends[i] * talk), g) for g, (a, b) in enumerate(gaps) if g >= used]
        if near and min(near)[0] < .9: g = min(near)[1]; anchor[i] = gaps[g]; used = g + 1
    times, start, k = [], first, 0
    for i in [*anchor, len(words) - 1]:
        stop, nxt = anchor.get(i, (last, last)); part = w[k:i + 1]; at = start + np.concatenate([[0], np.cumsum(part)]) / part.sum() * (stop - start); times += [(float(a), float(b)) for a, b in zip(at, at[1:])]; start, k = nxt, i + 1
    return times


def narrate(plan, voice, work):
    """One take per beat. Returns each beat's start, end and cue times, and the narration track."""
    store = Path(os.environ.get("PAPERLIGHT_VOICE_CACHE", work)); store.mkdir(parents=True, exist_ok=True); model = state = None; clocks, track, now = [], [], .35
    track.append(np.zeros(int(now * RATE), "f4"))
    for b in plan["beats"]:
        said_as = aloud(b["narration"]); line = " ".join(said_as) if said_as != b["narration"].split() else b["narration"]
        f = store / ("say-" + hashlib.sha1((voice + "|2|" + line).encode()).hexdigest()[:16] + ".npy")
        if not f.exists():
            if model is None:
                import torch
                from pocket_tts import TTSModel
                torch.set_num_threads(4); model = TTSModel.load_model(); ref = next((p for e in ("mp3", "wav") if (p := VOICES / f"{voice}.{e}").exists()), None)
                try: state = model.get_state_for_audio_prompt(str(ref) if ref else voice)
                except Exception: state = model.get_state_for_audio_prompt("alba")
            a = model.generate_audio(state, line).detach().cpu().numpy().ravel(); raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(model.sample_rate), "-ac", "1", "-i", "-", "-ar", str(RATE), "-f", "f32le", "-"], input=a.astype("f4").tobytes(), capture_output=True, check=True).stdout
            np.save(f, np.frombuffer(raw, "f4"))
        a = np.load(f); t = place_words(b["narration"], a, RATE, said_as); lead, tail = max(t[0][0] - .10, 0), t[-1][1] + .12; a = a[int(lead * RATE):int(tail * RATE)]; t = [(x - lead + now, y - lead + now) for x, y in t]; words = b["narration"].split(); clean = lambda s: re.sub(r"[^\w]+", " ", s.lower()).split(); flat = [" ".join(clean(w)) for w in words]; cue = {}
        for c in cues(b):
            q = " ".join(clean(c)); hit = next((i for i in range(len(flat)) if " ".join(x for x in flat[i:] if x).startswith(q)), None)
            if hit is not None: cue[c] = t[hit][0]
        hold = {"scale": 1.0, "multiply": .9, "route": .7}.get(b["shot"], .42) + 1.0 * any(q.get("change_cue") for q in b.get("assets") or []); said = now + len(a) / RATE; f = b.get("flow")
        hold = max([hold] + [cue.get(q["poses_cue"], now) + 1.2 - said for q in b.get("assets") or [] if q.get("poses_cue")])
        if money.alone(b): hold = max(hold, max(cue.get(money.alone(b).get("cue"), now), now + 1.4) + 2.1 - said)
        if f and f.get("edges"): hold = max(hold, payday(f, lambda e: cue.get(e.get("cue"), now)) - said)
        if b["shot"] in travel.MONEY_TRAVEL_SHOTS:
            start = now - .12 if clocks else 0.0
            hold = max(hold, travel.finish(b, lambda q, dt: cue.get(q.get("cue"), start + dt), start) + .12 - said)
        for q in b.get("assets") or []:   # the pen has time to go round
            if b["shot"] == "document" and (q.get("document") or {}).get("key_line"): hold = max(hold, max(cue.get(q["document"].get("key_cue"), now), cue.get(q.get("cue"), now) + .4) + 2.0 - said)
        steps = (b.get("figure") or {}).get("steps") or []
        if steps: hold = max(hold, figure.times(steps, lambda q: cue.get(q["cue"], now), now)[-1] + 2.2 - said)
        if b["shot"] in tally.SHOTS:
            start = now - .12 if clocks else 0.0
            hold = max(hold, tally.hold(b, lambda q: cue.get(q["cue"], start), start) + .12 - said)
        if b["shot"] in counters.SHOTS:
            start = now - .12 if clocks else 0.0
            hold = max(hold, counters.hold(b, lambda q: cue.get(q["cue"], start), start) + .12 - said)
        if b["shot"] in cases.SHOTS:
            start = now - .12 if clocks else 0.0
            hold = max(hold, cases.hold(b, lambda q: cue.get(q["cue"], start), start) + .12 - said)
        lands = now
        for q in (b.get("trend") or {}).get("points") or []:   # figures said in a rush still land one by one
            if q.get("cue"): lands = max(cue.get(q["cue"], now), lands + .55); hold = max(hold, lands + 1.9 - said)
        for q in acts.listed(b): hold = max(hold, cue.get(q.get("cue"), now) + acts.LASTS[q["verb"]] + .35 - said)
        if b.get("answer"): hold = max(hold, cue.get(b["answer"].get("cue"), now) + 1.9 - said)
        for q in b.get("assets") or []:   # what comes out from under a cover is looked at before the page turns
            if (q.get("cover") or {}).get("off_cue"): hold = max(hold, cue.get(q["cover"]["off_cue"], now) + 1.9 - said)
        clocks.append({"start": 0.0 if not clocks else now - .12, "end": now + len(a) / RATE + hold - .12, "cue": cue}); track += [a, np.zeros(int(hold * RATE), "f4")]; now += len(a) / RATE + int(hold * RATE) / RATE
    clocks[-1]["end"] += .9; track.append(np.zeros(int(1.1 * RATE), "f4")); return clocks, np.concatenate(track)


def cues(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ("cue", "key_cue", "change_cue", "poses_cue", "peek_cue", "off_cue", "drop_cue", "push_cue", "fall_cue", "end_cue", "jam_cue", "cut_cue", "break_cue") and v: yield v
            elif k != "open" and (k != "board" or isinstance(v, dict) and "clues" in v): yield from cues(v)   # the money board also holds other beats' words
    elif isinstance(x, list):
        for v in x: yield from cues(v)


def noise(n, low, high, r):
    """Hiss between two pitches, made here so that no recording is needed."""
    f = np.fft.rfft(r.standard_normal(n)); hz = np.fft.rfftfreq(n, 1 / RATE); a = np.fft.irfft(f * np.clip(hz / low, 0, 1) ** 2 / (1 + (hz / high) ** 4), n); return (a / (np.abs(a).max() + 1e-9)).astype("f4")


AIR = {"rain": (900, 5200, .30), "storm": (350, 4200, .42), "wind": (120, 620, .42), "dust": (120, 480, .34), "snow": (100, 380, .16)}


def weathered(fx, kind, start, end, r, force=None, far=False):
    """The sound of the air, swelling as the gusts do and as hard as it comes down. From inside a room it is low and dull."""
    if kind not in AIR: return
    low, high, g = AIR[kind]; low, high, g = (low * .4, high * .22, g * .55) if far else (low, high, g); a = max(int(start * RATE), 0); m = min(int((end - start) * RATE), len(fx) - a)
    if m > RATE // 2: t = np.arange(m) / RATE; steps = np.linspace(start, end, 80); hard = np.interp(t + start, steps, [force(q) for q in steps]).astype("f4") if force else 1.0; fx[a:a + m] += noise(m, low, high, r) * hard * g * (.75 + .25 * np.sin(t * .9)) * np.clip(np.minimum(t, t[-1] - t) / .4, 0, 1)


def mix(plan, scenes, words, total, work, cut):
    n = int(total * RATE) + RATE; fx = np.zeros(n, "f4"); bank = {k: heard(HERE / f"assets/sfx/{f}.mp3") * g for k, (f, g) in SOUNDS.items()}; r = np.random.default_rng(3); bank["thunder"] = noise(3 * RATE, 28, 95, r) * np.exp(-np.arange(3 * RATE) / RATE * 1.5).astype("f4") * 1.1
    events = [e for s in scenes for e in s.sounds] + [(s.end, "page", 1) for s, after in zip(scenes, scenes[1:]) if not after.joined]
    for at, k, g in events:
        a = bank[k]; a = np.interp(np.arange(0, len(a) - 1, r.uniform(.92, 1.09)), np.arange(len(a)), a); i = max(int(at * RATE), 0); m = min(len(a), n - i)
        if m > 0: fx[i:i + m] += a[:m] * g * r.uniform(.8, 1)
    for s in scenes:
        if getattr(s, "air", None): weathered(fx, s.air, s.start, s.end, r, getattr(s, "force", None))
        if getattr(s, "muffled", None): weathered(fx, s.muffled[0], s.start, s.end, r, s.muffled[1], True)
    voice = np.zeros(n, "f4"); m = min(n, len(words)); voice[:m] = words[:m]; voice *= .13 / (np.sqrt(np.mean(voice[np.abs(voice) > .01] ** 2)) + 1e-6)
    tune = heard(MUSIC / f"{plan.get('music', 'cold-vault')}.mp3", *sorted(MUSIC.glob("*.mp3"))); tune = np.tile(tune, int(np.ceil(n / len(tune))))[:n]; tune *= .042 / (np.sqrt(np.mean(tune ** 2)) + 1e-6)
    hop = RATE // 50; env = np.repeat(np.sqrt(np.convolve(np.add.reduceat(voice ** 2, np.arange(0, n, hop)) / hop, np.ones(15) / 15, "same")), hop)[:n]; tune *= 1 - .5 * np.clip(env / .1, 0, 1); fade = np.clip((total - np.arange(n) / RATE) / 1.4, 0, 1)
    out = np.tanh((voice + fx * .42 + tune) * 1.15) * fade * .95; raw = out[:int(total * RATE)].astype("f4").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-ac", "2", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", str(RATE), str(Path(work) / "mix.wav")], input=raw, check=True)
