"""Water's hand-designed Depths rooms: "The Drowned Reservoir", a flooded pumping works.

Usage: python tools/depths/water_rooms.py [--preview]

Writes src/main/resources/data/ascensiondungeons/dungeons/water/depths_rooms.json (read by RoomTemplate) and, with --preview, prints
each room as plans at the floor and standing heights plus a cross-section, so the shapes can be judged before any block is placed.

A room is a grid[y][z][x] of the plan characters documented in RoomTemplate: ' ' keep, '#' wall, '.' air, '=' floor, '+' accent,
'P' pillar, '~' water, 'L' visible lamp, '*' invisible light, 'c' chest spot, 's' spawn spot. y = 1 is the usual floor; a corridor
is five wide and six high (y = 2..7), so every door and the room behind it must clear that.
"""
import json, math, os, sys

H = 12


class Room:
    def __init__(self, rid, kind, w, d, doors, weight=1):
        self.id, self.kind, self.w, self.d, self.doors, self.weight = rid, kind, w, d, doors, weight
        self.g = [[['#'] * w for _ in range(d)] for _ in range(H)]

    def p(self, x, y, z, ch):
        if 0 <= x < self.w and 0 <= y < H and 0 <= z < self.d:
            self.g[y][z][x] = ch

    def box(self, x0, y0, z0, x1, y1, z1, ch):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1):
                    self.p(x, y, z, ch)

    def carve(self, x0, z0, x1, z1, top, floor='='):
        self.box(x0, 1, z0, x1, 1, z1, floor)
        self.box(x0, 2, z0, x1, top, z1, '.')

    def pool(self, x0, z0, x1, z1):
        """Water at floor level, with a floor under it."""
        self.box(x0, 0, z0, x1, 0, z1, '=')
        self.box(x0, 1, z0, x1, 1, z1, '~')

    def pillar(self, x, z, top, lamp=True):
        self.box(x, 2, z, x, top, z, 'P')
        if lamp:
            self.p(x, top + 1, z, 'L')

    def door(self, side):
        cx, cz = self.w // 2, self.d // 2
        if side == 'N':
            self.box(cx - 2, 1, 0, cx + 2, 1, 1, '=')
            self.box(cx - 2, 2, 0, cx + 2, 7, 1, '.')
            self.box(cx - 3, 8, 0, cx + 3, 8, 0, '+')
        if side == 'S':
            z = self.d - 2
            self.box(cx - 2, 1, z, cx + 2, 1, z + 1, '=')
            self.box(cx - 2, 2, z, cx + 2, 7, z + 1, '.')
            self.box(cx - 3, 8, z + 1, cx + 3, 8, z + 1, '+')
        if side == 'W':
            self.box(0, 1, cz - 2, 1, 1, cz + 2, '=')
            self.box(0, 2, cz - 2, 1, 7, cz + 2, '.')
            self.box(0, 8, cz - 3, 0, 8, cz + 3, '+')
        if side == 'E':
            x = self.w - 2
            self.box(x, 1, cz - 2, x + 1, 1, cz + 2, '=')
            self.box(x, 2, cz - 2, x + 1, 7, cz + 2, '.')
            self.box(x + 1, 8, cz - 3, x + 1, 8, cz + 3, '+')

    def finish(self):
        for s in self.doors:
            self.door(s)
        return self

    def json(self):
        layers = {}
        for y in range(H):
            rows = [''.join(r) for r in self.g[y]]
            layers[str(y)] = rows
        return {"id": self.id, "kind": self.kind, "weight": self.weight, "doors": self.doors, "rotatable": True,
                "autoLight": False, "layers": layers}

    def preview(self):
        out = ['%s  (%s, %dx%d, doors %s, weight %d)' % (self.id, self.kind, self.w, self.d, self.doors, self.weight)]
        for y in (1, 2, 3, 4):
            out.append('  y=%d' % y)
            out += ['    ' + ''.join(r) for r in self.g[y]]
        out.append('  cross-section at z=%d (west to east, top = high)' % (self.d // 2))
        for y in range(H - 1, -1, -1):
            out.append('    y%02d ' % y + ''.join(self.g[y][self.d // 2]))
        return '\n'.join(out)


def sluice_hall():
    r = Room('sluice_hall', 'ENTRANCE', 19, 19, 'NESW', 1)
    r.carve(1, 1, 17, 17, 9)
    for x0, x1 in ((3, 5), (13, 15)):     # two channels, each bridged where the east and west doors meet them
        r.pool(x0, 1, x1, 17)
        r.box(x0, 0, 7, x1, 1, 11, '=')
    for x in (2, 6, 12, 16):
        r.box(x, 1, 1, x, 1, 17, '+')     # kerbs
    for z in (2, 16):
        for x in (2, 6, 12, 16):
            r.pillar(x, z, 7)
            r.p(x, 9, z, '*')
    for z in (4, 9, 14):
        r.box(1, 10, z, 17, 10, z, '+')   # ceiling ribs
    return r.finish()


def cistern():
    r = Room('cistern', 'HALL', 19, 19, 'NESW', 3)
    c = 9
    for z in range(19):
        for x in range(19):
            d = math.hypot(x - c, z - c)
            if d > 8.2:
                continue
            top = 10 if d <= 3.0 else 9 if d <= 6.5 else 8
            if d <= 2.6:
                r.p(x, 0, z, '=')
                r.p(x, 1, z, '~')
                r.box(x, 2, z, x, top, z, '.')
            elif d <= 3.4:
                r.p(x, 1, z, '=')
                r.p(x, 2, z, '+')         # a low kerb hugging the basin, one block up
                r.box(x, 3, z, x, top, z, '.')
            else:
                r.carve(x, z, x, z, top)  # a walkway about four blocks wide all the way round
    for k in range(8):                    # pillars stand back against the wall, out of the walkway
        a = math.radians(22.5 + 45 * k)
        x, z = round(c + 7.8 * math.cos(a)), round(c + 7.8 * math.sin(a))
        r.pillar(x, z, 7)
        r.p(round(c + 6.6 * math.cos(a)), 8, round(c + 6.6 * math.sin(a)), '*')
    return r.finish()


def pump_house():
    r = Room('pump_house', 'VAULT', 13, 13, 'S', 2)
    r.carve(1, 1, 11, 11, 9)
    r.box(4, 2, 4, 8, 2, 8, '+')          # the gear dais, one block up
    r.p(6, 3, 6, 'c')
    for z in (3, 6, 9):
        for x in range(1, 12, 2):
            if not (x == 6 and z == 6):
                r.p(x, 8, z, 'P')         # pipes along the ceiling, with gaps
    for x, z in ((2, 2), (10, 2), (2, 10), (10, 10)):
        r.pool(x - 1, z - 1, x, z)        # four small tanks in the corners
    for x, z in ((4, 4), (8, 4), (4, 8), (8, 8)):
        r.p(x, 8, z, 'L')
        r.p(x, 7, z, '*')
    return r.finish()


def weir():
    r = Room('weir', 'HALL', 19, 19, 'NESW', 2)
    r.carve(1, 1, 17, 17, 9)
    r.box(3, 2, 7, 15, 2, 11, '+')        # the dam: a terrace one block up, with a flat apron in front of the east and west doors
    r.box(3, 3, 7, 15, 9, 11, '.')
    for x0, x1 in ((2, 6), (12, 16)):
        r.pool(x0, 13, x1, 17)            # the basin either side of the causeway
        r.box(max(x0, 3), 3, 7, min(x1, 15), 3, 7, '+')    # a stone kerb along the dam's two edges (no still water left on top)
        r.box(max(x0, 3), 3, 11, min(x1, 15), 3, 11, '+')
    for x in (3, 15):
        r.pillar(x, 3, 7)
        r.p(x, 9, 3, '*')
    r.box(1, 10, 7, 17, 10, 7, '+')
    return r.finish()


def lock_chamber():
    r = Room('lock_chamber', 'HALL', 11, 19, 'NS', 2)
    r.carve(1, 1, 9, 17, 10)
    r.pool(4, 4, 6, 14)                   # the canal: a dry walkway down each side and a platform at each end
    for z in (3, 15):
        for x in (1, 9):
            r.pillar(x, z, 7, lamp=False)
        r.box(1, 9, z, 9, 9, z, '+')      # the gate frame
        r.p(2, 8, z, '*')
        r.p(8, 8, z, '*')
    for z in (6, 12):
        r.p(1, 8, z, 'L')
        r.p(9, 8, z, 'L')
        r.p(2, 7, z, '*')
        r.p(8, 7, z, '*')
    return r.finish()


def silt_gallery():
    r = Room('silt_gallery', 'HALL', 19, 15, 'NESW', 2)
    r.carve(1, 1, 17, 13, 8)
    gaps = {3: tuple(range(6, 12)), 11: tuple(range(3, 8))}   # two arches, one fallen in the centre and one at an end; none across the door lanes
    for z, gone in gaps.items():
        for x in (3, 15):
            r.box(x, 2, z, x, 7, z, 'P')
        for x in range(3, 16):
            if x not in gone:
                r.p(x, 8, z, '+')
    for x in list(range(4, 7)) + list(range(12, 15)):
        r.p(x, 8, 7, '+')                 # beams left hanging from the ceiling where a third arch stood
    for x, z, h in ((5, 3, 3), (13, 11, 3), (4, 11, 2), (14, 3, 2)):
        r.box(x, 2, z, x, h + 1, z, 'P')  # fallen columns, for cover, kept out of the door lanes
    for x0, z0 in ((5, 2), (12, 11), (3, 11)):
        r.pool(x0, z0, x0 + 1, z0 + 1)    # standing water in the silt
    for x0, z0, x1, z1 in ((2, 2, 4, 3), (14, 2, 16, 3), (8, 5, 10, 6), (13, 8, 16, 9)):
        r.box(x0, 1, z0, x1, 1, z1, '+')  # drifts of silt, drawn with the accent block
    for x, z in ((9, 2), (9, 12), (2, 7), (16, 7)):
        r.p(x, 8, z, 'L')
        r.p(x, 7, z, '*')
    return r.finish()


def drain_tower():
    r = Room('drain_tower', 'HALL', 17, 17, 'NESW', 2)
    c = 8
    r.carve(1, 1, 15, 15, 10)
    ring = []                             # the stair: a square ring rising a block every six cells, clockwise from the south
    for x in range(c, c - 4, -1):
        ring.append((x, c + 3))
    for z in range(c + 2, c - 4, -1):
        ring.append((c - 3, z))
    for x in range(c - 2, c + 4):
        ring.append((x, c - 3))
    for z in range(c - 2, c + 4):
        ring.append((c + 3, z))
    for x in range(c + 2, c, -1):
        ring.append((x, c + 3))
    for i, (x, z) in enumerate(ring):
        h = 1 + min(3, i // 6)
        if h > 1:
            r.box(x, 1, z, x, h - 1, z, '#')
        r.p(x, h, z, '=')
        r.box(x, h + 1, z, x, 10, z, '.')
    r.box(c - 2, 1, c - 2, c + 2, 3, c + 2, '#')
    r.box(c - 2, 4, c - 2, c + 2, 4, c + 2, '+')   # the platform at the top
    r.box(c - 2, 5, c - 2, c + 2, 10, c + 2, '.')
    r.p(c, 5, c, 'c')
    for x, z in ((2, 2), (12, 12)):
        r.pool(x, z, x + 2, z + 2)        # sumps in two corners
    for x, z in ((1, 1), (15, 1), (1, 15), (15, 15)):
        r.pillar(x, z, 7)
        r.p(x, 9, z, '*')
    r.p(c, 9, c, 'L')
    r.p(c, 8, c, '*')
    return r.finish()


def keepers_store():
    r = Room('keepers_store', 'VAULT', 11, 11, 'S', 2)
    r.carve(1, 1, 9, 9, 8)
    for z in range(3, 8):
        for x in range(3, 8):
            if max(abs(x - 5), abs(z - 5)) == 2 and not (z == 7 and 4 <= x <= 6):
                r.pool(x, z, x, z)        # a moat round the plinth, crossed by a bridge on the south side
    r.box(4, 2, 4, 6, 2, 6, '+')          # the plinth
    r.p(5, 3, 5, 'c')
    for z in range(2, 6):
        for x in (1, 9):
            r.box(x, 2, z, x, 8, z, '+')  # floor-to-ceiling shelving down both walls
    for x, z in ((2, 7), (8, 7)):
        r.p(x, 8, z, 'L')
        r.p(x, 7, z, '*')
    return r.finish()


ROOMS = [sluice_hall, cistern, pump_house, weir, lock_chamber, silt_gallery, drain_tower, keepers_store]

if __name__ == '__main__':
    rooms = [f() for f in ROOMS]
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(root, 'src', 'main', 'resources', 'data', 'ascensiondungeons', 'dungeons', 'water', 'depths_rooms.json')
    with open(path, 'w', encoding='utf8') as f:
        json.dump({"rooms": [r.json() for r in rooms]}, f, indent=1)
    print('wrote', path, len(rooms), 'rooms')
    if '--preview' in sys.argv:
        for r in rooms:
            print()
            print(r.preview())
