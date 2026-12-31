import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "paperlight"))
import make as site
import numpy  # kept loaded: the tests below put back sys.modules, and numpy loads only once

KEYS = {'NEON_AI_GATEWAY_TOKEN': 't', 'NEON_AI_GATEWAY_BASE_URL': 'https://example.test'}
CHECK = {'title': 'Check', 'beats': [{'id': 's1', 'shot': 'tank', 'narration': 'The company promised $500,000, but by March it had paid only $120,000.', 'tank': {'unit': '$', 'goal': 500000, 'steps': [{'value': 120000, 'display': '$120,000', 'cue': '$120,000'}]}}]}
ORDER = {'script': 'Thieves took 1,900 phones.', 'aspects': ['16x9'], 'voice': 'daniel'}


class Make(unittest.TestCase):
    def test_only_the_director_is_given_a_key(self):
        self.assertEqual(site.quiet({**KEYS, 'ANTHROPIC_API_KEY': 'k', 'PATH': 'p'}), {'PATH': 'p'})

    def test_every_order_is_paperlights(self):
        self.assertEqual(site.shapes({'aspects': ['16:9']}), ['16x9']); self.assertEqual(site.shapes({'aspects': []}), list(site.SIZES)); self.assertEqual(site.shapes({'aspects': ['9x16', '1x1']}), ['1x1', '9x16'])

    def test_another_voice_reads_when_the_ordered_one_will_not(self):
        import numpy as np
        heard = []
        def speak(text, wav, voice, speed, read=None):
            heard.append(voice)
            if voice != site.STAND_IN: raise RuntimeError('no such voice')
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=1', str(wav)], check=True)
        with tempfile.TemporaryDirectory() as temp, mock.patch.dict(sys.modules, {'cast_voice': mock.Mock(synth_cast_voice=speak)}), mock.patch.object(site, 'lines', lambda *a: ['One line.']):
            site.narrate(CHECK, 'ruth', 1.0, Path(temp), {}); self.assertEqual(heard, ['ruth', 'ruth', site.STAND_IN]); self.assertEqual(len(list(Path(temp).glob('say-*.npy'))), 1)

    def test_a_scene_is_read_the_way_the_plan_says(self):
        reads = []
        def speak(text, wav, voice, speed, read=None):
            reads.append(read); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=1', str(wav)], check=True)
        plan = {'beats': [{'narration': 'One.', 'read': 'sad'}, {'narration': 'Two.'}]}
        with tempfile.TemporaryDirectory() as temp, mock.patch.dict(sys.modules, {'cast_voice': mock.Mock(synth_cast_voice=speak)}), mock.patch.object(site, 'lines', lambda *a: ['One.', 'Two.']):
            site.narrate(plan, 'ruth', 1.0, Path(temp), {}); self.assertEqual(reads, ['sad', None])

    def test_every_voice_can_sound_every_way(self):
        speaker = Path(site.__file__).parent / 'speaker'; sys.path.insert(0, str(speaker)); import cast_voice, voice_performance as v
        for voice in cast_voice.cast_voice_ids():
            for feeling in set(v.READ_REFERENCE.values()) - {'neutral'}: self.assertIsNotNone(v.emotional_reference(voice, feeling), (voice, feeling))

    def test_a_plan_is_filmed_as_it_is(self):
        plan = Path(__file__).parents[1] / 'examples/stories/bread.json'; seen = []
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(site, 'planned') as planned, mock.patch.object(site, 'filmed', lambda p, voice, *a: seen.append((p, voice)) or (p, {})), mock.patch.object(sys, 'argv', ['paperlight', str(plan), temp + '/out', '--voice', 'tom']):
            Path(temp, 'out/out').mkdir(parents=True); site.main(); planned.assert_not_called(); self.assertEqual(seen, [(json.loads(plan.read_text()), 'tom')])

    def test_a_long_film_is_finished_in_time(self):
        rates = []; clock = [0.0]
        def run(args, env, **k):
            rates.append(env.get('PAPERLIGHT_FPS')); clock[0] += 100; Path(args[3]).write_bytes(b'x'); return mock.Mock(returncode=0, stdout='')
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(site, 'narrate'), mock.patch.object(site, 'proof', lambda *a: 'ok'), mock.patch.object(site.subprocess, 'run', run), mock.patch.object(site.time, 'time', lambda: clock[0]):
            site.film(CHECK, 'daniel', 1, Path(temp), {s: Path(temp) / s / 'film.mp4' for s in site.SIZES}, 250, {})
        self.assertEqual(rates, [None, '12', '12'])

    def test_a_plan_is_always_made(self):
        for keys, answers, asked in ((KEYS, [None], ['--cents']), (KEYS, [subprocess.TimeoutExpired('x', 1), None], ['--cents', '--free']), ({}, [None], ['--free']), (KEYS, [subprocess.CalledProcessError(1, 'x')] * 2, ['--cents', '--free'])):
            with tempfile.TemporaryDirectory() as temp:
                work = Path(temp); (work / 'script.txt').write_text('Thieves took 1,900 phones. Police found nine hundred of them in a warehouse by the river.'); seen = []
                def run(args, **k):
                    seen.append(next(a for a in args if a in ('--cents', '--free'))); end = answers[len(seen) - 1]
                    if end: raise end
                    (work / 'plan.json').write_text('{"beats": ["planned"]}')
                with mock.patch.object(site.subprocess, 'run', run): plan = site.planned(work / 'script.txt', work, keys, 9e12)
                self.assertEqual(seen, asked)
                if answers[-1] is None: self.assertEqual(plan['beats'], ['planned'])
                else: self.assertEqual({b['shot'] for b in plan['beats']}, {'document'})

    def test_what_cannot_be_drawn_costs_a_scene_and_not_the_film(self):
        beats = [{'id': f'b{i}', 'narration': f'Scene {i} says a few plain words here.', 'shot': shot, 'assets': []} for i, shot in enumerate(('hero', 'trail', 'collage'), 1)]
        def order(*faults):
            faults = list(faults); tried = []
            def film(plan, *a, **k):
                tried.append([b['shot'] for b in plan['beats']])
                if faults: raise site.Unfilmed(faults.pop(0))
                return 'ok'
            with mock.patch.object(site, 'film', film): site.filmed({'beats': beats}, 'daniel', 1, Path('.'), {}, 9e12, {})
            return tried
        self.assertEqual(order('b1: only a warning\nNo picture for b3/man: a man')[1:], [['hero', 'trail', 'document']])
        self.assertEqual(order('A filming worker stopped')[1:], [['hero', 'document', 'collage']])
        self.assertEqual(order('A filming worker stopped', 'A filming worker stopped')[2:], [['document'] * 3])
        with self.assertRaises(site.Unfilmed): order(*['x'] * 9)

    def test_the_narration_is_stored_where_the_engine_looks(self):
        import numpy as np
        def speak(text, wav, voice, speed, read=None):
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=1', str(wav)], check=True)
        with tempfile.TemporaryDirectory() as temp, mock.patch.dict(sys.modules, {'cast_voice': mock.Mock(synth_cast_voice=speak)}):
            site.narrate(CHECK, 'daniel', 1.0, Path(temp), dict(os.environ))
            code = ("import json,os,sys; from voice import narrate; from film import tidy; p=tidy(json.loads(sys.argv[1])); "
                    "sys.modules['pocket_tts']=None; print(narrate(p,'daniel',sys.argv[2])[0][0]['end'])")
            out = subprocess.run([sys.executable, '-c', code, json.dumps(CHECK), temp], cwd=site.ENGINE, text=True, capture_output=True,
                                 env={**os.environ, 'PAPERLIGHT_VOICE_CACHE': temp})
            self.assertEqual(out.returncode, 0, out.stderr[-800:])
            self.assertGreater(float(out.stdout.split()[-1]), 1)
            self.assertEqual(len(list(Path(temp).glob('say-*.npy'))), 1)


if __name__ == '__main__':
    unittest.main()
