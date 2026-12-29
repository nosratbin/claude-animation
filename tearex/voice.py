"""The narrator: offline voice, free online voices, premium voices, your own recording, or an expressive cloned-style voice."""
import base64, hashlib, json, os, re, subprocess, sys, threading, urllib.error, urllib.request, wave
from pathlib import Path
import numpy as np
from . import store, kokoro
from .project import groups, timing, estimate
from .media import ffmpeg, decode

SR = 48000
EDGE = {'en-US-AndrewMultilingualNeural': 'Andrew · warm American', 'en-US-BrianMultilingualNeural': 'Brian · casual American', 'en-US-AvaMultilingualNeural': 'Ava · bright American', 'en-US-EmmaMultilingualNeural': 'Emma · cheerful American', 'en-US-ChristopherNeural': 'Christopher · deep American', 'en-US-GuyNeural': 'Guy · energetic American', 'en-GB-RyanNeural': 'Ryan · British', 'en-GB-SoniaNeural': 'Sonia · British', 'en-IN-PrabhatNeural': 'Prabhat · Indian English', 'bn-BD-PradeepNeural': 'প্রদীপ · বাংলা (Bangladesh)', 'bn-BD-NabanitaNeural': 'নবনীতা · বাংলা (Bangladesh)', 'bn-IN-BashkarNeural': 'ভাস্কর · বাংলা (India)', 'bn-IN-TanishaaNeural': 'তানিশা · বাংলা (India)', 'hi-IN-MadhurNeural': 'Madhur · Hindi', 'hi-IN-SwaraNeural': 'Swara · Hindi', 'ur-PK-AsadNeural': 'Asad · Urdu', 'ar-SA-HamedNeural': 'Hamed · Arabic', 'es-MX-JorgeNeural': 'Jorge · Spanish', 'fr-FR-HenriNeural': 'Henri · French', 'de-DE-ConradNeural': 'Conrad · German', 'id-ID-ArdiNeural': 'Ardi · Indonesian', 'tr-TR-AhmetNeural': 'Ahmet · Turkish'}
OPENAI = {k: k.title() for k in ('alloy', 'ash', 'ballad', 'coral', 'echo', 'fable', 'nova', 'onyx', 'sage', 'shimmer', 'verse')}
PACK = store.HOME / '.expressive'


def engines():
    return [{'id': 'offline', 'name': 'Built-in voice', 'about': 'Free, private, always works', 'voices': kokoro.VOICES}, {'id': 'edge', 'name': 'Online voices', 'about': 'Free Microsoft Edge voices, with Bangla and many languages. An unofficial service, so it can stop working', 'voices': EDGE}, {'id': 'expressive', 'name': 'Expressive voice', 'about': 'More emotion, like the TeaRexVideo shorts. Slower, and needs one 3 GB install', 'voices': {'narrator': 'Narrator'}, 'ready': (PACK / 'ready').exists()}, {'id': 'elevenlabs', 'name': 'ElevenLabs', 'about': 'Premium. Needs your own key', 'voices': {}, 'key': 'elevenlabs'}, {'id': 'openai', 'name': 'OpenAI voices', 'about': 'Paid. Needs your own OpenAI key', 'voices': OPENAI, 'key': 'openai'}, {'id': 'record', 'name': 'My own voice', 'about': 'Record or upload each line yourself', 'voices': {}}]


def _wav(path, x, sr=SR):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix('.tmp')
    with wave.open(str(tmp), 'wb') as w: w.setparams((1, 2, sr, 0, 'NONE', '')); w.writeframes((np.clip(x, -1, 1) * 32700).astype('<i2').tobytes())
    os.replace(tmp, path)


def _read(path):
    with wave.open(str(path), 'rb') as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768


def align(words, x, sr=SR):
    """word times for a recording without any: words share the parts with sound, and commas land on the pauses"""
    h = int(.01 * sr); n = max(1, len(x) // h); r = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)); loud = r > max(.004, .07 * np.percentile(r, 95)); q = loud.copy()
    i = 0
    while i < n:
        if not loud[i]:
            j = i
            while j < n and not loud[j]: j += 1
            if (j - i) < 9 and i > 0 and j < n: q[i:j] = True
            i = j
        else: i += 1
    ax = np.cumsum(q) * .01; tot = ax[-1] or .01; est, _ = estimate(' '.join(words)); L = np.array([b - a for a, b in est]); c = np.concatenate([[0], np.cumsum(L)]) / L.sum() * tot; at = lambda v, side: float(np.searchsorted(ax, v, side)) * .01
    out = [[min(at(c[k] + .004, 'left'), n * .01), min(at(c[k + 1] - .004, 'left') + .01, n * .01)] for k in range(len(words))]; gaps = [];  i = 0
    while i < n:
        if not q[i]:
            j = i
            while j < n and not q[j]: j += 1
            gaps.append((i * .01, j * .01)); i = j
        else: i += 1
    for k, w in enumerate(words[:-1]):
        if re.search(r'[.,!?;:—।…]\W*$', w):
            g = min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 - (out[k][1] + out[k + 1][0]) / 2), default=None)
            if g and abs((g[0] + g[1]) / 2 - out[k][1]) < .55 and g[0] > out[k][0] + .05 and g[1] < out[k + 1][1] - .03: out[k][1] = g[0]; out[k + 1][0] = g[1]
    return out


def whisper_align(words, path):
    """exact word times, when the expressive pack (with Whisper) is installed"""
    return heard(words, path)[0]


def heard(words, path):
    """listens to a recording: (word times or None, how much of the line was said correctly 0..1, or None if it can't listen)"""
    py = PACK / 'v' / 'bin' / 'python'
    if not (PACK / 'whisper').exists() or not py.exists(): return None, None
    from difflib import SequenceMatcher
    code = "import sys,json\nfrom faster_whisper import WhisperModel\nm=WhisperModel(%r,device='cpu',compute_type='int8',download_root=%r)\ns,_=m.transcribe(sys.argv[1],word_timestamps=True)\nprint(json.dumps([[w.word,w.start,w.end] for q in s for w in q.words]))" % ('small', str(PACK / 'whisper'))
    try: H = json.loads(subprocess.run([str(py), '-c', code, str(path)], capture_output=True, text=True, timeout=300).stdout.strip().splitlines()[-1])
    except Exception: return None, None
    n = lambda w: re.sub(r'[^\w]+', '', w.lower(), flags=re.U); T = [None] * len(words)
    for b in SequenceMatcher(None, [n(w) for w in words], [n(h[0]) for h in H], autojunk=False).get_matching_blocks():
        for k in range(b.size): T[b.a + k] = [H[b.b + k][1], H[b.b + k][2]]
    right = sum(t is not None for t in T) / max(1, len(words))
    if right < .6: return None, right
    i = 0
    while i < len(T):
        if T[i] is None:
            j = i
            while j < len(T) and T[j] is None: j += 1
            a = T[i - 1][1] if i else 0.0; b = T[j][0] if j < len(T) else a + .25 * (j - i); s = max(.05, (b - a) / (j - i))
            for k in range(i, j): T[k] = [a + s * (k - i), a + s * (k - i + 1) * .98]
            i = j
        else: i += 1
    return T, right


def _http(url, body, headers, timeout=180):
    r = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json', **headers})
    try: return urllib.request.urlopen(r, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        m = e.read().decode('utf-8', 'replace')[:300]; raise RuntimeError({401: 'The voice service says the key is wrong.', 402: 'The voice service says you are out of credit.', 429: 'The voice service is busy or your limit is used up. Try again later.'}.get(e.code, f'The voice service answered with error {e.code}: {m}'))
    except urllib.error.URLError as e: raise RuntimeError(f'I couldn\'t reach the voice service ({e.reason}).')


def _edge(text, voice, speed):
    import asyncio, edge_tts
    async def go():
        a, w = b'', []; c = edge_tts.Communicate(text, voice, rate=f'{round((speed - 1) * 100):+d}%', boundary='WordBoundary')
        async for x in c.stream():
            if x['type'] == 'audio': a += x['data']
            elif x['type'] == 'WordBoundary': w.append([x['text'], x['offset'] / 1e7, (x['offset'] + x['duration']) / 1e7])
        return a, w
    try: a, H = asyncio.run(go())
    except Exception as e: raise RuntimeError(f'The online voice didn\'t answer ({type(e).__name__}). The built-in voice always works.')
    if not a: raise RuntimeError('The online voice sent back nothing. Try another voice.')
    x = decode(a); W = text.split(); n = lambda s: re.sub(r'\W+', '', s, flags=re.U); out = []; k = 0
    for w in W:
        t = n(w); got = ''; s = e = None
        while k < len(H) and len(got) < len(t): got += n(H[k][0]); s = H[k][1] if s is None else s; e = H[k][2]; k += 1
        out.append([s, e] if s is not None else None)
    return x, out if all(out) else None


def _eleven(text, voice, speed, key):
    r = json.loads(_http(f'https://api.elevenlabs.io/v1/text-to-speech/{re.sub(r"[^A-Za-z0-9]", "", voice)}/with-timestamps', {'text': text, 'model_id': 'eleven_multilingual_v2', 'voice_settings': {'stability': .4, 'similarity_boost': .8, 'style': .35, 'speed': max(.7, min(1.2, speed))}}, {'xi-api-key': key})); x = decode(base64.b64decode(r['audio_base64'])); A = r.get('alignment') or {}; ch, s, e = (A.get(k) or [] for k in ('characters', 'character_start_times_seconds', 'character_end_times_seconds')); out = []; i = 0
    while i < len(ch):
        if ch[i].isspace(): i += 1; continue
        j = i
        while j < len(ch) and not ch[j].isspace(): j += 1
        out.append([s[i], e[j - 1]]); i = j
    return x, out if len(out) == len(text.split()) else None


_ex = {'p': None, 'l': threading.Lock()}
_EX_CODE = '''
import sys,json,torch,torchaudio
torch.set_num_threads(max(1,torch.get_num_threads()))
L=torch.nn.Module.load_state_dict
torch.nn.Module.load_state_dict=lambda self,sd,strict=True,assign=False:L(self,sd,strict,True)
from chatterbox.tts import ChatterboxTTS
m=ChatterboxTTS.from_pretrained('cpu'); m.prepare_conditionals(sys.argv[1],exaggeration=.7); print('READY',flush=True)
for l in sys.stdin:
    try:
        q=json.loads(l); torch.manual_seed(q['seed']); w=m.generate(q['text'],exaggeration=q['mood'],cfg_weight=.36,temperature=.75); torchaudio.save(q['out'],w,m.sr); print('OK',flush=True)
    except Exception as e: print('ERR '+repr(e)[:200],flush=True)
'''


def _expressive(text, speed, take, tmp):
    if not (PACK / 'ready').exists(): raise RuntimeError('The expressive voice isn\'t installed yet. Install it from the Voice page first.')
    with _ex['l']:
        ref = PACK / 'ref.wav'
        if not ref.exists():
            x, _ = kokoro.speak('Okay, listen to this, because you are not going to believe it! So I invented a machine that does your homework. And at first, everybody loved it! But then, it started asking questions.', 'am_michael', 1.0); _wav(ref, x / (np.abs(x).max() + 1e-6) * .9, 24000)
        p = _ex['p']
        def line():
            while True:
                l = p.stdout.readline()
                if not l: _ex['p'] = None; raise RuntimeError('The expressive voice stopped. There may not be enough memory.')
                if l.startswith(('READY', 'OK', 'ERR')): return l.strip()
        if p is None or p.poll() is not None: p = _ex['p'] = subprocess.Popen([str(PACK / 'v/bin/python'), '-c', _EX_CODE, str(ref)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={**os.environ, 'HF_HOME': str(PACK / 'hf')}); line()
        p.stdin.write(json.dumps({'text': text, 'seed': 57 + take * 101, 'mood': .85 if '!' in text else .72, 'out': str(tmp)}) + '\n'); p.stdin.flush(); r = line()
        if r != 'OK': raise RuntimeError('The expressive voice couldn\'t say that line: ' + r[4:])
    return decode(Path(tmp).read_bytes(), speed)


def best_take(text, speed, take, tmp):
    """records a line, listens back, and records it again (up to 3 times) if a word was lost or it was read far too slowly"""
    from scipy.signal import butter, sosfilt
    W = text.split(); guess = estimate(text, speed)[1]; best = None
    for k in range(3):
        x = _expressive(text, speed, take + k * 7, tmp); chk = Path(tmp).with_suffix('.check.wav'); _wav(chk, x); T, ok = heard(W, chk); chk.unlink(missing_ok=True); Path(tmp).unlink(missing_ok=True)
        slow = len(x) / SR / max(.6, guess); score = (1 if ok is None else ok) - .12 * max(0, slow - 1.5)
        if best is None or score > best[0]: best = (score, x, T)
        if ok is None or score >= .97: break
    y = sosfilt(butter(2, 70, 'high', fs=SR, output='sos'), best[1]); y = y + .22 * sosfilt(butter(1, [2400, 5200], 'band', fs=SR, output='sos'), y)  # less rumble, a little clearer
    return y.astype(np.float32), best[2]


def install_expressive(say):
    """one-time install of the expressive voice + Whisper word timing, in its own space"""
    PACK.mkdir(parents=True, exist_ok=True); v = PACK / 'v'; py = v / 'bin' / 'python'; run = lambda *a, **k: subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, **k)
    try:
        if not py.exists():
            say('Making a separate space for it…'); run(sys.executable, '-m', 'pip', 'install', '-q', 'uv'); run(sys.executable, '-m', 'uv', 'venv', '-q', '--python', '3.11', v)
        pip = [sys.executable, '-m', 'uv', 'pip', 'install', '-q', '--python', py]; say('Installing the speech engine (about 1 GB)…'); run(*pip, 'torch==2.6.0', 'torchaudio==2.6.0', '--index-url', 'https://download.pytorch.org/whl/cpu'); run(*pip, '--no-deps', 'chatterbox-tts==0.1.4'); run(*pip, 'numpy<2', 'setuptools<81', 'librosa==0.11.0', 's3tokenizer', 'transformers==4.46.3', 'diffusers==0.29.0', 'resemble-perth==1.0.1', 'conformer==0.3.2', 'safetensors==0.5.3', 'soundfile', 'onnx', 'scipy', 'faster-whisper')
        say('Downloading the voice (about 2 GB)…'); run(py, '-c', "from huggingface_hub import hf_hub_download as d; [d(repo_id='ResembleAI/chatterbox', filename=f) for f in ('ve.safetensors','t3_cfg.safetensors','s3gen.safetensors','tokenizer.json','conds.pt')]", env={**os.environ, 'HF_HOME': str(PACK / 'hf')})
        try: say('Downloading the word timer…'); run(py, '-c', f"from faster_whisper import download_model; download_model('small', cache_dir={str(PACK / 'whisper')!r})")
        except subprocess.CalledProcessError: pass
        (PACK / 'ready').write_text('1'); say('Ready.')
    except subprocess.CalledProcessError as e: raise RuntimeError('The install stopped. ' + ('There wasn\'t enough memory. Try again when no video is being made.' if e.returncode < 0 else (e.stderr or '').strip()[-300:]))


def release():
    """the expressive voice uses about 4 GB of memory, so it is closed before drawing starts"""
    with _ex['l']:
        p, _ex['p'] = _ex['p'], None
        if p and p.poll() is None: p.kill(); p.wait()


# ---------- one narration for a project ----------
def key_of(g, v, take=0): return hashlib.sha1(json.dumps([g['text'], v.get('engine'), v.get('voice'), float(v.get('speed') or 1), take, 3, *([v['pitch'], v.get('growl', 0)] if v.get('pitch') else [])]).encode()).hexdigest()[:16]


def level(x):
    """trim silence, and give every line the same loudness"""
    if not len(x): return x, 0.0
    e = np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(480) / 480, 'same')); w = np.where(e > .03 * e.max())[0]; a = max(0, w[0] - 480) if len(w) else 0; b = min(len(x), w[-1] + 2400) if len(w) else len(x); y = x[a:b].astype(np.float64).copy(); n = min(len(y), 1400); y[-n:] *= np.linspace(1, 0, n); q = e[a:b]; q = q[q > .15 * q.max()]; return (y * .1 / np.sqrt((q ** 2).mean() + 1e-12)).astype(np.float32), a / SR


def record_path(pid, gi_text): return store.folder(pid) / 'recordings' / (hashlib.sha1(gi_text.encode()).hexdigest()[:16] + '.wav')


def cached(pid, p):
    """what has been voiced already -> {group: {words, dur, file}}"""
    v = p.get('voice') or {}; out = {}
    for i, g in enumerate(groups(p)):
        if not g['text']: continue
        f = (record_path(pid, g['text']) if v.get('engine') == 'record' else store.folder(pid) / 'voice' / (key_of(g, v, (p.get('takes') or {}).get(g['text'], 0)) + '.wav')); m = store.read(f.with_suffix('.json'))
        if m and f.exists(): out[i] = {**m, 'file': str(f)}
    return out


def make(pid, p, say=lambda *_: None, only=None):
    """speaks every line that isn't spoken yet"""
    v = p.get('voice') or {}; eng = v.get('engine', 'offline'); speed = max(.6, min(1.6, float(v.get('speed') or 1))); G = [(i, g) for i, g in enumerate(groups(p)) if g['text']]; done = cached(pid, p)
    if eng == 'record':
        miss = [g for i, g in G if i not in done]
        if miss: raise RuntimeError(f'{len(miss)} line{"s" if len(miss) > 1 else ""} still need your recording, starting with: "{miss[0]["text"][:70]}"')
        return done
    keys = store.settings()['keys']; todo = [(i, g) for i, g in G if i not in done]
    for n, (i, g) in enumerate(todo):
        say(n, len(todo), g['text']); take = (p.get('takes') or {}).get(g['text'], 0); f = store.folder(pid) / 'voice' / (key_of(g, v, take) + '.wav'); W = g['text'].split(); T = None
        if eng == 'offline': x, T = deep(g['text'], v, speed) if v.get('pitch') else kokoro.speak(g['text'], v.get('voice') or 'am_michael', speed); x = x if v.get('pitch') else resample(x, 24000)
        elif eng == 'edge': x, T = _edge(g['text'], v.get('voice') or 'en-US-AndrewMultilingualNeural', speed)
        elif eng == 'elevenlabs':
            if not keys.get('elevenlabs'): raise RuntimeError('Add your ElevenLabs key in Settings first.')
            if not v.get('voice'): raise RuntimeError('Choose an ElevenLabs voice first.')
            x, T = _eleven(g['text'], v['voice'], speed, keys['elevenlabs'])
        elif eng == 'openai':
            if not keys.get('openai'): raise RuntimeError('Add your OpenAI key in Settings first.')
            x = decode(_http('https://api.openai.com/v1/audio/speech', {'model': 'gpt-4o-mini-tts', 'voice': v.get('voice') or 'ash', 'input': g['text'], 'response_format': 'mp3', 'instructions': 'Energetic, playful storyteller for a funny short video. Natural pauses, clear punchline.'}, {'Authorization': 'Bearer ' + keys['openai']}), speed)
        elif eng == 'expressive': f.parent.mkdir(parents=True, exist_ok=True); x, T = best_take(g['text'], speed, take, f.with_suffix('.raw.wav'))
        else: raise RuntimeError('I don\'t know that voice.')
        store_line(f, x, W, T)
    if eng == 'expressive': release()
    say(len(todo), len(todo), ''); return cached(pid, p)


def resample(x, sr):
    if sr == SR: return x
    from scipy.signal import resample_poly
    return resample_poly(x, SR, sr).astype(np.float32)


def deep(text, v, speed):
    """a bigger or smaller body: pitch below 1 gives a deep giant, above 1 a tiny creature; growl roughens it"""
    from scipy.signal import resample, butter, sosfilt
    r = max(.6, min(1.6, float(v['pitch']))); x, T = kokoro.speak(text, v.get('voice') or 'am_michael', speed / r)
    y = resample(x, int(len(x) * SR / 24000 / r)).astype(np.float64); T = T and [[a / r, b / r] for a, b in T]; k = float(v.get('growl') or 0)
    if k:
        y /= np.abs(y).max() + 1e-9; t = np.arange(len(y)) / SR; e = np.sqrt(np.convolve(y ** 2, np.ones(960) / 960, 'same')); rng = np.random.default_rng(3); jit = np.cumsum(sosfilt(butter(1, 12, fs=SR, output='sos'), rng.standard_normal(len(y)))) * .02
        am = 1 - .55 * k * (.5 + .5 * np.sin(2 * np.pi * 43 * t + jit)); air = sosfilt(butter(2, [900, 4200], 'band', fs=SR, output='sos'), rng.standard_normal(len(y))) * e * .35 * k; d = np.tanh(y * (1 + 3.5 * k)) / np.tanh(1 + 3.5 * k); y = (y * (1 - .45 * k) + d * .45 * k) * am + air * np.abs(y)
    return y.astype(np.float32), T


def store_line(f, x, W, T=None):
    if len(x) < SR * .15: raise RuntimeError('That line came back silent. Try again.')
    y, cut = level(x); _wav(f, y); exact = T is not None
    if T is None: T = whisper_align(W, f); exact = T is not None
    else: T = [[max(0, a - cut - .03), max(.05, b - cut - .03)] for a, b in T]
    T = T or align(W, y); d = len(y) / SR; T = [[min(a, d - .05), min(max(b, a + .04), d)] for a, b in T]; store.write(Path(f).with_suffix('.json'), {'words': [[round(a, 3), round(b, 3)] for a, b in T], 'dur': round(d, 4), 'exact': exact})


def track(T, voiced):
    """all lines on one timeline, polished like a studio microphone"""
    y = np.zeros(int((T['duration'] + 1) * SR), np.float32)
    for l in T['lines']:
        v = voiced.get(l['group'])
        if v: x = _read(v['file']); i = int(l['start'] * SR); n = min(len(x), len(y) - i); y[i:i + n] += x[:n]
    if not np.abs(y).max(): return y
    y *= .9 / np.abs(y).max(); r = subprocess.run([ffmpeg(), '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'highpass=f=70,equalizer=f=300:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=3,acompressor=threshold=-20dB:ratio=3.5:attack=5:release=90:makeup=2,alimiter=limit=0.9', '-f', 'f32le', '-'], input=y.tobytes(), capture_output=True); return np.frombuffer(r.stdout, np.float32) if r.returncode == 0 and r.stdout else y
