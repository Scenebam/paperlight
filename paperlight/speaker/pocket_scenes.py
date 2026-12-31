"""Pocket dialogue. Keep one verified source throughout a character's reads."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import os
import re
import tempfile

import numpy as np

from voice_performance import performance_for

RATE = 24000
ROOT = Path(__file__).with_name('cast-voices')
VERSION = 'pocket-scenes-2'
TEMPS = {
    'warm': .42, 'neutral': .42, 'playful': .51, 'amused': .49, 'excited': .53,
    'question': .49, 'curious': .49, 'confident': .42, 'sad': .35, 'tender': .36,
    'serious': .39, 'angry': .49, 'surprised': .53, 'punchline': .5,
    'skeptical': .46, 'embarrassed': .4, 'surprise': .53, 'worried': .39,
    'thoughtful': .38, 'triumphant': .52, 'determined': .46, 'calm': .38,
}


@lru_cache(1)
def catalog():
    return json.loads((ROOT / 'voice-sources.json').read_text())['voices']


def recording(actor):
    row = catalog()[actor]
    root = Path(os.environ.get('POCKET_CAST_DIR') or ROOT)
    file = root / (actor + '.wav')
    if not file.exists():
        file = ROOT / (actor + '.wav')
    wav = file.read_bytes()
    # A trusted operator may still explicitly override a recording. Its bytes
    # participate in the cache key. A job can only request a known cast ID.
    if file.parent == ROOT and hashlib.sha256(wav).hexdigest() != row['sha256']:
        raise ValueError(f'Wrong Pocket recording for {actor} in {file.parent}')
    return wav


def beats(text):
    # Keep short sentences within a thought together. Respect explicit line breaks.
    for line in text.splitlines():
        line = ' '.join(line.split())
        while len(line) > 158:
            cuts = [m.end() for m in re.finditer(r'[!?.;:,](?= )', line[:159]) if m.end() >= 55]
            cut = cuts[-1] if cuts else line.rfind(' ', 0, 159)
            if cut < 1:
                cut = 158
            yield line[:cut].strip()
            line = line[cut:].strip()
        if line:
            yield line


def take(model, speaker, text, temperature, seed):
    unsettled = None  # a whole take whose last sound had not quite died away
    for attempt in range(3):
        audio, rate = model.create(text, voice=speaker, temperature=temperature,
                                   decode_steps=4, seed=seed + attempt * 17)
        if rate != RATE or not np.isfinite(audio).all() or len(audio) < RATE // 10:
            continue
        peak = np.max(np.abs(audio))
        if peak < .005:
            continue
        # Reject a truncated syllable. Trim only excess quiet at the end.
        tail = np.max(np.abs(audio[-480:]))
        if tail > .045:
            if unsettled is None or tail / peak < unsettled[0]:
                unsettled = tail / peak, audio
            continue
        last = np.flatnonzero(np.abs(audio) > .003)[-1]
        audio = audio[:last + 1 + int(.15 * RATE)].copy()
        audio[-120:] *= np.linspace(1, 0, 120)
        return audio
    # Some last words ("... 500.") are still sounding when every take stops. The
    # quietest ending is faded out: one line must not cost the customer the film.
    if unsettled is not None and unsettled[0] < .5:
        audio = unsettled[1].copy()
        audio[-960:] *= np.linspace(1, 0, 960) ** 2
        return np.concatenate([audio, np.zeros(int(.13 * RATE), audio.dtype)])
    raise ValueError('Pocket returned an empty, invalid or unfinished take')


def render(actor, text, read, model_path, model_sha, pocket, reference, cache):
    wav = recording(actor)
    # The model copies how a recording is spoken, not only who speaks it, so a
    # sad line is given this voice sounding sad.
    own = Path(os.environ.get('POCKET_CAST_DIR') or ROOT) / (actor + '.wav')
    feeling = None if own.parent != ROOT and own.exists() else performance_for(actor, read).reference_path  # somebody's own recording is used for every read
    if feeling:
        wav = feeling.read_bytes()
    sections = list(beats(text))
    if not sections:
        raise ValueError('Empty Pocket dialogue')
    key = hashlib.sha256(wav + json.dumps([VERSION, model_sha, actor, sections, read,
                                           TEMPS.get(read, .42)]).encode()).hexdigest()
    path = cache / (key + '.npy')
    if path.is_file():
        return np.load(path, allow_pickle=False)
    model = pocket(model_path)
    speaker = reference(model_path, wav)
    pieces = []
    for i, line in enumerate(sections):
        if i:
            pieces.append(np.zeros(round(RATE * (.4 if sections[i-1].endswith('?') else .28)), 'f'))
        temperature = .7 if feeling else TEMPS.get(read, .42)
        if read == 'neutral' and line.endswith(('?', '!')):
            temperature = .49
        pieces.append(take(model, speaker, line, temperature, 42155 + 131*i))
    audio = np.concatenate(pieces).astype('f')
    # One level adjustment for the whole turn, preserving the relative dynamics.
    audio *= min(3., .80 / max(.01, np.max(abs(audio))))
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
        np.save(f, audio)
    os.replace(f.name, path)
    return audio
