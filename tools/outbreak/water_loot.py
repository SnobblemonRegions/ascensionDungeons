"""Water dungeon loot chest, four rarities on one silhouette: a barrel-lidded sea chest that grows richer and stranger as it rises.

    common    the wreck chest       driftwood bleached by salt, rusted iron bands and padlock, barnacles, a tangle of kelp
    uncommon  the captain's chest   oiled ship's timber, brass bands and corner caps gone green at the edges, a pearl set in the hasp
    rare      the reef chest        the captain's chest taken by the reef: coral branching over lid and corners, a starfish, sea-glass
    epic      the abyssal reliquary dark abyss-wood, carved prismarine corner pillars, silver bands inlaid with glowing sea-glass,
                                    a scallop crest on the lid and a great aqua gem in the hasp

Rig: base; lid (hinged at the back); hasp (hangs from the lid over the lock plate and swings up to unlock); gem (uncommon and up,
set in the hasp, glows). Animations as the Golden Sovereign's: unlock, opening, opened_idle, closing, reward_reveal, idle.

    python water_loot.py <out_dir> [rarity...]
"""
import math, random, sys
import rigkit as rk
from rigkit import Builder, Design, ease_io, ease_out, ease_in, ease_back, seg, settle, bump

RARITIES = ['common', 'uncommon', 'rare', 'epic']
X0, X1, Z0, Z1, H = -1.0, 17.0, 2.0, 14.0, 9.0          # body
A, BH, OFF, TC = 6.0, 4.6, 0.15, 0.8                    # lid profile: half depth, height, offset, shell thickness
PIVOT_LID = (8, H, 14.75)                               # outer back corner of the seam: nothing of the lid behind or below it
HINGES = (2.1, 13.9)
BANDS = ((3.6, 4.8), (11.2, 12.4))
OPEN, HASP_UP = 105.0, 100.0


class WaterLoot(Design):
    domes = []
    flat = ('lid.plate', 'lid.band')
    dense = ('treasure', 'gem', 'hasp.lock', 'coral', 'star', 'barn', 'crest')

    def __init__(self, rarity):
        self.r = RARITIES.index(rarity)
        self.name = 'water_loot_' + rarity
        self.wood = ['driftwood', 'ship_wood', 'ship_wood', 'abyss_wood'][self.r]
        self.metal = ['iron_wet', 'brass', 'brass', 'silver'][self.r]
        self.trim = ['iron_wet', 'verdigris', 'verdigris', 'prismarine'][self.r]       # corner pieces
        self.gem = [None, 'pearl', 'sea_glass', 'aqua_gem'][self.r]
        self.parts = {'base': {'pivot': (8, 0, 8), 'parent': None, 'axis': None},
                      'lid': {'pivot': PIVOT_LID, 'parent': None, 'axis': 'x'},
                      'hasp': {'pivot': (8, 9.55, 1.45), 'parent': 'lid', 'axis': 'x'}}
        if self.gem: self.parts['gem'] = {'pivot': (8, 6.6, 0.95), 'parent': 'hasp', 'axis': None}
        self.domes = [(('lid.plate', 'lid.band', 'lid.end', 'lid.medal'), H, 8.0, BH + 0.2, A + 0.3)]

    # ------------------------------------------------------------------------------------------------------------- geometry
    def build(self):
        b = Builder(self.dense); add = b.add
        W, M, T = self.wood, self.metal, self.trim
        rnd = random.Random(7 + self.r)
        lining = 'velvet_sea'
        # body: solid to the coin bed, a tub above it lined inside, planks running along x
        add('body', 'base', (X0, 0, Z0), (X1, 7.4, Z1), W, grain='x')
        rim = {'up': M}
        add('body.wall.front', 'base', (X0, 7.4, Z0), (X1, H, Z0 + 0.8), W, {**rim, 'south': lining}, grain='x')
        add('body.wall.back', 'base', (X0, 7.4, Z1 - 0.8), (X1, H, Z1), W, {**rim, 'north': lining}, grain='x')
        add('body.wall.west', 'base', (X0, 7.4, Z0 + 0.8), (X0 + 0.8, H, Z1 - 0.8), W, {**rim, 'east': lining}, grain='z')
        add('body.wall.east', 'base', (X1 - 0.8, 7.4, Z0 + 0.8), (X1, H, Z1 - 0.8), W, {**rim, 'west': lining}, grain='z')
        # bands round the bottom and the top, straps up the faces under the lid's bands
        for nm, y0, y1 in (('low', 0.0, 0.9), ('top', 8.1, 8.95)):
            add('band.%s.front' % nm, 'base', (X0 - 0.2, y0, Z0 - 0.2), (X1 + 0.2, y1, Z0 + 0.4), M)
            add('band.%s.back' % nm, 'base', (X0 - 0.2, y0, Z1 - 0.4), (X1 + 0.2, y1, Z1 + 0.2), M)
            add('band.%s.west' % nm, 'base', (X0 - 0.2, y0, Z0 + 0.4), (X0 + 0.4, y1, Z1 - 0.4), M)
            add('band.%s.east' % nm, 'base', (X1 - 0.4, y0, Z0 + 0.4), (X1 + 0.2, y1, Z1 - 0.4), M)
        for x0, x1 in BANDS:
            add('strap.front.%g' % x0, 'base', (x0, 0.9, Z0 - 0.15), (x1, 8.1, Z0 + 0.2), M)
            add('strap.back.%g' % x0, 'base', (x0, 0.9, Z1 - 0.2), (x1, 8.1, Z1 + 0.15), M)
            cx = (x0 + x1) / 2
            if self.r == 3:                                 # epic: a glowing sea-glass inlay down each strap
                add('inlay.f.%g' % x0, 'base', (cx - 0.22, 1.4, Z0 - 0.27), (cx + 0.22, 7.6, Z0 - 0.15), 'sea_glass')
                add('inlay.b.%g' % x0, 'base', (cx - 0.22, 1.4, Z1 + 0.15), (cx + 0.22, 7.6, Z1 + 0.27), 'sea_glass')
                continue
            for k, y in enumerate((2.2, 4.5, 6.8)):         # rivet heads down each strap
                add('rivet.f.%g.%d' % (x0, k), 'base', (cx - 0.22, y - 0.22, Z0 - 0.32), (cx + 0.22, y + 0.22, Z0 - 0.15), M)
                add('rivet.b.%g.%d' % (x0, k), 'base', (cx - 0.22, y - 0.22, Z1 + 0.15), (cx + 0.22, y + 0.22, Z1 + 0.32), M)
        for k, x in enumerate((1.6, 6.0, 10.0, 14.4)):       # and along the bands
            for nm, y in (('low', 0.45), ('top', 8.52)):
                add('rivet.%s.%d' % (nm, k), 'base', (x - 0.22, y - 0.22, Z0 - 0.37), (x + 0.22, y + 0.22, Z0 - 0.2), M)
        # corners
        for i, (cx0, cx1) in enumerate(((X0 - 0.3, X0 + 1.5), (X1 - 1.5, X1 + 0.3))):
            for j, (cz0, cz1) in enumerate(((Z0 - 0.3, Z0 + 1.5), (Z1 - 1.5, Z1 + 0.3))):
                k = '%d%d' % (i, j)
                if self.r < 3:
                    add('corner.' + k, 'base', (cx0, 0.0, cz0), (cx1, 9.0, cz1), T if self.r else M)
                    if self.r:            # brass caps over the verdigris guards
                        add('corner.cap.' + k, 'base', (cx0 - 0.15, 7.9, cz0 - 0.15), (cx1 + 0.15, 9.0, cz1 + 0.15), M)
                        add('corner.foot.' + k, 'base', (cx0 - 0.15, 0.0, cz0 - 0.15), (cx1 + 0.15, 1.1, cz1 + 0.15), M)
                else:                     # epic: carved prismarine pillars with dark caps and a glowing sea-glass rune
                    add('corner.' + k, 'base', (cx0 - 0.3, 0.0, cz0 - 0.3), (cx1 + 0.3, 9.0, cz1 + 0.3), 'prismarine')
                    add('corner.cap.' + k, 'base', (cx0 - 0.5, 8.2, cz0 - 0.5), (cx1 + 0.5, 9.0, cz1 + 0.5), 'prism_dark')
                    add('corner.foot.' + k, 'base', (cx0 - 0.5, 0.0, cz0 - 0.5), (cx1 + 0.5, 0.9, cz1 + 0.5), 'prism_dark')
                    fz = (cz0 - 0.45, cz0 - 0.3) if j == 0 else (cz1 + 0.3, cz1 + 0.45)
                    add('corner.rune.' + k, 'base', (cx0 + 0.4, 2.2, fz[0]), (cx1 - 0.4, 6.8, fz[1]), 'sea_glass')
        # lock plate and keyhole
        add('lock.plate', 'base', (6.3, 2.8, Z0 - 0.35), (9.7, 7.7, Z0 + 0.1), M)
        add('lock.hole', 'base', (7.7, 3.4, Z0 - 0.45), (8.3, 4.6, Z0 - 0.35), 'black')
        # side handles: brackets and a bar (rope on the wreck, metal after)
        for side, x in (('west', X0 - 0.2), ('east', X1 + 0.2)):
            s = -1 if side == 'west' else 1
            xa, xb = (x - 0.45, x) if s < 0 else (x, x + 0.45)
            xc, xd = (x - 0.95, x - 0.45) if s < 0 else (x + 0.45, x + 0.95)
            for z0 in (5.4, 10.0):
                add('handle.bracket.%s.%g' % (side, z0), 'base', (xa, 5.5, z0), (xb, 6.9, z0 + 0.6), M)
            add('handle.bar.%s' % side, 'base', (xc, 5.9, 5.4), (xd, 6.5, 10.6), 'rope' if self.r == 0 else M)
        # back hinges (base knuckles round the axis, strap down the back)
        py, pz = PIVOT_LID[1], PIVOT_LID[2]
        for c in HINGES:
            for k, (x0, x1) in enumerate(((c - 0.9, c - 0.3), (c + 0.3, c + 0.9))):
                add('hinge.knuckle.%g.%d' % (c, k), 'base', (x0, py - 0.35, pz - 0.35), (x1, py + 0.35, pz + 0.35), M)
            add('hinge.strap.%g' % c, 'base', (c - 0.6, 5.6, Z1 + 0.1), (c + 0.6, py - 0.35, Z1 + 0.4), M)

        self._lid(b)
        self._hasp(b)
        self._sea(b, rnd)
        self._treasure(b, rnd)
        return b.B

    def _lid(self, b):
        W, M = self.wood, self.metal
        pc, hc = b.poly(A, BH, OFF)
        pr, hr = b.poly(A + 0.35, BH + 0.3, OFF)
        base = (H, 8.0)
        for k, (p1, p2) in enumerate(zip(pc, pc[1:])):
            b.plate('lid.plate.%d' % k, 'lid', p1, p2, X0, X1, TC, W, {'in': 'velvet_sea'}, base=base, rim=M)
        b.B[-1].grain = 'x'
        for bx in b.B:
            if bx.name.startswith('lid.plate'): bx.grain = 'x'
        for k, (p1, p2) in enumerate(zip(pr, pr[1:])):
            t = [90, 45, 22.5, 0, 22.5, 45, 90][k]
            Tk = hr[t] - hc[t] + TC - 0.1
            for x0, x1 in ((X0 - 0.3, X0 + 1.0),) + BANDS + ((X1 - 1.0, X1 + 0.3),):
                b.plate('lid.band.%g.%d' % (x0, k), 'lid', p1, p2, x0, x1, Tk, M, {'in': 'velvet_sea'}, base=base, rim=M)
        if self.r == 3:
            pi_, _ = b.poly(A + 0.35, BH + 0.3, OFF + 0.08)
            for x0, x1 in BANDS:
                cx = (x0 + x1) / 2
                for k, (p1, p2) in enumerate(zip(pi_, pi_[1:])):
                    b.plate('lid.inlay.%g.%d' % (x0, k), 'lid', p1, p2, cx - 0.22, cx + 0.22, 0.12, 'sea_glass', {}, base=base, rim='sea_glass')
        pf, _ = b.poly(A, BH, OFF - 0.45)
        b.fill('lid.endwall.w', 'lid', pf, X0 - 0.2, X0 + 1.0, W, {'east': 'velvet_sea'}, base=base)
        b.fill('lid.endwall.e', 'lid', pf, X1 - 1.0, X1 + 0.2, W, {'west': 'velvet_sea'}, base=base)
        for bx in b.B:
            if bx.name.startswith('lid.endwall'): bx.grain = 'z'
        if self.r >= 1:                   # a medallion on each end
            for side, ef in (('west', X0 - 0.3), ('east', X1 + 0.3)):
                s = -1 if side == 'west' else 1
                lo = lambda d0, d1: (ef - d1, ef - d0) if s < 0 else (ef + d0, ef + d1)
                cy = H + 1.9
                b.add('lid.medal.%s' % side, 'lid', (lo(0, 0.25)[0], cy - 1.1, 6.9), (lo(0, 0.25)[1], cy + 1.1, 9.1), M)
                if self.gem:
                    b.add('lid.medal.gem.%s' % side, 'lid', (lo(0.25, 0.45)[0], cy - 0.5, 7.5), (lo(0.25, 0.45)[1], cy + 0.5, 8.5), self.gem)
        # hasp mount on the lid front, hinge knuckle and strap at the back
        b.add('lid.hasp.mount', 'lid', (7.0, H, 1.45), (9.0, H + 1.6, 1.95), M)
        py, pz = PIVOT_LID[1], PIVOT_LID[2]
        for c in HINGES:
            b.add('lid.hinge.%g' % c, 'lid', (c - 0.28, py - 0.35, pz - 0.35), (c + 0.28, py + 0.35, pz + 0.35), M)
            b.add('lid.hinge.strap.%g' % c, 'lid', (c - 0.2, py + 0.35, 13.9), (c + 0.2, py + 1.8, 14.45), M)
        # epic: a scallop crest on the ridge, five ribs fanned about z on a prismarine socket
        if self.r == 3:
            top = H + hc[0]
            b.add('lid.crest.socket', 'lid', (6.6, top - 0.1, 7.2), (9.4, top + 0.6, 8.8), 'prism_dark')
            for k, ang in enumerate((-45, -22.5, 0, 22.5, 45)):
                ln = 3.2 - 0.5 * abs(ang) / 22.5
                b.add('lid.crest.rib.%d' % k, 'lid', (7.7, top + 0.4, 7.6), (8.3, top + 0.4 + ln, 8.4), 'silver', rot=('z', ang, (8, top + 0.4, 8)))
            b.add('lid.crest.pearl', 'lid', (7.55, top + 0.45, 7.45), (8.45, top + 1.35, 8.55), 'pearl')

    def _hasp(self, b):
        M = self.metal
        # the hasp strap hangs from its hinge on the lid front down over the lock plate
        b.add('hasp.strap', 'hasp', (7.3, 5.2, 1.0), (8.7, 9.55, 1.45), M)
        b.add('hasp.knuckle', 'hasp', (7.4, 9.2, 1.1), (8.6, 9.9, 1.8), M)
        if self.r == 0:               # a rusted padlock hanging off the hasp
            b.add('hasp.lock.shackle.l', 'hasp', (7.25, 4.6, 0.75), (7.55, 5.6, 1.05), M)
            b.add('hasp.lock.shackle.r', 'hasp', (8.45, 4.6, 0.75), (8.75, 5.6, 1.05), M)
            b.add('hasp.lock.shackle.t', 'hasp', (7.25, 5.6, 0.75), (8.75, 5.9, 1.05), M)
            b.add('hasp.lock.body', 'hasp', (6.9, 2.9, 0.5), (9.1, 4.7, 1.3), 'verdigris')
            b.add('hasp.lock.hole', 'hasp', (7.85, 3.3, 0.42), (8.15, 4.0, 0.5), 'black')
        else:                          # a setting for the gem
            b.add('hasp.setting', 'hasp', (6.95, 5.6, 0.75), (9.05, 7.6, 1.0), M)
            for x0, y0 in ((6.85, 5.5), (8.75, 5.5), (6.85, 7.3), (8.75, 7.3)):
                b.add('hasp.prong.%g.%g' % (x0, y0), 'hasp', (x0, y0, 0.55), (x0 + 0.4, y0 + 0.4, 0.8), M)
            g = self.gem; big = 0.15 * self.r
            if g == 'pearl':
                b.bead('gem.pearl', 'gem', (8.0, 6.6, 0.45), 0.62, 'pearl')
            else:
                b.add('gem.body', 'gem', (7.25 - big, 5.9 - big, 0.45), (8.75 + big, 7.3 + big, 0.8), g)
                b.add('gem.face', 'gem', (7.6 - big / 2, 6.25 - big / 2, 0.2), (8.4 + big / 2, 6.95 + big / 2, 0.45), g)

    def _sea(self, b, rnd):
        """Barnacles and kelp on the wreck, coral and a starfish on the reef chest."""
        if self.r == 0:
            for k, (c, facing) in enumerate((((X0 - 0.2, 0.9, 4.2), '-x'), ((X0 - 0.2, 1.7, 5.4), '-x'), ((X0 - 0.2, 0.9, 6.1), '-x'),
                                              ((1.4, 0.9, Z0 - 0.2), '-z'), ((2.6, 1.6, Z0 - 0.2), '-z'), ((15.0, 1.2, Z0 - 0.2), '-z'),
                                              ((X1 + 0.2, 1.0, 11.5), '+x'), ((X1 + 0.2, 2.0, 12.2), '+x'))):
                b.barnacle('barn.%d' % k, 'base', c, 0.55 + 0.15 * (k % 3), facing)
            for k, (x, z0) in enumerate(((14.6, Z0 - 0.35), (15.4, Z0 - 0.4), (16.3, Z0 - 0.3))):     # kelp hanging down the front corner
                y = 8.9; seg_n = 4 + k
                for s_ in range(seg_n):
                    dx = 0.25 * math.sin(s_ * 1.3 + k)
                    b.add('kelp.%d.%d' % (k, s_), 'base', (x + dx - 0.3, y - 1.2, z0 - 0.15), (x + dx + 0.3, y, z0), 'kelp')
                    y -= 1.1
            top = H + BH + OFF
            for k, (x, z) in enumerate(((1.8, 7.2), (2.9, 8.4), (14.2, 6.6))):     # barnacles on the lid's crown
                b.barnacle('barn.lid.%d' % k, 'lid', (x, top, z), 0.5 + 0.12 * k, '+y')
            for k, x in enumerate((6.2, 7.0)):                               # a strand of kelp lying over the lid, down the front
                for s_, (y0, y1, z0, z1) in enumerate(((top, top + 0.15, 6.0, 9.6), (top - 1.4, top + 0.12, 3.2, 6.1))):
                    b.add('kelp.lid.%d.%d' % (k, s_), 'lid', (x + 0.3 * k, y0, z0), (x + 0.3 * k + 0.6, y1, z1), 'kelp')
        if self.r == 2:
            top = H + BH + OFF
            # the reef has taken the front-left of the lid: a brain coral with branches rising behind it
            b.bead('coral.brain.a', 'lid', (1.2, top + 0.3, 7.0), 1.05, 'coral_pink')
            self._coral(b, 'coral.a1', 'lid', (2.4, top - 0.05, 8.2), 2.8, 'coral_red', rnd, w=0.75)
            self._coral(b, 'coral.a2', 'lid', (0.6, top - 0.05, 8.8), 2.0, 'coral_gold', rnd, w=0.65)
            # a sea fan standing on the right end
            for k, (dx, ln) in enumerate(((-0.9, 2.0), (0.0, 2.6), (0.9, 2.1))):
                b.add('coral.fan.%d' % k, 'lid', (15.0 + dx - 0.25, top - 0.05, 8.6), (15.0 + dx + 0.25, top - 0.05 + ln, 8.85), 'coral_red',
                      rot=('z', -22.5 * (k - 1), (15.0, top, 8.7)))
            b.add('coral.fan.web', 'lid', (13.9, top + 0.4, 8.65), (16.1, top + 1.7, 8.8), 'coral_red')
            # branches climbing the front-right and back-left corners, brain coral at their feet
            self._coral(b, 'coral.c1', 'base', (X1 + 0.15, 0.0, Z0 - 0.2), 4.6, 'coral_gold', rnd, w=0.8)
            self._coral(b, 'coral.c2', 'base', (X1 - 0.9, 0.0, Z0 - 0.6), 2.8, 'coral_red', rnd, w=0.65)
            b.bead('coral.brain.c', 'base', (X1 - 2.2, 0.55, Z0 - 0.5), 0.75, 'coral_pink')
            self._coral(b, 'coral.d1', 'base', (X0 - 0.2, 0.0, Z1 + 0.2), 3.8, 'coral_red', rnd, w=0.75)
            b.bead('coral.brain.d', 'base', (X0 + 0.9, 0.5, Z1 + 0.6), 0.7, 'coral_gold')
            self._star(b, 'star', 'lid', (11.0, top + 0.02, 7.6), 'coral_red', arm=2.2, wid=0.6)
            for k, (c, facing) in enumerate((((X0 - 0.2, 1.0, 9.0), '-x'), ((X1 + 0.2, 1.4, 6.0), '+x'), ((6.0, 1.0, Z0 - 0.2), '-z'))):
                b.barnacle('barn.%d' % k, 'base', c, 0.55, facing)

    def _coral(self, b, name, part, base, height, mat, rnd, w=0.55):
        """A branching coral: a trunk of short stacked pieces leaning a little, with side branches that turn upward, light tips."""
        x, y, z = base; k = 0
        for s_ in range(int(height / 0.6)):
            x += rnd.uniform(-0.15, 0.15); z += rnd.uniform(-0.1, 0.1)
            b.add('%s.t%d' % (name, s_), part, (x - w / 2, y, z - w / 2), (x + w / 2, y + 0.65, z + w / 2), mat)
            if s_ in (1, 3) and s_ * 0.6 < height - 0.8:
                d = 1 if (s_ + k) % 2 else -1
                bx = x + d * 0.6
                b.add('%s.b%d' % (name, s_), part, (min(x, bx) - 0.2, y + 0.2, z - 0.22), (max(x, bx) + 0.2, y + 0.6, z + 0.22), mat)
                b.add('%s.u%d' % (name, s_), part, (bx - 0.22, y + 0.6, z - 0.22), (bx + 0.22, y + 1.5, z + 0.22), mat)
                b.add('%s.ut%d' % (name, s_), part, (bx - 0.16, y + 1.5, z - 0.16), (bx + 0.16, y + 1.75, z + 0.16), 'pearl')
                k += 1
            y += 0.6; w *= 0.93
        b.add('%s.tip' % name, part, (x - 0.2, y, z - 0.2), (x + 0.2, y + 0.3, z + 0.2), 'pearl')

    def _star(self, b, name, part, c, mat, arm=1.7, wid=0.5):
        """A five-armed starfish lying flat: arms at 22.5-degree steps nearest to 72 apart."""
        x, y, z = c
        b.add(name + '.core', part, (x - wid, y, z - wid), (x + wid, y + 0.35, z + wid), mat)
        for k, deg in enumerate((90, 157.5, 225, 315, 22.5)):
            basis = min((0, 90, 180, 270, 360), key=lambda q: abs(deg - q)) % 360
            rot = deg - basis if deg - basis <= 45 else deg - basis - 360
            hw = wid / 2
            if basis == 0: f, t = (x, y, z - hw), (x + arm, y + 0.28, z + hw)
            elif basis == 90: f, t = (x - hw, y, z - arm), (x + hw, y + 0.28, z)
            elif basis == 180: f, t = (x - arm, y, z - hw), (x, y + 0.28, z + hw)
            else: f, t = (x - hw, y, z), (x + hw, y + 0.28, z + arm)
            b.add('%s.arm%d' % (name, k), part, f, t, mat, rot=('y', rot, (x, y, z)) if rot else None)

    def _treasure(self, b, rnd):
        bed_top = 8.2
        b.add('treasure.bed', 'base', (X0 + 0.8, 7.4, Z0 + 0.8), (X1 - 0.8, bed_top, Z1 - 0.8), 'coins')
        heaps = [(8.0, 8.0, 5.5, 3.6, 1.0 + 0.55 * self.r)]
        if self.r >= 1: heaps.append((4.6, 7.2, 2.6, 2.4, 1.6 + 0.5 * self.r))
        if self.r >= 2: heaps.append((11.6, 8.8, 2.4, 2.2, 1.5 + 0.5 * self.r))
        boxes = []
        for hn, (cx, cz, ax, az, top) in enumerate(heaps):
            y = bed_top + 0.06 * hn; k = 0
            while y < bed_top + top - 1e-6:
                f = math.sqrt(max(0.0, 1 - ((y - bed_top) / (top + 0.3)) ** 2))
                ox, oz = rnd.uniform(-0.2, 0.2), rnd.uniform(-0.15, 0.15)
                boxes.append(b.add('treasure.heap%d.%d' % (hn, k), 'base', (cx + ox - ax * f, y, cz + oz - az * f),
                                   (cx + ox + ax * f, min(bed_top + top, y + 0.25), cz + oz + az * f), 'coins'))
                y += 0.25; k += 1

        def on(x, z):
            return max([bx.to[1] for bx in boxes if bx.frm[0] <= x <= bx.to[0] and bx.frm[2] <= z <= bx.to[2]] or [bed_top])
        for n in range(4 + 4 * self.r):
            x, z = 8 + rnd.uniform(-5.0, 5.0), 8 + rnd.uniform(-3.0, 3.0)
            y = on(x, z) - 0.05
            tilt = rnd.choice([None, None, ('x', 22.5), ('z', -22.5)])
            b.disc('treasure.coin.%d' % n, 'base', (x, y, z), 0.65, 0.25, 'y', 'coin') if not tilt else None
            if tilt:
                o = (x, y + 0.12, z)
                b.add('treasure.coin.%d.a' % n, 'base', (x - 0.65, y, z - 0.4), (x + 0.65, y + 0.25, z + 0.4), 'coin', rot=(tilt[0], tilt[1], o))
                b.add('treasure.coin.%d.b' % n, 'base', (x - 0.4, y, z - 0.65), (x + 0.4, y + 0.25, z + 0.65), 'coin', rot=(tilt[0], tilt[1], o))
        gems = ['emerald', 'ruby', 'sapphire', 'aqua_gem']
        for n in range(self.r * 2):
            x, z = 8 + rnd.uniform(-4.5, 4.5), 8 + rnd.uniform(-2.6, 2.6); y = on(x, z) - 0.15
            m = gems[n % 4]
            b.add('treasure.gem.%d' % n, 'base', (x - 0.45, y, z - 0.45), (x + 0.45, y + 0.55, z + 0.45), m, rot=('y', 45, (x, y, z)))
            b.add('treasure.gem.%d.top' % n, 'base', (x - 0.28, y + 0.55, z - 0.28), (x + 0.28, y + 0.78, z + 0.28), m, rot=('y', 45, (x, y, z)))
        for n in range(3 * max(0, self.r - 1)):      # pearls on rare and epic
            x, z = 8 + rnd.uniform(-4.5, 4.5), 8 + rnd.uniform(-2.5, 2.5)
            b.bead('treasure.pearl.%d' % n, 'base', (x, on(x, z) + 0.15, z), 0.3, 'pearl')

    # ----------------------------------------------------------------------------------------------------------- animation
    def curves(self):
        def lid_opening(t):
            if t < 0.15: return 3.0 * ease_out(t / 0.15)
            if t < 0.22: return 3.0 - 0.5 * ease_io(seg(t, 0.15, 0.22))
            if t < 0.72: return 2.5 + (OPEN + 7 - 2.5) * ease_io(seg(t, 0.22, 0.72))
            return OPEN if t >= 0.999 else OPEN + settle(t - 0.72, 7.0, 0.08, 0.2)

        def lid_closing(t):
            if t < 0.12: return OPEN + 3.0 * ease_io(seg(t, 0, 0.12))
            if t < 0.58: return (OPEN + 3.0) * (1 - seg(t, 0.12, 0.58) ** 2)
            tau = t - 0.58
            if tau < 0.12: return 2.2 * math.sin(math.pi * tau / 0.12)
            if tau < 0.2: return 0.6 * math.sin(math.pi * (tau - 0.12) / 0.08)
            return 0.0

        def hasp_unlock(t):               # flips up and out, overshoots once, settles
            return HASP_UP * ease_back(seg(t, 0.15, 0.5), 1.1) if t < 0.5 else HASP_UP + settle(t - 0.5, 4.0, 0.06, 0.15) * (t < 0.799)

        def hasp_closing(t):               # after the lid lands: drops back over the lock, a small rebound
            if t < 0.85: return HASP_UP
            if t < 1.05: return HASP_UP * (1 - seg(t, 0.85, 1.05) ** 2)
            tau = t - 1.05
            return 6.0 * math.sin(math.pi * tau / 0.12) if tau < 0.12 else 0.0

        pulse = lambda amp: (lambda t: 1 + amp * (1 - math.cos(math.pi * t)) / 2)
        out = {
            'idle': (2.0, 'loop', {}),
            'unlock': (0.8, 'once', {'hasp': {'rot': hasp_unlock}, 'lid': {'rot': lambda t: bump(t, 0.6, 0.8, 1.5)}}),
            'opening': (1.0, 'hold', {'lid': {'rot': lid_opening}, 'hasp': {'rot': lambda t: HASP_UP}}),
            'opened_idle': (2.0, 'loop', {'lid': {'rot': lambda t: OPEN}, 'hasp': {'rot': lambda t: HASP_UP}}),
            'closing': (1.25, 'hold', {'lid': {'rot': lid_closing}, 'hasp': {'rot': hasp_closing}}),
            'reward_reveal': (0.7, 'once', {'lid': {'rot': lambda t: OPEN}, 'hasp': {'rot': lambda t: HASP_UP}}),
        }
        if self.gem:
            gp = lambda amp: (lambda t: 1 + amp * (1 - math.cos(2 * math.pi * t / 2.0)) / 2)
            out['idle'][2]['gem'] = {'scale': gp(0.04)}
            out['opened_idle'][2]['gem'] = {'scale': gp(0.06)}
            out['unlock'][2]['gem'] = {'scale': lambda t: 1 + 0.18 * math.sin(math.pi * seg(t, 0, 0.3)) ** 2}
            out['reward_reveal'][2]['gem'] = {'scale': lambda t: 1 + 0.3 * math.exp(-t / 0.18) * math.sin(math.pi * t / 0.3) if t < 0.699 else 1.0}
        return out


if __name__ == '__main__':
    out = sys.argv[1]
    for r in (sys.argv[2:] or RARITIES):
        boxes, _ = rk.write(WaterLoot(r), out)
        print(r, len(boxes), 'cubes')
