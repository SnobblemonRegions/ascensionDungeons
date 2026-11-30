"""The Crucible of the First Flame: the Fire dungeon (id `fire`).

Rooms: Ashfall Approach -> Magma Gallery -> Forge Bridge -> Crucible Court -> Ember Vault; arena Caldera of the First Flame.
Hazard : the Forge Bridge breathes heat: fire bursts drop where you stand after a telegraph, until the Quench Valve at the far end of the
         bridge is pulled. The Cooling Spring in the approach grants fire resistance.
Puzzle : Bellows Sequence - four bellows stones must be struck in the order of the coloured flames on the forge wall to open the way out
         of the bridge; the Bellows Trial yields an Ember Core, offered at the Crucible Court to open the Ember Vault; its Caldera Key
         opens the arena.
Extra  : the Quench Valve also opens the Hidden Slag Niche.
Boss   : the First Flame (blaze) behind three shroomlight wards; fire bursts rain on the caldera while it is awake.

The room skeleton (positions, sizes, doors) follows the Ghost dungeon's, which the kit's checks already know works; every room is
rebuilt in fire materials. Lava appears only as walled inlays and a recessed channel under the bridge, never on the walking route.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dungeonkit'))
import kit, shapes as S, common as C
from kit import b, lever

W, H, L = 330, 46, 140
FLOOR = 7
PBB, BSB, BS = b('polished_blackstone_bricks'), b('blackstone'), b('blackstone')
NB, RNB, BAS = b('nether_bricks'), b('red_nether_bricks'), b('smooth_basalt')
CPB, MAG, PB = b('cracked_polished_blackstone_bricks'), b('magma_block'), b('polished_blackstone')
SHROOM, LANT = b('shroomlight'), b('lantern', hanging=False, waterlogged=False)
HLANT, CHAIN = b('lantern', hanging=True, waterlogged=False), b('chain', axis='y', waterlogged=False)
LAVA, BASY = b('lava', level=0), b('basalt', axis='y')
FIRE_COLS = ['red', 'orange', 'yellow', 'white']
COURT, ARENA = (228, 32), (284, 32)


def build():
    d = kit.Dungeon('fire', 'The Crucible of the First Flame', W, H, L, biome='minecraft:nether_wastes')
    d.loot_table = 'ascensiondungeons:chests/crimson_cathedral'
    d.shell = ('polished_blackstone_bricks', 'blackstone', 'nether_bricks', 'red_nether_bricks', 'smooth_basalt', 'cracked_polished_blackstone_bricks')
    d.fill(0, 0, 0, W - 1, H - 1, L - 1, PBB)
    C.key(d, 'ember_core', 'minecraft:magma_cream', 'Ember Core', 'A coal that will not go out. The Crucible Court offering wants it.')
    C.key(d, 'caldera_key', 'minecraft:blaze_rod', 'Caldera Key', 'Opens the sealed door of the Caldera of the First Flame.')
    approach(d); gallery(d); bridge(d); court(d); vault(d); caldera(d)
    d.order_rules = [('start', 'R3', False), ('start', 'R4', False), ('gallery_gate', 'R3', True), ('gallery_gate', 'R4', False), ('bellows', 'R4', True),
                     ('bellows', 'R5', False), ('offering', 'R5', True), ('offering', 'R6', False), ('arena_door', 'R6', True)]
    S.weather_pass(d, PBB, [(CPB, 0.18), (BS, 0.15), (NB, 0.08), (BAS, 0.07)])
    return d


def brazier(d, x, z, y=8):
    """A blackstone brazier: a plinth, a ring of slabs and a lit campfire."""
    d.fill(x, y, z, x, y + 1, z, PB)
    d.set(x, y + 2, z, b('campfire', facing='north', lit=True, signal_fire=False, waterlogged=False))


def inlay(d, x0, z0, x1, z1):
    """A lava inlay sunk one block into the floor, walled by floor on every side: lava cannot spread from it."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            d.set(x, FLOOR - 1, z, BS)
            d.set(x, FLOOR, z, LAVA)


# ================================================================ R1 Ashfall Approach (cave around 24,30)
def approach(d):
    d.ellipsoid(24, 14, 30, 21, 12, 20, kit.AIR)
    d.fill(2, 0, 8, 46, FLOOR, 52, PBB)
    for x in range(3, 46):
        for z in range(9, 52):
            if d.get(x, 8, z) == kit.AIR:
                d.set(x, FLOOR, z, d.rng.choice([BS, BAS, b('gilded_blackstone'), BS, CPB]))
    d.entry = (7, 8, 30)
    # Great Brazier (focal): a stepped basalt pyre burning in the middle of the cave
    tx, tz = 26, 30
    d.disc(tx, tz, 4, 8, 8, PB); d.disc(tx, tz, 3, 9, 9, BAS); d.disc(tx, tz, 2, 10, 10, PB)
    d.set(tx, 11, tz, b('campfire', facing='north', lit=True, signal_fire=True, waterlogged=False))
    for (x, z) in S.pts_ring(tx, tz, 4, 6): d.fill(x, 9, z, x, 12, z, BASY); d.set(x, 13, z, LANT)
    d.landmark('great_brazier', 'Great Brazier', 'focal', (tx - 4, 8, tz - 4), (tx + 4, 13, tz + 4))
    for (x, z) in [(14, 20), (12, 40), (38, 20), (36, 44)]: brazier(d, x, z)
    # Ash Hollow (discovery): a nook of ash and embers with a chest
    nx, nz = 14, 12
    S.nook(d, nx, 8, nz, 'n', depth=4, w=5, h=4)
    d.fill(nx - 2, 8, nz - 3, nx + 2, 8, nz - 3, b('gilded_blackstone')); d.fill(nx - 1, 7, nz - 3, nx + 1, 7, nz - 1, RNB)
    for (x, z) in ((nx - 1, nz - 2), (nx + 1, nz - 2)): d.set(x, 8, z, b('orange_candle', candles=3, lit=True, waterlogged=False))
    d.add_chest((nx, 8, nz - 3), 'south', 'loot')
    d.landmark('ash_hollow', 'Ash Hollow', 'discovery', (nx - 2, 7, nz - 4), (nx + 2, 11, nz))
    # Cooling Spring (interactive): a cold basin that lets you bear the heat
    sx, sz = 38, 40
    S.hut(d, sx - 3, sz - 3, sx + 3, sz + 3, 8, 4, PBB, BAS, door='w', floor=PB)
    d.set(sx, 8, sz, b('cauldron')) if False else d.set(sx, 8, sz, b('water_cauldron', level=3))
    d.set(sx + 2, 8, sz - 2, b('light_blue_candle', candles=4, lit=True, waterlogged=False)); d.set(sx - 2, 8, sz + 2, b('light_blue_candle', candles=2, lit=True, waterlogged=False))
    d.set(sx, 11, sz, HLANT)
    d.landmark('cooling_spring', 'Cooling Spring', 'interactive', (sx - 4, 7, sz - 4), (sx + 4, 12, sz + 4))
    C.zone(d, 'spring_cool', C.bx((sx - 3, 8, sz - 3), (sx + 3, 11, sz + 3)), 'minecraft:fire_resistance', 0, 1200, 100)
    C.zone(d, 'spring_rest', C.bx((sx - 3, 8, sz - 3), (sx + 3, 11, sz + 3)), 'minecraft:regeneration', 0, 80, 40)
    d.air(44, 8, 29, 62, 11, 31)
    d.room('R1', 'Ashfall Approach', (2, 8, 8), (46, 26, 52))


# ================================================================ R2 Magma Gallery (x60..120, z18..44)
def gallery(d):
    d.air(60, 8, 18, 120, 18, 44)
    S.floor_pattern(d, 60, 18, 120, 44, FLOOR, [PB, PBB], 2)
    for x in range(64, 120, 6):
        d.fill(x, 8, 18, x, 17, 18, NB); d.fill(x, 8, 44, x, 17, 44, NB)
    for x in range(66, 118, 12): d.set(x, 17, 31, HLANT) if d.get(x, 18, 31) != kit.AIR else d.set(x, 17, 31, PB)
    # magma veins along the walls: inlaid lava behind a basalt kerb
    for x in range(66, 116, 8):
        inlay(d, x, 20, x + 2, 20); inlay(d, x, 42, x + 2, 42)
    # Fallen Forge (focal): a collapsed smithy in the middle of the gallery
    mx, mz = 86, 31
    d.fill(mx - 6, 8, mz - 5, mx + 6, 13, mz + 5, NB)
    d.air(mx - 5, 8, mz - 4, mx + 5, 13, mz + 4)
    d.air(mx - 1, 8, mz - 5, mx + 1, 11, mz - 5); d.air(mx - 1, 8, mz + 5, mx + 1, 11, mz + 5)
    d.air(mx + 2, 12, mz - 5, mx + 6, 13, mz - 2); d.air(mx - 6, 11, mz + 1, mx - 3, 13, mz + 5)
    for (x, z) in ((mx - 3, mz - 2), (mx + 3, mz - 2), (mx - 3, mz + 2), (mx + 3, mz + 2)): d.fill(x, 8, z, x, 11, z, BASY)
    d.set(mx, 8, mz, b('anvil', facing='north')); d.set(mx - 1, 8, mz, b('blast_furnace', facing='south', lit=False)); d.set(mx + 1, 8, mz, b('smoker', facing='south', lit=True))
    S.rubble(d, mx - 9, mz - 8, mx + 9, mz + 8, 8, [NB, BS, CPB, BAS], 28)
    d.landmark('fallen_forge', 'Fallen Forge', 'focal', (mx - 7, 8, mz - 6), (mx + 7, 14, mz + 6))
    # Smith's Mark (discovery): a stamped wall panel and a chest under it
    ex = 104
    S.nook(d, ex, 8, 18, 'n', depth=4, w=5, h=4)
    d.fill(ex - 2, 8, 15, ex + 2, 10, 15, b('chiseled_polished_blackstone'))
    d.add_chest((ex, 8, 16), 'south', 'loot'); d.set(ex - 2, 8, 17, b('orange_candle', candles=3, lit=True, waterlogged=False)); d.set(ex + 2, 8, 17, b('orange_candle', candles=2, lit=True, waterlogged=False))
    d.landmark('smiths_mark', "Smith's Mark", 'discovery', (ex - 2, 8, 14), (ex + 2, 11, 18))
    # Bellows Trial (interactive): a plate on an anvil dais at the west end
    px, pz = 70, 31
    d.disc(px, pz, 4, FLOOR, FLOOR, NB); d.disc(px, pz, 1, FLOOR, FLOOR, PB)
    d.set(px, 8, pz, b('polished_blackstone_pressure_plate', powered=False))
    for (x, z) in S.pts_ring(px, pz, 4, 6): d.fill(x, 8, z, x, 10, z, BASY); d.set(x, 11, z, LANT)
    d.landmark('bellows_trial', 'Bellows Trial', 'interactive', (px - 5, 7, pz - 5), (px + 5, 11, pz + 5))
    C.trial(d, 'bellows_trial', (px, 8, pz), 'R2',
            [{'say': 'The bellows heave. Something climbs out of the slag.', 'spawns': [C.mob('minecraft:magma_cube', 3, 'Slag Crawler'), C.mob('minecraft:skeleton', 2, 'Forge Warden')]},
             {'say': 'The forge roars hotter.', 'spawns': [C.mob('minecraft:magma_cube', 4, 'Slag Crawler'), C.mob('minecraft:blaze', 1, 'Ember Wisp')]}],
            [C.say('The bellows sigh and fall still. An Ember Core glows on the plate.', 'gold'), C.give_key('ember_core', (px, 8, pz))])
    d.fill(117, 8, 39, 117, 11, 39, NB)
    d.set(117, 9, 38, lever('wall', 'north'))
    d.air(120, 8, 29, 130, 11, 33)
    d.seal('gallery_gate', 'minecraft:nether_bricks', (122, 8, 29), (123, 11, 33))
    C.lever_seq(d, 'gallery_gate', [(117, 9, 38)], [C.clear(C.bx((122, 8, 29), (123, 11, 33))), C.sound((122, 9, 31), 'minecraft:block.iron_door.open', 2, 0.5),
                                                    C.say('A furnace door grinds open. Heat pours out of a long hall beyond.', 'gray')])
    C.encounter(d, 'R2', 'The magma hisses. The gallery is awake.',
                [C.mob('minecraft:magma_cube', 3, 'Slag Crawler'), C.mob('minecraft:skeleton', 3, 'Forge Warden')])
    d.room('R2', 'Magma Gallery', (60, 8, 18), (120, 18, 44))


# ================================================================ R3 Forge Bridge (x124..202, z24..40)
def bridge(d):
    d.air(124, 8, 24, 202, 16, 40)
    d.air(120, 8, 29, 130, 11, 33)
    d.fill(124, 7, 24, 202, 7, 40, PB)
    # the lava channel: sunk under both edges of the hall, a solid walkway between them
    for x in range(126, 200):
        for z in list(range(25, 28)) + list(range(37, 40)):
            d.set(x, FLOOR - 2, z, BS); d.set(x, FLOOR - 1, z, LAVA); d.set(x, FLOOR, z, kit.AIR)
    rail = b('polished_blackstone_wall', up=False, north='none', south='none', east='low', west='low', waterlogged=False)
    d.fill(126, 8, 28, 199, 8, 28, rail); d.fill(126, 8, 36, 199, 8, 36, rail)            # unbroken railings: no gap to fall through
    # two stone crossings over the channel: north to the Quench Valve alcove, south to the Hidden Slag Niche (the railing opens there)
    for (x0, x1, z0, z1, rz) in ((189, 191, 25, 27, 28), (152, 154, 37, 39, 36)):
        d.fill(x0, FLOOR, z0, x1, FLOOR, z1, NB); d.fill(x0, 8, rz, x1, 8, rz, kit.AIR)
    for x in range(124, 203, 2): d.set(x, 7, 32, NB if x % 4 else PBB)
    for x in range(130, 200, 8):
        d.fill(x, 8, 24, x + 1, 15, 24, NB); d.fill(x, 8, 40, x + 1, 15, 40, NB)       # pilasters
    # Forge Colossi (focal): smith statues in pairs along the walkway, ending at a great hammer-bearer
    for x in range(134, 196, 12):
        S.statue(d, x, 30, 8, NB, BAS, eye=None, face='s'); S.statue(d, x, 34, 8, NB, BAS, eye=None, face='n')
    S.statue(d, 198, 32, 8, BS, NB, eye=SHROOM, face='w')
    d.landmark('forge_colossi', 'Forge Colossi', 'focal', (132, 8, 25), (200, 20, 39))
    # the flame wall at the west end: the colours of the flames give the bellows order
    order = [2, 0, 3, 1]                                              # yellow, red, white, orange
    for k, c in enumerate(order): d.set(150 + k * 2, 11, 40, b(FIRE_COLS[c] + '_concrete'))
    # Bellows Sequence (interactive): four bellows stones near the east end; strike them in the order of the flame wall
    btn = []
    for k, c in enumerate([0, 1, 2, 3]):
        x = 176 + k * 3
        d.fill(x, 8, 33, x, 9, 33, PB); d.set(x, 8, 34, b('polished_blackstone_button', face='floor', facing='north', powered=False))
        d.set(x, 10, 33, b(FIRE_COLS[c] + '_concrete'))
        btn.append((x, 8, 34))
    d.landmark('bellows_sequence', 'Bellows Sequence', 'interactive', (172, 8, 32), (186, 11, 36))
    d.air(202, 8, 29, 212, 11, 33)
    d.seal('bellows_door', 'minecraft:nether_bricks', (203, 8, 29), (204, 11, 33))
    C.sequence(d, 'bellows', btn, order, [C.clear(C.bx((203, 8, 29), (204, 11, 33))), C.sound((203, 9, 31), 'minecraft:block.iron_door.open', 2, 0.5),
                                         C.say('The bellows breathe in time. The door to the Crucible Court opens.', 'gray')],
               'The bellows wheeze.', 'The forge coughs smoke. Read the flame colours on the north wall again.')
    # Quench Valve (interactive): in the far north-east alcove; quenches the heat and opens the Hidden Slag Niche
    kx, kz = 190, 24
    S.nook(d, kx, 8, kz, 'n', depth=3, w=3, h=4)
    d.fill(kx - 1, 8, kz - 3, kx + 1, 10, kz - 3, NB)
    d.set(kx, 9, kz - 2, lever('wall', 'south'))
    d.set(kx - 1, 8, kz - 2, b('water_cauldron', level=3)); d.set(kx + 1, 8, kz - 2, b('water_cauldron', level=3))
    d.landmark('quench_valve', 'Quench Valve', 'interactive', (kx - 1, 8, kz - 3), (kx + 1, 11, kz))
    # Hidden Slag Niche (discovery): a small vault behind the south wall
    d.air(150, 8, 41, 156, 11, 46)
    d.add_chest((153, 8, 46), 'north', 'loot'); d.set(151, 8, 44, b('orange_candle', candles=3, lit=True, waterlogged=False)); d.set(155, 8, 44, b('orange_candle', candles=3, lit=True, waterlogged=False))
    d.fill(150, 7, 41, 156, 7, 46, PB); d.fill(152, 8, 45, 154, 8, 45, BS)
    d.seal('niche_wall', 'minecraft:nether_bricks', (152, 8, 41), (154, 11, 41))
    d.landmark('hidden_slag_niche', 'Hidden Slag Niche', 'discovery', (150, 7, 41), (156, 11, 46))
    C.lever_seq(d, 'quench', [(kx, 9, kz - 2)], [C.clear(C.bx((152, 8, 41), (154, 11, 41))), C.sound((153, 9, 41), 'minecraft:block.fire.extinguish', 2, 0.6),
                                                 C.say('Steam roars from the vents. The heat dies and a wall opens in the south side of the bridge.', 'gray')])
    C.pulse(d, 'forge_breath', box=C.bx((124, 8, 24), (202, 16, 40)), period=80, warn=34, count=1, radius=1.7, damage=3.0, kind='fire',
            warnParticle='minecraft:smoke', particle='minecraft:flame', effect='minecraft:slowness', duration=20, amp=0,
            sound='minecraft:block.fire.ambient', vol=0.8, pitch=0.8, until='quench', scatter=True, **{'target': 'players'})
    d.room('R3', 'Forge Bridge', (124, 8, 24), (203, 16, 40))


# ================================================================ R4 Crucible Court (centre 228,32 r22)
def court(d):
    cx, cz = COURT
    d.air(202, 8, 29, 212, 11, 33)
    d.disc(cx, cz, 22, 8, 26, kit.AIR)
    d.disc(cx, cz, 22, FLOOR, FLOOR, PB); d.disc(cx, cz, 16, FLOOR, FLOOR, NB, rim=12)
    for (x, z) in S.pts_ring(cx, cz, 21, 16, 0.2): d.fill(x, 8, z, x, 20, z, BASY); d.set(x, 21, z, LANT)
    for (x, z) in S.pts_ring(cx, cz, 18, 10, 0.1): d.set(x, 8, z, b('campfire', facing='north', lit=True, signal_fire=False, waterlogged=False))
    # The Crucible (focal): a great iron pot slung over a fire pit in the middle of the court
    d.fill(cx - 5, 8, cz - 1, cx - 5, 18, cz + 1, BASY); d.fill(cx + 5, 8, cz - 1, cx + 5, 18, cz + 1, BASY)
    d.fill(cx - 5, 19, cz - 1, cx + 5, 19, cz + 1, PB)
    d.fill(cx, 15, cz, cx, 18, cz, CHAIN)
    d.disc(cx, cz, 2, 12, 14, b('iron_block')); d.disc(cx, cz, 1, 14, 14, SHROOM)
    d.disc(cx, cz, 2, FLOOR, FLOOR, SHROOM)          # the fire pit glows under the pot (not magma: it would burn whoever stands there)
    d.landmark('the_crucible', 'The Crucible', 'focal', (cx - 6, 8, cz - 2), (cx + 6, 19, cz + 2))
    # Smith-King's Seat (focal): a black throne on a dais at the north wall
    tx, tz = cx, cz - 17
    d.fill(tx - 4, 8, tz - 2, tx + 4, 8, tz + 2, BS); d.fill(tx - 3, 9, tz - 1, tx + 3, 9, tz + 2, PB)
    d.fill(tx - 1, 10, tz, tx + 1, 10, tz + 1, NB); d.fill(tx - 1, 11, tz - 1, tx + 1, 17, tz - 1, BS)
    d.fill(tx - 2, 10, tz - 1, tx - 2, 13, tz, BS); d.fill(tx + 2, 10, tz - 1, tx + 2, 13, tz, BS)
    d.set(tx, 18, tz - 1, SHROOM)
    d.landmark('smith_kings_seat', "Smith-King's Seat", 'focal', (tx - 4, 8, tz - 2), (tx + 4, 18, tz + 2))
    # Banked Coals (discovery): a coal bunker in an alcove with a chest
    fx, fz = cx - 17, cz + 8
    d.fill(fx - 2, 8, fz - 1, fx + 2, 8, fz + 1, b('coal_block'))
    d.fill(fx - 2, 9, fz - 1, fx - 2, 11, fz + 1, NB); d.fill(fx + 2, 9, fz - 1, fx + 2, 11, fz + 1, NB)
    d.add_chest((fx, 9, fz), 'east', 'loot'); d.set(fx - 1, 9, fz, b('orange_candle', candles=3, lit=True, waterlogged=False)); d.set(fx + 1, 9, fz, b('orange_candle', candles=2, lit=True, waterlogged=False))
    d.landmark('banked_coals', 'Banked Coals', 'discovery', (fx - 2, 8, fz - 1), (fx + 2, 11, fz + 1))
    # Ember Offering (interactive): an altar in the south and the Ember Vault gate behind it
    ox, oz = cx, cz + 17
    d.fill(ox, 8, oz, ox, 9, oz, NB); d.set(ox, 10, oz, BS)
    for x in (ox - 2, ox + 2): d.fill(x, 8, oz, x, 11, oz, BASY); d.set(x, 12, oz, LANT)
    d.landmark('ember_offering', 'Ember Offering', 'interactive', (ox - 2, 8, oz - 1), (ox + 2, 12, oz + 1))
    d.air(cx - 1, 8, 54, cx + 1, 11, 66)
    d.seal('vault_door', 'minecraft:nether_bricks', (cx - 1, 8, 56), (cx + 1, 11, 57))
    C.lock(d, 'offering', C.bx((ox, 10, oz)), 'ember_core', [C.clear(C.bx((cx - 1, 8, 56), (cx + 1, 11, 57))), C.sound((cx, 9, 56), 'minecraft:block.iron_door.open', 2, 0.5),
                                                             C.say('The Ember Core blazes on the altar and a vault door grinds open in the south.', 'gray')],
           'A cold altar bowl. It wants a coal that will not go out.', 'sets the Ember Core on the altar and a vault door grinds open.')
    d.air(cx + 20, 8, 31, cx + 38, 11, 33)
    d.seal('arena_door', 'minecraft:nether_bricks', (cx + 23, 8, 31), (cx + 24, 11, 33))
    C.lock(d, 'arena_door', C.bx((cx + 23, 8, 31), (cx + 24, 11, 33)), 'caldera_key', [C.clear(C.bx((cx + 23, 8, 31), (cx + 24, 11, 33))),
                                                                                      C.sound((cx + 23, 9, 32), 'minecraft:entity.blaze.ambient', 2, 0.5), C.say('The caldera door glows white and opens.', 'gold')],
           'A sealed door, warm to the touch, with a keyhole shaped like a rod.', 'turns the Caldera Key and the sealed door swings wide.')
    C.encounter(d, 'R4', 'The crucible bubbles. Shapes stir in the heat.',
                [C.mob('minecraft:magma_cube', 3, 'Slag Crawler'), C.mob('minecraft:skeleton', 3, 'Forge Warden'), C.mob('minecraft:blaze', 1, 'Ember Wisp')])
    d.room('R4', 'Crucible Court', (206, 8, 8), (250, 26, 54))


# ================================================================ R5 Ember Vault (x210..248, z67..100)
def vault(d):
    cx = COURT[0]
    d.air(210, 8, 67, 246, 18, 100)
    d.air(cx - 1, 8, 58, cx + 1, 11, 66)
    S.floor_pattern(d, 210, 67, 246, 100, FLOOR, [PB, NB], 2)
    for x in range(214, 244, 6):
        for z in (72, 92):
            d.fill(x, 8, z, x + 1, 12, z + 1, BASY); d.set(x, 13, z, LANT)
    for x in range(216, 242, 8): d.fill(x, 8, 82, x + 2, 8, 83, b('gold_block')); d.set(x + 1, 9, 82, b('orange_candle', candles=3, lit=True, waterlogged=False))
    # Ember Reliquary (discovery) is the key chest's plinth
    d.add_chest((cx, 8, 97), 'north', 'key', key='caldera_key')
    d.fill(cx - 2, 8, 98, cx + 2, 10, 99, BS); d.set(cx - 2, 8, 97, b('orange_candle', candles=3, lit=True, waterlogged=False)); d.set(cx + 2, 8, 97, b('orange_candle', candles=3, lit=True, waterlogged=False))
    d.landmark('ember_reliquary', 'Ember Reliquary', 'discovery', (cx - 2, 8, 96), (cx + 2, 10, 99))
    d.room('R5', 'Ember Vault', (210, 8, 58), (246, 18, 100))


# ================================================================ R6 Caldera of the First Flame (centre 284,32 r22)
def caldera(d):
    cx, cz = ARENA
    d.air(248, 8, 31, 264, 11, 33)
    d.disc(cx, cz, 22, 8, 30, kit.AIR)
    d.disc(cx, cz, 22, FLOOR, FLOOR, PB); d.disc(cx, cz, 18, FLOOR, FLOOR, BAS, rim=15); d.disc(cx, cz, 9, FLOOR, FLOOR, RNB, rim=6)
    d.fill(cx - 1, 8, cz - 1, cx + 1, 8, cz + 1, BS)
    targets = []
    for k, (x, z) in enumerate(S.pts_ring(cx, cz, 14, 8, math.pi / 8)):
        d.fill(x, 8, z, x + 1, 22, z + 1, BASY)
        d.set(x, 23, z, LANT)
        if k % 3 == 0:
            tx = x - 1 if x > cx else x + 2
            d.set(tx, 8, z, BS); d.set(tx, 9, z, SHROOM); targets.append(C.bx((tx, 9, z)))
    for (x, z) in S.pts_ring(cx, cz, 21, 12, 0.26): d.fill(x, 8, z, x, 17, z, NB); d.set(x, 18, z, LANT)
    d.disc(cx, cz, 3, 8, 8, BS)
    C.boss(d, 'first_flame', 'R6', 'minecraft:blaze', 'The First Flame', (cx, 12, cz), targets=targets,
           on_block='minecraft:shroomlight', off_block='minecraft:blackstone', health=5.0, scale=2.0, color='RED',
           intro='The First Flame rises out of the caldera. Douse the three shroomlight wards on the pillars.',
           death='The First Flame gutters and goes out.', break_text='The wards go dark! The First Flame is exposed!',
           adds=[C.mob('minecraft:blaze', 2, 'Ember Wisp') | {'room': 'R6'}],
           phases=[{'at': 0.66, 'effects': [C.say('The caldera roars.', 'red'), C.spawn('minecraft:blaze', 2, 'R6', 'Ember Wisp')]},
                   {'at': 0.33, 'effects': [C.say('Slag boils up around the flame.', 'red'), C.spawn('minecraft:magma_cube', 3, 'R6', 'Slag Crawler')]}])
    C.pulse(d, 'caldera_rain', box=C.bx((266, 8, 10), (306, 30, 54)), period=60, warn=28, count=2, radius=1.9, damage=3.5, kind='fire',
            warnParticle='minecraft:smoke', particle='minecraft:lava', effect='minecraft:slowness', duration=20, amp=0,
            sound='minecraft:entity.blaze.shoot', vol=0.8, pitch=0.6, after='boss_awake:first_flame', until='boss:first_flame', scatter=True, **{'target': 'players'})
    C.finish(d, 'first_flame', 'The Crucible of the First Flame. Cool off at the spring, cross the forge bridge, and put out the First Flame.',
             'The flame is out. The crucible closes shortly.')
    d.room('R6', 'Caldera of the First Flame', (266, 8, 10), (306, 31, 54))
