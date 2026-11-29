"""Water dungeon timer chest: a giant clam on a sand mound, chained shut while the timer runs.

Sealed it lies under two crossed chains with a padlock at the lip; when the timer ends the chains jolt and fall away, and on opening
the upper valve gapes on its hinge to show a nacre-lined bowl and a glowing pearl that rises out of it.

Shape: each valve is a height field over the clam's fan-shaped outline (a half-ellipse in front of the hinge with a scalloped lip),
ribbed radially and concave inside (the inner surface is nacre), built as columns merged along x.

Rig: base (sand, rocks, lower valve, hinge); top (upper valve, hinged at the back); chains (chains and padlock; dropped and shrunk to
nothing when unsealed); pearl (glows, rises when open). Animations: idle (sealed, the clam breathes), unlock (the chains break),
idle_unsealed (shut, no chains), opening, opened_idle, closing, reward_reveal.

    python water_timer.py <out_dir>
"""
import math, random, sys
import rigkit as rk
from rigkit import Builder, Design, ease_io, ease_out, ease_in, ease_back, seg, settle, bump

HX, HY, HZ = 8.0, 5.6, 13.6        # hinge: the valves meet at y 5, the hinge line runs along x at the back
R, XS = 11.0, 0.88                 # fan radius toward the front, and how much narrower it is across (x)
RIBS = 9
OPEN = 58.0
CELL = 1.0
PEARL = (8.0, 0.0, 8.5)            # x, (y from the bowl), z


# the fan: nine ribs from the hinge, at the directions java models can turn a box to about y (0, +-22.5, +-45, +-67.5, +-90)
FAN = (-90, -67.5, -45, -22.5, 0, 22.5, 45, 67.5, 90)
# along each rib, from the hinge out: (start, end) of the segment as a fraction of the rib's length, its height above the seam,
# how far its underside is lifted (the hollow), its width
SEGS = ((0.00, 0.20, 5.2, 2.2, 1.0), (0.20, 0.42, 4.8, 3.0, 1.5), (0.42, 0.62, 4.0, 2.2, 2.0), (0.62, 0.80, 2.9, 1.1, 2.4),
        (0.80, 1.00, 1.7, 0.0, 2.6))


def reach(phi):
    """How far the rib in direction phi (degrees, 0 = straight to the front) runs: an ellipse narrower across, ears shorter."""
    a = math.radians(phi)
    return 1 / math.hypot(math.cos(a) / R, math.sin(a) / (R * XS)) * (0.62 if abs(phi) == 90 else 1.0)


def rib_box(phi, s0, s1, y0, y1, w, L):
    """from, to and the y rotation for a rib segment pointing along phi; the box is laid along -z (|phi| <= 45) or +-x, then turned."""
    if abs(phi) <= 45:
        return (HX - w / 2, y0, HZ - L * s1), (HX + w / 2, y1, HZ - L * s0), -phi
    if phi > 0:
        return (HX + L * s0, y0, HZ - w / 2), (HX + L * s1, y1, HZ + w / 2), 90 - phi
    return (HX - L * s1, y0, HZ - w / 2), (HX - L * s0, y1, HZ + w / 2), -90 - phi


class WaterTimer(Design):
    name = 'water_timer'
    parts = {'base': {'pivot': (8, 0, 8), 'parent': None, 'axis': None},
             'top': {'pivot': (HX, HY, HZ), 'parent': None, 'axis': 'x'},
             'chains': {'pivot': (8, 7.5, 8), 'parent': None, 'axis': None},
             'lock': {'pivot': (8, 4.1, 1.95), 'parent': None, 'axis': 'x'},
             'pearl': {'pivot': (PEARL[0], 4.6, PEARL[2]), 'parent': None, 'axis': None, 'glow': True}}
    dense = ('chain', 'pearl', 'lock', 'barn', 'star', 'pebble')
    next = {'unlock': 'idle_unsealed', 'opening': 'opened_idle', 'closing': 'idle_unsealed', 'reward_reveal': 'opened_idle'}

    # ------------------------------------------------------------------------------------------------------------- materials
    def material(self, mat, v, P, f, n, b, w, h, base):
        if mat in ('shell', 'shell_dark'):
            # radial ribs (light crests, dark valleys) crossed by concentric growth lines, all measured from the hinge
            r = np.hypot((P[..., 0] - HX) / XS, P[..., 2] - HZ)
            th = np.arctan2((P[..., 0] - HX) / XS, -(P[..., 2] - HZ))
            v = v + 0.7 * np.cos(RIBS * th) * np.clip(r / 3.0, 0, 1)
            ring = (r / 1.35) - np.floor(r / 1.35)
            v = np.where(ring < 0.12, v - 0.8, v)
            return v + 0.25 * (rk.vnoise(P[..., 0] * 0.8, P[..., 2] * 0.8, 3) - 0.5)
        if mat == 'nacre':
            # mother-of-pearl: soft bands of sheen
            q = rk.vnoise(P[..., 0] * 0.45 + P[..., 1] * 0.3, P[..., 2] * 0.45, 12)
            return v + 1.4 * (q - 0.5) + 0.3
        return None

    # ------------------------------------------------------------------------------------------------------------- geometry
    def build(self):
        b = Builder(self.dense); add = b.add
        rnd = random.Random(31)
        # sand mound, flat underneath
        for k, (r, y0, y1) in enumerate(((9.6, 0.0, 0.5), (8.4, 0.5, 0.85), (6.8, 0.85, 1.1))):
            b.disc('sand.%d' % k, 'base', (8, y0, 8.2), r, y1 - y0, 'y', 'sand')
        for k, (x, z, s) in enumerate(((-0.8, 3.2, 1.3), (15.9, 12.0, 1.6), (16.6, 4.6, 0.9), (0.4, 13.6, 1.1))):   # rocks
            add('rock.%d' % k, 'base', (x - s, 0.0, z - s * 0.8), (x + s, s * 1.1, z + s * 0.8), 'stone')
            add('rock.%d.t' % k, 'base', (x - s * 0.6, s * 1.1, z - s * 0.5), (x + s * 0.5, s * 1.6, z + s * 0.6), 'stone')
        for k, (x, z) in enumerate(((2.0, 1.6), (3.0, 1.2), (13.8, 1.4))):                                         # pebbles
            b.bead('pebble.%d' % k, 'base', (x, 1.0, z), 0.32, 'shell_dark')
        self._valve(b, 'base', lower=True)
        self._valve(b, 'top', lower=False)
        self._built = b.B
        # the ligament at the back that both valves hang from
        add('hinge.ligament', 'base', (HX - 3.0, HY - 0.9, HZ - 0.3), (HX + 3.0, HY - 0.05, HZ + 0.6), 'shell_dark')
        add('top.ligament', 'top', (HX - 2.6, HY + 0.05, HZ - 0.3), (HX + 2.6, HY + 0.9, HZ - 0.02), 'shell_dark')
        # decoration growing on the shell: barnacles on the top valve, a starfish clinging to the lower one
        for k, (x, z) in enumerate(((3.4, 9.6), (4.4, 10.6), (12.6, 6.4))):
            b.barnacle('barn.%d' % k, 'top', (x, self.surface(x, z) - 0.05, z), 0.5 + 0.1 * k, '+y')
        self._chains(b)
        # the pearl, resting in the bowl (hidden while the clam is shut)
        bowl = HY - SEGS[2][3] * 0.72 * 0.8
        b.bead('pearl.body', 'pearl', (PEARL[0], bowl + 1.25, PEARL[2]), 1.25, 'pearl')
        self.parts['pearl']['pivot'] = (PEARL[0], round(bowl + 1.25, 3), PEARL[2])
        return b.B

    def _valve(self, b, part, lower):
        """Ribs and the web between them. The upper valve stands above the seam, its underside lifted in the middle (the hollow);
        the lower valve hangs below it, shallower, its top dished (the bowl). Insides are nacre."""
        k = 0.72 if lower else 1.0
        inside = 'up' if lower else 'down'
        for phi in FAN:
            L = reach(phi)
            for j, (s0, s1, hh, lift, w) in enumerate(SEGS):
                spread = 2 * math.pi * L * (s0 + s1) / 2 * (22.5 / 360)            # arc between neighbouring ribs here
                for kind, height_, width in (('rib', hh, w), ('web', hh - 0.55, max(w, spread + 0.3))):
                    if abs(phi) == 90 and kind == 'web' and j > 2: continue
                    top, low = height_ * k, lift * k * (0.8 if lower else 1.0)
                    if top - low < 0.4: low = max(0.0, top - 0.4)
                    if lower: y0, y1 = HY - top, HY - low
                    else: y0, y1 = HY + low, HY + top
                    y0 = max(y0, 1.0)
                    frm, to, rot = rib_box(phi, s0, s1, y0, y1, width, L)
                    face = {inside: 'nacre'} if (lift > 0 or j == len(SEGS) - 1) else {}
                    if lower: face['down'] = 'shell_dark'
                    mat = 'shell' if kind == 'rib' else 'shell_dark'
                    b.add('%s.%s.%g.%d' % (part, kind, phi, j), part, frm, to, mat, face, rot=('y', rot, (HX, y0, HZ)) if rot else None)
        # the scalloped lip: a short raised crest at each rib's tip
        for phi in FAN[1:-1]:
            L = reach(phi)
            if lower: y0, y1 = HY - 0.7, HY
            else: y0, y1 = HY, HY + 1.0
            frm, to, rot = rib_box(phi, 0.95, 1.02, y0, y1, 1.6, L)
            b.add('%s.lip.%g' % (part, phi), part, frm, to, 'shell', {inside: 'nacre'}, rot=('y', rot, (HX, y0, HZ)) if rot else None)

    def surface(self, x, z, part='top'):
        """Top of the given valve at (x, z): the highest of its pieces under the point (rotated boxes tested in their own frame)."""
        best = None
        for bx in self._built:
            if bx.part != part: continue
            px, pz = x, z
            if bx.rot:
                a = math.radians(bx.rot[1]); o = bx.rot[2]
                dx, dz = x - o[0], z - o[2]
                px = o[0] + dx * math.cos(a) - dz * math.sin(a); pz = o[2] + dx * math.sin(a) + dz * math.cos(a)
            if bx.frm[0] <= px <= bx.to[0] and bx.frm[2] <= pz <= bx.to[2]:
                best = bx.to[1] if best is None else max(best, bx.to[1])
        return best

    def _chains(self, b):
        """Two chains over the closed clam: one across (x), one from the lip to the hinge (z), and a padlock at the lip."""
        def link(name, x, y, z, along, flat):
            if along == 'x':
                if flat: b.add(name, 'chains', (x - 0.6, y, z - 0.35), (x + 0.6, y + 0.22, z + 0.35), 'iron_wet')
                else: b.add(name, 'chains', (x - 0.6, y - 0.15, z - 0.11), (x + 0.6, y + 0.45, z + 0.11), 'iron_wet')
            else:
                if flat: b.add(name, 'chains', (x - 0.35, y, z - 0.6), (x + 0.35, y + 0.22, z + 0.6), 'iron_wet')
                else: b.add(name, 'chains', (x - 0.11, y - 0.15, z - 0.6), (x + 0.11, y + 0.45, z + 0.6), 'iron_wet')
        zc = 7.4
        xs = [x / 2 for x in range(-1, 35, 2)]                   # every unit across
        for k, x in enumerate(xs):
            top = self.surface(x, zc)
            if top is None: continue
            link('chain.a.%d' % k, x, top + 0.02, zc, 'x', k % 2 == 0)
        for k, z in enumerate([z / 2 for z in range(5, 27, 2)]):
            top = self.surface(8.0, z)
            if top is None: continue
            link('chain.b.%d' % k, 8.0, top + 0.02, z, 'z', k % 2 == 0)
        # padlock hanging off the lip at the front, where chain b ends
        zl = 2.3
        b.add('lock.body', 'lock', (6.9, 3.2, zl - 0.55), (9.1, 5.0, zl + 0.25), 'brass')
        b.add('lock.shackle.l', 'lock', (7.25, 5.0, zl - 0.3), (7.55, 6.0, zl), 'iron_wet')
        b.add('lock.shackle.r', 'lock', (8.45, 5.0, zl - 0.3), (8.75, 6.0, zl), 'iron_wet')
        b.add('lock.shackle.t', 'lock', (7.25, 6.0, zl - 0.3), (8.75, 6.3, zl), 'iron_wet')
        b.add('lock.hole', 'lock', (7.85, 3.6, zl - 0.65), (8.15, 4.3, zl - 0.55), 'black')
        # the chains shrink toward a point above the dome, so on the way they never pass through the shell
        self.parts['chains']['pivot'] = (8.0, round(self.surface(8.0, 8.0) + 0.6, 3), 8.0)

    # ------------------------------------------------------------------------------------------------------------ animation
    def curves(self):
        GONE = 0.01

        def top_opening(t):
            if t < 0.18: return 2.5 * ease_out(t / 0.18)
            if t < 0.26: return 2.5 - 0.4 * ease_io(seg(t, 0.18, 0.26))
            if t < 0.78: return 2.1 + (OPEN + 6 - 2.1) * ease_io(seg(t, 0.26, 0.78))
            return OPEN if t >= 1.099 else OPEN + settle(t - 0.78, 6.0, 0.09, 0.22)

        def top_closing(t):
            if t < 0.3: return OPEN
            if t < 0.75: return OPEN * (1 - seg(t, 0.3, 0.75) ** 2)
            tau = t - 0.75
            if tau < 0.12: return 1.8 * math.sin(math.pi * tau / 0.12)
            if tau < 0.2: return 0.5 * math.sin(math.pi * (tau - 0.12) / 0.08)
            return 0.0

        def chains_move(t):                 # jolt up as the lock bursts, keep lifting as they shrink away (never down into the shell)
            if t < 0.12: return (0, 0.45 * ease_out(t / 0.12), 0)
            return (0, 0.45 + 0.6 * ease_out(seg(t, 0.12, 0.5)), 0)

        FALLEN = (0, -2.6, -1.4)

        def lock_fall(t):                   # springs off the lip, falls onto the sand, a small bounce
            if t < 0.15: e = ease_out(t / 0.15); return (0, 0.3 * e, -1.0 * e)
            if t < 0.45: u = seg(t, 0.15, 0.45); return (0, 0.3 - 2.9 * u * u, -1.0 - 0.4 * u)
            return (0, -2.6 + 0.25 * math.sin(math.pi * seg(t, 0.45, 0.6)), -1.4)
        lock_tumble = lambda t: -90.0 * ease_in(seg(t, 0.15, 0.45))
        lying = {'move': lambda t: FALLEN, 'rot': lambda t: -90.0}
        breathe = lambda amp, per: (lambda t: amp * (1 - math.cos(2 * math.pi * t / per)) / 2)
        rise = lambda t: (0, 1.3 * ease_back(seg(t, 0.55, 0.95), 1.3), 0)
        held = lambda t: (0, 1.3, 0)
        return {
            'idle': (3.0, 'loop', {'top': {'rot': breathe(1.2, 3.0)}, 'chains': {'scale': lambda t: 1.0, 'move': lambda t: (0, 0, 0)},
                                   'lock': {'move': lambda t: (0, 0, 0), 'rot': lambda t: 0.0}}),
            'unlock': (0.7, 'hold', {'chains': {'move': chains_move, 'scale': lambda t: 1.0 if t < 0.15 else max(GONE, 1 - ease_io(seg(t, 0.15, 0.48)))},
                                     'top': {'rot': lambda t: bump(t, 0.1, 0.45, 3.0)}, 'lock': {'move': lock_fall, 'rot': lock_tumble}}),
            'idle_unsealed': (3.0, 'loop', {'top': {'rot': breathe(1.2, 3.0)}, 'chains': {'scale': lambda t: GONE}, 'lock': lying}),
            'opening': (1.1, 'hold', {'top': {'rot': top_opening}, 'chains': {'scale': lambda t: GONE}, 'pearl': {'move': rise}, 'lock': lying}),
            'opened_idle': (3.0, 'loop', {'top': {'rot': lambda t: OPEN + 1.5 * (1 - math.cos(2 * math.pi * t / 3.0)) / 2},
                                          'chains': {'scale': lambda t: GONE}, 'lock': lying,
                                          'pearl': {'move': lambda t: (0, 1.3 + 0.15 * math.sin(2 * math.pi * t / 3.0), 0)}}),
            'closing': (1.0, 'hold', {'top': {'rot': top_closing}, 'chains': {'scale': lambda t: GONE}, 'lock': lying,
                                      'pearl': {'move': lambda t: (0, 1.3 * (1 - ease_io(seg(t, 0.0, 0.3))), 0)}}),
            'reward_reveal': (0.7, 'once', {'top': {'rot': lambda t: OPEN}, 'chains': {'scale': lambda t: GONE}, 'lock': lying, 'pearl': {'move': held,
                              'scale': lambda t: 1 + 0.25 * math.exp(-t / 0.18) * math.sin(math.pi * t / 0.3) if t < 0.699 else 1.0}}),
        }


import numpy as np  # noqa: E402  (used by the material hook)

if __name__ == '__main__':
    boxes, _ = rk.write(WaterTimer(), sys.argv[1])
    print('water_timer', len(boxes), 'cubes')
