"""Tiny pixel-art library for 16x16 block textures. Every pattern wraps, so a texture tiles seamlessly across a wall.

A texture is a 16x16 grid of (r, g, b) tuples. Patterns first produce a *cell map* (an integer id per pixel, one id per brick, scale,
stone...); `render` colours the cells from a ramp and bevels them: a dark edge on the right and bottom of each cell, a light edge on
the left and top. Overlays (speckle, drips, glow, veins...) then draw on the result.
"""
import math
import random

N = 16


# ---- colour ---------------------------------------------------------------------------------------------------------------------

def rgb(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def clamp(c):
    return tuple(max(0, min(255, int(round(v)))) for v in c)


def mixc(a, b, t):
    return clamp(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


def shade(c, f):
    """f below 1 darkens, above 1 lightens toward white."""
    if f <= 1:
        return clamp(tuple(v * f for v in c))
    return mixc(c, (255, 255, 255), min(1.0, f - 1))


class Ramp:
    """Colours from dark to light."""

    def __init__(self, hexes):
        self.c = [rgb(h) for h in hexes]

    def at(self, t):
        t = max(0.0, min(1.0, t))
        x = t * (len(self.c) - 1)
        i = int(x)
        f = x - i
        return mixc(self.c[i], self.c[min(i + 1, len(self.c) - 1)], f)

    def __getitem__(self, i):
        return self.c[max(0, min(len(self.c) - 1, i))]

    def __len__(self):
        return len(self.c)


# ---- canvas ---------------------------------------------------------------------------------------------------------------------

def blank(c):
    return [[c for _ in range(N)] for _ in range(N)]


def put(img, x, y, c):
    img[y % N][x % N] = c


def get(img, x, y):
    return img[y % N][x % N]


def wrap_d2(ax, ay, bx, by):
    dx = abs(ax - bx)
    dx = min(dx, N - dx)
    dy = abs(ay - by)
    dy = min(dy, N - dy)
    return dx * dx + dy * dy


# ---- cell maps (an id per pixel; all wrap) ----------------------------------------------------------------------------------------

def voronoi(sites):
    ids = [[0] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            ids[y][x] = min(range(len(sites)), key=lambda i: wrap_d2(x + .5, y + .5, sites[i][0], sites[i][1]))
    return ids


def jittered(rng, n, jitter):
    """n x n sites on a jittered grid: irregular stones about 16/n pixels across."""
    s = N / n
    return [((i + .5) * s + rng.uniform(-jitter, jitter), (j + .5) * s + rng.uniform(-jitter, jitter)) for j in range(n) for i in range(n)]


def fieldstone(rng, n=4, jitter=1.2):
    return voronoi(jittered(rng, n, jitter))


def bricks(rows=4, bw=8, stagger=True):
    h = N // rows
    ids = [[0] * N for _ in range(N)]
    for y in range(N):
        r = y // h
        off = (bw // 2) * (r % 2) if stagger else 0
        for x in range(N):
            ids[y][x] = r * 100 + ((x + off) % N) // bw
    return ids


def grid(cw, ch):
    return [[(y // ch) * 100 + (x // cw) for x in range(N)] for y in range(N)]


def scales(w=8, rows=4, radius=None):
    """Overlapping fish-scale rows; each row sits over the one below it, so the visible part of a scale is its rounded tip."""
    h = N // rows
    R = radius if radius is not None else w / 2 + .6
    ids = [[-1] * N for _ in range(N)]
    for r in range(rows - 1, -1, -1):
        for k in range(N // w):
            cx = (k + .5) * w + (w / 2 if r % 2 else 0)
            cy = r * h
            for y in range(N):
                for x in range(N):
                    if wrap_d2(x + .5, y + .5, cx, cy) <= R * R:
                        ids[y][x] = r * 100 + k
    for y in range(N):
        for x in range(N):
            if ids[y][x] < 0:
                ids[y][x] = 999
    return ids


def shingles(w=8, rows=4, tip=6.0, lean=0.0):
    """Pointed overlapping plates, tips down: wedge-shaped scales. `lean` sweeps each tip sideways (wind-swept feathers)."""
    h = N // rows
    ids = [[999] * N for _ in range(N)]
    for r in range(rows - 1, -1, -1):
        for k in range(N // w):
            cx = (k + .5) * w + (w / 2 if r % 2 else 0)
            cy = r * h
            for y in range(N):
                for x in range(N):
                    dy = (y + .5 - cy) % N
                    if dy > N / 2:
                        dy -= N
                    if 0 <= dy <= tip:
                        dx = (x + .5 - cx - lean * dy / tip + N / 2) % N - N / 2
                        if abs(dx) <= (w / 2) * (1 - dy / tip) + .5:
                            ids[y][x] = r * 100 + k
    return ids


def triangles(size=4, flip=True):
    """Each size x size square split by a diagonal (alternating direction): sharp crystal facets."""
    ids = [[0] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            cx, cy = x // size, y // size
            lx, ly = x % size, y % size
            diag = (lx + ly >= size) if (cx + cy) % 2 == 0 or not flip else (lx > ly)
            ids[y][x] = (cy * (N // size) + cx) * 2 + (1 if diag else 0)
    return ids


def lattice(a, b, rng=None, jitter=0.0):
    """Voronoi cells on the lattice a*i + b*j, wrapped to the 16x16 torus (hexagonal-ish when b is about half of a across)."""
    sites = []
    for i in range(-2, 5):
        for j in range(-2, 5):
            x = (a[0] * i + b[0] * j) % N
            y = (a[1] * i + b[1] * j) % N
            sites.append((x, y))
    sites = sorted(set(sites))
    if rng and jitter:
        sites = [(x + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter)) for x, y in sites]
    return voronoi(sites)


def hexcells(size=8):
    if size == 8:
        return lattice((8, 0), (4, 8))
    return lattice((4, 0), (2, 4))


def strata(rng, lo=2, hi=4, fault=True):
    ids = [[0] * N for _ in range(N)]
    y, band, bands = 0, 0, []
    while y < N:
        t = min(rng.randint(lo, hi), N - y)
        bands.append((y, y + t))
        y += t
    for yy in range(N):
        for xx in range(N):
            b = next(i for i, (a, z) in enumerate(bands) if a <= yy < z)
            if fault:
                # a diagonal fault: the left side of the line is shifted down by one band-row
                side = 1 if (xx + yy // 2) % N < N // 2 else 0
                b = (b + side) % len(bands)
            ids[yy][xx] = b
    return ids


def tatami():
    ids = [[0] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            qx, qy = x // 8, y // 8
            if (qx + qy) % 2 == 0:
                ids[y][x] = qy * 10 + qx * 3 + (y % 8) // 4
            else:
                ids[y][x] = 50 + qy * 10 + qx * 3 + (x % 8) // 4
    return ids


# ---- rendering -------------------------------------------------------------------------------------------------------------------

def render(ids, ramp, rng, mortar, bevel=True, spread=(0.25, 0.8), hi=1.22, lo=0.8):
    """Colour each cell from the ramp, then bevel. Mortar is a 1px dark edge on the right/bottom of each cell."""
    tones = {}
    for row in ids:
        for v in row:
            if v not in tones:
                tones[v] = rng.uniform(*spread)
    img = blank(ramp.at(0.5))
    for y in range(N):
        for x in range(N):
            v = ids[y][x]
            c = ramp.at(tones[v])
            right = ids[y][(x + 1) % N] != v
            below = ids[(y + 1) % N][x] != v
            left = ids[y][(x - 1) % N] != v
            above = ids[(y - 1) % N][x] != v
            if bevel and (right or below):
                c = mortar if (right and below) or rng.random() < .0 else mixc(c, mortar, .85)
            elif bevel and (left or above):
                c = shade(c, hi)
            img[y][x] = c
    return img


def edge_mask(ids):
    """Pixels that sit on a cell's right/bottom edge (the mortar lines)."""
    m = [[False] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            v = ids[y][x]
            m[y][x] = ids[y][(x + 1) % N] != v or ids[(y + 1) % N][x] != v
    return m


# ---- overlays ---------------------------------------------------------------------------------------------------------------------

def speckle(img, rng, n, colors, only=None):
    for _ in range(n):
        x, y = rng.randrange(N), rng.randrange(N)
        if only and not only[y][x]:
            continue
        put(img, x, y, rng.choice(colors) if isinstance(colors, list) else colors)


def tint(img, color, amount):
    for y in range(N):
        for x in range(N):
            img[y][x] = mixc(img[y][x], color, amount)


def scale_brightness(img, f):
    for y in range(N):
        for x in range(N):
            img[y][x] = shade(img[y][x], f)


def drips(img, rng, color, n, minlen=3, maxlen=8, fade=True):
    for _ in range(n):
        x = rng.randrange(N)
        y0 = rng.randrange(N)
        ln = rng.randint(minlen, maxlen)
        for i in range(ln):
            t = i / max(1, ln - 1)
            c = mixc(color, get(img, x, y0 + i), t * .6) if fade else color
            put(img, x, y0 + i, c)


def line(img, x0, y0, x1, y1, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        put(img, round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), c)


def walk(img, rng, color, n=1, length=10, glow=None, bias=(0, 1)):
    """A meandering line (roots, veins, cracks) that wraps."""
    for _ in range(n):
        x, y = rng.randrange(N), rng.randrange(N)
        for _ in range(length):
            put(img, x, y, color)
            if glow:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if get(img, x + dx, y + dy) != color:
                        put(img, x + dx, y + dy, mixc(get(img, x + dx, y + dy), glow, .35))
            dx = rng.choice([-1, 0, 1]) if rng.random() < .5 else bias[0]
            dy = rng.choice([0, 1]) if rng.random() < .5 else bias[1]
            x, y = x + dx, y + dy


def glow_edges(img, ids, color, strength=1.0, density=1.0, rng=None):
    em = edge_mask(ids)
    for y in range(N):
        for x in range(N):
            if em[y][x] and (rng is None or rng.random() < density):
                img[y][x] = mixc(img[y][x], color, strength)


def sparkle(img, rng, color, n):
    for _ in range(n):
        x, y = rng.randrange(N), rng.randrange(N)
        put(img, x, y, color)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            put(img, x + dx, y + dy, mixc(get(img, x + dx, y + dy), color, .35))


def rivet(img, x, y, base, hi, lo):
    put(img, x, y, base)
    put(img, x - 1, y - 1, hi)
    put(img, x + 1, y + 1, lo)


# ---- geometry (for motifs) ------------------------------------------------------------------------------------------------------

def in_poly(px, py, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def fill_poly(img, pts, c, wrap=False):
    for y in range(N):
        for x in range(N):
            if in_poly(x + .5, y + .5, pts):
                img[y][x] = c


def disc(img, cx, cy, r, c):
    for y in range(N):
        for x in range(N):
            if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                img[y][x] = c


def ring(img, cx, cy, r0, r1, c):
    for y in range(N):
        for x in range(N):
            d2 = (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2
            if r0 * r0 <= d2 <= r1 * r1:
                img[y][x] = c


def rect(img, x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            put(img, x, y, c)


def frame(img, c, w=1):
    for i in range(w):
        for k in range(N):
            put(img, k, i, c)
            put(img, k, N - 1 - i, c)
            put(img, i, k, c)
            put(img, N - 1 - i, k, c)


def bevel_frame(img, hi, lo, w=1):
    for i in range(w):
        for k in range(N - i):
            put(img, k, i, hi)
            put(img, i, k, hi)
        for k in range(i, N):
            put(img, k, N - 1 - i, lo)
            put(img, N - 1 - i, k, lo)


# ---- output -----------------------------------------------------------------------------------------------------------------------

def save(img, path, meta=None):
    from PIL import Image, PngImagePlugin
    im = Image.new('RGB', (N, N))
    im.putdata([img[y][x] for y in range(N) for x in range(N)])
    info = PngImagePlugin.PngInfo()
    for k, v in (meta or {}).items():
        info.add_text(k, v)
    im.save(path, pnginfo=info)


def seam_error(img):
    """How different the wrap-around seams are from ordinary neighbours: a large value means the texture tiles badly."""
    def d(a, b):
        return sum(abs(a[i] - b[i]) for i in range(3))
    inner = sum(d(img[y][x], img[y][x + 1]) for y in range(N) for x in range(N - 1)) / (N * (N - 1))
    seam = sum(d(img[y][N - 1], img[y][0]) for y in range(N)) / N
    return seam / (inner + 1e-9)
