"""Where things live: settings and one folder per video, kept outside the program so updates never touch them."""
import json, os, re, shutil, sys, threading, time, zipfile, io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / 'web'
IN_CLOUD = bool(os.environ.get('CODESPACES'))


def _home():
    if os.environ.get('TEAREX_HOME'): return Path(os.environ['TEAREX_HOME'])
    ws = Path('/workspaces')
    return ws / 'TeaRex videos' if IN_CLOUD and os.access(ws, os.W_OK) else Path.home() / 'TeaRex videos'


HOME = _home()
MODELS = Path(os.environ.get('TEAREX_MODELS', HOME / '.models'))
_lock = threading.RLock()


def write(path, data):
    """write a file all at once, so a crash can't leave half of it"""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_name(path.name + f'.{os.getpid()}.{threading.get_ident()}.tmp')
    if isinstance(data, (dict, list)): data = json.dumps(data, ensure_ascii=False, indent=1)
    tmp.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8')); os.replace(tmp, path)


def read(path, default=None):
    try: return json.loads(Path(path).read_text('utf-8'))
    except Exception: return default


SETTINGS = HOME / '.settings.json'


def settings():
    return {'provider': 'paste', 'keys': {}, 'models': {}, 'urls': {}, 'voice': {'engine': 'offline', 'voice': 'am_michael', 'speed': 1.05}, 'brand': 'TeaRexVideo', **(read(SETTINGS) or {})}


def save_settings(d):
    with _lock:
        s = settings()
        for k, v in d.items():
            if k in ('keys', 'models', 'urls') and isinstance(v, dict):
                m = dict(s.get(k) or {})
                for a, b in v.items():
                    if b: m[a] = str(b).strip()
                    else: m.pop(a, None)
                s[k] = m
            elif k in ('provider', 'voice', 'brand', 'workers', 'seen'): s[k] = v
        write(SETTINGS, s)
        try: os.chmod(SETTINGS, 0o600)
        except OSError: pass
        return s


def slug(t):
    s = re.sub(r'[^\w\- ]+', '', str(t or ''), flags=re.U).strip().replace(' ', '-')[:48].strip('-')
    return s or 'video'


def folder(pid):
    """the folder of one video; refuses anything that isn't a plain name inside HOME"""
    if not re.fullmatch(r'[\w][\w\-]{0,80}', str(pid or ''), flags=re.U): raise ValueError('That video name is not valid.')
    return HOME / pid


def create(project):
    with _lock:
        HOME.mkdir(parents=True, exist_ok=True); base = slug(project.get('title')); pid, n = base, 2
        while (HOME / pid).exists(): pid = f'{base}-{n}'; n += 1
        (HOME / pid).mkdir(); save(pid, project); return pid


def save(pid, project):
    with _lock:
        f = folder(pid); p = f / 'project.json'
        if p.exists():
            old = p.read_bytes()
            if read(p) == project: return
            h = f / 'history'; h.mkdir(exist_ok=True); last = sorted(h.glob('*.json'))
            if not last or (last[-1].read_bytes() != old and time.time() - last[-1].stat().st_mtime > 20): (h / f'{int(time.time() * 1000)}.json').write_bytes(old)
            for x in sorted(h.glob('*.json'))[:-30]: x.unlink()
        write(p, project)


def load(pid):
    d = read(folder(pid) / 'project.json')
    if d is None: raise FileNotFoundError('I can\'t find that video.')
    return d


def history(pid): return [x.stem for x in sorted((folder(pid) / 'history').glob('*.json'), reverse=True)]


def restore(pid, stamp):
    d = read(folder(pid) / 'history' / f'{int(stamp)}.json')
    if d is None: raise FileNotFoundError('That earlier version is gone.')
    save(pid, d); return d


def listing():
    out = []
    if HOME.exists():
        for f in HOME.iterdir():
            p = f / 'project.json'
            if p.exists():
                d = read(p) or {}; vids = sorted(f.glob('*.mp4'), key=lambda x: -x.stat().st_mtime)
                out.append({'id': f.name, 'title': d.get('title') or f.name, 'scenes': len(d.get('scenes') or []), 'when': p.stat().st_mtime, 'cover': (f / 'cover.jpg').exists(), 'video': vids[0].name if vids else None})
    return sorted(out, key=lambda x: -x['when'])


def delete(pid):
    """moves the video to a bin folder, so it can be brought back"""
    b = HOME / '.bin'; b.mkdir(parents=True, exist_ok=True); shutil.move(str(folder(pid)), str(b / f'{pid}-{int(time.time())}'))


def backup():
    """one zip with every storyboard, recording and finished video (no keys, no temporary files)"""
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for d in listing():
            f = HOME / d['id']
            for x in f.rglob('*'):
                r = x.relative_to(f)
                if x.is_file() and r.parts[0] not in ('parts', 'history'): z.write(x, f"{d['id']}/{r.as_posix()}", zipfile.ZIP_STORED if x.suffix == '.mp4' else zipfile.ZIP_DEFLATED)
    return b.getvalue()


def import_zip(data):
    n = 0
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [i for i in z.infolist() if not i.is_dir()]
        if sum(i.file_size for i in names) > 6e9: raise ValueError('That backup is too big.')
        tops = {}
        for i in names:
            parts = i.filename.split('/')
            if len(parts) < 2 or '..' in parts or i.filename.startswith('/') or '\\' in i.filename: continue
            t = parts[0]
            if t not in tops:
                if f'{t}/project.json' not in z.namelist(): continue
                pid, k = slug(t), 2
                while (HOME / pid).exists(): pid = f'{slug(t)}-{k}'; k += 1
                tops[t] = pid; n += 1
            if t in tops: p = HOME / tops[t] / Path(*parts[1:]); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(z.read(i))
    return n
