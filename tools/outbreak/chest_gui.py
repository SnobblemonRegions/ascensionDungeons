"""Themed chest screens, one per dungeon type, drawn through the screen's title with a resource-pack font.

A vanilla client draws a container screen's title at (8, 6) of the panel, after the panel and below the items (items render at a
higher depth). The title is a chest's custom name, which a server can set. So the name is: a backspace of 8 (to the panel's left
edge), one glyph that is the whole 176 x 168 screen (its top lands on the panel's top: a bitmap glyph's top sits ascent - 7 above
the text's top, and the title's top is 6 below the panel's, so ascent = 13), a backspace of 169 (back from x 177 to x 8), then the
chest's real name in the type's ink colour. The glyph is drawn white so the art is not tinted.

Characters (private use area): U+E000 + index = a type's screen; U+E100 = -8; U+E101 = -169. The order of SCREENS is fixed: Java
(ChestLook.SCREEN_TYPES) uses the same index, so only ever append.
"""
import json, os

FONT = 'ascensiondungeons:chest_gui'
SCREENS = ['water']                    # append only
INK = {'water': '#2A1C0A'}


def glyph(type_):
    return chr(0xE000 + SCREENS.index(type_))


def write(pack):
    import gui_water
    builders = {'water': gui_water.build}
    tex_dir = os.path.join(pack, 'assets/ascensiondungeons/textures/gui/chest')
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(os.path.join(pack, 'assets/ascensiondungeons/font'), exist_ok=True)
    providers = [{'type': 'space', 'advances': {'': -8, '': -169}}]
    for t in SCREENS:
        im = builders[t]()
        problems = gui_water.check(im) if t == 'water' else []
        if problems: raise ValueError('%s screen: %s' % (t, '; '.join(problems)))
        im.save(os.path.join(tex_dir, t + '.png'))
        providers.append({'type': 'bitmap', 'file': 'ascensiondungeons:gui/chest/%s.png' % t, 'ascent': 13, 'height': 168, 'chars': [glyph(t)]})
    with open(os.path.join(pack, 'assets/ascensiondungeons/font/chest_gui.json'), 'w', encoding='utf-8') as f:
        json.dump({'providers': providers}, f, indent=1, ensure_ascii=True)
    return SCREENS
