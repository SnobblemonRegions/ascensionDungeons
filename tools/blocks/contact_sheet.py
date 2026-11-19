#!/usr/bin/env python3
"""Draws contact sheets of the generated block textures, for checking by eye: one row per type, nine blocks each, enlarged.
Usage: python contact_sheet.py <design dir> <out png> [type ...]   (with no types, every type; add --tiled for 3x3 repeats of the walls)"""
import json
import os
import sys

from PIL import Image, ImageDraw

SCALE = 6


def main(base, out, types, tiled):
    sets = json.load(open(os.path.join(base, 'sets.json'), encoding='utf-8'))
    rows = [t for t in sets['types'] if not types or t['id'] in types]
    cell = 16 * SCALE
    pad = 6
    label_w = 96
    cols = 9 if not tiled else 3
    w = label_w + cols * (cell * (3 if tiled else 1) + pad) + pad
    rh = cell * (3 if tiled else 1) + pad
    im = Image.new('RGB', (w, rh * len(rows) + pad), (14, 16, 18))
    d = ImageDraw.Draw(im)
    for r, t in enumerate(rows):
        y = pad + r * rh
        d.text((6, y + 4), t['id'], fill=(220, 220, 220))
        d.text((6, y + 18), t['status'], fill=(150, 150, 150))
        roles = [b['role'] for b in t['blocks']]
        if tiled:
            roles = roles[:3]
        for c, role in enumerate(roles):
            tex = Image.open(os.path.join(base, 'textures', t['id'], role + '.png')).convert('RGB')
            if tiled:
                big = Image.new('RGB', (48, 48))
                for i in range(3):
                    for j in range(3):
                        big.paste(tex, (i * 16, j * 16))
                tex = big
            tex = tex.resize((tex.width * SCALE, tex.height * SCALE), Image.NEAREST)
            im.paste(tex, (label_w + c * (tex.width + pad), y))
    im.save(out)
    print('saved', out, im.size)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0], args[1], args[2:], '--tiled' in sys.argv)
