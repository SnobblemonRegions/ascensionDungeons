"""Water's own parts for the vault: what replaces the pumpkin-face lock and the leaf sprig. Coordinates are the vault's own (before
chest_vault.SCALE): x east, y up, z south, the front at -z, the lid's seam at about y 15.5, its top at about y 22.

Every slot gets the brass escutcheon (a framed plate with studs and a hasp over the seam); what sits on it and on the lid tells them apart:

    base         common..epic    a five-rib scallop with a pearl, and a kelp and coral crown (pearls from uncommon, spires on epic)
    sealed       timer, locked   an hourglass run full, a padlock on the hasp, two crossed chains over the front
    open         timer, opened   the hourglass run out, the padlock open on the lid, the chain slack
    strongbox                    a porthole of glass in a riveted brass ring
    outbreak 0-3 waterlogged     the scallop under barnacles and weed, crystals in the rarity's colour growing from the lid (2, 4, 6, 8)

Chests that look the same share a shape file: a variant is a name ('base', 'sealed', 'open', 'strongbox', 'outbreak0'..'outbreak3').
"""
import random

import chest_vault as cv


def cube(name, frm, to, tile, rot=None):
    uv = cv.tile_uv(tile)
    e = {'name': name, 'from': [round(v, 4) for v in frm], 'to': [round(v, 4) for v in to], 'faces': {f: {'uv': uv, 'texture': '#0'} for f in ('north', 'east', 'south', 'west', 'up', 'down')}}
    if rot: e['rotation'] = {'angle': rot[0], 'axis': rot[1], 'origin': list(rot[2])}
    return e


def pearl(name, cx, cy, cz, d):
    """A pearl: three boxes crossed, each a little shorter than the whole, so the corners are cut away."""
    h, c = d / 2, d * 0.18
    return [cube(name + '.a', (cx - h, cy - h + c, cz - h + c), (cx + h, cy + h - c, cz + h - c), 'pearl'),
            cube(name + '.b', (cx - h + c, cy - h, cz - h + c), (cx + h - c, cy + h, cz + h - c), 'pearl'),
            cube(name + '.c', (cx - h + c, cy - h + c, cz - h), (cx + h - c, cy + h - c, cz + h), 'pearl')]


def link(name, cx, cy, z0, flat):
    """One chain link, a diamond seen from the front or a thin one turned side on."""
    if flat: return cube(name, (cx - 0.9, cy - 0.9, z0), (cx + 0.9, cy + 0.9, z0 + 0.7), 'chain', (45, 'z', (cx, cy, z0 + 0.35)))
    return cube(name, (cx - 0.35, cy - 1.2, z0 + 0.05), (cx + 0.35, cy + 1.2, z0 + 0.65), 'chain', (45, 'z', (cx, cy, z0 + 0.35)))


def chain(name, ax, ay, bx, by, z0, n):
    return [link('%s.%d' % (name, i), ax + (bx - ax) * i / (n - 1), ay + (by - ay) * i / (n - 1), z0, i % 2 == 0) for i in range(n)]


def escutcheon(studs=True):
    out = [cube('clasp.plate', (3.0, 7.4, -2.6), (13.0, 15.4, -1.2), 'brass'),
           cube('clasp.plate.back', (2.4, 7.0, -2.0), (13.6, 15.8, -1.4), 'brass'),
           cube('clasp.panel', (3.7, 8.1, -2.8), (12.3, 14.7, -2.55), 'brass_dark')]                    # a dark panel inside a raised frame
    out += [cube('clasp.frame.top', (3.0, 14.7, -3.0), (13.0, 15.5, -2.55), 'brass'), cube('clasp.frame.bottom', (3.0, 7.3, -3.0), (13.0, 8.1, -2.55), 'brass'),
            cube('clasp.frame.left', (3.0, 7.3, -3.0), (3.7, 15.5, -2.55), 'brass'), cube('clasp.frame.right', (12.3, 7.3, -3.0), (13.0, 15.5, -2.55), 'brass')]
    if studs:
        for k, (x, y) in enumerate(((2.9, 7.9), (13.1, 7.9), (2.9, 14.9), (13.1, 14.9))): out += pearl('clasp.stud.%d' % k, x, y, -3.1, 1.2)
    return out


def hasp():
    return [cube('hasp.bar', (5.8, 15.2, -3.0), (10.2, 18.4, -1.2), 'brass'), cube('hasp.tip', (6.6, 18.0, -3.0), (9.4, 18.8, -1.8), 'brass')]


def scallop(py=8.6, z0=-2.8):
    out = []
    for i, (ang, front) in enumerate(((-45, -4.2), (-22.5, -4.7), (0, -5.2), (22.5, -4.7), (45, -4.2))):
        out.append(cube('shell.rib.%d' % i, (8 - 1.3, py, front), (8 + 1.3, py + 5.4, z0), 'shell', (ang, 'z', (8, py, (front + z0) / 2))))
    out.append(cube('shell.hinge', (6.6, py - 1.0, -5.6), (9.4, py + 1.4, -3.2), 'brass'))
    return out + pearl('shell.pearl', 8, py + 0.4, -5.4, 2.6)


def crown(rar):
    top = 22.1
    out = []
    for k, (x, z, lean) in enumerate(((4.6, 6.4, 1), (11.4, 9.0, -1), (7.6, 11.4, 1))):
        px, py = x, top
        for j in range(4):
            a = 22.5 * lean * (1 if j % 2 else -1)
            h = 2.8 - 0.4 * j
            out.append(cube('kelp.%d.%d' % (k, j), (px - 1.0, py, z - 0.5), (px + 1.0, py + h, z + 0.5), 'kelp', (a, 'z', (px, py, z))))
            py += h * 0.9; px += lean * 0.5
    cz = 8.0
    out += [cube('coral.trunk', (6.9, top, cz - 1.0), (9.1, top + 3.6, cz + 1.0), 'coral'),
            cube('coral.left', (5.6, top + 2.4, cz - 0.9), (7.4, top + 5.6, cz + 0.9), 'coral', (-22.5, 'z', (7.4, top + 2.4, cz))),
            cube('coral.right', (8.6, top + 2.4, cz - 0.9), (10.4, top + 5.8, cz + 0.9), 'coral', (22.5, 'z', (8.6, top + 2.4, cz))),
            cube('coral.tip', (7.3, top + 3.6, cz - 0.9), (8.7, top + 6.4, cz + 0.9), 'coral')]
    if rar >= 1:                                                                   # pearls at the coral's foot
        for k, (x, z) in enumerate(((10.2, 6.6), (11.6, 7.6), (10.8, 8.2))): out += pearl('pearl.%d' % k, x, top + 0.5, z, 1.6)
    if rar >= 3:                                                                   # epic: a spire at each end of the lid
        for k, x in enumerate((2.4, 13.6)):
            out += [cube('spire.%d.a' % k, (x - 0.9, top - 0.6, 8.6 - 0.9), (x + 0.9, top + 3.0, 8.6 + 0.9), 'coral'), cube('spire.%d.b' % k, (x - 0.5, top + 3.0, 8.6 - 0.5), (x + 0.5, top + 4.6, 8.6 + 0.5), 'pearl')]
    return out


def hourglass(sand_on_top):
    """Nine slabs narrowing to a neck and widening again, between two brass bars; the sand fills the top three slabs or the bottom three."""
    out = [cube('glass.bar.top', (5.2, 14.0, -4.8), (10.8, 14.9, -3.5), 'brass'), cube('glass.bar.bottom', (5.2, 8.0, -4.8), (10.8, 8.9, -3.5), 'brass'),
           cube('glass.post.left', (5.2, 8.9, -4.8), (5.9, 14.0, -4.1), 'brass'), cube('glass.post.right', (10.1, 8.9, -4.8), (10.8, 14.0, -4.1), 'brass')]
    widths = (4.4, 3.4, 2.4, 1.2, 0.6, 1.2, 2.4, 3.4, 4.4)
    for i, w in enumerate(widths):
        y1 = 13.9 - 0.6 * i
        sand = (i in (0, 1, 2)) if sand_on_top else (i in (6, 7, 8))
        out.append(cube('glass.slab.%d' % i, (8 - w / 2, y1 - 0.6, -4.5), (8 + w / 2, y1, -3.8), 'sand' if sand else 'glass'))
    return out


def padlock(open_):
    out = [cube('lock.body', (6.2, 14.6, -4.4), (9.8, 17.8, -2.6), 'brass'), cube('lock.keyhole', (7.5, 15.4, -4.5), (8.5, 16.8, -4.35), 'brass_dark'),
           cube('lock.band', (6.0, 16.6, -4.6), (10.0, 17.2, -2.4), 'brass')]
    out.append(cube('lock.post.left', (6.9, 17.8, -3.9), (7.7, 19.8, -3.1), 'chain'))
    if open_:
        out.append(cube('lock.bar', (6.9, 19.4, -3.9), (9.6, 20.2, -3.1), 'chain', (-22.5, 'z', (7.3, 19.8, -3.5))))
    else:
        out += [cube('lock.post.right', (8.3, 17.8, -3.9), (9.1, 19.8, -3.1), 'chain'), cube('lock.bar', (6.9, 19.4, -3.9), (9.1, 20.2, -3.1), 'chain')]
    return out


def porthole():
    out = [cube('port.glass', (5.0, 8.6, -3.6), (11.0, 14.6, -2.7), 'glass'),
           cube('port.top', (4.2, 14.2, -4.2), (11.8, 15.4, -2.7), 'brass'), cube('port.bottom', (4.2, 7.8, -4.2), (11.8, 9.0, -2.7), 'brass'),
           cube('port.left', (4.2, 7.8, -4.2), (5.4, 15.4, -2.7), 'brass'), cube('port.right', (10.6, 7.8, -4.2), (11.8, 15.4, -2.7), 'brass')]
    for k, (x, y) in enumerate(((4.8, 8.4), (11.2, 8.4), (4.8, 14.8), (11.2, 14.8))): out += pearl('port.bolt.%d' % k, x, y, -4.3, 1.1)
    return out + [cube('port.glint', (6.0, 12.4, -3.7), (7.4, 13.6, -3.55), 'pearl')]


def outbreak(tier):
    rng = random.Random(40 + tier)
    out = scallop()
    for i in range(2 + 2 * tier):                                                   # crystals in the rarity's colour from the lid's crown
        x, z = 4.0 + rng.uniform(0, 8.0), 5.6 + rng.uniform(0, 5.6)
        h, a = 3.0 + rng.uniform(0, 3.4), rng.choice((-22.5, 0, 22.5))
        out.append(cube('crystal.%d' % i, (x - 0.9, 22.1, z - 0.9), (x + 0.9, 22.1 + h, z + 0.9), 'crystal', (a, 'z', (x, 22.1, z))))
    for k in range(5 + 3 * tier):                                                   # barnacles on the frame and body either side of the plate
        side = k % 2
        x = rng.uniform(-1.2, 1.8) if side == 0 else rng.uniform(14.2, 17.2)
        y = rng.uniform(4.8, 14.6); s = rng.uniform(0.9, 1.6)
        out.append(cube('barnacle.%d' % k, (x, y, -1.7 - s * 0.4), (x + s, y + s, -1.1), 'barnacle'))
    for k, x in enumerate((0.8, 15.2, 4.0, 12.0)):                                  # weed hanging from the lid's front edge
        out.append(cube('weed.%d' % k, (x - 0.6, 7.6 + 1.2 * (k % 2), -3.4), (x + 0.6, 15.3, -2.95), 'kelp'))
    return out


def variant(slot):
    if slot in ('timer_sealed', 'timer_open', 'strongbox'): return {'timer_sealed': 'sealed', 'timer_open': 'open', 'strongbox': 'strongbox'}[slot]
    if slot.startswith('outbreak_'): return 'outbreak%d' % ('common', 'uncommon', 'rare', 'epic').index(slot[9:])
    return 'base'


def parts(slot='common'):
    """The elements that go on the vault for this slot (the variant's own, and for the base chests the rarity's)."""
    v = variant(slot)
    if v == 'base': return escutcheon() + hasp() + scallop() + crown(('common', 'uncommon', 'rare', 'epic').index(slot))
    if v == 'sealed':
        return escutcheon() + hasp() + hourglass(True) + padlock(False) + chain('chain.a', 0.6, 4.6, 15.4, 15.0, -3.55, 9) + chain('chain.b', 15.4, 4.6, 0.6, 15.0, -3.55, 9)
    if v == 'open':
        return (escutcheon() + hasp() + hourglass(False) + padlock(True) + chain('chain.slack', 13.8, 15.0, 14.6, 5.6, -3.55, 7)
                + [link('chain.floor.%d' % i, 12.0 + 2.0 * i, 0.9, -5.2, i % 2 == 0) for i in range(3)])
    if v == 'strongbox': return escutcheon() + hasp() + porthole()
    return escutcheon() + hasp() + outbreak(int(v[-1]))
