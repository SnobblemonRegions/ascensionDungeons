"""The dungeon chests: the Halloween vault (Hallowbound Reliquary, CobbleTowers) reskinned once per slot of each dungeon type.

The shape is the vault's own closed model (vault/vault_full.json, minus the candy hidden inside) and it never changes; only the 1024 px
atlas does. Every atlas pixel belongs to one of four materials, told apart by hue and saturation, and is re-coloured through a five-stop ramp by
how light it is within its material, so all the hand-painted shading, edges and outlines survive:

    wood    the planks, lid boards and the lock face (orange / brown in the original)
    iron    the frame, corner columns, bands and hinges (grey-violet)
    accent  the handles and feet (teal)
    leaf    the sprig on the lid and the ivy (green)

Anything else (the candy) is left alone. A slot is a palette: four ramps. The model files are tiny children of one shared shape.
"""
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = 0.6                                 # the vault is 25 units wide; a chest cell is 16
SHAPE = 'ascensiondungeons:chest/vault_shape_'       # + the variant


def hexs(*cols):
    return [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in cols]


def shape(parts=None, scale=None):
    """The closed vault as one model: no candy, shrunk about the middle of the floor to fit a block. UVs are atlas fractions, so they stay.
    With parts (a dungeon type's own elements, see types_water.py) the original's pumpkin-face lock and leaf sprig are taken off and the
    parts put on in their place."""
    m = json.load(open(os.path.join(HERE, 'vault', 'vault_full.json')))
    drop = ('sweet', 'candy') + (('lock', 'stem', 'ivy') if parts else ())
    out = [e for e in m['elements'] if not e.get('name', '').startswith(drop)] + [dict(p, rotation=dict(p['rotation'])) if 'rotation' in p else dict(p) for p in (parts or [])]
    k = SCALE if scale is None else scale
    sc = lambda p: [round(8 + k * (p[0] - 8), 4), round(k * p[1], 4), round(8 + k * (p[2] - 8), 4)]
    for e in out:
        e['from'], e['to'] = sc(e['from']), sc(e['to'])
        if 'rotation' in e: e['rotation']['origin'] = sc(e['rotation']['origin'])
    m['elements'] = out
    m['credit'] = 'Hallowbound Reliquary v3.1 (CobbleTowers), scaled; dungeon reskins are children of this model'
    return m


# ---- the four materials ---------------------------------------------------------------------------------------------
_src = Image.open(os.path.join(HERE, 'vault', 'vault.png')).convert('RGBA')
_rgb = np.asarray(_src, float)
_hsv = np.asarray(_src.convert('RGB').convert('HSV'), float)
_h, _s = _hsv[..., 0] * 360 / 255, _hsv[..., 1] / 255
_lum = (_rgb[..., 0] * 0.299 + _rgb[..., 1] * 0.587 + _rgb[..., 2] * 0.114)
_solid = _rgb[..., 3] > 8
MATERIAL = {
    'iron': _solid & (_s < 0.30),
    'accent': _solid & (_s >= 0.30) & (_h >= 140) & (_h < 215),
    'leaf': _solid & (_s >= 0.30) & (_h >= 60) & (_h < 140),
}
MATERIAL['wood'] = _solid & (_s >= 0.30) & ((_h < 55) | (_h >= 340)) & ~MATERIAL['iron']
# where each material's light range lies, so a ramp spreads over what the original actually uses
_RANGE = {k: (np.percentile(_lum[m], 2), np.percentile(_lum[m], 98)) for k, m in MATERIAL.items() if m.any()}


def paint(palette):
    """palette: {'wood': ramp, 'iron': ramp, 'accent': ramp, 'leaf': ramp}, a ramp being five (r, g, b) from dark to light."""
    out = _rgb.copy()
    for name, ramp in palette.items():
        if name not in MATERIAL: continue                 # the extra ramps for a type's own parts
        m = MATERIAL[name]
        lo, hi = _RANGE[name]
        t = np.clip((_lum[m] - lo) / max(hi - lo, 1e-6), 0, 1) * (len(ramp) - 1)
        i = np.minimum(t.astype(int), len(ramp) - 2); f = (t - i)[:, None]
        r = np.array(ramp, float)
        out[m, :3] = r[i] * (1 - f) + r[i + 1] * f
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
    return add_tiles(img, {**EXTRA, **palette})


PEARL = hexs('#7a7488', '#aaa6bc', '#d6d4e4', '#f0eef8', '#ffffff')
CORAL = hexs('#5a1a1c', '#9a3030', '#e05a48', '#ff8a6a', '#ffc8a8')
EXTRA = {'shell': hexs('#5a3a46', '#a06a78', '#e0a8b0', '#f8d4d8', '#fff0f0'), 'brass': hexs('#3a2a0c', '#6e5018', '#a87e26', '#dcb046', '#fae48e'),
         'pearl': PEARL, 'coral': CORAL, 'kelp': hexs('#0f2a1c', '#1b4a2c', '#2c7040', '#46a05a', '#86d487'),
         'brass_dark': hexs('#1a1204', '#3a2a0c', '#5c4214', '#7e5c1c', '#a87e26'), 'glass': hexs('#0a3a4a', '#14708a', '#26a8c4', '#60d4e8', '#c0f4ff'),
         'sand': hexs('#6a4a14', '#a87a20', '#dcaa3a', '#f4cc64', '#fff0b0'), 'chain': hexs('#14161c', '#2a2e3a', '#4a5062', '#7a8298', '#aab2c8'),
         'barnacle': hexs('#3a3e3a', '#5e645c', '#8a9086', '#b8beb0', '#e4e8dc'), 'crystal': hexs('#0a4a5a', '#16809a', '#28b8d4', '#70e0f0', '#d0fcff')}
TILES = list(EXTRA)       # extra 16 px tiles for a type's own parts, in the atlas's empty lower half
TILE_Y = 640


def tile_uv(name):
    i = TILES.index(name)
    return [round((i * 16 + 2) / 64, 5), round((TILE_Y + 2) / 64, 5), round((i * 16 + 14) / 64, 5), round((TILE_Y + 14) / 64, 5)]


def add_tiles(img, pal):
    """Paints the part tiles in the slot's colours: a lit top-left edge and a shaded bottom-right one on every tile, and what each material needs
    (ribs on the shell, speckle on coral and barnacles, a glint on glass, sparkle on sand, facets on crystal)."""
    img = img.copy(); px = img.load()
    for i, name in enumerate(TILES):
        r = pal[name]
        for y in range(16):
            for x in range(16):
                c = r[2]
                if name == 'shell' and (x // 3) % 2: c = r[3]
                if name == 'kelp' and x % 5 == 2: c = r[3]
                if name in ('coral', 'barnacle') and (x * 7 + y * 3) % 11 == 0: c = r[3] if name == 'coral' else r[1]
                if name == 'pearl': c = r[4] if (x, y) in ((4, 4), (5, 4), (4, 5)) else r[2]
                if name == 'glass' and abs(x - y) < 2: c = r[3]
                if name == 'sand' and (x * 5 + y * 9) % 7 == 0: c = r[4]
                if name == 'crystal' and x > 7: c = r[1] if y > 7 else r[3]
                if name == 'chain' and (x in (3, 12) or y in (3, 12)): c = r[3]
                if x < 1 or y < 1: c = r[4]
                if x > 14 or y > 14: c = r[0]
                px[i * 16 + x, TILE_Y + y] = tuple(c) + (255,)
    return img


def ramp_of(rgb, lo=0.35, hi=1.35):
    """A five-stop ramp round one colour, for a rarity's own colour."""
    return [tuple(min(255, int(c * k)) for c in rgb) for k in np.linspace(lo, hi, 5)]


# ---- Water ----------------------------------------------------------------------------------------------------------
SLOTS = ['common', 'uncommon', 'rare', 'epic', 'timer_sealed', 'timer_open', 'strongbox',
         'outbreak_common', 'outbreak_uncommon', 'outbreak_rare', 'outbreak_epic']
RARITY = {'common': (0xC1, 0xC5, 0xCF), 'uncommon': (0x1B, 0xD7, 0xE8), 'rare': (0x38, 0xCC, 0xEF), 'epic': (0xAF, 0x69, 0xFF)}

KELP = hexs('#0f2a1c', '#1b4a2c', '#2c7040', '#46a05a', '#86d487')
VERDIGRIS = hexs('#0c3a3a', '#146060', '#1f8c86', '#39b8aa', '#86e8d4')
IRON = hexs('#0c0e14', '#1a1e2a', '#2c3342', '#454e62', '#66728a')
GOLD = hexs('#3a2a0c', '#6e5018', '#a87e26', '#dcb046', '#fae48e')


def water():
    out = {}
    out['common'] = {'wood': hexs('#26343f', '#3a4d5b', '#546b7c', '#7490a3', '#a2bccb'), 'iron': IRON, 'accent': VERDIGRIS, 'leaf': KELP}
    out['uncommon'] = {'wood': hexs('#0c3840', '#136068', '#1c8890', '#2eb0b4', '#74e0da'), 'iron': GOLD, 'accent': hexs('#10264a', '#1a3f78', '#2a62a8', '#4a8ad0', '#8cbcf0'), 'leaf': KELP}
    out['rare'] = {'wood': hexs('#0a1636', '#122a66', '#1a44a0', '#2a66cc', '#62a0ee'), 'iron': GOLD,
                   'accent': hexs('#6a2210', '#a63c1c', '#e0602e', '#ff9058', '#ffc8a0'), 'leaf': hexs('#4a1a2c', '#7a2c4a', '#b04a6e', '#e07a9c', '#ffb4cc')}
    out['epic'] = {'wood': hexs('#5a6278', '#8890a8', '#b4bcd0', '#d8deec', '#fafcff'), 'iron': hexs('#08384e', '#106884', '#1a9cc0', '#46ccea', '#a4f0ff'),
                   'accent': hexs('#6a3a5c', '#a0648c', '#d090b8', '#f0bcd8', '#fff0f8'), 'leaf': VERDIGRIS}
    slate = hexs('#1a222a', '#28333d', '#3a4856', '#50616f', '#6e8190')
    out['timer_sealed'] = {'wood': slate, 'iron': hexs('#060709', '#101318', '#1e222c', '#2e3442', '#444c5e'),
                           'accent': hexs('#3a0e0e', '#6a1a18', '#a22a26', '#d44a40', '#ff8c78'), 'leaf': hexs('#1a2a24', '#2a3e36', '#3e564c', '#587268', '#7a948a')}
    out['timer_open'] = {'wood': hexs('#26323c', '#3a4a58', '#526676', '#728a9c', '#9cb4c4'), 'iron': hexs('#12151c', '#222834', '#364050', '#505c72', '#76849c'),
                         'accent': hexs('#0c3a1a', '#146a2c', '#22a448', '#52d874', '#b4ffc4'), 'leaf': KELP}
    out['strongbox'] = {'wood': hexs('#101c28', '#1a2e42', '#284862', '#3a6684', '#5e90ae'), 'iron': hexs('#3a1808', '#6c3010', '#b05420', '#f08a38', '#ffc880'),
                        'accent': hexs('#08343c', '#0f5e6c', '#188c9c', '#2cc0d0', '#80ecf4'), 'leaf': hexs('#2a2a30', '#3e3e48', '#585864', '#76768a', '#9898b0')}
    wet = hexs('#0e1816', '#182826', '#243e3a', '#345650', '#4a7a72')
    for name, rgb in RARITY.items():
        out['outbreak_' + name] = {'wood': wet, 'iron': hexs('#0a100f', '#141c1a', '#222e2c', '#364644', '#52665f'), 'accent': ramp_of(rgb), 'leaf': ramp_of(rgb, 0.3, 1.2), 'crystal': ramp_of(rgb, 0.3, 1.4), 'kelp': hexs('#0c1c14', '#16342a', '#24523c', '#386e4c', '#58946a')}
    return out


def designs():
    """slot -> (atlas image, 'vault'): a texture on the shared shape."""
    import types_water
    return {slot: (paint({'kelp': p['leaf'], **p}), 'vault:' + types_water.variant(slot)) for slot, p in water().items()}
