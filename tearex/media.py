"""Finds ffmpeg and Chrome, and converts sound."""
import os, shutil, subprocess, sys
from functools import lru_cache
from pathlib import Path
import numpy as np


@lru_cache
def ffmpeg():
    if os.environ.get('FFMPEG'): return os.environ['FFMPEG']
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        f = shutil.which('ffmpeg')
        if f: return f
        raise RuntimeError('The video maker (ffmpeg) is missing. Run setup again.')


def chrome():
    L = [os.environ.get('CHROME')] + [shutil.which(x) for x in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge')]
    L += sorted((str(p) for p in (d for b in (Path(os.environ.get('PLAYWRIGHT_BROWSERS_PATH') or Path.home() / '.cache/ms-playwright'),) for d in b.glob('chromium*/chrome-*/*')) if p.name in ('chrome', 'headless_shell', 'chrome-headless-shell')), key=lambda s: 'headless' in s)
    if sys.platform == 'darwin': L += [f'/Applications/{a}.app/Contents/MacOS/{a}' for a in ('Google Chrome', 'Microsoft Edge', 'Chromium', 'Brave Browser')]
    if os.name == 'nt': L += [os.path.join(b, p) for b in (os.environ.get('ProgramFiles', ''), os.environ.get('ProgramFiles(x86)', ''), os.environ.get('LOCALAPPDATA', '')) for p in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe')]
    return next((p for p in L if p and os.path.exists(p)), None)


def decode(data, speed=1.0, sr=48000):
    """any audio file -> mono float32"""
    r = subprocess.run([ffmpeg(), '-v', 'error', '-i', '-', '-af', f'aresample={sr}' + (f',atempo={speed}' if abs(speed - 1) > .01 else ''), '-ac', '1', '-f', 'f32le', '-'], input=data, capture_output=True)
    if r.returncode or not r.stdout: raise RuntimeError('That sound file can\'t be read. Try an MP3, WAV or M4A.')
    return np.frombuffer(r.stdout, np.float32).copy()
