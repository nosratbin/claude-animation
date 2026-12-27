"""Offline narrator (Kokoro-82M, Apache-2.0). Reads the model's own sound lengths, so every caption lands exactly on its word."""
import ctypes, json, re, threading, urllib.request, hashlib, os
from pathlib import Path
import numpy as np
from . import store

BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
FILES = {'full': ('kokoro-v1.0.onnx', 300e6), 'small': ('kokoro-v1.0.int8.onnx', 80e6), 'voices': ('voices-v1.0.bin', 20e6)}
VOICES = {'am_michael': 'Michael · steady storyteller', 'am_puck': 'Puck · playful', 'am_fenrir': 'Fenrir · deep', 'am_onyx': 'Onyx · low and serious', 'am_adam': 'Adam · calm', 'am_eric': 'Eric · bright', 'af_heart': 'Heart · warm', 'af_bella': 'Bella · lively', 'af_nicole': 'Nicole · whispery', 'af_sarah': 'Sarah · clear', 'af_nova': 'Nova · modern', 'bm_george': 'George · British documentary', 'bm_fable': 'Fable · British storyteller', 'bm_lewis': 'Lewis · British, deep', 'bf_emma': 'Emma · British, calm', 'bf_isabella': 'Isabella · British', 'hf_alpha': 'Alpha · Hindi', 'hm_omega': 'Omega · Hindi', 'ef_dora': 'Dora · Spanish', 'em_alex': 'Alex · Spanish', 'ff_siwis': 'Siwis · French', 'if_sara': 'Sara · Italian', 'pf_dora': 'Dora · Portuguese', 'pm_alex': 'Alex · Portuguese'}
LANG = {'a': 'en-us', 'b': 'en-gb', 'h': 'hi', 'e': 'es', 'f': 'fr-fr', 'i': 'it', 'p': 'pt-br'}
VOCAB = json.loads((Path(__file__).parent / 'kokoro_vocab.json').read_text('utf-8'))
_lock = threading.Lock(); _s = {}


def _get(name, least, say=print):
    p = store.MODELS / name
    if p.exists() and p.stat().st_size > least: return p
    store.MODELS.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix('.part'); say(f'Downloading the offline voice ({name}), once only…')
    with urllib.request.urlopen(BASE + name, timeout=60) as r, open(tmp, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)
    if tmp.stat().st_size < least: raise RuntimeError('The voice download stopped early. Please try again.')
    tmp.replace(p); return p


def prepare(say=print):
    """fetch the model and expose the lengths it predicts for every sound"""
    m = _get(*FILES['small'], say); _get(*FILES['voices'], say); q = m.with_name('kokoro-timed.onnx')
    if not q.exists():
        try:
            import onnx
            g = onnx.load(str(m)); node = next(n for n in g.graph.node if n.op_type == 'Clip' and n.name == '/encoder/Clip'); g.graph.output.append(onnx.helper.make_empty_tensor_value_info(node.output[0])); onnx.save(g, str(q) + '.part'); os.replace(str(q) + '.part', q)
        except Exception as e: say(f'(captions will use estimated word times: {e})'); return m
    return q


def _espeak():
    if 'e' not in _s:
        import espeakng_loader
        lib = ctypes.cdll.LoadLibrary(espeakng_loader.get_library_path()); lib.espeak_Initialize(2, 0, espeakng_loader.get_data_path().encode(), 0); lib.espeak_TextToPhonemes.restype = ctypes.c_char_p; lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int, ctypes.c_int]; _s['e'] = lib
    return _s['e']


def phones(text, lang):
    lib = _espeak(); lib.espeak_SetVoiceByName(lang.encode()); buf = ctypes.create_string_buffer(text.encode('utf-8')); p = ctypes.c_void_p(ctypes.addressof(buf)); out = []
    while p.value:
        r = lib.espeak_TextToPhonemes(ctypes.byref(p), 1, 2)
        if r: out.append(r.decode('utf-8'))
    s = re.sub(r'\([a-z\-]+\)', '', ' '.join(out)).replace('_', '')
    if lang.startswith('en'):
        for a, b in (('ʔn̩', 'tn'), ('ʔ', 't'), ('aɪ', 'I'), ('aʊ', 'W'), ('dʒ', 'ʤ'), ('eɪ', 'A'), ('tʃ', 'ʧ'), ('ɔɪ', 'Y'), ('əl', 'ᵊl'), ('ʲ', ''), ('ɚ', 'əɹ'), ('r', 'ɹ'), ('x', 'k'), ('ɐ', 'ə'), ('ɬ', 'l'), ('̃', '')): s = s.replace(a, b)
        for a, b in ((('oʊ', 'O'), ('ɜːɹ', 'ɜɹ'), ('ɜː', 'ɜɹ'), ('ɪə', 'iə'), ('ː', '')) if lang == 'en-us' else (('eə', 'ɛː'), ('iə', 'ɪə'), ('əʊ', 'Q'))): s = s.replace(a, b)
    return s.strip()


def _session():
    if 'm' not in _s:
        import onnxruntime as ort
        o = ort.SessionOptions(); o.log_severity_level = 3; _s['m'] = ort.InferenceSession(str(prepare()), o, providers=['CPUExecutionProvider']); _s['v'] = np.load(store.MODELS / FILES['voices'][0])
    return _s['m'], _s['v']


def speak(text, voice='am_michael', speed=1.0):
    """-> (audio 24 kHz float32, [[start, end] per word] or None)"""
    with _lock:
        sess, V = _session(); voice = voice if voice in V.files else 'am_michael'; lang = LANG.get(voice[0], 'en-us'); W = text.split(); ids, span = [], []; i = 0
        while i < len(W):
            j = i
            while j < len(W) - 1 and not re.search(r'[.,!?;:…।—]["”’\')]*$', W[j]): j += 1
            clause = W[i:j + 1]; clean = [re.sub(r'^\W+|\W+$', '', w, flags=re.U) or w for w in clause]; ph = phones(' '.join(clean), lang).split()
            if len(ph) != len(clean): ph = [phones(w, lang).replace(' ', '') for w in clean]
            for w, q in zip(clause, ph):
                if ids: ids.append(VOCAB[' '])
                a = len(ids); ids += [VOCAB[c] for c in q if c in VOCAB]; span.append((a, len(ids))); m = re.search(r'([.,!?;:…—।])["”’\')]*$', w)
                if m: ids.append(VOCAB['.' if m[1] == '।' else m[1]])
            i = j + 1
        if len(ids) > 500: raise RuntimeError('That sentence is too long to say in one breath. Split it into two.')
        style = V[voice][min(len(ids), 509)].astype(np.float32).reshape(1, 256); r = sess.run(None, {'tokens': np.array([[0, *ids, 0]], np.int64), 'style': style, 'speed': np.array([speed], np.float32 if 'float' in sess.get_inputs()[2].type else np.int32)}); x = np.asarray(r[0], np.float32).reshape(-1)
        if len(r) < 2: return x, None
        d = np.asarray(r[1]).reshape(-1).astype(float); u = len(x) / 24000 / d.sum(); c = np.concatenate([[0], np.cumsum(d)]) * u
        return x, [[float(c[a + 1]), float(c[max(b, a + 1) + 1 - (0 if b > a else 1)])] for a, b in span]
