"""Writes a vault model (shape + one atlas) as a Blockbench project, so it can be opened, looked at and hand-edited in Blockbench.

    python vault_bb.py water <out.bbmodel> [slot]

The elements are grouped by the first part of their name (lid, foot, column, clasp, kelp...). Coordinates are the vault's own, unscaled; the
game models are the same shape shrunk by chest_vault.SCALE, so edit here and re-export, do not edit the game json by hand.
"""
import base64, io, json, sys, uuid
import chest_vault as cv

NS = uuid.UUID('5a1c0b7e-9d4e-4f5a-8a7b-0c1d2e3f4a5b')
u = lambda s: str(uuid.uuid5(NS, s))


def bbmodel(model, atlas, name):
    els, groups = [], {}
    for i, e in enumerate(model['elements']):
        faces = {f: {'uv': [round(v * 64, 3) for v in fd['uv']], 'texture': 0} for f, fd in e['faces'].items()}
        d = {'name': e['name'], 'box_uv': False, 'rescale': False, 'locked': False, 'light_emission': 0, 'render_order': 'default',
             'allow_mirror_modeling': True, 'from': e['from'], 'to': e['to'], 'autouv': 0, 'color': i % 12, 'origin': [8, 0, 8], 'faces': faces,
             'type': 'cube', 'uuid': u('el%d' % i)}
        r = e.get('rotation')
        if r:
            d['origin'] = r['origin']; d['rotation'] = [r['angle'] if r['axis'] == a else 0 for a in 'xyz']
        els.append(d); groups.setdefault(e['name'].split('.')[0], []).append(d['uuid'])
    outliner = [{'name': g, 'origin': [8, 0, 8], 'color': 0, 'uuid': u('g' + g), 'export': True, 'isOpen': False, 'locked': False, 'visibility': True,
                 'autouv': 0, 'children': kids} for g, kids in groups.items()]
    buf = io.BytesIO(); atlas.save(buf, 'PNG')
    tex = {'path': '', 'name': name + '.png', 'folder': '', 'namespace': '', 'id': '0', 'particle': True, 'render_mode': 'default', 'render_sides': 'auto',
           'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False, 'visible': True, 'internal': True, 'saved': True,
           'uuid': u('tex'), 'source': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}
    return {'meta': {'format_version': '4.10', 'model_format': 'java_block', 'box_uv': False}, 'name': name, 'model_identifier': '', 'visible_box': [1, 1, 0],
            'variable_placeholders': '', 'variable_placeholder_buttons': [], 'timeline_setups': [], 'unhandled_root_fields': {},
            'resolution': {'width': 1024, 'height': 1024}, 'elements': els, 'outliner': outliner, 'textures': [tex], 'animations': []}


if __name__ == '__main__':
    kind, out = sys.argv[1], sys.argv[2]
    slot = sys.argv[3] if len(sys.argv) > 3 else 'common'
    import types_water
    json.dump(bbmodel(cv.shape(types_water.parts(slot), scale=1.0), cv.designs()[slot][0], 'vault_' + kind), open(out, 'w'), separators=(',', ':'))
    print('wrote', out)
