"""Shared toolkit for animated, code-built chests (the method proven on the Golden Sovereign Vault, sovereign.py, made generic).

A design module describes a chest with a Design: its moving parts (each with a pivot, a parent and a turning axis), the boxes that
make it (built with a Builder), which boxes form curved surfaces (for smooth shading), and its animations as eased curves. This
module does the rest, identically for every chest:

  * texture: every visible face gets its own island at 2 texels per unit (4 for small dense pieces), shaded in world space -
    a key light, contact shadows from nearby geometry, bevels only on real corners, curved-surface light on domes, and a material's
    own detail (wood grain and planks, verdigris patina, engraving, facets...) placed in world space so it runs across faces;
  * z-fighting: same-facing coplanar overlapping faces are pulled apart;
  * output: a Blockbench project (rig + animations, for checking), one java item model per part, and a rig file for the server
    (parts, pivots, parents, animations baked one value per tick).

Units: 16 = a block, floor at y 0, front at -z, centred on x 8, z 8.
"""
import base64, io, json, math, os, uuid
import numpy as np
from PIL import Image

PX = 2
FACES = ('north', 'south', 'east', 'west', 'up', 'down')
AXI = {'east': 0, 'west': 0, 'up': 1, 'down': 1, 'south': 2, 'north': 2}
TICK = 0.05


def hexs(*c): return [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in c]


# --------------------------------------------------------------------------------------------------------------------- materials
RAMP = {
    # woods
    'driftwood':  hexs('#2e2a26', '#4c4640', '#6e665c', '#928a7c', '#b8b0a0'),
    'oak_wet':    hexs('#1e140c', '#36261a', '#523a26', '#6e5034', '#8c6a46'),
    'ship_wood':  hexs('#22160e', '#3e2a1a', '#5c3e26', '#7c5634', '#9e7246'),
    'abyss_wood': hexs('#0a1418', '#122228', '#1c343c', '#284a52', '#386268'),
    # metals
    'brass':      hexs('#3a2608', '#6a4a12', '#a07624', '#d0a440', '#f4d88a'),
    'brass_aged': hexs('#1a3a30', '#2f5e48', '#9a7426', '#cfa340', '#f2d688'),
    'copper':     hexs('#1f3a33', '#4a3226', '#8a4e2e', '#c27a4a', '#eeb486'),
    'brass_dark': hexs('#1c1206', '#36260c', '#584018', '#7a5a24', '#9c7834'),
    'verdigris':  hexs('#0e2c26', '#1c4a3e', '#2e6e5a', '#4a9478', '#7ec0a0'),
    'iron_wet':   hexs('#0c0e10', '#181c20', '#262c32', '#3a4248', '#56606a'),
    'silver':     hexs('#2a3038', '#4c5662', '#7a8694', '#a8b4c0', '#dce4ec'),
    'gold':       hexs('#4e2a02', '#8e5a0a', '#cc961c', '#f0c64a', '#fff0b0'),
    # sea
    'barnacle':   hexs('#3a3a34', '#5e5e54', '#8a8a7c', '#b4b4a4', '#dcdccc'),
    'pearl':      hexs('#6c6470', '#a49cac', '#d4ccdc', '#ece6f2', '#fffcff'),
    'sea_glass':  hexs('#04363a', '#0a6266', '#16969a', '#4cd0cc', '#b8fff4'),
    'prismarine': hexs('#13302c', '#1f4d45', '#2f6f63', '#4b9584', '#7cbfac'),
    'prism_dark': hexs('#08171a', '#0f2629', '#183a3c', '#245050', '#336a68'),
    'coral_red':  hexs('#3c0c10', '#6e1a1e', '#a42e2c', '#d4523e', '#f4866a'),
    'coral_pink': hexs('#4a1c30', '#7c3050', '#b04c74', '#da7698', '#f6aac2'),
    'coral_gold': hexs('#4a3008', '#7c5410', '#b08020', '#d8a83a', '#f4d27a'),
    'kelp':       hexs('#0c1c10', '#16341c', '#22502a', '#346c38', '#4e8c4a'),
    'rope':       hexs('#2c2216', '#4a3a26', '#6e583a', '#94784e', '#b89c6a'),
    'sand':       hexs('#4a3c22', '#7a6438', '#a88c52', '#cdb276', '#ead2a0'),
    'shell':      hexs('#4a3634', '#7c5c56', '#b08a7c', '#d8b8a4', '#f4e2d2'),
    'shell_dark': hexs('#2a1c1c', '#46302e', '#664842', '#8a6458', '#a8806c'),
    'nacre':      hexs('#5a5a78', '#8a8cb0', '#b8c4dc', '#dcecf4', '#fafcff'),
    'crystal_silver': hexs('#3c4048', '#6c727e', '#a4aab6', '#d2d6de', '#f8faff'),
    'crystal_cyan':   hexs('#02343a', '#06646e', '#10a4b2', '#3cdcea', '#c0fcff'),
    'crystal_sky':    hexs('#06284a', '#0c4c80', '#1e82c0', '#4cbcec', '#c4ecff'),
    'crystal_violet': hexs('#220a40', '#43176e', '#6e2cb0', '#a466f0', '#e8ccff'),
    'stone':      hexs('#1c2024', '#30363c', '#485058', '#646e76', '#848e96'),
    # linings, gems, loot
    'velvet_sea': hexs('#060a18', '#0c1428', '#14203c', '#1e3054', '#2c446e'),
    'velvet':     hexs('#14020a', '#220510', '#340a18', '#4a1222', '#5e1a2c'),
    'black':      hexs('#030404', '#080a0a', '#0e1212', '#141a1a', '#1a2222'),
    'emerald':    hexs('#02200e', '#08502a', '#108a46', '#36cc76', '#c0ffdc'),
    'ruby':       hexs('#24020a', '#560614', '#920e24', '#cc2438', '#f6707e'),
    'sapphire':   hexs('#020a2a', '#06185a', '#0e2e96', '#2e5ad2', '#9cc0ff'),
    'aqua_gem':   hexs('#02242c', '#04505c', '#088c98', '#2cd2d8', '#c4fffa'),
    'coins':      hexs('#4a2804', '#8a5a0e', '#cc9620', '#f2c846', '#fff4c0'),
    'coin':       hexs('#4a2804', '#8a5a0e', '#cc9620', '#f2c846', '#fff4c0'),
}
BASE_TONE = {m: 2.0 for m in RAMP}
BASE_TONE.update({'black': 0.6, 'coin': 2.2, 'pearl': 2.3, 'barnacle': 2.1, 'sea_glass': 2.2})
WOODS = ('driftwood', 'oak_wet', 'ship_wood', 'abyss_wood')
GEMS = ('emerald', 'ruby', 'sapphire', 'aqua_gem', 'sea_glass', 'crystal_silver', 'crystal_cyan', 'crystal_sky', 'crystal_violet')


def ramp9(mat):
    r = RAMP[mat]; out = []
    for i in range(9):
        a, b, t = r[i // 2], r[min(4, i // 2 + 1)], (i % 2) * 0.5
        out.append(tuple(round(a[k] + (b[k] - a[k]) * t) for k in range(3)))
    return out


# ------------------------------------------------------------------------------------------------------------------------ boxes
class Box:
    def __init__(self, name, part, frm, to, mat, face_mat=None, rot=None, px=None, grain=None):
        self.name, self.part, self.frm, self.to, self.mat = name, part, list(frm), list(to), mat
        self.face_mat = face_mat or {}
        self.rot = rot             # (axis, angle, origin): one axis, -45..45 in steps of 22.5, as java models allow
        self.px = px
        self.grain = grain         # wood: the axis the grain runs along (default: the box's longest)


class Builder:
    """Collects boxes for a design; helpers for the shapes chests keep needing."""
    def __init__(self, dense=()):
        self.B, self.dense = [], tuple(dense)

    def add(self, name, part, frm, to, mat, face_mat=None, rot=None, grain=None):
        px = 4 if name.startswith(self.dense) else PX
        self.B.append(Box(name, part, frm, to, mat, face_mat, rot, px, grain))
        return self.B[-1]

    # -- curved lids: a polygon touching an ellipse at 90/45/22.5/0 degrees (the only rotations java models allow)
    @staticmethod
    def poly(a, b, off):
        h = {t: math.hypot(a * math.sin(math.radians(t)), b * math.cos(math.radians(t))) + off for t in (90, 45, 22.5, 0)}
        nrm = lambda t: (-math.sin(math.radians(t)), math.cos(math.radians(t)))

        def meet(t1, t2):
            (a1, b1), (a2, b2) = nrm(t1), nrm(t2)
            d = a1 * b2 - a2 * b1
            return ((h[t1] * b2 - h[t2] * b1) / d, (a1 * h[t2] - a2 * h[t1]) / d)
        front = [(-h[90], 0.0), meet(90, 45), meet(45, 22.5), meet(22.5, 0)]
        return front + [(-u, v) for u, v in reversed(front)], h

    def plate(self, name, part, p1, p2, x0, x1, T, mat, fm, base=(10.0, 8.0), y_bottom=None, rim='brass_dark'):
        """A plate whose outer face lies on the profile side p1 -> p2 (u, v about base = (y, z)), T deep inward."""
        by, bz = base
        du, dv = p2[0] - p1[0], p2[1] - p1[1]; L = math.hypot(du, dv)
        th = round(math.degrees(math.atan2(-dv, du)) / 22.5) * 22.5
        oy, oz = by + p1[1], bz + p1[0]
        if abs(th) == 90:
            top = by + max(p1[1], p2[1])
            z0, z1 = (oz, oz + T) if dv > 0 else (oz - T, oz)
            yb = by if y_bottom is None else y_bottom
            self.add(name, part, (x0, yb, z0), (x1, top, z1), mat, {**fm, ('south' if dv > 0 else 'north'): fm.get('in', mat), 'down': rim})
        else:
            self.add(name, part, (x0, oy - T, oz), (x1, oy, oz + L), mat, {**fm, 'down': fm.get('in', mat)}, rot=('x', th, (8, oy, oz)))
        return th, oy, oz, L

    def fill(self, name, part, pts, x0, x1, mat, fm, base=(10.0, 8.0), y_bottom=None):
        """A flat polygon panel in the x plane (three nested rectangles and rotated strips on the slopes)."""
        by, bz = base
        yb = by if y_bottom is None else y_bottom
        (u3, v3), (u2, v2), (u1, v1), (u0, v0) = pts[:4]
        for k, (uu, vv) in enumerate(((u3, v2), (u1, v1), (u0, v0))):
            self.add('%s.r%d' % (name, k), part, (x0, yb, bz + uu), (x1, by + vv, bz - uu), mat, fm)
        for k, (p, q, c) in enumerate((((u2, v2), (u1, v1), (u1, v2)), ((u1, v1), (u0, v0), (u0, v1)))):
            for side in (1, -1):
                P = (p[0] * side, p[1]); Q = (q[0] * side, q[1])
                if side < 0: P, Q = Q, P
                L = math.hypot(Q[0] - P[0], Q[1] - P[1])
                depth = abs((Q[0] - P[0]) * (c[1] - P[1]) - (Q[1] - P[1]) * (c[0] * side - P[0])) / L + 0.1
                th = round(math.degrees(math.atan2(-(Q[1] - P[1]), Q[0] - P[0])) / 22.5) * 22.5
                oy, oz = by + P[1], bz + P[0]
                self.add('%s.s%d%s' % (name, k, 'f' if side > 0 else 'b'), part, (x0, oy - depth, oz), (x1, oy, oz + L), mat, fm,
                         rot=('x', th, (8, oy, oz)))

    def rod(self, name, part, x0, x1, cy, cz, r, mat):
        """A round bar along x: a square and the same square turned 45 degrees."""
        self.add(name, part, (x0, cy - r, cz - r), (x1, cy + r, cz + r), mat)
        self.add(name + '.r', part, (x0 + 0.01, cy - r, cz - r), (x1 - 0.01, cy + r, cz + r), mat, rot=('x', 45, (8, cy, cz)))

    def disc(self, name, part, c, r, h, axis, mat, fm=None):
        """A round slab: two crossed rectangles (r by 0.62 r), the closest two boxes come to a circle (a square and a turned square
        make an eight-pointed star instead). axis: the normal ('x', 'y', 'z'); h its thickness from c along the axis."""
        x, y, z = c
        k = 0.62
        if axis == 'y':
            self.add(name + '.a', part, (x - r, y, z - r * k), (x + r, y + h, z + r * k), mat, fm)
            self.add(name + '.b', part, (x - r * k, y, z - r), (x + r * k, y + h, z + r), mat, fm)
        elif axis == 'z':
            self.add(name + '.a', part, (x - r, y - r * k, z), (x + r, y + r * k, z + h), mat, fm)
            self.add(name + '.b', part, (x - r * k, y - r, z), (x + r * k, y + r, z + h), mat, fm)
        else:
            self.add(name + '.a', part, (x, y - r, z - r * k), (x + h, y + r, z + r * k), mat, fm)
            self.add(name + '.b', part, (x, y - r * k, z - r), (x + h, y + r * k, z + r), mat, fm)

    def bead(self, name, part, c, r, mat):
        """A round bead: three crossed rectangles, one along each axis, each r long and 0.66 r thick."""
        x, y, z = c; s = r * 0.66
        for k, (ex, ey, ez) in enumerate(((r, s, s), (s, r, s), (s, s, r))):
            self.add('%s.%d' % (name, k), part, (x - ex, y - ey, z - ez), (x + ex, y + ey, z + ez), mat)
        t = r * 0.8                           # and a core that fills the corners between them
        self.add('%s.core' % name, part, (x - t, y - t, z - t), (x + t, y + t, z + t), mat)

    def octo(self, name, part, c, a, h, axis, mat, fm=None):
        """A regular octagonal slab (apothem a, thickness h from c along axis): four strips through the centre at 0, 45, 90 and 135
        degrees. Unlike a square plus a turned square (an eight-pointed star), their union is exactly the octagon."""
        x, y, z = c; s = a * 0.8284 / 2              # half a side
        if axis == 'y':
            o = (x, y + h / 2, z); A = ((x - a, y, z - s), (x + a, y + h, z + s)); Bx = ((x - s, y + 0.01, z - a), (x + s, y + h - 0.01, z + a))
        elif axis == 'z':
            o = (x, y, z + h / 2); A = ((x - a, y - s, z), (x + a, y + s, z + h)); Bx = ((x - s, y - a, z + 0.01), (x + s, y + a, z + h - 0.01))
        else:
            o = (x + h / 2, y, z); A = ((x, y - s, z - a), (x + h, y + s, z + a)); Bx = ((x + 0.01, y - a, z - s), (x + h - 0.01, y + a, z + s))
        self.add(name + '.a', part, *A, mat, fm)
        self.add(name + '.b', part, *Bx, mat, fm)
        self.add(name + '.c', part, *A, mat, fm, rot=(axis, 45, o))
        self.add(name + '.d', part, *A, mat, fm, rot=(axis, -45, o))

    def octo_ring(self, name, part, c, a, t, h, axis, mat, fm=None):
        """An octagonal ring: eight bars on the sides of an octagon of apothem a, each t wide (inward) and h deep along axis."""
        x, y, z = c; s = a * 0.8284 / 2 + 0.05
        for k in range(4):
            ang = (0, 90, 45, -45)[k]
            for sgn in (1, -1):
                if axis == 'z': f, to = (x - s, y + sgn * a - (t if sgn > 0 else 0), z), (x + s, y + sgn * a + (0 if sgn > 0 else t), z + h)
                elif axis == 'y': f, to = (x - s, y, z + sgn * a - (t if sgn > 0 else 0)), (x + s, y + h, z + sgn * a + (0 if sgn > 0 else t))
                else: f, to = (x, y + sgn * a - (t if sgn > 0 else 0), z - s), (x + h, y + sgn * a + (0 if sgn > 0 else t), z + s)
                o = (x + (h / 2 if axis == 'x' else 0), y + (h / 2 if axis == 'y' else 0), z + (h / 2 if axis == 'z' else 0))
                if ang == 90:                      # the bar turned a quarter: swap it onto the other pair of sides
                    if axis == 'z': f, to = (x + sgn * a - (t if sgn > 0 else 0), y - s, z), (x + sgn * a + (0 if sgn > 0 else t), y + s, z + h)
                    elif axis == 'y': f, to = (x + sgn * a - (t if sgn > 0 else 0), y, z - s), (x + sgn * a + (0 if sgn > 0 else t), y + h, z + s)
                    else: f, to = (x, y - s, z + sgn * a - (t if sgn > 0 else 0)), (x + h, y + s, z + sgn * a + (0 if sgn > 0 else t))
                    self.add('%s.%d%s' % (name, k, '+' if sgn > 0 else '-'), part, f, to, mat, fm)
                elif ang == 0:
                    self.add('%s.%d%s' % (name, k, '+' if sgn > 0 else '-'), part, f, to, mat, fm)
                else:
                    self.add('%s.%d%s' % (name, k, '+' if sgn > 0 else '-'), part, f, to, mat, fm, rot=(axis, ang, o))

    def barnacle(self, name, part, c, r, facing, mat='barnacle'):
        """A barnacle: a stepped cone (two discs) with a dark mouth, growing out of a surface facing (+-x/y/z)."""
        x, y, z = c
        ax, sg = facing[1], (1 if facing[0] == '+' else -1)
        def at(t):    # point t units out along the facing
            return (x + (t * sg if ax == 'x' else 0), y + (t * sg if ax == 'y' else 0), z + (t * sg if ax == 'z' else 0))
        h1, h2 = 0.35 * r / 0.6, 0.3 * r / 0.6
        # a disc spans [p, p + h] along its axis, so on a face pointing the negative way it starts the full height out
        p0 = at(0 if sg > 0 else h1); p1 = at(h1 if sg > 0 else h1 + h2)
        self.disc(name + '.base', part, p0, r, h1, ax, mat)
        self.disc(name + '.top', part, p1, r * 0.6, h2, ax, mat, {('up' if ax == 'y' else 'south' if ax == 'z' else 'east') if sg > 0 else
                                                                  ('down' if ax == 'y' else 'north' if ax == 'z' else 'west'): 'black'})


# ------------------------------------------------------------------------------------------------------------------------ design
class Design:
    """name; parts {part: {'pivot', 'parent', 'axis'}}; build() -> boxes; curves() -> animations; domes: [(prefixes, cy, cz, ry, rz)]
    (lids shaded as one curved surface about an axis along x); flat: name prefixes of lid plates (facet seams hidden, renderer shade
    compensated); dense: prefixes of small pieces drawn at 4 texels per unit; scale: how big the game shows it."""
    name = 'chest'
    parts = {'base': {'pivot': (8, 0, 8), 'parent': None, 'axis': None}}
    domes = []
    flat = ()
    dense = ()
    scale = 0.78
    lining = ('velvet_sea',)

    next = NEXT_DEFAULT = {'unlock': 'opening', 'opening': 'opened_idle', 'closing': 'idle', 'reward_reveal': 'opened_idle'}

    def build(self): raise NotImplementedError
    def curves(self): return {}
    def material(self, mat, v, P, f, n, b, w, h, base): return None     # a design's own material detail (None: the library's)


# --------------------------------------------------------------------------------------------------------------------- geometry ops
def face_rect(b, f):
    ax = AXI[f]; pos = f in ('east', 'up', 'south')
    others = [i for i in range(3) if i != ax]
    return ax, (b.to[ax] if pos else b.frm[ax]), pos, [(b.frm[i], b.to[i]) for i in others], others


def hidden(b, f, boxes):
    ax, plane, pos, rect, others = face_rect(b, f)
    if f == 'down' and plane <= 0.001: return True
    if b.rot: return False
    for o in boxes:
        if o is b or o.rot or o.part != b.part: continue
        lo, hi = o.frm[ax], o.to[ax]
        inside = (lo < plane < hi) or (pos and abs(lo - plane) < 1e-6 and hi > plane) or (not pos and abs(hi - plane) < 1e-6 and lo < plane)
        if inside and all(o.frm[i] <= r[0] + 1e-6 and o.to[i] >= r[1] - 1e-6 for i, r in zip(others, rect)): return True
    return False


def _frame(b):
    return (b.rot[0], b.rot[1], tuple(round(v, 4) for v in b.rot[2])) if b.rot else None


def _face_world_rect(b, f):
    """For a face whose normal is not turned by the box's rotation (no rotation, or a rotation about the face's own axis): the world
    plane coordinate along that axis, and the world-space bounding rectangle of the face on the other two axes. Else None."""
    ax = AXI[f]
    if b.rot and 'xyz'.index(b.rot[0]) != ax: return None
    pos = f in ('east', 'up', 'south')
    plane = b.to[ax] if pos else b.frm[ax]
    o1, o2 = [k for k in range(3) if k != ax]
    corners = [(u, v) for u in (b.frm[o1], b.to[o1]) for v in (b.frm[o2], b.to[o2])]
    if b.rot:
        R = rotm(b.rot); o = np.array(b.rot[2], float)
        pts = []
        for u, v in corners:
            p = np.zeros(3); p[ax] = plane; p[o1] = u; p[o2] = v
            q = R @ (p - o) + o
            pts.append((q[o1], q[o2]))
        corners = pts
    us, vs = [c[0] for c in corners], [c[1] for c in corners]
    return plane, (min(us), max(us)), (min(vs), max(vs))


def coplanar(a, b, f, boxes=None):
    """Do face f of a and face f of b lie in one plane, facing the same way, and overlap? Same rotation: compared in the boxes' own
    frame. Otherwise, wherever both faces keep their world direction (unrotated, or turned about the face's own axis - a box turned
    about y keeps flat tops), compared in the world by their bounding rectangles (generous: a near miss counts)."""
    ax = AXI[f]
    if _frame(a) == _frame(b):
        pos = f in ('east', 'up', 'south')
        pa = a.to[ax] if pos else a.frm[ax]; pb = b.to[ax] if pos else b.frm[ax]
        if abs(pa - pb) > 1e-4: return False
        if any(min(a.to[k], b.to[k]) - max(a.frm[k], b.frm[k]) <= 1e-4 for k in range(3) if k != ax): return False
        return not (boxes is not None and not a.rot and (hidden(a, f, boxes) or hidden(b, f, boxes)))
    ra, rb = _face_world_rect(a, f), _face_world_rect(b, f)
    if ra is None or rb is None or abs(ra[0] - rb[0]) > 1e-4: return False
    return all(min(x[1], y[1]) - max(x[0], y[0]) > 1e-4 for x, y in ((ra[1], rb[1]), (ra[2], rb[2])))


def separate_coplanar(B, eps=0.05, passes=10):
    """Where two boxes have same-facing, overlapping faces in one plane, push the later one eps inward (z-fighting): every part in
    the rest pose, boxes sharing a rotation, and boxes whose faces keep their world direction under differing rotations (the flat
    tops of boxes fanned about y). 0.05 units holds up in the game's depth buffer at playing distance."""
    for _ in range(passes):
        moved = 0
        for i, a in enumerate(B):
            for b in B[i + 1:]:
                for f, ax in AXI.items():
                    if not coplanar(a, b, f, B): continue
                    pos = f in ('east', 'up', 'south')
                    th = lambda q: q.to[ax] - q.frm[ax]
                    v = b if th(b) > 3 * eps else (a if th(a) > 3 * eps else None)
                    if v is not None:                            # shave the face back
                        if pos: v.to[ax] -= eps
                        else: v.frm[ax] += eps
                    else:                                        # both too thin to shave: shift the later piece whole instead
                        d = -eps if pos else eps
                        b.frm[ax] += d; b.to[ax] += d
                    moved += 1
        if not moved: break
    return B


def face_size(b, f):
    w = {'north': 0, 'south': 0, 'up': 0, 'down': 0, 'east': 2, 'west': 2}[f]
    h = {'north': 1, 'south': 1, 'east': 1, 'west': 1, 'up': 2, 'down': 2}[f]
    return b.to[w] - b.frm[w], b.to[h] - b.frm[h]


def shelf_pack(sizes, width):
    order = sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0]))
    x = y = shelf = 0; at = {}
    for k in order:
        w, h = sizes[k]
        if x + w > width: x, y, shelf = 0, y + shelf, 0
        at[k] = (x, y); x += w; shelf = max(shelf, h)
    return at, y + shelf


# ------------------------------------------------------------------------------------------------------------------------- shading
LIGHT = np.array([0.3, 0.8, -0.52]); LIGHT /= np.linalg.norm(LIGHT)
NORMAL = {'north': (0, 0, -1), 'south': (0, 0, 1), 'east': (1, 0, 0), 'west': (-1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}
TANG = {'north': ((-1, 0, 0), (0, -1, 0)), 'south': ((1, 0, 0), (0, -1, 0)), 'east': ((0, 0, -1), (0, -1, 0)),
        'west': ((0, 0, 1), (0, -1, 0)), 'up': ((1, 0, 0), (0, 0, 1)), 'down': ((1, 0, 0), (0, 0, -1))}


def texels(b, f, w, h):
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
    p = P.reshape(-1, 1, 3)
    out = ((p > F + 1e-4) & (p < T - 1e-4)).all(-1).any(-1) if len(F) else np.zeros(p.shape[0], bool)
    q = P.reshape(-1, 3)
    for frm, to, R, o in ROT:
        l = (q - o) @ R + o
        out |= ((l > frm + 1e-4) & (l < to - 1e-4)).all(-1)
    return out.reshape(P.shape[:-1])


def _h(i, j, k):
    return np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453))[0]


def vnoise(x, y, seed=0):
    """Smooth value noise (bilinear between hashed lattice points): soft blotches, never speckle."""
    xi, yi = np.floor(x), np.floor(y); fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _h(xi, yi, seed), _h(xi + 1, yi, seed); c, d = _h(xi, yi + 1, seed), _h(xi + 1, yi + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def coin_field(P, f):
    a, b = {'up': (0, 2), 'down': (0, 2), 'north': (0, 1), 'south': (0, 1), 'east': (2, 1), 'west': (2, 1)}[f]
    if b == 1:
        A, Y = P[..., a], P[..., 1]
        row = np.floor(Y / 0.25); fy = Y / 0.25 - row
        seg = np.floor(A / 1.3 + _h(row, 3, 0) * 3); fx = A / 1.3 + _h(row, 3, 0) * 3 - seg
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
    lit = -(bdx + bdy) / (best * 1.414 + 1e-6)
    t = np.where(best < R, 2.6 + 0.3 * (best < 0.18), 1.8)
    t = np.where((best < R) & (best > R - 0.16), np.where(lit > 0.2, 3.2, np.where(lit < -0.2, 2.0, 2.6)), t)
    return np.where(_h(np.floor(A * 4), np.floor(Bv * 4), 7) < 0.035, 4.0, t)


def shade_compensation(n):
    """How much the renderer darkens a face facing n (average of Blockbench's preview and Minecraft's entity lights), in ramp steps."""
    sb = (1 + n[1]) * 0.25 + n[0] ** 2 * -0.15 + n[2] ** 2 * 0.05 + 0.5
    l0 = np.array([0.2, 1, -0.7]) / np.linalg.norm([0.2, 1, -0.7]); l1 = np.array([-0.2, 1, 0.7]) / np.linalg.norm([-0.2, 1, 0.7])
    sm = min(1.0, 0.4 + 0.6 * (max(0, n @ l0) + max(0, n @ l1)))
    return math.log(2 / (sb + sm)) / math.log(1.33)


def material(mat, v, P, f, n, b, w, h, base):
    """A material's own detail on top of the light (v), in world space where it should run across faces."""
    yy, xx = np.mgrid[0:h, 0:w]
    if mat in WOODS:
        # planks: seams every 2 units across the grain, a slightly different tone per plank, streaky grain along it, a knot here and there
        g = 'xyz'.index(b.grain) if b.grain else int(np.argmax([b.to[k] - b.frm[k] for k in range(3)]))
        across = [k for k in range(3) if k != g and abs(n[k]) < 0.5]
        if across:
            c = across[0]
            pos = P[..., c] / 2.0
            plank = np.floor(pos); fr = pos - plank
            v = v + 0.5 * (_h(plank, g, 3) - 0.5)
            streak = vnoise(P[..., g] * 0.35 + plank * 13.1, P[..., c] * 2.6, 4)
            v = v + 0.9 * (streak - 0.5) * (1 if mat != 'abyss_wood' else 0.6)
            seam = np.minimum(fr, 1 - fr) * 2.0 < (1.0 / b.px) * 1.1
            v = np.where(seam, v - 1.2, v)
            knot = vnoise(P[..., g] * 0.5, P[..., c] * 0.5 + 7, 9) > 0.86
            v = np.where(knot, v - 0.7, v)
        if mat == 'driftwood':                                     # bleached, salt-worn: lighter where it faces up
            v = v + 0.35 * max(0.0, float(n[1]))
    elif mat in ('brass', 'gold', 'silver'):
        if w >= 8 and h >= 8:
            edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
            v = v - 0.7 * (edge == (2 if min(w, h) >= 10 else 1))
    elif mat == 'verdigris':                                       # copper gone green: patina pooling in soft blotches
        q = vnoise(P[..., 0] * 0.9 + P[..., 2] * 0.4, P[..., 1] * 0.9 + P[..., 2] * 0.5, 11)
        v = v + np.where(q > 0.62, 0.8, np.where(q < 0.3, -0.6, 0.0))
    elif mat == 'iron_wet':
        if w >= 6 and h >= 3:
            v = v + 1.4 * (((xx == 2) | (xx == w - 3)) & (yy == h // 2))      # rivets
    elif mat in ('prismarine', 'prism_dark'):                     # carved stone: tiles with lit tops and a fine vein
        a, c = {'up': (0, 2), 'down': (0, 2), 'north': (0, 1), 'south': (0, 1), 'east': (2, 1), 'west': (2, 1)}[f]
        tu, tv = P[..., a] / 2.5, P[..., c] / 2.5
        fu, fv = tu - np.floor(tu), tv - np.floor(tv)
        v = v + 0.4 * (_h(np.floor(tu), np.floor(tv), 5) - 0.5)
        v = np.where((fu < 0.08) | (fv < 0.08), v - 0.9, v)
        v = v + 0.5 * (vnoise(P[..., a] * 1.3, P[..., c] * 1.3, 2) > 0.7)
    elif mat in GEMS:
        d = np.abs(xx - (w - 1) / 2) / max(1, w / 2) + np.abs(yy - (h - 1) / 2) / max(1, h / 2)
        v = 2.0 + 1.2 * (d < 0.35) + 0.5 * ((xx + yy) < (w + h) / 2 - 1) - 1.0 * (d > 0.85) + 0.3 * (v - base)
    elif mat == 'pearl':
        d = np.hypot(xx - (w - 1) * 0.35, yy - (h - 1) * 0.35) / max(1, min(w, h))
        v = v + 1.2 * (d < 0.22) - 0.3
    elif mat == 'coins':
        v = coin_field(P, f) + 0.7 * (v - base)
    elif mat == 'coin':
        if f in ('up', 'down'):
            v = v + 0.1 + 0.7 * ((np.abs(xx - (w - 1) / 2) < 1) & (np.abs(yy - (h - 1) / 2) < 1))
        else:
            v = 2.0 + 0.7 * (xx % 2 == 0) + 0.4 * (v - base)
    elif mat in ('velvet', 'velvet_sea'):
        v = v - 0.4 * (((xx + yy) % 4) == 0)
    elif mat == 'rope':                                            # twisted strands: diagonal bands
        v = v + np.where(((xx + yy) % 3) == 0, -0.8, 0.3)
    elif mat == 'kelp':
        v = v + 0.6 * (vnoise(P[..., 0] * 1.5, P[..., 1] * 0.6 + P[..., 2] * 1.5, 6) - 0.5) + np.where(xx % 4 == 1, 0.5, 0)
    elif mat in ('coral_red', 'coral_pink', 'coral_gold'):
        v = v + np.where(vnoise(P[..., 0] * 2.2, P[..., 1] * 2.2 + P[..., 2], 8) > 0.6, 0.9, 0) - 0.2
    elif mat == 'barnacle':
        v = v + np.where((xx + 2 * yy) % 3 == 0, -0.5, 0.2)
    elif mat == 'sand':
        v = v + np.where(_h(np.floor(P[..., 0] * 4), np.floor(P[..., 2] * 4 + P[..., 1] * 4), 3) < 0.15, 0.8, 0)
    return v


def tones(b, f, w, h, F, T, ROT, design):
    P, du, dv = texels(b, f, w, h)
    n = np.array(NORMAL[f], float)
    if b.rot:
        R, o = rotm(b.rot), np.array(b.rot[2], float)
        P = (P - o) @ R.T + o; n, du, dv = R @ n, R @ du, R @ dv
    mat = b.face_mat.get(f, b.mat)
    base = BASE_TONE[mat]
    v = np.full((h, w), base)
    dome = next((d for d in design.domes if b.name.startswith(d[0])), None)
    if dome:
        _, cy, cz, ry, rz = dome
        dn = np.stack([np.zeros((h, w)), (P[..., 1] - cy) / ry, (P[..., 2] - cz) / rz], -1)
        dn = dn + n * (0.6 if abs(n[0]) > 0.5 else 0.15)
        dn /= np.linalg.norm(dn, axis=-1, keepdims=True) + 1e-9
        v += 1.5 * (dn @ LIGHT) - 0.35
    else:
        v += 0.35 * float(n @ LIGHT) + 0.25 * (P[..., 1] - 6) / 6
    ao = np.zeros((h, w)); k = 0
    for d, a, c in ((0.45, 0.8, 0), (0.45, -0.8, 0), (0.45, 0, 0.8), (0.45, 0, -0.8), (0.45, 0.55, 0.55), (0.45, -0.55, 0.55),
                    (0.45, 0.55, -0.55), (0.45, -0.55, -0.55), (1.0, 1.2, 0), (1.0, -1.2, 0), (1.0, 0, 1.2), (1.0, 0, -1.2)):
        ao += occupied(P + n * d + du * a + dv * c, F, T, ROT); k += 1
    v -= 2.4 * ao / k
    flat = b.name.startswith(design.flat) if design.flat else False
    if flat and abs(n[0]) < 0.5:
        v += 0.55 * shade_compensation(n)
    px = 1.0 / b.px
    for axis, sign, dirv in ((1, -1, -du), (1, 1, du), (0, -1, -dv), (0, 1, dv)):
        idx = np.arange(w if axis == 1 else h)
        dist = idx if sign < 0 else idx[::-1]
        for ring, amt in ((0, 1.0), (1, 0.35)):
            if ring == 1 and min(w, h) < 8: continue
            sel = dist == ring
            if not sel.any(): continue
            Ps = P[:, sel] if axis == 1 else P[sel, :]
            Q = Ps + dirv * (0.4 + ring * px) - n * 0.12
            convex = ~occupied(Q, F, T, ROT)
            lit = float(dirv @ LIGHT)
            delta = (1.5 * lit if abs(lit) > 0.15 else 0.5) * amt
            if dome and abs(dirv[0]) < 0.5: delta *= 0.0 if flat else 0.3
            if axis == 1: v[:, sel] += np.where(convex, delta, 0)
            else: v[sel, :] += np.where(convex, delta, 0)
    if not flat or mat not in ('brass', 'gold', 'silver'):
        own = design.material(mat, v, P, f, n, b, w, h, base)
        v = own if own is not None else material(mat, v, P, f, n, b, w, h, base)
    return mat, np.clip(np.rint(v * 2), 0, 8).astype(int)


def atlas(boxes, design):
    sizes = {}
    for i, b in enumerate(boxes):
        for f in FACES:
            if hidden(b, f, boxes): continue
            fw, fh = face_size(b, f)
            sizes[(i, f)] = (max(1, round(fw * b.px)), max(1, round(fh * b.px)))
    size = 64
    while True:
        at, hgt = shelf_pack({k: (w + 1, h + 1) for k, (w, h) in sizes.items()}, size)
        if hgt <= size: break
        size *= 2
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0)); px = img.load()
    solid = {}
    for p in design.parts:                   # a part shades against itself and the parts riding on it / it rides on
        fam = {p} | {q for q, d in design.parts.items() if d['parent'] == p} | ({design.parts[p]['parent']} if design.parts[p]['parent'] else set())
        bs = [b for b in boxes if b.part in fam]
        st = [b for b in bs if not b.rot]
        solid[p] = (np.array([b.frm for b in st], float).reshape(-1, 3), np.array([b.to for b in st], float).reshape(-1, 3),
                    [(np.array(b.frm, float), np.array(b.to, float), rotm(b.rot), np.array(b.rot[2], float)) for b in bs if b.rot])
    uv = {}
    for (i, f), (x, y) in at.items():
        b = boxes[i]; w, h = sizes[(i, f)]
        mat, t = tones(b, f, w, h, *solid[b.part], design)
        r = ramp9(mat)
        for yy in range(h):
            for xx in range(w):
                px[x + xx, y + yy] = r[t[yy, xx]] + (255,)
        uv[(i, f)] = (x, y, x + w, y + h)
    return img, uv


# --------------------------------------------------------------------------------------------------------------------- animation
def ease_io(u): return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
def ease_out(u): return 1 - (1 - u) ** 2
def ease_in(u): return u * u
def ease_back(u, k=1.4): return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2
def seg(t, t0, t1): return min(1.0, max(0.0, (t - t0) / (t1 - t0)))
def settle(tau, amp, decay, period):
    w = 2 * math.pi / period
    return amp * math.exp(-tau / decay) * (math.cos(w * tau) + math.sin(w * tau) / (decay * w))
def bump(t, t0, t1, amp): return amp * math.sin(math.pi * seg(t, t0, t1)) ** 2


NEXT = {'unlock': 'opening', 'opening': 'opened_idle', 'closing': 'idle', 'reward_reveal': 'opened_idle'}


def baked(design):
    """{anim: {'loop', 'ticks', part: {'rot': [deg], 'move': [[x,y,z]], 'scale': [s]}}} one value per tick."""
    out = {}
    for name, (length, loop, tracks) in design.curves().items():
        n = int(round(length / TICK)) + 1
        a = {'loop': loop == 'loop', 'ticks': n, 'tracks': {}}
        for part, chans in tracks.items():
            tr = {}
            for ch, f in chans.items():
                vals = [f(round(i * TICK, 4)) for i in range(n)]
                tr[ch] = [[round(c, 4) for c in v] for v in vals] if ch == 'move' else [round(v, 4) for v in vals]
            a['tracks'][part] = tr
        out[name] = a
    return out


# ------------------------------------------------------------------------------------------------------------------------- output
NS = uuid.UUID('7c2d1a9e-3b4f-4e5a-9c8d-112233445566')


def _u(design, s): return str(uuid.uuid5(NS, design.name + ':' + s))


def kf(design, ch, t, x=0, y=0, z=0):
    return {'channel': ch, 'data_points': [{'x': str(x), 'y': str(y), 'z': str(z)}], 'uuid': _u(design, 'kf%s%s%s%s%s' % (ch, t, x, y, z)),
            'time': t, 'color': -1, 'interpolation': 'linear'}


def bbmodel(design, boxes, img, uv):
    """A Generic Model project with the part hierarchy and the animations (Blockbench runs x (and y) rotation and x position the other
    way round from the game's right-handed convention, so those are negated)."""
    els, kids = [], {p: [] for p in design.parts}
    for i, b in enumerate(boxes):
        faces = {f: ({'uv': list(uv[(i, f)]), 'texture': 0} if (i, f) in uv else {'uv': [0, 0, 0, 0], 'texture': None}) for f in FACES}
        els.append({'name': b.name, 'box_uv': False, 'rescale': False, 'locked': False, 'light_emission': 0, 'render_order': 'default',
                    'allow_mirror_modeling': True, 'from': b.frm, 'to': b.to, 'autouv': 0, 'color': list(design.parts).index(b.part) % 8,
                    'origin': list(b.rot[2] if b.rot else design.parts[b.part]['pivot']), 'faces': faces, 'type': 'cube',
                    'uuid': _u(design, 'el%d' % i), **({'rotation': [b.rot[1] if a == b.rot[0] else 0 for a in 'xyz']} if b.rot else {})})
        kids[b.part].append(_u(design, 'el%d' % i))

    def grp(p):
        ch = kids[p] + [grp(q) for q, d in design.parts.items() if d['parent'] == p]
        return {'name': p, 'origin': list(design.parts[p]['pivot']), 'rotation': [0, 0, 0], 'color': 0, 'uuid': _u(design, 'g' + p),
                'export': True, 'isOpen': True, 'locked': False, 'visibility': True, 'autouv': 0, 'children': ch}
    outliner = [grp(p) for p, d in design.parts.items() if d['parent'] is None]
    anims = []
    for an, a in baked(design).items():
        animators = {}
        for part, tr in a['tracks'].items():
            ks = []
            for i in range(a['ticks']):
                t = round(i * TICK, 4)
                if 'rot' in tr:
                    ax = design.parts[part]['axis']; d = tr['rot'][i]
                    xyz = {'x': (-d, 0, 0), 'y': (0, -d, 0), 'z': (0, 0, d)}[ax]
                    ks.append(kf(design, 'rotation', t, *xyz))
                if 'move' in tr:
                    mx, my, mz = tr['move'][i]; ks.append(kf(design, 'position', t, -mx, my, mz))
                if 'scale' in tr:
                    s = tr['scale'][i]; ks.append(kf(design, 'scale', t, s, s, s))
            animators[_u(design, 'g' + part)] = {'name': part, 'type': 'bone', 'keyframes': ks}
        anims.append({'uuid': _u(design, 'a' + an), 'name': an, 'loop': 'loop' if a['loop'] else 'hold', 'override': False,
                      'length': round((a['ticks'] - 1) * TICK, 4), 'snapping': 20, 'selected': False, 'anim_time_update': '',
                      'blend_weight': '', 'start_delay': '', 'loop_delay': '', 'animators': animators})
    buf = io.BytesIO(); img.save(buf, 'PNG')
    tex = {'path': '', 'name': design.name + '.png', 'folder': '', 'namespace': '', 'id': '0', 'particle': True, 'render_mode': 'default',
           'render_sides': 'auto', 'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False,
           'visible': True, 'internal': True, 'saved': True, 'uuid': _u(design, 'tex'),
           'source': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}
    return {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': design.name, 'model_identifier': '',
            'visible_box': [1, 1, 0], 'variable_placeholders': '', 'variable_placeholder_buttons': [], 'timeline_setups': [],
            'unhandled_root_fields': {}, 'resolution': {'width': img.width, 'height': img.height}, 'elements': els,
            'outliner': outliner, 'textures': [tex], 'animations': anims}


def part_models(design, boxes, img, uv, tex):
    out = {}
    for p in design.parts:
        els = []
        for i, b in enumerate(boxes):
            if b.part != p: continue
            faces = {f: {'uv': [round(v / img.width * 16, 4) for v in uv[(i, f)]], 'texture': '#0'} for f in FACES if (i, f) in uv}
            if not faces: continue
            el = {'name': b.name, 'from': [round(v, 3) for v in b.frm], 'to': [round(v, 3) for v in b.to], 'faces': faces}
            if b.rot: el['rotation'] = {'angle': b.rot[1], 'axis': b.rot[0], 'origin': [round(v, 3) for v in b.rot[2]]}
            els.append(el)
        out[p] = {'credit': design.name + ', tools/outbreak (rigkit)', 'textures': {'0': tex, 'particle': tex}, 'elements': els}
    return out


def zfight(boxes):
    """Every pair of same-facing faces that share a plane and overlap (see coplanar), across all parts in the rest pose."""
    hits = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            for f in AXI:
                if coplanar(a, b, f, boxes): hits.append((a.name, b.name, f, 0))
    return hits


def check(boxes):
    """Problems the game would reject or show badly: out-of-range coordinates, bad rotations, empty parts."""
    bad = []
    for b in boxes:
        if min(b.frm) < -16 or max(b.to) > 32: bad.append('%s outside -16..32' % b.name)
        if b.rot and (abs(b.rot[1]) > 45 or abs(b.rot[1] / 22.5 - round(b.rot[1] / 22.5)) > 1e-6): bad.append('%s rotation %s' % (b.name, b.rot[1]))
        if any(b.to[k] < b.frm[k] for k in range(3)): bad.append('%s inverted' % b.name)
    return bad


def build_all(design):
    boxes = separate_coplanar(design.build())
    img, uv = atlas(boxes, design)
    return boxes, img, uv


def write(design, out_dir, pack_dir=None, rig_dir=None, first_id=None):
    """The Blockbench project and atlas into out_dir; with pack_dir, the texture and part models into a resource pack (returns the
    item overrides); with rig_dir, the server's rig file."""
    boxes, img, uv = build_all(design)
    problems = check(boxes) + ['z-fighting: %s / %s %s' % h[:3] for h in zfight(boxes)]
    if problems: raise ValueError('; '.join(problems[:10]))
    os.makedirs(out_dir, exist_ok=True)
    img.save(os.path.join(out_dir, design.name + '.png'))
    json.dump(bbmodel(design, boxes, img, uv), open(os.path.join(out_dir, design.name + '.bbmodel'), 'w'), separators=(',', ':'))
    overrides = []
    if pack_dir:
        tex = 'ascensiondungeons:block/chest/' + design.name
        img.save(os.path.join(pack_dir, 'assets/ascensiondungeons/textures/block/chest', design.name + '.png'))
        for k, (p, m) in enumerate(part_models(design, boxes, img, uv, tex).items()):
            json.dump(m, open(os.path.join(pack_dir, 'assets/ascensiondungeons/models/chest', '%s_%s.json' % (design.name, p)), 'w'),
                      separators=(',', ':'))
            overrides.append({'predicate': {'custom_model_data': first_id + k}, 'model': 'ascensiondungeons:chest/%s_%s' % (design.name, p)})
    if rig_dir:
        os.makedirs(rig_dir, exist_ok=True)
        rig = {'name': design.name, 'scale': design.scale, 'next': design.next,
               'glow': [p for p, d in design.parts.items() if d.get('glow')],
               'parts': [{'name': p, 'model': (first_id or 0) + k, 'pivot': list(d['pivot']), 'parent': d['parent'], 'axis': d['axis']}
                         for k, (p, d) in enumerate(design.parts.items())],
               'animations': baked(design)}
        json.dump(rig, open(os.path.join(rig_dir, design.name + '.json'), 'w'), separators=(',', ':'))
    return boxes, overrides
