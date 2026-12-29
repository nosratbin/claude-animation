"""The instructions any AI needs to write a finished storyboard for this studio."""
import json
from .project import CATALOG
from . import sound

FORMATS = {
    'auto': ('Pick the best one', 'Choose whichever format below fits the idea best.'),
    'trick': ('Cheap trick wins', 'A company or person has an annoying problem -> they pay a fortune for a serious solution -> it fails, or works for a silly reason -> somebody ordinary notices one small thing -> a ridiculously cheap trick fixes everything -> a funny last line about who pays the price. If you present it as true, use only a real story you are sure of.'),
    'invention': ('Fake invention', 'An everyday problem -> a silly invention told completely seriously -> step-by-step features that get more absurd -> it is a huge hit -> a side effect nobody planned -> a bigger "Ultra" version -> a twist that shows what it really cost, or a humiliating last line.'),
    'howto': ('If this happens to you', 'Open with "If someone ... , do not ...". Give calm, confident step-by-step advice that escalates from sensible to insane, ending on the funniest possible consequence.'),
    'rules': ('A place with strange rules', 'A normal-looking town, school or shop with one strange rule. Show three examples of the rule, then someone breaks it, then the reveal of why the rule exists.'),
    'whatif': ('What happens if...', 'A "what happens if" question about the body, nature or daily life. Explain the REAL answer with true facts, one surprising step at a time, and end with the most surprising true fact. Never invent facts.'),
    'truestory': ('True story', 'A real, checkable event told like gossip: hook with the strangest moment, go back to the start, build, and land the ending. Only facts you are sure of. If you are not sure, choose another story.'),
    'pov': ('Object with feelings', 'Tell a tiny drama from the point of view of an ordinary object (cast kind "object" with a face). Its life is as emotional as a movie. End with a twist of fate.'),
    'caveman': ('Caveman explains', 'Cave people meet a modern idea (work, meetings, rent, dating, taxes) for the first time and explain it in cave talk: short broken sentences, no "is" or "the", big feelings ("Boss want more rock. Always more rock."). One clear story from cause to effect, not a list of jokes. Cast: hair "wild", beard "wild", "fur": "#C98A4A". Places: cave props outdoors, objects club, bone, meat, mammoth, tiger, campfire. Music tribal. End on a line that is true about modern life.'),
    'horror': ('Cosy horror', 'Start ordinary, add one wrong detail, then another, then the reveal. Creepy but never gory. The last line should make people rewatch the start.'),
    'advert': ('Funny product advert', 'A real product or shop (the user describes it) sold through a short funny story. Keep every claim about the product true to what the user said. End with a clear call to action.'),
}

EXAMPLE = {
    'title': 'The Homework Robot', 'product': 'HomeworkBot', 'language': 'en', 'music': {'style': 'happy'},
    'cast': {'sam': {'kind': 'person', 'age': 'kid', 'skin': '#C98A5E', 'shirt': '#F2863A', 'hair': 'messy', 'hairColor': '#231812'}, 'bot': {'kind': 'object', 'is': 'robot'}, 'teacher': {'kind': 'person', 'skin': '#F6CBB0', 'shirt': '#7A5AC8', 'hair': 'bun', 'hairColor': '#8A5A34', 'glasses': True}},
    'props': {'homework pile': {'parts': [{'shape': 'box', 'size': [.42, .05, .3], 'at': [0, .03, 0], 'color': '#FFFFFF', 'round': .005}, {'shape': 'box', 'size': [.42, .05, .3], 'at': [.02, .09, 0], 'turn': [0, 8, 0], 'color': '#F2F2F2', 'round': .005}, {'text': 'MATHS', 'size': [.3, .12], 'at': [.02, .121, 0], 'turn': [-90, 0, 0], 'color': '#E8432F'}]}},
    'scenes': [
        {'say': 'You know when you have way too much *homework?', 'set': 'classroom', 'camera': {'shot': 'medium', 'on': 'sam', 'move': 'push in'}, 'actors': [{'who': 'sam', 'at': [0, 0], 'do': 'facepalm', 'mood': 'sad'}], 'props': [{'what': 'homework pile', 'at': [.5, 0, .1], 'size': 1.1, 'move': 'drop in', 'on': 'homework'}], 'music': 'sneaky'},
        {'say': 'So I built the *HomeworkBot!', 'set': 'studio', 'camera': {'shot': 'full', 'on': 'bot', 'move': 'crash zoom'}, 'actors': [{'who': 'bot', 'at': [0, 0], 'mood': 'happy'}], 'fx': [{'name': 'sparkles', 'on': 'HomeworkBot'}], 'sounds': [{'name': 'tada', 'on': 'HomeworkBot'}], 'music': 'happy', 'cut': 'flash'},
        {'say': 'It worked perfectly, until it asked me for *my homework.', 'set': 'classroom', 'camera': {'shot': 'medium', 'on': ['sam', 'bot'], 'move': 'push in'}, 'actors': [{'who': 'sam', 'at': [-.5, 0], 'face': 'bot', 'do': 'idle', 'mood': 'happy', 'then': [{'on': 'my', 'do': 'scream', 'mood': 'shocked'}]}, {'who': 'bot', 'at': [.5, 0], 'face': 'sam', 'do': 'talk', 'mood': 'angry'}], 'sounds': [{'name': 'record scratch', 'on': 'my'}], 'text': [{'show': 'WHAT?!', 'on': 'my'}]},
    ],
    'post': {'caption': 'I should have just done it myself 😭', 'hashtags': ['3danimation', 'funny', 'school', 'homework', 'robot'], 'comment': 'Which subject would you give the robot first? 👇'},
}


def lists():
    c = CATALOG; j = lambda k: ', '.join(c.get(k, []))
    return f'''PLACES (use the exact name): {j("sets")}
ACTIONS ("do"): {j("actions")}
MOODS: {j("moods")}
READY OBJECTS: {j("props")}
HAIR: {j("hair")}
EFFECTS ("fx"): {j("fx")}
SOUNDS: {', '.join(sound.SOUNDS)}
MUSIC: {', '.join(sound.MUSIC)}, none'''


REAL = '''THE STYLE OF THIS VIDEO IS REALISTIC (put "look": {"style": "real"} at the top level)
- People look like real humans in real places, like a high-end 3D reel. The comedy comes from a believable situation told with a straight face, so keep the world believable: no talking objects and no magic unless the user asks.
- Describe people with: gender (man, woman), age (kid, teen, adult, old), natural skin colours, hair, hairColor, outfit (tee, sweater, shirt, jacket, suit, overalls; women also blouse), shirt and pants colours that look like real cloth, beard (true, "short" or "wild"), moustache, glasses, "wear": ["cap"] or ["beanie"], and "logo": true to print the channel name on their clothes (or "logo": "TEXT"). Give uniforms to people who work together. Hair "hijab" is a headscarf.
- The most realistic places are: workshop, brick street, cosy living room. The other places work too.
- Good realistic objects: bicycle, broken bicycle, bike box, crushed bike box, tv box, fragile box, delivery van, cash pile. Invented objects look best with muted colours and real sizes.
- Act small: idle, talk, walk, think, arms crossed, hold, look around, shrug, point. Save panic, scream and dance for one moment.
- Use close and medium shots often, at most one text or effect in the whole video, and "cut": "whip" now and then.
'''


def is_real(style): return str(style or '').lower().startswith('real')


def rules(style='cartoon'):
    return f'''You write viral vertical 3D {"" if is_real(style) else "cartoon "}shorts for a studio that turns your storyboard (JSON) into a finished film. Whatever you write is exactly what gets animated, so be concrete and visual.

HOW A GREAT ONE WORKS
- First 2 seconds: a hook everyone relates to, or a sight that makes no sense yet. Never start with "Hey guys" or "In this video".
- One clear idea. Every scene either escalates it or turns it. Something new to look at every 1.5 to 3 seconds.
- Told dead seriously by a narrator, like a friend telling a story: full spoken sentences with "so", "but", "until". No lists, no hashtags in the narration.
- Three beats of escalation, then a twist nobody saw coming in the last two scenes. The last line must be short and land hard. No "the end", no "follow for more".
- Be original. If the user describes someone else's video, use only its formula: new idea, new characters, new jokes, new words.
- Universal themes (school, work, family, food, sleep, phones, money, love) beat niche ones.
- Keep it kind and safe: no real people, brands' characters, gore, hate, or dangerous instructions.

{(REAL + chr(10)) if is_real(style) else ''}HOW TO WRITE THE STORYBOARD
- One scene = one camera cut = one short piece of narration in "say" (3 to 14 words). Split a long sentence across 2 or 3 scenes; the voice stays continuous. Write numbers as words.
- Put *stars* around ONE word per scene to colour it in the captions.
- Show what is being said, at the moment it is said. Use "on": "word" (a word that is in that scene's "say") to time text, sounds, objects, effects and changes of action.
- People: "at": [x, z] in metres. x is left(-)/right(+), z is back(-)/front(+). Keep x between -1.4 and 1.4, z between -2 and 1. Stand people about 0.8 apart. The camera is in front and frames itself on whoever is in "on".
- "face": "camera", "left", "right", "away", or another actor's name. "to": [x, z] makes them move there (with do "walk", "run", "sneak").
- "then": [{{"on": "word", "do": ..., "mood": ..., "to": ..., "hold": ...}}] changes what they do in the middle of the scene. Use it for reactions and punchlines.
- "hold": any object, held in the hand. do "eat", "drink", "use phone" and "show" use it naturally. "sit" brings its own chair, "drive" its own car, "in bed" its own bed.
- Objects in the scene: {{"what": name, "at": [x, height, z], "size": height in metres, "move": one of spin, bounce, float, shake, pop in, drop in, slide in, rise, grow, shrink, roll, fly, fall over, launch, disappear, "on": word, "text": words written on it (signs, boards, tv, phone, laptop, boxes)}}. height 0 = on the floor.
- INVENT any object you need in "props": it is built from simple parts. Shapes: box, ball, cylinder, cone, cup, dome, pyramid, donut, pill, heart, star. Each part: "size" [width, height, depth] in metres, "at" [x, y, z] of its centre (y = 0 is the floor), optional "turn" in degrees, "color", "shiny" 0-1, "metal" 0-1, "glow" 0-2, "glass" 0-1. A part with "text" writes words: {{"text": "ON", "size": [0.2, 0.1], "at": [0, 0.5, 0.21], "color": "#fff"}}. "clay": 0.05 melts the parts together softly. 6 to 20 parts look good. The front faces +z. Use this for the star object of the story, so it looks special.
- A character that is an object: {{"kind": "object", "is": "egg"}} (any ready or invented object); it gets a cartoon face. Other kinds: "person", "inflatable" (balloon double), "dino".
- People can have: gender (man, woman), skin, shirt, pants, hair, hairColor (hex colours), age (kid, teen, adult, or baby), build (thin, normal, big), glasses, beard, moustache, suit, wear (crown, cap, chef hat, top hat, party hat, helmet, headphones, sunglasses, detective hat, headband).
- "camera": {{"shot": wide | full | medium | close | extreme close, "on": actor or object or list, "move": push in | pull out | crash zoom | orbit left | orbit right | pan left | pan right | rise | handheld | shake | still, "angle": front | left | right | low | high | top | side | behind}}. Change the shot size every scene. Use close for emotion, wide for scale.
- "text": [{{"show": "BOOM!", "on": "word", "style": boom | label | stamp | price | clean}}] for at most one or two big words, not the narration (captions are automatic).
- "cut": "whip", "flash", "fade" or "smooth" for special moments. "tone": "warm", "cold", "scary", "dream", "old", "black and white". "music" on a scene changes the music from there on. "pause": seconds of silence after the line (use 0.6 before a punchline). A scene with no "say" needs "seconds".
- Your own place: "set": {{"room": {{"wall": "#hex", "pattern": plain|stripes|dots|bricks|tiles|panels|wood, "floor": "#hex", "floorStyle": wood|tiles|checker|carpet|concrete, "light": day|evening|night|spooky|party, "sign": "TEXT", "window": "left", "things": [{{"what": "shelf", "at": [-2, -2]}}]}}}} or {{"outdoor": {{"ground": grass|sand|snow|road|moon|dirt|water, "sky": day|evening|night|storm|space|pink, "far": hills|mountains|city|trees|sea|none, "things": [...]}}}}. Things in a place use [x, z], with z about -2.

{lists()}'''


def write_prompt(idea, fmt='auto', seconds=35, language='English', brand='TeaRexVideo', reference='', extra='', style='cartoon'):
    n = max(8, round(seconds / 2.3)); w = round(seconds * 2.55)
    f = FORMATS.get(fmt, FORMATS['auto']); fx = f[1] if fmt != 'auto' else f[1] + '\n' + '\n'.join(f'  - {v[0]}: {v[1]}' for k, v in FORMATS.items() if k not in ('auto', 'advert'))
    mine = idea.strip() or 'You choose: something universal, surprising and very funny.'; ex = {**EXAMPLE, 'look': {'style': 'real' if is_real(style) else 'cartoon'}}
    return f'''MY VIDEO IDEA: {mine}
Write the complete storyboard for this idea. Everything you need to know is below, and my idea is repeated at the end.

{rules(style)}

EXAMPLE OF THE FORMAT (short; do not copy its story)
{json.dumps(ex, ensure_ascii=False)}

YOUR JOB
Write one complete storyboard.
Idea: {mine}
Look: {'realistic ("look": {"style": "real"})' if is_real(style) else 'cartoon ("look": {"style": "cartoon"})'}
Format: {fx}
Length: about {seconds} seconds, so about {w} spoken words in {n} to {n + 6} scenes.
Narration language: {language}. (Everything else in the JSON stays in English, but words shown on screen use the narration language.)
Channel name: {brand}. It is painted on signs and products by the studio; write "{{brand}}" where you want it. The name must be clearly readable inside the scene in at least three scenes, one of them in the first five seconds: as "text": "{{brand}}" on an object (sign, box, tv, laptop, poster, product box), as the "sign" of your own place, or in the realistic look with "logo": true on somebody's clothes. Outdoor places like park and beach have no sign of their own, so add an object there.
{('A video the user likes, for its FORMULA only (do not copy its story, characters or lines): ' + reference.strip()[:3000]) if reference.strip() else ''}
{extra.strip()[:1500]}
Also fill in "post": a caption, 5 hashtags and a pinned comment.

Think about the twist first, then write. Answer with ONLY the JSON object, starting with {{ and ending with }}.'''


def change_prompt(project, ask, scene=None):
    keep = {k: project[k] for k in ('title', 'product', 'language', 'music', 'cast', 'props', 'scenes', 'post', 'look') if k in project}
    where = f'The user is looking at scene {scene + 1} (id "{project["scenes"][scene]["id"]}"), so change that scene unless they ask for more.' if scene is not None and 0 <= scene < len(project['scenes']) else 'The change can touch any scene.'
    return f'''{rules((project.get('look') or {}).get('style'))}

HERE IS THE CURRENT STORYBOARD
{json.dumps(keep, ensure_ascii=False)}

THE USER ASKS
{ask.strip()}

{where} Keep everything they did not ask about exactly as it is, and keep the scene ids. Answer with ONLY a JSON object holding the parts that change:
{{"scenes": [only the changed or new scenes, each complete, with its id; a new scene also has "after": "id of the scene before it"], "delete": ["ids to remove"], "cast": {{only changed or new people}}, "props": {{only changed or new objects}}, "title": ..., "post": ...}}'''


def ideas_prompt(topic, fmt='auto', language='English'):
    return f'''You invent viral ideas for short 3D cartoon videos (30 to 45 seconds) told by a deadpan narrator. {FORMATS.get(fmt, FORMATS['auto'])[1] if fmt != 'auto' else 'Mix formats: ' + '; '.join(v[0] for k, v in FORMATS.items() if k != 'auto')}
Topic: {topic.strip() or 'anything universal: school, work, family, food, sleep, phones, love, money'}.
Give 6 very different ideas. Each needs a hook people relate to within 2 seconds and a twist nobody expects. No real people or existing characters. Write them in {language}.
Answer with ONLY JSON: {{"ideas": [{{"title": "...", "hook": "the first spoken line", "story": "two sentences", "twist": "the last line"}}]}}'''


def fix_prompt(text, problem):
    return f'The storyboard JSON you wrote has a problem: {problem}\nSend the whole corrected JSON again. Answer with ONLY the JSON.'


def merge(project, change):
    """applies an AI change to the current storyboard"""
    p = json.loads(json.dumps(project)); ch = change if isinstance(change, dict) else {'scenes': change}
    if 'scenes' in ch and not ch.get('delete') and not any(isinstance(s, dict) and s.get('after') for s in ch['scenes'] or []) and len(ch['scenes'] or []) >= len(p['scenes']) and len(p['scenes']) > 1: p['scenes'] = ch['scenes']
    else:
        S = p['scenes']; ids = lambda: [s.get('id') for s in S]
        for s in ch.get('scenes') or []:
            if not isinstance(s, dict): continue
            a = s.pop('after', None)
            if s.get('id') in ids(): S[ids().index(s['id'])] = s
            else: S.insert(ids().index(a) + 1 if a in ids() else len(S), s)
        dl = set(map(str, ch.get('delete') or [])); p['scenes'] = [s for s in S if str(s.get('id')) not in dl] or S
    for k in ('cast', 'props'):
        if isinstance(ch.get(k), dict): p[k] = {**(p.get(k) or {}), **ch[k]}
    for k in ('title', 'product', 'post', 'music', 'language'):
        if ch.get(k): p[k] = ch[k]
    return p
