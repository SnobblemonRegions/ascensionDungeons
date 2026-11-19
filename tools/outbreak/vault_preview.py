"""A small software renderer for a block-model json with element rotations about any axis, textured from an atlas (nearest sampling).

An approximation of the game, for checking a reskin: vanilla's per-face brightness (up 1, north/south 0.8, east/west 0.6, down 0.5), no
mipmaps. Used by chest_vault.py to lay out a sheet of the reskinned chests.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

SHADE = {'up': 1.0, 'north': 0.8, 'south': 0.8, 'east': 0.6, 'west': 0.6, 'down': 0.5}
NORMAL = {'up': (0, 1, 0), 'down': (0, -1, 0), 'north': (0, 0, -1), 'south': (0, 0, 1), 'east': (1, 0, 0), 'west': (-1, 0, 0)}


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def quad(frm, to, face):
    x0, y0, z0 = frm; x1, y1, z1 = to
    return {'north': [(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)], 'south': [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)],
            'east': [(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)], 'west': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            'up': [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], 'down': [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]}[face]


def render(model, atlas, az=-33, el=24, px=20.0, out=(520, 560), centre=(8, 10, 8), ss=2, bg=(38, 42, 50, 255)):
    W, H = out[0] * ss, out[1] * ss
    zbuf = np.full((H, W), -1e9); img = np.zeros((H, W, 4), np.uint8); img[:] = bg
    a, p = math.radians(az), math.radians(el)
    c = np.array([math.sin(a) * math.cos(p), math.sin(p), -math.cos(a) * math.cos(p)])
    right = np.cross(-c, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, -c)
    at = np.asarray(atlas.convert('RGBA')); ah, aw = at.shape[:2]
    for e in model['elements']:
        r = e.get('rotation')
        for face, fd in e['faces'].items():
            q = np.array(quad(e['from'], e['to'], face), float); n = np.array(NORMAL[face], float)
            if r and r.get('angle'):
                R = rot(r['axis'], r['angle']); o = np.array(r['origin'], float); q = (q - o) @ R.T + o; n = R @ n
            if np.dot(n, c) <= 1e-6: continue
            u0, v0, u1, v1 = fd['uv']
            rel = q - np.array(centre); sx = (rel @ right) * px * ss + W / 2; sy = -(rel @ up) * px * ss + H / 2; dep = rel @ c
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                _tri(img, zbuf, at, aw, ah, [sx[i] for i in tri], [sy[i] for i in tri], [dep[i] for i in tri], [uvs[i] for i in tri], SHADE[face])
    im = Image.fromarray(img, 'RGBA')
    return im.resize(out, Image.LANCZOS) if ss > 1 else im


def _tri(img, zbuf, at, aw, ah, xs, ys, zs, uvs, shade):
    H, W = zbuf.shape
    x0, x1 = int(max(0, math.floor(min(xs)))), int(min(W - 1, math.ceil(max(xs))))
    y0, y1 = int(max(0, math.floor(min(ys)))), int(min(H - 1, math.ceil(max(ys))))
    if x1 < x0 or y1 < y0: return
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
    if abs(d) < 1e-9: return
    l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
    l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
    l2 = 1 - l0 - l1
    m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not m.any(): return
    z = l0 * zs[0] + l1 * zs[1] + l2 * zs[2]
    sub = zbuf[y0:y1 + 1, x0:x1 + 1]; m &= z > sub
    if not m.any(): return
    u = (l0 * uvs[0][0] + l1 * uvs[1][0] + l2 * uvs[2][0]) / 16 * aw
    v = (l0 * uvs[0][1] + l1 * uvs[1][1] + l2 * uvs[2][1]) / 16 * ah
    col = at[np.clip(v.astype(int), 0, ah - 1), np.clip(u.astype(int), 0, aw - 1)].astype(float)
    col[..., :3] *= shade
    region = img[y0:y1 + 1, x0:x1 + 1]
    keep = m & (col[..., 3] > 8)
    region[keep] = np.clip(col[keep], 0, 255).astype(np.uint8); sub[keep] = z[keep]


def sheet(model, entries, path, cols=4, cell=(520, 560), **kw):
    """entries: list of (label, atlas image)."""
    rows = (len(entries) + cols - 1) // cols
    sh = Image.new('RGB', (cols * cell[0], rows * cell[1]), (38, 42, 50)); d = ImageDraw.Draw(sh)
    for i, ent in enumerate(entries):
        label, atlas = ent[0], ent[1]
        sh.paste(render(ent[2] if len(ent) > 2 else model, atlas, out=cell, **kw).convert('RGB'), ((i % cols) * cell[0], (i // cols) * cell[1]))
        d.text(((i % cols) * cell[0] + 8, (i // cols) * cell[1] + 6), label, fill=(235, 235, 235))
    sh.save(path)
