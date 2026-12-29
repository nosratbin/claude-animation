# TeaRex Studio
Turns a JSON storyboard into a vertical 3D video, in a cartoon or a realistic look (`look.style`: `cartoon` or `real`). Python server (`tearex/`), three.js engine (`web/engine/`), no build step.

- Run: `bash start.sh`. Tests: `.venv/bin/python -m unittest discover tests`.
- Make a video from the command line: write `story.json` following `python -m tearex guide "idea"`, then `check`, then `make`.
- `web/engine/director.js` draws any moment of a storyboard and must stay a pure function of time: no Math.random, no clocks.
- Timing rules live twice and must agree: `when()` in `tearex/sound.py` and in `web/engine/director.js`.
- The realistic look shares `director.js`. `realpeople.js` gives a real body the director's cartoon joint angles, `realfilm.js` is its camera, `realsets.js` its places and objects, `web/real/` its files (people as packed `.gz`, recolourable textures). Check both looks after changing the director.
- New places go in `sets.js`, objects in `props.js` (LIB), actions in `director.js` (DO), sounds in `sound.py` (SOUNDS). The lists the AI sees update by themselves (`web/catalog.json` is written when a drawing page starts).
- Never put videos, keys or the user's data in the repository.
