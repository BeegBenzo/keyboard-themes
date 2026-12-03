"""Weather that visits the themes, and little effects from pressed keys."""
import json, math, threading, time, urllib.parse, urllib.request
import keys
from keys import dot, lay, rnd, smooth, grid

# ---- weather: Open-Meteo, free, no account; only the city's rough position is sent
URL = None                      # set by set_place(); no city means no weather


def set_place(city):
    global URL
    found = json.loads(urllib.request.urlopen('https://geocoding-api.open-meteo.com/v1/search?count=1&name=' + urllib.parse.quote(city), timeout=15).read())
    p = found['results'][0]
    URL = ('https://api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f&current=weather_code,wind_speed_10m'
           '&daily=sunrise,sunset&timezone=auto&timeformat=unixtime&wind_speed_unit=mph&forecast_days=1') % (p['latitude'], p['longitude'])
    print('weather for', p['name'], p.get('admin1', ''), p.get('country', ''), flush=True)
WINDY = 22.0                    # mph
WEATHER = {'at': 0.0, 'code': None, 'wind': 0.0, 'sun': []}
# how often each visits: (seconds between visits, seconds it stays)
VISITS = {'storm': (300, 120), 'rain': (300, 120), 'snow': (300, 120), 'wind': (600, 60), 'sunrise': (300, 60), 'sunset': (300, 60)}
NAMES = {'storm': 'Storm', 'rain': 'Rain', 'snow': 'Snow', 'wind': 'Windy', 'sunrise': 'Sunrise', 'sunset': 'Sunset'}


def kind(code, wind, sun, wall):    # which weather scene applies right now, or None for a plain day
    if code is not None:
        if code >= 95:
            return 'storm'
        if code in (71, 73, 75, 77, 85, 86):
            return 'snow'
        if 51 <= code <= 67 or 80 <= code <= 82:
            return 'rain'
    for name, at in zip(('sunrise', 'sunset'), sun):
        if abs(wall - at) < 20 * 60:
            return name
    return 'wind' if wind >= WINDY else None


def visit(k, wall):             # 0..1: how much of the keyboard the weather has right now (3 s fades)
    if k is None:
        return 0.0
    every, stay = VISITS[k]
    into = wall % every
    return smooth(into / 3.0) * smooth((stay - into) / 3.0)


def drops(r, c, t, speed, density, length):
    if rnd(c + 71) > density:
        return 0.0
    y = ((t * speed * (0.8 + 0.4 * rnd(c + 5)) + rnd(c * 3 + 9)) % 1.0) * 10 - 2
    return max(0.0, 1 - abs(r - y) / length)


def scene(k, t):
    def key(r, c):
        if k in ('rain', 'storm'):
            px = (8, 12, 30) if r else (40, 50, 80)
            px = lay(px, (60, 150, 255), drops(r, c, t, 0.5, 0.75, 1.6))
            if k == 'storm':                        # a soft glow that swells and fades over seconds: never a flash
                q = (t % 9.0) / 4.0
                x = 4 + 14 * rnd(int(t // 9.0) + 2)
                px = lay(px, (200, 190, 255), dot(r, c, x, 0.5, 7.0, 3.0) * keys.bump(q) * 0.7)
            return px
        if k == 'snow':
            return lay((10, 18, 40) if r < 5 else (190, 205, 225), (255, 255, 255), drops(r, c, t, 0.18, 0.7, 1.2))
        if k == 'wind':
            px = (10, 36, 40)
            for i, row in enumerate((0, 1, 3, 4, 5)):
                x = (t * (4.0 + i * 0.6) + i * 9) % 40 - 8
                px = lay(px, (200, 245, 240), max(0.0, 1 - abs(c - x) / 4.5) * (1.0 if r == row else 0.0) * 0.85)
            return lay(px, (190, 140, 60), dot(r, c, (t * 3.5) % 34 - 6, 2.2 + 1.2 * math.sin(t * 2), 1.6, 1.0))
        up = k == 'sunrise'
        lift = 0.5 - 0.5 * math.cos(t * 0.15)
        y = 5.5 - 3.5 * (lift if up else 1 - lift)
        px = keys.palette_open([(50, 20, 110), (255, 60, 90), (255, 160, 20)], r / 5)
        px = keys.scale(px, 0.6)
        px = lay(px, (255, 230, 60), dot(r, c, 10.5, y, 4.0, 2.2))
        return px
    return grid(key)


def weather_now(wall):          # (kind, how much) from the latest report; nothing if the report is over an hour old
    if time.time() - WEATHER['at'] > 3600:
        return None, 0.0
    k = kind(WEATHER['code'], WEATHER['wind'], WEATHER['sun'], wall)
    return k, visit(k, wall)


def weather_over(frame, wall):  # lay the visiting weather over whatever the keyboard was going to show
    k, a = weather_now(wall)
    if a <= 0:
        return frame
    sky = scene(k, wall)
    if isinstance(frame, list):
        return keys.blend(frame, sky, a)
    return sky if a >= 0.5 else frame


def weather_thread():
    while True:
        try:
            d = json.loads(urllib.request.urlopen(URL, timeout=15).read())
            WEATHER.update(code=int(d['current']['weather_code']), wind=float(d['current']['wind_speed_10m']),
                           sun=[d['daily']['sunrise'][0], d['daily']['sunset'][0]], at=time.time())
            time.sleep(900)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
            print('weather:', e, flush=True)
            time.sleep(300)


def start(city):
    if city:
        def weather():
            while URL is None:
                try:
                    set_place(city)
                except (OSError, ValueError, KeyError, IndexError) as err:
                    print('weather: could not find that city:', err, flush=True)
                    time.sleep(300)
            weather_thread()
        threading.Thread(target=weather, daemon=True).start()


def selftest():
    assert kind(95, 0, [], 0) == 'storm' and kind(61, 40, [], 0) == 'rain' and kind(73, 0, [], 0) == 'snow'
    assert kind(0, 30, [], 0) == 'wind' and kind(0, 5, [1000, 90000], 1100) == 'sunrise' and kind(0, 5, [], 0) is None
    assert visit(None, 0) == 0 and visit('rain', 60) == 1 and visit('rain', 200) == 0
    for k in VISITS:
        prev = scene(k, 0.0)
        for n in range(1, 400):
            cur = scene(k, n / 12)
            assert max(abs(a - b) for ra, rb in zip(prev, cur) for pa, pb in zip(ra, rb) for a, b in zip(pa, pb)) <= 140, (k, n)
            prev = cur
    print('extras selftest ok')


if __name__ == '__main__':
    selftest()
