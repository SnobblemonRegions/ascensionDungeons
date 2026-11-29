"""Golden Sovereign Vault: the benchmark chest, built from code so every part has a name, a material and a place in the rig.

    python sovereign.py <out_dir>

Writes <out_dir>/golden_sovereign.bbmodel (Generic Model format, with the rig and the animations, for looking at and tweaking in
Blockbench), <out_dir>/golden_sovereign.png (the atlas) and <out_dir>/parts/<part>.json (one java item model per moving part, for the
game: base, lid, bolt, gem).

Units: 16 = one block. Front is -z, the floor is y 0, the chest is centred on x 8, z 8. The lid hinges on the back edge.

Texturing: every visible face gets its own island in the atlas at 2 px per unit, painted with its material's five-step ramp and a
bevel (lit top/left edge, shaded bottom/right), so the edge highlights always line up with the geometry. Faces buried in another box are
not given an island.
"""
import base64, io, json, math, os, sys, uuid
import numpy as np
from PIL import Image

PX = 2                     # texels per unit
NS = uuid.UUID('9b1c0b7e-9d4e-4f5a-8a7b-0c1d2e3f4a77')
U = lambda s: str(uuid.uuid5(NS, s))


def hexs(*c): return [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in c]


RAMP = {
    'crimson':   hexs('#2e0610', '#560c1a', '#861626', '#ae2a36', '#d6545c'),
    'gold':      hexs('#4e2a02', '#8e5a0a', '#cc961c', '#f0c64a', '#fff0b0'),
    'gold_dark': hexs('#24140a', '#4a2e0a', '#74501a', '#a07828', '#c8a046'),
    'ivory':     hexs('#5e4e3a', '#9c8a68', '#d2c29c', '#ece2c4', '#fffaf0'),
    'emerald':   hexs('#02200e', '#08502a', '#108a46', '#36cc76', '#c0ffdc'),
    'ruby':      hexs('#24020a', '#560614', '#920e24', '#cc2438', '#f6707e'),
    'metal':     hexs('#0e0e12', '#1c1c24', '#2c2c36', '#44444e', '#66667a'),
    'black':     hexs('#050405', '#0c0a0c', '#141014', '#1c181c', '#241e24'),
    'velvet':    hexs('#14020a', '#220510', '#340a18', '#4a1222', '#5e1a2c'),
    'coins':     hexs('#4a2804', '#8a5a0e', '#cc9620', '#f2c846', '#fff4c0'),
    'coin':      hexs('#4a2804', '#8a5a0e', '#cc9620', '#f2c846', '#fff4c0'),
}
FACES = ('north', 'south', 'east', 'west', 'up', 'down')


# ------------------------------------------------------------------------------------------------------------------------- geometry
class Box:
    def __init__(self, name, part, frm, to, mat, face_mat=None, rot=None, px=None):
        self.name, self.part, self.frm, self.to, self.mat = name, part, list(frm), list(to), mat
        self.face_mat = face_mat or {}
        self.rot = rot                                  # (axis, angle, origin): one axis, a multiple of 22.5 up to 45, as java models allow
        self.px = px or (4 if name.startswith('treasure') else PX)   # texels per unit; the hoard's small pieces get twice the density


def build():
    B = []
    add = lambda *a, **k: B.append(Box(*a, **k))
    # ---- base: foundation, feet, body, corner pillars, bands, ribs, panels
    # no legs or plinth: the chest stands flat on the floor (the model is built from y 2.5 and dropped by FLOOR on output)
    for i in range(2):
        for j in range(2):
            k = '%d%d' % (i, j)
            px0, px1 = (-2.2, 0.6) if i == 0 else (15.4, 18.2)
            pz0, pz1 = (0.8, 3.6) if j == 0 else (12.4, 15.2)
            add('pillar.base.' + k, 'base', (px0 - 0.3, 2.5, pz0 - 0.3), (px1 + 0.3, 3.3, pz1 + 0.3), 'gold')
            add('pillar.' + k, 'base', (px0, 3.3, pz0), (px1, 9.2, pz1), 'gold')
            add('pillar.cap.' + k, 'base', (px0 - 0.3, 9.2, pz0 - 0.3), (px1 + 0.3, 10.0, pz1 + 0.3), 'gold')
    # body: solid up to the coin bed, then a tub one unit thick whose walls rise to the rim (lined inside, gold on top)
    add('body', 'base', (-1.5, 2.5, 1.5), (17.5, 9.0, 14.5), 'crimson')
    tub = {'up': 'gold_dark'}
    add('body.wall.front', 'base', (-1.5, 9.0, 1.5), (17.5, 10.0, 2.5), 'crimson', {**tub, 'south': 'velvet'})
    add('body.wall.back', 'base', (-1.5, 9.0, 13.5), (17.5, 10.0, 14.5), 'crimson', {**tub, 'north': 'velvet'})
    add('body.wall.west', 'base', (-1.5, 9.0, 2.5), (-0.5, 10.0, 13.5), 'crimson', {**tub, 'east': 'velvet'})
    add('body.wall.east', 'base', (16.5, 9.0, 2.5), (17.5, 10.0, 13.5), 'crimson', {**tub, 'west': 'velvet'})
    for side, (z0, z1) in (('front', (1.1, 1.6)), ('back', (14.4, 14.9))):
        add('band.top.' + side, 'base', (0.6, 8.8, z0), (15.4, 10.0, z1), 'gold')
        add('band.low.' + side, 'base', (0.6, 2.5, z0), (15.4, 3.6, z1), 'gold')
        for x0 in (3.4, 10.6):                     # the lid ribs carried down the body at the same width: one line from foot to crown
            add('rib.%s.%d' % (side, x0), 'base', (x0, 3.6, z0 - 0.1 if side == 'front' else z0), (x0 + 2.0, 8.8, z1 if side == 'front' else z1 + 0.1), 'gold')
    for side, (x0, x1) in (('west', (-1.9, -1.4)), ('east', (17.4, 17.9))):
        add('band.top.' + side, 'base', (x0, 8.8, 3.6), (x1, 10.0, 12.4), 'gold')
        add('band.low.' + side, 'base', (x0, 2.5, 3.6), (x1, 3.6, 12.4), 'gold')
        o = -1 if side == 'west' else 1
        ex = (x0 - 0.1, x1) if o < 0 else (x0, x1 + 0.1)
        add('side.frame.' + side, 'base', (ex[0], 4.2, 5.2), (ex[1], 8.2, 10.8), 'gold')
        ix = (x0 - 0.2, x0 - 0.1) if o < 0 else (x1 + 0.1, x1 + 0.2)
        add('side.panel.' + side, 'base', (min(ix[0], ex[0] - 0.05), 4.8, 5.8), (max(ix[1], ex[1] + 0.05), 7.6, 10.2), 'crimson')
        cx = (ex[0] - 0.5, ex[0]) if o < 0 else (ex[1], ex[1] + 0.5)
        add('side.crest.' + side, 'base', (cx[0], 5.4, 7.0), (cx[1], 7.0, 9.0), 'ivory')
        gx = (cx[0] - 0.3, cx[0]) if o < 0 else (cx[1], cx[1] + 0.3)
        add('side.gem.' + side, 'base', (gx[0], 5.8, 7.5), (gx[1], 6.6, 8.5), 'emerald')
        hx = (x0 - 0.2, x0 + 0.3) if o < 0 else (x1 - 0.3, x1 + 0.2)
        add('side.handle.' + side, 'base', (hx[0] - (0.6 if o < 0 else 0), 8.0, 6.6), (hx[1] + (0.6 if o > 0 else 0), 8.6, 9.4), 'gold_dark')
    # escutcheon: the lower lock housing
    add('lock.back', 'base', (5.9, 3.0, 1.2), (10.1, 9.0, 1.5), 'gold_dark')
    add('lock.plate', 'base', (6.2, 3.4, 1.0), (9.8, 8.6, 1.2), 'gold')
    add('lock.point', 'base', (7.0, 2.5, 1.0), (9.0, 3.4, 1.3), 'gold_dark')
    add('lock.ring', 'base', (7.1, 4.0, 0.75), (8.9, 6.2, 1.0), 'gold_dark')
    add('lock.hole', 'base', (7.6, 4.4, 0.65), (8.4, 5.8, 0.75), 'black')
    for x0 in (6.3, 9.2):                          # staples the bolt runs through
        add('lock.bracket.%d' % x0, 'base', (x0, 7.6, 0.4), (x0 + 0.5, 8.6, 1.0), 'gold_dark')
    for c in (2.0, 14.0):                          # back hinges, in the gaps between the ribs: two knuckles round the axis and a strap
        for k, (x0, x1) in enumerate(((c - 0.9, c - 0.3), (c + 0.3, c + 0.9))):
            add('hinge.knuckle.%g.%d' % (c, k), 'base', (x0, 9.5, 15.1), (x1, 10.5, 16.1), 'gold_dark')
        add('hinge.strap.%g' % c, 'base', (c - 0.6, 7.0, 14.9), (c + 0.6, 9.2, 15.25), 'gold_dark')   # stops outside the circle the lid knuckle sweeps
    # ---- treasure: a hoard heaped above the rim, hidden by the closed lid (it fits the lid's hollow) and revealed when it opens
    import random
    rnd = random.Random(11)
    heaps = []

    def heap(name, cx, cz, ax, az, top, y0, layer=0.25):
        """A dome of coins: thin layers, each narrower as an ellipsoid would be, shifted a little so the slope is uneven."""
        k, y = 0, y0
        while y < BED + top - 1e-6:
            f = math.sqrt(max(0.0, 1 - ((y - BED) / (top + 0.3)) ** 2))
            ox, oz = rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.2)
            bx = Box('treasure.%s.%d' % (name, k), 'base', (cx + ox - ax * f, y, cz + oz - az * f), (cx + ox + ax * f, min(BED + top, y + layer), cz + oz + az * f), 'coins')
            B.append(bx); heaps.append(bx); y += layer; k += 1

    BED = 9.6                                           # the coin bed fills the tub wall to wall, 0.4 below the rim
    add('treasure.bed', 'base', (-0.5, 9.0, 2.5), (16.5, BED, 13.5), 'coins')
    heap('main', 8.0, 8.0, 7.0, 5.0, 2.7, BED)
    heap('left', 4.6, 7.0, 3.2, 3.0, 3.5, BED + 0.08)   # lumps start off the main heap's layer heights, so no two tops are coplanar
    heap('right', 11.7, 8.9, 2.9, 2.7, 3.1, BED + 0.17)

    def coin(name, x, y, z, r, rot=None):
        """A coin as two crossed slabs, so its outline is an octagon rather than a square."""
        add(name + '.a', 'base', (x - r, y, z - r * 0.62), (x + r, y + 0.25, z + r * 0.62), 'coin', rot=rot)
        add(name + '.b', 'base', (x - r * 0.62, y, z - r), (x + r * 0.62, y + 0.25, z + r), 'coin', rot=rot)

    def surf(x, z):
        return max([b.to[1] for b in heaps if b.frm[0] <= x <= b.to[0] and b.frm[2] <= z <= b.to[2]] or [BED])

    def on(x, z, r=0.5):     # resting height for something with footprint radius r: the highest heap under any corner
        return max(surf(x + dx, z + dz) for dx in (-r, 0, r) for dz in (-r, 0, r))

    for n in range(16):      # loose coins lying on the heap, some tipped over
        x, z = 8 + rnd.uniform(-5.6, 5.6), 8 + rnd.uniform(-3.8, 3.8)
        y = on(x, z) - 0.05
        tilt = rnd.choice([None, None, ('x', 22.5), ('x', -22.5), ('z', 22.5), ('z', -22.5)])
        coin('treasure.coin.%d' % n, x, y, z, 0.7, (tilt[0], tilt[1], (x, y + 0.12, z)) if tilt else None)
    for sx, sz, n in ((1.9, 11.4, 6), (13.9, 4.6, 5), (14.3, 11.0, 3)):   # coin stacks standing at the edges
        for k in range(n):
            jx, jz = rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12)
            coin('treasure.stack.%g.%d' % (sx, k), sx + jx, BED + 0.25 * k, sz + jz, 0.65)
    for n, (x, z, m) in enumerate(((5.2, 5.6, 'ruby'), (10.4, 10.6, 'emerald'), (12.6, 6.4, 'ruby'), (3.0, 9.6, 'emerald'), (8.6, 7.4, 'emerald'))):
        y = on(x, z) - 0.15                                # cut gems: a body and a table, turned 45 degrees in the coins
        add('treasure.gem.%d' % n, 'base', (x - 0.5, y, z - 0.5), (x + 0.5, y + 0.6, z + 0.5), m, rot=('y', 45, (x, y, z)))
        add('treasure.gem.%d.top' % n, 'base', (x - 0.3, y + 0.6, z - 0.3), (x + 0.3, y + 0.85, z + 0.3), m, rot=('y', 45, (x, y, z)))
    for n in range(8):                                     # a string of pearls draped over the main heap
        t = n / 7; x, z = 3.6 + 6.0 * t, 5.0 + 1.6 * math.sin(t * math.pi) + 2.2 * t
        y = on(x, z, 0.2) - 0.1
        for k, (ex, ey, ez) in enumerate(((0.24, 0.16, 0.16), (0.16, 0.24, 0.16), (0.16, 0.16, 0.24))):   # three crossed boxes: a round bead
            add('treasure.pearl.%d.%d' % (n, k), 'base', (x - ex, y + 0.24 - ey, z - ez), (x + ex, y + 0.24 + ey, z + ez), 'ivory')
    cx, cz = 13.0, 9.6; y = on(cx, cz, 0.8) - 0.3         # a gold chalice standing in the right heap
    for nm, (r, y0, y1), m in (('foot', (0.8, 0.0, 0.25), 'gold'), ('stem', (0.22, 0.25, 1.2), 'gold'), ('knot', (0.38, 0.6, 0.85), 'gold_dark'),
                               ('cup', (0.55, 1.2, 1.6), 'gold'), ('bowl', (0.75, 1.6, 2.3), 'gold'), ('band', (0.8, 1.9, 2.1), 'gold_dark')):
        add('treasure.chalice.' + nm, 'base', (cx - r, y + y0, cz - r), (cx + r, y + y1, cz + r), m)
    add('treasure.chalice.wine', 'base', (cx - 0.5, y + 2.3, cz - 0.5), (cx + 0.5, y + 2.32, cz + 0.5), 'ruby')   # wine inside the lit rim
    add('treasure.chalice.gem', 'base', (cx - 0.22, y + 1.75, cz - 0.9), (cx + 0.22, y + 2.1, cz - 0.75), 'ruby')

    # ---- lid: a faceted half-round built from tilted plates. Java models only rotate by 22.5 or 45 degrees, so the profile is the
    # polygon whose sides touch the dome at those angles: upright sides, a 45-degree chamfer, a 22.5-degree slope and a flat top. Each
    # plate's outer face lies on its side of the polygon and it is THICK deep, so the plates together are a smooth shell and its inside
    # is the lid's hollow. Ribs are the same on a polygon 0.4 bigger; the ends are filled-in polygon walls.
    A, Bh, OFF = 7.0, 6.3, 0.15

    def poly(a, b, off):
        """The profile's corners (u = z - 8, v = y - 10) from the bottom front, over the top, to the bottom back."""
        h = {t: math.hypot(a * math.sin(math.radians(t)), b * math.cos(math.radians(t))) + off for t in (90, 45, 22.5, 0)}
        nrm = lambda t: (-math.sin(math.radians(t)), math.cos(math.radians(t)))

        def meet(t1, t2):
            (a1, b1), (a2, b2) = nrm(t1), nrm(t2)
            d = a1 * b2 - a2 * b1
            return ((h[t1] * b2 - h[t2] * b1) / d, (a1 * h[t2] - a2 * h[t1]) / d)
        front = [(-h[90], 0.0), meet(90, 45), meet(45, 22.5), meet(22.5, 0)]
        return front + [(-u, v) for u, v in reversed(front)], h

    def plate(name, p1, p2, x0, x1, T, mat, fm, e=0.0, y_bottom=10.0):   # e 0: plates meet exactly, no ledge at the joins
        """A plate on the side p1 -> p2, outer face on the side, T deep inward. Upright sides are plain boxes; the rest are rotated."""
        du, dv = p2[0] - p1[0], p2[1] - p1[1]; L = math.hypot(du, dv)
        th = round(math.degrees(math.atan2(-dv, du)) / 22.5) * 22.5
        oy, oz = 10 + p1[1], 8 + p1[0]
        if abs(th) == 90:
            top = 10 + max(p1[1], p2[1]) + e
            z0, z1 = (oz, oz + T) if dv > 0 else (oz - T, oz)
            add(name, 'lid', (x0, y_bottom, z0), (x1, top, z1), mat, {**fm, ('south' if dv > 0 else 'north'): fm.get('in', mat), 'down': 'gold_dark'})
        else:
            add(name, 'lid', (x0, oy - T, oz - e), (x1, oy, oz + L + e), mat, {**fm, 'down': fm.get('in', mat)}, rot=('x', th, (8, oy, oz)))
        return th, oy, oz, L

    def fill(name, pts, x0, x1, mat, fm, y_bottom=10.0):
        """A flat polygon panel in the x plane: three nested rectangles, and a rotated strip filling the corner left on each slope."""
        (u3, v3), (u2, v2), (u1, v1), (u0, v0) = pts[:4]
        for k, (uu, vv) in enumerate(((u3, v2), (u1, v1), (u0, v0))):
            add('%s.r%d' % (name, k), 'lid', (x0, y_bottom, 8 + uu), (x1, 10 + vv, 8 - uu), mat, fm)
        for k, (p, q, c) in enumerate((((u2, v2), (u1, v1), (u1, v2)), ((u1, v1), (u0, v0), (u0, v1)))):
            for side in (1, -1):
                P = (p[0] * side, p[1]); Q = (q[0] * side, q[1])
                if side < 0: P, Q = Q, P
                L = math.hypot(Q[0] - P[0], Q[1] - P[1])
                depth = abs((Q[0] - P[0]) * (c[1] - P[1] * 1) - (Q[1] - P[1]) * (c[0] * side - P[0])) / L + 0.1
                th = round(math.degrees(math.atan2(-(Q[1] - P[1]), Q[0] - P[0])) / 22.5) * 22.5
                oy, oz = 10 + P[1], 8 + P[0]
                add('%s.s%d%s' % (name, k, 'f' if side > 0 else 'b'), 'lid', (x0, oy - depth, oz), (x1, oy, oz + L), mat, fm, rot=('x', th, (8, oy, oz)))

    pc, hc = poly(A, Bh, OFF)                            # crimson shell
    pr, hr = poly(A + 0.4, Bh + 0.3, OFF)                # gold ribs
    TC = 0.9
    segs_c = list(zip(pc, pc[1:]))
    for k, (p1, p2) in enumerate(segs_c):
        plate('lid.plate.%d' % k, p1, p2, -1.5, 17.5, TC, 'crimson', {'in': 'velvet'})
    for k, (p1, p2) in enumerate(zip(pr, pr[1:])):       # rib depth: their inner face sits just behind the shell's, so the lining is unbroken
        t = [90, 45, 22.5, 0, 22.5, 45, 90][k]
        T = hr[t] - hc[t] + TC - 0.1
        for x0, x1 in ((-2.3, 0.6), (3.4, 5.4), (10.6, 12.6), (15.4, 18.3)):
            plate('lid.ribplate.%g.%d' % (x0, k), p1, p2, x0, x1, T, 'gold', {'in': 'velvet'}, y_bottom=10.0)
    pf, _ = poly(A, Bh, OFF - 0.5)                       # end walls, closing the hollow (lined inside)
    fill('lid.endwall.w', pf, -2.2, 0.6, 'gold', {'east': 'velvet'})
    fill('lid.endwall.e', pf, 15.4, 18.2, 'gold', {'west': 'velvet'})
    pi, _ = poly(A, Bh, OFF - 1.45)                      # crimson panel set into each end, inside a gold margin
    fill('lid.end.w', pi, -2.27, -2.2, 'crimson', {}, y_bottom=10.5)
    fill('lid.end.e', pi, 18.2, 18.27, 'crimson', {}, y_bottom=10.5)
    for side, ef in (('west', -2.27), ('east', 18.27)):  # medallion on the panel
        s = -1 if side == 'west' else 1
        lo = lambda d0, d1: (ef - d1, ef - d0) if s < 0 else (ef + d0, ef + d1)
        rx, mx, gx = lo(0, 0.15), lo(0, 0.3), lo(0.3, 0.55)
        add('lid.medal.rim.%s' % side, 'lid', (rx[0], 11.3, 6.3), (rx[1], 14.3, 9.7), 'gold_dark')
        add('lid.medal.%s' % side, 'lid', (mx[0], 11.6, 6.6), (mx[1], 14.0, 9.4), 'gold')
        add('lid.medal.gem.%s' % side, 'lid', (gx[0], 12.2, 7.4), (gx[1], 13.4, 8.6), 'emerald')
    # a gold rod along the lower bend of the lid, front and back: two crossed bars (one turned 45 degrees) make it round. In front it
    # stops at the lock housing.
    for side, vx in (('front', pc[1]), ('back', pc[-2])):
        sgn = -1 if side == 'front' else 1
        cu, cv = vx[0] + sgn * 0.92 * 0.1, vx[1] + 0.38 * 0.1           # nudged out along the bend's bisector
        cy, cz, r = 10 + cv, 8 + cu, 0.42
        spans = ((-2.3, 6.0), (10.0, 18.3)) if side == 'front' else ((-2.3, 18.3),)
        for k, (x0, x1) in enumerate(spans):
            add('lid.ridge.%s.%d' % (side, k), 'lid', (x0, cy - r, cz - r), (x1, cy + r, cz + r), 'gold')
            add('lid.ridge.%s.%d.r' % (side, k), 'lid', (x0 + 0.01, cy - r, cz - r), (x1 - 0.01, cy + r, cz + r), 'gold', rot=('x', 45, (8, cy, cz)))
    CROWN_LIFT = 10 + hc[0] - 16.0                       # the crown was placed for a ridge at y 16
    # (no gold lip on the lid's bottom edge: the body's top band is the one gold line at the seam)
    # crown along the ridge: a molded base studded with gems, three tapered spires, an emerald orb with a cross
    add('lid.crown.molding', 'lid', (5.0, 16.0, 6.0), (11.0, 16.4, 10.0), 'gold_dark')
    add('lid.crown.base', 'lid', (5.3, 16.4, 6.3), (10.7, 17.2, 9.7), 'gold')
    for xc in (6.0, 10.0):
        add('lid.crown.spire.%g' % xc, 'lid', (xc - 0.6, 17.2, 7.4), (xc + 0.6, 18.0, 8.6), 'gold')
        add('lid.crown.spire.top.%g' % xc, 'lid', (xc - 0.35, 18.0, 7.65), (xc + 0.35, 18.8, 8.35), 'gold')
        add('lid.crown.pearl.%g' % xc, 'lid', (xc - 0.3, 18.8, 7.7), (xc + 0.3, 19.4, 8.3), 'ivory')
    add('lid.crown.mid', 'lid', (6.9, 17.2, 6.9), (9.1, 18.0, 9.1), 'gold')
    add('lid.crown.mid.top', 'lid', (7.4, 18.0, 7.4), (8.6, 19.0, 8.6), 'gold')
    add('lid.crown.orb', 'lid', (7.35, 19.0, 7.35), (8.65, 20.3, 8.65), 'emerald')
    add('lid.crown.cross.v', 'lid', (7.8, 20.3, 7.8), (8.2, 21.5, 8.2), 'gold')
    add('lid.crown.cross.h', 'lid', (7.4, 20.7, 7.8), (8.6, 21.1, 8.2), 'gold')
    # upper lock housing (set back into the lid) and the hasp that drops over the escutcheon
    add('lid.hasp.plate', 'lid', (6.0, 10.0, 0.6), (10.0, 12.6, 1.7), 'gold')
    add('lid.hasp.tongue', 'lid', (7.2, 6.8, 0.7), (8.8, 10.0, 1.0), 'gold_dark')
    for x0, y0 in ((6.4, 10.2), (8.9, 10.2), (6.4, 12.0), (8.9, 12.0)):
        add('lid.prong.%g.%g' % (x0, y0), 'lid', (x0, y0, 0.3), (x0 + 0.7, y0 + 0.5, 0.6), 'gold_dark')
    for c in (2.0, 14.0):                        # hinge: the lid's knuckle between the base's two (centred on the axis), a strap up the lid back
        add('lid.hinge.%g' % c, 'lid', (c - 0.3, 9.5, 15.1), (c + 0.3, 10.5, 16.1), 'gold_dark')
        add('lid.hinge.strap.%g' % c, 'lid', (c - 0.28, 10.5, 14.5), (c + 0.28, 12.2, 15.55), 'gold_dark')   # no wider than its knuckle, so it turns between the base's
    # ---- gem (rides with the lid; its own part so the game can make it glow)
    add('gem', 'gem', (6.9, 10.4, 0.2), (9.1, 12.4, 0.6), 'emerald')
    add('gem.face', 'gem', (7.4, 10.8, -0.1), (8.6, 12.0, 0.2), 'emerald')
    # ---- bolt: slides out of the brackets to unlock
    add('bolt', 'bolt', (5.6, 7.8, 0.45), (10.4, 8.4, 0.7), 'gold')
    add('bolt.knob', 'bolt', (10.4, 7.5, 0.3), (11.2, 8.7, 0.8), 'gold')
    add('bolt.knob.gem', 'bolt', (11.2, 7.8, 0.4), (11.5, 8.4, 0.7), 'ruby')
    for b in B:                                    # seat the crown on the new ridge
        if b.name.startswith('lid.crown'):
            b.frm[1] += CROWN_LIFT; b.to[1] += CROWN_LIFT
    return separate_coplanar(B)


def separate_coplanar(B, eps=0.03, passes=8):
    """Z-fighting fix. Where two boxes of one part have same-facing faces in one plane that overlap (and neither is buried), the game
    cannot tell which to draw and the two flicker. Push the later box's face eps inward and repeat until no such pair is left; 0.03
    units is invisible but far more than the depth buffer needs at playing distance. Rotated boxes are left alone."""
    AX = {'east': 0, 'west': 0, 'up': 1, 'down': 1, 'south': 2, 'north': 2}
    for _ in range(passes):
        moved = 0
        for i, a in enumerate(B):
            for b in B[i + 1:]:
                if a.part != b.part or a.rot or b.rot: continue
                for f, ax in AX.items():
                    pos = f in ('east', 'up', 'south')
                    pa = a.to[ax] if pos else a.frm[ax]; pb = b.to[ax] if pos else b.frm[ax]
                    if abs(pa - pb) > 1e-6: continue
                    if any(min(a.to[k], b.to[k]) - max(a.frm[k], b.frm[k]) <= 1e-4 for k in range(3) if k != ax): continue
                    if hidden(a, f, B) or hidden(b, f, B): continue
                    v = b if b.to[ax] - b.frm[ax] > 2 * eps else a       # recess the later box unless it is too thin
                    if pos: v.to[ax] -= eps
                    else: v.frm[ax] += eps
                    moved += 1
        if not moved: break
    return B


FLOOR = 2.5         # the model is built standing on y 2.5 (its old plinth height); output drops it onto y 0
DROP = lambda p: [p[0], round(p[1] - FLOOR, 4), p[2]]
PIVOTS = {'base': (8, 2.5, 8), 'lid': (8, 10, 15.6), 'gem': (8, 11.4, 0.4), 'bolt': (8, 8.1, 0.6)}   # lid: the outer back corner of the seam, so nothing of the lid sits behind or below its axis; gem: its own centre


# --------------------------------------------------------------------------------------------------------------------- face culling
def face_rect(b, f):
    """(axis, plane, outward sign, ((a0, a1), (b0, b1)) on the other two axes)."""
    ax = {'east': 0, 'west': 0, 'up': 1, 'down': 1, 'south': 2, 'north': 2}[f]
    pos = f in ('east', 'up', 'south')
    others = [i for i in range(3) if i != ax]
    return ax, (b.to[ax] if pos else b.frm[ax]), pos, [(b.frm[i], b.to[i]) for i in others], others


def hidden(b, f, boxes):
    ax, plane, pos, rect, others = face_rect(b, f)
    if f == 'down' and plane <= FLOOR + 0.001: return True
    if b.rot: return False
    for o in boxes:
        if o is b or o.rot or o.part != b.part: continue
        lo, hi = o.frm[ax], o.to[ax]
        inside = (lo < plane < hi) or (pos and abs(lo - plane) < 1e-6 and hi > plane) or (not pos and abs(hi - plane) < 1e-6 and lo < plane)
        if inside and all(o.frm[i] <= r[0] + 1e-6 and o.to[i] >= r[1] - 1e-6 for i, r in zip(others, rect)): return True
    return False


# ------------------------------------------------------------------------------------------------------------------- atlas + paint
def face_size(b, f):
    ax = {'east': 0, 'west': 0, 'up': 1, 'down': 1, 'south': 2, 'north': 2}[f]
    w = {'north': 0, 'south': 0, 'up': 0, 'down': 0, 'east': 2, 'west': 2}[f]
    h = {'north': 1, 'south': 1, 'east': 1, 'west': 1, 'up': 2, 'down': 2}[f]
    return b.to[w] - b.frm[w], b.to[h] - b.frm[h]


def pack(sizes, width):
    """Shelf packing. sizes: {key: (w, h)} in px. Returns ({key: (x, y)}, height)."""
    order = sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0]))
    x = y = shelf = 0; at = {}
    for k in order:
        w, h = sizes[k]
        if x + w > width: x, y, shelf = 0, y + shelf, 0
        at[k] = (x, y); x += w; shelf = max(shelf, h)
    return at, y + shelf


def h32(*v):
    n = 2166136261
    for a in v:
        n = ((n ^ (int(a) & 0xffffffff)) * 16777619) & 0xffffffff
    return n


# Shading is worked out in world space, so neighbouring faces of one surface agree:
#   light   - a key light from up, front and a little to one side; the lid uses the normal of the dome it approximates, not the
#             normal of each step, so its stacked slabs shade as one curved surface
#   AO      - texels next to other geometry (a step below, a rib beside, a pillar) are darkened: contact shadows
#   bevel   - a face edge is lit or shaded only where the surface really turns a corner; where the face continues into another
#             box there is no line, so stacked slabs do not each get an outline
# The result is a tone 0..4 per texel, looked up in the material's ramp (interpolated to nine steps).
LIGHT = np.array([0.3, 0.8, -0.52]); LIGHT /= np.linalg.norm(LIGHT)
NORMAL = {'north': (0, 0, -1), 'south': (0, 0, 1), 'east': (1, 0, 0), 'west': (-1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}
TANG = {'north': ((-1, 0, 0), (0, -1, 0)), 'south': ((1, 0, 0), (0, -1, 0)), 'east': ((0, 0, -1), (0, -1, 0)),
        'west': ((0, 0, 1), (0, -1, 0)), 'up': ((1, 0, 0), (0, 0, 1)), 'down': ((1, 0, 0), (0, 0, -1))}
DOME = ('lid.shell', 'lid.rib', 'lid.lip', 'lid.end', 'lid.medal', 'lid.plate')
BASE_TONE = {'gold': 2.1, 'gold_dark': 2.0, 'crimson': 2.0, 'ivory': 2.2, 'emerald': 2.0, 'ruby': 2.0, 'metal': 1.8, 'black': 0.6,
             'velvet': 2.0, 'coins': 2.0, 'coin': 2.2}


def ramp9(mat):
    r = RAMP[mat]; out = []
    for i in range(9):
        a, b, t = r[i // 2], r[min(4, i // 2 + 1)], (i % 2) * 0.5
        out.append(tuple(round(a[k] + (b[k] - a[k]) * t) for k in range(3)))
    return out


def texels(b, f, w, h):
    """World position (h, w, 3) of each texel centre of a face, and the face's u and v directions."""
    U_, V_ = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    (x0, y0, z0), (x1, y1, z1) = b.frm, b.to
    L = lambda a, c, t: a + (c - a) * t
    full = lambda v: np.full_like(U_, v)
    X, Y, Z = {'north': (L(x1, x0, U_), L(y1, y0, V_), full(z0)), 'south': (L(x0, x1, U_), L(y1, y0, V_), full(z1)),
               'east': (full(x1), L(y1, y0, V_), L(z1, z0, U_)), 'west': (full(x0), L(y1, y0, V_), L(z0, z1, U_)),
               'up': (L(x0, x1, U_), full(y1), L(z0, z1, V_)), 'down': (L(x0, x1, U_), full(y0), L(z1, z0, V_))}[f]
    return np.stack([X, Y, Z], -1), np.array(TANG[f][0], float), np.array(TANG[f][1], float)


def rotm(rot):
    a = math.radians(rot[1]); c, s = math.cos(a), math.sin(a)
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[rot[0]]


def occupied(P, F, T, ROT=()):
    """Is each point inside a box? ROT holds the rotated boxes as (from, to, R, origin): points are turned into the box's frame."""
    p = P.reshape(-1, 1, 3)
    out = ((p > F + 1e-4) & (p < T - 1e-4)).all(-1).any(-1) if len(F) else np.zeros(p.shape[0], bool)
    q = P.reshape(-1, 3)
    for frm, to, R, o in ROT:
        l = (q - o) @ R + o                       # R is orthonormal: the inverse rotation is R transposed (row-vector form)
        out |= ((l > frm + 1e-4) & (l < to - 1e-4)).all(-1)
    return out.reshape(P.shape[:-1])


def _h(i, j, k):
    return np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453))[0]


def coin_field(P, f):
    """Coins scattered on a jittered grid: each texel finds its nearest coin; inside it is the disc (a lit upper-left rim, a shaded
    lower-right one, a raised centre), between coins is shadow. In world coordinates, so a coin carries over from one face to the next."""
    a, b = {'up': (0, 2), 'down': (0, 2), 'north': (0, 1), 'south': (0, 1), 'east': (2, 1), 'west': (2, 1)}[f]
    if b == 1:                                          # a side of the pile: the edges of stacked coins, in rows a quarter unit tall
        A, Y = P[..., a], P[..., 1]
        row = np.floor((Y - 10) / 0.25); fy = (Y - 10) / 0.25 - row
        seg = np.floor(A / 1.3 + _h(row, 3, 0) * 3)
        fx = A / 1.3 + _h(row, 3, 0) * 3 - seg
        t = 2.3 + 0.4 * (_h(row, seg, 5) - 0.5) + np.where(fy > 0.6, 0.9, np.where(fy < 0.3, -0.8, 0))
        return np.where((fx < 0.12) | (_h(row, seg, 9) < 0.12), 0.9, t)
    A, Bv = P[..., a], P[..., b]
    C, R = 1.35, 0.68
    ci, cj = np.floor(A / C), np.floor(Bv / C)
    best = np.full(A.shape, 9.0); bdx = np.zeros(A.shape); bdy = np.zeros(A.shape)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = ci + di, cj + dj
            cx = (i + 0.5 + 0.5 * (_h(i, j, 1) - 0.5)) * C; cy = (j + 0.5 + 0.5 * (_h(i, j, 2) - 0.5)) * C
            dx, dy = A - cx, Bv - cy; d = np.hypot(dx, dy)
            m = d < best; best = np.where(m, d, best); bdx = np.where(m, dx, bdx); bdy = np.where(m, dy, bdy)
    lit = -(bdx + bdy) / (best * 1.414 + 1e-6)          # +1 toward the upper-left of the coin
    t = np.where(best < R, 2.6 + 0.3 * (best < 0.18), 1.8)
    t = np.where((best < R) & (best > R - 0.16), np.where(lit > 0.2, 3.2, np.where(lit < -0.2, 2.0, 2.6)), t)
    spark = _h(np.floor(A * 4), np.floor(Bv * 4), 7) < 0.035
    return np.where(spark, 4.0, t)


def tones(b, f, w, h, F, T, ROT):
    P, du, dv = texels(b, f, w, h)
    n = np.array(NORMAL[f], float)
    if b.rot:                                     # shade a rotated box where it really is
        R, o = rotm(b.rot), np.array(b.rot[2], float)
        P = (P - o) @ R.T + o; n, du, dv = R @ n, R @ du, R @ dv
    mat = b.face_mat.get(f, b.mat)
    v = np.full((h, w), BASE_TONE[mat])
    # light: the dome's normal on the lid, the face normal elsewhere (the game shades by face direction too, so keep that light)
    if b.name.startswith(DOME):
        dn = np.stack([np.zeros((h, w)), (P[..., 1] - 10) / 6.4, (P[..., 2] - 8) / 7.4], -1)
        dn = dn + n * (0.6 if f in ('east', 'west') else 0.15)
        dn /= np.linalg.norm(dn, axis=-1, keepdims=True) + 1e-9
        v += 1.5 * (dn @ LIGHT) - 0.35
    else:
        v += 0.35 * float(n @ LIGHT) + 0.25 * (P[..., 1] - 6) / 6
    # ambient occlusion: how much of a small shell above the texel is filled
    ao = np.zeros((h, w)); k = 0
    for d, a, c in ((0.45, 0.8, 0), (0.45, -0.8, 0), (0.45, 0, 0.8), (0.45, 0, -0.8), (0.45, 0.55, 0.55), (0.45, -0.55, 0.55),
                    (0.45, 0.55, -0.55), (0.45, -0.55, -0.55), (1.0, 1.2, 0), (1.0, -1.2, 0), (1.0, 0, 1.2), (1.0, 0, -1.2)):
        ao += occupied(P + n * d + du * a + dv * c, F, T, ROT); k += 1
    v -= 2.4 * ao / k
    plate = b.name.startswith(('lid.plate', 'lid.ribplate'))
    if plate and abs(n[0]) < 0.5:
        # The renderer darkens each face by its direction, a flat step at every facet edge. Pre-brighten the texture by that amount
        # so texture x shade runs on smoothly across the joins; the dome light above supplies the real curve.
        def shade_bb(nn):   # Blockbench's preview shader
            return (1 + nn[1]) * 0.25 + nn[0] ** 2 * -0.15 + nn[2] ** 2 * 0.05 + 0.5
        def shade_mc(nn):   # Minecraft's two entity lights, ambient 0.4
            l0 = np.array([0.2, 1, -0.7]) / np.linalg.norm([0.2, 1, -0.7]); l1 = np.array([-0.2, 1, 0.7]) / np.linalg.norm([-0.2, 1, 0.7])
            return min(1.0, 0.4 + 0.6 * (max(0, nn @ l0) + max(0, nn @ l1)))
        sh = (shade_bb(n) + shade_mc(n)) / 2
        v += 0.55 * math.log(1 / sh) / math.log(1.33)   # one ramp step is about x1.33; 0.55: meet the steps halfway, keep some form
    # bevel on real corners: step past the edge, just under the surface; if nothing is there the surface turns
    px = 1.0 / b.px
    for axis, sign, dirv in ((1, -1, -du), (1, 1, du), (0, -1, -dv), (0, 1, dv)):
        idx = np.arange(w if axis == 1 else h)
        dist = idx if sign < 0 else idx[::-1]
        for ring, amt in ((0, 1.0), (1, 0.35)):
            if ring == 1 and min(w, h) < 8: continue
            sel = dist == ring
            if not sel.any(): continue
            Ps = P[:, sel] if axis == 1 else P[sel, :]
            Q = Ps + dirv * (0.4 + ring * px) - n * 0.12   # 0.4: past the texel's half-width (0.25), so never exactly on a seam
            convex = ~occupied(Q, F, T, ROT)
            lit = float(dirv @ LIGHT)
            delta = (1.5 * lit if abs(lit) > 0.15 else 0.5) * amt
            if b.name.startswith(DOME) and abs(dirv[0]) < 0.5: delta *= 0.0 if plate else 0.3   # facet joins on the lid: no line
            if axis == 1: v[:, sel] += np.where(convex, delta, 0)
            else: v[sel, :] += np.where(convex, delta, 0)
    # material detail
    yy, xx = np.mgrid[0:h, 0:w]
    if mat == 'gold' and w >= 6 and h >= 6 and not plate:           # engraving: a line inside the border, a lozenge on big faces
        edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        v -= 0.8 * (edge == (2 if min(w, h) >= 10 else 1)) * (min(w, h) >= 8)
        if w >= 8 and h >= 12:
            d = np.abs(xx - (w - 1) / 2) / (w / 2 - 2) + np.abs(yy - (h - 1) / 2) / (h / 2 - 2)
            v += -0.7 * ((d > 0.55) & (d < 0.75)) + 0.5 * (d < 0.2)
    if False:                                                       # (damask lozenge removed: plain enamel reads cleaner) lozenge on the big panels
        d = np.abs(xx - (w - 1) / 2) / (w / 2) + np.abs(yy - (h - 1) / 2) / (h / 2)
        v += 0.6 * ((d > 0.52) & (d < 0.62)) + 0.3 * (d < 0.12)
    if mat in ('emerald', 'ruby'):
        d = np.abs(xx - (w - 1) / 2) / max(1, w / 2) + np.abs(yy - (h - 1) / 2) / max(1, h / 2)
        v = 2.0 + 1.2 * (d < 0.35) + 0.5 * ((xx + yy) < (w + h) / 2 - 1) - 1.0 * (d > 0.85) + 0.3 * (v - BASE_TONE[mat])
    if mat == 'coins':                                              # a scatter of coins, placed in world space so faces agree
        v = coin_field(P, f) + 0.7 * (v - BASE_TONE[mat])
    if mat == 'coin':                                               # one loose coin: a disc on its faces, a milled edge round it
        if f in ('up', 'down'):
            v = v + 0.1 + 0.7 * ((np.abs(xx - (w - 1) / 2) < 1) & (np.abs(yy - (h - 1) / 2) < 1))
        else:
            v = 2.0 + 0.7 * (xx % 2 == 0) + 0.4 * (v - BASE_TONE[mat])
    if mat == 'velvet':
        v -= 0.4 * (((xx + yy) % 4) == 0)
    if mat == 'metal' and w >= 8 and h >= 3:
        v += 1.6 * (((xx == 3) | (xx == w - 4)) & (yy == h // 2))
    return mat, np.clip(np.rint(v * 2), 0, 8).astype(int)


def atlas(boxes):
    sizes, keep = {}, {}
    for i, b in enumerate(boxes):
        for f in FACES:
            if hidden(b, f, boxes): continue
            fw, fh = face_size(b, f)
            sizes[(i, f)] = (max(1, round(fw * b.px)), max(1, round(fh * b.px)))
    size = 64
    while True:
        at, hgt = pack({k: (w + 1, h + 1) for k, (w, h) in sizes.items()}, size)   # 1 px gutter
        if hgt <= size: break
        size *= 2
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0)); px = img.load()
    solid = {}
    for p in PIVOTS:           # a part only shades against itself (and the lid against the base, as it sits closed)
        bs = [b for b in boxes if b.part == p or (p in ('lid', 'gem') and b.part in ('lid', 'gem'))
              or (p == 'base' and b.part in ('lid', 'bolt') and False)]
        st = [b for b in bs if not b.rot]
        solid[p] = (np.array([b.frm for b in st], float).reshape(-1, 3), np.array([b.to for b in st], float).reshape(-1, 3),
                    [(np.array(b.frm, float), np.array(b.to, float), rotm(b.rot), np.array(b.rot[2], float)) for b in bs if b.rot])
    for (i, f), (x, y) in at.items():
        b = boxes[i]; w, h = sizes[(i, f)]
        mat, t = tones(b, f, w, h, *solid[b.part])
        r = ramp9(mat)
        for yy in range(h):
            for xx in range(w):
                px[x + xx, y + yy] = r[t[yy, xx]] + (255,)
        keep[(i, f)] = (x, y, x + w, y + h)
    return img, keep


# ------------------------------------------------------------------------------------------------------------------- animations
def kf(ch, t, x=0, y=0, z=0, interp='catmullrom'):
    return {'channel': ch, 'data_points': [{'x': str(x), 'y': str(y), 'z': str(z)}], 'uuid': U('kf%s%s%s%s%s' % (ch, t, x, y, z)), 'time': t,
            'color': -1, 'interpolation': interp}


OPEN = 105          # degrees the lid opens (about x at the hinge)
TICK = 0.05         # one game tick: keys are baked at this rate and played linearly, exactly as display entities interpolate
SLIDE = 3.6         # how far the bolt slides toward its knob to clear the hasp tongue


def ease_io(u): return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2          # cubic in-out
def ease_out(u): return 1 - (1 - u) ** 2
def ease_back(u, k=1.4): return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2      # out, overshooting once
def seg(t, t0, t1): return min(1.0, max(0.0, (t - t0) / (t1 - t0)))
def settle(tau, amp, decay, period):
    """A spring released at rest from +amp: starts with zero speed, rings down. Zero-speed start means no kink where it joins."""
    w = 2 * math.pi / period
    return amp * math.exp(-tau / decay) * (math.cos(w * tau) + math.sin(w * tau) / (decay * w))


def lid_opening(t):
    if t < 0.15: return 3.0 * ease_out(t / 0.15)                              # the lid lifts a little as the catch lets go
    if t < 0.22: return 3.0 - 0.5 * ease_io(seg(t, 0.15, 0.22))                # a beat, still raised
    if t < 0.72: return 2.5 + (OPEN + 7 - 2.5) * ease_io(seg(t, 0.22, 0.72))   # the heavy swing, past open
    return OPEN if t >= 0.999 else OPEN + settle(t - 0.72, 7.0, 0.08, 0.2)       # back onto its stop and settles (exact at the end)


def lid_closing(t):
    if t < 0.12: return OPEN + 3.0 * ease_io(seg(t, 0, 0.12))                   # lifted off its stop
    if t < 0.58: return (OPEN + 3.0) * (1 - seg(t, 0.12, 0.58) ** 2)            # falls, gathering speed
    tau = t - 0.58                                                               # lands: two small bounces, never into the body
    if tau < 0.12: return 2.2 * math.sin(math.pi * tau / 0.12)
    if tau < 0.2: return 0.6 * math.sin(math.pi * (tau - 0.12) / 0.08)
    return 0.0


def curves():
    """name -> (length, loop, {bone: {channel: f(t) -> value}}). Lid in degrees open, bolt in units slid, gem in scale."""
    pulse = lambda amp, per: (lambda t: 1 + amp * (1 - math.cos(2 * math.pi * t / per)) / 2)
    return {
        'idle': (2.0, 'loop', {'gem': {'scale': pulse(0.04, 2.0)}}),
        'unlock': (0.9, 'once', {
            'gem': {'scale': lambda t: 1 + 0.18 * math.sin(math.pi * seg(t, 0, 0.3)) ** 2},
            'bolt': {'position': lambda t: SLIDE * ease_back(seg(t, 0.25, 0.6), 1.2)},
            'lid': {'rotation': lambda t: 1.5 * math.sin(math.pi * seg(t, 0.68, 0.9)) ** 2}}),
        'opening': (1.0, 'hold', {'lid': {'rotation': lid_opening}, 'bolt': {'position': lambda t: SLIDE}}),
        'opened_idle': (2.0, 'loop', {'lid': {'rotation': lambda t: OPEN}, 'bolt': {'position': lambda t: SLIDE},
                                      'gem': {'scale': pulse(0.06, 2.0)}}),
        'closing': (1.0, 'hold', {'lid': {'rotation': lid_closing},
                                  'bolt': {'position': lambda t: SLIDE * (1 - ease_io(seg(t, 0.82, 0.97)))}}),
        'reward_reveal': (0.7, 'once', {'lid': {'rotation': lambda t: OPEN}, 'bolt': {'position': lambda t: SLIDE},
                                        'gem': {'scale': lambda t: 1 + 0.3 * math.exp(-t / 0.18) * math.sin(math.pi * t / 0.3) if t < 0.7 - 1e-9 else 1.0}}),
    }


def animations():
    """Blockbench keys, one per tick, linear. Blockbench's animation axes run the other way on x for rotation and position (checked:
    a key of -105 shows the lid open, a key of -3 moves the bolt toward +x), so the physical curves are negated here."""
    out = {}
    for name, (length, loop, bones) in curves().items():
        anim = {}
        for bone, chans in bones.items():
            ks = []
            for ch, f in chans.items():
                for i in range(int(round(length / TICK)) + 1):
                    t = round(i * TICK, 4); v = f(t)
                    if ch == 'rotation': ks.append(kf(ch, t, -round(v, 3), interp='linear'))
                    elif ch == 'position': ks.append(kf(ch, t, -round(v, 3), interp='linear'))
                    else: ks.append(kf(ch, t, round(v, 4), round(v, 4), round(v, 4), interp='linear'))
            anim[bone] = ks
        out[name] = (length, loop, anim)
    return out


# ------------------------------------------------------------------------------------------------------------------------- output
def bbmodel(boxes, img, uv, name):
    els, kids = [], {p: [] for p in PIVOTS}
    for i, b in enumerate(boxes):
        faces = {}
        for f in FACES:
            faces[f] = {'uv': list(uv[(i, f)]), 'texture': 0} if (i, f) in uv else {'uv': [0, 0, 0, 0], 'texture': None}
        els.append({'name': b.name, 'box_uv': False, 'rescale': False, 'locked': False, 'light_emission': 0, 'render_order': 'default',
                    'allow_mirror_modeling': True, 'from': DROP(b.frm), 'to': DROP(b.to), 'autouv': 0, 'color': list(PIVOTS).index(b.part),
                    'origin': DROP(b.rot[2] if b.rot else PIVOTS[b.part]), 'faces': faces, 'type': 'cube', 'uuid': U('el%d' % i),
                    **({'rotation': [b.rot[1] if a == b.rot[0] else 0 for a in 'xyz']} if b.rot else {})})
        kids[b.part].append(U('el%d' % i))
    grp = lambda p, children: {'name': p, 'origin': DROP(PIVOTS[p]), 'rotation': [0, 0, 0], 'color': 0, 'uuid': U('g' + p), 'export': True,
                               'isOpen': True, 'locked': False, 'visibility': True, 'autouv': 0, 'children': children}
    outliner = [grp('base', kids['base'] + [grp('bolt', kids['bolt'])]), grp('lid', kids['lid'] + [grp('gem', kids['gem'])])]
    anims = []
    for an, (length, loop, bones) in animations().items():
        anims.append({'uuid': U('a' + an), 'name': an, 'loop': loop, 'override': False, 'length': length, 'snapping': 50, 'selected': False,
                      'anim_time_update': '', 'blend_weight': '', 'start_delay': '', 'loop_delay': '',
                      'animators': {U('g' + bn): {'name': bn, 'type': 'bone', 'keyframes': ks} for bn, ks in bones.items()}})
    buf = io.BytesIO(); img.save(buf, 'PNG')
    tex = {'path': '', 'name': name + '.png', 'folder': '', 'namespace': '', 'id': '0', 'particle': True, 'render_mode': 'default',
           'render_sides': 'auto', 'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False, 'visible': True,
           'internal': True, 'saved': True, 'uuid': U('tex'), 'source': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}
    return {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': name, 'model_identifier': '',
            'visible_box': [1, 1, 0], 'variable_placeholders': '', 'variable_placeholder_buttons': [], 'timeline_setups': [],
            'unhandled_root_fields': {}, 'resolution': {'width': img.width, 'height': img.height}, 'elements': els, 'outliner': outliner,
            'textures': [tex], 'animations': anims}


def part_models(boxes, img, uv, tex):
    """One java item model per part, in the chest's own coordinates (the game moves each about the PIVOTS point)."""
    out = {}
    for p in PIVOTS:
        els = []
        for i, b in enumerate(boxes):
            if b.part != p: continue
            faces = {f: {'uv': [round(v / img.width * 16, 4) for v in uv[(i, f)]], 'texture': '#0'} for f in FACES if (i, f) in uv}
            if not faces: continue                      # every face buried: the game rejects an element with no faces
            el = {'name': b.name, 'from': [round(v, 3) for v in DROP(b.frm)], 'to': [round(v, 3) for v in DROP(b.to)], 'faces': faces}
            if b.rot: el['rotation'] = {'angle': b.rot[1], 'axis': b.rot[0], 'origin': [round(v, 3) for v in DROP(b.rot[2])]}
            els.append(el)
        out[p] = {'credit': 'Golden Sovereign Vault, tools/outbreak/sovereign.py', 'textures': {'0': tex, 'particle': tex}, 'elements': els}
    return out


RIG_IDS = {'base': 9900, 'lid': 9901, 'bolt': 9902, 'gem': 9903}    # custom-model numbers for the four parts (9900+: animated chest rigs)


def rig_json():
    """The server's rig file, in the general format chest rigs share (see rigkit and ChestRig): parts with model number, pivot (game
    coordinates, model units), parent and axis; animations baked one value per tick in physical units."""
    parts = [{'name': 'base', 'model': RIG_IDS['base'], 'pivot': DROP(PIVOTS['base']), 'parent': None, 'axis': None},
             {'name': 'lid', 'model': RIG_IDS['lid'], 'pivot': DROP(PIVOTS['lid']), 'parent': None, 'axis': 'x'},
             {'name': 'bolt', 'model': RIG_IDS['bolt'], 'pivot': DROP(PIVOTS['bolt']), 'parent': None, 'axis': None},
             {'name': 'gem', 'model': RIG_IDS['gem'], 'pivot': DROP(PIVOTS['gem']), 'parent': 'lid', 'axis': None}]
    chan = {'lid': 'rot', 'bolt': 'move', 'gem': 'scale'}
    anims = {}
    for name, (length, loop, bones) in curves().items():
        n = int(round(length / TICK)) + 1
        tracks = {}
        for bone, chans in bones.items():
            (ch, f), = chans.items()
            vals = [round(f(round(i * TICK, 4)), 4) for i in range(n)]
            tracks[bone] = {chan[bone]: [[v, 0, 0] for v in vals] if bone == 'bolt' else vals}
        anims[name] = {'loop': loop == 'loop', 'ticks': n, 'tracks': tracks}
    return {'name': 'golden_sovereign', 'scale': 0.78, 'glow': ['gem'],
            'next': {'unlock': 'opening', 'opening': 'opened_idle', 'closing': 'idle', 'reward_reveal': 'opened_idle'},
            'parts': parts, 'animations': anims}


def write_pack(pack_dir, rig_out=None):
    """Writes the texture and the four part models into a resource pack; returns their item overrides."""
    boxes = build(); img, uv = atlas(boxes)
    tex = 'ascensiondungeons:block/chest/golden_sovereign'
    img.save(os.path.join(pack_dir, 'assets/ascensiondungeons/textures/block/chest/golden_sovereign.png'))
    out = []
    for p, m in part_models(boxes, img, uv, tex).items():
        json.dump(m, open(os.path.join(pack_dir, 'assets/ascensiondungeons/models/chest/sovereign_' + p + '.json'), 'w'), separators=(',', ':'))
        out.append({'predicate': {'custom_model_data': RIG_IDS[p]}, 'model': 'ascensiondungeons:chest/sovereign_' + p})
    if rig_out:
        os.makedirs(os.path.dirname(rig_out), exist_ok=True)
        json.dump(rig_json(), open(rig_out, 'w'), separators=(',', ':'))
    return out


def main(out):
    boxes = build()
    img, uv = atlas(boxes)
    os.makedirs(os.path.join(out, 'parts'), exist_ok=True)
    img.save(os.path.join(out, 'golden_sovereign.png'))
    json.dump(bbmodel(boxes, img, uv, 'golden_sovereign'), open(os.path.join(out, 'golden_sovereign.bbmodel'), 'w'), separators=(',', ':'))
    for p, m in part_models(boxes, img, uv, 'ascensiondungeons:block/chest/golden_sovereign').items():
        json.dump(m, open(os.path.join(out, 'parts', p + '.json'), 'w'), separators=(',', ':'))
    n = {p: sum(1 for b in boxes if b.part == p) for p in PIVOTS}
    print('cubes', len(boxes), n, 'faces', len(uv), 'atlas', img.size)


if __name__ == '__main__':
    main(sys.argv[1])
