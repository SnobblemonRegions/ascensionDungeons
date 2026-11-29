"""The Water dungeon's chest screen: the vanilla 9x3 chest screen (176 x 168), redrawn as an open sea chest.

The art reaches the client as one glyph of a resource-pack font, drawn through the screen's title (the only part of a vanilla
container screen a server can change); see chest_gui.py for the font and the title. Slots stay exactly where vanilla puts them:
chest items at x = 8 + 18c, y = 18 + 18r; inventory at y = 85 + 18r; hotbar at y = 143. The title is drawn at (8, 6) and the
"Inventory" label at (8, 74) in vanilla's dark grey, so both sit on pale ground.

    header      a brass nameplate across the top left for the chest's name; a sea-glass porthole on the right
    chest rows  a velvet-lined tray, the open chest itself: each slot a recessed well with a lit lower rim
    divider     a riveted brass strap; a pale driftwood tag behind the "Inventory" label
    inventory   a deck of driftwood planks, slots as darker sockets; a brass rail above the hotbar
    margins     kelp down the left edge, coral and a barnacle cluster at the bottom right - never over a slot or a label

    python gui_water.py <out.png> [preview.png]
"""
import math, sys
from PIL import Image
import rigkit as rk

W, H = 176, 168


def ramp(name): return rk.ramp9(name)


WOOD, PLANK, BRASS, BRASS_D = ramp('ship_wood'), ramp('driftwood'), ramp('brass'), ramp('brass_dark')
VELVET, KELP, CORAL, GLASS, BARN, IRON = ramp('velvet_sea'), ramp('kelp'), ramp('coral_red'), ramp('sea_glass'), ramp('barnacle'), ramp('iron_wet')


class Canvas:
    def __init__(self):
        self.im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); self.px = self.im.load()

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H: self.px[x, y] = tuple(c[:3]) + (255,)

    def rect(self, x0, y0, x1, y1, c):            # inclusive
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): self.set(x, y, c)

    def get(self, x, y): return self.px[x, y]


def h(i, j, k=0):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return (n ^ (n >> 16)) / 0xffffffff


def planks(cv, x0, y0, x1, y1, R, plank_h=6, seed=0):
    """Horizontal planks: per-plank tone, grain streaks along x, dark seams, a lit top edge and an occasional knot."""
    for y in range(y0, y1 + 1):
        p = (y - y0) // plank_h; fy = (y - y0) % plank_h
        base = 4 + (1 if h(p, seed) > 0.6 else -1 if h(p, seed) < 0.3 else 0)
        for x in range(x0, x1 + 1):
            t = base
            if h(x // 5 + p * 13, y, seed) > 0.82: t -= 1                    # grain streaks
            if h(x // 3, p, seed + 7) > 0.93 and fy in (2, 3): t -= 2          # knots
            if fy == 0: t += 1                                                 # lit top edge
            if fy == plank_h - 1: t = 1                                        # seam
            if (x - x0 + p * 23) % 47 == 0 and fy < plank_h - 1: t = 2         # butt joints
            cv.set(x, y, R[max(0, min(8, t))])


def bevel_box(cv, x0, y0, x1, y1, R, base=4, light=6, dark=2):
    cv.rect(x0, y0, x1, y1, R[base])
    for x in range(x0, x1 + 1): cv.set(x, y0, R[light]); cv.set(x, y1, R[dark])
    for y in range(y0, y1 + 1): cv.set(x0, y, R[light]); cv.set(x1, y, R[dark])
    cv.set(x1, y0, R[base]); cv.set(x0, y1, R[base])


def rivet(cv, x, y, R=BRASS):
    cv.set(x, y, R[7]); cv.set(x + 1, y, R[5]); cv.set(x, y + 1, R[5]); cv.set(x + 1, y + 1, R[2])


def well(cv, x, y, inner, rim_dark, rim_light):
    """An 18 x 18 slot: a recessed well, dark at the top and left (in shadow), lit along the bottom and right."""
    cv.rect(x, y, x + 17, y + 17, inner[2])
    for i in range(18):
        cv.set(x + i, y, rim_dark); cv.set(x, y + i, rim_dark)
        cv.set(x + i, y + 17, rim_light); cv.set(x + 17, y + i, rim_light)
    for i in range(1, 17):
        cv.set(x + i, y + 1, inner[1]); cv.set(x + 1, y + i, inner[1])
    cv.set(x + 17, y, inner[3]); cv.set(x, y + 17, inner[3])


def build():
    cv = Canvas()
    # ---- frame: the chest's oak body all round, a brass band at every edge
    planks(cv, 0, 0, W - 1, H - 1, WOOD, 7, seed=1)
    for x in range(W):
        cv.set(x, 0, WOOD[1]); cv.set(x, H - 1, WOOD[0])
    for y in range(H):
        cv.set(0, y, WOOD[1]); cv.set(W - 1, y, WOOD[0])
    for x0, y0, x1, y1 in ((0, 0, 9, 9), (W - 10, 0, W - 1, 9), (0, H - 10, 9, H - 1), (W - 10, H - 10, W - 1, H - 1)):
        bevel_box(cv, x0, y0, x1, y1, BRASS, 4, 7, 1)                          # brass corner caps
    for cx, cy in ((3, 3), (W - 5, 3), (3, H - 5), (W - 5, H - 5)): rivet(cv, cx, cy)

    # ---- header: the nameplate (title at 8,6 in dark grey) and the porthole
    bevel_box(cv, 4, 3, 140, 15, BRASS, 6, 8, 2)
    for x in range(6, 139):                                                     # an engraved line inside the plate's border
        cv.set(x, 5, BRASS[4]); cv.set(x, 13, BRASS[4])
    for y in range(5, 14):
        cv.set(6, y, BRASS[4]); cv.set(138, y, BRASS[4])
    cv.rect(7, 6, 137, 12, (246, 228, 172))                                     # the plate's face: pale polished brass, so the title reads
    for x in range(7, 138, 3):
        if h(x, 9) > 0.7: cv.set(x, 12, BRASS[7])                               # wear along its lower edge
    pcx, pcy, pr = 158, 8, 7                                                    # porthole: brass bezel, sea-glass, a glint
    for y in range(pcy - pr - 1, pcy + pr + 2):
        for x in range(pcx - pr - 1, pcx + pr + 2):
            d = math.hypot(x - pcx, y - pcy)
            if d <= pr - 2.2:
                g = GLASS[3 + (1 if (x - pcx) + (y - pcy) < -2 else 0) - (1 if d > pr - 3.4 else 0)]
                cv.set(x, y, g)
            elif d <= pr + 0.4:
                lit = (x - pcx) + (y - pcy) < 0
                cv.set(x, y, BRASS[6 if lit else 3] if d > pr - 0.8 else BRASS[5 if lit else 2])
    for gx, gy in ((pcx - 3, pcy - 3), (pcx - 2, pcy - 3), (pcx - 3, pcy - 2)): cv.set(gx, gy, GLASS[8])
    for k in range(8):                                                          # bezel bolts
        a = math.radians(45 * k + 22.5)
        cv.set(round(pcx + (pr - 0.6) * math.cos(a)), round(pcy + (pr - 0.6) * math.sin(a)), BRASS[8])
    for bx, by in ((146, 3), (149, 13), (171, 15)):                             # a few bubbles drifting off it
        cv.set(bx, by, GLASS[7]); cv.set(bx + 1, by, GLASS[5])

    # ---- chest tray: velvet lining round the three rows, a brass lip
    bevel_box(cv, 5, 15, 170, 72, BRASS_D, 3, 5, 1)
    cv.rect(6, 16, 169, 71, VELVET[3])
    for y in range(16, 72):                                                     # the lining's quilting
        for x in range(6, 170):
            if (x + y) % 6 == 0 or (x - y) % 6 == 0: cv.set(x, y, VELVET[2])
    for r in range(3):
        for c in range(9):
            well(cv, 7 + 18 * c, 17 + 18 * r, VELVET, VELVET[0], VELVET[5])

    # ---- divider strap and the Inventory tag (label drawn at 8,74 in dark grey)
    bevel_box(cv, 0, 73, W - 1, 82, BRASS, 4, 7, 1)
    for x in range(1, W - 1):
        if h(x, 77) > 0.85: cv.set(x, 78, BRASS[3])
    for rx in (72, 96, 120, 150, 168): rivet(cv, rx, 77)
    # "Inventory" runs to x 57 in the vanilla font: the tag reaches past it with room to spare (and for longer translations)
    bevel_box(cv, 5, 72, 63, 83, PLANK, 7, 8, 3)
    cv.rect(6, 73, 62, 82, (226, 220, 204))                                     # bleached driftwood, so the label reads
    for x in range(7, 62):
        if h(x, 72) > 0.8: cv.set(x, 82, PLANK[7])

    # ---- the deck: pale driftwood planks under the inventory, darker sockets
    planks(cv, 5, 84, 170, 163, PLANK, 6, seed=4)
    for x in range(5, 171): cv.set(x, 84, PLANK[2])
    for r in range(3):
        for c in range(9):
            well(cv, 7 + 18 * c, 84 + 18 * r, WOOD, WOOD[0], PLANK[4])
    bevel_box(cv, 5, 139, 170, 141, BRASS, 5, 7, 2)                            # the brass rail above the hotbar
    for rx in (6, 87, 168): rivet(cv, rx, 139)
    for c in range(9):
        well(cv, 7 + 18 * c, 142, WOOD, WOOD[0], PLANK[4])

    # ---- margins: kelp down the left edge, coral and barnacles low on the right (only over frame wood)
    for k, (x, top, length) in enumerate(((1, 20, 46), (3, 30, 30), (172, 24, 22))):
        for y in range(top, top + length):
            sway = round(1.2 * math.sin(y * 0.35 + k))
            xx = x + sway
            if 0 < xx < 5 or 171 <= xx < W - 1:
                cv.set(xx, y, KELP[5 if y % 4 else 7]); cv.set(xx + (1 if xx < 5 else -1), y, KELP[3])
    for y in range(146, 164):                                                   # coral climbing the right margin
        x = 172 + round(0.8 * math.sin(y * 0.6))
        cv.set(x, y, CORAL[5]); cv.set(x + 1, y, CORAL[3])
        if y % 5 == 0: cv.set(x - 1, y - 1, CORAL[7])
    for bx, by in ((1, 150), (2, 155), (1, 160)):                               # barnacles on the left foot
        cv.set(bx, by, BARN[7]); cv.set(bx + 1, by, BARN[5]); cv.set(bx, by + 1, BARN[4]); cv.set(bx + 1, by + 1, (10, 10, 10))
    return cv.im


SLOTS = [(8 + 18 * c, 18 + 18 * r) for r in range(3) for c in range(9)] + \
        [(8 + 18 * c, 85 + 18 * r) for r in range(3) for c in range(9)] + [(8 + 18 * c, 143) for c in range(9)]


def check(im):
    """Every slot's 16 x 16 item area lies inside its well, and the two labels sit on pale ground (vanilla draws them dark grey)."""
    px = im.load(); bad = []
    for x, y in SLOTS:
        a = sum(px[x + i, y + j][:3][0] + px[x + i, y + j][:3][1] + px[x + i, y + j][:3][2] for i in range(16) for j in range(16)) / 256 / 3
        if a > 120: bad.append('slot %d,%d too bright behind items (%d)' % (x, y, a))
    def rel(c):                                         # WCAG relative luminance
        lin = [v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c[:3]]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    grey = rel((64, 64, 64))
    for name, (x0, y0, x1, y1) in (('title', (8, 6, 130, 13)), ('Inventory', (8, 74, 57, 82))):
        worst = min(rel(px[x, y]) for x in range(x0, x1) for y in range(y0, y1))
        contrast = (worst + 0.05) / (grey + 0.05)
        if contrast < 4.5: bad.append('%s: darkest ground pixel gives %.1f:1 with vanilla grey text' % (name, contrast))
    return bad


def preview(im, path, items_jar=None):
    """The screen at 4x, with real vanilla item icons in some slots and the two labels written in, to judge readability."""
    from PIL import ImageDraw
    pv = im.copy().convert('RGBA')
    if items_jar:
        import zipfile, io
        z = zipfile.ZipFile(items_jar)
        names = ['diamond', 'gold_ingot', 'emerald', 'heart_of_the_sea', 'nautilus_shell', 'prismarine_shard', 'iron_ingot',
                 'cooked_cod', 'trident', 'kelp', 'potion', 'name_tag', 'golden_apple', 'compass']
        for k, (x, y) in enumerate(SLOTS[::3][:len(names)]):
            try:
                ic = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/%s.png' % names[k]))).convert('RGBA').crop((0, 0, 16, 16))
                pv.alpha_composite(ic, (x, y))
            except KeyError: pass
    big = pv.resize((W * 4, H * 4), Image.NEAREST)
    d = ImageDraw.Draw(big)
    d.text((8 * 4, 6 * 4 - 2), 'Captain\'s Chest  (preview: real title in game font)', fill=(42, 28, 10))
    d.text((8 * 4, 74 * 4 - 2), 'Inventory', fill=(64, 64, 64))
    bg = Image.new('RGBA', (W * 4 + 80, H * 4 + 80), (24, 24, 30, 255)); bg.alpha_composite(big, (40, 40))
    bg.save(path)


if __name__ == '__main__':
    im = build()
    im.save(sys.argv[1])
    problems = check(im)
    print('\n'.join(problems) if problems else 'slots dark behind items; both labels readable')
    if len(sys.argv) > 2:
        preview(im, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
