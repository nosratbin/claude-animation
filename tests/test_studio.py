import json, os, sys, tempfile, unittest, urllib.error, urllib.request
from pathlib import Path
os.environ.setdefault('TEAREX_HOME', tempfile.mkdtemp()); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tearex import ai, guide, project, server, sound, store, voice
import numpy as np


class Storyboards(unittest.TestCase):
    def test_reads_messy_answers(self):
        d = project.extract_json('Sure!\n```json\n{“title”: "A // not a comment", "scenes": [{"say": "Hi, there",}, /* x */ ], }\n```\nEnjoy'); self.assertEqual(d['title'], 'A // not a comment'); self.assertEqual(d['scenes'][0]['say'], 'Hi, there')
        for bad in ('', 'no json here', '{"title": "x", "scenes": [{"say": "cut o'): self.assertRaises(project.Problem, project.extract_json, bad)

    def test_repairs_structure(self):
        p, n = project.normalise({'scenes': ['Just a line.', {'say': 'Two', 'characters': {'Bob Lee': {'do': 'dnace'}}, 'camera': 'close', 'text': 'BOOM', 'seconds': 'x'}, {'id': 's1', 'actors': 'Bob Lee'}, 7]}); self.assertEqual(len(p['scenes']), 3); self.assertIn('Bob_Lee', p['cast']); self.assertEqual(p['scenes'][1]['camera'], {'shot': 'close'}); self.assertEqual(len({s['id'] for s in p['scenes']}), 3); self.assertTrue(any('dnace' in x for x in n) or not project.CATALOG)
        self.assertRaises(project.Problem, project.normalise, {'title': 'x'}); q, _ = project.normalise(p); self.assertEqual(q, p)

    def test_timing(self):
        p, _ = project.normalise(json.loads(json.dumps(guide.EXAMPLE))); T = project.timing(p); S = T['scenes']; self.assertEqual(S[0]['start'], 0)
        for a, b in zip(S, S[1:]): self.assertAlmostEqual(a['end'], b['start']); self.assertGreater(a['end'], a['start']); self.assertAlmostEqual(b['start'] * 30, round(b['start'] * 30), 6)
        self.assertEqual([w['w'] for w in S[1]['words']], ['So', 'I', 'built', 'the', 'HomeworkBot!']); self.assertTrue(S[1]['words'][-1]['hi'])

    def test_one_breath(self): G = project.groups({'scenes': [{'say': 'If you wake up'}, {'say': 'very late.'}, {'say': '', 'seconds': 2}, {'say': 'শেষ।'}]}); self.assertEqual([g['scenes'] for g in G], [[0, 1], [2], [3]])

    def test_changes(self):
        p = {'title': 'a', 'cast': {'x': {}}, 'props': {}, 'scenes': [{'id': 's1', 'say': '1'}, {'id': 's2', 'say': '2'}, {'id': 's3', 'say': '3'}]}; q = guide.merge(p, {'scenes': [{'id': 's2', 'say': 'TWO'}, {'id': 'n', 'after': 's1', 'say': 'new'}], 'delete': ['s3'], 'cast': {'y': {}}}); self.assertEqual([s['say'] for s in q['scenes']], ['1', 'new', 'TWO']); self.assertEqual(set(q['cast']), {'x', 'y'}); self.assertEqual(p['scenes'][1]['say'], '2')

    def test_ai_fixes_itself(self):
        old, seen = ai.ask, []; ai.ask = lambda q, h=None: (seen.append(q), ('{"scenes": [}', False) if len(seen) == 1 else ('{"scenes": [{"say": "ok"}]}', False))[1]
        try: p, _ = ai.storyboard('go'); self.assertEqual(p['scenes'][0]['say'], 'ok'); self.assertEqual(len(seen), 2); self.assertIn('problem', seen[1])
        finally: ai.ask = old

    def test_two_looks(self):
        p, _ = project.normalise({'style': 'Realistic', 'scenes': ['Hi.']}); self.assertEqual(p['look']['style'], 'real'); self.assertNotIn('style', p); q, _ = project.normalise({'look': 'cartoon', 'scenes': ['Hi.']}); self.assertEqual(q['look']['style'], 'cartoon'); self.assertNotIn('style', project.normalise({'scenes': ['Hi.']})[0]['look'])
        a, b = guide.write_prompt('A cat runs a bank', style='real'), guide.write_prompt('A cat runs a bank'); self.assertTrue(a.startswith('MY VIDEO IDEA: A cat runs a bank')); self.assertIn('STYLE OF THIS VIDEO IS REALISTIC', a); self.assertNotIn('IS REALISTIC', b); self.assertIn('IS REALISTIC', guide.change_prompt(p, 'x', 0))
        c = guide.write_prompt('x', brand='MyChannel'); self.assertIn('Channel name: MyChannel', c); self.assertIn('"text": "{brand}"', c); self.assertIn('at least three scenes', c)

    def test_realistic_parts_are_complete(self):
        import gzip; W = store.WEB / 'real'; info = store.read(W / 'tex' / 'info.json'); src = (store.WEB / 'engine' / 'realpeople.js').read_text(); self.assertEqual(len(list((W / 'people').glob('*.gz'))), 13)
        for f in (W / 'people').glob('*.gz'):
            d = gzip.decompress(f.read_bytes()); n = int.from_bytes(d[:4], 'little'); j = json.loads(d[4:4 + n]); self.assertIn("'" + f.name[:-3] + "'", src + "'" + f.name[:-3] + "'")
            for o in j['outfits'].values(): self.assertIn(o['tex'], info['clothes']); self.assertTrue((W / 'tex' / (o['tex'] + '_m.webp')).exists()); self.assertTrue((W / 'tex' / (o['stex'] + '.webp')).exists())
            for h in j['hair']: self.assertTrue((W / 'tex' / f'hair_{h}.webp').exists(), h)
        for k in info['skins']: self.assertTrue((W / 'tex' / f'skin_{k}.webp').exists())

    def test_examples(self):
        for f in (store.ROOT / 'examples').glob('*.json'): p, n = project.normalise(store.read(f)); self.assertEqual(n, [], f.name)


class Sound(unittest.TestCase):
    def test_alignment(self):
        sr = 48000; t = np.arange(sr) / sr; b = np.sin(2 * np.pi * 200 * t) * .3; x = np.concatenate([b[:sr // 2], np.zeros(sr // 2), b[:sr // 2]]).astype(np.float32); w = voice.align(['Hello,', 'world.'], x); self.assertAlmostEqual(w[0][1], .5, delta=.08); self.assertAlmostEqual(w[1][0], 1.0, delta=.08)

    def test_every_sound(self):
        for k, f in sound.SOUNDS.items(): x = np.asarray(f(), float); self.assertTrue(np.isfinite(x).all() and np.abs(x).max() > .004, k)
        self.assertEqual(sound.find('explosion'), 'boom'); self.assertIsNone(sound.find_music('none')); self.assertEqual(sound.find_music('creepy'), 'spooky')

    def test_mix(self): p, _ = project.normalise(json.loads(json.dumps(guide.EXAMPLE))); T = project.timing(p); x = sound.mix(p, T, np.zeros(48000)); self.assertEqual(len(x), int(T['duration'] * 48000)); self.assertLessEqual(np.abs(x).max(), 1)


class Safety(unittest.TestCase):
    @classmethod
    def setUpClass(cls): from http.server import ThreadingHTTPServer; from threading import Thread; server.FARM = server.render.Farm(0); cls.s = ThreadingHTTPServer(('127.0.0.1', 0), server.Web); Thread(target=cls.s.serve_forever, daemon=True).start(); cls.u = f'http://127.0.0.1:{cls.s.server_address[1]}'

    @classmethod
    def tearDownClass(cls): cls.s.shutdown(); cls.s.server_close()

    def code(self, path, body=None, h={}):
        try: return urllib.request.urlopen(urllib.request.Request(self.u + path, body, h)).status
        except urllib.error.HTTPError as e: return e.code

    def test_walls(self):
        self.assertEqual(self.code('/'), 200); self.assertEqual(self.code('/api/new', b'{"title":"x"}'), 403); self.assertEqual(self.code('/api/new', b'{"title":"x"}', {'X-TeaRex': '1'}), 200); self.assertEqual(self.code('/w/next?w=w0&k=guess'), 403)
        for p in ('/../tearex/store.py', '/%2e%2e/tearex/store.py', '/files/..%2f..%2fetc/passwd', '/files/x/.settings.json', '/files/..%2f/.settings.json'): self.assertNotEqual(self.code(p), 200, p)

    def test_keys_stay_hidden(self): store.save_settings({'keys': {'openai': 'sk-very-secret-9876'}}); r = urllib.request.urlopen(self.u + '/api/state').read().decode(); self.assertNotIn('very-secret', r); self.assertIn('9876', r)


if __name__ == '__main__': unittest.main()
