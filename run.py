"""Keyboard Themes: animated themes for a full-size Razer keyboard. Run start.bat, then open http://127.0.0.1:8790/preview"""
import datetime as dt, glob, json, os, re, threading, time, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import extras, keys

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8790
CHROMA = 'http://localhost:54235/razer/chromasdk'     # Razer's Chroma software, which runs on this PC
RAZER_LOGS = os.path.expandvars(r'%LOCALAPPDATA%\Razer\RazerAppEngine\User Data\Logs')
APP = {'title': 'Keyboard Themes', 'description': 'Animated keyboard themes', 'author': {'name': 'local', 'contact': 'localhost'},
       'device_supported': ['keyboard'], 'category': 'application'}
NAMES = {'runescape': 'RuneScape', 'dragonball': 'Dragon Ball', 'l4d': 'Left 4 Dead', 'deadrising': 'Dead Rising', 'eldenring': 'Elden Ring', 'vicecity': 'Vice City', 'amongus': 'Among Us', 'residentevil': 'Resident Evil', 'starwars': 'Star Wars', 'gta4': 'GTA IV', 'sanandreas': 'San Andreas', 'gta5': 'GTA V', 'donkeykong': 'Donkey Kong Country', 'dc': 'DC', 'nineties': '90s', 'spaceinvaders': 'Space Invaders', 'rocketleague': 'Rocket League', 'streetfighter': 'Street Fighter', 'twistedmetal': 'Twisted Metal', 'msn': 'MSN Messenger', 'aero': 'Frutiger Aero', 'windowsxp': 'Windows XP', 'playstation': 'PlayStation', 'tonyhawk': "Tony Hawk's Underground", 'carnevil': 'CarnEvil', 'weed': 'Joint, Blunt & Bong', 'goku': 'Goku', 'vegeta': 'Vegeta', 'piccolo': 'Piccolo', 'gohan': 'Gohan SSJ2', 'cell': 'Cell', 'android18': 'Android 18', 'buu': 'Majin Buu', 'pacmangame': 'Pac-Man', 'mortalkombat': 'Mortal Kombat', 'reddead': 'Red Dead 2', 'godofwar': 'God of War', 'crash': 'Crash Bandicoot', 'spongebob': 'SpongeBob', 'rickmorty': 'Rick and Morty', 'lavalamp': 'Lava Lamp', 'racecar': 'Race Car', 'guitarhero': 'Guitar Hero', 'aurora': 'Northern Lights', 'mariokart': 'Mario Kart', 'sunsetsea': 'Ocean Sunset', 'muertos': 'Dia de los Muertos', 'callofduty': 'Call of Duty', 'sims': 'The Sims', 'darksouls': 'Dark Souls', 'animalcrossing': 'Animal Crossing', 'angrybirds': 'Angry Birds', 'onepiece': 'One Piece', 'demonslayer': 'Demon Slayer', 'simpsons': 'The Simpsons', 'strangerthings': 'Stranger Things', 'gameboy': 'Game Boy', 'rainycity': 'Rainy City', 'dragon': 'Dragon Fire', 'gta6': 'GTA 6', 'dnd': 'Dungeons & Dragons', 'eyeballs': 'Eyeballs', 'flappybird': 'Flappy Bird', 'dinorun': 'Dino Run', 'spyro': 'Spyro the Dragon', 'finnjake': 'Finn and Jake', 'regularshow': 'Mordecai and Rigby', 'spiderman': 'Spider-Man', 'gunfire': 'Gunfire', 'joker': 'Joker and Harley'}
with open(os.path.join(HERE, 'config.json'), encoding='utf-8') as f:
    CONFIG = json.load(f)
PICK = {'name': None, 'until': 0.0}
SHOW = {'order': None}


def chroma_int(col):            # Razer wants blue*65536 + green*256 + red
    r, g, b = col
    return r | g << 8 | b << 16


def chroma_call(method, url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json'}, method=method)
    return json.loads(urllib.request.urlopen(req, timeout=3).read() or b'null')


def brighten(frame):            # lifts the dark and middle shades; full colours are already as bright as the keys go
    if isinstance(frame, str) or frame is None:
        return frame
    def up(px):                 # key lights are not a screen: weaker channels are pulled down so orange stays orange and pink stays pink
        top = max(px)
        bright = 255 * (top / 255) ** 0.7
        return tuple(round(bright * (v / top) ** 1.8) for v in px) if top else px
    return [[up(px) for px in row] for row in frame] if isinstance(frame, list) else up(frame)


def razer_state():              # what Razer's lighting engine says it shows: 'chromaConnect' (a Chroma app, like us), 'software' (its own profile) or None
    try:
        with open(max(glob.glob(os.path.join(RAZER_LOGS, 'lighting-engine*.log')), key=os.path.getmtime), 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 400000))
            hits = re.findall(r'lightingState:(chromaConnect|software)', f.read().decode('utf-8', 'replace'))
    except (OSError, ValueError):
        return None
    return hits[-1] if hits else None


def current():
    if PICK['name'] and time.monotonic() < PICK['until']:
        return PICK['name']
    if keys.theme_by_name(CONFIG.get('theme')):
        return CONFIG['theme']
    return keys.slot_at(time.time())[0].__name__


def four20(when):       # seconds into the 4:20 show (4:20 AM and PM, 4 min 20 s long), or None
    t = (when.hour % 12 - 4) * 3600 + (when.minute - 20) * 60 + when.second + when.microsecond / 1e6
    return t if 0 <= t < keys.SHOW_420 else None


def frame():
    now = time.time()
    t = four20(dt.datetime.now())
    if t is not None:       # takes over whatever theme is picked
        if t < 1 or not SHOW['order']:
            SHOW['order'] = keys.show_order(len(keys.VARIANTS_420) - 1)
        return keys.dim(brighten(keys.show_420(t, SHOW['order'])), max(0.6, float(CONFIG.get('brightness', 1.0))))
    name = current()
    if time.monotonic() < PICK['until']:
        look = keys.theme_by_name(name)(now)
    elif keys.theme_by_name(CONFIG.get('theme')):
        look = extras.weather_over(keys.theme_by_name(name)(now), now)
    else:
        look = extras.weather_over(keys.idle(now), now)
    look = keys.dim(brighten(look), float(CONFIG.get('brightness', 1.0)))
    return look


def nudge():            # Razer sometimes checks for new apps a split second too early; a short dummy app makes it look again
    try:
        time.sleep(2.5)
        uri = chroma_call('POST', CHROMA, dict(APP, title='Keyboard colour test'))['uri']    # its own name: sharing ours drops us
        time.sleep(1.5)
        chroma_call('PUT', uri + '/heartbeat')
        time.sleep(1.0)
        chroma_call('DELETE', uri)
    except (OSError, ValueError, KeyError):
        pass


def keyboard_loop():
    uri, beat, since, bad = None, 0.0, None, False
    while True:
        try:
            if uri is None:
                uri, since = chroma_call('POST', CHROMA, APP)['uri'], time.monotonic()
                threading.Thread(target=nudge, daemon=True).start()
            r = chroma_call('PUT', uri + '/keyboard', {'effect': 'CHROMA_CUSTOM', 'param': [[chroma_int(px) for px in row] for row in frame()]})
            if r.get('result'):
                uri = None                      # Razer lost us: register again
            elif time.monotonic() - beat > 8:
                chroma_call('PUT', uri + '/heartbeat')
                beat = time.monotonic()
            if uri and since and time.monotonic() - since > 10:
                if razer_state() == 'software':     # Razer is still showing its own lighting: appear again
                    chroma_call('DELETE', uri)
                    uri = None
                else:
                    since = None
            bad = False
        except (OSError, ValueError, KeyError, AttributeError) as e:
            if not bad:
                print('Razer software not reachable. Is Razer Synapse running with Chroma turned on?', e, flush=True)
            bad, uri = True, None
            time.sleep(5)
        time.sleep(0.08)                        # about 12 pictures a second: more can freeze Razer


class H(BaseHTTPRequestHandler):
    def host_ok(self):          # only this PC
        return (self.headers.get('Host') or '').rsplit(':', 1)[0].lower() in ('127.0.0.1', 'localhost')

    def reply(self, code, body, kind='application/json'):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.host_ok():
            return self.reply(403, {'error': 'host'})
        path = self.path.split('?')[0]
        if path in ('/', '/preview'):
            with open(os.path.join(HERE, 'preview.html'), encoding='utf-8') as f:
                return self.reply(200, f.read(), 'text/html')
        if path == '/themes':
            return self.reply(200, [[f.__name__, NAMES.get(f.__name__, f.__name__.title())] for f in keys.THEMES])
        if path.startswith('/frame/') and keys.theme_by_name(path[7:]):
            at = re.search(r'\?t=(\d+(\.\d+)?)$', self.path)
            return self.reply(200, keys.theme_by_name(path[7:])(float(at.group(1)) if at else time.time()))
        return self.reply(404, {'error': 'not found'})

    def do_POST(self):          # other websites cannot send this header without a permission we never give
        if not self.host_ok() or self.headers.get('X-Lights') != '1' or not self.path.endswith('/keytheme'):
            return self.reply(403, {'error': 'refused'})
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length', 0)), 1000)))
            name, seconds = body['name'], float(body.get('seconds', 600))
            assert keys.theme_by_name(name) and 0 < seconds <= 600
        except (ValueError, KeyError, TypeError, AssertionError):
            return self.reply(400, {'error': 'bad request'})
        if body.get('keep') is not None:          # keep: true = always this theme, false = back to shuffle
            CONFIG['theme'] = name if body['keep'] is True else ''
            PICK.update(name=None, until=0.0)
            with open(os.path.join(HERE, 'config.json'), 'w', encoding='utf-8') as f:
                json.dump(CONFIG, f, indent=2)
        else:
            PICK.update(name=name, until=time.monotonic() + seconds)
        return self.reply(200, {'ok': True})

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    web = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    extras.start(str(CONFIG.get('city', '')).strip())
    threading.Thread(target=keyboard_loop, daemon=True).start()
    import webbrowser
    threading.Timer(1.5, webbrowser.open, ('http://127.0.0.1:%d/preview' % PORT,)).start()
    print('Keyboard Themes is running. Preview: http://127.0.0.1:%d/preview   (close this window to stop)' % PORT, flush=True)
    web.serve_forever()
