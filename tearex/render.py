"""Draws the film on this (cloud) computer: hidden browser pages do the 3D, ffmpeg makes the MP4. Unchanged scenes are never drawn twice."""
import hashlib, itertools, json, os, re, secrets, shutil, signal, subprocess, tempfile, threading, time
from pathlib import Path
from . import store, voice, sound, __version__
from .media import ffmpeg, chrome, decode
from .project import timing, groups, FPS

KEY = secrets.token_urlsafe(18)
QUALITY = {'draft': {'name': 'Quick draft', 'scale': .4, 'aa': 0, 'fps': 15, 'w': 540, 'q': .86, 'shadow': 512}, 'good': {'name': 'Full HD', 'scale': 1, 'aa': 4, 'fps': 30, 'w': 0, 'q': .94, 'shadow': 2048}}
STILL = {'scale': .5, 'aa': 4, 'shadow': 1024, 'q': .88}


class Job:
    n = itertools.count(1)

    def __init__(self, rev, times, opt, prio, sink=None):
        self.id = next(Job.n); self.rev, self.times, self.opt, self.prio, self.sink = rev, times, opt, prio, sink; self.got = {}; self.next = 0; self.done = threading.Event(); self.error = None; self.warn = []; self.tries = 0; self.worker = None; self.beat = 0; self.dead = False; self.lock = threading.Lock()

    def frame(self, i, data):
        with self.lock:
            self.beat = time.time(); self.got[i] = data
            while self.sink and self.next in self.got: self.sink(self.got.pop(self.next)); self.next += 1

    def spec(self): return {'id': self.id, 'rev': self.rev, 'times': self.times, **self.opt}


class Farm:
    """hidden browser pages that take drawing jobs"""

    def __init__(self, port): self.port = port; self.cv = threading.Condition(); self.q = []; self.run = {}; self.revs = {}; self.procs = {}; self.info = {}; self.fail = ''; self.stop = False; self.want = 0

    def start(self, n=None):
        c = os.cpu_count() or 2
        try: n = int(n or store.settings().get('workers') or 0)
        except (TypeError, ValueError): n = 0
        self.want = max(1, min(8, n or max(1, c // 2))); threading.Thread(target=self._watch, daemon=True).start()

    def _spawn(self, w):
        exe = chrome()
        if not exe: self.fail = 'I can\'t find Chrome on this computer. Run setup again.'; return
        prof = tempfile.mkdtemp(prefix='tearex-'); soft = os.environ.get('TEAREX_SOFTWARE') or store.IN_CLOUD or (os.name == 'posix' and os.uname().sysname == 'Linux' and not os.path.exists('/dev/dri'))
        a = [exe, '--headless=new', f'--user-data-dir={prof}', '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio', '--disable-extensions', '--disable-dev-shm-usage', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--window-size=600,1000', *(['--use-angle=swiftshader'] if soft else []), *(['--no-sandbox'] if hasattr(os, 'getuid') and (os.getuid() == 0 or store.IN_CLOUD) else []), f'http://127.0.0.1:{self.port}/stage.html?worker={w}&k={KEY}&scale=.5']
        self.procs[w] = {'p': subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=os.name == 'posix'), 'dir': prof, 't': time.time(), 'hello': False}

    def _kill(self, w):
        x = self.procs.pop(w, None)
        if not x: return
        try:
            if os.name == 'posix': os.killpg(x['p'].pid, signal.SIGKILL)
            else: subprocess.run(['taskkill', '/F', '/T', '/PID', str(x['p'].pid)], capture_output=True)
        except Exception: x['p'].kill()
        try: x['p'].wait(5)
        except Exception: pass
        shutil.rmtree(x['dir'], ignore_errors=True)

    def _watch(self):
        bad = 0
        while not self.stop:
            for w in [f'w{i}' for i in range(self.want)]:
                x = self.procs.get(w); j = self.run.get(w); now = time.time(); gone = x and x['p'].poll() is not None; stuck = (j and now - j.beat > (240 if not j.next and not j.got else 120)) or (x and not x['hello'] and now - x['t'] > 150)
                if x and (gone or stuck): bad += not x['hello']; self._kill(w); self._again(w); x = None
                if not x and bad < 6: self._spawn(w)
                elif not x: self.fail = 'The 3D drawing page keeps closing. The computer may be short of memory.'; self._flush(self.fail)
            time.sleep(1)

    def _again(self, w):
        with self.cv:
            j = self.run.pop(w, None)
            if j and not j.done.is_set():
                j.tries += 1
                if j.tries > 2 or j.sink and j.next: j.error = 'Drawing stopped for a moment.'; j.done.set()
                else: j.got = {}; self.q.insert(0, j); self.cv.notify_all()

    def _flush(self, why):
        with self.cv:
            for j in self.q: j.error = why; j.done.set()
            self.q = []

    def close(self):
        self.stop = True
        for w in list(self.procs): self._kill(w)

    def rev(self, project, T):
        d = json.dumps({'project': project, 'timing': T}, ensure_ascii=False); r = hashlib.sha1(d.encode()).hexdigest()[:16]
        with self.cv:
            self.revs[r] = d
            while len(self.revs) > 24: self.revs.pop(next(iter(self.revs)))
        return r

    def submit(self, rev, times, opt, prio=1, sink=None):
        j = Job(rev, times, opt, prio, sink)
        with self.cv: self.q.append(j); self.q.sort(key=lambda x: x.prio); self.cv.notify_all()
        return j

    def take(self, w):
        end = time.time() + 25
        with self.cv:
            while True:
                while self.q and self.q[0].dead: self.q.pop(0).done.set()
                if self.q: j = self.q.pop(0); j.worker = w; j.beat = time.time(); self.run[w] = j; return j.spec()
                if time.time() > end or self.stop: return None
                self.cv.wait(max(.1, end - time.time()))

    def hello(self, w, d):
        if w in self.procs: self.procs[w]['hello'] = True
        self.info = d; self.fail = ''
        c = d.get('catalog')
        if c and store.read(store.WEB / 'catalog.json') != c:
            try: store.write(store.WEB / 'catalog.json', c)
            except OSError: pass

    def find(self, jid): return next((j for j in list(self.run.values()) if j.id == jid), None)

    def finish(self, jid, d):
        with self.cv:
            for w, j in list(self.run.items()):
                if j.id == jid: del self.run[w]; j.error = d.get('error'); j.warn = d.get('warn') or []; j.done.set()

    def still(self, project, T, t, w=540, wait=170):
        j = self.submit(self.rev(project, T), [t], {**STILL, 'w': w}, 0)
        if not j.done.wait(wait): j.dead = True; raise RuntimeError(self.fail or 'The picture is taking too long. Try again in a moment.')
        if j.error or 0 not in j.got: raise RuntimeError('This scene couldn\'t be drawn: ' + str(j.error or 'no picture')[:300])
        return j.got[0], j.warn


class Cancelled(Exception): pass


def _parts(p, T, opt):
    """splits the film into small pieces, each with a fingerprint of everything that can change how it looks"""
    fps = opt['fps']; base = json.dumps([p.get('cast'), p.get('props'), p.get('look'), p.get('brand'), p.get('product'), p.get('title'), {k: opt[k] for k in ('scale', 'aa', 'fps', 'w', 'q', 'shadow')}, _engine()], sort_keys=True); n = round(T['duration'] * fps); S = T['scenes']; out = []
    for i, s in enumerate(S):
        a = round(s['start'] * fps); b = round(s['end'] * fps) if i + 1 < len(S) else n; near = [[round(w[k] - s['start'], 3) if k in 'se' else w[k] for k in ('w', 'hi', 's', 'e')] for q in S[max(0, i - 1):i + 2] for w in q['words'] if w['e'] > s['start'] - 1.5 and w['s'] < s['end'] + 1]
        phase = round(s['start'], 4); h = hashlib.sha1(json.dumps([base, p['scenes'][i], i, near, round(s['end'] - s['start'], 4), phase], sort_keys=True).encode()).hexdigest()[:18]
        for k, c in enumerate(range(a, max(b, a + 1), 45)): out.append({'key': f'{h}-{k}', 'times': [round((f + .001) / fps, 5) for f in range(c, min(c + 45, max(b, a + 1)))]})
    return out


_eng = {}


def _engine():
    if 'v' not in _eng: h = hashlib.sha1(); [h.update(f.read_bytes()) for f in sorted((store.WEB / 'engine').glob('*.js'))]; _eng['v'] = h.hexdigest()[:10]
    return _eng['v']


def soundtrack(pid, p, T, voiced):
    f = store.folder(pid); y = voice.track(T, voiced); own = None; m = (p.get('music') or {}).get('file')
    if m and re.fullmatch(r'[\w\-. ]+', m) and (f / 'music' / m).exists(): own = decode((f / 'music' / m).read_bytes())
    x = sound.mix(p, T, y.astype('float64'), own); raw, out = f / 'parts' / 'mix.raw.wav', f / 'sound.wav'; raw.parent.mkdir(exist_ok=True); voice._wav(raw, x); r = subprocess.run([ffmpeg(), '-v', 'error', '-y', '-i', str(raw), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', str(out)], capture_output=True, text=True); raw.unlink(missing_ok=True)
    if r.returncode: raise RuntimeError('The sound couldn\'t be finished: ' + r.stderr[-200:])
    return out


def srt(T):
    f = lambda t: f'{int(t // 3600):02}:{int(t // 60 % 60):02}:{int(t % 60):02},{int(t % 1 * 1000):03}'; W = [w for s in T['scenes'] for w in s['words']]; out = []; cur = []
    for i, w in enumerate(W):
        cur.append(w)
        if len(cur) >= 7 or re.search(r'[.!?।]$', w['w']) or i == len(W) - 1: out.append(f"{len(out) + 1}\n{f(cur[0]['s'])} --> {f(cur[-1]['e'])}\n{' '.join(x['w'] for x in cur)}\n"); cur = []
    return '\n'.join(out)


def export(farm, pid, quality, say=lambda *_: None, cancelled=lambda: False):
    """voice -> sound -> pictures -> one MP4"""
    opt = QUALITY[quality]; p = store.load(pid); f = store.folder(pid); parts = f / 'parts'; parts.mkdir(exist_ok=True); chk = lambda: (_ for _ in ()).throw(Cancelled()) if cancelled() else None
    voiced = voice.make(pid, p, lambda a, b, t: (chk(), say('voice', a, max(b, 1), 'Recording the narration…'))); T = timing(p, voiced); say('sound', 0, 1, 'Making the music and sound effects…'); chk(); wav = soundtrack(pid, p, T, voiced)
    P = _parts(p, T, opt); todo = [x for x in P if not (parts / (x['key'] + '.mp4')).exists()]; total = sum(len(x['times']) for x in P); left = sum(len(x['times']) for x in todo); have = total - left; n = [0]; lock = threading.Lock(); t0 = time.time(); rev = farm.rev(p, T); warn = []
    size = f'{opt["w"]}:{opt["w"] * 16 // 9 // 2 * 2}' if opt['w'] else '1080:1920'

    def piece(x):
        out = parts / (x['key'] + '.mp4'); tmp = out.with_suffix('.tmp.mp4')
        for attempt in range(3):
            ff = subprocess.Popen([ffmpeg(), '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', str(opt['fps']), '-i', '-', '-vf', f'scale={size}:in_range=full:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast' if quality == 'draft' else 'medium', '-crf', '24' if quality == 'draft' else '19', '-maxrate', '14M', '-bufsize', '28M', '-g', str(opt['fps']), '-video_track_timescale', '30000', str(tmp)], stdin=subprocess.PIPE, stderr=subprocess.PIPE); cnt = [0]

            def sink(b):
                ff.stdin.write(b); cnt[0] += 1
                with lock: n[0] += 1
            farm.rev(p, T); j = farm.submit(rev, x['times'], {k: opt[k] for k in ('scale', 'aa', 'q', 'shadow', 'w')}, 5, sink)
            while not j.done.wait(.4):
                if cancelled(): j.dead = True; break
            try: ff.stdin.close()
            except OSError: pass
            err = ff.stderr.read().decode('utf-8', 'replace'); ff.wait()
            if cancelled(): tmp.unlink(missing_ok=True); return
            if not j.error and ff.returncode == 0 and cnt[0] == len(x['times']): os.replace(tmp, out); warn.extend(j.warn); return
            with lock: n[0] -= cnt[0]
            tmp.unlink(missing_ok=True); last = j.error or err or 'some pictures were missing'
        raise RuntimeError('A scene couldn\'t be drawn: ' + str(last)[:300])
    errs = []; it = iter(todo); ilock = threading.Lock()

    def loop():
        while not errs and not cancelled():
            with ilock: x = next(it, None)
            if x is None: return
            try: piece(x)
            except Exception as e: errs.append(e)
    th = [threading.Thread(target=loop, daemon=True) for _ in range(max(1, farm.want))]; [t.start() for t in th]
    while any(t.is_alive() for t in th):
        time.sleep(.5); d = time.time() - t0; eta = d / n[0] * (left - n[0]) if n[0] > 8 else None; say('draw', have + n[0], total, 'Drawing every frame in 3D…' + (f' about {max(1, round(eta / 60))} min left' if eta and eta > 45 else ' almost done' if eta is not None and left else ''))
    chk()
    if errs: raise errs[0]
    say('join', 1, 1, 'Putting it all together…'); L = parts / f'list-{quality}.txt'; L.write_text(''.join(f"file '{x['key']}.mp4'\n" for x in P)); name = store.slug(p['title']) + (' draft' if quality == 'draft' else '') + '.mp4'; tmp = parts / 'join.mp4'
    r = subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(L), '-i', str(wav), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', str(tmp)], capture_output=True, text=True)
    if r.returncode: raise RuntimeError('The video couldn\'t be put together: ' + r.stderr[-300:])
    os.replace(tmp, f / name); keep = {x['key'] for x in P}
    old = sorted((x for x in parts.glob('*-*.mp4') if x.stem not in keep), key=lambda x: -x.stat().st_mtime)
    for x in old[400:]: x.unlink(missing_ok=True)
    (f / 'captions.srt').write_text(srt(T), 'utf-8')
    if not (f / 'cover.jpg').exists() or quality == 'good':
        c = (p.get('look') or {}).get('cover'); subprocess.run([ffmpeg(), '-v', 'error', '-y', '-ss', str(min(T['duration'] - .1, float(c) if c is not None else T['duration'] * .33)), '-i', str(f / name), '-frames:v', '1', '-q:v', '2', str(f / 'cover.jpg')])
    return {'file': name, 'seconds': T['duration'], 'took': round(time.time() - t0), 'size': (f / name).stat().st_size, 'notes': list(dict.fromkeys(warn))[:8]}
