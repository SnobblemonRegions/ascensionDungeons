# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(The product itself is a Minecraft 1.21.1 server mod. The surface being designed in this round, a concept board of block designs, is a web page; the blocks it describes ship as game textures.)

## Stack

delegated: a single static HTML/CSS file with embedded PNG textures. The board is a review artifact, so no framework is needed. Offered and left to the assistant (2026-11-17).

## Users

- **Players** of the owner's Cobblemon server (a server that sells ranks), diving in Ascension Dungeons alone or in parties of up to four, in survival, in dark dungeons, some with shader packs on. They need to read the space at a glance (floors, walls, hazards, exits) while fighting.
- **The server owner and builders**, who review the board and decide what gets built.

## Product Purpose

Ascension Dungeons is a server-side Fabric mod: instanced "type dungeons" (one per Pokémon type) played as Outbreak dives, a push-or-extract loop where the dungeon grows fiercer the longer a party stays. Custom block sets are meant to give each type a polished, recognisable identity unique to this server, and to make going deeper feel like going somewhere.

## Positioning

Original, server-owned dungeon art, not a generic reskin: each type has its own shape language, and each type's three depth bands change as players descend.

## Operating Context

- Each dungeon is a WorldEdit schematic; block names in it are mapped to blocks when the dungeon is generated, so a custom set can replace vanilla blocks per type at that step.
- The Depths (a procedural maze under each dungeon) are built from roles: wall, floor, accent, pillar, air, light.
- Set pieces are currently marked by vanilla floor blocks: Outbreak Nest (reinforced deepslate), Nest Cache (copper block), Alpha's Hoard (netherite block). Chests have rarity floor blocks (iron, diamond, lapis, amethyst).
- Dungeon light level is 10. Testers use Iris with a shader pack.
- Each type has a dungeon name, a biome, a theme colour and three named depth bands (see `outbreak/DepthBands.java` and `dungeons/<type>/`).

## Capabilities and Constraints

- **Route (decided 2026-11-17):** Polymer virtual blocks. New block ids per type, shown to clients as vanilla block states re-textured by the resource pack. Vanilla clients can still join, and the pack should be required. The number of spare block states caps the count (a few hundred in total).
- **Scope (decided 2026-11-17):** a concept board for all 17 type dungeons, plus every block fully drawn as pixel textures for three pilot types. The owner confirmed the pilots on 2026-11-17: Water, Dragon and Ghost.
- **Status (2026-11-17):** the board shipped with three known gaps: the open drawer is a sticky side panel and does not open in place; Dark's wall has weak contrast at small size; Normal and Grass read similarly (square lattice). Nothing has been seen in the game. The 159-block count has not been checked against Polymer's pool of spare block states.
- The 17 types: normal, water, grass, electric, ice, fighting, poison, ground, flying, psychic, bug, rock, ghost, dragon, dark, steel, fairy. Fire has no type dungeon yet. `halloween_graveyard` is an outdated dungeon.
- Textures sit in vanilla's 16x16 pixel style.

## Brand Commitments

- **Original art only.** No Pokémon, Nintendo or Cobblemon imagery, sprites, official art or motifs (no Poké Ball shapes): the server sells ranks.
- **Types differ by shape language, not only by colour.**
- **Readable in the dark**, with and without shaders: floors, walls, hazards and exits stay distinct at a glance.
- **Must look at home next to vanilla Minecraft and Cobblemon** at 16x16.

## Evidence on Hand

- Dungeon names, biomes, theme colours and band names per type, in the repository.
- Schematic block palettes per dungeon, in `src/main/resources/data/ascensiondungeons/dungeons/<type>/`.
- No custom block art exists yet. Nothing in this file is a claim about how the art will look.

## Product Principles

1. Identity comes from shape language, not hue.
2. One shared functional vocabulary across every type: what a Nest, a cache, a hazard, a checkpoint and the way out look like is learned once.
3. Descent tells a story: the three bands of a type change visibly.
4. Original and server-owned.
5. Buildable inside the block-state budget.
