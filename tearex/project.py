"""The storyboard: reads what an AI (or a person) wrote, repairs small slips, explains real problems, and works out the timing."""
import json, re, unicodedata
from . import store

FPS = 30
CATALOG = store.read(store.WEB / 'catalog.json', {}) or {}
SHOTS = ['wide', 'full', 'medium', 'close', 'extreme close']


class Problem(ValueError):
    pass


def extract_json(text):
    """finds the storyboard inside any AI answer: code fences, chat around it, comments, curly quotes, trailing commas"""
    if isinstance(text, (dict, list)): return text
    t = str(text or '').replace('\ufeff', '').strip()
    if not t: raise Problem('Nothing was pasted.')
    cands = re.findall(r'```(?:json|JSON|js)?\s*\n?(.*?)```', t, re.S) + [t]
    err = None
    for c in sorted(cands[:-1], key=len, reverse=True) + cands[-1:]:
        a = min([i for i in (c.find('{'), c.find('[')) if i >= 0], default=-1)
        if a < 0: continue
        for s in (c[a:], _repair(c[a:])):
            try: return json.JSONDecoder(strict=False).raw_decode(s)[0]
            except json.JSONDecodeError as e: err = err or e
    if err: raise Problem(f'The storyboard is cut off or has a typing mistake near line {err.lineno}: {err.msg}. If the AI stopped early, tell it "continue" and paste the whole answer again.')
    raise Problem('I can\'t see a storyboard in that text. Copy the whole answer, including the { and } brackets.')


def _repair(s):
    """comments, curly quotes and trailing commas, without touching anything inside a string"""
    out, i, q = [], 0, ''
    while i < len(s):
        c = s[i]
        if q:
            if c == '\\': out.append(s[i:i + 2]); i += 2; continue
            if c == '"' or (q == '”' and c == '”'): q = ''; c = '"'
            out.append(c); i += 1; continue
        if c in '"“”': q = '"' if c == '"' else '”'; out.append('"'); i += 1; continue
        if s.startswith('//', i): i = (s.find('\n', i) + 1) or len(s); continue
        if s.startswith('/*', i): j = s.find('*/', i); i = j + 2 if j > 0 else len(s); continue
        if c in '}]':
            k = len(out) - 1
            while k >= 0 and out[k].isspace(): k -= 1
            if k >= 0 and out[k] == ',': out[k] = ''
        out.append(c); i += 1
    return ''.join(out)


_l = lambda v: v if isinstance(v, list) else [] if v in (None, '', False) else [v]
_s = lambda v, n=400: re.sub(r'\s+', ' ', unicodedata.normalize('NFC', str(v))).strip()[:n] if v is not None and not isinstance(v, (dict, list)) else ''


def normalise(d, old=None):
    """returns (project, notes). Raises Problem only when there is no story at all."""
    notes = []
    if isinstance(d, list): d = {'scenes': d}
    if not isinstance(d, dict): raise Problem('The storyboard should start with { and have a list of scenes.')
    for k in ('project', 'storyboard', 'video', 'story'):
        if isinstance(d.get(k), dict) and 'scenes' in d[k]: d = d[k]
    old = old or {}; p = {**{k: old[k] for k in ('brand', 'voice', 'look', 'cast', 'props', 'music', 'language', 'title', 'product', 'post') if k in old}, **{k: v for k, v in d.items() if v is not None}}
    p['title'] = _s(p.get('title'), 90) or 'Untitled video'; p['brand'] = _s(p.get('brand'), 40) or store.settings()['brand']; p['product'] = _s(p.get('product'), 40) or p['title']
    p['language'] = _s(p.get('language'), 20) or 'en'
    cast = p.get('cast')
    if isinstance(cast, list): cast = {_s(c.get('id') or c.get('name') or f'actor{i + 1}', 30): c for i, c in enumerate(cast) if isinstance(c, dict)}
    p['cast'] = {re.sub(r'\W+', '_', str(k)).strip('_') or 'actor': (v if isinstance(v, dict) else {}) for k, v in list((cast or {}).items())[:14]}
    pr = p.get('props')
    if isinstance(pr, list): pr = {_s(c.get('id') or c.get('name') or f'thing{i + 1}', 30): c for i, c in enumerate(pr) if isinstance(c, dict)}
    p['props'] = {str(k).lower().strip(): v for k, v in list((pr or {}).items())[:30] if isinstance(v, dict)}
    for k, v in p['props'].items():
        if not isinstance(v.get('parts'), list) and not v.get('like'): notes.append(f'The object "{k}" has no parts, so it may not appear.')
    sc = p.get('scenes') or p.get('shots')
    if not isinstance(sc, list) or not sc: raise Problem('There are no scenes in this storyboard.')
    p.pop('shots', None); scenes = []
    for i, s in enumerate(sc[:90]):
        if isinstance(s, str): s = {'say': s}
        if not isinstance(s, dict): continue
        s = dict(s); s['say'] = _s(s.get('say') if s.get('say') is not None else s.get('text') if isinstance(s.get('text'), str) and 'narration' not in s and not s.get('actors') else s.get('narration') or s.get('line') or '', 600)
        acts = s.get('actors', s.get('characters')); acts = [{'who': k, **(v if isinstance(v, dict) else {})} for k, v in acts.items()] if isinstance(acts, dict) else _l(acts); s.pop('characters', None); A = []
        for a in acts:
            a = {'who': a} if isinstance(a, str) else dict(a) if isinstance(a, dict) else None
            if not a: continue
            w = _s(a.get('who') or a.get('id') or a.get('name') or a.get('character'), 40); m = re.sub(r'\W+', '_', w).strip('_')
            hit = next((k for k in p['cast'] if k.lower() == m.lower()), None)
            if not hit:
                if m: p['cast'][m] = {}; notes.append(f'"{m}" wasn\'t described, so I gave them a simple look.'); hit = m
                else: hit = next(iter(p['cast']), 'hero'); p['cast'].setdefault(hit, {})
            a['who'] = hit; a['then'] = [x for x in _l(a.get('then')) if isinstance(x, dict)]
            if not a['then']: a.pop('then')
            A.append(a)
        s['actors'] = A
        s['props'] = [({'what': x} if isinstance(x, str) else {**x, 'what': x.get('what') or x.get('name') or x.get('prop') or 'box'}) for x in _l(s.get('props')) if isinstance(x, (str, dict))]
        for k in ('text', 'fx', 'sounds'):
            v = [x for x in _l(s.get(k)) if isinstance(x, (str, dict))]
            if v: s[k] = v
            else: s.pop(k, None)
        if isinstance(s.get('camera'), str): s['camera'] = {'shot': s['camera']}
        if not isinstance(s.get('camera'), dict): s['camera'] = {}
        s['set'] = s.get('set') or s.get('place') or s.get('location') or (scenes[-1]['set'] if scenes else 'plain room')
        try: s['seconds'] = max(.4, min(12, float(s['seconds']))) if s.get('seconds') else None
        except (TypeError, ValueError): s['seconds'] = None
        if s['seconds'] is None: s.pop('seconds')
        s['id'] = re.sub(r'\W', '', str(s.get('id') or '')) or f's{i + 1}'
        scenes.append(s)
    seen = set()
    for s in scenes:
        b, n = s['id'], 2
        while s['id'] in seen: s['id'] = f'{b}_{n}'; n += 1
        seen.add(s['id'])
    if not scenes: raise Problem('There are no scenes in this storyboard.')
    if not any(s['say'] for s in scenes): notes.append('Nobody speaks in this storyboard yet. Add some narration, or it will only have music.')
    p['scenes'] = scenes; v = p.get('voice'); p['voice'] = v if isinstance(v, dict) and v.get('engine') else dict(store.settings()['voice'])
    look = p.get('look'); p['look'] = dict(look) if isinstance(look, dict) else {'style': look} if isinstance(look, str) else {}; st = _s(p.pop('style', None) or p['look'].get('style'), 20).lower()
    if st: p['look']['style'] = 'real' if st.startswith(('real', 'photo', 'human')) else 'cartoon'
    m = p.get('music'); p['music'] = {'style': m} if isinstance(m, str) else m if isinstance(m, dict) else {'style': 'happy'}
    if not isinstance(p.get('post'), dict): p['post'] = {}
    return p, notes + check(p)


def check(p):
    """gentle advice about names the studio doesn't know"""
    out, C = [], CATALOG
    if not C: return out
    known = {k: {x.lower() for x in C.get(k, [])} for k in ('sets', 'props', 'actions')}
    for i, s in enumerate(p['scenes'], 1):
        for a in s['actors']:
            for x in [a] + a.get('then', []):
                d = str(x.get('do') or '').lower().strip()
                if d and d not in known['actions']: out.append(f'Scene {i}: "{d}" isn\'t an action I know, so {a["who"]} will stand still.')
        n = len(s['say'].split())
        if n > 22: out.append(f'Scene {i} is long ({n} words). Splitting it keeps the video fast.')
    return out[:12]


# ---------- timing ----------
WORD = re.compile(r'\S+')


def words_of(say):
    """*word* marks the highlighted word"""
    out = []
    for w in WORD.findall(say or ''):
        c = w.replace('*', '')
        if not re.search(r'\w', c, re.U):
            if out: out[-1]['w'] += c
            continue
        out.append({'w': c, 'hi': '*' in w})
    return out


def spoken(say): return ' '.join(w['w'] for w in words_of(say))


def groups(p):
    """scenes that share a sentence are spoken in one breath, so the voice flows across cuts"""
    out, cur = [], []
    def flush():
        nonlocal cur
        if cur: out.append({'scenes': cur, 'text': ' '.join(spoken(p['scenes'][i]['say']) for i in cur)})
        cur = []
    for i, s in enumerate(p['scenes']):
        t = spoken(s['say'])
        if not t: flush(); out.append({'scenes': [i], 'text': '', 'seconds': float(s.get('seconds') or 1.3)}); continue
        cur.append(i)
        if re.search(r'[.!?।…]["”’\')]*$', t) or s.get('pause') is not None or sum(len(spoken(p['scenes'][j]['say'])) for j in cur) > 260: flush()
    flush(); return out


def estimate(text, speed=1.0):
    """a believable guess of word times before the voice exists"""
    t, out = 0.0, []
    for w in text.split():
        d = (.085 + .052 * len(re.sub(r'\W', '', w))) / max(.5, speed); out.append([t, t + d]); t += d + .035
        if re.search(r'[.!?।…]\W*$', w): t += .28
        elif re.search(r'[,;:—]\W*$', w): t += .15
    return out, t


def timing(p, voiced=None):
    """voiced: {group index: {'words': [[s, e]...], 'dur': seconds}}. Every cut lands exactly on a video frame."""
    voiced = voiced or {}; snap = lambda t: round(t * FPS) / FPS; sc = [None] * len(p['scenes']); cur = .1; G = groups(p); lines = []
    speed = float((p.get('voice') or {}).get('speed') or 1)
    for gi, g in enumerate(G):
        if not g['text']: i = g['scenes'][0]; sc[i] = {'start': cur, 'words': []}; cur += g['seconds']; continue
        v = voiced.get(gi); n = len(g['text'].split()); W, dur = (v['words'], v['dur']) if v and len(v['words']) == n else estimate(g['text'], speed)
        t0, k = cur, 0; lines.append({'group': gi, 'start': round(t0, 4), 'dur': round(dur, 4)})
        for i in g['scenes']:
            ws = words_of(p['scenes'][i]['say']); mine = [{'w': x['w'], 'hi': x['hi'], 's': round(t0 + W[k + j][0], 3), 'e': round(t0 + max(W[k + j][1], W[k + j][0] + .05), 3)} for j, x in enumerate(ws)]; k += len(ws); sc[i] = {'start': mine[0]['s'] - .08, 'words': mine}
        last = p['scenes'][g['scenes'][-1]]; end = gi == len(G) - 1; pause = last.get('pause')
        try: pause = max(0, min(5, float(pause)))
        except (TypeError, ValueError): pause = 1.3 if end else .3
        cur = t0 + dur + pause
    t = 0.0
    for i, s in enumerate(sc):
        s['start'] = 0.0 if i == 0 else snap(max(s['start'], t + .2)); t = s['start']
    total = snap(max(cur, t + .6))
    for i, s in enumerate(sc): s['end'] = sc[i + 1]['start'] if i + 1 < len(sc) else total
    return {'duration': total, 'fps': FPS, 'scenes': sc, 'lines': lines, 'voiced': len(voiced) >= sum(1 for g in G if g['text'])}
