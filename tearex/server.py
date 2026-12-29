"""The studio's own little website. It only listens on this computer; in a codespace, GitHub passes it to you privately."""
import json, mimetypes, os, re, sys, threading, time, traceback, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
from . import __version__, ai, guide, kokoro, project, render, sound, store, voice

mimetypes.add_type('text/javascript', '.js'); mimetypes.add_type('font/woff2', '.woff2'); mimetypes.add_type('font/ttf', '.ttf')
FARM = None; TASKS = {}


class Task:
    def __init__(self, kind, pid, fn):
        self.id = uuid.uuid4().hex[:10]; self.kind, self.pid = kind, pid; self.msg = 'Starting…'; self.stage = ''; self.a, self.b = 0, 1; self.state = 'run'; self.result = None; self.stop = False; TASKS[self.id] = self
        def go():
            try: self.result = fn(self); self.state = 'done'; self.msg = 'Done'
            except render.Cancelled: self.state = 'cancelled'; self.msg = 'Stopped'
            except Exception as e:
                self.state = 'error'; self.msg = str(e) or type(e).__name__
                if not isinstance(e, (RuntimeError, ValueError, FileNotFoundError)): traceback.print_exc()
        threading.Thread(target=go, daemon=True).start()

    def say(self, stage, a, b, msg): self.stage, self.a, self.b, self.msg = stage, a, b, msg

    def out(self): return {'id': self.id, 'kind': self.kind, 'project': self.pid, 'state': self.state, 'stage': self.stage, 'at': self.a, 'of': self.b, 'msg': self.msg, 'result': self.result}


def busy(kind, pid): return next((t for t in TASKS.values() if t.kind == kind and t.pid == pid and t.state == 'run'), None)


def bundle(pid, notes=None):
    p = store.load(pid); V = voice.cached(pid, p); T = project.timing(p, V); G = project.groups(p); f = store.folder(pid)
    return {'id': pid, 'project': p, 'timing': T, 'notes': notes if notes is not None else project.check(p), 'lines': [{'group': i, 'text': g['text'], 'scenes': g['scenes'], 'ready': i in V, 'exact': bool(V.get(i, {}).get('exact')), 'dur': V.get(i, {}).get('dur')} for i, g in enumerate(G) if g['text']], 'files': [{'name': x.name, 'size': x.stat().st_size, 'when': x.stat().st_mtime} for x in sorted(f.iterdir(), key=lambda x: -x.stat().st_mtime) if x.suffix in ('.mp4', '.jpg', '.srt', '.wav')], 'saved': (f / 'project.json').stat().st_mtime, 'history': store.history(pid)[:30], 'tasks': [t.out() for t in TASKS.values() if t.pid == pid and t.state == 'run']}


def state():
    s = store.settings(); return {'version': __version__, 'cloud': store.IN_CLOUD, 'projects': store.listing(), 'settings': {**s, 'keys': {k: '••••' + v[-4:] for k, v in s['keys'].items() if v}}, 'providers': ai.PROVIDERS, 'voices': voice.engines(), 'catalog': {**project.CATALOG, 'sounds': list(sound.SOUNDS), 'music': list(sound.MUSIC)}, 'formats': [{'id': k, 'name': v[0], 'about': v[1]} for k, v in guide.FORMATS.items()], 'examples': [{'id': x.stem, 'title': (store.read(x) or {}).get('title', x.stem), 'about': (store.read(x) or {}).get('about', ''), 'style': ((store.read(x) or {}).get('look') or {}).get('style', 'cartoon')} for x in sorted((store.ROOT / 'examples').glob('*.json'))], 'farm': {'ready': sum(x['hello'] for x in FARM.procs.values()), 'of': FARM.want, 'error': FARM.fail, 'gpu': FARM.info.get('gpu', '')}, 'tasks': [t.out() for t in TASKS.values() if t.state == 'run']}


def post(path, q, data, ctype):
    J = (lambda: json.loads(data or b'{}')); m = re.fullmatch(r'/api/p/([^/]+)/([a-z\-]+)', path)
    if path == '/api/settings': store.save_settings(J()); return state()
    if path == '/api/new':
        d = J(); notes = []
        if d.get('example'):
            x = store.ROOT / 'examples' / (re.sub(r'[^\w\-]', '', d['example']) + '.json'); p, notes = project.normalise(store.read(x) or {})
        elif d.get('text') is not None: p, notes = project.normalise(project.extract_json(d['text']))
        else: p, notes = project.normalise({'title': d.get('title') or 'My video', 'cast': {'hero': {'shirt': '#F2863A'}}, 'scenes': [{'say': 'Write your first line *here.', 'set': 'street', 'camera': {'shot': 'medium'}, 'actors': [{'who': 'hero', 'at': [0, 0], 'do': 'wave', 'mood': 'happy'}]}]})
        p['brand'] = d.get('brand') or p.get('brand')
        if d.get('style') and not d.get('example'): p['look'] = {**p.get('look', {}), 'style': 'real' if guide.is_real(d['style']) else 'cartoon'}
        return {'id': store.create(p), 'notes': notes}
    if path == '/api/prompt':
        d = J(); k = d.get('kind', 'write')
        if k == 'change': return {'text': guide.change_prompt(store.load(d['id']), d.get('ask', ''), d.get('scene'))}
        if k == 'ideas': return {'text': guide.ideas_prompt(d.get('idea', ''), d.get('format', 'auto'), d.get('language', 'English'))}
        return {'text': guide.write_prompt(d.get('idea', ''), d.get('format', 'auto'), int(d.get('seconds') or 35), d.get('language') or 'English', d.get('brand') or store.settings()['brand'], d.get('reference', ''), d.get('extra', ''), d.get('style'))}
    if path == '/api/write':
        d = J(); pr = guide.write_prompt(d.get('idea', ''), d.get('format', 'auto'), int(d.get('seconds') or 35), d.get('language') or 'English', d.get('brand') or store.settings()['brand'], d.get('reference', ''), '', d.get('style'))
        def go(t): t.say('ai', 0, 1, 'The AI is writing your story…'); p, n = ai.storyboard(pr, lambda s: t.say('ai', 0, 1, s)); p['brand'] = d.get('brand') or p['brand']; p['look'] = {**p.get('look', {}), 'style': 'real' if guide.is_real(d.get('style')) else 'cartoon'}; return {'id': store.create(p), 'notes': n}
        return Task('write', '', go).out()
    if path == '/api/ideas': d = J(); return Task('ideas', '', lambda t: {'ideas': ai.ideas(d.get('idea', ''), d.get('format', 'auto'), d.get('language') or 'English')}).out()
    if path == '/api/ideas-paste': d = project.extract_json(J().get('text')); return {'ideas': [i for i in (d.get('ideas') if isinstance(d, dict) else d) or [] if isinstance(i, dict)][:8]}
    if path == '/api/models': return {'models': ai.models(J().get('provider'))}
    if path == '/api/stop':
        t = TASKS.get(J().get('id'))
        if t: t.stop = True
        return {}
    if path == '/api/install-voice': return (busy('install', '') or Task('install', '', lambda t: voice.install_expressive(lambda s: t.say('install', 0, 1, s)))).out()
    if path == '/api/import': return {'count': store.import_zip(data)}
    if not m: raise FileNotFoundError(path)
    pid, act = unquote(m[1]), m[2]; f = store.folder(pid)
    if act == 'save': p, n = project.normalise(J()['project'], store.load(pid)); store.save(pid, p); return bundle(pid, n)
    if act == 'paste': d = J(); old = store.load(pid); p, n = project.normalise(guide.merge(old, project.extract_json(d['text'])), old); store.save(pid, p); return bundle(pid, n)
    if act == 'change':
        d = J(); old = store.load(pid)
        def go(t): p, n = ai.storyboard(guide.change_prompt(old, d.get('ask', ''), d.get('scene')), lambda s: t.say('ai', 0, 1, s), lambda x: project.normalise(guide.merge(old, x), old)); store.save(pid, p); return {'notes': n}
        return Task('change', pid, go).out()
    if act == 'voice':
        def go(t): voice.make(pid, store.load(pid), lambda a, b, s: t.say('voice', a, max(b, 1), f'Recording line {min(a + 1, b)} of {b}…')); return {}
        return (busy('voice', pid) or Task('voice', pid, go)).out()
    if act == 'retake': p = store.load(pid); g = project.groups(p)[int(J()['group'])]; k = p.setdefault('takes', {}); k[g['text']] = k.get(g['text'], 0) + 1; store.save(pid, p); return bundle(pid)
    if act == 'record':
        p = store.load(pid); g = project.groups(p)[int(q['group'][0])]; from .media import decode
        x = decode(data); h = voice.record_path(pid, g['text']); h.parent.mkdir(exist_ok=True); voice.store_line(h, x, g['text'].split()); return bundle(pid)
    if act == 'sound':
        def go(t): p = store.load(pid); V = voice.make(pid, p, lambda a, b, s: t.say('voice', a, max(b, 1), f'Recording line {min(a + 1, b)} of {b}…')); t.say('sound', 0, 1, 'Mixing…'); render.soundtrack(pid, p, project.timing(p, V), V); return {}
        return (busy('sound', pid) or Task('sound', pid, go)).out()
    if act == 'export': qn = J().get('quality', 'good'); qn = qn if qn in render.QUALITY else 'good'; return (busy('export', pid) or Task('export', pid, lambda t: render.export(FARM, pid, qn, t.say, lambda: t.stop))).out()
    if act == 'cover': t = float(J()['t']); p = store.load(pid); p['look'] = {**p.get('look', {}), 'cover': t}; store.save(pid, p); T = project.timing(p, voice.cached(pid, p)); j = FARM.submit(FARM.rev(p, T), [t], {**render.STILL, 'scale': 1, 'w': 0, 'q': .95}, 0); j.done.wait(170); store.write(f / 'cover.jpg', j.got[0]); return bundle(pid)
    if act == 'music':
        n = re.sub(r'[^\w\-. ]', '', q.get('name', ['music.mp3'])[0])[-60:] or 'music.mp3'; from .media import decode
        decode(data); (f / 'music').mkdir(exist_ok=True); (f / 'music' / n).write_bytes(data); p = store.load(pid); p['music'] = {**(p.get('music') or {}), 'file': n}; store.save(pid, p); return bundle(pid)
    if act == 'restore': store.restore(pid, J()['stamp']); return bundle(pid)
    if act == 'copy': p = store.load(pid); p['title'] += ' copy'; return {'id': store.create(p)}
    if act == 'delete': store.delete(pid); return state()
    raise FileNotFoundError(path)


class Web(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'; server_version = 'TeaRex'

    def log_message(self, *a): pass

    def send(self, code, body=b'', ctype='application/json; charset=utf-8', extra=None):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)

    def file(self, p, download=False):
        p = Path(p)
        if not p.is_file(): return self.send(404, {'error': 'Not found'})
        n = p.stat().st_size; r = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', '')); a, b, code = 0, n - 1, 200
        if r and (r[1] or r[2]) and n:
            a, b = (int(r[1]), min(int(r[2] or n - 1), n - 1)) if r[1] else (max(0, n - int(r[2])), n - 1); code = 206
            if a > b: return self.send(416, extra={'Content-Range': f'bytes */{n}'})
        self.send_response(code); self.send_header('Content-Type', mimetypes.guess_type(p.name)[0] or 'application/octet-stream'); self.send_header('Content-Length', str(b - a + 1 if n else 0)); self.send_header('Accept-Ranges', 'bytes'); self.send_header('Cache-Control', 'no-cache' if 'vendor' not in p.parts and 'fonts' not in p.parts else 'max-age=86400'); self.send_header('X-Content-Type-Options', 'nosniff')
        if code == 206: self.send_header('Content-Range', f'bytes {a}-{b}/{n}')
        if download: from urllib.parse import quote; self.send_header('Content-Disposition', f"attachment; filename*=UTF-8''{quote(p.name)}")
        self.end_headers()
        if self.command == 'HEAD': return
        with open(p, 'rb') as f:
            f.seek(a); left = b - a + 1
            while left > 0:
                c = f.read(min(1 << 18, left))
                if not c: break
                self.wfile.write(c); left -= len(c)

    def handle_one_request(self):
        try: super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError, TimeoutError): self.close_connection = True

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); path = unquote(u.path)
        try:
            if path.startswith('/w/'): return self.worker(path, q, b'')
            if path == '/api/state': return self.send(200, state())
            if path == '/api/task': t = TASKS.get(q['id'][0]); return self.send(200, t.out()) if t else self.send(404, {'error': 'That job is gone. The studio may have restarted.'})
            if path == '/api/backup': return self.send(200, store.backup(), 'application/zip', {'Content-Disposition': f'attachment; filename="tearex-backup-{time.strftime("%Y-%m-%d")}.zip"'})
            m = re.fullmatch(r'/api/p/([^/]+)(?:/([a-z]+))?', path)
            if m:
                pid = m[1]
                if not m[2]: return self.send(200, bundle(pid))
                if m[2] == 'still': p = store.load(pid); T = project.timing(p, voice.cached(pid, p)); b, w = FARM.still(p, T, min(float(q['t'][0]), T['duration'] - .01), min(1080, int(q.get('w', ['540'])[0]))); return self.send(200, b, 'image/jpeg', {'X-Notes': json.dumps(w)[:1500]})
                if m[2] == 'line': V = voice.cached(pid, store.load(pid)); return self.file(V[int(q['group'][0])]['file'])
            m = re.fullmatch(r'/files/([^/]+)/([^/]+)', path)
            if m and m[2] and not m[2].startswith('.'): return self.file(store.folder(m[1]) / m[2], 'download' in q)
            p = (store.WEB / (path.lstrip('/') or 'index.html')).resolve()
            if store.WEB.resolve() not in p.parents: return self.send(404, {'error': 'Not found'})
            return self.file(p)
        except Exception as e: self.oops(e)

    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if n > 700e6: self.close_connection = True; return self.send(413, {'error': 'That file is too big.'})
            data = self.rfile.read(n)
            if u.path.startswith('/w/'): return self.worker(u.path, q, data)
            if self.headers.get('X-TeaRex') != '1': return self.send(403, {'error': 'Please use the studio page.'})  # stops other websites from sending orders
            self.send(200, post(u.path, q, data, self.headers.get('Content-Type', '')))
        except Exception as e: self.oops(e)

    def oops(self, e):
        if isinstance(e, (BrokenPipeError, ConnectionResetError)): raise e
        known = isinstance(e, (RuntimeError, ValueError, FileNotFoundError))
        if not known or isinstance(e, json.JSONDecodeError): traceback.print_exc()
        self.send(404 if isinstance(e, FileNotFoundError) else 400 if known else 500, {'error': str(e) if known else 'Something went wrong inside the studio. Try again.'})

    def worker(self, path, q, data):
        """hidden drawing pages only: they know the secret made when the studio started"""
        if q.get('k', [''])[0] != render.KEY: return self.send(403, {'error': 'no'})
        g = lambda k: q[k][0]
        if path == '/w/hello': FARM.hello(g('w'), json.loads(data)); project.CATALOG.update(FARM.info.get('catalog') or {}); return self.send(200, {})
        if path == '/w/next': j = FARM.take(g('w')); return self.send(200, j) if j else self.send(204)
        if path == '/w/project': return self.send(200, FARM.revs[g('rev')].encode()) if g('rev') in FARM.revs else self.send(404, {})
        if path == '/w/frame':
            j = FARM.find(int(g('job')))
            if j and not j.dead: j.frame(int(g('i')), data)
            return self.send(200, {})
        if path == '/w/done': FARM.finish(int(g('job')), json.loads(data)); return self.send(200, {})
        self.send(404, {})


class Server(ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = os.name != 'nt'; request_queue_size = 64


def start(port=8765, workers=None, tries=20):
    global FARM
    for n in range(tries):
        try: srv = Server(('127.0.0.1', port + n), Web); break
        except OSError:
            if n == tries - 1: raise
    FARM = render.Farm(srv.server_address[1]); threading.Thread(target=srv.serve_forever, daemon=True).start(); FARM.start(workers); return srv, FARM
