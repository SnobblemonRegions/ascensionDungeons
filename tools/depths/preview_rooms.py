"""Draws a Depths room set (depths_rooms.json) as one sheet: for each room a top-down surface map (colour = what you would walk on
or run into, shade = height) and a cross-section through its middle. For judging shapes before they are built in the game.

Usage: python tools/depths/preview_rooms.py <depths_rooms.json> <out.png>
"""
import json, sys
from PIL import Image, ImageDraw, ImageFont

S = 14                      # pixels per block
ROLE = {                    # plan character -> colour
    '#': (58, 62, 74), '.': (226, 236, 244), '=': (150, 156, 150), '+': (214, 176, 84), 'P': (126, 104, 86),
    '~': (52, 132, 204), 'L': (255, 232, 120), '*': (250, 250, 210), 'c': (214, 70, 60), 's': (120, 200, 120), ' ': (255, 0, 255),
}


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def surface(room, x, z):
    """What a walker sees from above at (x, z): the top solid below the ceiling, or water, with its height."""
    layers = room['layers']
    for y in range(10, -1, -1):
        ch = layers[str(y)][z][x]
        if ch == '~':
            return ch, y
        if ch in '=+PL':
            above = layers[str(y + 1)][z][x] if y + 1 < 12 else '#'
            if ch == 'L':
                return ch, y
            if above in '.*cs~L' or y == 0:
                return ch, y
    return '#', 0


def draw_room(room, font):
    w = len(room['layers']['1'][0])
    d = len(room['layers']['1'])
    pad = 8
    plan_w, plan_h = w * S, d * S
    sec_h = 12 * S
    img = Image.new('RGB', (plan_w + pad * 3 + w * S, max(plan_h, sec_h) + 40), (22, 26, 34))
    dr = ImageDraw.Draw(img)
    dr.text((pad, 6), '%s  %s  %dx%d  doors %s' % (room['id'], room['kind'], w, d, room['doors']), fill=(230, 236, 244), font=font)
    ox, oy = pad, 28
    for z in range(d):
        for x in range(w):
            ch, y = surface(room, x, z)
            col = ROLE.get(ch, (255, 0, 255))
            if ch == '#':
                col = (40, 44, 54)
            f = 0.62 + 0.09 * y
            dr.rectangle([ox + x * S, oy + z * S, ox + x * S + S - 1, oy + z * S + S - 1], fill=shade(col, f))
    for y in range(12):                                   # chest and spawn markers on the plan
        for z in range(d):
            for x in range(w):
                ch = room['layers'][str(y)][z][x]
                if ch == 'c':
                    dr.ellipse([ox + x * S + 2, oy + z * S + 2, ox + x * S + S - 3, oy + z * S + S - 3], fill=ROLE['c'])
    sx = ox + plan_w + pad
    zc = d // 2
    for y in range(12):
        for x in range(w):
            ch = room['layers'][str(y)][zc][x]
            col = ROLE.get(ch, (255, 0, 255))
            dr.rectangle([sx + x * S, oy + (11 - y) * S, sx + x * S + S - 1, oy + (11 - y) * S + S - 1], fill=col if ch != '#' else (40, 44, 54))
    dr.text((sx, oy + 12 * S + 2), 'section through the middle, floor y=1', fill=(150, 160, 175), font=font)
    return img


def main():
    rooms = json.load(open(sys.argv[1], encoding='utf8'))['rooms']
    try:
        font = ImageFont.truetype('arial.ttf', 14)
    except OSError:
        font = ImageFont.load_default()
    sheets = [draw_room(r, font) for r in rooms]
    cols = 2
    cw = max(s.width for s in sheets)
    rows = [sheets[i:i + cols] for i in range(0, len(sheets), cols)]
    rh = [max(s.height for s in row) for row in rows]
    out = Image.new('RGB', (cw * cols, sum(rh)), (22, 26, 34))
    y = 0
    for row, h in zip(rows, rh):
        for i, s in enumerate(row):
            out.paste(s, (i * cw, y))
        y += h
    out.save(sys.argv[2])
    print('wrote', sys.argv[2], out.size)


main()
