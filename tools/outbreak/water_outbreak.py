"""Water dungeon outbreak chest: a carved prismarine coffer the outbreak has taken, four rarities of growing infestation.

A low stone coffer with carved frames and corner posts under a heavy stepped slab lid. Kelp spills from under the lid and hangs down
the front; anemones and sea urchins cling to the stone; crystals of the outbreak, in the rarity's own colour (silver, cyan, sky,
violet - the colours the game already uses for rarity), push up through the lid and the corners, more and larger as rarity rises.
On opening the slab heaves up and bursts back, the crystals flaring.

Rig: base; lid (the slab, turning about its back edge); crystals (on the lid, glowing). Animations as the other chests.

    python water_outbreak.py <out_dir> [rarity...]
"""
import math, random, sys
import rigkit as rk
from rigkit import Builder, Design, ease_io, ease_out, ease_in, ease_back, seg, settle, bump

RARITIES = ['common', 'uncommon', 'rare', 'epic']
CRYSTAL = ['crystal_silver', 'crystal_cyan', 'crystal_sky', 'crystal_violet']
X0, X1, Z0, Z1, H = -0.5, 16.5, 2.0, 14.0, 8.0
LT = 2.2                               # lid thickness
PIV = (8, H, Z1 + 0.35)
OPEN = 108.0


class WaterOutbreak(Design):
    dense = ('kelp', 'anem', 'urchin', 'crys', 'treasure', 'glyph')

    def __init__(self, rarity):
        self.r = RARITIES.index(rarity)
        self.name = 'water_outbreak_' + rarity
        self.cry = CRYSTAL[self.r]
        self.parts = {'base': {'pivot': (8, 0, 8), 'parent': None, 'axis': None},
                      'lid': {'pivot': PIV, 'parent': None, 'axis': 'x'},
                      'crystals': {'pivot': (8, H + LT, 8), 'parent': 'lid', 'axis': None, 'glow': True}}

    def build(self):
        b = Builder(self.dense); add = b.add
        rnd = random.Random(101 + self.r)
        S, D, L_ = 'prism_dark', 'prismarine', 'stone'
        lin = 'prism_dark'
        # the coffer: a solid floor, walls round a tub, a plinth course and a cornice course in dark stone
        add('body', 'base', (X0, 0.0, Z0), (X1, 6.4, Z1), S)
        for nm, f, t, inner in (('front', (X0, 6.4, Z0), (X1, H, Z0 + 1.0), 'south'), ('back', (X0, 6.4, Z1 - 1.0), (X1, H, Z1), 'north'),
                                ('west', (X0, 6.4, Z0 + 1.0), (X0 + 1.0, H, Z1 - 1.0), 'east'), ('east', (X1 - 1.0, 6.4, Z0 + 1.0), (X1, H, Z1 - 1.0), 'west')):
            add('wall.' + nm, 'base', f, t, S, {inner: lin, 'up': D})
        add('plinth', 'base', (X0 - 0.35, 0.0, Z0 - 0.35), (X1 + 0.35, 1.0, Z1 + 0.35), L_)
        add('cornice', 'base', (X0 - 0.25, 7.1, Z0 - 0.25), (X1 + 0.25, H - 0.05, Z1 + 0.25), L_)
        # corner posts and carved frames on the long faces
        for i, (cx0, cx1) in enumerate(((X0 - 0.45, X0 + 1.4), (X1 - 1.4, X1 + 0.45))):
            for j, (cz0, cz1) in enumerate(((Z0 - 0.45, Z0 + 1.4), (Z1 - 1.4, Z1 + 0.45))):
                add('post.%d%d' % (i, j), 'base', (cx0, 0.0, cz0), (cx1, H - 0.05, cz1), D)
        for side, z in (('front', Z0), ('back', Z1)):
            sg = -1 if side == 'front' else 1
            zz = (z - 0.25, z) if sg < 0 else (z, z + 0.25)
            for x0, x1 in ((1.6, 6.6), (9.4, 14.4)):
                add('frame.%s.%g.top' % (side, x0), 'base', (x0, 5.8, zz[0]), (x1, 6.3, zz[1]), D)
                add('frame.%s.%g.bot' % (side, x0), 'base', (x0, 1.6, zz[0]), (x1, 2.1, zz[1]), D)
                add('frame.%s.%g.l' % (side, x0), 'base', (x0, 2.1, zz[0]), (x0 + 0.5, 5.8, zz[1]), D)
                add('frame.%s.%g.r' % (side, x0), 'base', (x1 - 0.5, 2.1, zz[0]), (x1, 5.8, zz[1]), D)
        # the glyph on the front: a ring of dark stone round an outbreak crystal
        b.octo_ring('glyph.ring', 'base', (8.0, 4.0, Z0 - 0.3), 1.6, 0.4, 0.3, 'z', L_)
        add('glyph.core', 'base', (7.4, 3.4, Z0 - 0.45), (8.6, 4.6, Z0 - 0.05), self.cry)
        self._lid(b, rnd)
        self._growth(b, rnd)
        self._treasure(b, rnd)
        return b.B

    def _lid(self, b, rnd):
        add = b.add
        y0 = H
        add('lid.slab', 'lid', (X0 - 0.3, y0, Z0 - 0.3), (X1 + 0.3, y0 + 1.2, PIV[2]), 'stone', {'down': 'prism_dark'})
        add('lid.step', 'lid', (X0 + 0.5, y0 + 1.2, Z0 + 0.5), (X1 - 0.5, y0 + LT, Z1 - 0.5), 'prismarine')
        add('lid.ridge', 'lid', (X0 + 2.0, y0 + LT, 6.8), (X1 - 2.0, y0 + LT + 0.5, 9.2), 'prism_dark')
        D = 'prism_dark'
        for x in (1.0, 15.0):                                   # carved bosses on the step's ends
            add('lid.boss.%g' % x, 'lid', (x - 0.6, y0 + 1.2, 7.2), (x + 0.6, y0 + LT + 0.3, 8.8), D)

    def _crystal(self, b, name, part, base, height, width, tilt, mat):
        """An outbreak crystal: a column narrowing in two steps to a point, leaning by tilt = (axis, angle) about its foot."""
        x, y, z = base
        rot = (tilt[0], tilt[1], (x, y, z)) if tilt else None
        for k, (h0, h1, f) in enumerate(((-0.3, 0.62, 1.0), (0.62, 0.85, 0.62), (0.85, 1.0, 0.28))):
            w = width * f
            y0 = y + h0 if h0 < 0 else y + height * h0
            b.add('%s.%d' % (name, k), part, (x - w / 2, y0, z - w / 2), (x + w / 2, y + height * h1, z + w / 2), mat, rot=rot)

    def _cluster(self, b, name, part, base, height, width, mat, lean):
        """A main crystal and two smaller ones leaning out from its foot."""
        x, y, z = base
        self._crystal(b, name + '.m', part, (x, y, z), height, width, lean, mat)
        self._crystal(b, name + '.a', part, (x + width * 0.75, y, z + width * 0.3), height * 0.6, width * 0.7, ('z', -22.5), mat)
        self._crystal(b, name + '.b', part, (x - width * 0.5, y, z - width * 0.7), height * 0.48, width * 0.62, ('x', -22.5), mat)

    def _vein(self, b, name, part, start, steps, y, mat, lift=0.0):
        """A glowing vein across a surface: a chain of thin segments, each (dx, dz), lying on the plane y."""
        x, z = start
        for k, (dx, dz) in enumerate(steps):
            x1, z1 = x + dx, z + dz
            d = lift + 0.04 * (k % 2)                # alternate segments (and each vein) sit a little higher: joints never share a plane
            b.add('%s.%d' % (name, k), part, (min(x, x1) - 0.16, y - 0.04 + d, min(z, z1) - 0.16), (max(x, x1) + 0.16, y + 0.08 + d, max(z, z1) + 0.16), mat)
            x, z = x1, z1

    def _growth(self, b, rnd):
        r = self.r
        top = H + LT
        # crystals: through the lid (glowing, ride the lid) and up the corners of the coffer
        spots = [(2.6, 4.2), (13.6, 11.6), (12.8, 4.0), (3.2, 11.8), (8.0, 4.6), (10.4, 11.4), (5.4, 10.6), (14.6, 7.0)]
        tilts = [('z', 22.5), ('x', -22.5), ('z', -22.5), ('x', 22.5), None, ('z', -22.5), ('x', 22.5), ('z', -22.5)]
        n_cl = (1, 2, 3, 4)[r]
        for k in range(n_cl):
            x, z = spots[k]
            h = 2.6 + 0.55 * r + rnd.uniform(-0.3, 0.3); w = 1.0 + 0.14 * r
            self._cluster(b, 'crys.lid.%d' % k, 'crystals', (x, top - 0.1, z), h, w, self.cry, tilts[k])
            sgx = 1 if x < 8 else -1                            # veins spreading from the cluster across the lid
            for j, steps in enumerate((((1.6, 0), (0.6, 1.2), (1.4, 0.4)), ((0, -1.4), (-1.0, -0.8)), ((-1.8, 0.2), (-0.7, 1.1)))[:1 + r]):
                self._vein(b, 'crys.vein.%d.%d' % (k, j), 'crystals', (x, z), [(dx * sgx, dz) for dx, dz in steps], top, self.cry, lift=0.09 * j)
        for k, (x, z, tl) in enumerate(((X0 - 0.2, Z0 - 0.2, ('z', 22.5)), (X1 + 0.2, Z1 + 0.2, ('z', -22.5)),
                                        (X1 + 0.2, Z0 - 0.2, ('x', -22.5)), (X0 - 0.2, Z1 + 0.2, ('x', 22.5)))[:1 + r]):
            self._cluster(b, 'crys.base.%d' % k, 'base', (x, 0.4, z), 2.8 + 0.6 * r, 0.95 + 0.12 * r, self.cry, tl)
        zf = Z0 - 0.06                                          # veins on the coffer's face, out from the glyph through the frames
        segs = [((8.0, 2.6), [(0, -1.2), (-1.4, -0.6), (-0.8, 0)]), ((8.0, 5.4), [(1.0, 0.9), (1.6, 0.2), (0.6, 0.8)]),
                ((6.6, 4.0), [(-1.8, 0.3), (-1.2, -0.9)]), ((9.4, 4.0), [(1.6, -0.6), (1.4, 0.5)])][:1 + r]
        for k, ((x, y), steps) in enumerate(segs):
            for j, (dx, dy) in enumerate(steps):
                x1, y1 = x + dx, y + dy
                d = 0.04 * (j % 2)
                b.add('vein.front.%d.%d' % (k, j), 'base', (min(x, x1) - 0.16, min(y, y1) - 0.16, zf - 0.1 - d), (max(x, x1) + 0.16, max(y, y1) + 0.16, zf - d), self.cry)
                x, y = x1, y1
        # kelp spilling from under the lid down the front, more with rarity
        for k in range(3 + r):
            x = 1.4 + k * (13.0 / (2 + r)) + rnd.uniform(-0.4, 0.4)
            y = H - 0.05; n = 3 + (k + r) % 3
            for s_ in range(n):
                dx = 0.3 * math.sin(s_ * 1.4 + k)
                b.add('kelp.%d.%d' % (k, s_), 'base', (x + dx - 0.32, y - 1.25, Z0 - 0.6), (x + dx + 0.32, y, Z0 - 0.35), 'kelp')
                y -= 1.15
            b.add('kelp.%d.lid' % k, 'lid', (x - 0.32, H + 0.4, Z0 - 0.62), (x + 0.32, H + 1.25, Z0 - 0.32), 'kelp')
            b.add('kelp.%d.top' % k, 'lid', (x - 0.32, H + LT - 0.05, Z0 - 0.32), (x + 0.32, H + LT + 0.12, Z0 + 1.6 + 0.4 * (k % 2)), 'kelp')
        # anemones (uncommon and up): a stump with a crown of tentacles
        if r >= 1:
            for k, (x, z, part, y) in enumerate(((1.4, 12.6, 'lid', top), (15.0, 3.4, 'base', 1.0), (X1 + 0.2, 0.0, 'base', 0.0))[:r + (r > 1)]):
                if part == 'base' and k == 2: x, z, y = 6.2, Z0 - 0.9, 0.0
                p = 'crystals' if part == 'lid' else part
                b.add('anem.%d.stump' % k, p if part == 'base' else 'lid', (x - 0.55, y - 0.05, z - 0.55), (x + 0.55, y + 0.9, z + 0.55), 'coral_pink')
                for j, (dx, dz) in enumerate(((-0.4, 0), (0.4, 0), (0, -0.4), (0, 0.4), (0, 0))):
                    hh = 0.7 if j < 4 else 1.0
                    b.add('anem.%d.t%d' % (k, j), p if part == 'base' else 'lid', (x + dx - 0.15, y + 0.9, z + dz - 0.15),
                          (x + dx + 0.15, y + 0.9 + hh, z + dz + 0.15), 'coral_red')
        # sea urchins at the foot (rare and up): a dark ball with spines
        if r >= 2:
            for k, (x, z) in enumerate(((3.2, Z0 - 1.2), (12.4, Z1 + 1.2), (X1 + 1.2, 8.0))[:r - 1 + 1]):
                b.bead('urchin.%d' % k, 'base', (x, 0.6, z), 0.6, 'black')
                spine = 'crystal_violet' if self.r == 3 else 'iron_wet'
                b.add('urchin.%d.sx' % k, 'base', (x - 1.25, 0.53, z - 0.07), (x + 1.25, 0.67, z + 0.07), spine)
                b.add('urchin.%d.sz' % k, 'base', (x - 0.07, 0.53, z - 1.25), (x + 0.07, 0.67, z + 1.25), spine)
                for j, ang in enumerate((45, -45)):
                    b.add('urchin.%d.sd%d' % (k, j), 'base', (x - 1.25, 0.53, z - 0.07), (x + 1.25, 0.67, z + 0.07), spine, rot=('y', ang, (x, 0.6, z)))
                b.add('urchin.%d.up' % k, 'base', (x - 0.07, 0.6, z - 0.07), (x + 0.07, 1.75, z + 0.07), spine)
                for j, ang in enumerate((45, -45)):
                    b.add('urchin.%d.u%d' % (k, j), 'base', (x - 0.07, 0.6, z - 0.07), (x + 0.07, 1.6, z + 0.07), spine, rot=('x', ang, (x, 0.6, z)))

    def _treasure(self, b, rnd):
        bed = 7.2
        b.add('treasure.bed', 'base', (X0 + 1.0, 6.4, Z0 + 1.0), (X1 - 1.0, bed, Z1 - 1.0), 'coins')
        y = bed
        for k, (ax, az) in enumerate(((6.0, 4.0), (4.6, 3.0), (3.0, 2.0))[:1 + (self.r + 1) // 2]):
            b.add('treasure.heap.%d' % k, 'base', (8 - ax, y, 8 - az), (8 + ax, y + 0.35, 8 + az), 'coins'); y += 0.35
        for n in range(1 + self.r):
            x, z = 8 + rnd.uniform(-4, 4), 8 + rnd.uniform(-2.5, 2.5)
            b.add('treasure.gem.%d' % n, 'base', (x - 0.45, y, z - 0.45), (x + 0.45, y + 0.6, z + 0.45), self.cry, rot=('y', 45, (x, y, z)))

    def curves(self):
        def lid_opening(t):          # heaves up, then bursts back past open and drops onto its stop
            if t < 0.2: return 4.0 * ease_out(t / 0.2)
            if t < 0.6: return 4.0 + (OPEN + 10 - 4.0) * ease_in(seg(t, 0.2, 0.6))
            return OPEN if t >= 0.999 else OPEN + settle(t - 0.6, 10.0, 0.07, 0.18)

        def lid_closing(t):
            if t < 0.15: return OPEN + 3 * ease_io(seg(t, 0, 0.15))
            if t < 0.55: return (OPEN + 3) * (1 - seg(t, 0.15, 0.55) ** 2)
            tau = t - 0.55
            if tau < 0.1: return 2.5 * math.sin(math.pi * tau / 0.1)
            if tau < 0.17: return 0.7 * math.sin(math.pi * (tau - 0.1) / 0.07)
            return 0.0

        def shudder(t):              # the slab rattles on the coffer (only ever upward)
            return 1.4 * abs(math.sin(t * 38)) * (1 - seg(t, 0.2, 0.8)) if t < 0.8 else 0.0

        flare = lambda amp, t0, t1: (lambda t: 1 + amp * math.sin(math.pi * seg(t, t0, t1)) ** 2)
        pulse = lambda amp: (lambda t: 1 + amp * (1 - math.cos(2 * math.pi * t / 2.0)) / 2)
        return {
            'idle': (2.0, 'loop', {'crystals': {'scale': pulse(0.03)}}),
            'unlock': (0.8, 'hold', {'lid': {'rot': shudder}, 'crystals': {'scale': flare(0.12, 0.0, 0.8)}}),
            'opening': (1.0, 'hold', {'lid': {'rot': lid_opening}, 'crystals': {'scale': flare(0.2, 0.15, 0.6)}}),
            'opened_idle': (2.0, 'loop', {'lid': {'rot': lambda t: OPEN}, 'crystals': {'scale': pulse(0.05)}}),
            'closing': (1.0, 'hold', {'lid': {'rot': lid_closing}, 'crystals': {'scale': lambda t: 1.0}}),
            'reward_reveal': (0.7, 'once', {'lid': {'rot': lambda t: OPEN}, 'crystals': {'scale': flare(0.25, 0.0, 0.5)}}),
        }


if __name__ == '__main__':
    out = sys.argv[1]
    for r in (sys.argv[2:] or RARITIES):
        boxes, _ = rk.write(WaterOutbreak(r), out)
        print(r, len(boxes), 'cubes')
