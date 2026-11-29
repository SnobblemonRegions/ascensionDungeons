"""Water's eleven chests: clean, chunky wooden sea chests, each its own design, with small sea accents.

The style is bold and tidy: confident flat colour in a few tones, crisp edges, thick straps, big corner blocks, a big lock plate; the detail
is in the forms (a stepped barrel lid, stacked rims, framed panels), not in noisy texture. The chest stands at x 0..16, z 1.5..14.5, front
facing north (small z).

    common             Driftwood chest     blue-grey boards, dark iron straps, a round brass lock plate
    uncommon           Mariner's chest     teal lacquer, brass straps and a ridge, a rectangular lock plate with studs, a shell
    rare               Captain's trunk     navy and gold, three straps, a gold ridge, gem-set corners, a coral-orange anchor plate
    epic               Pearl reliquary     pearl-white, aqua straps, a crown of crystals, a row of pearls, a gem lock
    timer sealed/open  Tide-lock chest     slate, wrapped in chain with a padlock and an hourglass; slack and unlocked when open
    strongbox          Ship's strongbox    blue-grey squat box, an orange strap, a big riveted plate with a porthole
    outbreak x4        Sunken chests       waterlogged wood with barnacles and weed, the lid forced further open and more coral at each tier
"""
import random

import chest_paint as cp
import math
import chest_wood as cw
from chest_paint import mix, shade


def box(x1, y1, z1, x2, y2, z2, tile, fit=False, rot=None):
    """rot = (angle, y, z): tilted about the x axis through that point (the game only takes multiples of 22.5 up to 45)."""
    return (x1, y1, z1, x2, y2, z2, tile, fit, rot)


# A lid is a rounded arch seen from the side (hinge at the back, lip at the front), built from thick plates tilted in 22.5 degree
# steps over a stepped core: a few big clean faces that read as a curve, instead of many thin slices that read as ridges.
BARREL = (-45.0, -22.5, 0.0, 22.5, 45.0)
LOW = (-22.5, 0.0, 22.5)
FLAT = (0.0,)
TOP = 10.0                                    # the height of the body, where the lid starts
PLATE = 1.7                                   # the thickness of a lid plate
SPAN = 12.4                                   # the lid's depth, front to back
LIP = 1.0                                     # the straight wall of the lid below the curve


def arch(angles, c, y0):
    """The plates of an arch as (z, y, angle, length) of each plate's middle, and the outline's corners as (z, y). The outline starts at the
    front, one lip above y0, and is walked plate by plate so it closes symmetrically at the back."""
    k = 2 * math.tan(math.radians(11.25))
    n = len(angles)
    r = SPAN / (k * sum(math.cos(math.radians(a)) for a in angles)) if n > 1 else 0
    z, y = c - SPAN / 2, y0 + LIP
    plates, corners = [], [(z, y)]
    for a in angles:
        rad = math.radians(a)
        length = k * r if n > 1 else SPAN
        oz, oy = z + length / 2 * math.cos(rad), y - length / 2 * math.sin(rad)            # middle of the outer face
        plates.append((oz - PLATE / 2 * math.sin(rad), oy - PLATE / 2 * math.cos(rad), a, length))
        z, y = z + length * math.cos(rad), y - length * math.sin(rad)
        corners.append((z, y))
    return plates, corners


def outline_y(corners, z):
    for (z0, y0), (z1, y1) in zip(corners, corners[1:]):
        if z0 <= z <= z1: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return corners[0][1]


def body(t, lid=BARREL, top=TOP, dy=0.0, dz=0.0, corner=None):
    """Feet, a base rim, a body, an upper rim, four chunky corner blocks and a rounded lid. Returns the boxes, the lid (for the straps to
    follow) and the height of the lid's top."""
    b = []
    for x in (0.0, 13.0):
        for z in (1.5, 11.5):
            b.append(box(x, 0, z, x + 3.0, 1.5, z + 3.0, t['trim']))                       # feet
    b += [box(0.3, 1.5, 1.8, 15.7, 3.2, 14.2, t['trim']),                                  # base rim
          box(0.8, 3.2, 2.3, 15.2, top - 1.4, 13.7, t['wood']),                            # body
          box(0.3, top - 1.4, 1.8, 15.7, top, 14.2, t['trim'])]                            # upper rim
    for x in (0.0, 13.2):                                                                 # corner blocks, proud of the rims
        for z in (1.5, 11.7):
            b.append(box(x, 1.5, z, x + 2.8, top + 0.3, z + 2.8, corner if corner is not None else t['trim']))
    y0, c = top + 0.3 + dy, 8.0 + dz
    plates, corners = arch(lid, c, y0)
    b.append(box(0.3, y0, c - SPAN / 2, 15.7, y0 + LIP, c + SPAN / 2, t['lid']))           # the straight lip
    if len(lid) > 1:                                                                       # the core under the plates (not needed for a flat slab)
        steps = 10
        for j in range(steps):
            za, zb = c - SPAN / 2 + SPAN * j / steps, c - SPAN / 2 + SPAN * (j + 1) / steps
            hi = min(outline_y(corners, za), outline_y(corners, zb)) - PLATE * 0.9
            if hi - (y0 + LIP) > 0.3: b.append(box(0.4, y0 + LIP - 0.01, za, 15.6, hi, zb, t['lid']))
    for (zc, yc, a, length) in plates:
        b.append(box(0.3, yc - PLATE / 2, zc - length / 2, 15.7, yc + PLATE / 2, zc + length / 2, t['lid'], False, (a, yc, zc)))
    return b, {'plates': plates, 'y0': y0, 'c': c}, max(y for _, y in corners)


def bands(lid, xs, tile, w=3.0, top=TOP, dz=0.0, studs=None, wrap=True):
    """Thick straps over the lid, following its plates, and down the lid's lip and the front and back of the body; optional studs down the front."""
    out = []
    for cx in xs:
        lo, hi = cx - w / 2, cx + w / 2
        for (zc, yc, a, length) in lid['plates']:                                          # one strap plate per lid plate, a touch proud
            rad = math.radians(a)
            zs, ys = zc + 0.28 * math.sin(rad), yc + 0.28 * math.cos(rad)
            out.append(box(lo, ys - PLATE / 2, zs - length / 2, hi, ys + PLATE / 2, zs + length / 2, tile, False, (a, ys, zs)))
        y0 = lid['y0']
        out += [box(lo, y0, 1.5 + dz, hi, y0 + LIP, 2.0 + dz, tile), box(lo, y0, 14.0 + dz, hi, y0 + LIP, 14.5 + dz, tile)]
        if wrap:
            out += [box(lo, 1.5, 1.5, hi, top + 0.2, 2.3, tile), box(lo, 1.5, 13.7, hi, top + 0.2, 14.5, tile)]
        if studs is not None:
            out += [box(cx - 0.55, y, 1.2, cx + 0.55, y + 1.1, 1.55, studs) for y in (3.6, 6.6)]
    return out


def lock_plate(tile, dark, w=4.2, shield=False, top=TOP):
    """A big lock plate across the seam with a keyhole; a shield has chamfered corners (two boxes crossing)."""
    h0, h1 = top - 3.0, top + 2.4
    out = []
    if shield:
        out += [box(8 - w / 2, h0 + 0.7, 1.1, 8 + w / 2, h1 - 0.7, 1.55, tile), box(8 - w / 2 + 0.7, h0, 1.1, 8 + w / 2 - 0.7, h1, 1.55, tile)]
    else:
        out.append(box(8 - w / 2, h0, 1.1, 8 + w / 2, h1, 1.55, tile))
    out += [box(7.2, top - 0.4, 0.95, 8.8, top + 1.0, 1.2, dark), box(7.65, top - 1.5, 0.95, 8.35, top - 0.3, 1.2, dark)]   # the keyhole
    return out


def growth(tile, count, seed, y0, big=1.0):
    """Crystals standing on the lid: boxes of varying height."""
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        w = rng.choice((1.2, 1.6, 2.0)) * big
        x, z = rng.uniform(2.0, 14.0 - w), rng.uniform(3.0, 13.0 - w)
        out.append(box(x, y0 - 0.3, z, x + w, y0 + rng.uniform(2.0, 5.0) * big, z + w, tile))
    return out


def designs(seed=2024):
    r = random.Random(seed)
    N = cp.N
    out = {}

    def tiles(A, wood, trim, band, plate=None, lid=None):
        t = {'wood': A.add('wood', cw.clean(wood, r, rows=11, groove=5, streaks=3)),
             'lid': A.add('lid', cw.clean(lid or shade(wood, 1.05), r, rows=11, groove=0, streaks=3)),
             'trim': A.add('trim', cw.clean(trim, r, rows=5)),
             'band': A.add('band', cw.brass(band, r, rows=19)),
             'plate': A.add('plate', cw.brass(plate or band, r, rows=19)),
             'dark': A.add('dark', cw.solid((14, 12, 14)))}
        return t

    # ---- common: the driftwood chest ---------------------------------------------------------------------------------------
    A = cw.Atlas()
    t = tiles(A, (126, 146, 152), (84, 98, 110), (58, 66, 80), plate=(204, 162, 72))
    b, lv, ytop = body(t, lid=LOW)
    b += bands(lv, (3.6, 12.4), t['band'], studs=t['plate']) + lock_plate(t['plate'], t['dark'], shield=True)
    out['common'] = (A.build(), b)

    # ---- uncommon: the mariner's chest -----------------------------------------------------------------------------------------
    A = cw.Atlas()
    t = tiles(A, (36, 150, 152), (18, 86, 96), (226, 180, 70), plate=(236, 196, 90))
    shellt = A.add('shell', cw.scallop((246, 238, 226), (60, 170, 172)))
    b, lv, ytop = body(t, lid=BARREL, corner=t['band'])
    b += bands(lv, (3.6, 12.4), t['band'], studs=t['plate'])
    b.append(box(0.6, ytop - 0.2, 7.2, 15.4, ytop + 0.5, 8.8, t['band']))                   # a ridge along the lid's crown
    b += lock_plate(t['plate'], t['dark'], w=4.6)
    b.append(box(6.7, ytop - 3.2, 1.25, 9.3, ytop - 0.6, 1.8, shellt, True))                # a scallop above the lock
    out['uncommon'] = (A.build(), b)

    # ---- rare: the captain's trunk -------------------------------------------------------------------------------------------
    A = cw.Atlas()
    t = tiles(A, (36, 64, 132), (22, 38, 88), (238, 192, 62), plate=(240, 124, 72))
    gem = A.add('gem', cp.gem((90, 230, 236), r, (14, 50, 70)))
    anchor = A.add('anchor', cw.anchor_plate(r, metal=(240, 130, 76), ink=(90, 40, 20)))
    b, lv, ytop = body(t, lid=BARREL, corner=t['trim'])
    b += bands(lv, (2.6, 8.0, 13.4), t['band'], w=2.4, studs=t['band'])
    b.append(box(0.6, ytop - 0.2, 7.0, 15.4, ytop + 0.6, 9.0, t['band']))
    b += [box(x, TOP - 1.2, z, x + 1.6, TOP + 0.3, z + 0.4, gem, True) for x in (0.6, 13.8) for z in (1.15,)]   # gems in the front corners
    b.append(box(5.4, TOP - 4.8, 1.1, 10.6, TOP + 0.4, 1.55, anchor, True))                # a coral-orange anchor plate
    out['rare'] = (A.build(), b)

    # ---- epic: the pearl reliquary ----------------------------------------------------------------------------------------------
    A = cw.Atlas()
    t = tiles(A, (232, 236, 244), (160, 176, 196), (90, 208, 226), plate=(226, 188, 84))
    pearl = A.add('pearl', cw.pearl_ball())
    gem = A.add('gem', cp.gem((90, 232, 240), r, (20, 70, 88)))
    coral = A.add('crown', cp.coral((120, 232, 240), r))
    b, lv, ytop = body(t, lid=BARREL, corner=t['band'])
    b += bands(lv, (8.0,), t['band'], w=5.0) + bands(lv, (2.4, 13.6), t['trim'], w=1.8, wrap=False)
    for x in (3.4, 5.7, 10.3, 12.6):                                                       # pearls along the lid front
        b.append(box(x - 0.7, TOP + 0.5, 1.1, x + 0.7, TOP + 1.9, 1.9, pearl, True))
    b += lock_plate(t['plate'], t['dark'], w=3.4, shield=True)
    b.append(box(6.7, TOP - 3.6, 0.9, 9.3, TOP - 1.1, 1.2, gem, True))
    for xc, h in ((5.2, 1.4), (6.6, 2.4), (8.0, 3.6), (9.4, 2.4), (10.8, 1.4)):             # a crown of crystals
        b.append(box(xc - 0.6, ytop + 0.5, 6.4, xc + 0.6, ytop + 0.5 + h, 9.6, coral))
    out['epic'] = (A.build(), b)

    # ---- timer chests: the tide-lock chest -------------------------------------------------------------------------------------
    for slot, sealed in (('timer_sealed', True), ('timer_open', False)):
        A = cw.Atlas()
        t = tiles(A, (60, 68, 86), (34, 40, 54), (150, 158, 170), plate=(212, 170, 76))
        chainT = A.add('chain', cw.chain((170, 178, 190), r))
        hour = A.add('hour', cw.hourglass((212, 170, 76), (255, 96, 64) if sealed else (84, 224, 116), 0.85 if sealed else 0.12, r))
        b, lv, ytop = body(t, lid=BARREL)
        b.append(box(5.0, TOP - 4.4, 1.1, 11.0, TOP + 0.2, 1.55, hour, True))              # an hourglass in the lock plate
        if sealed:
            b += bands(lv, (8.0,), chainT, w=1.6)
            b.append(box(0.1, 4.2, 1.2, 15.9, 5.6, 14.8, chainT))                          # a chain belt right round
            b += [box(6.2, 2.0, 0.5, 9.8, 5.4, 1.2, t['plate']), box(6.9, 5.4, 0.7, 7.6, 7.0, 1.1, t['plate']),
                  box(8.4, 5.4, 0.7, 9.1, 7.0, 1.1, t['plate']), box(6.9, 6.5, 0.7, 9.1, 7.1, 1.1, t['plate'])]     # a padlock
        else:                                                                               # the chain slack on the floor, the lock open
            b += [box(1.5, 0, 0.3, 9.5, 0.7, 1.4, chainT), box(7.0, 0, -0.6, 14.0, 0.7, 0.5, chainT)]
            b += [box(11.0, 0, 0.1, 14.0, 2.0, 1.4, t['plate']), box(11.4, 2.0, 0.5, 12.2, 3.4, 1.0, t['plate'])]
        out[slot] = (A.build(), b)

    # ---- strongbox: the ship's strongbox -------------------------------------------------------------------------------------------
    A = cw.Atlas()
    t = tiles(A, (96, 118, 134), (58, 74, 90), (232, 130, 52), plate=(74, 92, 110))
    port = A.add('porthole', cw.porthole((214, 172, 78), (70, 212, 222), r))
    rivet = A.add('rivet', cw.brass((214, 172, 78), r, rows=4))
    top = 8.0
    b, lv, ytop = body(t, lid=FLAT, top=top, corner=t['band'])
    b += bands(lv, (8.0,), t['band'], w=3.4, top=top)
    b.append(box(2.0, 3.0, 1.1, 14.0, top - 0.6, 1.55, t['plate']))                         # a big plate over the front
    b.append(box(5.2, 3.2, 0.9, 10.8, top - 0.8, 1.15, port, True))
    b += [box(x - 0.6, y, 0.95, x + 0.6, y + 1.2, 1.2, rivet) for x in (3.0, 13.0) for y in (3.4, top - 2.2)]
    out['strongbox'] = (A.build(), b)

    # ---- outbreak: the sunken chests ----------------------------------------------------------------------------------------------------
    for i, (name, colour) in enumerate((('common', 0xC1C5CF), ('uncommon', 0x1BD7E8), ('rare', 0x38CCEF), ('epic', 0xAF69FF))):
        col = ((colour >> 16) & 255, (colour >> 8) & 255, colour & 255)
        A = cw.Atlas()
        t = tiles(A, (78, 98, 82), (44, 58, 56), (60, 112, 106), plate=(60, 112, 106))
        glow = A.add('glow', cp.coral(mix(col, (255, 255, 255), 0.25), r))
        cr = A.add('coral', cp.coral(col, r))
        bar = A.add('barn', cw.barnacles(cp.Image.new('RGB', (N, N), (86, 84, 74)), r, 0.05))
        weed = A.add('weed', cw.weed((46, 128, 72), r))
        dy, dz = (0.0, 0.0, 1.5, 3.0)[i], (0.0, 0.0, 0.5, 1.0)[i]
        b, lv, ytop = body(t, lid=LOW if i < 2 else BARREL, dy=dy, dz=dz)
        b += bands(lv, (4.0, 12.0), t['band'], dz=dz)
        if i >= 1:
            b.append(box(1.4, TOP, 2.6, 14.6, TOP + 0.2, 13.4, glow))                       # the glow inside, seen through the gap
        rng = random.Random(40 + i)
        for _ in range(4 + 2 * i):                                                           # barnacles on the planks
            x, y = rng.uniform(1.5, 14.0), rng.uniform(3.6, TOP - 1.6)
            b.append(box(x, y, 1.0, x + 1.3, y + 0.9, 1.7, bar, True))
        for x in rng.sample([2.0, 4.8, 7.6, 10.4, 13.2], 2 + i // 2):                       # weed hanging down the front
            b.append(box(x, TOP - 5.0 - rng.uniform(0, 1.5), 1.0, x + 0.9, TOP + 0.4, 1.5, weed))
        for _ in range(2 + 2 * i):                                                           # coral round the foot
            x = rng.choice((rng.uniform(-2.0, 0.2), rng.uniform(15.6, 17.8)))
            z = rng.uniform(3, 12)
            b.append(box(x, 0, z, x + 1.4, rng.uniform(1.5, 3.6), z + 1.4, cr))
        b += growth(cr, (3, 5, 8, 12)[i], 70 + i, ytop + (0.5 if i == 3 else 0), big=(0.8, 1.0, 1.3, 1.7)[i])
        out['outbreak_' + name] = (A.build(), b)
    return out
