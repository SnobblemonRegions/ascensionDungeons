"""Adds the dive attractions (hidden merchant, shrine and tokens, sealed tank) to every type dungeon's outbreak.json, each in its own
theme. Water keeps the set it was built with. Re-runnable: an existing "attractions" object is replaced for the dungeons listed here.

    python tools/outbreak/attraction_themes.py
"""
import json, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'main', 'resources', 'data', 'ascensiondungeons', 'dungeons')
CANDLE = 'minecraft:%s_candle[candles=1,lit=false,waterlogged=false]'
BUD = 'minecraft:%s_amethyst_bud[facing=up,waterlogged=false]'
GLASS = 'minecraft:%s_stained_glass'

# type: merchant, shrine, token, tokens, shrineBase, shrineBlock, tokenBlock, tankBase, tankWall, tankFill, tank, valveBase
THEMES = {
    'fire': ('Cinder Hawker', 'Flame Shrine', 'ember stone', 'ember stones', 'minecraft:polished_blackstone_bricks',
             'minecraft:campfire[facing=north,lit=true,signal_fire=false,waterlogged=false]', CANDLE % 'orange', 'minecraft:nether_bricks',
             GLASS % 'orange', 'minecraft:water', 'Sealed slag vat', 'minecraft:polished_blackstone'),
    'normal': ('Wandering Tinker', 'Harvest Shrine', 'harvest charm', 'harvest charms', 'minecraft:chiseled_stone_bricks',
               'minecraft:bell[attachment=floor,facing=north,powered=false]', CANDLE % 'white', 'minecraft:cobblestone', 'minecraft:glass',
               'minecraft:water', 'Sealed well', 'minecraft:oak_planks'),
    'grass': ('Rootwise Gardener', 'Seed Shrine', 'seed pod', 'seed pods', 'minecraft:moss_block', 'minecraft:flowering_azalea',
              'minecraft:potted_flowering_azalea_bush', 'minecraft:mossy_stone_bricks', GLASS % 'green', 'minecraft:water', 'Overgrown cistern',
              'minecraft:mossy_cobblestone'),
    'electric': ('Sparkwire Tinker', 'Dynamo Shrine', 'charge cell', 'charge cells', 'minecraft:waxed_cut_copper',
                 'minecraft:waxed_copper_bulb[lit=true,powered=false]', 'minecraft:lightning_rod[facing=up,powered=false,waterlogged=false]',
                 'minecraft:waxed_copper_block', 'minecraft:glass', 'minecraft:water', 'Sealed coolant tank', 'minecraft:iron_block'),
    'ice': ('Frostbound Trader', 'Aurora Shrine', 'frost shard', 'frost shards', 'minecraft:packed_ice', 'minecraft:blue_ice', BUD % 'small',
            'minecraft:snow_block', 'minecraft:packed_ice', 'minecraft:powder_snow', 'Frozen cache', 'minecraft:packed_ice'),
    'fighting': ('Dojo Provisioner', 'Spirit Shrine', 'prayer bead', 'prayer beads', 'minecraft:bamboo_mosaic',
                 'minecraft:bell[attachment=floor,facing=north,powered=false]', CANDLE % 'red', 'minecraft:bamboo_planks', 'minecraft:glass',
                 'minecraft:water', 'Sealed basin', 'minecraft:bamboo_block[axis=y]'),
    'poison': ('Bogwise Peddler', 'Toxin Shrine', 'venom sac', 'venom sacs', 'minecraft:mud_bricks', 'minecraft:brewing_stand', CANDLE % 'purple',
               'minecraft:mud_bricks', GLASS % 'lime', 'minecraft:water', 'Sealed bog vat', 'minecraft:mud_bricks'),
    'ground': ('Duststride Trader', 'Fault Shrine', 'geode shard', 'geode shards', 'minecraft:red_sandstone', 'minecraft:lodestone', BUD % 'small',
               'minecraft:cut_red_sandstone', GLASS % 'orange', 'minecraft:water', 'Sealed sand cistern', 'minecraft:packed_mud'),
    'flying': ('Skybound Courier', 'Wind Shrine', 'wind token', 'wind tokens', 'minecraft:quartz_bricks', 'minecraft:chiseled_quartz_block',
               CANDLE % 'light_blue', 'minecraft:smooth_stone', GLASS % 'light_blue', 'minecraft:water', 'Sealed rain cistern', 'minecraft:quartz_block'),
    'psychic': ('Starseer Merchant', 'Mind Shrine', 'star shard', 'star shards', 'minecraft:amethyst_block', 'minecraft:enchanting_table',
                BUD % 'small', 'minecraft:cherry_planks', GLASS % 'pink', 'minecraft:water', 'Sealed scrying basin', 'minecraft:amethyst_block'),
    'bug': ('Hive Trader', 'Honey Shrine', 'wax seal', 'wax seals', 'minecraft:honeycomb_block', 'minecraft:bee_nest[facing=north,honey_level=0]',
            CANDLE % 'yellow', 'minecraft:honeycomb_block', GLASS % 'yellow', 'minecraft:water', 'Sealed honey vat', 'minecraft:honeycomb_block'),
    'rock': ('Cairnstone Trader', 'Cairn Shrine', 'runestone', 'runestones', 'minecraft:polished_tuff', 'minecraft:chiseled_tuff',
             'minecraft:pointed_dripstone[thickness=tip,vertical_direction=up,waterlogged=false]', 'minecraft:tuff_bricks', 'minecraft:glass',
             'minecraft:water', 'Sealed rock pool', 'minecraft:polished_tuff'),
    'ghost': ('Lantern Pedlar', 'Soul Shrine', 'soul candle', 'soul candles', 'minecraft:polished_blackstone_bricks', 'minecraft:respawn_anchor[charges=0]',
              CANDLE % 'black', 'minecraft:deepslate_tiles', 'minecraft:tinted_glass', 'minecraft:water', 'Sealed reliquary', 'minecraft:polished_blackstone'),
    'dragon': ('Hoardkeeper', 'Wyrm Shrine', 'wyrm scale', 'wyrm scales', 'minecraft:purpur_pillar[axis=y]', 'minecraft:dragon_head[powered=false,rotation=0]',
               BUD % 'medium', 'minecraft:end_stone_bricks', GLASS % 'magenta', 'minecraft:water', 'Sealed hoard vault', 'minecraft:obsidian'),
    'dark': ('Shadow Fence', 'Eclipse Shrine', 'moonstone', 'moonstones', 'minecraft:blackstone', 'minecraft:crying_obsidian', CANDLE % 'gray',
             'minecraft:polished_blackstone_bricks', 'minecraft:tinted_glass', 'minecraft:water', 'Sealed blackwater cistern', 'minecraft:blackstone'),
    'steel': ('Foundry Quartermaster', 'Anvil Shrine', 'steel core', 'steel cores', 'minecraft:iron_block', 'minecraft:anvil[facing=north]',
              'minecraft:heavy_core[waterlogged=false]', 'minecraft:polished_deepslate', 'minecraft:glass', 'minecraft:water', 'Sealed quench tank',
              'minecraft:iron_block'),
    'fairy': ('Moonpetal Peddler', 'Moon Shrine', 'moon petal', 'moon petals', 'minecraft:calcite',
              'minecraft:amethyst_cluster[facing=up,waterlogged=false]', CANDLE % 'pink', 'minecraft:calcite', GLASS % 'pink', 'minecraft:water',
              'Sealed moonwell', 'minecraft:quartz_bricks'),
}
KEYS = ('merchant', 'shrine', 'token', 'tokens', 'shrineBase', 'shrineBlock', 'tokenBlock', 'tankBase', 'tankWall', 'tankFill', 'tank', 'valveBase')
SHOP = [
    {'item': 'minecraft:splash_potion', 'potion': 'minecraft:strong_healing', 'cost': 4},
    {'item': 'minecraft:potion', 'potion': 'minecraft:long_swiftness', 'cost': 3},
    {'item': 'minecraft:potion', 'potion': 'minecraft:long_night_vision', 'cost': 3},
    {'item': 'minecraft:golden_apple', 'cost': 6},
]


def main():
    for t, theme in THEMES.items():
        p = os.path.join(ROOT, t, 'outbreak.json')
        o = json.load(open(p, encoding='utf-8'))
        o['attractions'] = {
            '_doc': 'Things to do besides chests, themed for this dungeon (tools/outbreak/attraction_themes.py): a hidden merchant in some dives, '
                    'a shrine fed with tokens found around the Depths, and a sealed tank drained by turning its valves in order.',
            'merchantChance': 0.5, 'shrines': 1, 'pearls': 5, 'valvePuzzles': 1, 'valves': 3, 'rerollCost': 8,
            'shop': SHOP, 'theme': dict(zip(KEYS, theme))}
        json.dump(o, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
        open(p, 'a', encoding='utf-8').write('\n')
        print('themed', t)


if __name__ == '__main__':
    main()
