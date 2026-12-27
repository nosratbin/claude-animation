"""python -m tearex                      opens the studio
python -m tearex make story.json      makes a video without opening anything (add --draft for a quick one, -o film.mp4 to choose the file)
python -m tearex check story.json     looks for mistakes in a storyboard
python -m tearex guide "my idea"      prints the instructions to give to any AI"""
import argparse, json, shutil, sys, time, webbrowser
from pathlib import Path


def main():
    a = argparse.ArgumentParser(prog='tearex', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('do', nargs='?', default='studio', choices=['studio', 'make', 'check', 'guide', 'prepare']); a.add_argument('what', nargs='?'); a.add_argument('-o', '--out'); a.add_argument('--draft', action='store_true'); a.add_argument('--port', type=int, default=8765); a.add_argument('--workers', type=int); a.add_argument('--no-browser', action='store_true'); o = a.parse_args()
    from . import store, project, guide
    if o.do == 'guide': print(guide.write_prompt(o.what or '')); return
    if o.do == 'prepare':
        from . import kokoro
        kokoro.prepare(); kokoro.speak('Ready to go!'); print('The voice is ready.'); return
    if o.do in ('make', 'check'):
        if not o.what: a.error('give me a storyboard file, for example: make story.json')
        try: p, notes = project.normalise(project.extract_json(Path(o.what).read_text('utf-8')))
        except (project.Problem, OSError) as e: sys.exit(f'Problem: {e}')
        for n in notes: print('·', n)
        print(f'"{p["title"]}": {len(p["scenes"])} scenes, about {project.timing(p)["duration"]:.0f} seconds.')
        if o.do == 'check': return
    from . import server, render
    srv, farm = server.start(o.port, o.workers); url = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        if o.do == 'make':
            pid = store.create(p); last = ['']
            def say(st, i, n, m):
                if st + str(int(i / max(1, n) * 20)) != last[0]: last[0] = st + str(int(i / max(1, n) * 20)); print(f'{int(100 * i / max(1, n)):3}%  {m}', flush=True)
            r = render.export(farm, pid, 'draft' if o.draft else 'good', say); f = store.folder(pid) / r['file']
            if o.out: shutil.copy(f, o.out); f = Path(o.out)
            print('Done:', f); [print('·', n) for n in r['notes']]; return
        print(f'\n  TeaRex Studio is running.\n  Open {url}' + ('  (or the "Ports" tab, port ' + str(srv.server_address[1]) + ', globe icon)' if store.IN_CLOUD else '') + '\n  Keep this window open. Press Ctrl+C to stop.\n', flush=True)
        if not o.no_browser and not store.IN_CLOUD: webbrowser.open(url)
        while True: time.sleep(3600)
    except KeyboardInterrupt: print('Goodbye!')
    finally: farm.close()


if __name__ == '__main__': main()
