#!/usr/bin/env bash
# Prepares the studio on a fresh computer (a GitHub codespace, or any Linux or Mac). Safe to run again.
set -u
cd "$(dirname "$0")"
say() { printf '\n\033[1;32m%s\033[0m\n' "$*"; }
PY=""
for p in python3.12 python3.13 python3.11 python3.10 python3 python; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] else 1)' 2>/dev/null; then PY="$p"; break; fi
done
[ -z "$PY" ] && { echo "Python 3.10 or newer is needed. Get it from https://www.python.org/downloads/ and run this again."; exit 1; }

say "1/4  Installing the Python parts"
[ -x .venv/bin/python ] || "$PY" -m venv .venv || { command -v sudo >/dev/null && sudo apt-get update -qq && sudo apt-get install -y -qq python3-venv && "$PY" -m venv .venv; }
.venv/bin/python -m pip install -q --upgrade pip 2>/dev/null
.venv/bin/python -m pip install -q -r requirements.txt || { echo "The Python parts couldn't be installed. Check the internet connection and run: bash setup.sh"; exit 1; }

say "2/4  Finding a browser to draw with"
find_chrome() { .venv/bin/python -c 'from tearex.media import chrome; import sys; c = chrome(); print(c or ""); sys.exit(0 if c else 1)'; }
if ! find_chrome >/dev/null; then
  if [ "$(uname)" = "Linux" ]; then
    .venv/bin/python -m pip install -q playwright && .venv/bin/python -m playwright install --with-deps chromium >/tmp/tearex-chrome.log 2>&1 || tail -5 /tmp/tearex-chrome.log
  fi
  find_chrome >/dev/null || { echo "I couldn't install a browser for drawing. Install Google Chrome, then run: bash setup.sh"; exit 1; }
fi
echo "   $(find_chrome)"
if [ "$(uname)" = "Linux" ] && command -v apt-get >/dev/null && ! fc-list 2>/dev/null | grep -qi 'emoji'; then (sudo -n apt-get install -y -qq fonts-noto-color-emoji || apt-get install -y -qq fonts-noto-color-emoji) >/dev/null 2>&1; fi

say "3/4  Getting the built-in voice (about 120 MB)"
.venv/bin/python -m tearex prepare || echo "   The voice will be downloaded the first time you record."

say "4/4  Ready"
echo "   Start the studio with:  bash start.sh"
touch .venv/ready
