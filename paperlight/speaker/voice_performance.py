"""Shared voice-performance selection for cast narration.

This module deliberately does not direct the visual character performance. It
chooses the vocal reference, safe post-synthesis shaping, and conversational
pause rhythm. Unsupported vocal acting controls are not exposed as fake knobs.
"""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

EMOTION_ROOT = Path(__file__).with_name('cast-voices') / 'emotional'

# Production reads are broader than the available reference labels. Keep the
# mapping conservative: use an emotional reference only when it is close enough
# to the intended read. Neutral reads keep the original base recording.
READ_REFERENCE = {
    'neutral': 'neutral',
    'warm': 'calm',
    'question': 'neutral',
    'curious': 'neutral',
    'punchline': 'happy',
    'happy': 'happy',
    'playful': 'happy',
    'amused': 'happy',
    'confident': 'enthused',
    'determined': 'enthused',
    'excited': 'excited',
    'triumphant': 'excited',
    'serious': 'neutral',
    'skeptical': 'worried',
    'embarrassed': 'confused',
    'tender': 'calm',
    'sad': 'sad',
    'surprised': 'surprised',
    'surprise': 'surprised',
    'angry': 'angry',
    'worried': 'worried',
    'calm': 'calm',
}

# Shared conversational rhythm for chunk-based narration engines. Stage shows
# already use the beat timing in READS; these multipliers apply the same broad
# performance intention where narration is synthesized as separate chunks.
PAUSE_SCALE = {
    'excited': .75, 'triumphant': .75, 'surprised': .85,
    'punchline': .85, 'playful': .85, 'amused': .90,
    'determined': .90, 'confident': .95, 'warm': 1.10,
    'skeptical': 1.15, 'serious': 1.20, 'embarrassed': 1.25,
    'tender': 1.25, 'sad': 1.35,
}

WEAK_READS = {'neutral', 'question', 'curious', 'serious'}


def smooth_reads(reads, texts):
    """Keep short connective phrases from resetting the emotional arc.

    A sentence such as "I saw it." should not flip back to flat neutral for one
    second when the rest of the same conversational turn is excited. Longer
    exposition remains independently directed.
    """
    smoothed = list(reads)
    for index, read in enumerate(reads):
        if read not in WEAK_READS:
            continue
        words = len(texts[index].split()) if index < len(texts) else 0
        if words > 7:
            continue
        neighbor = None
        if index + 1 < len(reads) and reads[index + 1] not in WEAK_READS:
            neighbor = reads[index + 1]
        elif index and reads[index - 1] not in WEAK_READS:
            neighbor = reads[index - 1]
        if neighbor is not None:
            smoothed[index] = neighbor
    return smoothed


def dominant_read(reads):
    strong = [read for read in reads if read not in WEAK_READS]
    if not strong:
        return reads[-1] if reads else 'neutral'
    counts = Counter(strong)
    return max(counts,key=counts.get)


def turn_gap(current, following):
    gap = .28
    if current in {'sad','tender','skeptical','serious','embarrassed'}:
        gap += .10
    if following in {'surprised','excited','playful','punchline'}:
        gap -= .05
    if current in {'surprised','excited','playful','punchline'} and following in {'surprised','excited','playful','punchline'}:
        gap -= .04
    return round(max(.18,min(.44,gap)),3)


def pause_after(read, terminal=False):
    base = .30 if terminal else .22
    return round(base * PAUSE_SCALE.get(read, 1.), 3)


@dataclass(frozen=True)
class VoicePerformance:
    actor: str
    read: str
    reference_emotion: str
    reference_path: Path | None
    postprocess_read: str

    @property
    def uses_emotional_reference(self):
        return self.reference_path is not None


def emotional_reference(actor, emotion):
    if emotion == 'neutral':
        return None
    path = EMOTION_ROOT / actor / (emotion + '.ogg')
    return path if path.is_file() else None


def performance_for(actor, read):
    """Resolve one production read into reference and shaping direction.

    The lookup is actor-agnostic: any of the 32 cast voices can use emotional
    references when a matching directory is present. Missing references fall
    back safely to the actor's original base recording.
    """
    read = read if read in READ_REFERENCE else 'neutral'
    emotion = READ_REFERENCE[read]
    reference = emotional_reference(actor, emotion)
    # Emotional references already carry cadence, pitch movement and intensity.
    # Layering the older read-specific contour on top makes voices strained, so
    # conditioned lines use neutral cleanup/post-processing instead.
    postprocess = 'neutral' if reference is not None else read
    return VoicePerformance(
        actor=actor,
        read=read,
        reference_emotion=emotion,
        reference_path=reference,
        postprocess_read=postprocess,
    )
