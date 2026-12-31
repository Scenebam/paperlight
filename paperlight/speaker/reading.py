"""How a line should be read, and the cast voice model that reads it."""
from functools import lru_cache
from pathlib import Path
import hashlib
import os
import re
import subprocess
import sys

import numpy as np

import pocket_scenes
from voice_performance import pause_after as performance_pause_after, smooth_reads as performance_smooth_reads, dominant_read as performance_dominant_read, turn_gap as performance_turn_gap, READ_REFERENCE as PERFORMANCE_READS

RATE = 24000


MODEL_SHA = 'b157f4a949477df83f9d0a141d5bc68de7aa2a6c9dfd3dcdc49c0642e6a66e4c'


@lru_cache(1)
def pocket(path):
    import sys
    if (path.parent / 'src/pocket_tts_onnx').is_dir():
        sys.path.insert(0, str(path.parent / 'src'))
    from pocket_tts_onnx import PocketTTS
    with path.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=MODEL_SHA:
            raise ValueError('Pocket model differs from the reviewed English export')
    return PocketTTS(path,num_threads=3)


READS = {
    'neutral': (1.06,1.,5), 'warm': (1.04,.98,6),
    'question': (1.04,1.,8), 'curious': (1.04,1.,8),
    'punchline': (1.02,1.03,7), 'playful': (1.07,1.02,5),
    'amused': (1.06,1.,6), 'confident': (1.05,1.03,5),
    'determined': (1.06,1.03,5), 'excited': (1.09,1.07,5),
    'triumphant': (1.07,1.07,7), 'serious': (.99,.96,9),
    'skeptical': (.99,.97,9), 'embarrassed': (1.,.92,9),
    'tender': (.99,.94,10), 'sad': (.97,.88,12),
    'surprised': (1.08,1.05,6),
}
QUESTION_OPENERS = re.compile(r'^(name|which|what|who|whose|why|how|would|rank|tell me)\b',re.I)


def delivery(cue, episode=None):
    if cue.get('listener'):
        return 'punchline'
    text = cue['text'].rstrip()
    lower = text.lower()
    setting = (episode or {}).get('set',cue.get('set',''))
    actor = cue.get('actor','')
    explicit = cue.get('emotion')
    if any(word in lower for word in ('wins','takes the round','champion')):
        return 'triumphant'
    if text.endswith('!'):
        return 'tender' if setting=='dating' and 'choose' in lower else 'excited'
    if text.endswith('?'):
        return 'skeptical' if re.search(r'\breally\b|\bsure\b|\bor what\b',lower) else 'question'
    if actor=='host' and QUESTION_OPENERS.search(text):
        return 'curious' if lower.startswith(('rank','who','whose','what if')) else 'question'
    if explicit=='sad':
        return 'sad'
    if explicit=='embarrassed':
        return 'embarrassed'
    if setting=='dating' and re.search(r'\b(date|love|promise|heart|choose|bill)\b',lower):
        return 'tender' if re.search(r'\b(promise|choose|love|heart)\b',lower) else 'playful'
    if re.search(r'\b(sorry|afraid|unfortunately|lost|losing|missed|painful)\b',lower):
        return 'sad'
    if re.search(r'\b(?:awkward|embarrassed|oops)\b|please,|don\'t tell',lower):
        return 'embarrassed'
    if explicit=='amused':
        return 'playful'
    if explicit=='determined':
        if actor!='host' and re.search(r'\b(risk|budget|documentation|advice|conviction|agree|believe|mean(?:ing)?)\b',lower):
            return 'serious'
        return 'confident' if actor!='host' else 'determined'
    if explicit in READS:
        return explicit
    if re.search(r'\b(risk|budget|documentation|advice|conviction|agree|believe|mean(?:ing)?)\b',lower):
        return 'serious'
    if re.search(r'\b(only if|what if|i promise|maybe|cope|zoom out|rotate)\b',lower):
        return 'playful'
    if actor=='host':
        return 'warm'
    return 'neutral'


def narration_delivery(text):
    """Infer the performance read for long-form cast narration.

    Stage cues often carry explicit emotion metadata. Podcasts, explainers and
    other user scripts usually do not, so a bare neutral fallback wastes most
    of the directed Pocket prosody system. This classifier stays conservative:
    explicit stage delivery remains authoritative, while unannotated narration
    receives the closest broad read from the existing READS vocabulary.
    """
    base = delivery({'text': text, 'actor': 'narrator'})
    lower = ' '.join((text or '').lower().replace('’',"'").replace('…','...').split())
    if not lower:
        return 'neutral'
    def has(pattern):
        return re.search(pattern, lower) is not None

    # Story meaning outranks punctuation. A question can be fearful, an
    # exclamation can be disappointment, and a calm sentence can be a threat.
    if has(r'\b(sorry|unfortunately|lost|losing|missed|painful|too late|slipped away|failed|failure|gone|disappointed|disappointment)\b'):
        return 'sad'
    if has(r'\b(worried|worry|danger|dangerous|threat|watched|watching|someone else|lower your voice|something is wrong|not safe|unsafe|they may already know|panic|panicked|cancel)\b') or has(r'\bsomeone (?:else )?(?:left|already knows)\b'):
        return 'skeptical'
    if has(r'\b(maybe|perhaps|unsure|whether|might|could be|not sure|uncertain|don\'t know|do not know|unclear)\b|^wait\.\.\.'):
        return 'skeptical'
    if has(r'\b(oops|my fault|that was an accident|it was an accident)\b'):
        return 'embarrassed'
    if has(r'\b(haha|ha!|joking|teasing|ridiculous|absurd|just saying|of course it was|of course you did|of course you were|excellent timing|smug|in my defence|in my defense|pleased with yourself|innocent explanations|right on time|suspiciously)\b'):
        return 'playful'
    positive_surprise = has(r'\b(amazing|incredible|wonderful|fantastic|thrilled|finally)\b')
    if not positive_surprise and has(r'\b(can\'t believe|cannot believe|couldn\'t believe|could not believe|never there|suddenly|appeared|impossible|what\?|wait, what|what is that|what was that)\b'):
        return 'surprised'
    if lower.startswith('wait,') and lower.endswith('?'):
        return 'surprised'
    if has(r'\b(listen carefully|exactly|no excuses|must|we do this properly|do it properly|stay focused|no heroics|still finish|we can finish)\b'):
        return 'determined'
    if base != 'neutral':
        return base
    if has(r'\b(welcome|hello|hi everyone|good morning|good afternoon|good evening)\b'):
        return 'warm'
    if has(r'\b(difficult|hard|hardest|stuck|struggling|struggle|challenge|fear|afraid|risk|risky|problem|doubt|painful|pressure|pressured|mistake|mistakes|forced|tightened|rising)\b'):
        return 'serious'
    action = r'\b(choose|start|finish|build|create|decide|focus|practice|try|act|commit|improve|write|watch)\b'
    if has(action) and (has(r'^(choose|start|finish|build|create|decide|focus|practice|try|act|commit|improve|write|watch)\b') or has(r'\b(should|must|need to|today|now)\b')):
        return 'determined'
    if has(r'\b(wonderful|well done|you did it|the plan worked|great news|brilliant|solved)\b'):
        return 'playful'
    if has(r'\b(amazing|incredible|fantastic|exciting|thrilled|breakthrough|finally)\b'):
        return 'excited'
    if has(r'\b(momentum|win|rewarding|possible|progress|growth|succeed|success|achievement|confident|better)\b'):
        return 'confident'
    if has(r'\b(care|love|heart|honest|honestly|human|grateful|promise)\b'):
        return 'tender'
    if has(r'\b(control|creates?|protect(?:ing)?|sustain|disciplined|matters|advantage|effective|space)\b'):
        return 'confident'
    if has(r'\b(believe|because|reason|proof|evidence|therefore|means|shows|learned|know)\b'):
        return 'confident'
    return 'neutral'


@lru_cache(128)
def reference(model_path, wav):
    samples = subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0',
        '-t','20','-ar',str(RATE),'-ac','1','-f','f32le','pipe:1'],input=wav)
    pcm = np.frombuffer(samples,'<f4')
    if len(pcm)<RATE*3 or not np.isfinite(pcm).all() or abs(pcm).max()<.01:
        raise ValueError('Supply at least three seconds of clean voiced audio')
    return pocket(model_path).clone_voice(pcm, sample_rate=RATE)


def speak(voice, text, read='neutral'):
    model = Path(os.environ.get('POCKET_MODEL') or Path(__file__).with_name('model') / 'english.onnx')
    if not model.is_file(): raise ValueError('The cast voice model is not here; run setup.sh')
    cache = Path(os.environ.get('PAPERLIGHT_SPEECH_CACHE', Path.home() / '.cache/paperlight/speech')); cache.mkdir(parents=True, exist_ok=True)
    return pocket_scenes.render(voice.split('cast-')[-1], text, read, model, MODEL_SHA, pocket, reference, cache)
