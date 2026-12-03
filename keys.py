"""Per-key keyboard animations for a full-size Razer keyboard (6 rows x 22 columns). Everything is slow and smooth: no hard flashes.
Each theme is a function of time that returns 6 rows of 22 (r, g, b)."""
import math, time

ROWS, COLS = 6, 22
RED, BLUE, GREEN = (255, 0, 0), (0, 0, 255), (0, 255, 0)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def scale(c, k):
    return tuple(v * k for v in c)


def palette(stops, x):  # a colour from the stops, looping round: x = 0 and x = 1 are the same colour
    x = (x % 1.0) * len(stops)
    i = int(x)
    k = (1 - math.cos(math.pi * (x - i))) / 2
    return mix(stops[i % len(stops)], stops[(i + 1) % len(stops)], k)


def grid(fn):
    return [[tuple(max(0, min(255, round(v))) for v in fn(r, c)) for c in range(COLS)] for r in range(ROWS)]


def ripple(colour, t):  # one colour, with slow brightness rings spreading from the middle (2.5 s per ring)
    def key(r, c):
        d = math.hypot((c - (COLS - 1) / 2) / 2.2, r - (ROWS - 1) / 2)
        return scale(colour, 0.6 + 0.4 * (0.5 + 0.5 * math.sin(2 * math.pi * (d / 3 - t / 2.5))))
    return grid(key)


def green_wave(t):      # the 4:20 show: green waves rolling across the keys, 1.4 s per wave
    return grid(lambda r, c: scale(GREEN, 0.3 + 0.7 * (0.5 + 0.5 * math.sin(2 * math.pi * (c / COLS * 0.7 - t / 1.4)))))


def bump(x):            # a smooth 0 -> 1 -> 0 over x = 0..1, nothing outside
    return math.sin(math.pi * x) ** 2 if 0 <= x <= 1 else 0.0


def rnd(n):             # the same "random" number every time for the same n, 0..1
    for _ in range(2):
        n = (n * 1103515245 + 12345) & 0x7FFFFFFF
    return n / 0x7FFFFFFF


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def blend(g1, g2, k):
    return [[tuple(round(a + (b - a) * k) for a, b in zip(p, q)) for p, q in zip(r1, r2)] for r1, r2 in zip(g1, g2)]


# ---- moving things that run across the keys; each returns a function (r, c, t) -> (how much, colour)
PERIM = ([(0, c) for c in range(COLS)] + [(r, COLS - 1) for r in range(1, ROWS)]
         + [(ROWS - 1, c) for c in range(COLS - 2, -1, -1)] + [(r, 0) for r in range(ROWS - 2, 0, -1)])       # the outer ring of keys, clockwise
RING = {rc: i for i, rc in enumerate(PERIM)}


def starfield(colour, n=12):     # little stars drifting along the rows at different speeds
    stars = [(int(rnd(k * 3 + 1) * ROWS) % ROWS, 0.8 + 2.2 * rnd(k * 3 + 2), rnd(k * 3 + 3) * (COLS + 4)) for k in range(n)]

    def fn(r, c, t):
        w = 0.0
        for row, speed, x0 in stars:
            if row == r:
                w = max(w, 0.9 * max(0.0, 1 - abs(c - ((t * speed + x0) % (COLS + 4) - 2)) / 1.5))
        return w, colour
    return fn


def pacman(r, c, t):             # Pac-Man runs along a row eating dots with three ghosts behind him, then picks another row
    lap = 36.0 / 3.5
    row = 2 + int(t // lap) % 3
    if r != row:
        return []
    into = t % lap
    x = into * 3.5 - 5
    layers = [(0.4 * smooth((c - x - 0.2) / 1.2) * smooth(into / 1.5), (255, 200, 140))]       # dots, which vanish as he eats them
    for gx, col in ((x - 7.8, (0, 230, 255)), (x - 5.2, (255, 120, 200)), (x - 2.6, (255, 0, 0)), (x, (255, 220, 0))):
        layers.append((max(0.0, 1 - abs(c - gx) / 1.3), col))
    return layers


AUDIO = {'bands': None, 'at': 0.0}     # filled by the lights program with the game sound's strength per column, 0..1, while the equalizer is showing


def equalizer(colours):          # equalizer bars rising from the bottom row: the real sound when there is some, otherwise a gentle dance
    def fn(r, c, t):
        bands = AUDIO['bands']
        if bands and time.monotonic() - AUDIO['at'] < 0.5:
            return 0.95 * smooth((bands[c % len(bands)] * ROWS - (ROWS - 1 - r)) / 2.0 + 0.3), palette_open(colours, (ROWS - 1 - r) / (ROWS - 1))
        h = (0.15 + 0.8 * (0.5 + 0.5 * math.sin(2 * math.pi * (t * (0.12 + 0.16 * rnd(c + 7)) + rnd(c + 30))))
             * (0.55 + 0.45 * math.sin(2 * math.pi * (t * 0.11 + rnd(c + 60))))) * ROWS
        return 0.95 * smooth((h - (ROWS - 1 - r)) / 2.6 + 0.3), palette_open(colours, (ROWS - 1 - r) / (ROWS - 1))
    return fn


def fx(px, r, c, t, effects):    # lay the moving things over a key's base colour
    for fn in effects:
        res = fn(r, c, t)
        for w, col in (res if isinstance(res, list) else [res]):
            if w > 0:
                px = mix(px, col, min(1.0, w))
    return px


def vscan(colour, period=7.0):    # a bar sweeping down the keyboard, row by row, with a trail (Pip-Boy screen)
    def fn(r, c, t):
        w = 0.0
        for i in range(5):
            y = (((t - i * 0.15) / period) % 1.0) * (ROWS + 4) - 2
            w = max(w, (1 - i / 5) * max(0.0, 1 - abs(r - y) / 1.3))
        return w, colour
    return fn


def drips(colour, density=0.4):  # slow drips running down some columns, a bright head and a fading tail
    def fn(r, c, t):
        if rnd(c + 200) > density:
            return 0.0, colour
        y = ((t / (6.0 + 3 * rnd(c + 9)) + rnd(c + 400)) % 1.0) * (ROWS + 5) - 2
        d = y - r
        return ((1 - d / 3.2) ** 1.5 if 0 <= d <= 3.2 else smooth(1 + d / 1.6) if -1.6 < d < 0 else 0.0), colour
    return fn


def embers(colour):              # sparks drifting slowly upward in some columns
    def fn(r, c, t):
        if rnd(c + 50) > 0.55:
            return 0.0, colour
        y = (ROWS + 3) * (1 - ((t / (4.0 + 3 * rnd(c + 3)) + rnd(c * 9)) % 1.0)) - 1.5
        return 0.85 * max(0.0, 1 - abs(r - y) / 1.3), colour
    return fn


def slash(colour, period=20.0):  # three diagonal claw marks sweeping across now and then
    def fn(r, c, t):
        ph = t % period
        if ph > 6.0:
            return 0.0, colour
        pos = ph / 6.0 * (COLS + 2 * ROWS + 24) - 12
        u = c + r * 2.0
        return max(max(0.0, 1 - abs(u - (pos - off)) / 3.0) for off in (0.0, 5.0, 10.0)), colour
    return fn


FIRE_RED = [(30, 0, 0), (200, 20, 0), (255, 140, 0)]


# ---- one little scene per theme: a dark backdrop with its own characters moving on it
def ease(ph, start, end, fade=0.6):      # 0 -> 1 -> 0: how visible something is that lives from start to end
    return smooth((ph - start) / fade) * smooth((end - ph) / fade)


def dot(r, c, x, y, rx=1.6, ry=1.0):     # a soft round blob at column x, row y
    return max(0.0, min(1.0, (1.4 - math.hypot((c - x) / rx, (r - y) / ry)) * 0.8))


def lay(px, colour, w):
    return mix(px, colour, min(1.0, w)) if w > 0 else px


SPEED = 1.35            # how fast the scenes play


def scene(fn):                           # fn(t) returns key(r, c)
    def theme(t):
        return grid(fn(t * SPEED))
    theme.__name__ = fn.__name__
    return theme


@scene
def pokemon(t):         # a Poke Ball rolls in, wobbles three times, then the catch stars
    ph = t % 14.0
    x = -3 + 13.5 * smooth(ph / 4.0) + (0.9 * math.sin((ph - 4.5) * 4.0) * ease(ph, 4.5, 8.5, 0.5))
    ball = ease(ph, 0.0, 12.5, 0.8)
    catch = ph - 9.0

    def key(r, c):
        px = (8, 40, 10) if r >= 4 else (6, 14, 40)
        w = dot(r, c, x, 2.5, 3.6, 2.6) * ball
        px = lay(px, (240, 20, 20) if r <= 2 else (235, 235, 235), w)
        px = lay(px, (20, 20, 20), dot(r, c, x, 2.5, 1.7, 1.3) * ball)
        px = lay(px, (255, 255, 255), dot(r, c, x, 2.5, 0.9, 0.7) * ball)
        if 0 <= catch <= 3.0:
            for dx, dy in ((-1, -0.5), (0, -1), (1, -0.5)):
                px = lay(px, (255, 230, 40), dot(r, c, 10.5 + dx * (2 + catch * 2.2), 2.5 + dy * catch * 0.9, 1.5, 1.0) * ease(catch, 0, 3.0, 0.5))
        return px
    return key


@scene
def runescape(t):       # XP drops float up; every 12 s the level-up fireworks go off
    ph = t % 12.0 - 7.0

    def key(r, c):
        px = (32, 20, 6) if r >= 4 else (12, 8, 4)
        for k, col in enumerate(((255, 200, 30), (40, 220, 90), (255, 60, 40), (60, 150, 255))):
            q = (t / 3.6 + k * 0.27) % 1.0
            px = lay(px, col, dot(r, c, 3 + 5 * k + 2 * rnd(int(t / 3.6 + k * 0.27) + k), 6.5 - 8 * q, 1.4, 1.3))
        for start, cx, col in ((0.0, 5.0, (255, 215, 0)), (0.9, 15.5, (0, 220, 255)), (1.8, 10.5, (255, 80, 200))):
            a = ph - start
            if 0 <= a <= 3.0:
                d = math.hypot((c - cx) / 2.0, r - 2.0)
                px = lay(px, col, max(0.0, 1 - abs(d - a * 1.7) / 1.1) * ease(a, 0, 3.0, 0.7))
        return px
    return key


def kamehameha(t):      # charging a blue ball at the left, then the Kamehameha fires across
    ph = t % 12.0
    charge = smooth(ph / 4.0)
    reach = -2 + 28 * smooth((ph - 4.5) / 4.0)
    beam = ease(ph, 4.3, 10.5, 0.9)

    def key(r, c):
        flame = 0.5 + 0.5 * math.sin(c * 1.4 + r * 1.9 + t * 2.5)
        px = scale((255, 120, 0), (0.05 + 0.25 * flame * (r / 5)) * (0.4 + 0.6 * charge))
        orb = ease(ph, 0.2, 10.5, 1.0)
        px = lay(px, (40, 130, 255), dot(r, c, 3, 2.5, 1.0 + 2.2 * charge, 0.8 + 1.4 * charge) * orb)
        px = lay(px, (220, 250, 255), dot(r, c, 3, 2.5, 0.6 + 1.1 * charge, 0.5 + 0.7 * charge) * orb)
        edge = smooth((reach - c) / 5.0) * smooth((c - 2) / 2.0)
        thick = abs(r - 2.5) - 0.25 * math.sin(c * 0.9 - t * 2.5)
        px = lay(px, (40, 120, 255), edge * beam * smooth((2.2 - thick) / 1.4))
        px = lay(px, (220, 250, 255), edge * beam * smooth((1.0 - thick) / 0.9))
        return px
    return key


def beam_struggle(t):    # t = 0..12: blue against purple, the clash point wrestles, then one side (random) blasts through
    ph = t % 12.0
    winner = 1 if rnd(int(t // 12.0) + int(t // 977) + 7) > 0.5 else -1          # +1 blue wins, -1 purple wins
    grow = smooth((ph - 0.3) / 2.5)
    push = smooth((ph - 7.0) / 3.0)
    clash = 10.5 + 3.5 * math.sin(ph * 1.5) * (1 - push) + winner * 15.0 * push
    show = ease(ph, 0.0, 12.0, 1.0)

    def key(r, c):
        px = scale((60, 30, 90), 0.2 + 0.1 * math.sin(c * 1.4 + r * 1.9 + t * 2.0))
        thick = abs(r - 2.5) - 0.25 * math.sin(c * 0.9 - t * 2.5)
        body, core = smooth((2.2 - thick) / 1.4) * show, smooth((1.0 - thick) / 0.9) * show
        left = smooth((clash - c) / 3.0 + 0.5) * smooth((grow * 14 - c) / 4.0 + 0.5)
        right = smooth((c - clash) / 3.0 + 0.5) * smooth((grow * 14 - (21 - c)) / 4.0 + 0.5)
        px = lay(lay(px, (40, 120, 255), body * left), (220, 250, 255), core * left)
        px = lay(lay(px, (170, 0, 220), body * right), (255, 190, 255), core * right)
        return lay(px, (255, 255, 220), dot(r, c, clash, 2.5, 3.0, 2.4) * smooth((ph - 2.2) / 0.8) * show)
    return key


@scene
def dragonball(t):      # usually the Kamehameha; every other round is a beam struggle
    cycle, ph = divmod(t % 24.0, 12.0)
    return beam_struggle(t - 12.0) if int(cycle) == 1 else kamehameha(ph)


@scene
def arcade(t):          # Pac-Man and the ghosts running a maze
    def key(r, c):
        px = (20, 30, 190) if r in (0, 5) or (r in (1, 4) and c % 6 == 0) else (0, 0, 10)
        return fx(px, r, c, t, [pacman])
    return key


@scene
def mario(t):           # Mario runs and hops; he bumps the ? block and a coin pops out; a green pipe waits
    ph = t % 9.0
    x = -2 + 25 * ph / 9.0
    jump = math.sin(math.pi * max(0.0, min(1.0, (x - 7.0) / 7.0)))
    y = 4.2 - 2.0 * jump
    coin = ph - 3.8

    def key(r, c):
        px = (110, 55, 10) if r == 5 else (10, 30, 80)
        if 18 <= c <= 19 and r >= 3:
            px = (20, 190, 40)
        bumped = bump(coin / 0.9)
        px = lay(px, (255, 190, 0), dot(r, c, 10.5, 1.0 - 0.4 * bumped, 1.7, 0.8))
        if 0 <= coin <= 2.4:
            px = lay(px, (255, 245, 80), dot(r, c, 10.5, 0.8 - coin * 0.5, 1.1, 0.9) * ease(coin, 0, 2.4, 0.5))
        px = lay(px, (255, 20, 10), dot(r, c, x, y - 0.5, 1.8, 1.0))
        px = lay(px, (30, 60, 255), dot(r, c, x, y + 0.4, 1.5, 0.8))
        return px
    return key


@scene
def zelda(t):           # three Triforce pieces fly together and shine; Navi flutters around
    ph = t % 14.0
    apart = 1.0 - ease(ph, 0.5, 12.5, 3.5)
    shine = ease(ph, 5.0, 8.5, 1.2)
    nx, ny = 10.5 + 9.5 * math.sin(t * 0.55), 2.2 + 1.8 * math.sin(t * 1.4)

    def key(r, c):
        px = (4, 36, 14)

        def tri(cx, top):
            d = r - top
            return smooth((1.4 + max(0.0, min(1.0, d)) * 1.5 - abs(c - cx)) / 1.8) * smooth(d + 1) * smooth(2 - d)
        w = max(tri(10.5, 1 - apart * 3.5), tri(7.5 - apart * 11, 3), tri(13.5 + apart * 11, 3))
        px = lay(px, (255, 195, 0), w)
        px = lay(px, (255, 255, 190), w * shine * 0.7)
        px = lay(px, (90, 210, 255), dot(r, c, nx, ny, 1.4, 1.0))
        return px
    return key


@scene
def sonic(t):           # Sonic spin-dashes across and scoops up the gold rings
    ph = t % 10.0
    x = -5 + 42 * ph / 10.0

    def key(r, c):
        px = (20, 120, 20) if r == 5 and (c + r) % 4 < 2 else (60, 35, 0) if r == 5 else (0, 6, 40)
        for ring in (4, 8, 12, 16, 20):
            got = smooth((x - ring) / 2.0) * (1 - smooth((ph - 7.9) / 1.0))
            px = lay(px, (255, 200, 0), dot(r, c, ring, 3, 0.9, 0.9) * (1 - got))
        for i in range(1, 6):
            px = lay(px, (0, 170, 255), dot(r, c, x - i * 1.6, 3, 2.2, 0.9) * (1 - i / 6))
        px = lay(px, (20, 50, 255), dot(r, c, x, 3, 2.2, 1.6))
        px = lay(px, (210, 230, 255), dot(r, c, x + math.cos(t * 4) * 0.7, 3 + math.sin(t * 4) * 0.5, 1.0, 0.7) * 0.3)
        return px
    return key


@scene
def neon(t):            # synthwave: a striped sun over a road grid rushing toward you
    def key(r, c):
        if r <= 2:
            sun = dot(r, c, 10.5, 2.4, 5.0, 2.7)
            px = lay((14, 0, 40), mix((255, 220, 0), (255, 20, 120), r / 2), sun)
            return scale(px, 0.85 + 0.15 * math.sin(r * 3.1 + t * 2.0))
        line = max(0.0, math.sin(2 * math.pi * ((r - 2) ** 0.7 - t * 0.7))) ** 2
        spread = (c - 10.5) / (r - 1.6)
        side = max(0.0, math.cos(spread * 1.6)) ** 8
        return lay(lay((10, 0, 25), (255, 0, 190), line * 0.8), (0, 230, 255), side * 0.9)
    return key


@scene
def equaliser(t):       # the game or music as bars
    bars = equalizer([(0, 200, 255), (120, 60, 255), (255, 0, 170)])
    return lambda r, c: fx((4, 4, 14), r, c, t, [bars])


@scene
def l4d(t):             # a flashlight sweeps the dark and finds red infected eyes; green boomer bile drips
    beam = 10.5 + 10 * math.sin(t * 0.6)
    bile = drips((90, 220, 0), 0.2)

    def key(r, c):
        light = dot(r, c, beam, 3.0, 4.5, 3.2)
        px = lay((3, 8, 3), (190, 190, 130), light * 0.75)
        for k in range(4):
            q = (t + k * 2.3) % 9.0
            seed = int((t + k * 2.3) / 9.0) * 5 + k
            ex, ey = 2 + 17 * rnd(seed), 1 + int(rnd(seed + 40) * 4)
            w = ease(q, 0.0, 5.0, 0.9)
            px = lay(px, (255, 0, 0), max(dot(r, c, ex, ey, 0.9, 0.8), dot(r, c, ex + 2, ey, 0.9, 0.8)) * w)
        return fx(px, r, c, t, [bile])
    return key


@scene
def deadrising(t):      # zombies shamble in; a yellow chainsaw swing wipes through them
    ph = t % 12.0
    blade = -6 + 34 * smooth((ph - 6.0) / 4.5)
    back = smooth((ph - 10.8) / 1.2)

    def key(r, c):
        px = (24, 4, 10)
        gone = smooth((blade - c) / 4.0) * (1 - back)
        for k in range(7):
            zx = (rnd(k + 3) * 26 - t * (0.5 + 0.4 * rnd(k + 9))) % 30 - 4
            zy = 1.5 + (k % 4)
            px = lay(px, (60, 190, 50), dot(r, c, zx, zy, 1.2, 1.4) * (1 - gone))
            px = lay(px, (200, 0, 0), dot(r, c, zx, zy, 1.2, 1.4) * gone * ease(ph, 6.2, 10.8, 1.2))
        if 6.0 <= ph <= 10.8:
            px = lay(px, (255, 235, 0), max(0.0, 1 - abs(c + (r - 2.5) * 1.2 - blade) / 3.5) * ease(ph, 6.0, 10.8, 0.8))
        return px
    return key


@scene
def persian(t):         # Persian's face: slow-blinking eyes, the red forehead jewel, then a claw swipe
    ph = t % 13.0
    lid = 1.0 - bump((t % 5.0 - 3.6) / 1.0)
    face = ease(ph, 0.0, 10.0, 1.2)
    claws = slash((255, 255, 255), 13.0)

    def key(r, c):
        px = (40, 26, 8)
        head = max(dot(r, c, 10.5, 3.2, 7.5, 2.8), dot(r, c, 5.0, 0.6, 2.0, 1.4), dot(r, c, 16.0, 0.6, 2.0, 1.4))
        px = lay(px, (250, 215, 140), head * face)
        for ex in (7.5, 13.5):
            px = lay(px, (200, 20, 10), dot(r, c, ex, 3, 1.8, 0.4 + 0.7 * lid) * face)
            px = lay(px, (15, 0, 0), dot(r, c, ex, 3, 0.7, 0.2 + 0.6 * lid) * face)
        px = lay(px, (255, 0, 50), dot(r, c, 10.5, 1.2, 1.3, 1.0) * face * (0.8 + 0.2 * math.sin(t * 2.5)))
        return fx(px, r, c, t - 10.0, [claws])
    return key


@scene
def minecraft(t):       # a creeper walks up over the grass, swells, and bursts; the land stays
    ph = t % 14.0
    x = -4 + 14.5 * smooth(ph / 6.0)
    swell = smooth((ph - 6.5) / 2.5)
    alive = 1.0 - smooth((ph - 9.2) / 1.2)
    boom = ph - 9.2

    def key(r, c):
        px = [(30, 70, 150), (30, 70, 150), (40, 90, 170), (45, 140, 30), (100, 65, 30), (75, 75, 80)][r]
        px = scale(px, 0.55)
        a = max(0.0, min(1.0, alive))
        body = smooth((2.4 + 0.8 * swell - abs(c - x)) / 1.0) * (1.0 if r <= 3 else 0.0)
        px = lay(px, mix((40, 220, 40), (215, 255, 215), swell * (0.5 + 0.5 * math.sin(t * 2.5))), body * a)
        face = max(dot(r, c, x - 1.2, 1, 0.8, 0.6), dot(r, c, x + 1.2, 1, 0.8, 0.6), dot(r, c, x, 2.5, 0.8, 1.0))
        px = lay(px, (0, 10, 0), face * a)
        if 0 <= boom <= 3.0:
            d = math.hypot((c - 10.5) / 2.0, r - 2.0)
            px = lay(px, (255, 150, 20), smooth((boom * 3.5 - d) / 4.0) * ease(boom, 0.0, 3.0, 1.2))
        return px
    return key


@scene
def fallout(t):         # Pip-Boy: a heartbeat line scrolling and a loading bar, with the CRT sweep
    sweep = vscan((40, 150, 40))
    load = (t % 9.0) / 9.0 * 22

    def beat(x):
        p = x % 9.0
        return 2.0 - 1.8 * bump((p - 1.5) / 3.0) + 1.2 * bump((p - 4.0) / 3.0)

    def key(r, c):
        px = fx((0, 18, 3), r, c, t, [sweep])
        if r < 5:
            px = lay(px, (90, 255, 90), max(0.0, 1 - abs(r - beat(c + t * 1.8)) / 1.8))
        else:
            px = lay(px, (180, 255, 60), smooth((load - c) / 1.5) * (1 - smooth((t % 9.0 - 8.3) / 0.7)))
        return px
    return key


@scene
def halo(t):            # the shield bar takes hits, drains red, then recharges; plasma bolts fly
    ph = t % 12.0
    level = 1.0 - 0.3 * smooth((ph - 0.5) / 1.2) - 0.35 * smooth((ph - 2.2) / 1.2) - 0.35 * smooth((ph - 3.9) / 1.2) + smooth((ph - 7.0) / 4.0)
    low = ease(ph, 4.5, 7.8, 0.9)

    def key(r, c):
        px = (0, 8, 26)
        if r <= 1:
            px = lay((20, 20, 40), (0, 200, 255), smooth((level * 24 - c) / 4.0))
            return lay(px, (255, 20, 0), low * (0.5 + 0.4 * math.sin(t * 2.5)))
        for k, row in enumerate((2, 3, 4, 5)):
            x = 30 - ((t * (3.5 + 0.7 * k) + k * 11) % 36)
            if r == row:
                px = lay(px, (60, 255, 120) if k % 2 else (200, 80, 255), max(0.0, 1 - abs(c - x) / 3.5))
        return px
    return key


@scene
def doom(t):            # hellfire from below and a demon opening its eyes above it
    eyes = ease(t % 10.0, 2.0, 8.0, 1.2)
    sparks = embers((255, 200, 60))

    def key(r, c):
        h = 0.4 + 0.2 * math.sin(c * 0.55 + t * 2.0) + 0.13 * math.sin(c * 0.95 - t * 2.7)
        px = palette_open(FIRE_RED, smooth((h * ROWS - (ROWS - 1 - r)) / 2.4 + 0.35))
        for ex in (7.0, 14.0):
            px = lay(px, (120, 255, 0), dot(r, c, ex, 1.2, 2.0, 0.8) * eyes)
        return fx(px, r, c, t, [sparks])
    return key


@scene
def eldenring(t):       # the golden Erdtree grows, shines, and drops glowing leaves
    ph = t % 18.0
    grow = smooth(ph / 6.0) * (1 - smooth((ph - 13.0) / 5.0))
    leaves = drips((255, 235, 130), 0.3)

    def key(r, c):
        px = (4, 6, 20)
        trunk = smooth((1.7 - abs(c - 10.5)) / 1.0) * smooth((grow * 8 - (5 - r)) / 1.2)
        crown = dot(r, c, 10.5, 1.2, 8.5 * smooth((grow - 0.35) / 0.65) + 0.1, 1.9)
        px = lay(px, (255, 170, 0), crown * smooth((grow - 0.35) / 0.3) * (0.75 + 0.25 * math.sin(c * 1.1 + t * 2.0)))
        px = lay(px, (255, 215, 60), trunk)
        return lay(px, (255, 235, 130), leaves(r, c, t)[0] * grow)
    return key


@scene
def vicecity(t):        # sunset going down behind palm trees while a car cruises the strip
    sink = 1.6 + 1.6 * (0.5 - 0.5 * math.cos(t * 0.25))
    car = (t * 4.5) % 34 - 6

    def key(r, c):
        if r == 5:
            px = (22, 10, 30)
            px = lay(px, (255, 250, 200), max(0.0, 1 - abs(c - car - 2.2) / 2.0))
            return lay(px, (255, 0, 40), max(0.0, 1 - abs(c - car + 1.8) / 1.8))
        px = palette_open([(60, 0, 130), (255, 20, 130), (255, 110, 30)], r / 4)
        px = scale(px, 0.6)
        px = lay(px, (255, 225, 40), dot(r, c, 10.5, sink, 3.4, 1.9))
        for tx in (3, 18):
            sway = 0.4 * math.sin(t * 1.3 + tx)
            leaf = max(dot(r, c, tx + sway, 0.6, 2.8, 0.9), smooth((0.9 - abs(c - tx - sway * (4 - r) / 4)) / 0.6) if r >= 1 else 0.0)
            px = lay(px, (0, 30, 20), leaf)
        return px
    return key


@scene
def amongus(t):         # crewmates stroll by; the red impostor sneaks up and one gets ejected into space
    ph = t % 13.0
    stars = starfield((200, 200, 255), 8)
    hit = smooth((ph - 6.0) / 0.5)
    fly = max(0.0, ph - 6.2)
    sus = -4 + 11.5 * smooth(ph / 6.0) + max(0.0, ph - 7.5) * 4.0

    def key(r, c):
        px = fx((2, 2, 12), r, c, t, [stars])

        def mate(px, x, y, col, w):
            px = lay(px, col, dot(r, c, x, y, 1.7, 1.9) * w)
            return lay(px, (170, 230, 255), dot(r, c, x + 0.9, y - 0.5, 1.0, 0.7) * w)
        gone = ease(ph, 0.0, 10.5, 0.7)
        px = mate(px, 11 + fly * 2.8, 3.2 - fly * 0.9 + 0.2 * math.sin(t * 5) * (1 - hit), (0, 220, 220), gone)
        px = mate(px, 17, 3.2, (255, 230, 20), ease(ph, 0.3, 12.7, 0.7))
        return mate(px, sus, 3.2, (230, 15, 15), ease(ph, 0.0, 11.5, 0.6))
    return key


@scene
def digimon(t):         # a digi-egg wobbles, bursts with data, and an orange partner bounces out
    ph = t % 14.0
    egg = ease(ph, 0.0, 6.0, 0.8)
    wob = 0.9 * math.sin(ph * 4.0) * ease(ph, 2.0, 5.5, 0.8)
    ring = ph - 5.2
    pal = ease(ph, 6.4, 13.6, 0.9)
    hop = abs(math.sin(math.pi * ph / 1.5))

    def key(r, c):
        px = (0, 14, 40) if (c + int(r)) % 3 else (0, 30, 60)
        px = lay(px, (245, 245, 230), dot(r, c, 10.5 + wob, 3.0, 2.8, 2.4) * egg)
        px = lay(px, (40, 200, 80), max(dot(r, c, 9.3 + wob, 2.3, 0.9, 0.8), dot(r, c, 11.8 + wob, 3.7, 0.9, 0.8)) * egg)
        if 0 <= ring <= 2.6:
            d = math.hypot((c - 10.5) / 2.0, r - 2.5)
            px = lay(px, (150, 255, 255), max(0.0, 1 - abs(d - ring * 1.8) / 2.4) * ease(ring, 0.0, 2.6, 0.9))
        y = 3.6 - 1.6 * hop
        px = lay(px, (255, 120, 0), dot(r, c, 10.5, y, 3.0, 1.7) * pal)
        px = lay(px, (0, 220, 60), max(dot(r, c, 9.2, y - 0.3, 0.8, 0.7), dot(r, c, 11.8, y - 0.3, 0.8, 0.7)) * pal)
        return px
    return key


def line(r, c, x0, y0, x1, y1, thick=1.0):     # a soft line segment; columns count half as much as rows so shapes look square
    ax, ay, bx, by, px, py = x0 / 2, y0, x1 / 2, y1, c / 2, r
    dx, dy = bx - ax, by - ay
    k = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return max(0.0, min(1.0, (thick - math.hypot(px - ax - dx * k, py - ay - dy * k)) * 1.3 + 0.2))


@scene
def residentevil(t):    # the Umbrella logo slowly turns, then the lab goes on alert
    alert = ease(t % 16.0, 10.0, 15.0, 1.5)

    def key(r, c):
        dx, dy = (c - 10.5) / 2.2, r - 2.5
        px = lay((6, 6, 8), (110, 0, 0), alert * (0.55 + 0.35 * math.sin(t * 2.5 - abs(c - 10.5) * 0.5)))
        a = math.atan2(dy, dx) + t * 0.45
        wedge = max(0.0, min(1.0, 0.5 + math.sin(4 * a) * 1.8))
        return lay(px, mix((235, 235, 235), (230, 0, 0), wedge), smooth((3.3 - math.hypot(dx, dy)) / 1.0))
    return key


JOKERF = ['.ggggg.', 'gwwwwwg', 'wkwwwkw', 'rwwwwwr', '.rrrrr.', '.pyppp.']
HARLEYF = ['rr...kk', 'yyyyyyy', 'ywkwkwy', 'ywwwwwy', '.wrrrw.', '.rrkkk.']
JH_PAL = {'g': (0, 220, 40), 'w': (235, 235, 245), 'k': (10, 10, 10), 'r': (255, 0, 30), 'p': (140, 0, 210), 'y': (255, 215, 60)}


@scene
def joker(t):           # the Joker and Harley Quinn, side by side, bobbing as they laugh
    return pair(JOKERF, HARLEYF, JH_PAL, (46, 0, 70), (0, 90, 30), t, 0.7)


@scene
def starwars(t):        # a blue then a red lightsaber ignite from their handles, then the jump to hyperspace
    ph = t % 16.0
    blue = smooth((ph - 0.5) / 3.0)
    red = smooth((ph - 2.5) / 3.0)
    sabers = ease(ph, 0.0, 9.5, 1.0)
    hyper = ease(ph, 9.0, 16.0, 1.2)

    def key(r, c):
        px = (0, 0, 8)
        for row, far, grow, col, core in ((1.5, c, blue, (0, 80, 255), (190, 220, 255)), (3.8, 21 - c, red, (255, 0, 0), (255, 190, 170))):
            if far <= 3:                                                  # the silver handle
                px = lay(px, (120, 120, 130), max(0.0, min(1.0, 1.5 - abs(r - row))) * sabers)
            else:
                lit = smooth((3 + grow * 21 - far) / 4.0) * sabers
                px = lay(px, col, max(0.0, min(1.0, 1.6 - abs(r - row))) * lit)
                px = lay(px, core, max(0.0, 1.0 - abs(r - row) * 1.4) * lit)
        if hyper > 0:                                                     # stars stretching out from the middle
            d = abs(c - 10.5)
            q = (d / 9.0 - t * 0.6 - rnd(r * 5 + (c > 10)) ) % 1.0
            px = lay(px, (200, 220, 255), max(0.0, 1 - abs(q - 0.5) * 3.0) * smooth(d / 4.0) * hyper)
        return px
    return key


GTA4_COLOURS = [(30, 90, 190), (0, 170, 150), (90, 190, 40), (255, 190, 0), (255, 90, 0), (110, 120, 150)]


@scene
def gta4(t):            # Liberty City's colours rolling across the whole keyboard
    def key(r, c):
        return roll(GTA4_COLOURS, (c * 0.16 + r * 0.28 - t * 0.9) % len(GTA4_COLOURS))
    return key


def liberty(t):         # Liberty City at night: lit windows, a yellow cab, a police helicopter light
    cab = (t * 3.5) % 32 - 5
    spot = 10.5 + 9 * math.sin(t * 0.5)
    heights = (3, 2, 4, 1, 3, 2, 4, 3, 1, 4, 2)

    def key(r, c):
        px = (8, 14, 34)
        px = lay(px, (120, 140, 170), dot(r, c, spot, 0.6 + r * 0.1, 1.2 + r * 0.7, 3.0) * 0.5 if r < 4 else 0.0)
        if r < 5 and r >= 5 - heights[c // 2]:
            lit = rnd(r * 31 + c)
            glow = 0.5 + 0.5 * math.sin(t * 0.7 + lit * 20)
            px = mix((30, 32, 38), (255, 190, 80), glow if lit > 0.6 else 0.0)
        if r == 5:
            px = (24, 24, 28)
        px = lay(px, (255, 210, 0), dot(r, c, cab, 5.0, 2.4, 0.9))
        return lay(px, (255, 255, 255), dot(r, c, spot, 0.0, 1.3, 0.8))
    return key


@scene
def sanandreas(t):      # a green lowrider hopping on hydraulics under a Los Santos sunset
    hop = max(0.0, math.sin(t * 2.4)) * ease(t % 10.0, 2.0, 8.0, 1.0)
    tilt = math.sin(t * 1.2)
    x = 10.5 + 5.0 * math.sin(t * 0.35)

    def key(r, c):
        px = scale(palette_open([(90, 20, 110), (255, 70, 20), (255, 170, 0)], r / 4), 0.5)
        if r == 5:
            px = (30, 22, 18)
        px = lay(px, (255, 215, 60), dot(r, c, 3, 1.0, 2.0, 1.3))
        y = 3.6 - hop * 1.1 - (c - x) * 0.07 * tilt * hop
        px = lay(px, (0, 220, 40), smooth((4.5 - abs(c - x)) / 1.2) * max(0.0, 1 - abs(r - y) / 1.1))
        px = lay(px, (0, 130, 30), dot(r, c, x, y - 1.0, 2.4, 0.8))
        for wx in (x - 3, x + 3):
            px = lay(px, (230, 230, 230), dot(r, c, wx, 4.7, 0.9, 0.7))
        return px
    return key


@scene
def gta5(t):            # switching between Michael (blue), Franklin (green) and Trevor (orange)
    ph = (t % 12.0) / 4.0

    def key(r, c):
        panel = 0 if c < 7 else 1 if c < 15 else 2
        col = [(40, 130, 255), (40, 220, 60), (255, 130, 0)][panel]
        mid = (3.0, 10.5, 18.0)[panel]
        on = max(ease(ph, panel, panel + 1.0, 0.35), ease(ph - 3.0, panel, panel + 1.0, 0.35))
        px = scale(col, 0.12 + 0.3 * on)
        person = max(dot(r, c, mid, 1.6, 1.5, 1.2), dot(r, c, mid, 4.8, 3.2, 1.9))
        px = lay(px, mix(scale(col, 0.45), (255, 255, 255), 0.5 * on), person)
        if c in (6, 7, 14, 15):
            px = scale(px, 0.35)
        return px
    return key


@scene
def donkeykong(t):      # Donkey Kong Country (SNES): DK runs the jungle, rolls a barrel and grabs bananas
    ph = t % 12.0
    x = -4 + 30 * ph / 12.0
    hop = 0.5 * abs(math.sin(t * 3.0))
    barrel = x + 3.5 + 14 * smooth((ph - 4.0) / 4.0)

    def key(r, c):
        px = (0, 40, 24) if r < 5 else (110, 60, 15)
        for tx in (2, 9, 16):
            px = lay(px, (70, 40, 10), max(0.0, 1 - abs(c - tx - 1) * 0.9) * (1.0 if r < 5 else 0.0))
            px = lay(px, (20, 150, 30), dot(r, c, tx + 1 + 0.4 * math.sin(t + tx), 0.2, 3.0, 1.0))
        for bx in (6, 12, 18):
            px = lay(px, (255, 225, 0), dot(r, c, bx, 1.8, 1.0, 0.8) * (1 - smooth((x - bx) / 2.0) * (1 - smooth((ph - 10.6) / 1.4))))
        px = lay(px, (170, 85, 10), dot(r, c, x, 3.4 - hop, 2.8, 1.7))
        px = lay(px, (255, 185, 110), dot(r, c, x + 1.0, 2.4 - hop, 1.4, 0.9))
        px = lay(px, (255, 0, 0), dot(r, c, x + 0.4, 3.8 - hop, 0.8, 0.9))
        on = ease(ph, 3.6, 8.4, 0.6)
        px = lay(px, (230, 130, 20), dot(r, c, barrel, 4.0, 1.9, 1.3) * on)
        return lay(px, (90, 40, 0), dot(r, c, barrel + math.cos(t * 2) * 0.5, 4.0 + math.sin(t * 2) * 0.4, 1.8, 1.0) * on)
    return key


@scene
def metroid(t):         # Samus rolls in as a morph ball, drops a bomb; a Metroid floats overhead
    ph = t % 10.0
    x = -4 + 30 * ph / 10.0
    boom = ph - 5.0
    mx, my = 10.5 + 7 * math.sin(t * 0.45), 1.2 + 0.5 * math.sin(t * 1.6)

    def key(r, c):
        px = (20, 6, 34) if r < 5 else (60, 30, 80)
        px = lay(px, (60, 255, 120), dot(r, c, mx, my, 3.0, 1.6) * 0.85)
        px = lay(px, (255, 30, 40), max(dot(r, c, mx - 1, my, 0.8, 0.7), dot(r, c, mx + 1, my, 0.8, 0.7)))
        if 0 <= boom <= 2.6:
            px = lay(px, (255, 255, 140), dot(r, c, 11.0, 4.0, 1.0 + boom * 2.0, 0.8 + boom * 0.8) * ease(boom, 0.0, 2.6, 0.7))
        px = lay(px, (255, 140, 0), dot(r, c, x, 4.0, 2.0, 1.4))
        return lay(px, (255, 30, 0), dot(r, c, x + math.cos(t * 3) * 0.8, 4.0 + math.sin(t * 3) * 0.6, 0.9, 0.7))
    return key


@scene
def rust(t):            # night on the island: a flickering campfire, then an airdrop floats down
    ph = t % 14.0
    plane = -6 + 36 * ph / 6.0
    fall = smooth((ph - 3.0) / 8.0)
    crate = ease(ph, 2.8, 13.4, 0.8)
    dx, dy = 14.0 + 1.2 * math.sin(t * 1.3), 0.4 + 3.8 * fall

    def key(r, c):
        px = (4, 8, 20) if r < 5 else (46, 30, 14)
        flick = 0.5 + 0.3 * math.sin(t * 4.0) + 0.2 * math.sin(t * 2.7 + c)
        px = lay(px, (130, 45, 0), dot(r, c, 3.5, 4.2, 5.0, 3.0) * (0.5 + 0.3 * flick))
        px = lay(px, (255, 90, 0), dot(r, c, 3.5, 4.0 - 0.4 * flick, 2.2, 1.5))
        px = lay(px, (255, 220, 40), dot(r, c, 3.5, 4.4, 1.1, 0.9))
        px = lay(px, (170, 170, 180), dot(r, c, plane, 0.0, 2.6, 0.7))
        px = lay(px, (40, 120, 255), dot(r, c, dx, dy - 0.2, 2.8, 0.9) * crate)
        return lay(px, (205, 65, 40), dot(r, c, dx, dy + 1.1, 1.3, 0.8) * crate)
    return key


@scene
def weed(t):            # a joint burning down, then a fat blunt, then a bong getting ripped
    act, ph = divmod(t % 36.0, 12.0)
    act = int(act)
    show = ease(ph, 0.0, 12.0, 1.0)
    drag = ease(ph % 4.0, 0.2, 2.8, 1.1)            # each pull on it
    out = ease(ph % 4.0, 2.0, 4.0, 1.0)             # then the smoke comes out

    def key(r, c):
        px = (0, 10, 4)
        if act < 2:
            tip = 17.0 - 7.0 * smooth((ph - 1.0) / 10.0)
            half = 0.55 if act == 0 else 1.35
            body = smooth((tip - c) / 1.2 + 0.2) * smooth((c - 0.5) / 1.0) * max(0.0, min(1.0, (half - abs(r - 3)) * 1.5 + 0.35))
            paper = (255, 255, 235) if act == 0 else (150, 80, 15)
            if c <= 3:
                paper = (255, 150, 40) if act == 0 else (60, 30, 5)
            px = lay(px, paper, body * show)
            px = lay(px, (255, 30, 0), dot(r, c, tip, 3.0, 2.0 + drag, 0.8 + half * 0.5) * show)
            px = lay(px, (255, 220, 0), dot(r, c, tip, 3.0, 0.9 + 0.8 * drag, 0.7) * drag * show)
            for k in range(3):
                q = (ph * 0.35 + k / 3.0) % 1.0
                px = lay(px, (200, 210, 220), dot(r, c, tip + 0.5 + q * 5.0, 2.2 - q * 2.6, 1.0 + q * 2.4, 0.8 + q * 0.6) * bump(q) * show)
            return px
        tube = smooth((2.0 - abs(c - 8.0)) / 0.6) if r <= 3 else smooth((4.2 - abs(c - 8.0)) / 0.8)
        px = lay(px, (0, 70, 110), tube * show)                                            # the glass
        if r >= 4:                                                                          # water, bubbling on the pull
            bubble = max(0.0, math.sin(c * 2.3 + r * 3.1 - t * 2.0)) * drag
            px = lay(px, mix((0, 90, 255), (190, 250, 255), bubble), tube * show)
        else:                                                                               # smoke filling the tube
            px = lay(px, (235, 240, 235), tube * smooth((drag * 5.5 - (3 - r)) / 2.5) * (1 - out) * show)
        px = lay(px, (0, 170, 220), line(r, c, 11.5, 4.4, 15.0, 2.6, 0.55) * show)          # the down stem
        px = lay(px, mix((40, 200, 30), (255, 90, 0), drag), dot(r, c, 15.5, 2.2, 1.8, 0.9) * show)   # the bowl
        px = lay(px, (255, 200, 40), dot(r, c, 16.2, 1.0, 1.3, 1.1) * drag * show)          # the lighter flame
        px = lay(px, (40, 70, 255), dot(r, c, 18.2, 0.4, 1.8, 0.8) * drag * show)
        cloud = smooth((ph % 4.0 - 2.2) / 1.8)
        for dx, dy in ((0.0, 0.0), (3.0, 0.8), (6.0, -0.2), (-3.0, 0.4)):                    # the big exhale
            px = lay(px, (225, 230, 235), dot(r, c, 10.0 + dx + cloud * 6.0, 1.0 + dy, 1.5 + cloud * 2.5, 0.8 + cloud) * out * show)
        return px
    return key


@scene
def marvel(t):          # Cap's shield flies across, the arc reactor powers up, then Hulk smashes
    act, ph = divmod(t % 24.0, 8.0)
    act = int(act)
    show = ease(ph, 0.0, 8.0, 1.0)

    def key(r, c):
        if act == 0:
            px = (4, 8, 30)
            x = -5 + 31 * ph / 8.0
            d = math.hypot((c - x) / 2.0, r - 2.5)
            for radius, col in ((2.9, (230, 0, 0)), (2.1, (235, 235, 235)), (1.4, (230, 0, 0)), (0.8, (20, 60, 255))):
                px = lay(px, col, smooth((radius - d) / 0.7) * show)
        elif act == 1:
            px = (60, 0, 0)
            d = math.hypot((c - 10.5) / 2.0, r - 2.5)
            power = smooth(ph / 3.0)
            px = lay(px, (255, 170, 0), smooth((4.6 - d) / 1.2) * show * 0.7)
            px = lay(px, (0, 200, 255), smooth((2.8 * power - d) / 1.0) * show)
            px = lay(px, (235, 255, 255), smooth((1.5 * power - d) / 0.9) * show)
            px = lay(px, (120, 220, 255), max(0.0, 1 - abs(d - (ph - 3.5) * 1.5) / 1.4) * ease(ph, 3.5, 7.5, 0.8))
        else:
            px = (20, 4, 30)
            y = -2.0 + 5.8 * smooth(ph / 3.0)
            hit = ph - 3.0
            px = lay(px, (40, 220, 20), dot(r, c, 10.5, y, 4.2, 1.8) * show)
            if 0 <= hit <= 4.0:
                d = abs(c - 10.5)
                px = lay(px, (180, 255, 60), max(0.0, 1 - abs(d - hit * 3.5) / 2.4) * ease(hit, 0.0, 4.0, 0.8) * (1.0 if r >= 4 else 0.4))
        return px
    return key


@scene
def dc(t):              # the Bat-Signal over Gotham, Superman flies past, then the Flash runs
    act, ph = divmod(t % 24.0, 8.0)
    act = int(act)
    show = ease(ph, 0.0, 8.0, 1.0)

    def key(r, c):
        px = (4, 6, 22)
        if act == 0:
            lamp = dot(r, c, 10.5, 2.2, 8.0, 2.8)
            px = lay(px, (255, 215, 30), lamp * show)
            flap = 0.3 * math.sin(t * 2.0)
            bat = max(dot(r, c, 10.5, 2.4, 1.6, 1.4), line(r, c, 10.5, 2.4, 5.5, 1.6 - flap, 0.6), line(r, c, 10.5, 2.4, 15.5, 1.6 - flap, 0.6),
                      dot(r, c, 9.6, 1.0, 0.7, 0.7), dot(r, c, 11.4, 1.0, 0.7, 0.7), dot(r, c, 7.5, 2.8, 1.8, 0.8), dot(r, c, 13.5, 2.8, 1.8, 0.8))
            px = lay(px, (0, 0, 0), bat * show)
        elif act == 1:
            x = -6 + 34 * ph / 8.0
            y = 3.8 - 2.6 * ph / 8.0
            for i in range(1, 6):
                px = lay(px, (230, 0, 0), dot(r, c, x - i * 1.5, y + 0.15 * i + 0.3 * math.sin(t * 3 - i), 2.2, 0.9) * (1 - i / 7) * show)
            px = lay(px, (20, 70, 255), dot(r, c, x, y, 2.6, 1.1) * show)
            px = lay(px, (255, 200, 160), dot(r, c, x + 2.6, y - 0.2, 1.1, 0.8) * show)
        else:
            x = -4 + 40 * ph / 8.0
            for i in range(1, 12):
                zig = 3.0 + (0.9 if i % 2 else -0.9)
                px = lay(px, (255, 220, 0), dot(r, c, x - i * 1.5, zig, 2.2, 1.0) * (1 - i / 12) * show)
            px = lay(px, (235, 0, 0), dot(r, c, x, 3.0, 2.4, 1.6) * show)
        return px
    return key


@scene
def fortnite(t):        # the Battle Bus flies over and a glider drops, then the purple storm closes in
    ph = t % 18.0
    x = -5 + 33 * ph / 9.0
    drop = ph - 4.5
    storm = smooth((ph - 9.0) / 6.0) * (1 - smooth((ph - 16.0) / 2.0))

    def key(r, c):
        px = (10, 70, 160) if r < 4 else (30, 130, 40)
        px = lay(px, (255, 60, 200), dot(r, c, x, 0.2, 2.4, 1.0))
        px = lay(px, (30, 110, 255), dot(r, c, x, 1.4, 3.0, 0.9))
        px = lay(px, (255, 255, 255), dot(r, c, x + 1.6, 1.4, 0.9, 0.6))
        if 0 <= drop <= 6.0:
            y = 1.5 + drop * 0.55
            px = lay(px, (255, 220, 0), dot(r, c, 10.5, y, 3.0, 0.8) * ease(drop, 0.0, 6.0, 0.8))
            px = lay(px, (255, 130, 40), dot(r, c, 10.5, y + 1.1, 1.0, 0.8) * ease(drop, 0.0, 6.0, 0.8))
        edge = 13.0 - 10.0 * storm
        wall = smooth((abs(c - 10.5) - edge) / 3.0)
        return lay(px, mix((110, 0, 190), (200, 60, 255), 0.5 + 0.5 * math.sin(c * 0.8 + r * 1.3 - t * 2.0)), wall)
    return key


@scene
def nineties(t):        # 90s: a bouncing DVD logo over drifting teal and pink shapes
    x = abs((t / 8.0) % 2.0 - 1.0) * 19 + 1
    y = abs((t / 2.6) % 2.0 - 1.0) * 4 + 0.5
    col = palette([(255, 0, 140), (255, 230, 0), (0, 255, 120), (150, 60, 255)], t / 16.0)

    def key(r, c):
        px = (0, 55, 60)
        for k, shape in enumerate(((255, 40, 150), (120, 40, 200), (255, 200, 0))):
            sx = (k * 9 + t * 0.9) % 30 - 4
            px = lay(px, shape, line(r, c, sx, 4.5 - k, sx + 3, 2.5 - k * 0.5, 0.5) * 0.6)
        px = lay(px, col, dot(r, c, x, y, 3.2, 1.2))
        return lay(px, (255, 255, 255), dot(r, c, x, y, 1.2, 0.6) * 0.7)
    return key


@scene
def christmas(t):       # snow falling, a tree with twinkling lights and Santa's sleigh crossing
    santa = (t * 3.0) % 40 - 8

    def key(r, c):
        px = (4, 8, 30) if r < 5 else (200, 215, 235)
        half = 0.6 + r * 1.0
        tree = smooth((half - abs(c - 10.5)) / 0.8 + 0.3) if r < 5 else 0.0
        px = lay(px, (0, 130, 35), tree)
        for k, (lc, lr, col) in enumerate(((10, 1, (255, 0, 0)), (12, 2, (255, 200, 0)), (9, 3, (40, 120, 255)), (13, 4, (255, 0, 0)), (7, 4, (255, 200, 0)), (11, 3, (255, 60, 200)))):
            if (r, c) == (lr, lc):
                px = lay(px, col, 0.5 + 0.5 * math.sin(t * 2.0 + k * 1.7))
        px = lay(px, (255, 230, 60), dot(r, c, 10.5, 0.0, 1.3, 0.8))
        px = lay(px, (230, 0, 0), dot(r, c, santa, 0.6, 2.2, 0.8))
        px = lay(px, (150, 90, 40), dot(r, c, santa + 4.0, 0.6, 1.3, 0.7))
        y = (t / (2.5 + rnd(c) * 2.0) + rnd(c * 7 + 1)) % 1.0 * 8 - 1
        return lay(px, (255, 255, 255), max(0.0, 1 - abs(r - y) * 1.1) * (0.8 if c % 2 else 0.0))
    return key


@scene
def spaceinvaders(t):   # the aliens march side to side while the cannon shoots up at them
    step = 2.0 * math.sin(t * 0.7)
    gun = 10.5 + 7.5 * math.sin(t * 0.45)
    shot = (t % 2.4) / 2.4
    shot_x = 10.5 + 7.5 * math.sin((t - t % 2.4) * 0.45)

    def key(r, c):
        px = (0, 0, 6)
        if r < 3:
            for k in range(6):
                px = lay(px, [(60, 255, 80), (0, 220, 255), (255, 60, 220)][r], dot(r, c, 3 + k * 3.0 + step, r, 1.2, 0.7))
        px = lay(px, (255, 255, 120), dot(r, c, shot_x, 4.5 - 5.0 * shot, 0.9, 0.9) * bump(shot))
        px = lay(px, (0, 255, 0), max(dot(r, c, gun, 5.0, 2.4, 0.7), dot(r, c, gun, 4.2, 0.9, 0.7)))
        return px
    return key


@scene
def tetris(t):          # coloured pieces fall and stack up, then the full rows clear away
    ph = t % 20.0
    clear = smooth((ph - 16.0) / 3.0)
    cols = [(0, 230, 255), (255, 230, 0), (180, 0, 255), (0, 255, 60), (255, 30, 30), (30, 80, 255), (255, 130, 0)]

    def key(r, c):
        px = (8, 8, 12)
        piece = c // 2
        for level in range(3):
            n = (piece * 5 + level * 7) % 11
            start = level * 4.4 + n * 0.38
            land = 4.6 - level * 2.0
            y = min(land, -2.0 + max(0.0, ph - start) * 3.0)
            w = max(0.0, min(1.0, (1.1 - abs(r - y)) * 1.2)) * smooth((ph - start) / 0.4)
            px = lay(px, cols[(piece + level * 3) % 7], w * (1 - clear) * (1.0 if c % 2 == 0 else 0.8))
        return lay(px, (255, 255, 255), max(0.0, 1 - abs(c - 22 * clear) / 3.0) * bump(clear))
    return key


@scene
def kirby(t):           # Kirby floats along on a dreamy sky and the warp star zips past
    x = 10.5 + 7.0 * math.sin(t * 0.4)
    y = 2.6 + 0.8 * math.sin(t * 1.7)
    star = (t * 5.0) % 40 - 8

    def key(r, c):
        px = (30, 90, 190) if r < 5 else (60, 180, 60)
        px = lay(px, (200, 220, 255), dot(r, c, (t * 0.8) % 30 - 4, 1.0, 3.0, 0.8) * 0.7)
        px = lay(px, (255, 230, 0), dot(r, c, star, 0.8, 1.6, 0.9))
        px = lay(px, (255, 80, 160), dot(r, c, x, y, 3.2, 2.0))
        px = lay(px, (10, 0, 40), max(dot(r, c, x - 1.0, y - 0.4, 0.7, 0.7), dot(r, c, x + 1.0, y - 0.4, 0.7, 0.7)))
        return lay(px, (220, 0, 40), max(dot(r, c, x - 1.8, y + 1.6, 1.4, 0.7), dot(r, c, x + 1.8, y + 1.6, 1.4, 0.7)))
    return key


@scene
def rocketleague(t):    # blue and orange cars chase the ball until somebody scores
    ph = t % 12.0
    side = 1 if int(t // 12.0) % 2 == 0 else -1
    bx = 10.5 + side * (3.0 * math.sin(ph * math.pi / 3) * (1 - smooth((ph - 6.0) / 2.0)) + 11.0 * smooth((ph - 6.5) / 2.5) * (1 - smooth((ph - 9.4) / 2.6)))
    goal = ease(ph, 8.4, 11.9, 1.4)

    def key(r, c):
        px = (10, 60, 25)
        if c <= 0 or c >= 21:
            px = (30, 90, 255) if c <= 0 else (255, 110, 0)
        for off, col in ((-5.0, (30, 100, 255)), (5.0, (255, 110, 0))):
            x = 10.5 + off + (bx - 10.5) * 0.6
            px = lay(px, col, dot(r, c, x, 3.8, 2.2, 1.0))
        px = lay(px, (240, 240, 240), dot(r, c, bx, 2.6 - 1.2 * abs(math.sin(ph * math.pi / 2)), 1.6, 1.1) * (1 - goal))
        gx = 21 if side > 0 else 0
        return lay(px, (30, 100, 255) if side > 0 else (255, 110, 0), smooth((14 - abs(c - gx)) / 10.0) * goal)
    return key


@scene
def streetfighter(t):   # two fighters trade fireballs, with their health bars on top
    ph = t % 12.0
    a = (ph - 0.5) / 3.0
    b = (ph - 5.0) / 3.0
    hp1 = 1.0 - 0.4 * smooth((ph - 7.8) / 1.0) * (1 - smooth((ph - 11.0) / 1.0))
    hp2 = 1.0 - 0.4 * smooth((ph - 3.3) / 1.0) * (1 - smooth((ph - 11.0) / 1.0))

    def key(r, c):
        px = (30, 12, 30) if r < 5 else (90, 60, 30)
        if r == 0:
            fill = smooth((hp1 * 10 - c) / 2.0) if c < 11 else smooth((hp2 * 10 - (21 - c)) / 2.0)
            return lay((110, 0, 0), (255, 220, 0), fill)
        for x, col, band in ((3.0, (235, 235, 235), (230, 0, 0)), (18.0, (230, 40, 20), (255, 220, 0))):
            px = lay(px, col, dot(r, c, x, 3.6, 1.8, 1.6))
            px = lay(px, band, dot(r, c, x, 1.8, 1.4, 0.8))
        for q, x0, x1, col in ((a, 4.0, 18.0, (0, 170, 255)), (b, 17.0, 3.0, (255, 120, 0))):
            if 0 <= q <= 1:
                px = lay(px, col, dot(r, c, x0 + (x1 - x0) * q, 3.0, 2.6, 1.2) * smooth(q / 0.2) * smooth((1 - q) / 0.2))
        return px
    return key


@scene
def twistedmetal(t):    # Sweet Tooth's ice cream truck with his flaming head on top, firing a missile that blows up
    ph = t % 10.0
    x = 5.0 + 1.5 * math.sin(t * 0.8)
    fly = smooth((ph - 2.5) / 3.5)
    boom = ph - 5.8

    def key(r, c):
        px = (24, 6, 6) if r < 5 else (45, 40, 40)
        flame = 0.5 + 0.5 * math.sin(t * 3.0 + c * 1.5)
        px = lay(px, (255, 90, 0), dot(r, c, x - 0.8 - flame * 0.6, 0.4, 2.8, 1.4) * 0.9)
        px = lay(px, (255, 215, 0), dot(r, c, x, 0.2 + 0.2 * flame, 1.6, 0.9))
        px = lay(px, (240, 240, 240), dot(r, c, x, 1.6, 1.4, 1.1))
        px = lay(px, (230, 0, 0), dot(r, c, x, 2.1, 0.8, 0.6))
        truck = smooth((4.5 - abs(c - x)) / 1.0) * max(0.0, min(1.0, (1.6 - abs(r - 3.2)) * 1.3))
        px = lay(px, (240, 180, 220) if (c // 2) % 2 else (235, 235, 245), truck)
        for wx in (x - 3.0, x + 3.0):
            px = lay(px, (0, 0, 0), dot(r, c, wx, 4.6, 1.2, 0.8))
        if 2.5 <= ph <= 6.2:
            mx = x + 5 + (19 - x - 5) * fly
            on = ease(ph, 2.5, 6.2, 0.4)
            px = lay(px, (255, 120, 0), dot(r, c, mx - 2.0, 3.0, 2.2, 0.7) * on)
            px = lay(px, (120, 255, 120), dot(r, c, mx, 3.0, 1.4, 0.7) * on)
        if 0 <= boom <= 3.0:
            d = math.hypot((c - 19.0) / 2.0, r - 3.0)
            px = lay(px, (255, 190, 0), smooth((0.5 + boom * 1.8 - d) / 1.5) * ease(boom, 0.0, 3.0, 0.9))
        return px
    return key


@scene
def msn(t):             # MSN Messenger: the green and blue buddies chat, message bubbles pop, then a nudge
    ph = t % 10.0
    shake = 1.2 * math.sin(t * 7.0) * ease(ph, 7.0, 9.4, 0.6)

    def key(r, c):
        px = (20, 60, 150) if r else (80, 150, 255)
        for x, col in ((4.0, (40, 230, 60)), (17.0, (40, 170, 255))):
            px = lay(px, col, max(dot(r, c, x + shake, 1.4, 1.4, 1.1), dot(r, c, x + shake, 4.2, 3.2, 1.8)))
        for start, bx in ((1.0, 8.0), (3.0, 12.0), (5.0, 9.0)):
            px = lay(px, (255, 255, 255), dot(r, c, bx, 3.4 - 1.8 * smooth((ph - start) / 1.5), 2.8, 1.0) * ease(ph, start, start + 2.4, 0.6))
        return lay(px, (255, 150, 0), ease(ph, 7.0, 9.4, 0.6) * (1.0 if r == 0 else 0.0))
    return key


@scene
def aero(t):            # Frutiger Aero: glossy sky, green hills, rising bubbles and a little fish
    fish = (t * 2.2) % 32 - 5

    def key(r, c):
        hill = 3.8 - 0.8 * math.sin(c * 0.35 + 0.6)
        px = palette_open([(0, 90, 230), (90, 210, 255), (210, 250, 255)], r / 4)
        px = lay(px, (60, 220, 40), smooth(r - hill + 0.5))
        for k in range(5):
            q = (t / (5.0 + k) + rnd(k + 2)) % 1.0
            bx, by = 2 + 4.3 * k + math.sin(t * 0.8 + k), 6.5 - 8 * q
            px = lay(px, (255, 255, 255), dot(r, c, bx, by, 1.8, 1.2) * 0.75)
        px = lay(px, (255, 140, 0), dot(r, c, fish, 2.2 + 0.5 * math.sin(t * 2), 2.0, 0.9))
        return lay(px, (255, 200, 40), dot(r, c, fish - 2.4, 2.2 + 0.5 * math.sin(t * 2), 0.9, 0.9))
    return key


@scene
def windowsxp(t):       # Windows XP: the Bliss hill and sky, then the four-colour flag waves across
    ph = t % 16.0
    flag = ease(ph, 7.0, 15.0, 1.5)

    def key(r, c):
        hill = 3.2 - 1.2 * math.sin(c * 0.22 + 0.4)
        px = (30, 110, 235) if r < 3 else (90, 170, 255)
        for k in range(2):
            px = lay(px, (240, 245, 255), dot(r, c, (t * (0.7 + 0.3 * k) + k * 13) % 30 - 4, 0.6 + k, 3.2, 0.8) * 0.8)
        px = lay(px, (50, 180, 20), smooth(r - hill + 0.5))
        wave = 0.35 * math.sin(c * 0.6 - t * 2.5)
        for fx0, fy, col in ((8.5, 1.4, (255, 50, 20)), (13.0, 1.4, (80, 220, 20)), (8.5, 3.6, (0, 90, 255)), (13.0, 3.6, (255, 200, 0))):
            w = smooth((2.4 - abs(c - fx0)) / 0.8) * max(0.0, min(1.0, (1.2 - abs(r - fy - wave)) * 1.5))
            px = lay(px, col, w * flag)
        return px
    return key


@scene
def xbox(t):            # the Xbox green orb with its X, pulsing out rings
    def key(r, c):
        dx, dy = (c - 10.5) / 2.0, r - 2.5
        d = math.hypot(dx, dy)
        px = scale((0, 120, 0), 0.12 + 0.35 * max(0.0, math.sin(d * 1.4 - t * 2.0)))
        px = lay(px, (60, 255, 20), smooth((3.2 - d) / 1.0))
        cross = max(line(r, c, 7.0, 0.6, 14.0, 4.4, 0.5), line(r, c, 14.0, 0.6, 7.0, 4.4, 0.5))
        return lay(px, (230, 255, 230), cross * (0.75 + 0.25 * math.sin(t * 1.8)))
    return key


@scene
def playstation(t):     # PS1 startup diamond, PS2 towers, PS3 wave, PS4 ribbons, PS5 white and blue; F keys count the console
    gen, ph = divmod(t % 30.0, 6.0)
    gen = int(gen)
    show = ease(ph, 0.0, 6.0, 1.0)

    def key(r, c):
        d = abs(c - 10.5) / 2.0
        if gen == 0:        # grey screen, orange diamond growing
            px = (110, 110, 115)
            size = 3.2 * smooth(ph / 2.5)
            v = smooth((size - d - abs(r - 2.5)) / 0.9)
            px = lay(px, (255, 130, 0), v)
            px = lay(px, (220, 20, 20), v * smooth((c - 10.5) / 2.0 + 0.5))
        elif gen == 1:      # dark blue towers rising
            h = (1.0 + 4.0 * rnd(c // 2 + 3)) * smooth(ph / 3.0)
            px = lay((0, 0, 12), (30, 60, 255), smooth(h - (5 - r)) * (1.0 if c % 2 == 0 else 0.35))
        elif gen == 2:      # the flowing silver wave
            wave = 2.5 + 1.4 * math.sin(c * 0.4 + t * 1.2)
            px = lay((50, 0, 70), (210, 190, 255), max(0.0, 1 - abs(r - wave) / 1.6))
        elif gen == 3:      # blue with soft ribbons
            px = (0, 40, 160)
            for k in range(2):
                wave = 2.5 + 2.0 * math.sin(c * 0.25 - t * (0.9 + 0.4 * k) + k * 2.5)
                px = lay(px, (80, 200, 255), max(0.0, 1 - abs(r - wave) / 1.3) * 0.8)
        else:               # white console, blue light down both sides
            px = (200, 205, 215)
            px = lay(px, (0, 0, 10), smooth((3.2 - d) / 1.0))
            side = max(0.0, 1 - abs(d - 3.4) / 0.8)
            px = lay(px, (0, 90, 255), side * (0.7 + 0.3 * math.sin(t * 2.0 + r)))
        px = scale(px, 0.15 + 0.85 * show)
        if r == 0:
            px = (255, 255, 255) if 3 <= c <= 3 + gen else (0, 0, 0)
            px = scale(px, show)
        return px
    return key


@scene
def nintendo(t):        # NES coin, SNES buttons, N64 blocks, GameCube cube, Wii pointer, Switch Joy-Cons clicking in
    gen, ph = divmod(t % 36.0, 6.0)
    gen = int(gen)
    show = ease(ph, 0.0, 6.0, 1.0)

    def key(r, c):
        if gen == 0:
            px = (90, 10, 10) if r > 0 else (120, 120, 120)
            spin = 1.2 + 1.5 * abs(math.cos(t * 1.0))
            px = lay(px, (255, 200, 0), dot(r, c, 10.5, 2.8, spin * 1.4, 2.2))
        elif gen == 1:
            px = (60, 50, 90)
            for k, (x, y, col) in enumerate(((10.5, 0.8, (0, 80, 255)), (14.5, 2.6, (230, 20, 20)), (10.5, 4.4, (255, 220, 0)), (6.5, 2.6, (0, 200, 60)))):
                lit = 0.55 + 0.45 * max(0.0, math.sin(t * 2.0 - k * 1.57))
                px = lay(px, scale(col, lit), dot(r, c, x, y, 2.6, 1.3))
        elif gen == 2:
            px = (8, 8, 20)
            for x, col in ((3.0, (230, 20, 20)), (8.0, (0, 160, 60)), (13.0, (20, 60, 230)), (18.0, (255, 190, 0))):
                y = 3.0 - 1.0 * abs(math.sin(t * 1.4 + x))
                px = lay(px, col, smooth((2.2 - abs(c - x)) / 0.8) * max(0.0, min(1.0, 1.8 - abs(r - y))))
        elif gen == 3:
            px = (14, 0, 30)
            half = 4.5 * smooth(ph / 2.5)
            top = smooth((half - abs(c - 10.5) - max(0.0, 1 - r) * 2) / 1.0)
            px = lay(px, (110, 50, 230), top)
            px = lay(px, (190, 150, 255), top * (1.0 if r <= 1 else 0.0))
            px = lay(px, (60, 20, 150), top * smooth((c - 10.5) / 1.5) * (1.0 if r > 1 else 0.0))
        elif gen == 4:
            px = (190, 200, 210)
            x, y = 10.5 + 7 * math.sin(t * 0.9), 2.5 + 1.6 * math.sin(t * 1.5)
            px = lay(px, (0, 150, 255), dot(r, c, x, y, 2.4, 1.4))
        else:
            px = (10, 10, 12)
            inn = smooth(ph / 3.8)
            lx, rx = -1.0 + 6.0 * inn, 22.0 - 6.0 * inn
            px = lay(px, (0, 200, 255), smooth((2.6 - abs(c - lx)) / 1.6))
            px = lay(px, (255, 50, 50), smooth((2.6 - abs(c - rx)) / 1.6))
            px = lay(px, (240, 240, 255), smooth((4.0 - abs(c - 10.5)) / 1.0) * ease(ph, 3.8, 5.8, 0.8))
        return scale(px, 0.15 + 0.85 * show)
    return key


@scene
def tonyhawk(t):        # Tony Hawk's Underground: a skater drops in on a halfpipe, grabs air and spins the board
    s_ = math.sin(t * 0.5)
    x = 10.5 + 10.0 * s_
    air = max(0.0, abs(s_) - 0.75) * 4.0

    def ramp(c):
        return 4.8 - 3.8 * (abs(c - 10.5) / 10.5) ** 3

    def key(r, c):
        px = (28, 14, 36)
        px = lay(px, (255, 60, 0), dot(r, c, (t * 1.3) % 28 - 3, 0.5, 3.0, 0.8) * 0.5)
        px = lay(px, (150, 150, 160), smooth(r - ramp(c) + 0.4))
        y = ramp(x) - 1.0 - air * 0.6
        flip = math.cos(t * 1.0)
        px = lay(px, (255, 220, 0), dot(r, c, x, y + 0.7 + 0.2 * flip * air, 3.2, 0.8))
        px = lay(px, (255, 20, 20), dot(r, c, x, y - 0.4, 2.2, 1.3))
        return lay(px, (255, 200, 150), dot(r, c, x, y - 1.3, 1.8, 1.0))
    return key


@scene
def carnevil(t):        # CarnEvil: a big-top tent, a grinning evil jester whose eyes glow, and shots hitting
    grin = 0.5 + 0.5 * math.sin(t * 1.6)

    def key(r, c):
        stripe = max(0.0, min(1.0, 0.5 + 1.2 * math.sin(c * 1.1 + t * 0.9)))
        px = scale(mix((120, 0, 0), (110, 100, 80), stripe), 0.35)
        px = lay(px, (230, 240, 210), dot(r, c, 10.5, 2.7, 5.0, 2.4))
        for hx, hy, col in ((5.0, 0.4, (140, 0, 220)), (10.5, -0.1, (0, 200, 40)), (16.0, 0.4, (140, 0, 220))):
            px = lay(px, col, line(r, c, 10.5, 1.2, hx, hy, 0.6))
        for ex in (8.5, 12.5):
            px = lay(px, mix((120, 0, 0), (255, 30, 0), grin), dot(r, c, ex, 2.0, 1.4, 0.9))
        mouth = line(r, c, 7.5, 3.6, 10.5, 4.4 + 0.3 * grin, 0.45)
        mouth = max(mouth, line(r, c, 10.5, 4.4 + 0.3 * grin, 13.5, 3.6, 0.45))
        px = lay(px, (200, 0, 20), mouth)
        q = (t % 2.5) / 2.5
        seed = int(t // 2.5)
        return lay(px, (255, 200, 0), dot(r, c, 1 + 20 * rnd(seed + 3), 1 + 3 * rnd(seed + 11), 1.2 + 2.0 * q, 0.9 + q) * bump(q))
    return key


@scene
def frieza(t):          # Frieza: white and purple, charging a Death Ball and throwing it at the planet
    ph = t % 12.0
    grow = smooth(ph / 4.0)
    fly = smooth((ph - 5.0) / 3.5)
    ball = ease(ph, 0.2, 9.0, 0.8)
    boom = ph - 8.2

    def key(r, c):
        px = (16, 0, 28)
        px = lay(px, (0, 160, 120), dot(r, c, 21.0, 5.0, 8.0, 3.0))
        px = lay(px, (235, 235, 245), max(dot(r, c, 3.0, 2.6, 2.4, 1.7), dot(r, c, 3.0, 4.8, 3.4, 1.4)))
        px = lay(px, (150, 0, 200), dot(r, c, 3.0, 1.4, 1.5, 0.8))
        px = lay(px, (255, 0, 40), max(dot(r, c, 2.0, 2.8, 0.7, 0.6), dot(r, c, 4.0, 2.8, 0.7, 0.6)))
        bx, by = 8.0 + 10.0 * fly, 1.2 + 2.8 * fly
        px = lay(px, (255, 60, 0), dot(r, c, bx, by, 1.2 + 2.6 * grow, 0.9 + 1.5 * grow) * ball)
        px = lay(px, (255, 220, 120), dot(r, c, bx, by, 0.7 + 1.0 * grow, 0.5 + 0.6 * grow) * ball)
        if 0 <= boom <= 3.6:
            d = math.hypot((c - 18.0) / 2.0, r - 4.0)
            px = lay(px, (255, 150, 230), smooth((boom * 3.0 - d) / 3.0) * ease(boom, 0.0, 3.6, 1.4))
        return px
    return key


@scene
def frogger(t):         # Frogger hops up past the traffic and across the river logs to the top
    ph = t % 12.0
    steps = sum(smooth((ph - 1.0 - 1.7 * k) / 0.9) for k in range(5))
    fy = 5.0 - steps
    show = ease(ph, 0.0, 11.8, 0.7)

    def moving(c, speed, gap, half, soft):
        d = abs((c - t * speed) % gap - gap / 2)
        return smooth((half - d) / soft + 0.5)

    def key(r, c):
        px = [(20, 120, 20), (0, 20, 130), (0, 20, 130), (30, 30, 34), (30, 30, 34), (90, 0, 140)][r]
        if r in (1, 2):
            px = lay(px, (150, 85, 20), moving(c, 1.6 if r == 1 else -2.0, 9.0, 2.3, 1.6))
        if r in (3, 4):
            px = lay(px, (255, 30, 30) if r == 3 else (255, 210, 0), moving(c, -2.4 if r == 3 else 2.0, 11.0, 1.2, 1.8))
        px = lay(px, (60, 255, 40), dot(r, c, 10.5, fy, 2.0, 0.9) * show)
        return lay(px, (255, 255, 255), max(dot(r, c, 9.6, fy - 0.25, 0.7, 0.6), dot(r, c, 11.4, fy - 0.25, 0.7, 0.6)) * 0.6 * show)
    return key


THEMES = [pokemon, runescape, dragonball, arcade, mario, zelda, sonic, neon, equaliser,
          l4d, deadrising, persian, minecraft, fallout, halo, doom, eldenring, vicecity, amongus, digimon,
          residentevil, weed, starwars, gta4, sanandreas, gta5, donkeykong, metroid, rust,
          joker, marvel, dc,
          fortnite, nineties,
          christmas, spaceinvaders, tetris, kirby, rocketleague, streetfighter, twistedmetal,
          msn, aero, windowsxp, xbox, playstation, nintendo, tonyhawk, carnevil, frieza, frogger]


# ---- extra animations: every theme takes turns between its scene and a couple more acts
ACT = 12.0                  # seconds each extra act plays


def run(bg, *things):       # things crossing the keys: (colour, row, speed, width, height)
    def act(t):
        def key(r, c):
            px = bg
            for i, (col, y, speed, rx, ry) in enumerate(things):
                x = (t * abs(speed) + i * 7.3) % 36 - 7
                px = lay(px, col, dot(r, c, x if speed > 0 else 21 - x, y + 0.3 * math.sin(t * 2 + i), rx, ry))
            return px
        return key
    return act


def fall(bg, *cols):        # things dropping from the top (give upward=True colours to rise() instead)
    def act(t):
        def key(r, c):
            q = t / (2.6 + 1.8 * rnd(c + 11)) + rnd(c * 3 + 2)
            y = (q % 1.0) * 10 - 2
            col = cols[(c + int(q)) % len(cols)]
            return lay(bg, col, max(0.0, 1 - abs(r - y) / 1.5) * (1.0 if rnd(c + 40) > 0.35 else 0.0))
        return key
    return act


def rise(bg, *cols):        # flames, sparks or bubbles going up
    def act(t):
        def key(r, c):
            px = bg
            for k in range(2):
                q = t / (2.2 + 1.5 * rnd(c * 5 + k)) + rnd(c + k * 17)
                y = 7 - (q % 1.0) * 10
                px = lay(px, cols[(c + k + int(q)) % len(cols)], max(0.0, 1 - abs(r - y) / 1.8) * 0.9)
            return px
        return key
    return act


def boom(bg, *cols):        # fireworks: rings opening one after another
    def act(t):
        def key(r, c):
            px = bg
            for k in range(3):
                q = (t + k * 1.1) / 3.3
                n = int(q) * 3 + k
                a = q % 1.0
                d = math.hypot((c - 3 - 15 * rnd(n + 5)) / 2.0, r - 1 - 3 * rnd(n + 9))
                px = lay(px, cols[n % len(cols)], max(0.0, 1 - abs(d - a * 3.8) / 1.2) * bump(a))
            return px
        return key
    return act


def beam(bg, col, core, left=True):     # charge at one side, then a thick beam blasts across
    def act(t):
        ph = t % 6.0
        charge = smooth(ph / 2.0)
        reach = 28 * smooth((ph - 2.0) / 2.4)
        on = ease(ph, 0.0, 6.0, 0.8)

        def key(r, c):
            x = c if left else 21 - c
            px = lay(bg, col, dot(r, x, 2.0, 2.5, 1.0 + 2.4 * charge, 0.8 + 1.5 * charge) * on)
            lit = smooth((reach - x) / 5.0) * smooth(x / 3.0) * on
            thick = abs(r - 2.5) - 0.25 * math.sin(x * 0.9 - t * 3.0)
            px = lay(px, col, lit * smooth((2.1 - thick) / 1.4))
            return lay(px, core, max(lit * smooth((0.9 - thick) / 0.9), dot(r, x, 2.0, 2.5, 0.6 + charge, 0.5 + 0.7 * charge) * on))
        return key
    return act


def charge(bg, col, core):  # one huge ball grows in the middle, then lets go in a wide ring
    def act(t):
        ph = t % 6.0
        g = smooth(ph / 3.2)
        ball = ease(ph, 0.0, 4.4, 0.9)
        a = ph - 3.6

        def key(r, c):
            wob = 0.15 * math.sin(c + r * 2 + t * 4)
            px = lay(bg, col, dot(r, c, 10.5, 2.5, 1.5 + 6.0 * g + wob, 1.0 + 2.0 * g) * ball)
            px = lay(px, core, dot(r, c, 10.5, 2.5, 0.8 + 2.6 * g, 0.6 + 0.9 * g) * ball)
            if a > 0:
                d = math.hypot((c - 10.5) / 2.0, r - 2.5)
                px = lay(px, col, max(0.0, 1 - abs(d - a * 2.8) / 1.5) * ease(a, 0.0, 2.4, 0.6))
            return px
        return key
    return act


def clash(bg, one, two):    # two fighters rush in, hit in the middle and bounce back
    def act(t):
        ph = t % 4.0
        near = bump(ph / 4.0)
        hit = ease(ph, 1.5, 3.0, 0.5)

        def key(r, c):
            px = lay(bg, one, dot(r, c, 1.0 + 8.0 * near, 2.5 - 0.8 * math.sin(t * 1.5), 2.8, 1.6))
            px = lay(px, two, dot(r, c, 20.0 - 8.0 * near, 2.5 + 0.8 * math.sin(t * 1.5), 2.8, 1.6))
            return lay(px, (255, 255, 220), dot(r, c, 10.5, 2.5, 2.5, 2.2) * hit)
        return key
    return act


def eyes(bg, col):          # pairs of eyes opening in the dark
    def act(t):
        def key(r, c):
            px = bg
            for k in range(3):
                q = (t + k * 1.7) / 5.1
                n = int(q) * 3 + k
                x, y = 2 + 5 * k + 4 * rnd(n + 1), 1 + 3 * rnd(n + 7)
                px = lay(px, col, max(dot(r, c, x, y, 1.1, 0.9), dot(r, c, x + 2.6, y, 1.1, 0.9)) * bump(q % 1.0))
            return px
        return key
    return act


def waves(bg, *cols):       # ribbons rolling across
    def act(t):
        def key(r, c):
            px = bg
            for k, col in enumerate(cols):
                y = 2.5 + 2.0 * math.sin(c * 0.33 - t * (1.1 + 0.35 * k) + k * 2.1)
                px = lay(px, col, max(0.0, 1 - abs(r - y) / 1.4))
            return px
        return key
    return act


def bounce(bg, *cols):      # balls bouncing along
    def act(t):
        def key(r, c):
            px = bg
            for i, col in enumerate(cols):
                x = abs(((t / (6.0 + i) + i * 0.37) % 2.0) - 1.0) * 21
                y = 4.6 - 3.8 * abs(math.sin(t * 1.4 + i * 1.3))
                px = lay(px, col, dot(r, c, x, y, 2.2, 1.2))
            return px
        return key
    return act


def slashes(bg, *cols):     # diagonal cuts sweeping through
    def act(t):
        def key(r, c):
            q = t / 2.4
            col = cols[int(q) % len(cols)]
            x = (q % 1.0) * 36 - 7
            u = c + (r - 2.5) * (1.8 if int(q) % 2 else -1.8)
            return lay(bg, col, max(max(0.0, 1 - abs(u - x + o) / 2.6) for o in (0.0, 5.0)) * bump(q % 1.0))
        return key
    return act


def icon(bg, art, pal, move='bob'):     # a little pixel picture; letters in art pick colours from pal, '.' is empty
    h, w = len(art), len(art[0])

    def act(t):
        def key(r, c):
            if move == 'slide':
                ox = (t * 3.0) % (22 + w + 6) - w - 3
                oy = (6 - h) / 2
            else:
                ox = (22 - w) / 2 + 3.5 * math.sin(t * 0.8)
                oy = (6 - h) / 2
            px = bg
            u, v = c - ox, r - oy
            for dy in range(max(0, int(v)), min(h, int(v) + 2)):
                for dx in range(max(0, int(math.floor(u))), min(w, int(math.floor(u)) + 2)):
                    ch = art[dy][dx]
                    if ch != '.':
                        weight = max(0.0, 1 - abs(u - dx)) * max(0.0, 1 - abs(v - dy))
                        px = lay(px, pal[ch], smooth(weight * 1.3))
            return scale(px, 0.82 + 0.18 * math.sin(t * 2.0))
        return key
    return act


HEART = ['.aa...aa.', 'aaaa.aaaa', 'aaaaaaaaa', '.aaaaaaa.', '...aaa...', '....a....']
STAR = ['....a....', '...aaa...', 'aaaaaaaaa', '..aaaaa..', '..aa.aa..', '.a.....a.']
SKULL = ['.aaaaa.', 'aaaaaaa', 'a..a..a', 'aaaaaaa', '.a.a.a.', '.a.a.a.']
GHOST = ['..aaa..', '.aaaaa.', 'abbabba', 'aaaaaaa', 'aaaaaaa', 'a.a.a.a']
MUSH = ['..aaaaa..', '.abbabba.', 'aaaaaaaaa', '..cccccc.', '..c.cc.c.', '..cccccc.']
SWORD = ['.......aa', '......aa.', '.....aa..', '.b..aa...', '..bbb....', '.cc.b....']
INVADER = ['..a...a..', '...a.a...', '..aaaaa..', '.aa.a.aa.', 'aaaaaaaaa', 'a.a...a.a']
BALLART = ['..aaaaa..', '.aaaaaaa.', 'kkkkbkkkk', '.ccccccc.', '..ccccc..', '.........']
CROWN = ['.........', 'a...a...a', 'aa.aaa.aa', 'aaaaaaaaa', 'abaabaaba', 'aaaaaaaaa']
PLUS = ['..aaa..', '..aaa..', 'aaaaaaa', 'aaaaaaa', '..aaa..', '..aaa..']
BIRD = ['a.......a', 'aa.....aa', '.aaa.aaa.', '..aaaaa..', '...aaa...', '....a....']
BOLT = ['....aaa', '...aaa.', '..aaaaa', '....aa.', '...aa..', '..a....']
W = (255, 255, 255)
RED_, ORG, YEL, GRN, CYA, BLU, PUR, PNK = (255, 20, 20), (255, 120, 0), (255, 230, 0), (30, 230, 40), (0, 230, 255), (30, 80, 255), (170, 30, 255), (255, 50, 170)
DARK, NIGHT = (6, 4, 12), (4, 8, 30)

EXTRA = {
    'pokemon': [icon(NIGHT, BALLART, {'a': RED_, 'b': W, 'c': (230, 230, 230), 'k': (60, 60, 60)}), bounce((10, 30, 10), YEL, GRN, ORG, BLU)],
    'runescape': [icon((30, 20, 8), SWORD, {'a': (190, 220, 230), 'b': (255, 200, 40), 'c': (140, 80, 20)}, 'slide'), rise((20, 10, 4), ORG, YEL, RED_)],
    'dragonball': [charge(NIGHT, BLU, (220, 250, 255))],
    'arcade': [icon(DARK, GHOST, {'a': RED_, 'b': W}, 'slide'), icon(DARK, INVADER, {'a': GRN})],
    'mario': [icon((20, 50, 140), MUSH, {'a': RED_, 'b': W, 'c': (255, 210, 160)}), icon(NIGHT, STAR, {'a': YEL}, 'slide')],
    'zelda': [icon((4, 30, 10), HEART, {'a': RED_}), slashes((4, 30, 14), (200, 255, 220), (255, 220, 80))],
    'sonic': [bounce(NIGHT, BLU, YEL), run((0, 30, 10), (BLU, 2.0, 7.0, 3.0, 1.5), (RED_, 4.0, 5.5, 2.0, 1.0), (YEL, 1.0, 4.0, 1.2, 0.9))],
    'neon': [waves((14, 0, 30), PNK, CYA, PUR), slashes(DARK, PNK, CYA)],
    'equaliser': [waves(DARK, CYA, PUR), boom(DARK, CYA, PNK, PUR)],
    'l4d': [eyes((3, 10, 3), RED_), icon((10, 14, 6), PLUS, {'a': (230, 0, 0)})],
    'deadrising': [eyes((14, 2, 4), YEL), slashes((24, 4, 8), (255, 230, 0), W)],
    'persian': [icon((30, 20, 6), CROWN, {'a': YEL, 'b': RED_}), slashes((40, 28, 10), W, YEL)],
    'minecraft': [icon((20, 60, 130), SWORD, {'a': CYA, 'b': (150, 90, 40), 'c': (100, 60, 20)}, 'slide'), fall((8, 10, 30), W, (150, 200, 255))],
    'fallout': [icon((0, 20, 4), SKULL, {'a': (90, 255, 90)}), fall((0, 14, 2), (90, 255, 90), (40, 160, 40))],
    'halo': [beam((0, 8, 26), GRN, W), icon((0, 10, 30), SKULL, {'a': (0, 200, 255)})],
    'doom': [eyes((30, 0, 0), (255, 255, 0)), icon((50, 4, 0), SKULL, {'a': (230, 220, 200)})],
    'eldenring': [slashes((10, 6, 2), (255, 220, 90), W), rise((4, 4, 12), YEL, ORG)],
    'vicecity': [waves((40, 0, 60), PNK, CYA), run((20, 4, 30), (PNK, 4.0, 6.0, 4.0, 0.9), (CYA, 2.0, -5.0, 4.0, 0.9), (YEL, 0.5, 3.0, 2.0, 0.8))],
    'amongus': [eyes((2, 2, 12), (170, 230, 255)), run(DARK, (RED_, 2.5, 3.0, 2.0, 1.8), (CYA, 2.5, 3.0, 2.0, 1.8), (YEL, 2.5, 3.0, 2.0, 1.8), (GRN, 2.5, 3.0, 2.0, 1.8))],
    'digimon': [clash(NIGHT, ORG, BLU), boom(NIGHT, CYA, ORG, W)],
    'residentevil': [eyes((10, 0, 0), (220, 255, 180)), icon((16, 0, 0), PLUS, {'a': GRN})],
    'starwars': [run(NIGHT, ((180, 180, 190), 2.0, 5.0, 3.0, 1.0), (GRN, 2.0, 11.0, 1.6, 0.7), (RED_, 4.5, 13.0, 1.6, 0.7)), clash(DARK, BLU, RED_)],
    'sanandreas': [bounce((60, 24, 0), GRN, PUR), run((70, 30, 10), (GRN, 4.0, 5.0, 4.0, 1.0), (PUR, 2.0, -4.0, 3.0, 1.0))],
    'gta5': [icon((6, 20, 6), STAR, {'a': W}), run((14, 14, 20), (BLU, 1.0, 6.0, 3.0, 1.0), (GRN, 2.8, 7.0, 3.0, 1.0), (ORG, 4.6, 8.0, 3.0, 1.0))],
    'donkeykong': [fall((0, 30, 16), YEL, (255, 200, 0)), run((60, 36, 10), (ORG, 3.5, 6.0, 2.0, 1.4), ((170, 85, 10), 2.0, 5.0, 3.0, 1.8))],
    'metroid': [beam((20, 6, 34), ORG, W), eyes((6, 20, 12), RED_)],
    'rust': [rise((10, 4, 0), ORG, RED_, YEL), eyes((4, 8, 20), (255, 200, 60))],
    'fortnite': [boom((20, 40, 120), YEL, PNK, CYA), fall((40, 0, 80), PUR, W)],
    'nineties': [bounce((0, 50, 55), PNK, YEL, PUR), icon((60, 0, 70), HEART, {'a': PNK}, 'slide')],
    'christmas': [icon((0, 30, 12), STAR, {'a': YEL}), boom(NIGHT, RED_, GRN, W)],
    'spaceinvaders': [icon(DARK, INVADER, {'a': GRN}), fall(DARK, W, CYA, PNK)],
    'tetris': [fall((8, 8, 12), CYA, YEL, PUR, GRN, RED_), waves((8, 8, 12), ORG, BLU)],
    'kirby': [icon((30, 90, 190), STAR, {'a': YEL}, 'slide'), bounce((60, 120, 220), PNK, PNK, YEL)],
    'rocketleague': [boom((10, 40, 20), ORG, BLU, W), clash((10, 60, 25), BLU, ORG)],
    'streetfighter': [beam((30, 10, 30), BLU, W), clash((40, 20, 20), W, RED_)],
    'twistedmetal': [clash((24, 6, 6), PNK, GRN), rise((16, 2, 2), ORG, YEL, RED_)],
    'msn': [icon((20, 60, 150), HEART, {'a': PNK}), bounce((20, 60, 150), GRN, CYA, ORG)],
    'aero': [rise((0, 90, 200), (220, 250, 255), CYA), waves((0, 110, 220), (90, 255, 140), W)],
    'windowsxp': [bounce((30, 110, 235), RED_, GRN, BLU, YEL), waves((20, 80, 200), (50, 220, 60), W)],
    'xbox': [slashes((0, 30, 0), (120, 255, 60), W), rise((0, 20, 0), (60, 255, 20), W)],
    'tonyhawk': [bounce((28, 14, 36), YEL, RED_), slashes((36, 20, 40), ORG, W)],
    'carnevil': [icon((40, 0, 0), SKULL, {'a': (230, 240, 210)}), eyes((16, 0, 24), ORG)],
    'frieza': [beam((16, 0, 28), (255, 40, 140), W, left=False), boom((20, 0, 30), PNK, PUR, W)],
    'frogger': [run((0, 20, 130), ((150, 85, 20), 1.0, 3.0, 4.0, 0.9), (GRN, 2.8, 5.0, 1.8, 1.2), ((150, 85, 20), 4.6, -3.5, 4.0, 0.9)), fall((0, 30, 10), GRN, (160, 255, 60))],
}


GOKU = ['.h..hhh.h..', '.hhhhhhhhh.', '..hsesesh..', '...sssss...', '.oobbbbboo.', '.s.oo.oo.s.']
VEGETA = ['.....h.....', '....hhh....', '...hhhhh...', '...seses...', '.ggwwwwwgg.', '.s.bb.bb.s.']


def saiyan(art, pal, flame, bg):    # stands in normal form, shakes, then bursts into Super Saiyan: hair turns gold, aura explodes
    def act(t):
        ph = t % 14.0
        up = smooth((ph - 4.0) / 1.5) * (1 - smooth((ph - 13.0) / 1.0))     # 0 = normal, 1 = Super Saiyan
        build = ease(ph, 1.0, 5.0, 1.0)
        shake = 0.18 * build * math.sin(t * 11.0)
        flash = bump((ph - 4.0) / 2.0)

        def key(r, c):
            px = bg
            side = smooth((abs(c - 10.5) - 4.0) / 2.0)                      # flames stay beside him, so he reads clearly
            lick = (0.5 + 0.5 * math.sin(c * 1.7 + r * 2.1 + t * 6.0))
            px = lay(px, flame, side * max(0.25 * build, up) * (0.35 + 0.65 * lick) * (0.4 + 0.6 * r / 5))
            d = math.hypot((c - 10.5) / 2.0, r - 2.5)
            px = lay(px, (255, 255, 220), max(0.0, 1 - abs(d - (ph - 4.0) * 3.0) / 1.6) * flash)
            i = c - 5 - shake
            lo = math.floor(i)
            out, seen = (0, 0, 0), 0.0
            for col, w in ((lo, 1 - (i - lo)), (lo + 1, i - lo)):
                ch = art[r][col] if 0 <= col < len(art[0]) else '.'
                if ch == '.':
                    continue
                colour = mix((55, 55, 120), (255, 220, 0), up) if ch == 'h' else mix((20, 20, 20), (0, 230, 200), up) if ch == 'e' else pal[ch]
                out = tuple(a + b * w for a, b in zip(out, colour))
                seen += w
            return lay(px, tuple(v / seen for v in out), seen) if seen > 0 else px
        return key
    return act


@scene
def goku(t):            # normal Goku, then Super Saiyan (then the Kamehameha and the Spirit Bomb)
    return saiyan(GOKU, {'s': (255, 175, 120), 'o': (255, 90, 0), 'b': (0, 60, 255)}, (255, 190, 0), NIGHT)(t)


@scene
def vegeta(t):          # normal Vegeta, then Super Saiyan (then Galick Gun and Final Flash)
    return saiyan(VEGETA, {'s': (255, 175, 120), 'b': (0, 50, 230), 'w': (235, 235, 235), 'g': (230, 190, 0)}, (0, 120, 255), (14, 0, 30))(t)


GOHAN2 = ['..h..h..h..', '.hhhhhhhhh.', '..hsehseh..', '...sssss...', '.ppbbbbbpp.', '.s.pp.pp.s.']
GOHAN1 = ['...........', '..hhhhhhh..', '..hsesesh..', '...sssss...', '.ppbbbbbpp.', '.s.pp.pp.s.']
PICCOLO1 = ['...wwwww...', '..wwwpwww..', 'w.gkgggkg.w', 'ww.ggggg.ww', 'wwppprpppww', 'ww.pp.pp.ww']
PICCOLO2 = ['...a...a...', '....ggg....', 'g.gkgggkg.g', '.g.ggggg.g.', '.ggpprppgg.', '...pp.pp...']
A18 = ['..hhhhhhh..', '.hhhhhhhhh.', '.hhsesesh..', '.hhsssssh..', '..jbbbbbj..', '.sj.bbb.js.']


def powerup(first, then, pal, after, flame, bg, bolts=None):    # stands there, shakes, then transforms with an aura
    def act(t):
        ph = t % 14.0
        up = smooth((ph - 4.0) / 1.5) * (1 - smooth((ph - 13.0) / 1.0))
        build = ease(ph, 1.0, 5.0, 1.0)
        shake = 0.18 * build * math.sin(t * 11.0)
        flash = bump((ph - 4.0) / 2.0)

        def figure(r, i, art, colours):
            lo = math.floor(i)
            out, seen = (0, 0, 0), 0.0
            for col, w in ((lo, 1 - (i - lo)), (lo + 1, i - lo)):
                ch = art[r][col] if 0 <= col < len(art[0]) else '.'
                if ch != '.':
                    out = tuple(a + b * w for a, b in zip(out, colours[ch]))
                    seen += w
            return tuple(v / seen for v in out) if seen > 0 else None, seen

        now = {k: mix(v, after.get(k, v), up) for k, v in pal.items()}

        def key(r, c):
            px = bg
            side = smooth((abs(c - 10.5) - 4.0) / 2.0)
            lick = 0.5 + 0.5 * math.sin(c * 1.7 + r * 2.1 + t * 6.0)
            px = lay(px, flame, side * max(0.25 * build, up) * (0.35 + 0.65 * lick) * (0.4 + 0.6 * r / 5))
            d = math.hypot((c - 10.5) / 2.0, r - 2.5)
            px = lay(px, (255, 255, 220), max(0.0, 1 - abs(d - (ph - 4.0) * 3.0) / 1.6) * flash)
            for art, how in ((first, 1 - up), (then, up)):
                col, seen = figure(r, c - 5 - shake, art, now)
                if seen > 0 and how > 0:
                    px = lay(px, col, seen * how)
            if bolts:                                                       # lightning crawling beside him
                x = 3.0 + (15.0 if int(t * 0.8) % 2 else 0.0) + (1.0 if r % 2 else -1.0)
                px = lay(px, bolts, max(0.0, 1 - abs(c - x) / 1.4) * bump((t * 0.8) % 1.0) * up)
            return px
        return key
    return act


@scene
def piccolo(t):         # Piccolo in his cape and turban, then he drops the weights and powers up
    return powerup(PICCOLO1, PICCOLO2, {'w': (235, 235, 235), 'g': (50, 220, 40), 'k': (10, 10, 10), 'p': (120, 0, 200), 'r': (220, 20, 30), 'a': (50, 220, 40)},
                   {'k': (255, 40, 30)}, (170, 30, 255), (4, 18, 22))(t)


def special_beam(t):    # Special Beam Cannon: a yellow drill with a purple spiral around it
    ph = t % 6.0
    reach = 28 * smooth((ph - 1.6) / 2.8)
    on = ease(ph, 0.0, 6.0, 0.8)

    def key(r, c):
        px = lay((4, 18, 20), (255, 255, 90), dot(r, c, 2.0, 2.5, 2.4, 1.6) * on)
        lit = smooth((reach - c) / 5.0) * smooth(c / 3.0) * on
        px = lay(px, (255, 230, 0), lit * smooth((1.0 - abs(r - 2.5)) / 0.9))
        for sign in (1, -1):
            y = 2.5 + sign * 2.0 * math.sin(c * 0.7 - t * 3.0)
            px = lay(px, (190, 40, 255), lit * max(0.0, 1 - abs(r - y) / 1.3))
        return px
    return key


EXTRA.update({
    'goku': [beam(NIGHT, (40, 130, 255), (220, 250, 255)), charge((0, 20, 40), (0, 170, 255), W)],
    'vegeta': [beam((14, 0, 30), (180, 0, 255), (255, 200, 255), left=False), charge((20, 10, 0), (255, 230, 0), W)],
    'piccolo': [special_beam, clash((4, 24, 10), (60, 230, 40), (255, 60, 200))],
})
@scene
def gohan(t):           # Gohan, then Super Saiyan 2: tall gold hair with lightning around him
    return powerup(GOHAN1, GOHAN2, {'h': (55, 55, 120), 's': (255, 175, 120), 'e': (20, 20, 20), 'p': (150, 40, 220), 'b': (220, 20, 30)},
                   {'h': (255, 220, 0), 'e': (0, 230, 200)}, (255, 190, 0), (8, 6, 20), (110, 200, 255))(t)


@scene
def cell(t):            # Perfect Cell: green with black spots, purple eyes, and his tail reaching round
    tail = 4.0 * math.sin(t * 1.1)

    def key(r, c):
        px = (10, 0, 20)
        body = max(dot(r, c, 10.5, 1.8, 3.4, 1.9), dot(r, c, 10.5, 4.6, 5.0, 1.6), line(r, c, 8.0, 1.5, 6.0, 0.0, 0.6), line(r, c, 13.0, 1.5, 15.0, 0.0, 0.6))
        spots = max(0.0, math.sin(c * 1.9 + r * 2.7)) ** 3
        px = lay(px, mix((60, 220, 40), (0, 50, 0), spots), body)
        px = lay(px, (240, 235, 200), dot(r, c, 10.5, 2.4, 2.0, 1.2))
        px = lay(px, (220, 0, 255), max(dot(r, c, 9.5, 2.0, 0.8, 0.6), dot(r, c, 11.5, 2.0, 0.8, 0.6)))
        px = lay(px, (255, 150, 0), line(r, c, 14.0, 4.6, 18.0 + tail * 0.4, 3.0 - tail * 0.4, 0.55))
        return px
    return key


@scene
def android18(t):       # Android 18: blonde bob and denim jacket, then a pink energy barrier (and her discs)
    return powerup(A18, A18, {'h': (255, 220, 60), 's': (255, 190, 150), 'e': (0, 140, 255), 'j': (40, 90, 220), 'b': (30, 30, 40)},
                   {'e': (150, 240, 255)}, (255, 40, 170), (0, 22, 36))(t)


@scene
def buu(t):             # Majin Buu: a bouncy pink face with squinty eyes and steam puffing from his head
    y = 0.35 * math.sin(t * 2.2)
    puff = (t % 3.0) / 3.0

    def key(r, c):
        px = (30, 0, 50)
        px = lay(px, (255, 90, 170), max(dot(r, c, 10.5, 3.4 + y, 5.4, 2.5), line(r, c, 10.5, 1.2 + y, 14.5, 0.0 + y, 0.65)))
        px = lay(px, (60, 0, 30), max(line(r, c, 7.5, 2.8 + y, 9.5, 2.8 + y, 0.4), line(r, c, 11.5, 2.8 + y, 13.5, 2.8 + y, 0.4)))
        px = lay(px, (200, 0, 40), dot(r, c, 10.5, 4.3 + y, 2.4, 0.9))
        for side in (-1, 1):
            px = lay(px, (240, 240, 250), dot(r, c, 10.5 + side * (4.5 + puff * 5.0), 1.0 - puff, 1.0 + puff * 2.0, 0.8) * bump(puff))
        return px
    return key


EXTRA.update({
    'gohan': [beam((8, 6, 20), (40, 130, 255), (220, 250, 255)), clash((8, 6, 20), (255, 210, 0), (60, 230, 40))],
    'cell': [beam((10, 0, 20), (40, 130, 255), (220, 250, 255), left=False), charge((0, 16, 4), (60, 230, 40), (220, 255, 200))],
    'android18': [slashes((0, 20, 34), (255, 40, 170), (120, 230, 255)), boom((0, 16, 30), (255, 40, 170), (0, 200, 255), W)],
    'buu': [beam((30, 0, 50), (255, 60, 180), (255, 220, 240)), bounce((40, 0, 60), PNK, (255, 150, 210), PNK)],
})


PAW = ['.a...a.', 'aaa.aaa', '.......', '..aaa..', '.aaaaa.', '.aa.aa.']
TREE = ['..aaa..', '.aaaaa.', 'aaaaaaa', '.aaaaa.', '..bbb..', '..bbb..']
LEAF = ['....a....', 'a..aaa..a', 'aa.aaa.aa', '.aaaaaaa.', '...aaa...', '....a....']
for _name, _acts in {
        'pokemon': [boom(NIGHT, YEL, W, CYA), icon((20, 16, 0), BOLT, {'a': YEL}, 'slide')],
        'persian': [icon((40, 26, 8), PAW, {'a': (255, 225, 170)}), eyes((14, 8, 2), (255, 40, 20))],
        'runescape': [icon((10, 30, 8), TREE, {'a': (30, 200, 40), 'b': (140, 80, 20)}), fall((20, 14, 4), YEL, (255, 180, 0))],
        'dragonball': [icon((40, 18, 0), STAR, {'a': (255, 30, 0)}), clash(NIGHT, (255, 140, 0), BLU)],
        'l4d': [slashes((6, 14, 6), (200, 0, 0), (255, 80, 40)), run((8, 14, 6), ((90, 140, 60), 3.0, 3.0, 1.8, 2.0), ((70, 110, 50), 3.0, 4.2, 1.8, 2.0), ((255, 230, 150), 3.0, -6.0, 3.0, 0.8))],
        'deadrising': [icon((30, 0, 6), SKULL, {'a': (255, 220, 0)}), run((24, 4, 8), ((60, 190, 50), 3.0, 2.5, 1.8, 2.0), ((60, 190, 50), 3.0, 3.5, 1.8, 2.0), (YEL, 1.5, 7.0, 3.0, 0.9))],
        'weed': [icon((10, 0, 26), LEAF, {'a': (40, 235, 20)}), rise((6, 14, 6), (180, 195, 190), (120, 200, 120))],
}.items():
    EXTRA.setdefault(_name, []).extend(_acts)


# ---- arcade classics, more games and shows, chill looks, flags, racing and cats
def spot(px, r, c, col, x, y, rx=1.6, ry=1.0, w=1.0):
    return lay(px, col, dot(r, c, x, y, rx, ry) * w)


def there(ph, period, fade=0.7):    # fades a loop in and out so nothing pops back to its start
    return ease(ph, 0.0, period, fade)


def swing(t, period):               # 0 -> 1 -> 0 forever, easing at both ends
    return 0.5 - 0.5 * math.cos(2 * math.pi * t / period)


def chomp(px, r, c, x, t, face=1):  # a big Pac-Man whose mouth opens and shuts
    px = spot(px, r, c, (255, 225, 0), x, 2.5, 4.0, 2.4)
    open_ = 0.25 + 0.7 * swing(t, 0.9)
    ahead = (c - x) * face / 2.0
    return lay(px, (0, 0, 0), smooth((ahead * open_ - abs(r - 2.5)) * 1.2 + 0.4) * smooth(ahead + 0.5))


def ghost(px, r, c, col, x):
    px = lay(px, col, max(dot(r, c, x, 2.0, 2.6, 1.7), dot(r, c, x, 3.6, 2.6, 1.4)))
    return lay(px, W, max(dot(r, c, x - 1.0, 2.0, 0.7, 0.6), dot(r, c, x + 1.0, 2.0, 0.7, 0.6)))


@scene
def pacmangame(t):      # a big chomping Pac-Man eats his way across with a red and a pink ghost behind
    ph = t % 9.0
    x = -4 + 40 * ph / 9.0
    show = there(ph, 9.0)

    def key(r, c):
        px = (0, 0, 30) if r not in (0, 5) else (0, 30, 190)
        if r in (2, 3) and c % 3 == 0:
            px = lay(px, (255, 190, 140), smooth((c - x - 2) / 2.0))
        out = ghost(px, r, c, RED_, x - 7)
        out = ghost(out, r, c, PNK, x - 13)
        out = chomp(out, r, c, x, t)
        return mix(px, out, show)
    return key


def pac_hunt(t):        # the tables turn: he chases two blue scared ghosts back the other way
    ph = t % 6.0
    x = 26 - 38 * ph / 6.0
    show = there(ph, 6.0)

    def key(r, c):
        px = (0, 0, 24)
        out = ghost(px, r, c, (30, 50, 255), x - 7)
        out = ghost(out, r, c, (30, 50, 255), x - 12)
        out = chomp(out, r, c, x, t, -1)
        return mix(px, out, show)
    return key


def pac_pellet(t):      # one power pellet pulsing in the middle while the ghosts close in
    near = swing(t, 6.0)

    def key(r, c):
        px = (0, 0, 24)
        px = spot(px, r, c, (255, 200, 160), 10.5, 2.5, 2.0 + swing(t, 1.5), 1.4)
        px = ghost(px, r, c, CYA, 1.0 + 5.0 * near)
        return ghost(px, r, c, ORG, 20.0 - 5.0 * near)
    return key


def ninja(px, r, c, col, x, y=2.5):   # a standing fighter: head, body, legs
    px = spot(px, r, c, (230, 180, 140), x, y - 1.7, 1.2, 0.8)
    px = spot(px, r, c, col, x, y, 2.0, 1.3)
    return lay(px, col, max(line(r, c, x, y + 0.5, x - 1.8, y + 2.3, 0.5), line(r, c, x, y + 0.5, x + 1.8, y + 2.3, 0.5)))


@scene
def mortalkombat(t):    # Scorpion throws his spear on a rope and drags Sub-Zero in
    ph = t % 9.0
    reach = smooth((ph - 1.0) / 1.8)
    pull = smooth((ph - 3.6) / 2.6)
    sub = 18.0 - 11.0 * pull
    tip = 4.0 + (sub - 4.0) * reach
    show = there(ph, 9.0)

    def key(r, c):
        px = (30, 4, 0) if r < 5 else (60, 30, 10)
        out = ninja(px, r, c, (255, 200, 0), 3.0)
        out = ninja(out, r, c, (0, 110, 255), sub)
        rope = line(r, c, 4.0, 2.4, tip, 2.4, 0.4) * smooth((ph - 1.0) / 0.6)
        out = lay(out, (220, 220, 200), rope)
        out = spot(out, r, c, W, tip, 2.4, 1.2, 0.8, smooth((ph - 1.0) / 0.6))
        return mix(px, out, show)
    return key


def mk_freeze(t):       # Sub-Zero's ice ball flies over and freezes Scorpion solid
    ph = t % 7.0
    x = 17.0 - 13.0 * smooth((ph - 0.8) / 2.2)
    ice = ease(ph, 2.6, 6.8, 0.9)

    def key(r, c):
        px = (4, 6, 24)
        px = ninja(px, r, c, (0, 110, 255), 18.0)
        px = ninja(px, r, c, (255, 200, 0), 4.0)
        px = spot(px, r, c, (150, 240, 255), x, 2.4, 2.6, 1.4, ease(ph, 0.5, 3.2, 0.5))
        px = spot(px, r, c, (190, 245, 255), 4.0, 2.7, 4.2, 3.0, ice * 0.85)
        return px
    return key


def mk_dragon(t):       # the dragon logo burns over rising fire
    base = rise((24, 0, 0), RED_, ORG, (120, 0, 0))(t)

    def key(r, c):
        px = spot(base(r, c), r, c, (10, 0, 0), 10.5, 2.5, 7.0, 3.0)
        coil = max(line(r, c, 8, 0.5, 13, 0.8, 0.5), line(r, c, 13, 0.8, 8, 2.8, 0.5), line(r, c, 8, 2.8, 13, 3.8, 0.5), line(r, c, 13, 3.8, 9, 5.0, 0.5))
        return lay(px, (255, 190, 0), coil * (0.7 + 0.3 * swing(t, 2.5)))
    return key


def rider(px, r, c, x, t):  # a cowboy on a galloping horse, in silhouette
    bob = 0.3 * math.sin(t * 6.0)
    black = (12, 2, 0)
    px = spot(px, r, c, black, x, 3.2 + bob, 3.4, 1.0)
    px = spot(px, r, c, black, x + 3.4, 2.2 + bob, 1.4, 1.0)
    px = spot(px, r, c, black, x - 0.4, 1.8 + bob, 1.2, 1.1)
    px = lay(px, black, line(r, c, x - 2.0, 0.8 + bob, x + 1.4, 0.8 + bob, 0.45))
    step = 1.4 * math.sin(t * 6.0)
    return lay(px, black, max(line(r, c, x - 2.0, 3.5, x - 2.6 - step, 5.0, 0.45), line(r, c, x + 2.0, 3.5, x + 2.6 + step, 5.0, 0.45)))


@scene
def reddead(t):         # Arthur rides across a red sunset
    ph = t % 11.0
    x = -5 + 32 * ph / 11.0

    def key(r, c):
        px = [(60, 0, 20), (150, 0, 10), (230, 30, 0), (255, 90, 0), (255, 150, 0), (90, 30, 0)][r]
        px = spot(px, r, c, (255, 230, 90), 15.0, 3.6, 4.2, 2.4)
        return mix(px, rider(px, r, c, x, t), there(ph, 11.0))
    return key


def rdr_camp(t):        # night at camp: tent, flickering fire, stars
    flick = math.sin(t * 5.0) * 0.5 + math.sin(t * 3.1) * 0.5

    def key(r, c):
        px = (2, 4, 20) if r < 5 else (24, 14, 4)
        if rnd(c * 7 + r) > 0.9 and r < 3:
            px = lay(px, W, swing(t + rnd(c + r * 9) * 3, 3.0) * 0.7)
        px = lay(px, (120, 90, 50), max(line(r, c, 2, 5, 5, 1.5, 0.7), line(r, c, 5, 1.5, 8, 5, 0.7)))
        px = spot(px, r, c, (200, 40, 0), 13.0, 4.2, 3.2 + 0.4 * flick, 1.8 + 0.4 * flick)
        px = spot(px, r, c, (255, 150, 0), 13.0, 4.5, 2.0, 1.4 + 0.3 * flick)
        px = spot(px, r, c, (255, 240, 120), 13.0, 4.9, 1.0, 0.9)
        return px
    return key


def rdr_train(t):       # a steam train rolls by, puffing smoke
    ph = t % 9.0
    x = -9 + 40 * ph / 9.0
    show = there(ph, 9.0)

    def key(r, c):
        px = (70, 30, 4) if r < 5 else (50, 40, 30)
        out = px
        for i, col in enumerate(((200, 20, 0), (90, 50, 20), (90, 50, 20))):
            out = spot(out, r, c, col, x - i * 6.5, 3.3, 3.2, 1.2)
        out = spot(out, r, c, (30, 30, 36), x + 2.0, 2.0, 1.0, 1.0)
        for k in range(3):
            q = (t * 0.6 + k / 3.0) % 1.0
            out = spot(out, r, c, (230, 220, 210), x + 2.0 - q * 8.0, 1.2 - q * 1.2, 1.2 + q * 2.0, 0.8, bump(q))
        out = spot(out, r, c, (255, 240, 150), x + 3.4, 3.2, 1.0, 0.8)
        return mix(px, out, show)
    return key


@scene
def godofwar(t):        # the Blades of Chaos spin on their chains around Kratos
    a = t * 2.4

    def key(r, c):
        px = (24, 0, 0)
        px = spot(px, r, c, (225, 200, 185), 10.5, 2.6, 2.4, 1.8)
        px = lay(px, (220, 10, 0), line(r, c, 11.8, 0.8, 9.8, 4.0, 0.45))
        for side in (0.0, math.pi):
            bx, by = 10.5 + 8.0 * math.cos(a + side), 2.5 + 2.2 * math.sin(a + side)
            px = lay(px, (90, 80, 80), line(r, c, 10.5, 2.6, bx, by, 0.25) * 0.7)
            for k in range(3):
                tx, ty = 10.5 + 8.0 * math.cos(a + side - 0.28 * k), 2.5 + 2.2 * math.sin(a + side - 0.28 * k)
                px = spot(px, r, c, (255, 130 - 40 * k, 0), tx, ty, 2.0, 1.1, 1.0 - 0.3 * k)
        return px
    return key


def gow_axe(t):         # the frost axe is thrown out, then flies back to the hand
    far = swing(t, 5.0)
    x = 3.0 + 15.0 * far

    def key(r, c):
        px = (0, 10, 30)
        for k in range(1, 4):
            px = spot(px, r, c, (90, 200, 255), 3.0 + 15.0 * swing(t - 0.12 * k, 5.0), 2.5, 2.0, 1.2, 0.6 - 0.15 * k)
        turn = t * 7.0
        dx, dy = 2.6 * math.cos(turn), 1.9 * math.sin(turn)
        px = lay(px, (170, 100, 40), line(r, c, x - dx, 2.5 - dy, x + dx, 2.5 + dy, 0.45))
        px = spot(px, r, c, (210, 245, 255), x + dx, 2.5 + dy, 1.7, 1.2)
        return spot(px, r, c, (255, 220, 180), 1.0, 2.8, 1.6, 1.3)
    return key


@scene
def crash(t):           # Crash spin-attacks across and smashes through the wooden crates
    ph = t % 9.0
    x = -3 + 28 * ph / 9.0
    show = there(ph, 9.0)

    def key(r, c):
        px = (4, 50, 90) if r < 5 else (20, 120, 20)
        out = px
        for bx in (8.0, 14.0, 20.0):
            hit = smooth((x - bx + 2.0) / 2.5)
            out = spot(out, r, c, (190, 110, 30), bx, 3.7, 2.2, 1.4, 1 - hit)
            out = spot(out, r, c, (255, 200, 60), bx, 3.7 - 3.0 * hit, 1.2 + 2.0 * hit, 0.8, bump(hit))
        out = spot(out, r, c, (255, 110, 0), x, 3.0, 2.4 + 0.6 * math.sin(t * 9.0), 1.9)
        out = spot(out, r, c, (40, 60, 255), x, 4.0, 2.0, 0.9)
        out = spot(out, r, c, (255, 40, 0), x + 1.2 * math.cos(t * 6.0), 1.4, 1.3, 0.8)
        return mix(px, out, show)
    return key


def crash_boulder(t):   # run! the giant boulder rolls right behind him
    ph = t % 8.0
    x = -8 + 36 * ph / 8.0
    show = there(ph, 8.0)

    def key(r, c):
        px = (50, 26, 4) if r < 5 else (80, 50, 10)
        out = spot(px, r, c, (120, 110, 100), x, 2.6, 6.0, 2.8)
        for k in range(3):
            a = t * 3.0 + k * 2.1
            out = spot(out, r, c, (50, 44, 40), x + 2.6 * math.cos(a), 2.6 + 1.4 * math.sin(a), 1.4, 0.9)
        hop = abs(math.sin(t * 5.0))
        out = spot(out, r, c, (255, 110, 0), x + 9.5, 3.4 - hop, 1.8, 1.3)
        out = spot(out, r, c, (40, 60, 255), x + 9.5, 4.6 - hop, 1.4, 0.8)
        return mix(px, out, show)
    return key


TNT = ['kkkkkkkkkkk', 'aaaaaaaaaaa', 'abbbaaabbba', 'aabaaaaabaa', 'aabaaaaabaa', 'kkkkkkkkkkk']


@scene
def naruto(t):          # Rasengan: a spinning blue ball grows in his hand
    ph = t % 10.0
    g = smooth(ph / 3.0)
    show = there(ph, 10.0, 0.9)

    def key(r, c):
        px = (30, 10, 0)
        rad = math.hypot((c - 10.5) / 2.0, r - 2.5)
        ang = math.atan2(r - 2.5, (c - 10.5) / 2.0)
        swirl = 0.5 + 0.5 * math.sin(3 * ang + rad * 2.2 - t * 6.0)
        inside = smooth(1.0 + 2.2 * g - rad)
        out = lay(px, mix((0, 80, 255), (190, 245, 255), swirl), inside)
        out = spot(out, r, c, W, 10.5, 2.5, 1.4, 0.9)
        out = spot(out, r, c, (255, 170, 110), 10.5, 5.6, 4.0 + g, 1.0)
        return mix(px, out, show)
    return key


def chidori(t):         # Chidori: lightning crackling out of a fist
    def key(r, c):
        px = (0, 4, 30)
        for k in range(5):
            q = (t / 1.3 + k / 5.0) % 1.0
            a = 2 * math.pi * rnd(int(t / 1.3 + k / 5.0) * 5 + k)
            ex, ey = 10.5 + 11 * math.cos(a), 2.5 + 3.2 * math.sin(a)
            mx, my = 10.5 + 5.5 * math.cos(a) + 1.5, 2.5 + 1.6 * math.sin(a) - 0.8
            px = lay(px, (120, 200, 255), max(line(r, c, 10.5, 2.5, mx, my, 0.4), line(r, c, mx, my, ex, ey, 0.4)) * bump(q))
        return spot(px, r, c, (220, 245, 255), 10.5, 2.5, 3.0 + 0.5 * math.sin(t * 7.0), 1.6)
    return key


def kurama(t):          # the Nine-Tails chakra: red slit eyes over burning orange tails
    open_ = 0.35 + 0.65 * smooth(math.sin(t * 0.9) * 3 + 2)

    def key(r, c):
        px = (40, 6, 0)
        for k in range(9):
            x = 1.0 + k * 2.4 + 1.6 * math.sin(t * 1.8 + k + r * 0.6)
            px = lay(px, (255, 90, 0), max(0.0, 1 - abs(c - x) / 1.6) * smooth((r - 1.5) / 2.5) * 0.9)
        for ex in (6.0, 15.0):
            px = spot(px, r, c, (255, 30, 0), ex, 1.2, 2.8, 1.1 * open_)
            px = spot(px, r, c, (255, 220, 0), ex, 1.2, 0.6, 0.9 * open_)
        return px
    return key


def sponge(px, r, c, x, y):     # SpongeBob's face
    box = smooth((3.6 - abs(c - x)) / 1.0) * max(0.0, min(1.0, (2.2 - abs(r - y)) * 1.2))
    px = lay(px, (255, 230, 20), box)
    for side in (-1, 1):
        px = spot(px, r, c, W, x + side * 1.4, y - 0.6, 1.2, 0.9)
        px = spot(px, r, c, (0, 140, 255), x + side * 1.4, y - 0.6, 0.6, 0.5)
    px = lay(px, (150, 20, 10), line(r, c, x - 1.8, y + 0.8, x + 1.8, y + 0.8, 0.4))
    return lay(px, (150, 80, 20), box * smooth((r - y - 1.3) * 2.0))


@scene
def spongebob(t):       # SpongeBob bobs along the sea floor blowing bubbles
    x = 5.0 + 11.0 * swing(t, 14.0)
    y = 2.3 + 0.3 * math.sin(t * 3.0)

    def key(r, c):
        px = (0, 60, 130) if r < 5 else (180, 140, 60)
        for k in range(4):
            q = (t * 0.28 + k / 4.0) % 1.0
            px = spot(px, r, c, (190, 240, 255), 2.0 + k * 5.6 + math.sin(t * 2 + k), 5.5 - 7.0 * q, 1.0, 0.8, bump(q) * 0.8)
        return sponge(px, r, c, x, y)
    return key


def jellyfish(t):       # jellyfishing: pink jellies drifting up and down
    def key(r, c):
        px = (0, 40, 100)
        for k in range(4):
            x = 2.5 + k * 5.4 + 1.2 * math.sin(t * 0.9 + k * 2)
            y = 1.6 + 1.2 * math.sin(t * 1.4 + k * 1.7)
            px = spot(px, r, c, (255, 90, 190), x, y, 2.2, 1.1)
            for side in (-1, 1):
                wig = x + side * 0.9 + 0.6 * math.sin(t * 5.0 + k + side)
                px = lay(px, (255, 150, 220), line(r, c, x + side * 0.9, y + 0.8, wig, y + 2.8, 0.3) * 0.8)
        return px
    return key


def patties(t):         # flipping Krabby Patties on the grill
    def key(r, c):
        px = (30, 10, 4) if r < 5 else (110, 110, 120)
        for k, x in enumerate((4.0, 10.5, 17.0)):
            q = (t / 2.6 + k / 3.0) % 1.0
            y = 4.0 - 3.0 * math.sin(math.pi * q)
            tall = 0.35 + 0.6 * abs(math.cos(2 * math.pi * q))
            px = spot(px, r, c, (255, 170, 40), x, y - 0.5 * tall, 2.6, tall)
            px = spot(px, r, c, (60, 220, 30), x, y + 0.1, 2.8, 0.5)
            px = spot(px, r, c, (130, 50, 10), x, y + 0.6 * tall, 2.6, tall)
        return px
    return key


@scene
def rickmorty(t):       # a swirling green portal opens and Rick's blue hair pops out
    ph = t % 10.0
    big = ease(ph, 0.0, 9.8, 1.6)
    out = ease(ph, 3.5, 8.0, 1.2)

    def key(r, c):
        px = (4, 6, 24)
        rad = math.hypot((c - 10.5) / 2.2, r - 2.5)
        ang = math.atan2(r - 2.5, (c - 10.5) / 2.2)
        swirl = 0.5 + 0.5 * math.sin(2 * ang + rad * 2.4 - t * 4.0)
        px = lay(px, mix((0, 120, 10), (190, 255, 40), swirl), smooth(3.6 * big - rad + 0.3) * big)
        px = spot(px, r, c, (120, 220, 255), 10.5, 1.7, 3.0, 1.5, out)
        px = spot(px, r, c, (240, 210, 180), 10.5, 3.0, 2.0, 1.4, out)
        return spot(px, r, c, (30, 20, 20), 10.5, 2.7, 1.6, 0.4, out)
    return key


def saucer(t):          # their flying saucer wobbles through space
    ph = t % 10.0
    x = -4 + 30 * ph / 10.0
    show = there(ph, 10.0)

    def key(r, c):
        px = (4, 2, 20)
        if rnd(c * 13 + r * 5) > 0.88:
            px = lay(px, W, swing(t + rnd(c + r) * 4, 2.5) * 0.7)
        y = 2.8 + 0.7 * math.sin(t * 2.2)
        out = spot(px, r, c, (150, 255, 220), x, y - 1.2, 2.2, 1.2)
        out = spot(out, r, c, (150, 160, 175), x, y, 4.6, 1.0)
        for k in (-1, 0, 1):
            out = spot(out, r, c, (255, 200, 0), x + k * 2.6, y + 0.3, 0.8, 0.6, 0.6 + 0.4 * math.sin(t * 5 + k * 2))
        return mix(px, out, show)
    return key


def fish(px, r, c, col, x, y, face, big=1.0):
    px = spot(px, r, c, col, x, y, 2.0 * big, 0.9 * big)
    px = spot(px, r, c, col, x - face * 2.4 * big, y, 0.9 * big, 1.2 * big)
    return spot(px, r, c, (0, 0, 0), x + face * 1.0 * big, y - 0.2, 0.6, 0.5)


@scene
def aquarium(t):        # little fish swimming both ways past swaying weed
    def key(r, c):
        px = (0, 70 - r * 9, 160 - r * 18) if r < 5 else (170, 130, 60)
        for x in (3.0, 9.0, 18.0):
            px = lay(px, (20, 200, 60), line(r, c, x, 5.0, x + 1.2 * math.sin(t * 1.3 + x), 2.0, 0.45))
        for k, col in enumerate((ORG, YEL, PNK, (255, 60, 30))):
            face = 1 if k % 2 == 0 else -1
            x = (t * (1.4 + 0.35 * k) + k * 9.0) % 34 - 6
            px = fish(px, r, c, col, x if face > 0 else 21 - x, 0.7 + k * 1.1 + 0.3 * math.sin(t * 1.7 + k), face)
        return px
    return key


def shark(t):           # a shark cruises through and the little fish scatter
    ph = t % 10.0
    x = -8 + 38 * ph / 10.0
    show = there(ph, 10.0)

    def key(r, c):
        px = (0, 40, 100)
        flee = smooth((x - 2.0) / 8.0)
        out = fish(px, r, c, ORG, 13.0 + 14 * flee, 1.0, 1, 0.7)
        out = fish(out, r, c, YEL, 15.0 + 14 * flee, 4.4, 1, 0.7)
        out = spot(out, r, c, (140, 155, 170), x, 3.0, 5.6, 1.5)
        out = lay(out, (140, 155, 170), max(line(r, c, x - 0.5, 2.0, x - 2.5, 0.2, 0.7), line(r, c, x - 5.0, 3.0, x - 7.5, 1.0, 0.7), line(r, c, x - 5.0, 3.0, x - 7.5, 5.0, 0.6)))
        out = spot(out, r, c, W, x + 2.2, 3.9, 2.4, 0.5)
        out = spot(out, r, c, (0, 0, 0), x + 3.0, 2.4, 0.7, 0.5)
        return mix(px, out, show)
    return key


@scene
def fireplace(t):       # a crackling fire over two logs
    def key(r, c):
        lick = 2.6 + 1.1 * math.sin(c * 0.9 + t * 3.1) + 0.8 * math.sin(c * 1.7 - t * 4.3)
        edge = max(0.2, 1 - abs(c - 10.5) / 12.0)
        h = (r - 5.0 + lick * edge * 1.7) / 2.0
        px = lay((18, 2, 0), (200, 20, 0), smooth(h + 0.3))
        px = lay(px, (255, 110, 0), smooth(h - 0.5))
        px = lay(px, (255, 230, 60), smooth(h - 1.4))
        px = lay(px, (110, 50, 10), line(r, c, 4.0, 5.0, 14.0, 4.4, 0.45))
        return lay(px, (80, 35, 8), line(r, c, 17.0, 5.0, 8.0, 4.4, 0.45))
    return key


def logs_glow(t):       # the fire burned down to glowing coals
    def key(r, c):
        glow = swing(t + rnd(c * 11 + r) * 5.0, 3.5 + 2 * rnd(c + r * 7))
        px = (14, 2, 0)
        if r >= 3:
            px = mix((90, 8, 0), (255, 120, 0), glow * (0.5 + 0.5 * (r - 3) / 2))
        return px
    return key


@scene
def space(t):           # stars drift by while a ringed planet and its moon turn
    def key(r, c):
        px = (4, 0, 18)
        x = (c + t * (0.6 + 1.2 * rnd(r + 3))) % 22
        for k in range(2):
            sx = rnd(r * 5 + k) * 22
            px = lay(px, W, max(0.0, 1 - abs(x - sx) / 1.2) * 0.7)
        px = spot(px, r, c, (255, 130, 30), 10.5, 2.5, 4.0, 2.4)
        px = spot(px, r, c, (190, 60, 10), 10.5, 3.2, 3.6, 0.6)
        px = lay(px, (210, 190, 255), line(r, c, 4.0, 3.8, 17.0, 1.2, 0.35) * 0.9)
        a = t * 1.1
        return spot(px, r, c, (170, 230, 255), 10.5 + 8.5 * math.cos(a), 2.5 + 2.0 * math.sin(a), 1.3, 0.9)
    return key


def shooting(t):        # shooting stars streaking across the night
    def key(r, c):
        px = (2, 2, 16)
        for k in range(3):
            q = (t / 3.0 + k / 3.0) % 1.0
            n = int(t / 3.0 + k / 3.0) * 3 + k
            x, y = rnd(n + 2) * 8 + q * 16, rnd(n + 8) * 2 + q * 3.5
            px = lay(px, (150, 190, 255), line(r, c, x - 4.0, y - 0.9, x, y, 0.35) * bump(q) * 0.8)
            px = spot(px, r, c, W, x, y, 1.3, 0.9, bump(q))
        return px
    return key


def blackhole(t):       # a black hole with a spinning ring of light
    def key(r, c):
        rad = math.hypot((c - 10.5) / 2.0, r - 2.5)
        ang = math.atan2(r - 2.5, (c - 10.5) / 2.0)
        arm = 0.5 + 0.5 * math.sin(2 * ang + rad * 1.8 + t * 2.6)
        px = mix((10, 0, 24), mix((120, 0, 200), (255, 150, 30), smooth(2.6 - rad)), arm * smooth((5.0 - rad) / 3.0))
        return lay(px, (0, 0, 0), smooth((1.4 - rad) * 1.5))
    return key


def lava(bg, hot, cool):    # slow blobs that rise, sink, merge and split
    def act(t):
        def key(r, c):
            field = 0.0
            for k in range(5):
                x = 2.0 + k * 4.4 + 2.0 * math.sin(t * 0.23 + k * 2.0)
                y = 2.5 + 2.8 * math.sin(t * (0.35 + 0.07 * k) + k * 1.9)
                field += max(0.0, 1.0 - math.hypot((c - x) / 4.4, (r - y) / 2.2))
            px = mix(bg, cool, smooth((field - 0.15) * 3.0))
            return mix(px, hot, smooth((field - 0.55) * 2.5))
        return key
    return act


@scene
def lavalamp(t):        # red and orange lava
    return lava((50, 0, 60), (255, 190, 0), (255, 30, 20))(t * 0.8)


def paddle(px, r, c, x, y, col):
    return lay(px, col, max(0.0, min(1.0, 1.6 - abs(c - x))) * max(0.0, min(1.0, (1.4 - abs(r - y)) * 1.3)))


def pong_game(left, right, ballcol, bg):
    def act(t):
        def tri(v):
            return abs((v % 2.0) - 1.0)

        def at(s):
            return 2.0 + 17.0 * tri(s / 2.6), 0.2 + 4.6 * tri(s / 1.9 + 0.3)

        bx, by = at(t)

        def key(r, c):
            px = bg
            if c == 10 and r % 2 == 0:
                px = (60, 60, 70)
            px = paddle(px, r, c, 0.6, max(1.0, min(4.0, 2.5 + (by - 2.5) * (1 - bx / 21))), left)
            px = paddle(px, r, c, 20.4, max(1.0, min(4.0, 2.5 + (by - 2.5) * (bx / 21))), right)
            for k in (3, 2, 1):
                tx, ty = at(t - 0.09 * k)
                px = spot(px, r, c, ballcol, tx, ty, 1.4, 0.8, 0.5 - 0.13 * k)
            return spot(px, r, c, ballcol, bx, by, 1.6, 0.9)
        return key
    return act


@scene
def pong(t):            # classic Pong in black and white
    return pong_game(W, W, W, (2, 2, 6))(t)


BRICKS = [(255, 20, 20), (255, 120, 0), (255, 230, 0)]


@scene
def breakout(t):        # the ball bounces up and knocks the coloured bricks out one by one
    ph = t % 16.0
    show = there(ph, 16.0, 1.0)

    def at(s):
        return 1.0 + 19.0 * abs((s / 3.1) % 2.0 - 1.0), 2.4 + 2.0 * abs((s / 0.9) % 2.0 - 1.0)

    bx, by = at(t)

    def key(r, c):
        px = (2, 2, 14)
        if r < 3:
            brick = c // 2
            gone = smooth((ph - 1.0 - 11.0 * rnd(brick * 7 + r * 3)) / 0.8)
            px = lay(px, BRICKS[r], (1 - gone * show) * (1.0 if c % 2 == 0 else 0.8))
        px = spot(px, r, c, W, bx, by, 1.4, 0.8)
        return lay(px, (0, 200, 255), smooth((2.8 - abs(c - bx)) / 1.0) * (1.0 if r == 5 else 0.0))
    return key


def flag(paint):        # a flag with a soft ripple running along it
    def act(t):
        def key(r, c):
            shade = 0.82 + 0.18 * math.sin(c * 0.45 - t * 2.6 + r * 0.25)
            return scale(paint(r, c), shade)
        return key
    return act


def usa_paint(r, c):
    if c <= 8 and r <= 2:
        return W if (c + r) % 2 == 0 and c % 8 != 0 else (0, 20, 160)
    return (220, 0, 10) if r % 2 == 0 else (235, 235, 235)


def mexico_paint(r, c):
    px = (0, 140, 40) if c < 7 else (235, 235, 235) if c < 14 else (220, 0, 20)
    px = spot(px, r, c, (130, 70, 10), 10.3, 2.2, 2.2, 1.4)
    return spot(px, r, c, (20, 120, 30), 10.3, 3.8, 3.0, 0.6)


def palestine_paint(r, c):
    px = (0, 0, 0) if r < 2 else (235, 235, 235) if r < 4 else (0, 150, 40)
    return (220, 0, 10) if c <= 9.0 - 3.4 * abs(r - 2.5) else px


@scene
def flags(t):           # the USA flag (Mexico and Palestine take their turns after it)
    return flag(usa_paint)(t)


def car(px, r, c, col, x, y, t):   # a low racing car facing right
    px = spot(px, r, c, col, x, y, 4.4, 0.8)
    px = spot(px, r, c, col, x - 0.8, y - 0.8, 2.0, 0.8)
    px = lay(px, col, line(r, c, x - 4.0, y - 1.1, x - 3.0, y - 0.2, 0.45))
    for wx in (x - 2.8, x + 2.8):
        px = spot(px, r, c, (15, 15, 15), wx, y + 0.8, 1.2, 0.7)
    return spot(px, r, c, (170, 240, 255), x - 0.4, y - 0.8, 0.9, 0.5)


@scene
def racecar(t):         # a red race car flat out, road lines flying past
    x = 9.0 + 3.0 * math.sin(t * 0.8)

    def key(r, c):
        px = (4, 14, 40) if r < 2 else (34, 34, 40)
        if r == 5:
            px = lay(px, W, smooth(math.sin((c + t * 7.0) * 0.7) * 1.5))
        if r in (1, 2, 3):
            px = lay(px, (150, 160, 190), max(0.0, math.sin((c + t * 9.0) * 0.45 + r * 2.4)) ** 4 * 0.6)
        px = spot(px, r, c, (255, 130, 0), x - 5.4 - 0.5 * math.sin(t * 12), 3.2, 1.6, 0.6)
        return car(px, r, c, (240, 0, 10), x, 3.2, t)
    return key


def race(t):            # three cars fighting for the lead
    def key(r, c):
        px = (34, 34, 40)
        if r in (1, 3):
            px = lay(px, (200, 200, 200), smooth(math.sin((c + t * 6.0) * 0.8) * 2.0 - 0.8) * 0.5)
        for k, col in enumerate(((240, 0, 10), (0, 110, 255), (255, 220, 0))):
            px = car(px, r, c, col, 10.5 + 7.5 * math.sin(t * (0.55 + 0.17 * k) + k * 2.2), 0.9 + 1.9 * k, t)
        return px
    return key


def checkered(t):       # the checkered flag waves at the finish
    def key(r, c):
        u = c / 2.6 - t * 0.9
        v = r / 1.5 + 0.35 * math.sin(c * 0.4 - t * 2.4)
        k = smooth(0.5 + 1.1 * math.sin(math.pi * u) * math.sin(math.pi * v))
        return mix((8, 8, 8), (235, 235, 235), k)
    return key


def cat_face(px, r, c, x, col, eye, shut):
    for side in (-1, 1):
        px = lay(px, col, line(r, c, x + side * 3.4, 0.2, x + side * 2.4, 2.0, 0.8))
    px = spot(px, r, c, col, x, 3.0, 4.6, 2.3)
    for side in (-1, 1):
        px = spot(px, r, c, eye, x + side * 1.9, 2.4, 1.2, 0.25 + 0.7 * (1 - shut))
        px = spot(px, r, c, (0, 0, 0), x + side * 1.9, 2.4, 0.45, 0.8, 1 - shut)
        px = lay(px, W, line(r, c, x + side * 2.0, 4.0, x + side * 6.0, 3.6 + side * 0.1, 0.25) * 0.7)
    return spot(px, r, c, (255, 110, 150), x, 3.6, 0.9, 0.6)


@scene
def cats(t):            # an orange cat looks around and slow-blinks at you
    shut = ease(t % 6.0, 3.4, 5.0, 0.7)
    x = 10.5 + 2.0 * math.sin(t * 0.5)

    def key(r, c):
        return cat_face((20, 8, 46), r, c, x, (255, 125, 10), (140, 255, 60), shut)
    return key


def cat_yarn(t):        # a kitty chases a rolling ball of yarn
    ph = t % 9.0
    x = -2 + 36 * ph / 9.0
    show = there(ph, 9.0)

    def key(r, c):
        px = (30, 14, 40) if r < 5 else (110, 60, 20)
        out = lay(px, (255, 80, 180), line(r, c, x - 8.0, 4.8, x, 4.2, 0.3) * 0.7)
        out = spot(out, r, c, (255, 40, 150), x, 3.8, 2.0, 1.3)
        out = spot(out, r, c, (255, 180, 220), x + 0.8 * math.cos(t * 6), 3.8 + 0.6 * math.sin(t * 6), 0.7, 0.5)
        kx = x - 11.0
        hop = 0.6 * abs(math.sin(t * 5.0))
        out = spot(out, r, c, (235, 235, 235), kx, 3.6 - hop, 3.0, 1.2)
        out = spot(out, r, c, (235, 235, 235), kx + 3.0, 2.4 - hop, 1.8, 1.1)
        for dx in (2.2, 4.0):
            out = lay(out, (235, 235, 235), line(r, c, kx + dx, 0.6 - hop, kx + dx - 0.2, 2.0 - hop, 0.5))
        out = lay(out, (235, 235, 235), line(r, c, kx - 2.8, 3.4 - hop, kx - 4.6, 1.2 + math.sin(t * 4) * 0.6, 0.45))
        return mix(px, out, show)
    return key


def cat_eyes(t):        # two cats watching from the dark
    def key(r, c):
        px = (4, 2, 12)
        for x, col, off in ((5.0, (160, 255, 40), 0.0), (15.5, (255, 190, 0), 2.7)):
            shut = ease((t + off) % 5.5, 4.0, 5.0, 0.45)
            look = 0.6 * math.sin(t * 0.9 + off)
            for side in (-1, 1):
                px = spot(px, r, c, col, x + side * 1.8, 2.5, 1.6, 0.2 + 1.0 * (1 - shut))
                px = spot(px, r, c, (0, 0, 0), x + side * 1.8 + look, 2.5, 0.45, 0.9, 1 - shut)
        return px
    return key


EXTRA.update({
    'pacmangame': [pac_hunt, pac_pellet],
    'mortalkombat': [mk_freeze, mk_dragon],
    'reddead': [rdr_camp, rdr_train],
    'godofwar': [gow_axe, slashes((24, 0, 0), (255, 120, 0), (150, 220, 255))],
    'crash': [crash_boulder, icon((10, 40, 6), TNT, {'a': (230, 10, 0), 'b': W, 'k': (255, 180, 0)})],
    'naruto': [chidori, kurama],
    'spongebob': [jellyfish, patties],
    'rickmorty': [saucer, boom((4, 6, 24), (150, 255, 40), (0, 200, 40), (220, 255, 120))],
    'aquarium': [shark, rise((0, 50, 120), (190, 240, 255), (90, 200, 255))],
    'fireplace': [logs_glow, rise((20, 3, 0), ORG, YEL, RED_)],
    'space': [shooting, blackhole],
    'lavalamp': [lava((0, 10, 60), (255, 60, 200), (120, 0, 255)), lava((0, 24, 30), (220, 255, 60), (0, 200, 90))],
    'pong': [pong_game(RED_, BLU, W, (2, 2, 6)), pong_game(PNK, CYA, YEL, (16, 0, 30))],
    'breakout': [pong_game(RED_, ORG, YEL, (2, 2, 14)), boom((2, 2, 14), RED_, ORG, YEL)],
    'flags': [flag(mexico_paint), flag(palestine_paint)],
    'racecar': [race, checkered],
    'cats': [cat_yarn, cat_eyes, icon((30, 8, 40), PAW, {'a': (255, 170, 200)}, 'slide')],
})
EXTRA['digimon'] += [icon((0, 10, 40), ['..aaaaa..', '.abbbbba.', 'cabdddbac', 'cabdddbac', '.abbbbba.', '..aaaaa..'],
                          {'a': (230, 230, 235), 'b': (60, 60, 80), 'c': (255, 120, 0), 'd': (60, 255, 120)}),
                     beam((4, 8, 30), (255, 120, 0), (255, 240, 180))]


# ---- Apple, Snake, Guitar Hero, northern lights, Halloween, Mario Kart, ocean sunset, Day of the Dead
RAINBOW = [(60, 200, 40), (255, 220, 0), (255, 120, 0), (255, 20, 20), (160, 30, 200), (0, 110, 255)]


@scene
def apple(t):           # the old rainbow apple, bobbing
    y = 0.15 * math.sin(t * 1.5)

    def key(r, c):
        px = (6, 6, 10)
        body = max(dot(r, c, 8.8, 2.8 + y, 4.0, 2.0), dot(r, c, 12.2, 2.8 + y, 4.0, 2.0), dot(r, c, 10.5, 3.8 + y, 4.4, 1.5))
        body *= 1 - dot(r, c, 15.5, 2.8 + y, 2.2, 1.2)                        # the bite
        px = lay(px, RAINBOW[r], body)
        return lay(px, RAINBOW[0], line(r, c, 10.5, 1.0 + y, 12.5, 0.0 + y, 0.55))
    return key


def ipod(t):            # the iPod ads: a black dancer with white earbuds on a colour that slowly changes
    bg = palette([(255, 40, 150), (130, 230, 0), (0, 180, 255), (255, 150, 0)], t / 12.0)
    sway = 1.2 * math.sin(t * 3.0)
    arm = math.sin(t * 3.0)

    def key(r, c):
        k = (0, 0, 0)
        x = 10.5 + sway
        px = spot(bg, r, c, k, x, 0.9, 1.8, 1.0)
        px = lay(px, k, max(line(r, c, x, 1.5, 10.5, 3.4, 0.9), line(r, c, x, 2.0, x - 5.0, 1.5 - 1.3 * arm, 0.5),
                            line(r, c, x, 2.0, x + 5.0, 1.5 + 1.3 * arm, 0.5), line(r, c, 10.5, 3.4, 7.0, 5.0, 0.55), line(r, c, 10.5, 3.4, 14.0, 5.0, 0.55)))
        return lay(px, W, max(line(r, c, x + 0.8, 1.0, x + 1.6 - sway, 3.0, 0.25), dot(r, c, x + 1.0, 1.0, 0.7, 0.6)))
    return key


HELLO = ['a.........a.a.....', 'a.........a.a.....', 'aaa.aaa...a.a.aaa.', 'a.a.a.a...a.a.a.a.', 'a.a.aa....a.a.a.a.', 'a.a..aa...a.a.aaa.']


def hello(t):           # "hello" writes itself from left to right in changing colours
    ph = t % 9.0
    pen = ph / 5.0 * 22
    show = ease(ph, 0.0, 9.0, 0.9)

    def key(r, c):
        px = (4, 4, 8)
        i = c - 2
        if 0 <= i < len(HELLO[0]) and HELLO[r][i] == 'a':
            px = lay(px, palette(RAINBOW, c / 22 - t / 8), smooth((pen - c) / 2.0) * show)
        return px
    return key


@scene
def snake(t):           # Nokia Snake winds across the green screen eating food
    def at(s):
        return (s * 4.0) % 30 - 4, 2.5 + 2.0 * math.sin(s * 1.5)

    def key(r, c):
        px = (60, 110, 10)
        for k in range(12, -1, -1):
            x, y = at(t - k * 0.2)
            px = spot(px, r, c, (6, 20, 0), x, y, 1.5, 0.9)
        return spot(px, r, c, (255, 40, 0), 18.0, 2.5, 1.2, 0.8, 0.5 + 0.5 * math.sin(t * 3.0))
    return key


def snake_grow(t):      # it coils round the edge of the screen, getting longer
    ph = t % 12.0
    head = ph * 6.0
    length = 6 + ph * 2.0
    show = ease(ph, 0.0, 12.0, 1.0)

    def key(r, c):
        px = (60, 110, 10)
        i = RING.get((r, c))
        if i is not None:
            d = (head - i) % len(PERIM)
            px = lay(px, (6, 20, 0), smooth((length - d) / 3.0) * smooth(d / 1.5 + 0.3) * show)
        return spot(px, r, c, (255, 40, 0), 10.5, 2.5, 1.4, 0.9, 0.5 + 0.5 * math.sin(t * 3.0))
    return key


FRETS = [(0, 220, 40), (255, 20, 20), (255, 220, 0), (0, 90, 255), (255, 120, 0)]


def fretboard(speed, star):     # notes sliding down five lanes to the buttons on the bottom row
    def act(t):
        def key(r, c):
            px = (14, 0, 24)
            lane = (c - 3) // 3
            if 0 <= lane < 5:
                x = 4 + lane * 3
                col = (90, 220, 255) if star else FRETS[lane]
                px = (34, 20, 44)
                for k in range(2):
                    y = ((t * speed + rnd(lane * 7 + k) + k * 0.5) % 1.0) * 9 - 2
                    px = spot(px, r, c, col, x, y, 1.7, 0.9)
                if r == 5:
                    px = lay(px, FRETS[lane], 0.75)
            elif star:
                px = lay(px, (0, 150, 255), 0.5 + 0.5 * math.sin(r * 1.3 - t * 4.0))
            return px
        return key
    return act


@scene
def guitarhero(t):      # Guitar Hero: notes coming down the highway
    return fretboard(0.4, False)(t)


@scene
def aurora(t):          # northern lights rippling over dark pines
    def key(r, c):
        px = (2, 4, 20)
        for k, col in enumerate(((0, 255, 120), (0, 190, 255), (160, 40, 255))):
            y = 1.4 + k * 0.5 + 1.1 * math.sin(c * 0.3 + t * (0.5 + 0.15 * k) + k * 2.0)
            px = lay(px, col, max(0.0, 1 - abs(r - y) / 1.7) * (0.55 + 0.45 * math.sin(c * 0.8 - t * 1.2 + k)))
        for x in (2.0, 6.0, 15.0, 19.0):
            px = lay(px, (0, 14, 4), smooth(((r - 3.0) * 1.6 - abs(c - x) + 0.8)))
        return px
    return key


PUMPKIN = ['....g....', '.aaagaaa.', 'aakaaakaa', 'aaaaaaaaa', 'akakkkaka', '.aaaaaaa.']
BAT = ['a.......a', 'aa.a.a.aa', 'aaaaaaaaa', 'aaaaaaaaa', '.a.aaa.a.', '....a....']


@scene
def halloween(t):       # a flickering jack-o-lantern under a purple sky
    glow = 0.75 + 0.25 * math.sin(t * 6.0) * math.sin(t * 2.3)

    def key(r, c):
        px = (30, 0, 50)
        i = c - 6
        if 0 <= i < 9:
            ch = PUMPKIN[r][i]
            px = {'a': (255, 90, 0), 'g': (30, 160, 0), 'k': scale((255, 230, 40), glow), '.': px}[ch]
        return spot(px, r, c, (230, 230, 200), 19.0, 1.0, 2.0, 1.2)
    return key


def tribar(r, c, x, y, col, px):     # a little go-kart seen from the side
    px = spot(px, r, c, col, x, y, 3.0, 0.8)
    px = spot(px, r, c, (240, 200, 160), x - 0.4, y - 1.2, 1.1, 0.7)
    px = spot(px, r, c, col, x - 0.4, y - 1.9, 1.3, 0.6)
    for wx in (x - 2.0, x + 2.0):
        px = spot(px, r, c, (10, 10, 10), wx, y + 0.8, 1.1, 0.7)
    return px


@scene
def mariokart(t):       # Mario and Luigi karting along Rainbow Road
    def key(r, c):
        px = (6, 0, 30)
        if r >= 4:
            px = palette(RAINBOW, c / 14 - t / 3)
        px = tribar(r, c, 6.0 + 3.0 * math.sin(t * 0.9), 3.4, (255, 10, 10), px)
        return tribar(r, c, 15.0 + 3.0 * math.sin(t * 1.3 + 2), 3.4, (20, 220, 30), px)
    return key


def blueshell(t):       # the blue shell hunts down the leader
    ph = t % 7.0
    x = -3 + 20 * smooth(ph / 3.5)
    hit = ph - 3.5
    show = ease(ph, 0.0, 7.0, 0.8)

    def key(r, c):
        px = (30, 30, 36)
        px = lay(px, tribar(r, c, 17.0, 3.4, (255, 10, 10), px), show)
        px = spot(px, r, c, (0, 90, 255), x, 2.4 - 1.2 * bump(ph / 3.5), 2.2, 1.1, 1 - smooth(hit / 0.5))
        px = spot(px, r, c, W, x - 2.2, 2.4 - 1.2 * bump(ph / 3.5), 1.2, 0.7, 1 - smooth(hit / 0.5))
        if hit > 0:
            d = math.hypot((c - 17.0) / 2.0, r - 3.0)
            px = lay(px, (120, 200, 255), smooth((hit * 2.2 - d) / 1.2 + 0.3) * ease(hit, 0.0, 3.5, 0.7))
        return px
    return key


@scene
def sunsetsea(t):       # the sun sinking into a calm ocean
    ph = t % 20.0
    y = 0.8 + 2.0 * (0.5 - 0.5 * math.cos(2 * math.pi * ph / 20.0))

    def key(r, c):
        if r < 3:
            px = [(60, 10, 90), (200, 30, 90), (255, 90, 20)][r]
            return spot(px, r, c, (255, 230, 60), 10.5, y, 3.8, 1.7)
        px = (0, 20 + (5 - r) * 14, 110)
        shine = max(0.0, math.sin(c * 1.4 + r * 2.0 - t * 2.0))
        return lay(px, (255, 150, 30), shine * max(0.0, 1 - abs(c - 10.5) / (3.0 + r - 3)))
    return key


def dolphins(t):        # dolphins leaping at dusk
    def key(r, c):
        px = (80, 20, 80) if r < 4 else (0, 30, 120)
        for k in range(2):
            q = (t / 4.0 + k * 0.45) % 1.0
            x = -4 + 30 * q
            y = 5.5 - 4.2 * math.sin(math.pi * q)
            tilt = -1.2 * math.cos(math.pi * q)
            px = lay(px, (120, 200, 230), line(r, c, x - 2.2, y - tilt * 0.6, x + 2.2, y + tilt * 0.6, 0.7))
            px = spot(px, r, c, (120, 200, 230), x - 0.4, y - 0.9, 0.9, 0.6)
        return px
    return key


SUGAR = ['.aaaaaaa.', 'abbaaabba', 'abkbabkba', 'aaaacaaaa', '.adadada.', '..aaaaa..']


@scene
def muertos(t):         # a sugar skull with spinning flower eyes, marigold petals falling
    spin = palette([(255, 20, 140), (0, 200, 255), (160, 40, 255)], t / 6.0)

    def key(r, c):
        px = (20, 0, 30)
        y = ((t * (0.12 + 0.1 * rnd(c)) + rnd(c * 7)) % 1.0) * 9 - 2
        px = lay(px, (255, 150, 0), max(0.0, 1 - abs(r - y) / 1.1) * (1.0 if rnd(c + 3) > 0.45 else 0.0))
        i = c - 6
        if 0 <= i < 9 and SUGAR[r][i] != '.':
            px = {'a': (240, 235, 220), 'b': spin, 'k': (10, 0, 10), 'c': (255, 20, 80), 'd': (0, 190, 90)}[SUGAR[r][i]]
        return px
    return key


EXTRA.update({
    'apple': [ipod, hello],
    'snake': [snake_grow, icon((60, 110, 10), ['..aaaaa..', '.a.....a.', '.a.aaa.a.', '.a.a...a.', '.a.aaaaa.', '.a.......'], {'a': (6, 20, 0)}, 'slide')],
    'guitarhero': [fretboard(0.5, True), boom((14, 0, 24), FRETS[0], FRETS[2], FRETS[3])],
    'aurora': [waves((2, 4, 20), (0, 255, 120), (0, 160, 255)), rise((2, 6, 24), (0, 255, 140), (150, 60, 255))],
    'halloween': [icon((30, 0, 50), BAT, {'a': (0, 0, 0)}, 'slide'), eyes((8, 0, 16), (255, 130, 0)), icon((10, 20, 4), GHOST, {'a': (235, 240, 255), 'b': (30, 0, 60)})],
    'mariokart': [blueshell, icon((20, 60, 150), STAR, {'a': (255, 220, 0)}, 'slide')],
    'sunsetsea': [dolphins, waves((0, 20, 90), (0, 160, 200), (255, 120, 40))],
    'muertos': [rise((30, 0, 40), (255, 150, 0), (255, 40, 120)), boom((20, 0, 30), (255, 20, 140), (255, 150, 0), (0, 200, 255))],
})


def bands(cols, across=True):      # even stripes: side by side, or top to bottom
    return lambda r, c: cols[c * len(cols) // COLS] if across else cols[r * len(cols) // ROWS]


FR, WH = (220, 0, 15), (235, 235, 235)


def japan_paint(r, c):
    return lay(WH, FR, dot(r, c, 10.5, 2.5, 4.4, 2.2))


def canada_paint(r, c):
    if c < 5 or c > 16:
        return FR
    return lay(WH, FR, max(dot(r, c, 10.5, 2.3, 2.6, 1.7), line(r, c, 10.5, 3.0, 10.5, 5.0, 0.4)))


def uk_paint(r, c):
    px = (0, 20, 130)
    px = lay(px, WH, max(line(r, c, 0, 0, 21, 5, 0.9), line(r, c, 0, 5, 21, 0, 0.9)))
    px = lay(px, FR, max(line(r, c, 0, 0, 21, 5, 0.35), line(r, c, 0, 5, 21, 0, 0.35)))
    if 8 <= c <= 13 or 1 <= r <= 4:
        px = WH
    return FR if 10 <= c <= 11 or 2 <= r <= 3 else px


def brazil_paint(r, c):
    px = lay((0, 150, 40), (255, 215, 0), smooth(1.3 - abs(c - 10.5) / 9.0 - abs(r - 2.5) / 2.7))
    return lay(px, (0, 30, 150), dot(r, c, 10.5, 2.5, 3.0, 1.4))


def jamaica_paint(r, c):
    d = abs(r - 2.5) / 2.5 - abs(c - 10.5) / 10.5          # above 0: top and bottom triangles
    if abs(d) < 0.22:
        return (255, 210, 0)
    return (0, 140, 40) if d > 0 else (0, 0, 0)


def puertorico_paint(r, c):
    px = FR if r in (0, 2, 3, 5) else WH
    if c <= 9.0 - 3.4 * abs(r - 2.5):
        return lay((0, 90, 220), WH, dot(r, c, 2.5, 2.5, 1.4, 0.9))
    return px


MORE_FLAGS = [canada_paint, uk_paint, bands([(0, 30, 150), WH, FR]), bands([(0, 140, 50), WH, FR]),
              bands([(0, 0, 0), FR, (255, 200, 0)], False), bands([(0, 140, 60), WH, (255, 110, 0)]), japan_paint, brazil_paint,
              jamaica_paint, puertorico_paint, bands([(0, 80, 220), (0, 80, 220), (255, 215, 0), (255, 215, 0)], False),
              bands([(255, 215, 0), (255, 215, 0), (255, 215, 0), (0, 40, 150), (0, 40, 150), FR], False)]
EXTRA['flags'] += [flag(paint) for paint in MORE_FLAGS]


# ---- sixteen more to make a hundred
def art(rows, pal, x=0.0, y=0.0, bg=(0, 0, 0)):     # still pixel art placed at column x, row y; soft when between keys
    def key(r, c):
        i, j = c - x, r - y
        lo_i, lo_j = math.floor(i), math.floor(j)
        px = bg
        for jj, wj in ((lo_j, 1 - (j - lo_j)), (lo_j + 1, j - lo_j)):
            for ii, wi in ((lo_i, 1 - (i - lo_i)), (lo_i + 1, i - lo_i)):
                if 0 <= jj < len(rows) and 0 <= ii < len(rows[jj]) and rows[jj][ii] != '.' and wi * wj > 0:
                    px = lay(px, pal[rows[jj][ii]], min(1.0, wi * wj * 1.4))
        return px
    return key


def wet(px, r, c, t, col, many=0.6, speed=1.2):     # falling rain
    if rnd(c + 91) > many:
        return px
    y = ((t * speed * (0.8 + 0.4 * rnd(c)) + rnd(c * 5 + 3)) % 1.0) * 10 - 2
    return lay(px, col, max(0.0, 1 - abs(r - y) / 1.5) * 0.8)


@scene
def callofduty(t):      # night ops: green night vision, a sweeping radar and red enemy dots
    def key(r, c):
        dx, dy = (c - 10.5) / 2.0, r - 2.5
        d = math.hypot(dx, dy)
        a = (math.atan2(dy, dx) - t * 1.4) % (2 * math.pi)
        px = (0, 24, 6)
        px = lay(px, (0, 120, 30), max(0.0, 1 - abs(d - 2.4) / 0.5))
        px = lay(px, (60, 255, 90), max(0.0, a - 4.4) / 1.9 * smooth((3.4 - d) / 1.0))
        for k, (x, y) in enumerate(((6.0, 1.0), (15.0, 4.0), (17.5, 1.0))):
            px = lay(px, (255, 30, 20), dot(r, c, x, y, 1.1, 0.8) * (0.5 + 0.5 * math.sin(t * 2.0 + k * 2)))
        return px
    return key


def airdrop(t):         # a care package floating down on its parachute
    ph = t % 8.0
    y = -2.0 + 6.0 * smooth(ph / 5.5)

    def key(r, c):
        px = (4, 8, 24) if r < 5 else (20, 40, 10)
        out = lay(px, (220, 220, 220), max(dot(r, c, 10.5, y - 1.2, 4.2, 0.9), line(r, c, 7.5, y - 0.8, 9.8, y + 0.6, 0.25), line(r, c, 13.5, y - 0.8, 11.2, y + 0.6, 0.25)))
        out = spot(out, r, c, (180, 130, 30), 10.5, y + 1.1, 2.4, 0.9)
        return mix(px, out, ease(ph, 0.0, 8.0, 0.9))
    return key


PLUMBOB = ['..g..', '.ggg.', 'ggGgg', 'gGggg', '.ggg.', '..g..']


@scene
def sims(t):            # the green plumbob turning above your Sim
    x = 8.0 + 0.6 * math.sin(t * 1.3)
    glow = 0.5 + 0.5 * math.sin(t * 2.0)

    def key(r, c):
        px = (10, 20, 50)
        px = lay(px, (0, 90, 40), dot(r, c, x + 2, 2.5, 6.0, 3.0) * glow)
        i = int(round(c - x))
        if 0 <= i < 5 and PLUMBOB[r][i] != '.':
            px = (30, 255, 60) if PLUMBOB[r][i] == 'g' else (190, 255, 180)
        return px
    return key


def needs(t):           # the need bars draining and filling up again
    def key(r, c):
        level = 0.5 + 0.48 * math.sin(t * 0.8 + r * 1.9)
        px = (20, 24, 40)
        col = mix((255, 30, 20), (40, 230, 50), smooth(level * 1.4 - 0.2))
        return lay(px, col, smooth((level * 20 - (c - 1)) / 1.5) * smooth((c - 0.2) / 0.8) * (0.9 if r % 2 == 0 else 0.25))
    return key


@scene
def darksouls(t):       # resting at the bonfire: a coiled sword in flickering flames
    flick = math.sin(t * 5.0) * 0.5 + math.sin(t * 3.3) * 0.5

    def key(r, c):
        px = (6, 4, 8)
        px = spot(px, r, c, (170, 40, 0), 10.5, 4.6, 5.0 + 0.6 * flick, 2.2 + 0.4 * flick)
        px = spot(px, r, c, (255, 150, 0), 10.5, 5.0, 3.0, 1.6 + 0.4 * flick)
        px = spot(px, r, c, (255, 235, 130), 10.5, 5.3, 1.4, 1.0)
        px = lay(px, (190, 190, 200), line(r, c, 10.5, 0.2, 10.5, 4.2, 0.35))
        return lay(px, (150, 120, 70), line(r, c, 8.8, 1.4, 12.2, 1.4, 0.35))
    return key


def you_died(t):        # the screen sinks into dark red
    ph = t % 8.0
    k = ease(ph, 0.5, 7.5, 2.0)

    def key(r, c):
        px = (10, 8, 8)
        return lay(px, (200, 0, 0), k * smooth((2.0 - abs(r - 2.5)) * 0.8) * smooth((11.0 - abs(c - 10.5)) / 4.0))
    return key


LEAFART = ['....a....', '..aaaaa..', '.aaawaaa.', '..aaaaa..', '...aaa...', '....a....']


@scene
def animalcrossing(t):  # the island: a bobbing leaf, sea, sand and a drifting butterfly
    y = 0.2 * math.sin(t * 2.0)
    leaf = art(LEAFART, {'a': (60, 220, 60), 'w': (230, 255, 200)}, 6.0, y, (90, 190, 255))

    def key(r, c):
        px = leaf(r, c)
        if r == 5:
            px = mix((240, 210, 120), (0, 120, 220), 0.5 + 0.5 * math.sin(c * 0.6 - t * 1.5))
        bx = (t * 2.6) % 30 - 4
        return spot(px, r, c, (255, 120, 200), bx, 1.5 + math.sin(t * 3.0), 1.2 + 0.5 * math.sin(t * 8.0), 0.8)
    return key


def shake_tree(t):      # shaking the tree so the fruit drops
    ph = t % 7.0
    sway = 0.8 * math.sin(t * 12.0) * ease(ph, 0.5, 2.5, 0.5)

    def key(r, c):
        px = (90, 190, 255) if r < 5 else (60, 170, 50)
        px = lay(px, (130, 80, 30), line(r, c, 10.5, 3.0, 10.5, 5.0, 0.9))
        px = spot(px, r, c, (20, 150, 40), 10.5 + sway, 1.4, 6.0, 1.9)
        for k, x in enumerate((7.0, 10.5, 14.0)):
            fall_ = smooth((ph - 2.0 - k * 0.5) / 1.4)
            px = spot(px, r, c, (255, 60, 40), x + sway * (1 - fall_), 1.6 + 3.4 * fall_, 1.1, 0.8, 1 - smooth((ph - 6.0) / 0.8))
        return px
    return key


CUP = ['..rrrrrr.s.', '.rwwwwwwss.', '.wwkwwkww..', '.wwkwwkww..', '.wwwrrwww..', '..bb..bb...']


@scene
def cuphead(t):         # Cuphead bouncing on an old film reel
    y = 0.3 * math.sin(t * 5.0)
    cup = art(CUP, {'r': (220, 20, 10), 'w': (245, 235, 210), 'k': (10, 10, 10), 's': (0, 190, 255), 'b': (160, 90, 30)}, 5.0 + math.sin(t * 1.4), y, (110, 80, 40))

    def key(r, c):
        return scale(cup(r, c), 0.88 + 0.12 * math.sin(t * 7.0 + r))
    return key


def finger_gun(t):      # firing blue peashots across the screen
    def key(r, c):
        px = (110, 80, 40)
        px = spot(px, r, c, (220, 20, 10), 2.0, 2.0, 2.0, 1.2)
        px = spot(px, r, c, (245, 235, 210), 2.0, 3.2, 1.8, 1.2)
        for k in range(3):
            x = 3.0 + ((t * 9.0 + k * 7.0) % 21)
            px = spot(px, r, c, (60, 220, 255), x, 2.6, 1.8, 0.8, smooth((x - 3) / 2.0))
        return px
    return key


@scene
def angrybirds(t):      # the red bird is slung across and knocks the pigs' tower over
    ph = t % 9.0
    fly = smooth((ph - 1.2) / 3.0)
    hit = smooth((ph - 4.0) / 1.0)
    show = ease(ph, 0.0, 9.0, 0.9)

    def key(r, c):
        px = (60, 150, 255) if r < 5 else (60, 170, 30)
        out = lay(px, (130, 80, 30), line(r, c, 2.0, 3.0, 2.0, 5.0, 0.6))
        for k, (x, y) in enumerate(((16.0, 4.0), (19.0, 4.0), (17.5, 2.4))):
            out = spot(out, r, c, (110, 220, 30), x + hit * (2 + k), y - hit * (3 - k), 2.0, 1.0, 1 - 0.8 * hit)
        bx, by = 2.0 + 14.0 * fly, 2.6 - 2.6 * bump(fly) + 1.2 * fly
        out = spot(out, r, c, (230, 20, 10), bx, by, 2.0, 1.2, 1 - hit)
        out = spot(out, r, c, (255, 220, 0), bx + 1.4, by + 0.2, 0.8, 0.5, 1 - hit)
        out = spot(out, r, c, (255, 240, 200), 17.0, 3.0, 2.0 + 5.0 * hit, 1.0 + 2.0 * hit, bump((ph - 4.0) / 1.8))
        return mix(px, out, show)
    return key


STRAWHAT = ['....yyyyy....', '...yyyyyyy...', '...rrrrrrr...', 'yyyyyyyyyyyyy', '...k.....k...', '.............']
JOLLY = ['..wwwwwww..', '.wkkwwwkkw.', '.wkkwwwkkw.', '..wwwkwww..', 'w..wwwww..w', '.ww.....ww.']


@scene
def onepiece(t):        # Luffy's straw hat bobbing on the Grand Line
    y = 0.25 * math.sin(t * 1.6)
    hat = art(STRAWHAT, {'y': (255, 200, 40), 'r': (220, 10, 10), 'k': (255, 180, 130)}, 4.5, y)

    def key(r, c):
        sea = (0, 80 + 40 * math.sin(c * 0.7 - t * 2.0), 200) if r >= 4 else (80, 170, 255)
        px = hat(r, c)
        return px if max(px) > 40 else mix(sea, px, max(px) / 60)
    return key


def jollyroger(t):      # the pirate flag flapping
    skull = art(JOLLY, {'w': (240, 240, 240), 'k': (0, 0, 0)}, 5.5, 0.15 * math.sin(t * 2.0), (14, 14, 20))
    return lambda r, c: scale(skull(r, c), 0.8 + 0.2 * math.sin(c * 0.5 - t * 3.0))


@scene
def demonslayer(t):     # Water Breathing: a blue wave follows the blade
    def key(r, c):
        px = (4, 6, 20)
        head = (t * 7.0) % 34 - 4
        y = 2.5 + 1.8 * math.sin(c * 0.35 + t)
        trail = smooth((head - c) / 2.0 + 0.3) * smooth((c - head + 14) / 6.0)
        px = lay(px, (0, 120, 255), max(0.0, 1 - abs(r - y) / 2.0) * trail)
        px = lay(px, (230, 250, 255), max(0.0, 1 - abs(r - y - 0.8 * math.sin(c * 1.3 - t * 4)) / 0.8) * trail)
        return spot(px, r, c, W, head, 2.5 + 1.8 * math.sin(head * 0.35 + t), 1.6, 0.9)
    return key


def checker_haori(t):   # Tanjiro's green and black check
    def key(r, c):
        k = smooth(0.5 + 1.4 * math.sin(math.pi * (c - t * 2.0) / 3.0) * math.sin(math.pi * (r + 0.5) / 2.0))
        return mix((6, 10, 6), (20, 190, 110), k)
    return key


HOMER = ['....h.h....', '...yyyyy...', '..ywwywwy..', '..ywkywky..', '..ybbbbby..', '..pbbbbbp..']
DONUT = ['..ppppp..', '.ppwppbp.', 'ppp...ppp', 'ddd...ddd', '.ddddddd.', '..ddddd..']


@scene
def simpsons(t):        # Homer peeking out against the cloudy blue sky
    y = 0.3 * max(0.0, math.sin(t * 1.5))
    homer = art(HOMER, {'h': (60, 40, 10), 'y': (255, 215, 0), 'w': W, 'k': (0, 0, 0), 'b': (170, 120, 60), 'p': W}, 5.5, y)

    def key(r, c):
        sky = lay((60, 160, 255), W, max(dot(r, c, (t * 1.2) % 28 - 3, 1.0, 3.0, 1.0), dot(r, c, (t * 1.2 + 13) % 28 - 3, 3.0, 3.4, 1.0)))
        px = homer(r, c)
        return px if max(px) > 60 else mix(sky, px, max(px) / 90)
    return key


def donut(t):           # a pink sprinkled donut rolling by
    ph = t % 8.0
    x = -9 + 31 * ph / 8.0
    return art(DONUT, {'p': (255, 70, 180), 'w': W, 'b': (0, 200, 255), 'd': (200, 130, 40)}, x, 0.0, (60, 160, 255))


XMAS = [(255, 30, 30), (255, 220, 0), (30, 220, 60), (40, 110, 255), (255, 60, 200)]


@scene
def strangerthings(t):  # the wall of Christmas lights spelling out a message
    seq = (12, 3, 17, 8, 1, 14, 6)

    def key(r, c):
        px = (24, 10, 4)
        if r in (1, 2, 3, 4) and c % 2 == r % 2:
            col = XMAS[(r * 3 + c) % 5]
            k = int(t / 1.2)
            into = t / 1.2 - k
            lit = bump(into) if (c // 1) == seq[k % len(seq)] and r == 1 + k % 4 else 0.0
            px = mix(px, col, 0.28 + 0.72 * lit)
        return px
    return key


def upside_down(t):     # the Upside Down: drifting spores in the red-blue dark
    def key(r, c):
        px = mix((40, 0, 10), (0, 8, 40), 0.5 + 0.5 * math.sin(c * 0.3 + t * 0.7))
        for k in range(2):
            y = ((t * 0.15 + rnd(c * 3 + k)) % 1.0) * 9 - 1.5
            px = lay(px, (170, 190, 200), max(0.0, 1 - abs(r - y)) * (0.8 if rnd(c + k * 31) > 0.6 else 0.0))
        return px
    return key


GB = [(15, 56, 15), (48, 98, 48), (139, 172, 15), (180, 210, 40)]


@scene
def gameboy(t):         # a little hero walking across the green Game Boy screen
    x = (t * 3.0) % 28 - 4
    legs = math.sin(t * 8.0)

    def key(r, c):
        px = GB[3] if r < 4 else GB[1]
        px = spot(px, r, c, GB[2], (c // 6) * 6 + 3, 4.0, 3.0, 1.2)
        px = spot(px, r, c, GB[0], x, 1.4, 1.6, 1.0)
        px = spot(px, r, c, GB[0], x, 2.8, 1.8, 0.9)
        return lay(px, GB[0], max(line(r, c, x, 3.0, x - 1.4 * legs, 4.2, 0.4), line(r, c, x, 3.0, x + 1.4 * legs, 4.2, 0.4)))
    return key


def gb_boot(t):         # the logo sliding down at start-up
    ph = t % 6.0
    y = -2.0 + 4.0 * smooth(ph / 3.0)

    def key(r, c):
        px = GB[3]
        bar = smooth((7.0 - abs(c - 10.5)) / 1.0) * max(0.0, min(1.0, (1.2 - abs(r - y)) * 1.4)) * ease(ph, 0.0, 6.0, 0.8)
        return lay(px, GB[0], bar * (1.0 if c % 3 else 0.35))
    return key


PET = ['..kkkkk..', '.kkkkkkk.', 'kkwkkkwkk', 'kkkkkkkkk', '.kkwwwkk.', '..k...k..']


@scene
def tamagotchi(t):      # your digital pet hopping about in its egg-shaped screen
    x = 6.0 + 4.0 * math.sin(t * 0.9)
    return art(PET, {'k': (20, 40, 30), 'w': (230, 250, 220)}, x, -0.35 * abs(math.sin(t * 4.0)), (170, 200, 150))


def pet_love(t):        # feeding time: hearts float up
    def key(r, c):
        px = (255, 190, 220)
        for k in range(3):
            q = (t / 3.0 + k / 3.0) % 1.0
            x, y = 4.0 + 6.5 * k, 5.5 - 7.0 * q
            px = lay(px, (230, 0, 60), max(dot(r, c, x - 0.9, y - 0.3, 1.2, 0.9), dot(r, c, x + 0.9, y - 0.3, 1.2, 0.9), dot(r, c, x, y + 0.5, 1.1, 0.9)) * bump(q))
        return px
    return key


@scene
def blockbuster(t):     # Blockbuster night: the torn ticket sign, blue and yellow
    shine = (t * 6.0) % 34 - 6

    def key(r, c):
        px = (0, 20, 150)
        sign = max(0.0, min(1.0, (2.2 - abs(r - 2.5)) * 1.5)) * smooth((9.0 - abs(c - 10.5)) / 1.0)
        sign *= 1 - dot(r, c, 19.5, 2.5, 2.0, 0.9)
        px = lay(px, (255, 205, 0), sign)
        px = lay(px, (0, 20, 150), smooth((7.0 - abs(c - 10.0)) / 1.0) * max(0.0, min(1.0, (0.8 - abs(r - 2.5)) * 2.0)) * (1.0 if c % 2 else 0.5))
        return lay(px, W, max(0.0, 1 - abs(c + r - shine) / 2.0) * sign * 0.7)
    return key


def vhs(t):             # a tape rewinding with tracking lines
    def key(r, c):
        px = (12, 12, 20)
        for x in (6.0, 15.0):
            d = math.hypot((c - x) / 2.0, r - 2.5)
            a = math.atan2(r - 2.5, (c - x) / 2.0) + t * 3.0
            px = lay(px, (220, 220, 230), smooth((2.4 - d) * 1.5) * smooth((d - 0.6) * 2.0) * (0.35 + 0.65 * smooth(math.sin(3 * a) * 2)))
        band = ((t * 0.5) % 1.0) * 9 - 1.5
        return lay(px, (0, 200, 255), max(0.0, 1 - abs(r - band)) * 0.5)
    return key


@scene
def thunderstorm(t):    # dark clouds, steady rain and soft glowing lightning (no hard flashes)
    q = (t % 5.0) / 2.5
    x = 3 + 15 * rnd(int(t // 5.0) + 4)

    def key(r, c):
        px = (10, 12, 30)
        px = lay(px, (50, 55, 80), max(dot(r, c, 5 + math.sin(t * 0.3) * 2, 0.4, 7.0, 1.4), dot(r, c, 16 - math.sin(t * 0.3) * 2, 0.2, 7.0, 1.5)))
        px = wet(px, r, c, t, (70, 150, 255), 0.7)
        px = lay(px, (150, 130, 255), dot(r, c, x, 0.5, 7.0, 3.0) * bump(q) * 0.55)
        bolt = max(line(r, c, x, 0.5, x - 1.5, 2.5, 0.35), line(r, c, x - 1.5, 2.5, x + 0.5, 2.8, 0.35), line(r, c, x + 0.5, 2.8, x - 1.0, 5.0, 0.35))
        return lay(px, (255, 255, 210), bolt * bump(q))
    return key


def puddles(t):         # rain rings spreading in puddles
    def key(r, c):
        px = (6, 14, 36)
        for k in range(4):
            q = (t / 2.2 + k / 4.0) % 1.0
            n = int(t / 2.2 + k / 4.0) * 4 + k
            d = math.hypot((c - 2 - 17 * rnd(n + 3)) / 2.0, r - 1 - 3 * rnd(n + 11))
            px = lay(px, (110, 190, 255), max(0.0, 1 - abs(d - q * 2.6) / 0.8) * bump(q))
        return px
    return key


@scene
def dragon(t):          # a dragon's head breathing fire across the keyboard
    ph = t % 8.0
    fire = ease(ph, 1.5, 7.0, 1.2)

    def key(r, c):
        px = (12, 4, 20)
        px = spot(px, r, c, (20, 160, 60), 3.0, 2.2, 4.0, 1.8)
        px = spot(px, r, c, (20, 160, 60), 6.0, 2.0 - 0.3 * fire, 2.4, 0.8)
        px = spot(px, r, c, (20, 160, 60), 5.6, 3.6 + 0.5 * fire, 2.4, 0.7)
        px = lay(px, (220, 200, 120), line(r, c, 2.0, 1.2, 0.2, 0.0, 0.5))
        px = spot(px, r, c, (255, 230, 0), 3.6, 1.6, 0.9, 0.7)
        reach = smooth((ph - 1.5) / 2.0)
        spread = 0.5 + (c - 8) * 0.17
        flame = fire * smooth((c - 6.5) / 2.0) * smooth((8 + 14 * reach - c) / 3.0) * smooth((spread - abs(r - 2.8 - 0.4 * math.sin(c * 0.8 - t * 8))) * 1.2)
        return lay(px, mix((255, 240, 90), (230, 30, 0), min(1.0, (c - 7) / 12 if c > 7 else 0)), flame)
    return key


def dragon_eye(t):      # one huge slit eye slowly opening
    open_ = ease(t % 7.0, 0.5, 6.5, 1.6)

    def key(r, c):
        px = (10, 30, 14) if (r + c // 2) % 2 else (16, 44, 20)
        iris = dot(r, c, 10.5, 2.5, 8.0, 0.3 + 1.9 * open_)
        px = lay(px, (255, 160, 0), iris)
        return lay(px, (0, 0, 0), dot(r, c, 10.5 + math.sin(t) * 1.5, 2.5, 0.9, 0.1 + 1.8 * open_) * iris)
    return key


@scene
def rainycity(t):       # city lights at night through the rain, a car sliding past
    def key(r, c):
        px = (8, 6, 26)
        tower = int(c // 3)
        top = int(3 * rnd(tower + 21))
        if top <= r < 5:
            px = (22, 20, 40)
            if rnd(c * 11 + r * 7) > 0.55:
                px = mix(px, (255, 200, 90) if rnd(c + r) > 0.4 else (90, 190, 255), 0.5 + 0.4 * math.sin(t * 0.5 + c + r * 3))
        if r == 5:
            x = (t * 4.0) % 34 - 6
            px = spot((14, 14, 20), r, c, (255, 40, 40), x, 5.0, 2.0, 0.8)
            px = spot(px, r, c, (255, 245, 190), x + 3.0, 5.0, 2.0, 0.8)
        return wet(px, r, c, t, (120, 170, 255), 0.45, 0.9)
    return key


EXTRA.update({
    'callofduty': [airdrop, run((0, 24, 6), ((255, 240, 150), 1.0, 11.0, 2.4, 0.6), ((255, 240, 150), 3.0, -9.0, 2.4, 0.6), ((255, 140, 40), 4.5, 13.0, 2.4, 0.6))],
    'sims': [needs, rise((10, 20, 50), (40, 255, 80), (255, 90, 190), (90, 200, 255))],
    'darksouls': [you_died, slashes((8, 6, 10), (200, 210, 230), (255, 150, 0))],
    'animalcrossing': [shake_tree, bounce((90, 190, 255), (255, 60, 40), (255, 220, 0), (60, 220, 60))],
    'cuphead': [finger_gun, icon((110, 80, 40), STAR, {'a': (255, 80, 190)}, 'slide')],
    'angrybirds': [bounce((60, 150, 255), (230, 20, 10), (255, 220, 0), (110, 220, 30)), icon((60, 150, 255), BIRD, {'a': (230, 20, 10)}, 'slide')],
    'onepiece': [jollyroger, charge((20, 60, 160), (220, 40, 20), (255, 220, 180))],
    'demonslayer': [checker_haori, slashes((20, 4, 4), (255, 150, 0), (255, 230, 120))],
    'simpsons': [donut, boom((60, 160, 255), (255, 70, 180), (255, 215, 0), W)],
    'strangerthings': [upside_down, eyes((14, 0, 4), (255, 30, 20))],
    'gameboy': [gb_boot, icon(GB[3], INVADER, {'a': GB[0]}, 'slide')],
    'tamagotchi': [pet_love, icon((170, 200, 150), STAR, {'a': (20, 40, 30)})],
    'blockbuster': [vhs, rise((4, 6, 40), (255, 230, 150), (255, 200, 60))],
    'thunderstorm': [puddles, fall((8, 10, 28), (90, 160, 255), (60, 110, 220))],
    'dragon': [dragon_eye, rise((16, 2, 0), ORG, RED_, YEL)],
    'rainycity': [puddles, waves((10, 4, 28), PNK, CYA, PUR)],
})


def bar(c, x, half):    # 1 inside x +- half along a row, soft at the edges
    return max(0.0, min(1.0, half + 0.5 - abs(c - x)))


GTA6_COLOURS = [(255, 20, 130), (200, 0, 220), (90, 20, 255), (0, 200, 220), (255, 200, 20), (255, 90, 10)]


def roll(colours, at):     # a colour part way along a looping list
    i = int(at)
    return mix(colours[i % len(colours)], colours[(i + 1) % len(colours)], smooth(at - i))


@scene
def gta6(t):            # the GTA VI colours rolling across the whole keyboard
    def key(r, c):
        at = (c * 0.16 + r * 0.28 - t * 0.9) % len(GTA6_COLOURS)
        return roll(GTA6_COLOURS, at)
    return key


def vice_beach(t):      # the sun going down into the ocean off Vice Beach, a palm swaying at each end
    sink = 0.5 - 0.5 * math.cos(t * 0.35)
    sky = [(70, 0, 160), (190, 0, 170), (255, 0, 110), (255, 70, 30)]

    def key(r, c):
        if r < 4:
            d = math.hypot((c - 10.5) / 2.1, r - (2.2 + 1.6 * sink))
            px = lay(sky[r], mix((255, 245, 80), (255, 130, 0), min(1.0, r / 3)), max(0.0, min(1.0, 2.4 - d)))
        else:
            ripple = 0.5 + 0.5 * math.sin(c * 1.3 - t * 2.5 + r * 2.0)
            px = mix((0, 20, 110), (0, 150, 210), ripple * 0.6)
            px = lay(px, (255, 130, 0), bar(c, 10.5, 5.5 - r * 0.6) * (0.35 + 0.65 * ripple))
        for x, d in ((2.5, 1), (18.5, -1)):
            s = 0.4 * math.sin(t * 1.3 + x)
            leaf = max(bar(c, x + s, 2.0) if r == 1 else 0, bar(c, x + s - 2.2, 0.6) if r == 2 else 0,
                       bar(c, x + s + 2.2, 0.6) if r == 2 else 0, bar(c, x + s, 0.6) if r in (0, 2) else 0,
                       bar(c, x + d * 0.3, 0.6) if r >= 3 else 0)
            px = lay(px, (0, 0, 0), leaf)
        return px
    return key


def vice_cops(t):       # a cop car pulls up, the light bar goes red and blue, then it fades away into the night
    ph = t % ACT
    show = ease(ph, 0.0, ACT, 2.0)
    x = 10.5 - 7.0 * (1 - smooth(ph / 2.0))
    swap = 0.5 + 0.5 * math.sin(t * 4.0)        # a slow trade, never a strobe

    def key(r, c):
        px = (8, 0, 24) if r < 5 else (30, 26, 40)
        left = max(0.0, 1 - abs(c - (x - 5)) / 8.0) * swap
        right = max(0.0, 1 - abs(c - (x + 5)) / 8.0) * (1 - swap)
        px = lay(px, (255, 0, 0), left * 0.8)
        px = lay(px, (0, 40, 255), right * 0.8)
        if r == 1:
            px = lay(px, mix((60, 0, 0), (255, 0, 0), swap), bar(c, x - 1.5, 1.0))
            px = lay(px, mix((0, 30, 255), (0, 0, 60), swap), bar(c, x + 1.5, 1.0))
        if r == 2:
            px = lay(px, (235, 235, 245), bar(c, x, 3.0))
            px = lay(px, (40, 120, 170), max(bar(c, x - 1.4, 0.7), bar(c, x + 1.4, 0.7)))
        if r == 3:
            px = lay(px, (235, 235, 245), bar(c, x, 6.0))
            px = lay(px, (15, 15, 20), bar(c, x, 2.0))
            px = lay(px, (255, 255, 170), bar(c, x + 6.0, 0.6))
            px = lay(px, (255, 0, 0), bar(c, x - 6.0, 0.6))
        if r == 4:
            px = lay(px, (0, 0, 0), max(bar(c, x - 3.8, 1.2), bar(c, x + 3.8, 1.2)))
            px = lay(px, (150, 150, 160), max(bar(c, x - 3.8, 0.4), bar(c, x + 3.8, 0.4)))
        return mix((6, 0, 18), px, show)
    return key


EXTRA['gta6'] = [vice_beach, vice_cops]
EXTRA['gta4'] = [liberty, vice_cops]


D20 = ['...a...', '.aaaaa.', 'aaabaaa', 'aabbbaa', '.abbba.', '...a...']
NAT20 = ['aaa..aaa', '..a..a.a', '..a..a.a', 'aaa..a.a', 'a....a.a', 'aaa..aaa']


@scene
def dnd(t):             # Dungeons & Dragons: a d20 tumbles across the table and lands on a natural 20
    ph = t % 12.0
    x = -14 + 14.5 * smooth(ph / 4.0)       # rolls in from off the left edge
    rolled = ease(ph, 4.0, 11.5, 0.8)
    tumble = 1.0 - smooth((ph - 3.0) / 1.2)

    def key(r, c):
        torch = 0.5 + 0.5 * math.sin(t * 3.0 + r)
        px = (24, 4, 8)
        px = lay(px, (255, 120, 0), max(0.0, 1 - min(c, 21 - c) / 4.0) * (0.35 + 0.25 * torch))
        at = c - x - 7
        lo = math.floor(at)
        for i, w in ((lo, 1 - (at - lo)), (lo + 1, at - lo)):    # shared between two columns so it glides
            if 0 <= i < 7 and D20[r][i] != '.':
                face = (255, 255, 255) if D20[r][i] == 'b' else (200, 20, 30)
                if tumble > 0:
                    face = mix(face, (255, 90, 90), tumble * (0.5 + 0.5 * math.sin(t * 3.0 + i + r)))
                px = lay(px, face, w * (1 - rolled))
        i = c - 7
        if 0 <= i < 8 and NAT20[r][i] != '.':
            px = lay(px, (255, 205, 20), rolled)
        return px
    return key


EXTRA['dnd'] = [eyes((12, 0, 0), (255, 190, 0)), beam((10, 4, 28), (255, 80, 0), (255, 240, 150))]


LOOKS = [(0, 0), (-1, 0), (-1, -0.6), (1, 0), (0.2, 0.7), (1, -0.7), (0, 0), (-0.8, 0.5)]


def gaze(t):            # where the eyes are looking: holds a spot, then glides to the next
    i, into = divmod(t, 1.8)
    a, b = LOOKS[int(i) % len(LOOKS)], LOOKS[(int(i) + 1) % len(LOOKS)]
    k = smooth((into - 1.1) / 0.7)
    return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k


def eyeball(px, r, c, t, x, rx, iris):      # one eye: white, coloured iris, black pupil, a glint, and lids that blink
    lx, ly = gaze(t)
    shut = bump((t % 4.3 - 3.2) / 0.7)
    open_ = max(0.0, min(1.0, (2.9 * (1 - shut) - abs(r - 2.5)) / 0.8 + 0.2))
    white = max(0.0, min(1.0, (1.12 - math.hypot((c - x) / rx, (r - 2.5) / 3.1)) * 4))
    ix, iy = x + lx * rx * 0.4, 2.5 + ly * 1.1
    ball = (235, 235, 245)
    ball = lay(ball, iris, max(0.0, min(1.0, (2.6 - math.hypot((c - ix) / 1.1, r - iy)) * 1.4)))
    ball = lay(ball, (0, 0, 0), max(0.0, min(1.0, (1.4 - math.hypot((c - ix) / 1.1, r - iy)) * 1.6)))
    return lay(px, mix((90, 20, 40), ball, open_), white)


@scene
def eyeballs(t):        # a pair of eyes looking around the room and blinking
    def key(r, c):
        px = eyeball((10, 0, 16), r, c, t, 4.5, 4.2, (0, 200, 255))
        return eyeball(px, r, c, t, 16.5, 4.2, (0, 200, 255))
    return key


def big_eye(t):         # one giant green eye staring
    def key(r, c):
        return eyeball((20, 0, 0), r, c, t + 0.9, 10.5, 8.5, (40, 230, 40))
    return key


EXTRA['eyeballs'] = [big_eye, eyes((6, 0, 10), (255, 40, 30))]


def sprite(px, r, c, art, pal, x, y):      # a little picture that glides between keys; '.' is see-through
    u, v = c - x, r - y
    i, j = math.floor(u), math.floor(v)
    for di, wu in ((i, 1 - (u - i)), (i + 1, u - i)):
        for dj, wv in ((j, 1 - (v - j)), (j + 1, v - j)):
            if 0 <= dj < len(art) and 0 <= di < len(art[0]) and art[dj][di] != '.':
                px = lay(px, pal[art[dj][di]], wu * wv)
    return px


BIRDIE = ['.yyw.', 'yyyyoo', '.yyy.']


def flappy_scene(t, sky, pipe, ground):
    gaps = (1.4, 2.6, 2.0, 3.0, 1.8)
    gone = t * 3.0
    at = (gone + 4.0) / 11.0                 # which gap the bird is lining up for
    i = int(at)
    k = smooth((at - i - 0.5) / 0.5)
    y = gaps[i % 5] + (gaps[(i + 1) % 5] - gaps[i % 5]) * k + 0.35 * math.sin(t * 5.0)

    def key(r, c):
        px = sky if r < 5 else ground
        n = int((c + gone) // 11)
        dist = abs((c + gone) % 11 - 5.5)
        if r < 5:
            wall = max(0.0, min(1.0, 1.8 - dist)) * max(0.0, min(1.0, abs(r - gaps[n % 5]) - 0.9))
            px = lay(px, pipe, wall)
        return sprite(px, r, c, BIRDIE, {'y': (255, 220, 0), 'w': (255, 255, 255), 'o': (255, 80, 0)}, 4.0, y - 1.0)
    return key


@scene
def flappybird(t):      # the yellow bird flapping through the green pipes
    return flappy_scene(t * 0.8, (0, 130, 220), (30, 220, 30), (200, 160, 60))


def flappy_night(t):
    return flappy_scene(t, (6, 8, 50), (0, 200, 120), (60, 40, 20))


def flappy_sunset(t):
    return flappy_scene(t, (190, 40, 110), (20, 90, 20), (255, 120, 0))


EXTRA['flappybird'] = [flappy_night, flappy_sunset]


DINO = ['..aaa', '..aea', 'a.aa.', 'aaaa.', '.a.a.']


def dino_scene(t, sky, ink, ground, flyer=False):
    gone = t * 4.0
    ahead = 11.0 - (gone % 11.0)             # how far the next obstacle is from column 0
    near = (ahead - 3.0) % 11.0
    hop = max(0.0, 1.0 - ((near if near < 5.5 else near - 11.0) / 3.5) ** 2)

    def key(r, c):
        px = sky if r < 5 else ground
        if r == 5:
            px = lay(px, ink, 0.25 + 0.25 * math.sin((c + gone) * 1.1))
        d = abs((c - ahead + 5.5) % 11.0 - 5.5)
        tall = r in ((1, 2) if flyer else (3, 4))
        if tall:
            px = lay(px, (230, 80, 0) if flyer else (0, 190, 60), max(0.0, min(1.0, 1.4 - d)))
        if flyer:
            return sprite(px, r, c, DINO, {'a': ink, 'e': (255, 0, 0)}, 2.0, 0.4)      # ducking under: stays low
        return sprite(px, r, c, DINO, {'a': ink, 'e': (255, 0, 0)}, 2.0, -0.2 - 1.8 * hop)
    return key


@scene
def dinorun(t):         # the offline dinosaur jumping the cacti
    return dino_scene(t * 0.8, (235, 225, 200), (30, 30, 30), (150, 110, 60))


def dino_night(t):
    return dino_scene(t, (4, 4, 24), (230, 230, 240), (60, 60, 80))


def dino_flyers(t):
    return dino_scene(t, (250, 120, 40), (25, 10, 30), (110, 50, 20), True)


EXTRA['dinorun'] = [dino_night, dino_flyers]


SPYRO = ['.o...o..', '..pppp..', '..pepppp', 'o.ppppp.', '.pyypp..', '..p..p..']
SPYRO_PAL = {'p': (140, 20, 230), 'o': (255, 130, 0), 'y': (255, 210, 0), 'e': (255, 255, 255)}


@scene
def spyro(t):           # Spyro breathing fire
    ph = t % 7.0
    reach = 14.0 * smooth((ph - 1.5) / 2.0)
    fire = ease(ph, 1.5, 6.5, 0.8)

    def key(r, c):
        px = (0, 40, 30) if r < 5 else (20, 110, 20)
        x = c - 8.5
        if 0 <= x < reach + 1:
            width = 0.6 + x * 0.18
            lick = 0.75 + 0.25 * math.sin(c * 1.3 - t * 5.0 + r)
            flame = mix((255, 240, 80), (255, 40, 0), min(1.0, x / 12.0))
            px = lay(px, flame, fire * lick * max(0.0, min(1.0, width - abs(r - 2.3))) * max(0.0, min(1.0, reach + 1 - x)))
        return sprite(px, r, c, SPYRO, SPYRO_PAL, 1.0, 0.0)
    return key


def spyro_glide(t):     # gliding across the sky
    x = (t * 3.5) % 30.0 - 8.0
    y = 0.2 * math.sin(t * 2.0)

    def key(r, c):
        px = mix((40, 20, 140), (255, 110, 120), r / 5)
        return sprite(px, r, c, SPYRO, SPYRO_PAL, x, y)
    return key


def spyro_gems(t):      # gems twinkling, ready to be charged
    gems = ((2.5, 1.5, (255, 20, 60)), (7.0, 3.5, (0, 230, 80)), (11.5, 1.5, (0, 140, 255)), (16.0, 3.5, (255, 200, 0)), (19.5, 1.5, (220, 0, 255)))

    def key(r, c):
        px = (10, 4, 30)
        for n, (x, y, col) in enumerate(gems):
            shine = 0.65 + 0.35 * math.sin(t * 2.5 + n * 1.3)
            px = lay(px, col, shine * max(0.0, min(1.0, 2.2 - abs(c - x) * 0.8 - abs(r - y))))
        return px
    return key


EXTRA['spyro'] = [spyro_glide, spyro_gems]


FINN = ['w...w.', 'wwwww.', 'wsksk.', 'wwwww.', 'gbbbg.', '.n.n..']
JAKE = ['.yyyy.', 'ykwykw', 'yyyyyy', '.ykky.', 'yyyyyy', '.y..y.']
FJ_PAL = {'w': (255, 255, 255), 's': (255, 170, 110), 'k': (20, 20, 20), 'g': (0, 190, 60), 'b': (0, 110, 255), 'n': (30, 30, 90), 'y': (255, 170, 0)}


def pair(left, right, pal, sky, ground, t, hop=1.0):    # two friends bouncing side by side
    ya = -hop * max(0.0, math.sin(t * 3.0)) * 0.9
    yb = -hop * max(0.0, math.sin(t * 3.0 + math.pi)) * 0.9

    def key(r, c):
        px = sky if r < 5 else ground
        px = sprite(px, r, c, left, pal, 3.0, ya)
        return sprite(px, r, c, right, pal, 13.0, yb)
    return key


@scene
def finnjake(t):        # Finn and Jake bouncing around the grass of Ooo
    return pair(FINN, JAKE, FJ_PAL, (40, 170, 240), (40, 190, 40), t)


def finnjake_sword(t):  # Finn's golden sword swinging across the sky
    def key(r, c):
        px = (60, 20, 110)
        x = (t * 6.0) % 34.0 - 6.0
        px = lay(px, (255, 220, 60), max(0.0, min(1.0, 1.4 - abs(c - x - (5 - r) * 1.2))) if r < 4 else 0.0)
        return lay(px, (150, 90, 30), max(0.0, min(1.0, 2.2 - abs(c - x - 0.5))) if r == 4 else 0.0)
    return key


def finnjake_stretch(t):    # Jake stretching all the way across
    long = 3.0 + 15.0 * (0.5 - 0.5 * math.cos(t * 1.3))

    def key(r, c):
        px = (30, 140, 220) if r < 5 else (40, 190, 40)
        if r in (2, 3):
            px = lay(px, (255, 170, 0), max(0.0, min(1.0, long - c + 1)))
        return sprite(px, r, c, JAKE, FJ_PAL, long - 3.0, 0.0)
    return key


EXTRA['finnjake'] = [finnjake_stretch, finnjake_sword]


MORDECAI = ['.bbbb.', 'bwkwkb', 'bbggbb', '.bggb.', '.wbbw.', '.b..b.']
RIGBY = ['n....n', 'nnnnnn', 'kwkkwk', '.nttn.', '.nttn.', '.n..n.']
MR_PAL = {'b': (0, 120, 255), 'w': (255, 255, 255), 'k': (20, 15, 10), 'g': (120, 120, 130), 'n': (170, 85, 20), 't': (255, 190, 120)}


@scene
def regularshow(t):     # Mordecai and Rigby in the park
    return pair(MORDECAI, RIGBY, MR_PAL, (110, 190, 250), (60, 160, 40), t * 0.8)


def regular_ooh(t):     # OOOOOHHH: the colours swirl around
    cols = [(255, 0, 120), (255, 200, 0), (0, 220, 120), (0, 120, 255), (190, 0, 255)]

    def key(r, c):
        d = math.hypot((c - 10.5) / 2.0, r - 2.5)
        return roll(cols, (d * 0.7 - t * 1.2) % len(cols))
    return key


def regular_cart(t):    # racing the golf cart across the park
    x = (t * 4.0) % 34.0 - 10.0

    def key(r, c):
        px = (110, 190, 250) if r < 4 else (60, 160, 40)
        return car(px, r, c, (240, 240, 245), x, 3.4, t)
    return key


EXTRA['regularshow'] = [regular_cart, regular_ooh]


SPIDEY = ['..rrrrr..', '.rwwrwwr.', '.rwwrwwr.', '.rrrrrrr.', '..rrrrr..', '...rrr...']
SPIDER = ['k..k..k', '.k.k.k.', 'kkrrrkk', '.krrrk.', 'k.krk.k', 'k.....k']


def web(px, r, c, t):
    d = math.hypot((c - 10.5) / 2.2, r - 2.5)
    ring = max(0.0, 1 - abs((d * 1.3 - t * 0.7) % 2.0 - 1.0) * 3.0)
    return lay(px, (200, 200, 230), ring * 0.45)


@scene
def spiderman(t):       # the mask on the web, eyes narrowing
    blink = bump((t % 5.0 - 3.5) / 0.8)

    def key(r, c):
        px = web((10, 20, 110), r, c, t)
        px = sprite(px, r, c, SPIDEY, {'r': (235, 0, 20), 'w': mix((255, 255, 255), (120, 0, 10), blink if r == 1 else 0.0)}, 6.5, 0.0)
        return px
    return key


def spidey_swing(t):    # swinging between buildings on a web line
    ph = (t % 6.0) / 6.0
    x = -2.0 + 25.0 * smooth(ph)
    y = 1.0 + 2.6 * math.sin(math.pi * ph)
    show = ease(t % 6.0, 0.0, 6.0, 0.6)

    def key(r, c):
        px = (30, 10, 70)
        if r >= (2, 4, 3, 1, 4, 2, 3)[(c // 3) % 7]:
            px = (16, 20, 40) if (r + c) % 3 else (150, 120, 40)
        on = line(r, c, 10.5, -1.0, x, y, 0.45)
        px = lay(px, (230, 230, 255), on * show)
        px = spot(px, r, c, (235, 0, 20), x, y, 2.4, 1.1) if show > 0.99 else lay(px, (235, 0, 20), show * max(0.0, 1 - math.hypot((c - x) / 2.0, r - y)))
        return px
    return key


def spidey_logo(t):     # the spider dropping in on its thread
    y = -5.0 + 5.0 * ease(t % 8.0, 0.0, 8.0, 2.0)

    def key(r, c):
        px = web((120, 0, 10), r, c, t)
        px = lay(px, (230, 230, 255), 0.6 if c == 10 and r < y + 1 else 0.0)
        return sprite(px, r, c, SPIDER, {'k': (0, 0, 0), 'r': (0, 40, 255)}, 7.5, y)
    return key


EXTRA['spiderman'] = [spidey_swing, spidey_logo]


GUN = ['.ggggggggg', 'gggggggggg', '.gggggg...', '.nnn.g....', 'nnn.......', 'nnn.......']
GUN_PAL = {'g': (150, 160, 180), 'n': (150, 80, 20)}


def blaster(t, bg, shell, every):       # a pistol kicking back, a soft muzzle glow, the bullet flying off in slow motion
    ph = (t % every) / every
    glow = bump(ph / 0.35)
    kickback = 0.7 * bump(ph / 0.45)
    x = 11.0 + 14.0 * ph

    def key(r, c):
        px = bg
        px = lay(px, (255, 170, 0), glow * max(0.0, 1 - math.hypot((c - 12.0) / 4.0, (r - 1.0) / 2.0)))
        if r == 1:
            px = lay(px, shell, max(0.0, 1 - abs(c - x) / 1.6) * smooth(ph / 0.15) * smooth((1 - ph) / 0.1))
            px = lay(px, (255, 90, 0), max(0.0, 1 - abs(c - x + 2.5) / 2.5) * 0.5 * smooth(ph / 0.3) * smooth((1 - ph) / 0.1))
        return sprite(px, r, c, GUN, GUN_PAL, 1.0 - kickback, 0.0)
    return key


@scene
def gunfire(t):
    return blaster(t, (12, 6, 16), (255, 230, 120), 2.4)


def gun_laser(t):
    return blaster(t + 1.0, (0, 10, 24), (0, 255, 120), 2.8)


def gun_target(t):      # rings of a target, a hit blooming in the middle
    ph = (t % 3.0) / 3.0

    def key(r, c):
        d = math.hypot((c - 10.5) / 2.0, r - 2.5)
        px = (230, 230, 230) if int(d) % 2 else (220, 0, 20)
        if d > 4.0:
            px = (20, 16, 24)
        return lay(px, (255, 200, 0), bump(ph) * max(0.0, 1 - abs(d - 3.0 * ph) / 1.0))
    return key


EXTRA['gunfire'] = [gun_laser, gun_target]


def joker_cards(t):     # playing cards tumbling down: hearts, diamonds and the joker's green ones
    def key(r, c):
        px = (22, 0, 36)
        for n in range(7):
            x = 1.0 + n * 3.2
            y = (t * (1.3 + 0.3 * (n % 3)) + n * 2.7) % 11.0 - 3.0
            card = max(0.0, min(1.0, 1.5 - abs(c - x))) * max(0.0, min(1.0, 1.7 - abs(r - y)))
            px = lay(px, (240, 240, 240), card)
            pip = max(0.0, 1 - abs(c - x) - abs(r - y))
            px = lay(px, ((255, 0, 30), (0, 200, 40), (140, 0, 210))[n % 3], min(1.0, pip * 2))
        return px
    return key


def joker_harley(t):    # Harley's half and half: red and black diamonds sliding past
    def key(r, c):
        a = math.sin((c * 0.5 + r - t * 1.6) * math.pi / 2.5)
        b = math.sin((c * 0.5 - r - t * 1.6) * math.pi / 2.5)
        k = smooth(a * b * 2.5 + 0.5)
        side = smooth((c - 9.0) / 3.0)
        return mix(mix((0, 190, 40), (110, 0, 170), k), mix((255, 0, 40), (20, 0, 8), k), side)
    return key


EXTRA['joker'] = [joker_cards, joker_harley]
LONG = {'gta6': 8.0, 'gta4': 8.0, 'gohan': 14.0, 'piccolo': 14.0, 'android18': 14.0, 'goku': 14.0, 'vegeta': 14.0, 'weed': 36.0, 'dragonball': 24.0, 'eldenring': 18.0, 'fortnite': 18.0, 'runescape': 12.0, 'christmas': 14.0, 'tetris': 20.0, 'windowsxp': 16.0,
        'residentevil': 16.0, 'starwars': 16.0, 'minecraft': 14.0, 'rust': 14.0, 'pokemon': 14.0}


def with_acts(first):               # the theme's own scene, then its extra acts, round and round with a soft fade
    name = first.__name__
    extra = EXTRA.get(name, [])
    if not extra:
        return first
    lead = LONG.get(name, 14.0) / SPEED
    parts = [(lead, first)] + [(ACT, lambda t, a=a: grid(a(t))) for a in extra]
    total = sum(n for n, _ in parts)

    def theme(t):
        at = t % total
        for i, (n, fn) in enumerate(parts):
            if at < n:
                break
            at -= n
        now = fn(at)
        if at < 1.2:
            before_len, before = parts[i - 1]
            return blend(before(before_len + at), now, smooth(at / 1.2))
        return now
    theme.__name__ = name
    return theme


THEMES = [with_acts(f) for f in THEMES + [goku, vegeta, piccolo, gohan, cell, android18, buu,
                                   pacmangame, mortalkombat, reddead, godofwar, crash, naruto, spongebob, rickmorty, aquarium, fireplace, space, lavalamp, pong, breakout, flags, racecar, cats,
                                   apple, snake, guitarhero, aurora, halloween, mariokart, sunsetsea, muertos,
                                   callofduty, sims, darksouls, animalcrossing, cuphead, angrybirds, onepiece, demonslayer,
                                   simpsons, strangerthings, gameboy, tamagotchi, blockbuster, thunderstorm, dragon, rainycity, gta6, dnd, eyeballs, flappybird, dinorun, spyro, finnjake, regularshow, spiderman, gunfire]]


def softer(fn):          # quick-moving themes: average with the frame just before, so nothing snaps on or off
    def theme(t):
        return blend(fn(t - 1 / 12), fn(t), 0.5)
    theme.__name__ = fn.__name__
    return theme


FAST = {'joker', 'finnjake', 'regularshow', 'spiderman', 'gunfire', 'flappybird', 'dinorun', 'spyro', 'eyeballs', 'dnd', 'callofduty', 'sims', 'animalcrossing', 'angrybirds', 'onepiece', 'demonslayer', 'blockbuster', 'thunderstorm', 'dragon', 'rainycity', 'apple', 'guitarhero', 'mariokart', 'halloween', 'pacmangame', 'mortalkombat', 'godofwar', 'crash', 'aquarium', 'fireplace', 'space', 'breakout', 'racecar'}
THEMES = [softer(f) if f.__name__ in FAST else f for f in THEMES]


MIN_SLOT, MAX_SLOT = 1800.0, 3600.0   # each theme lasts a random 30 to 60 minutes


def theme_by_name(name):
    return next((f for f in THEMES if f.__name__ == name), None)


_DAYS = {}


def day_slots(day):      # [(seconds since midnight when the theme starts, theme)] for one day: random order, random 30-60 minute lengths
    if day not in _DAYS:
        import random
        rng = random.Random(day * 131 + 5)
        slots, start, order = [], 0.0, []
        while start < 86400.0:
            if not order:
                order = rng.sample(THEMES, len(THEMES))
                if slots and order[0] is slots[-1][1]:
                    order = order[1:] + order[:1]
            slots.append((start, order.pop(0)))
            start += rng.uniform(MIN_SLOT, MAX_SLOT)
        _DAYS.clear() if len(_DAYS) > 4 else None
        _DAYS[day] = slots
    return _DAYS[day]


def slot_at(wall):       # (theme now, theme before it, seconds since this theme began)
    import datetime as _dt
    now = _dt.datetime.fromtimestamp(wall)
    day, secs = now.date().toordinal(), now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6
    slots = day_slots(day)
    i = max(k for k, (st, _) in enumerate(slots) if st <= secs)
    before = slots[i - 1][1] if i > 0 else day_slots(day - 1)[-1][1]
    return slots[i][1], before, secs - slots[i][0]


def idle(wall):         # the not-gaming look: a random theme for 30-60 minutes, then another, with a 1.5 s fade between
    cur, before, into = slot_at(wall)
    if into < 1.5 and cur is not before:
        return blend(before(wall), cur(wall), smooth(into / 1.5))
    return cur(wall)


def green_rain(t):      # 4:20 variant: green drops falling down the keys
    def key(r, c):
        y = ((t / (1.8 + (c % 5) * 0.25) + rnd(c + 3)) % 1.0) * (ROWS + 4) - 2
        return mix((0, 40, 0), GREEN, max(0.0, 1 - abs(r - y) / 1.6))
    return grid(key)


def green_rings(t):     # 4:20 variant: rings of green spreading from the middle
    return grid(lambda r, c: scale(GREEN, 0.25 + 0.75 * (0.5 + 0.5 * math.sin(2 * math.pi * (math.hypot((c - 10.5) / 2.2, r - 2.5) / 2.2 - t / 1.6)))))


def green_sweep(t):     # 4:20 variant: one bright green band sweeping across, left to right
    return grid(lambda r, c: mix((0, 40, 0), GREEN, bump((t / 1.8 - c / COLS * 0.6) % 1.0)))


GREEN_FIRE = [(0, 30, 0), (0, 200, 0), (150, 255, 40)]
GREEN_PLASMA = [(0, 35, 10), (0, 160, 60), (40, 255, 120), (190, 255, 100)]


def green_matrix(t):    # 4:20 variant: falling green code, bright heads with long fading tails
    def key(r, c):
        v = 0.0
        for k in range(2):
            y = ((t * (0.3 + 0.2 * rnd(c * 2 + k)) + rnd(c * 5 + k * 17)) % 1.0) * (ROWS + 8) - 4
            d = y - r                           # above the head is positive
            v = max(v, (1 - d / 5) ** 1.5 if 0 <= d <= 5 else smooth(1 + d / 2.2) if -2.2 < d < 0 else 0.0)
        return mix(mix((0, 25, 0), GREEN, v), (210, 255, 210), max(0.0, v - 0.85) * 3)
    return grid(key)


def green_fire(t):      # 4:20 variant: green flames licking up from the bottom row
    def key(r, c):
        h = 0.55 + 0.3 * math.sin(2 * math.pi * (c / COLS * 1.7 + t / 3.2)) + 0.2 * math.sin(2 * math.pi * (c / COLS * 3.1 - t / 2.4 + 0.3))
        v = smooth((h * ROWS - (ROWS - 1 - r)) / 3.0 + 0.35)
        return palette_open(GREEN_FIRE, v)
    return grid(key)


def palette_open(stops, x):  # like palette but from the first stop to the last, no loop
    x = max(0.0, min(1.0, x)) * (len(stops) - 1)
    i = min(int(x), len(stops) - 2)
    return mix(stops[i], stops[i + 1], x - i)


def green_vortex(t):    # 4:20 variant: a three-armed green spiral turning around the middle of the keyboard
    def key(r, c):
        dx, dy = (c - (COLS - 1) / 2) / 2.2, r - (ROWS - 1) / 2
        v = 0.5 + 0.5 * math.sin(3 * math.atan2(dy, dx) + math.hypot(dx, dy) * 1.3 - t * 2.2)
        return mix((0, 30, 0), GREEN, v ** 1.5)
    return grid(key)


def green_plasma(t):    # 4:20 variant: slow, swirling clouds of emerald and lime
    def key(r, c):
        v = (math.sin(c * 0.5 + t * 0.9) + math.sin(r * 0.9 - t * 0.7) + math.sin((c + r) * 0.35 + t * 0.6)) / 6 + 0.5
        return palette_open(GREEN_PLASMA, v)
    return grid(key)


def green_beams(t):     # 4:20 variant: two green searchlight beams sweeping up from the bottom
    def key(r, c):
        a = math.atan2((c - (COLS - 1) / 2) / 2.2, 6.5 - r)
        v = max(max(0.0, 1 - abs(a - 0.9 * math.sin(2 * math.pi * t / 6)) / 0.4), max(0.0, 1 - abs(a + 0.9 * math.sin(2 * math.pi * t / 6)) / 0.4))
        return mix((0, 25, 0), GREEN, smooth(v))
    return grid(key)


def green_bounce(t):    # 4:20 variant: a bright green ball bouncing across the keys, leaving a trail
    def key(r, c):
        v = 0.0
        for i in range(6):
            tt = t - i * 0.15
            x = abs(((tt / 5.0) % 2.0) - 1.0) * (COLS - 1)          # back and forth across the keys
            y = (ROWS - 1) - abs(math.sin(math.pi * tt / 2.0)) * (ROWS - 1.5)
            v = max(v, (1 - i / 6) * max(0.0, 1 - math.hypot((c - x) / 2.2, r - y) / 2.4))
        return mix((0, 25, 0), (120, 255, 120), v)
    return grid(key)


BLUNT_ROWS = (3, 4)       # the blunt lies along the A row and the Z row
BLUNT_FROM, BLUNT_TO = 4, 18  # mouth end (left) to lit end (right)


def green_blunt(t):     # 4:20 finale (t = seconds into its slot): a blunt burns from the lit end, the ember pulses with each puff, smoke curls up
    t = min(max(t, 0.0), 20.0)
    burn = min(1.0, t / 12.0)
    front = BLUNT_TO - 11.0 * burn                                  # where the ember is: it eats its way left over 12 s
    puff = t % 4.0
    glow = 0.55 + 0.45 * smooth(puff / 1.2) * (1 - smooth((puff - 1.2) / 1.6))   # a drag: the ember brightens, then settles
    fade = 1.0 - smooth((t - 15.0) / 4.0)                           # the last seconds: it smoulders out
    puffs = []
    for k in range(int(t // 4.0) + 1):                              # smoke leaves after each drag, in three soft clouds
        for j in range(3):
            age = t - (k * 4.0 + 1.2 + j * 0.45)
            if 0 <= age <= 3.6 and (k * 4.0 + 1.2 + j * 0.45) < 19.0:
                puffs.append((front + 0.7 * math.sin(age * 1.7 + k + j) - age * 0.5, 2.4 - age * 1.0, bump(age / 3.6) * (0.75 if j == 0 else 0.55)))

    def key(r, c):
        px = scale(palette_open(GREEN_PLASMA, 0.5 + 0.5 * math.sin(c * 0.4 + r * 0.7 + t * 0.5)), 0.12)      # a faint green haze behind it
        if r in BLUNT_ROWS and BLUNT_FROM <= c <= BLUNT_TO:
            if c < front - 0.5:                                      # the blunt itself: a tan tip, then leafy brown-green
                body = (214, 160, 92) if c <= BLUNT_FROM + 1 else mix((110, 140, 35), (150, 120, 40), 0.5 + 0.5 * math.sin(c * 1.3 + r * 2.0))
                px = body
            d = c - front
            if 0 <= d < 3.2:                                         # ash just behind the ember, falling away
                px = mix(px, (150, 150, 150), 0.55 * (1 - d / 3.2) * fade)
            ember = max(0.0, 1 - abs(d) / 1.7) * glow * fade        # the glowing tip
            px = mix(px, (255, 70, 0), min(1.0, ember * 1.15))
            px = mix(px, (255, 215, 90), max(0.0, ember - 0.7) * 2.5)
        for sx, sy, w in puffs:                                      # smoke
            px = mix(px, (205, 235, 210), w * max(0.0, 1 - math.hypot((c - sx) / 1.9, (r - sy) / 1.1)))
        return px
    return grid(key)


VARIANTS_420 = [green_wave, green_rain, green_rings, green_sweep, green_matrix, green_fire, green_vortex, green_plasma, green_beams, green_bounce, green_blunt]
LOCAL_TIME = {green_blunt}        # these look at the seconds since their own slot began, not since the show began


DIGIT_KEYS = [(1, 5), (1, 3), (1, 11)]        # the 4, 2 and 0 keys


SHOW_420 = 260.0        # 4 minutes 20 seconds
SLOT, FINALE_AT = 15.0, 240.0


def show_420(t, order):  # the 4:20 show, 4 min 20 s: a shuffle of looks (15 s each, 1.5 s fades), then the blunt for the last 20 s; the 4, 2 and 0 keys light in turn
    finale = t >= FINALE_AT
    idx, into = (len(order), t - FINALE_AT) if finale else divmod(t, SLOT)
    idx = int(idx)
    cur = green_blunt if finale else VARIANTS_420[order[idx % len(order)]]
    now = cur(into if cur in LOCAL_TIME else t)
    prev = VARIANTS_420[order[(idx - 1) % len(order)]]
    g = blend(prev(SLOT if prev in LOCAL_TIME else t), now, smooth(into / 1.5)) if into < 1.5 and idx > 0 else now
    out = [list(row) for row in g]
    for i, (r, c) in enumerate(DIGIT_KEYS):
        w = bump(((t % 6.0) - i * 0.9) / 2.4)
        out[r][c] = tuple(max(0, min(255, round(v))) for v in mix(g[r][c], (230, 255, 200), 0.85 * w))
    return out


def show_order(n_looks, slots=16):      # a random order of the looks, no look twice in a row, long enough for the whole show
    import random
    seq = []
    while len(seq) < slots:
        batch = random.sample(range(n_looks), n_looks)
        if seq and batch[0] == seq[-1]:
            batch = batch[1:] + batch[:1]
        seq += batch
    return seq[:slots]


def dim(frame, k):      # brightness 0..1 for whatever the keyboard is showing: a grid, one colour, or nothing
    if isinstance(frame, list):
        return [[tuple(round(v * k) for v in px) for px in row] for row in frame]
    if isinstance(frame, tuple):
        return tuple(round(v * k) for v in frame)
    return frame
