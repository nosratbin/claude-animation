"""Talks to any AI: Claude, ChatGPT, Gemini, Groq, OpenRouter, DeepSeek, a model on your own server... or none (copy and paste)."""
import json, re, urllib.error, urllib.request
from . import store, guide
from .project import extract_json, normalise, Problem

PROVIDERS = [
    {'id': 'paste', 'name': 'Any AI chat (copy and paste)', 'about': 'Free. Works with ChatGPT, Claude, Gemini, DeepSeek or any other chat. No key needed.'},
    {'id': 'anthropic', 'name': 'Claude', 'about': 'Needs an Anthropic API key', 'url': 'https://api.anthropic.com/v1', 'model': 'claude-sonnet-5-6', 'link': 'https://console.anthropic.com/settings/keys'},
    {'id': 'gemini', 'name': 'Google Gemini', 'about': 'Needs a Gemini API key from Google AI Studio', 'url': 'https://generativelanguage.googleapis.com/v1beta/openai', 'model': 'gemini-3.8-flash', 'link': 'https://aistudio.google.com/apikey'},
    {'id': 'openai', 'name': 'OpenAI (ChatGPT)', 'about': 'Needs an OpenAI API key, which is separate from a ChatGPT plan', 'url': 'https://api.openai.com/v1', 'model': '', 'link': 'https://platform.openai.com/api-keys'},
    {'id': 'openrouter', 'name': 'OpenRouter', 'about': 'One key for hundreds of models', 'url': 'https://openrouter.ai/api/v1', 'model': '', 'link': 'https://openrouter.ai/keys'},
    {'id': 'groq', 'name': 'Groq', 'about': 'Very fast open models', 'url': 'https://api.groq.com/openai/v1', 'model': '', 'link': 'https://console.groq.com/keys'},
    {'id': 'deepseek', 'name': 'DeepSeek', 'about': 'Low-cost', 'url': 'https://api.deepseek.com/v1', 'model': 'deepseek-chat', 'link': 'https://platform.deepseek.com/api_keys'},
    {'id': 'mistral', 'name': 'Mistral', 'about': 'Needs a Mistral key', 'url': 'https://api.mistral.ai/v1', 'model': 'mistral-large-latest', 'link': 'https://console.mistral.ai/api-keys'},
    {'id': 'xai', 'name': 'xAI Grok', 'about': 'Needs an xAI key', 'url': 'https://api.x.ai/v1', 'model': '', 'link': 'https://console.x.ai'},
    {'id': 'custom', 'name': 'Another service', 'about': 'Any service that speaks the OpenAI format, including Ollama and LM Studio', 'url': '', 'model': ''},
]
BY = {p['id']: p for p in PROVIDERS}


def _call(url, key, kind, body=None, timeout=300):
    h = {'Content-Type': 'application/json', 'User-Agent': 'TeaRexStudio/1.0', **({'x-api-key': key, 'anthropic-version': '2023-06-01'} if kind == 'anthropic' else {'Authorization': 'Bearer ' + key} if key else {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, h), timeout=timeout) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        t = e.read().decode('utf-8', 'replace')
        try: j = json.loads(t); j = j[0] if isinstance(j, list) else j; t = j.get('error', {}).get('message') if isinstance(j.get('error'), dict) else j.get('error') or j.get('message') or t
        except Exception: pass
        why = {401: 'The key was not accepted. Check it in Settings.', 402: 'That account is out of credit.', 403: 'That key isn\'t allowed to use this model.', 404: 'That model wasn\'t found. Choose another one in Settings.', 429: 'The AI is busy, or your limit is used up. Wait a minute, or use copy and paste.'}.get(e.code, f'The AI service answered with error {e.code}.')
        raise RuntimeError(f'{why} ({str(t)[:220]})')
    except urllib.error.URLError as e: raise RuntimeError(f'I couldn\'t reach the AI service ({e.reason}).')
    except TimeoutError: raise RuntimeError('The AI took too long to answer. Try again.')


def config(s=None):
    s = s or store.settings(); pid = s.get('provider', 'paste'); p = BY.get(pid, BY['paste']); return pid, (s['urls'].get(pid) or p.get('url', '')).rstrip('/'), s['keys'].get(pid, ''), s['models'].get(pid) or p.get('model', '')


def models(pid=None):
    s = store.settings(); pid = pid or s['provider']; _, url, key, _m = config({**s, 'provider': pid}); r = _call(url + '/models' + ('?limit=100' if pid == 'anthropic' else ''), key, pid, timeout=30); ids = [m.get('id', '').removeprefix('models/') for m in r.get('data', [])]
    return sorted(i for i in ids if i and not re.search(r'embed|whisper|tts|audio|image|moderation|dall|sora|veo|imagen|guard|rerank|transcri|realtime|babbage|davinci', i, re.I))


def ask(prompt, history=None):
    pid, url, key, model = config()
    if pid == 'paste': raise RuntimeError('Copy-and-paste mode is on. Choose an AI in Settings to do this automatically.')
    if not url.startswith(('http://', 'https://')): raise RuntimeError('Add the address of the AI service in Settings.')
    if not key and pid != 'custom': raise RuntimeError(f'Add your {BY[pid]["name"]} key in Settings first.')
    if not model:
        L = models(pid)
        if not L: raise RuntimeError('Choose a model in Settings.')
        model = L[0]; raise RuntimeError(f'Choose a model for {BY[pid]["name"]} in Settings (for example "{model}").')
    msgs = (history or []) + [{'role': 'user', 'content': prompt}]
    if pid == 'anthropic': r = _call(url + '/messages', key, pid, {'model': model, 'max_tokens': 16000, 'messages': msgs}); return ''.join(b.get('text', '') for b in r.get('content', [])), r.get('stop_reason') == 'max_tokens'
    r = _call(url + '/chat/completions', key, pid, {'model': model, 'messages': msgs}); c = (r.get('choices') or [{}])[0]; return (c.get('message') or {}).get('content') or '', c.get('finish_reason') == 'length'


def storyboard(prompt, say=lambda m: None, apply=lambda d: normalise(d)):
    """asks, reads, and lets the AI repair its own mistakes (up to twice)"""
    hist = []; q = prompt
    for n in range(3):
        say('The AI is writing…' if n == 0 else 'Asking the AI to fix a small mistake…'); a, cut = ask(q, hist)
        try: return apply(extract_json(a))
        except Problem as e:
            if n == 2: raise RuntimeError(f'The AI\'s answer couldn\'t be used: {e}')
            hist = [{'role': 'user', 'content': prompt}, {'role': 'assistant', 'content': a or '(empty)'}]; q = guide.fix_prompt(a, 'it was cut off because it was too long, so make it shorter' if cut else str(e))


def ideas(topic, fmt, language):
    a, _ = ask(guide.ideas_prompt(topic, fmt, language)); d = extract_json(a); return [i for i in (d.get('ideas') if isinstance(d, dict) else d) or [] if isinstance(i, dict)][:8]
