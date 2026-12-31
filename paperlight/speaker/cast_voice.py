#!/usr/bin/env python3
"""Shared licensed cast-voice narration for SceneBam engines.

The public voice IDs are the 32 licensed Pocket cast voices in voice-sources.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCES_FILE = HERE / "cast-voices/voice-sources.json"
RATE = 24000

DEFAULT_VOICE = "amara"
BAM_LIVE_READS = frozenset({
    "warm", "curious", "playful", "confident", "tender", "serious", "excited", "neutral",
})


def cast_voice_ids() -> set[str]:
    try:
        data = json.loads(SOURCES_FILE.read_text())
        return set((data.get("voices") or {}).keys())
    except OSError:
        return set()


def canonical_voice(voice: str | None, default: str = DEFAULT_VOICE) -> str:
    raw = (voice or "").strip().lower().removeprefix("cast-")
    if raw in cast_voice_ids():
        return raw
    return default


def voice_gender(voice: str | None) -> str:
    actor = canonical_voice(voice)
    index = HERE / "voices.json"
    try:
        data = json.loads(index.read_text())
        match = next((item for item in data.get("voices", []) if item.get("id") == actor), None)
        if match and match.get("gender") in {"female", "male"}:
            return match["gender"]
    except OSError:
        pass
    return "female"


def is_known_voice(voice: str | None) -> bool:
    raw = (voice or "").strip().lower().removeprefix("cast-")
    return raw in cast_voice_ids()


def _soundtrack():
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import reading
    return reading


def narration_chunks(text: str, limit: int = 240) -> list[str]:
    """Speakable sentence-sized chunks, preserving intentional line breaks."""
    chunks: list[str] = []
    for line in text.splitlines():
        line = " ".join(line.split())
        if not line:
            continue
        parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", line) if p.strip()]
        for part in parts:
            while len(part) > limit:
                cut = max(part.rfind(", ", 0, limit), part.rfind("; ", 0, limit), part.rfind(" ", 0, limit))
                if cut < 60:
                    cut = limit
                chunks.append(part[:cut].strip())
                part = part[cut:].strip()
            if part:
                chunks.append(part)
    return chunks


def narration_plan(text: str) -> tuple[list[str], list[str]]:
    sound = _soundtrack()
    chunks = narration_chunks(text)
    reads = sound.performance_smooth_reads([sound.narration_delivery(chunk) for chunk in chunks], chunks)
    return chunks, reads


def dominant_narration_read(reads: list[str]) -> str:
    return _soundtrack().performance_dominant_read(reads)


def conversation_turn_gap(current: str, following: str) -> float:
    return _soundtrack().performance_turn_gap(current, following)


def write_wav(path: Path, audio: np.ndarray, rate: int = RATE, *, normalize_peak: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max(0.01, float(np.max(np.abs(audio))) if len(audio) else 0.01)
    # Cap an ongoing performance without raising quiet sentences to the
    # loudness of an excited reply. Finished exports keep peak normalization.
    denominator = peak if normalize_peak else max(peak, 0.82)
    pcm = (np.clip(audio / denominator * 0.82, -1, 1) * 32760).astype("<i2")
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "NONE"))
        stream.writeframes(pcm.tobytes())


def synth_cast_voice(
    text: str,
    out_wav: Path,
    voice: str | None = DEFAULT_VOICE,
    speed: float = 1.0,
    *,
    live: bool = False,
    live_read: str | None = None,
    read: str | None = None,
) -> float:
    """Synthesize a licensed cast voice. Live intent is metadata, never spoken."""
    actor = canonical_voice(voice)
    if live_read is None:
        chunks, reads = narration_plan(text)
        if read in _soundtrack().PERFORMANCE_READS:  # the plan says how; otherwise the words decide
            reads = [read] * len(chunks)
    else:
        if not live or not isinstance(live_read, str) or live_read not in BAM_LIVE_READS:
            raise ValueError("Unsupported BAM Live delivery read")
        chunks = narration_chunks(text)
        reads = [live_read] * len(chunks)
    if not chunks:
        raise ValueError("VOICE_REQUIRED: script produced no narration text")
    sound = _soundtrack()
    pieces: list[np.ndarray] = []
    groups: list[tuple[str, str, bool]] = list(zip(chunks, reads, [True] * len(chunks)))
    if 1 < len(chunks) <= 6 and len(" ".join(chunks)) <= 340:
        groups = [(" ".join(chunks), sound.performance_dominant_read(reads), False)]
    for index, (chunk, read, chunked_pause) in enumerate(groups):
        audio = sound.speak("pocket/cast-" + actor, chunk, read)
        pieces.append(audio.astype("<f4", copy=False))
        if chunked_pause and index + 1 < len(groups):
            pause = sound.performance_pause_after(read, terminal=chunk.endswith(("!", "?")))
            pieces.append(np.zeros(round(RATE * pause), dtype="<f4"))
    audio = np.concatenate(pieces) if pieces else np.zeros(0, dtype="<f4")
    if not len(audio):
        raise ValueError("VOICE_EMPTY: cast voice produced no speech")
    out_wav = Path(out_wav)
    speed = min(2.0, max(0.6, float(speed or 1.0)))
    if abs(speed - 1.0) < 0.01:
        write_wav(out_wav, audio, normalize_peak=not live)
    else:
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix=".wav", dir=out_wav.parent, delete=False) as tmp:
            raw = Path(tmp.name)
        try:
            write_wav(raw, audio, normalize_peak=not live)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw),
                            "-filter:a", f"atempo={speed:.4f}", str(out_wav)], check=True)
        finally:
            raw.unlink(missing_ok=True)
    return len(audio) / RATE / speed
