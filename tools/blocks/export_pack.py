"""Exports the pilot dungeon block sets from the design board into the mod, so the game can show them.

Reads outputs/block-designs/sets.json and textures/<type>/<role>.png (written by make_block_sets.py), and writes, under
src/main/resources/:
  assets/ascensiondungeons/textures/block/dungeon/<type>_<role>.png   the 16x16 texture, copied byte for byte
  assets/ascensiondungeons/models/block/dungeon/<type>_<role>.json    a plain cube using that texture
  data/ascensiondungeons/dungeon_blocks.json                          which block ids to register: {"water": ["wall_outer", ...]}

Polymer builds the resource pack from the assets inside the mod jar, so these files are all the pack needs.
Usage: python tools/blocks/export_pack.py [water dragon ghost]
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARD = os.path.join(ROOT, 'outputs', 'block-designs')
RES = os.path.join(ROOT, 'src', 'main', 'resources')
PILOTS = ['water', 'dragon', 'ghost']


def main(types):
    sets = json.load(open(os.path.join(BOARD, 'sets.json'), encoding='utf-8'))
    by_id = {t['id']: t for t in sets['types']}
    tex_dir = os.path.join(RES, 'assets', 'ascensiondungeons', 'textures', 'block', 'dungeon')
    mdl_dir = os.path.join(RES, 'assets', 'ascensiondungeons', 'models', 'block', 'dungeon')
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(mdl_dir, exist_ok=True)
    listing = {}
    for t in types:
        roles = [b['role'] for b in by_id[t]['blocks']]
        listing[t] = roles
        for role in roles:
            bid = f'{t}_{role}'
            shutil.copyfile(os.path.join(BOARD, 'textures', t, role + '.png'), os.path.join(tex_dir, bid + '.png'))
            model = {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'ascensiondungeons:block/dungeon/{bid}'}}
            with open(os.path.join(mdl_dir, bid + '.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(model, f, indent=2)
                f.write('\n')
    out = os.path.join(RES, 'data', 'ascensiondungeons', 'dungeon_blocks.json')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(listing, f, indent=2)
        f.write('\n')
    n = sum(len(v) for v in listing.values())
    print(f'exported {n} blocks for {", ".join(types)}')


if __name__ == '__main__':
    main(sys.argv[1:] or PILOTS)
