"""Hi-res (32 px) painters for the per-type chest textures. Pure Pillow, no external art: every pixel is computed.

A chest face of w by h model units samples the top-left w*2 by h*2 pixels of its tile (two pixels to a unit), so a tile is painted
for the faces that use it: `rows` says how many rows of the tile a face really shows, so shading that runs top to bottom (a darker
foot, drips from the top) lands on the visible part. Everything is lit from the top left: bevels are light on the top and left
edges and dark on the bottom and right, rivets have a highlight and a shadow, and seams are a dark line with a light line below.
"""
import math

from PIL import Image, ImageDraw

N = 32


def clamp(v): return max(0, min(255, int(v)))
def shade(c, f): return tuple(clamp(x * f) for x in c)
def mix(a, b, t): return tuple(clamp(a[i] * (1 - t) + b[i] * t) for i in range(3))


def smooth(n, cells, rng):
    """Smooth value noise in 0..1: a coarse random grid, interpolated, for broad blotches."""
    g = [[rng.random() for _ in range(cells + 2)] for _ in range(cells + 2)]
    out = [[0.0] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            fx, fy = x * cells / n, y * cells / n
            x0, y0 = int(fx), int(fy)
            tx, ty = fx - x0, fy - y0
            tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
            a = g[y0][x0] * (1 - tx) + g[y0][x0 + 1] * tx
            b = g[y0 + 1][x0] * (1 - tx) + g[y0 + 1][x0 + 1] * tx
            out[y][x] = a * (1 - ty) + b * ty
    return out


def bevel(im, w=2, rows=None):
    """Light the top and left edges, darken the bottom and right ones."""
    px = im.load()
    n = im.width
    rows = rows or n
    for k in range(w):
        f_hi, f_lo = 1.22 - 0.07 * k, 0.74 + 0.07 * k
        for i in range(n):
            if k < rows: px[i, k] = shade(px[i, k], f_hi)
            if rows - 1 - k >= 0: px[i, rows - 1 - k] = shade(px[i, rows - 1 - k], f_lo)
        for j in range(rows):
            px[k, j] = shade(px[k, j], f_hi)
            px[n - 1 - k, j] = shade(px[n - 1 - k, j], f_lo)
    return im


def seam(im, x=None, y=None, rows=None):
    """A panel seam: a dark groove with a light lip below or to the right of it."""
    px = im.load()
    n = im.width
    if x is not None:
        for j in range(rows or n):
            px[x, j] = shade(px[x, j], 0.5)
            if x + 1 < n: px[x + 1, j] = shade(px[x + 1, j], 1.22)
            if x - 1 >= 0: px[x - 1, j] = shade(px[x - 1, j], 0.85)
    if y is not None:
        for i in range(n):
            px[i, y] = shade(px[i, y], 0.5)
            if y + 1 < n: px[i, y + 1] = shade(px[i, y + 1], 1.22)
            if y - 1 >= 0: px[i, y - 1] = shade(px[i, y - 1], 0.85)


def rivet(im, x, y, base):
    """A domed rivet: bright upper left, dark lower right, and a shadow cast down and right."""
    px = im.load()
    n = im.width
    def put(a, b, c):
        if 0 <= a < n and 0 <= b < n: px[a, b] = c
    put(x + 2, y + 2, shade(base, 0.45)); put(x + 1, y + 2, shade(base, 0.6)); put(x + 2, y + 1, shade(base, 0.6))
    put(x, y, shade(base, 1.0)); put(x + 1, y, shade(base, 0.9)); put(x, y + 1, shade(base, 0.85)); put(x + 1, y + 1, shade(base, 0.7))
    put(x - 1, y - 1, shade(base, 0.55)); put(x, y - 1, shade(base, 0.7)); put(x - 1, y, shade(base, 0.7))
    put(x, y, shade(base, 1.45))


def steel(base, rng, rows=N, vseams=(), hseams=(), rivets=(), n=N):
    """Riveted steel plate: broad blotchy tone, fine grain, a darker foot, seams, rivets and a bevelled edge."""
    blot, grain = smooth(n, 4, rng), smooth(n, 12, rng)
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            f = 0.86 + 0.22 * blot[y][x] + 0.10 * (grain[y][x] - 0.5) + 0.05 * (rng.random() - 0.5)
            f *= 1.04 - 0.22 * min(1.0, y / max(1, rows))
            px[x, y] = shade(base, f)
    for sx in vseams: seam(im, x=sx, rows=rows)
    for sy in hseams: seam(im, y=sy)
    for (x, y) in rivets: rivet(im, x, y, base)
    return bevel(im, 2, rows)


def drips(im, rng, colour, rows=N, strength=0.6, count=9):
    """Weathering that has run down from the top: streaks fading out as they fall."""
    px = im.load()
    n = im.width
    for _ in range(count):
        x = rng.randrange(1, n - 1)
        length = rng.randint(rows // 4, int(rows * 0.9))
        for y in range(length):
            a = strength * (1 - y / length) ** 1.4
            for dx, k in ((0, 1.0), (-1, 0.35), (1, 0.35)):
                if 0 <= x + dx < n: px[x + dx, y] = mix(px[x + dx, y], colour, a * k)
    return im


def crust(im, rng, colour, amount=0.05, rows=N):
    """Specks of rust or verdigris, thickest at the foot."""
    px = im.load()
    n = im.width
    for y in range(rows):
        for x in range(n):
            if rng.random() < amount * (0.4 + 1.6 * y / rows):
                px[x, y] = mix(px[x, y], colour, 0.6)
    return im


def brass(base, rng, rows=N, n=N, vseams=(), bolts=(), grooves=()):
    """Brushed brass: a bright sheen band down the left third, fine grain, scratches, a bevelled edge."""
    grain = smooth(n, 10, rng)
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            sheen = math.exp(-((x - 0.3 * n) / (0.17 * n)) ** 2)
            f = 0.78 + 0.34 * sheen + 0.12 * (grain[y][x] - 0.5) + 0.05 * (rng.random() - 0.5)
            f *= 1.03 - 0.16 * min(1.0, y / max(1, rows))
            px[x, y] = shade(base, f)
    for _ in range(n // 2):                                    # scratches
        x, y, ln = rng.randrange(n), rng.randrange(rows), rng.randint(2, 6)
        for i in range(ln):
            if x + i < n: px[x + i, y] = shade(px[x + i, y], 1.18)
    for gy in grooves: seam(im, y=gy)
    for sx in vseams: seam(im, x=sx, rows=rows)
    for (x, y) in bolts: rivet(im, x, y, base)
    return bevel(im, 2, rows)


def hoop(base, rng, rows=8, n=N):
    """A brass strap seen edge on: a thin band with bolts, dark above and below it."""
    im = brass(base, rng, rows=rows, n=n, bolts=[(x, rows // 2 - 1) for x in (3, 11, 19, 27)])
    px = im.load()
    for x in range(n):
        px[x, 0] = shade(px[x, 0], 0.55)
        if rows - 1 < n: px[x, rows - 1] = shade(px[x, rows - 1], 0.5)
    return im


def gem(colour, rng, dark, n=N):
    """A cut stone in a dark setting: faceted, brightest at the top left, with a glint."""
    im = Image.new('RGB', (n, n), dark)
    px = im.load()
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c)
            if d < n * 0.46:
                ang = math.atan2(y - c, x - c)
                facet = 0.78 + 0.22 * math.cos(ang * 4 + 0.6) * (0.5 + d / (n * 0.46) * 0.5)
                f = (1.45 - d / (n * 0.34)) * facet + (0.28 if x < c and y < c else 0)
                px[x, y] = shade(colour, max(0.4, f))
            elif d < n * 0.5:
                px[x, y] = shade(dark, 0.6)
    px[int(c - n * 0.16), int(c - n * 0.18)] = (255, 255, 255)
    px[int(c - n * 0.16) + 1, int(c - n * 0.18)] = mix(colour, (255, 255, 255), 0.7)
    return im


def gauge(face, needle, rim, rng, n=N, angle=-40):
    """A tide gauge: brass bezel, a dial with tick marks, a needle, a pane of glass with a glint."""
    im = brass(rim, rng, n=n)
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((3, 3, n - 4, n - 4), fill=shade(rim, 0.55))
    d.ellipse((5, 5, n - 6, n - 6), fill=face)
    for k in range(9):                                         # ticks round the upper arc
        a = math.radians(200 + k * 17.5)
        d.line((c + math.cos(a) * (c - 8), c + math.sin(a) * (c - 8), c + math.cos(a) * (c - 6), c + math.sin(a) * (c - 6)), fill=shade(face, 0.35))
    a = math.radians(angle - 90)
    d.line((c, c + 2, c + math.cos(a) * (c - 9), c + 2 + math.sin(a) * (c - 9)), fill=needle, width=1)
    d.ellipse((c - 1.5, c + 0.5, c + 1.5, c + 3.5), fill=shade(rim, 0.8))
    d.arc((7, 7, n - 8, n - 8), 200, 250, fill=mix(face, (255, 255, 255), 0.8))
    return im


def porthole(rim, glass, rng, n=N):
    """A ringed porthole: a bolted brass bezel round deep water-coloured glass with a bright reflection."""
    im = brass(rim, rng, n=n)
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((2, 2, n - 3, n - 3), fill=shade(rim, 0.5))
    d.ellipse((4, 4, n - 5, n - 5), fill=shade(rim, 1.0))
    d.ellipse((7, 7, n - 8, n - 8), fill=shade(glass, 0.45))
    d.ellipse((8, 8, n - 9, n - 9), fill=glass)
    for k in range(8):
        a = math.radians(k * 45 + 22)
        rivet(im, int(c + math.cos(a) * (c - 4)) - 1, int(c + math.sin(a) * (c - 4)) - 1, rim)
    d.ellipse((10, 10, 15, 14), fill=mix(glass, (255, 255, 255), 0.55))
    d.arc((9, 9, n - 10, n - 10), 25, 85, fill=shade(glass, 0.6))
    return im


def pearl(base, rng, rows=N, n=N):
    """Pale enamel with a soft sheen, hairline crazing and a bevelled edge."""
    blot = smooth(n, 3, rng)
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            f = 0.90 + 0.14 * blot[y][x] + 0.05 * (rng.random() - 0.5)
            f *= 1.04 - 0.16 * min(1.0, y / max(1, rows))
            sh = math.exp(-((x + y - 0.55 * n) / (0.2 * n)) ** 2) * 0.10
            px[x, y] = mix(shade(base, f), (255, 255, 255), sh)
    for _ in range(4):                                         # crazing
        x, y = rng.randrange(n), rng.randrange(rows)
        for i in range(rng.randint(4, 9)):
            x += rng.choice((-1, 0, 1)); y += 1
            if 0 <= x < n and 0 <= y < rows: px[x, y] = shade(px[x, y], 0.8)
    return bevel(im, 2, rows)


def coral(colour, rng, n=N):
    """A growth: a faceted crystal lit from the top left with a darker foot."""
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            f = 0.7 + 0.5 * (1 - (x + y) / (2 * n)) + 0.12 * math.sin((x - y) * 0.55) + 0.06 * (rng.random() - 0.5)
            px[x, y] = shade(colour, f)
    return bevel(im, 2)


def atlas(tiles, n=N):
    """Four by four tiles, as the models expect."""
    im = Image.new('RGBA', (4 * n, 4 * n), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % 4) * n, (i // 4) * n))
    return im
