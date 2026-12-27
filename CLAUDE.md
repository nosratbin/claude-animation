# TeaRex Studio
Turns a JSON storyboard into a vertical 3D cartoon video. Python server (`tearex/`), three.js engine (`web/engine/`), no build step.

- Run: `bash start.sh`. Tests: `.venv/bin/python -m unittest discover tests`.
- Make a video from the command line: write `story.json` following `python -m tearex guide "idea"`, then `check`, then `make`.
- `web/engine/director.js` draws any moment of a storyboard and must stay a pure function of time: no Math.random, no clocks.
- Timing rules live twice and must agree: `when()` in `tearex/sound.py` and in `web/engine/director.js`.
- New places go in `sets.js`, objects in `props.js` (LIB), actions in `director.js` (DO), sounds in `sound.py` (SOUNDS). The lists the AI sees update by themselves (`web/catalog.json` is written when a drawing page starts).
- Never put videos, keys or the user's data in the repository.
