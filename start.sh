#!/usr/bin/env bash
# Starts the studio. In a codespace this happens by itself.
cd "$(dirname "$0")"
[ -f .venv/ready ] || bash setup.sh || exit 1
PORT=8765
if [ "${1:-}" = "--background" ]; then
  if curl -fs "http://127.0.0.1:$PORT/api/state" >/dev/null 2>&1; then echo "The studio is already running."; exit 0; fi
  D=""; command -v setsid >/dev/null && D=setsid  # keeps running after the codespace's start command ends
  nohup $D .venv/bin/python -m tearex --port $PORT --no-browser > /tmp/tearex.log 2>&1 < /dev/null &
  for _ in $(seq 40); do curl -fs "http://127.0.0.1:$PORT/api/state" >/dev/null 2>&1 && { echo "TeaRex Studio is running on port $PORT."; exit 0; }; sleep .5; done
  echo "The studio didn't start. Details:"; tail -20 /tmp/tearex.log; exit 1
fi
if curl -fs "http://127.0.0.1:$PORT/api/state" >/dev/null 2>&1; then echo "The studio is already running. Open the Ports tab and click the globe next to 8765."; exit 0; fi
exec .venv/bin/python -m tearex --port $PORT
