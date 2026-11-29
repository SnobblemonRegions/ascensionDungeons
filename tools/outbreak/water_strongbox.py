"""Water dungeon strongbox: a brass diving bell.

An eight-sided riveted brass body on a dark base ring, green-banded, under a stepped verdigris dome with a lifting eye. A pipe runs up
the back; portholes on the sides. The front is a round pressure hatch with a sea-glass porthole, hinged on its right; a valve wheel
on the hatch spins two full turns to unlock it, then the hatch swings out and the riveted interior shows its treasure.

Rig: base; hatch (hinged about y at its right edge); wheel (on the hatch, spins about z).

    python water_strongbox.py <out_dir>
"""
import math, random, sys
import numpy as np
import rigkit as rk
from rigkit import Builder, Design, ease_io, ease_out, ease_in, seg, settle, bump

C = 8.0                    # centre (x and z)
AP = 7.0                   # body apothem
WT = 0.9                   # wall thickness
Y0, Y1 = 0.8, 10.4         # walls
HC = (8.0, 5.4)            # hatch centre (x, y)
HA = 3.2                   # hatch apothem
PIV = (11.75, 5.4, 0.6)    # hatch hinge
OPEN, TURNS = -115.0, 720.0


class WaterStrongbox(Design):
    name = 'water_strongbox'
    parts = {'base': {'pivot': (8, 0, 8), 'parent': None, 'axis': None},
             'hatch': {'pivot': PIV, 'parent': None, 'axis': 'y'},
             'wheel': {'pivot': (HC[0], HC[1], -0.4), 'parent': 'hatch', 'axis': 'z'}}
    dense = ('rivet', 'wheel', 'barn', 'treasure', 'panel', 'port')

    SEAMS = (3.6, 7.2)

    def material(self, mat, v, P, f, n, b, w, h, base):
        if mat not in ('brass_aged', 'copper', 'brass_dark') or not b.part == 'base' or b.name.startswith(('treasure', 'rivet', 'barn')):
            return None
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        u = np.arctan2(x - C, z - C) * AP                                  # distance round the body
        v = v + 0.45 * np.clip((y - 5.5) / 5.0, -1, 1)                      # lighter toward the top
        v = v + 0.7 * np.exp(-((y - 7.9) / 0.55) ** 2) * (abs(n[1]) < 0.5)  # a soft highlight band near the top of the walls
        v = v - 0.9 * np.clip((2.8 - y) / 1.8, 0, 1)                        # grime toward the base
        if mat == 'brass_dark':
            return v + 0.25 * (rk.vnoise(u * 2.0, y * 2.0, 5) - 0.5)
        # hammered plate: soft dents, kept inside the metal's own tones
        v = np.maximum(v + 0.34 * (rk.vnoise(u * 1.5, y * 1.5, 21) - 0.5), np.minimum(v, 1.7))
        if mat == 'copper':                                                  # patina pooling round the field's edges
            edge = np.minimum(np.minimum(np.arange(w)[None, :], w - 1 - np.arange(w)[None, :]), np.minimum(np.arange(h)[:, None], h - 1 - np.arange(h)[:, None]))
            v = np.where((edge < 2) & (rk.vnoise(u * 3, y * 3, 9) > 0.45), np.minimum(v, 0.9), v)
        col = np.floor(u / 0.45)
        for top, seed in ((9.2, 1), (8.25, 2)):                              # verdigris drips under the band and the frames
            length = 0.9 + 2.0 * rk._h(col, seed, 4)
            run = (rk._h(col, seed, 7) < 0.16) & (y < top - 0.15) & (y > top - length)
            v = np.where(run, np.minimum(v, 0.9), v)
        return v

    def build(self):
        b = Builder(self.dense); add = b.add
        rnd = random.Random(5)
        lin = 'velvet_sea'
        s2 = AP * 0.8284 / 2 + 0.3                       # half a side, overlapping the neighbours a little
        # walls: four upright panels and the same panels turned 45 degrees for the diagonals; the front one has the hatch hole
        z0, z1 = C - AP, C - AP + WT
        hx0, hx1, hy0, hy1 = HC[0] - 2.6, HC[0] + 2.6, HC[1] - 1.5, HC[1] + 1.5      # the hole: a plus the hatch covers
        vx0, vx1, vy0, vy1 = HC[0] - 1.5, HC[0] + 1.5, HC[1] - 2.6, HC[1] + 2.6
        X0, X1 = C - s2, C + s2
        for nm, f, t in (('below', (X0, Y0, z0), (X1, vy0, z1)), ('above', (X0, vy1, z0), (X1, Y1, z1)),
                         ('l1', (X0, vy0, z0), (vx0, hy0, z1)), ('r1', (vx1, vy0, z0), (X1, hy0, z1)),
                         ('l2', (X0, hy1, z0), (vx0, vy1, z1)), ('r2', (vx1, hy1, z0), (X1, vy1, z1)),
                         ('l3', (X0, hy0, z0), (hx0, hy1, z1)), ('r3', (hx1, hy0, z0), (X1, hy1, z1))):
            add('wall.front.' + nm, 'base', f, t, 'brass_aged', {'south': lin})
        add('wall.back', 'base', (X0, Y0, C + AP - WT), (X1, Y1, C + AP), 'brass_aged', {'north': lin})
        add('wall.left', 'base', (C - AP, Y0, C - s2), (C - AP + WT, Y1, C + s2), 'brass_aged', {'east': lin})
        add('wall.right', 'base', (C + AP - WT, Y0, C - s2), (C + AP, Y1, C + s2), 'brass_aged', {'west': lin})
        for k, ang in enumerate((45, -45)):
            add('wall.diag.f%d' % k, 'base', (X0, Y0, z0), (X1, Y1, z1), 'brass_aged', {'south': lin}, rot=('y', ang, (C, Y0, C)))
            add('wall.diag.b%d' % k, 'base', (X0, Y0, C + AP - WT), (X1, Y1, C + AP), 'brass_aged', {'north': lin}, rot=('y', ang, (C, Y0, C)))
        b.octo('floor', 'base', (C, Y0, C), AP - WT + 0.1, 0.6, 'y', 'brass_dark', {'up': lin})
        # base ring, bands, dome and lifting eye
        b.octo('ring.base', 'base', (C, 0.0, C), AP + 0.35, Y0, 'y', 'brass_dark')
        for nm, y in (('low', 1.4), ('high', 9.2)):
            b.octo_ring('band.' + nm, 'base', (C, y, C), AP + 0.25, 0.55, 0.65, 'y', 'verdigris')
        for k, (a, y0, y1, m) in enumerate(((AP + 0.1, Y1, 11.1, 'brass_dark'), (AP - 0.9, 11.1, 11.8, 'verdigris'),
                                            (AP - 2.2, 11.8, 12.4, 'verdigris'), (AP - 3.8, 12.4, 12.9, 'brass'))):
            b.octo('dome.%d' % k, 'base', (C, y0, C), a, y1 - y0, 'y', m, {'down': lin} if k == 0 else None)
        add('eye.top', 'base', (6.7, 14.1, 7.7), (9.3, 14.6, 8.3), 'brass')
        add('eye.l', 'base', (6.7, 12.9, 7.7), (7.2, 14.1, 8.3), 'brass')
        add('eye.r', 'base', (8.8, 12.9, 7.7), (9.3, 14.1, 8.3), 'brass')
        # rivets: a row on each band, round the hatch hole, and down the panel seams
        for k in range(16):
            ang = math.radians(k * 22.5 + 11.25)
            for nm, y in (('low', 1.72), ('high', 9.52)):
                rx, rz = C + (AP + 0.32) * math.sin(ang), C - (AP + 0.32) * math.cos(ang)
                if abs(rz - (C - AP)) < 0.5 and abs(rx - HC[0]) < HA + 0.6 and nm == 'high': continue
                add('rivet.%s.%d' % (nm, k), 'base', (rx - 0.2, y - 0.2, rz - 0.2), (rx + 0.2, y + 0.2, rz + 0.2), 'brass')
        self._panels(b)
        # barnacles low on the panels
        for k, (c, f) in enumerate((((C - AP - 0.05, 2.6, 9.5), '-x'), ((C - AP - 0.05, 3.4, 10.4), '-x'), ((C + AP + 0.05, 2.4, 6.0), '+x'),
                                    ((12.6, 2.2, C + AP + 0.05), '+z'))):
            b.barnacle('barn.%d' % k, 'base', c, 0.5 + 0.1 * (k % 2), f)
        # hinge knuckles on the body, above and below the hatch's
        for nm, (y0, y1) in (('lo', (3.2, 4.4)), ('hi', (6.4, 7.6))):
            add('hinge.%s' % nm, 'base', (PIV[0] - 0.4, y0, PIV[2] - 0.35), (PIV[0] + 0.4, y1, PIV[2] + 0.4), 'brass_dark')
        self._hatch(b)
        self._treasure(b, rnd)
        return b.B

    def _pbox(self, b, name, k, u0, u1, y0, y1, d0, d1, mat, fm=None):
        """A box in panel k's own frame (u along the panel, d out of it); panel k faces 45*k degrees round from the front."""
        if k in (0, 1, 7):
            f, t = (C + u0, y0, C - AP - d1), (C + u1, y1, C - AP - d0)
        elif k in (3, 4, 5):
            f, t = (C - u1, y0, C + AP + d0), (C - u0, y1, C + AP + d1)
        elif k == 2:
            f, t = (C + AP + d0, y0, C + u0), (C + AP + d1, y1, C + u1)
        else:
            f, t = (C - AP - d1, y0, C - u1), (C - AP - d0, y1, C - u0)
        rot = {1: -45, 7: 45, 3: 45, 5: -45}.get(k)
        b.add(name, 'base', f, t, mat, fm, rot=('y', rot, (C, y0, C)) if rot else None)

    def _panels(self, b):
        D, F = 'brass_dark', 'copper'
        for k in range(1, 8):
            p = 'panel.%d.' % k
            # raised frame round a recessed copper field
            self._pbox(b, p + 'frame.top', k, -2.55, 2.55, 8.25, 8.75, 0.0, 0.26, D)
            self._pbox(b, p + 'frame.bot', k, -2.55, 2.55, 2.1, 2.6, 0.0, 0.26, D)
            self._pbox(b, p + 'frame.l', k, -2.55, -2.1, 2.6, 8.25, 0.0, 0.26, D)
            self._pbox(b, p + 'frame.r', k, 2.1, 2.55, 2.6, 8.25, 0.0, 0.26, D)
            self._pbox(b, p + 'field', k, -2.1, 2.1, 2.6, 8.25, 0.0, 0.1, F)
            for j, (uu, yy) in enumerate(((-2.32, 2.35), (2.32, 2.35), (-2.32, 8.5), (2.32, 8.5), (0.0, 2.35), (0.0, 8.5), (-2.32, 5.4), (2.32, 5.4))):
                self._pbox(b, p + 'rivet.%d' % j, k, uu - 0.17, uu + 0.17, yy - 0.17, yy + 0.17, 0.26, 0.42, 'brass')
            if k in (2, 6):
                continue                                       # porthole panels, below
            # an iron anchor on the field
            I = 'iron_wet'
            self._pbox(b, p + 'anchor.shank', k, -0.2, 0.2, 3.7, 7.5, 0.1, 0.32, I)
            self._pbox(b, p + 'anchor.stock', k, -1.0, 1.0, 6.75, 7.1, 0.1, 0.36, I)
            self._pbox(b, p + 'anchor.ring.t', k, -0.38, 0.38, 7.85, 8.05, 0.1, 0.3, I)
            self._pbox(b, p + 'anchor.ring.l', k, -0.38, -0.2, 7.5, 7.85, 0.1, 0.3, I)
            self._pbox(b, p + 'anchor.ring.r', k, 0.2, 0.38, 7.5, 7.85, 0.1, 0.3, I)
            self._pbox(b, p + 'anchor.arms', k, -1.45, 1.45, 3.7, 4.05, 0.1, 0.32, I)
            self._pbox(b, p + 'anchor.fluke.l', k, -1.45, -1.05, 4.05, 4.75, 0.1, 0.34, I)
            self._pbox(b, p + 'anchor.fluke.r', k, 1.05, 1.45, 4.05, 4.75, 0.1, 0.34, I)
        # portholes on the side panels, standing proud of their fields
        for side, x in (('left', C - AP), ('right', C + AP)):
            sg = -1 if side == 'left' else 1
            b.octo('port.%s.glass' % side, 'base', (x + (0.1 if sg > 0 else -0.35), 5.6, C), 1.45, 0.25, 'x', 'sea_glass')
            b.octo_ring('port.%s.bezel' % side, 'base', (x + (0.1 if sg > 0 else -0.55), 5.6, C), 1.8, 0.4, 0.45, 'x', 'brass')
        # a raised rib down every seam (not the two the hatch overlaps), with rivets
        R = AP / math.cos(math.radians(22.5))
        for k in range(8):
            if k in (0, 7): continue
            ang = math.radians(22.5 + 45 * k)
            rx, rz = C + R * math.sin(ang), C - R * math.cos(ang)
            b.add('rib.%d' % k, 'base', (rx - 0.38, 2.0, rz - 0.38), (rx + 0.38, 9.0, rz + 0.38), 'brass_dark')
            for j, y in enumerate((3.0, 5.5, 8.0)):
                b.add('rivet.rib.%d.%d' % (k, j), 'base', (rx - 0.5, y - 0.18, rz - 0.5), (rx + 0.5, y + 0.18, rz + 0.5), 'brass')
        # rivet rings round the dome's lower steps
        for ring, (rad, y) in enumerate(((AP - 0.1, Y1 + 0.55), (AP - 1.1, 11.45))):
            for j in range(16):
                ang = math.radians(j * 22.5 + 11.25)
                rx, rz = C + rad * math.sin(ang), C - rad * math.cos(ang)
                b.add('rivet.dome.%d.%d' % (ring, j), 'base', (rx - 0.18, y - 0.18, rz - 0.18), (rx + 0.18, y + 0.32, rz + 0.18), 'brass')

    def _hatch(self, b):
        add = b.add
        cx, cy = HC
        b.octo('hatch.plate', 'hatch', (cx, cy, 0.2), HA, 0.8, 'z', 'brass', {'south': 'brass_dark'})
        b.octo_ring('hatch.rim', 'hatch', (cx, cy, -0.1), HA + 0.1, 0.45, 0.3, 'z', 'brass_dark')
        b.octo('hatch.glass', 'hatch', (cx, cy, -0.05), 1.6, 0.25, 'z', 'sea_glass')
        b.octo_ring('hatch.bezel', 'hatch', (cx, cy, -0.18), 1.85, 0.32, 0.3, 'z', 'brass_dark')
        for k in range(8):                                   # bolt heads round the hatch
            ang = math.radians(k * 45 + 22.5)
            rx, ry = cx + 2.55 * math.cos(ang), cy + 2.55 * math.sin(ang)
            add('hatch.rivet.%d' % k, 'hatch', (rx - 0.22, ry - 0.22, -0.32), (rx + 0.22, ry + 0.22, -0.1), 'brass')
        add('hatch.knuckle', 'hatch', (PIV[0] - 0.4, 4.4, PIV[2] - 0.35), (PIV[0] + 0.4, 6.4, PIV[2] + 0.4), 'brass_dark')
        add('hatch.arm', 'hatch', (cx + HA - 0.3, 4.9, 0.25), (PIV[0] - 0.4, 5.9, 0.85), 'brass_dark')
        # the valve wheel: an octagonal rim, two spokes, a hub and four grips
        b.octo_ring('wheel.rim', 'wheel', (cx, cy, -0.8), 2.3, 0.38, 0.38, 'z', 'brass')
        add('wheel.spoke.h', 'wheel', (cx - 2.1, cy - 0.17, -0.72), (cx + 2.1, cy + 0.17, -0.48), 'brass')
        add('wheel.spoke.v', 'wheel', (cx - 0.17, cy - 2.1, -0.7), (cx + 0.17, cy + 2.1, -0.46), 'brass')
        b.octo('wheel.hub', 'wheel', (cx, cy, -1.0), 0.6, 0.6, 'z', 'brass_dark')
        add('wheel.post', 'wheel', (cx - 0.3, cy - 0.3, -0.4), (cx + 0.3, cy + 0.3, -0.12), 'brass_dark')
        for k, (dx, dy) in enumerate(((2.3, 0), (-2.3, 0), (0, 2.3), (0, -2.3))):
            add('wheel.grip.%d' % k, 'wheel', (cx + dx - 0.25, cy + dy - 0.25, -1.25), (cx + dx + 0.25, cy + dy + 0.25, -0.8), 'brass_dark')

    def _treasure(self, b, rnd):
        """Packed to the brim and arranged to be seen through the hatch: a high coin heap with a crown on it, ingot pyramids either
        side, goblets, coin stacks, a draped pearl strand and gems; everything inside the inner octagon (apothem AP - WT)."""
        add = b.add
        fy = Y0 + 0.6
        b.octo('treasure.bed', 'base', (C, fy, C), AP - WT - 0.2, 0.7, 'y', 'coins')
        y = fy + 0.7
        for k, a in enumerate((5.4, 4.7, 4.0, 3.3, 2.6, 1.9, 1.2)):              # the heap, highest a little behind centre
            b.octo('treasure.heap.%d' % k, 'base', (C + 0.25 * (k % 2), y, C + 0.4 + 0.12 * k), a, 0.45, 'y', 'coins'); y += 0.45
        crest = y
        # a crown on the heap's crown
        cy = crest - 0.1
        b.octo_ring('treasure.crown.band', 'base', (C, cy, C + 1.2), 1.1, 0.3, 0.7, 'y', 'gold')
        for k in range(8):
            ang = math.radians(45 * k)
            px, pz = C + 1.05 * math.sin(ang), C + 1.2 - 1.05 * math.cos(ang)
            add('treasure.crown.pt.%d' % k, 'base', (px - 0.16, cy + 0.7, pz - 0.16), (px + 0.16, cy + 1.25 + 0.25 * (k % 2), pz + 0.16), 'gold')
        add('treasure.crown.gem', 'base', (C - 0.25, cy + 0.15, C + 0.0), (C + 0.25, cy + 0.6, C + 0.12), 'ruby')
        # ingot pyramids, left and right at the back
        for side, x0 in (('l', C - 5.0), ('r', C + 1.6)):
            for k in range(4):
                for j in range(4 - k):
                    xx = x0 + j * 0.85 + k * 0.42
                    add('treasure.ingot.%s.%d.%d' % (side, k, j), 'base', (xx, fy + 0.7 + k * 0.5, C + 2.4), (xx + 0.78, fy + 1.2 + k * 0.5, C + 4.2), 'gold')
        # goblets either side of the heap, seen through the hatch
        for gx, gz in ((C - 3.3, C - 2.6), (C + 3.4, C - 2.2)):
            gy = fy + 0.7
            for nm, (r, y0, y1), m in (('foot', (0.65, 0.0, 0.25), 'gold'), ('stem', (0.2, 0.25, 1.1), 'gold'), ('knot', (0.34, 0.55, 0.8), 'brass_dark'),
                                       ('cup', (0.45, 1.1, 1.45), 'gold'), ('bowl', (0.62, 1.45, 2.05), 'gold'), ('band', (0.66, 1.65, 1.85), 'brass_dark')):
                add('treasure.goblet.%g.%s' % (gx, nm), 'base', (gx - r, gy + y0, gz - r), (gx + r, gy + y1, gz + r), m)
            add('treasure.goblet.%g.wine' % gx, 'base', (gx - 0.42, gy + 2.05, gz - 0.42), (gx + 0.42, gy + 2.07, gz + 0.42), 'ruby')
        # coin stacks round the edge
        for k, (sx, sz, n) in enumerate(((C - 4.6, C - 0.4, 6), (C + 4.7, C + 0.2, 5), (C - 1.6, C - 4.2, 3), (C + 1.8, C - 4.0, 4))):
            for j in range(n):
                jx, jz = rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1)
                b.disc('treasure.stack.%d.%d' % (k, j), 'base', (sx + jx, fy + 0.7 + 0.25 * j, sz + jz), 0.6, 0.25, 'y', 'coin')
        # gems scattered on the heap, a big aqua gem in front of the crown
        def on(x, z):
            return fy + 0.7 + 0.45 * max(0, sum(1 for a in (5.4, 4.7, 4.0, 3.3, 2.6, 1.9, 1.2) if max(abs(x - C), abs(z - C - 0.6)) < a * 0.95))
        for n, (x, z, m) in enumerate(((C - 2.2, C - 1.2, 'sapphire'), (C + 2.0, C - 0.6, 'emerald'), (C + 0.6, C - 2.4, 'ruby'),
                                       (C - 1.0, C + 1.4, 'emerald'), (C + 1.6, C + 1.8, 'sapphire'), (C - 2.8, C + 0.8, 'ruby'))):
            gy = on(x, z) - 0.1
            add('treasure.gem.%d' % n, 'base', (x - 0.42, gy, z - 0.42), (x + 0.42, gy + 0.55, z + 0.42), m, rot=('y', 45, (x, gy, z)))
            add('treasure.gem.%d.top' % n, 'base', (x - 0.26, gy + 0.55, z - 0.26), (x + 0.26, gy + 0.78, z + 0.26), m, rot=('y', 45, (x, gy, z)))
        gy = on(C, C - 1.6)
        add('treasure.bigem', 'base', (C - 0.7, gy - 0.1, C - 2.3), (C + 0.7, gy + 0.9, C - 0.9), 'aqua_gem', rot=('y', 45, (C, gy, C - 1.6)))
        add('treasure.bigem.top', 'base', (C - 0.42, gy + 0.9, C - 2.02), (C + 0.42, gy + 1.3, C - 1.18), 'aqua_gem', rot=('y', 45, (C, gy, C - 1.6)))
        for n in range(9):                                    # a pearl strand draped down the heap's front
            t = n / 8; x = C - 2.8 + 5.6 * t; z = C - 1.0 - 1.6 * math.sin(t * math.pi)
            b.bead('treasure.pearl.%d' % n, 'base', (x, on(x, z) + 0.2, z), 0.25, 'pearl')
        for n in range(6):                                    # loose coins
            x, z = C + rnd.uniform(-3.8, 3.8), C + rnd.uniform(-3.2, 1.6)
            b.disc('treasure.coin.%d' % n, 'base', (x, on(x, z), z), 0.6, 0.22, 'y', 'coin')

    def curves(self):
        def hatch_opening(t):
            if t < 0.15: return -2.0 * ease_out(t / 0.15)          # unseats with a little pop
            if t < 0.75: return -2.0 + (OPEN - 6 + 2.0) * ease_io(seg(t, 0.15, 0.75))
            return OPEN if t >= 0.999 else OPEN + settle(t - 0.75, -6.0, 0.08, 0.2)

        def hatch_closing(t):
            if t < 0.55: return OPEN * (1 - ease_in(seg(t, 0.0, 0.55)))
            tau = t - 0.55
            return -1.6 * math.sin(math.pi * tau / 0.12) if tau < 0.12 else 0.0     # rebounds outward, never into the body

        return {
            'idle': (2.0, 'loop', {}),
            'unlock': (1.0, 'hold', {'wheel': {'rot': lambda t: -TURNS * ease_io(seg(t, 0.0, 0.8))},
                                     'hatch': {'rot': lambda t: bump(t, 0.8, 1.0, -1.2)}}),
            'opening': (1.0, 'hold', {'hatch': {'rot': hatch_opening}, 'wheel': {'rot': lambda t: -TURNS}}),
            'opened_idle': (2.0, 'loop', {'hatch': {'rot': lambda t: OPEN}, 'wheel': {'rot': lambda t: -TURNS}}),
            'closing': (1.4, 'hold', {'hatch': {'rot': hatch_closing},
                                      'wheel': {'rot': lambda t: -TURNS * (1 - ease_io(seg(t, 0.7, 1.4)))}}),
            'reward_reveal': (0.7, 'once', {'hatch': {'rot': lambda t: OPEN}, 'wheel': {'rot': lambda t: -TURNS}}),
        }


if __name__ == '__main__':
    boxes, _ = rk.write(WaterStrongbox(), sys.argv[1])
    print('water_strongbox', len(boxes), 'cubes')
