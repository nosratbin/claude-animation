# TeaRex Studio

Make vertical 3D videos from a sentence, as a cartoon or with realistic people. Any AI writes the story (or you do), and the studio does the rest: 3D scenes, voice, captions, music, sound effects and the finished MP4.

Everything runs on GitHub's computer. Your own Mac, PC or phone only shows the page.

## Open it

1. On this repository's page, press **Code**, open the **Codespaces** tab, and press **Create codespace on main**.
2. Wait 3 to 5 minutes the first time while it sets itself up. After that it opens in under a minute.
3. The studio opens in a new browser tab. If it doesn't, open the **Ports** tab at the bottom and click the globe next to **8765**.

If the page says it isn't ready, wait for "The studio is running" in the terminal and reload. You can always start it yourself with `bash start.sh`.

## Make a video

1. Type an idea, choose **Cartoon** or **Realistic**, and press **Write my video**.
2. Without an AI key, the studio gives you instructions to copy into ChatGPT, Claude, Gemini or any other chat. Your idea is already inside them, on the first line. Paste the answer back. With a key (Settings), it happens by itself.
3. Look through the scenes. Change anything by hand, or tell the AI what to change.
4. Press **Watch draft** for a quick look, then **Make video** for Full HD.
5. Download the video, the cover and the caption.

## Cartoon or realistic

Both use the same storyboard, so you can switch a finished video in the **Style** tab and nothing else changes.

- **Cartoon:** round 3D characters, objects with faces, dinosaurs, cave people.
- **Realistic:** lifelike people (men, women, kids, older people, any skin colour) with outfits, beards, glasses, caps and headscarves, soft light and a camera that blurs the background. Captions are small and white. It takes longer to draw than the cartoon look.

To describe a realistic person in a storyboard: `"gender"`, `"age"`, `"skin"`, `"hair"`, `"hairColor"`, `"outfit"` (tee, sweater, shirt, blouse, jacket, suit, overalls), `"shirt"`, `"pants"`, `"beard"`, `"glasses"`, `"wear": ["cap"]`, `"logo": true`.

## Good to know

- **Free hours.** Codespaces has a free monthly allowance. Stop the codespace when you're done: github.com/codespaces, the three dots, **Stop codespace**. It also stops by itself after 30 minutes without use. For long videos, raise that limit first: github.com/settings/codespaces, **Default idle timeout** (up to 240 minutes). If it stops in the middle, open it again and press **Make video**: finished parts are kept.
- **Your videos live in the codespace**, in `/workspaces/TeaRex videos`, not in this repository. GitHub deletes a codespace that isn't opened for a while (30 days by default). Use **Settings > Download all my videos** to keep a copy.
- **Your AI keys** are saved only in the codespace, never in this repository.
- **Faster videos.** When you create the codespace you can choose a 4-core machine. It draws about twice as fast and uses the free hours twice as fast.
- **Voices.** The built-in voice is free and private. The online voices are Microsoft Edge's, used unofficially, so they may stop working one day. The expressive voice is a 3 GB install and needs about 5 GB of memory while it records, so it is slow on the smallest machine.

## On your own computer

It also runs on a Mac or Linux computer with Python 3.10+ and Google Chrome: `bash start.sh`. On Windows, use WSL. This uses your own computer's power instead of GitHub's.

## For AIs and scripts

- `.venv/bin/python -m tearex guide "my idea"` prints everything an AI needs to write a storyboard.
- `.venv/bin/python -m tearex check story.json` looks for mistakes.
- `.venv/bin/python -m tearex make story.json -o film.mp4` makes the video (`--draft` for a quick one).
- Finished examples are in `examples/`.

Licences of the parts inside are listed in `licenses/README.md`.
