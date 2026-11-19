"""Painters for wooden chests and their fittings (32 px tiles), on top of chest_paint.

A plank face of w by h units shows the top-left 2w by 2h pixels of its tile, so a plank tile is painted as a board running along x:
grain lines, a bright top edge, a dark lower edge, nails near both ends, and a knot or two. Lit from the top left, like the rest.
"""
import math

from PIL import Image, ImageDraw

from chest_paint import N, atlas, bevel, mix, rivet, seam, shade, smooth


LEVELS = (0.68, 0.82, 0.96, 1.10)           # the few tones a clean surface is drawn in (posterised: crisp, no noise)


def clean(base, rng, rows=N, n=N, streaks=2, groove=0, light=1.0):
    """A clean painted surface: a top-lit gradient posterised into four tones, a few deliberate grain strokes, an optional groove every
    `groove` rows, and a crisp edge (light above and left, dark below and right)."""
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        f = 1.08 - 0.30 * min(1.0, y / max(1, rows))
        t = min(LEVELS, key=lambda lv: abs(lv - f))
        for x in range(n):
            px[x, y] = shade(base, t * light)
    for _ in range(streaks):
        ln = rng.randint(6, 14)
        y, x = rng.randrange(1, max(2, rows - 1)), rng.randrange(0, n - ln)
        for i in range(ln):
            px[x + i, y] = shade(px[x + i, y], 0.86)
    if groove:
        for gy in range(groove, rows, groove):
            for x in range(n):
                px[x, gy] = shade(px[x, gy], 0.70)
                if gy + 1 < n:
                    px[x, gy + 1] = shade(px[x, gy + 1], 1.12)
    for x in range(n):
        px[x, 0] = shade(px[x, 0], 1.2)
        if rows - 1 < n:
            px[x, rows - 1] = shade(px[x, rows - 1], 0.74)
    for y in range(min(n, rows)):
        px[0, y] = shade(px[0, y], 1.16)
        px[n - 1, y] = shade(px[n - 1, y], 0.78)
    return im


def brass(base, rng, rows=N, n=N, **_):
    """Clean gold or bronze: a posterised gradient with a bright strip down the left and a crisp edge."""
    im = clean(base, rng, rows=rows, n=n, streaks=0)
    px = im.load()
    for y in range(min(n, rows)):
        for x in (2, 3):
            px[x, y] = shade(px[x, y], 1.14)
    return im


def iron(base, rng, rows=N, n=N, **_):
    """Clean dark metal: the same treatment, a touch more contrast."""
    return brass(base, rng, rows=rows, n=n)


def solid(colour, n=N):
    return Image.new('RGB', (n, n), colour)


def porthole(rim, glass, rng, n=N):
    """A ringed porthole: a gold bezel with bolts round deep water-coloured glass and a bright reflection."""
    im = brass(rim, rng, n=n)
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((2, 2, n - 3, n - 3), fill=shade(rim, 0.6))
    d.ellipse((4, 4, n - 5, n - 5), fill=rim)
    d.ellipse((7, 7, n - 8, n - 8), fill=shade(glass, 0.5))
    d.ellipse((8, 8, n - 9, n - 9), fill=glass)
    for k in range(8):
        a = math.radians(k * 45 + 22)
        x, y = int(c + math.cos(a) * (c - 4)), int(c + math.sin(a) * (c - 4))
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=shade(rim, 1.3))
    d.ellipse((10, 10, 15, 14), fill=mix(glass, (255, 255, 255), 0.55))
    return im


def wood(base, rng, rows=6, n=N, knots=1, nails=True, weather=0.0, vertical=False):
    """One board of wood: rings and grain streaks running along the board, knots, nail heads and bevelled edges."""
    ring = [rng.random() for _ in range(n)]
    sm = [(ring[(i - 1) % n] + ring[i] + ring[(i + 1) % n]) / 3 for i in range(n)]
    dark_line = [0.78 if rng.random() < 0.16 else 1.0 for _ in range(n)]
    wob, fine = smooth(n, 3, rng), smooth(n, 16, rng)
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            v = x if vertical else y
            f = 0.72 + 0.32 * sm[v] + 0.18 * (wob[y][x] - 0.5) + 0.10 * (fine[y][x] - 0.5) + 0.05 * (rng.random() - 0.5)
            px[x, y] = shade(base, f * dark_line[v])
    for _ in range(knots):
        kx, ky = rng.randrange(6, n - 6), rng.randrange(1, max(2, rows - 1))
        for y in range(max(0, ky - 3), min(n, ky + 4)):
            for x in range(max(0, kx - 5), min(n, kx + 6)):
                d = math.hypot((x - kx) / 3.4, (y - ky) / 1.9)
                if d < 1.6:
                    px[x, y] = shade(px[x, y], 0.5 + 0.28 * math.cos(d * 4.2) ** 2)
    if weather:
        for y in range(n):
            for x in range(n):
                px[x, y] = mix(px[x, y], (150, 150, 140), weather * (0.5 + 0.5 * wob[y][x]))
    for x in range(n):                                          # the plank's edge: bright above, dark below
        px[x, 0] = shade(px[x, 0], 1.25)
        if rows - 1 >= 1:
            px[x, rows - 1] = shade(px[x, rows - 1], 0.55)
        if rows - 2 >= 1:
            px[x, rows - 2] = shade(px[x, rows - 2], 0.82)
    if nails:
        for nx in (3, n - 5):
            ny = max(1, rows // 2 - 1)
            for dx, dy, f in ((0, 0, 0.35), (1, 0, 0.5), (0, 1, 0.5), (1, 1, 0.3), (-1, -1, 1.35), (2, 2, 0.5)):
                if 0 <= nx + dx < n and 0 <= ny + dy < n:
                    px[nx + dx, ny + dy] = shade(px[nx + dx, ny + dy], f)
    return im


def verdigris(copper, teal, rng, rows=N, n=N, rivets=()):
    """Copper gone green: blotches of verdigris over bright metal."""
    m = smooth(n, 5, rng)
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            t = max(0.0, min(1.0, (m[y][x] - 0.56) * 3.0))
            f = 0.85 + 0.25 * (rng.random() - 0.5) + 0.12 * math.sin(x * 0.5)
            px[x, y] = shade(mix(copper, teal, t), f * (1.04 - 0.2 * y / max(1, rows)))
    for (x, y) in rivets:
        rivet(im, x, y, copper)
    return bevel(im, 2, rows)


def rope(base, rng, n=N):
    """Twisted rope: diagonal strands with a shadow between each."""
    im = Image.new('RGB', (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            ph = ((x * 2 + y) % 8) / 8.0
            px[x, y] = shade(base, 0.55 + 0.5 * abs(math.sin(ph * math.pi)) + 0.08 * (rng.random() - 0.5))
    return im


def chain(base, rng, n=N):
    """Chain seen from the front: alternating oval links, a dark hole in each."""
    im = Image.new('RGB', (n, n), shade(base, 0.25))
    d = ImageDraw.Draw(im)
    for i in range(0, n, 8):
        d.ellipse((i, 1, i + 9, n - 2), outline=shade(base, 1.1), width=2)
        d.ellipse((i + 4, 4, i + 12, n - 5), outline=shade(base, 0.8), width=2)
    px = im.load()
    for _ in range(n * 3):
        x, y = rng.randrange(n), rng.randrange(n)
        px[x, y] = shade(px[x, y], 0.85 + 0.3 * rng.random())
    return im


def filigree(base, rng, rows=N, n=N):
    """Gold strapwork engraved with a running wave scroll and a dot in each curl."""
    im = brass(base, rng, rows=rows, n=n)
    px = im.load()
    mid = max(2, rows // 2)
    for x in range(1, n - 1):
        y = int(mid + 2.2 * math.sin(x * 0.55))
        if 0 <= y < n:
            px[x, y] = shade(base, 0.45)
        if 0 <= y + 1 < n:
            px[x, y + 1] = shade(base, 1.35)
    for x in range(3, n, 8):
        y = int(mid + 2.2 * math.sin(x * 0.55)) - 3
        if 1 <= y < n - 1:
            px[x, y] = shade(base, 0.4)
    return im


def pearl_ball(n=N):
    """A pearl: a sphere of pale blue-white, brightest at the top left, with a pin-prick of light."""
    im = Image.new('RGB', (n, n), (40, 52, 64))
    px = im.load()
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            if math.hypot(x - c, y - c) < n * 0.48:
                lit = max(0.0, 1.0 - math.hypot(x - c * 0.7, y - c * 0.7) / (n * 0.7))
                px[x, y] = mix((176, 194, 212), (255, 252, 248), lit)
    px[int(c * 0.7), int(c * 0.65)] = (255, 255, 255)
    return im


def scallop(shell, rib, n=N):
    """A scallop shell, hinge at the bottom and ribs fanning up, on a dark ground."""
    im = Image.new('RGB', (n, n), (34, 44, 52))
    d = ImageDraw.Draw(im)
    cx, cy, rad = n / 2, n - 5, n * 0.46
    pts = [(cx, cy)] + [(cx + math.cos(math.radians(a)) * rad, cy - math.sin(math.radians(a)) * rad) for a in range(20, 161, 5)]
    d.polygon(pts, fill=shell, outline=shade(rib, 0.5))
    for a in range(30, 151, 15):
        d.line((cx, cy, cx + math.cos(math.radians(a)) * rad * 0.95, cy - math.sin(math.radians(a)) * rad * 0.95), fill=rib, width=1)
    d.rectangle((cx - 4, cy - 1, cx + 4, cy + 3), fill=shade(shell, 0.7))
    return im


def anchor_plate(rng, n=N, metal=(190, 152, 80), ink=(60, 42, 18)):
    """A brass plate engraved with an anchor."""
    im = brass(metal, rng, n=n)
    d = ImageDraw.Draw(im)
    for off, col in ((1, shade(metal, 1.35)), (0, ink)):
        d.ellipse((n / 2 - 3 + off, 4 + off, n / 2 + 3 + off, 10 + off), outline=col, width=2)
        d.line((n / 2 + off, 10 + off, n / 2 + off, 25 + off), fill=col, width=2)
        d.line((n / 2 - 6 + off, 13 + off, n / 2 + 6 + off, 13 + off), fill=col, width=2)
        d.arc((7 + off, 11 + off, n - 8 + off, 28 + off), 20, 160, fill=col, width=2)
        d.polygon([(6 + off, 19 + off), (11 + off, 22 + off), (7 + off, 25 + off)], fill=col)
        d.polygon([(n - 7 + off, 19 + off), (n - 12 + off, 22 + off), (n - 8 + off, 25 + off)], fill=col)
    return bevel(im, 2)


def compass_plate(rng, n=N, metal=(190, 152, 80), ink=(60, 42, 18), north=(150, 40, 36)):
    """A brass compass rose: a ring and an eight-pointed star, north picked out in red."""
    im = brass(metal, rng, n=n)
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((3, 3, n - 4, n - 4), outline=ink, width=1)
    d.ellipse((6, 6, n - 7, n - 7), outline=shade(metal, 1.3), width=1)
    for k in range(8):
        a = math.radians(k * 45 - 90)
        r_out = c - 5 if k % 2 == 0 else c * 0.55
        w = 0.22 if k % 2 == 0 else 0.18
        tip = (c + math.cos(a) * r_out, c + math.sin(a) * r_out)
        left = (c + math.cos(a - w * 2.2) * 4, c + math.sin(a - w * 2.2) * 4)
        right = (c + math.cos(a + w * 2.2) * 4, c + math.sin(a + w * 2.2) * 4)
        d.polygon([tip, left, right], fill=north if k == 0 else ink)
    d.ellipse((c - 2, c - 2, c + 2, c + 2), fill=shade(metal, 1.4))
    return bevel(im, 2)


def hourglass(frame, sand, top_frac, rng, n=N):
    """A brass-framed hourglass; top_frac is how much of the sand is still in the top bulb."""
    im = brass(frame, rng, n=n)
    px = im.load()
    c = n // 2
    for y in range(6, 26):
        half = (8 * (16 - y) / 10.0) if y < 16 else (8 * (y - 16) / 10.0)
        for x in range(c - 9, c + 9):
            if abs(x - c) <= half + 0.5:
                full = (y >= 6 + (1 - top_frac) * 10) if y < 16 else (y >= 26 - (1 - top_frac) * 10)
                px[x, y] = shade(sand, 0.9 + 0.2 * (x < c)) if full else (36, 56, 64)
    d = ImageDraw.Draw(im)
    d.rectangle((c - 10, 4, c + 10, 5), fill=shade(frame, 0.55))
    d.rectangle((c - 10, 26, c + 10, 27), fill=shade(frame, 0.55))
    return bevel(im, 2)


def keyhole(base, rng, n=N):
    """A dark lock plate with a keyhole."""
    im = iron(base, rng, n=n)
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((c - 4, 8, c + 4, 16), fill=(10, 8, 8))
    d.polygon([(c - 2, 14), (c + 2, 14), (c + 3, 25), (c - 3, 25)], fill=(10, 8, 8))
    return im


def barnacles(im, rng, amount=0.02, rows=N, n=N):
    """Clusters of pale barnacles on a texture, each a bump with a shadow down and to the right."""
    px = im.load()
    for y in range(1, rows - 1):
        for x in range(1, n - 2):
            if rng.random() < amount:
                px[x, y] = (196, 194, 180)
                px[x + 1, y + 1] = (60, 56, 50)
                px[x + 1, y] = (150, 148, 136)
    return im


def weed(base, rng, n=N):
    """Strands of seaweed hanging straight down, darker at the tips."""
    im = Image.new('RGB', (n, n), shade(base, 0.35))
    px = im.load()
    for x in range(0, n, 3):
        sway = rng.random() * 6
        for y in range(n):
            xx = int(x + math.sin(y * 0.4 + sway) * 1.2) % n
            f = 0.7 + 0.5 * (1 - y / n) + 0.15 * (rng.random() - 0.5)
            px[xx, y] = shade(base, f)
            px[(xx + 1) % n, y] = shade(base, f * 0.8)
    return im


class Atlas:
    """Collects named tiles and gives each an index, so a design never has to count them."""

    def __init__(self, n=N):
        self.n, self.tiles, self.names = n, [], {}

    def add(self, name, im):
        if name not in self.names:
            self.names[name] = len(self.tiles)
            self.tiles.append(im)
            assert len(self.tiles) <= 16, 'a chest atlas holds sixteen tiles'
        return self.names[name]

    def build(self):
        return atlas(self.tiles, self.n)
