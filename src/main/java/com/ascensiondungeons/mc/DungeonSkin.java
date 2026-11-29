package com.ascensiondungeons.mc;

import java.util.Map;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Swaps a dungeon's vanilla blocks for its own custom block set, by role, when the generator builds a chunk.
 *
 * <p>The authored dungeons are drawn in plain vanilla blocks (stone bricks, blackstone, deepslate). A dungeon type that has a custom set
 * (registered by {@code PolymerDungeonBlocks} as {@code ascensiondungeons:<type>_<role>}) says which of its vanilla blocks play which role,
 * and this class does the swap. A block with no role, a type with no set, or a game without Polymer all leave the vanilla block alone, so
 * the skin can only ever add to what the dungeon looks like.
 *
 * <p>Only whole-cube blocks belong in the tables: stairs, slabs, lanterns, doors and the like keep their vanilla shape and state.
 */
public final class DungeonSkin {
    private DungeonSkin() {}

    public static final String WALL_OUTER = "wall_outer", WALL_MID = "wall_mid", WALL_DEEP = "wall_deep", TRIM = "trim", FLOOR = "floor",
            BORDER = "border", PILLAR = "pillar", ACCENT = "accent", LIGHT = "light";

    /** Water, The Drowned Reservoir: a flooded stone-brick vault with prismarine. Provisional: judged from the schematic's block counts. */
    private static final Map<String, String> WATER = Map.of(
            "minecraft:stone_bricks", WALL_OUTER,
            "minecraft:mossy_stone_bricks", WALL_MID,
            "minecraft:cracked_stone_bricks", WALL_DEEP,
            "minecraft:prismarine_bricks", FLOOR,
            "minecraft:dark_prismarine", TRIM,
            "minecraft:prismarine", BORDER,
            "minecraft:deepslate_tiles", PILLAR);

    /** Dragon, The Elder Wyrm Roost: blackstone halls with gilding and bone. Provisional: judged from the schematic's block counts. */
    private static final Map<String, String> DRAGON = Map.of(
            "minecraft:blackstone", WALL_OUTER,
            "minecraft:polished_blackstone_bricks", WALL_MID,
            "minecraft:cracked_polished_blackstone_bricks", WALL_DEEP,
            "minecraft:gilded_blackstone", ACCENT,
            "minecraft:obsidian", PILLAR,
            "minecraft:bone_block", FLOOR,
            "minecraft:red_nether_bricks", TRIM,
            "minecraft:deepslate_tiles", BORDER);

    /**
     * Ghost, The Hollow Bell Crypt. The schematic is almost entirely: deepslate_bricks (about 1.03 million blocks), deepslate_tiles (364k),
     * cobbled_deepslate (298k), blackstone (160k), mossy_cobblestone (140k), and a little polished_blackstone_bricks (5k), podzol (400),
     * polished_andesite (22) and chiseled_deepslate (15).
     *
     * TODO(human): decide which of these play which role. Return the Ghost block set's role for the block, or null to leave it vanilla.
     */
    private static String ghostRole(String blockId) {
        return null;
    }

    /** The role a vanilla block plays in this dungeon type's set, or null when it keeps its vanilla look. */
    static String roleOf(String type, String blockId) {
        return switch (type) {
            case "water" -> WATER.get(blockId);
            case "dragon" -> DRAGON.get(blockId);
            case "ghost" -> ghostRole(blockId);
            default -> null;
        };
    }

    /** The registered custom block for a type and role, or null when this game has no such block (no Polymer, or no set for the type). */
    private static Block custom(String type, String role) {
        ResourceLocation id = ResourceLocation.fromNamespaceAndPath("ascensiondungeons", type + "_" + role);
        return BuiltInRegistries.BLOCK.containsKey(id) ? BuiltInRegistries.BLOCK.get(id) : null;
    }

    /**
     * The Depths are built from four roles (wall, floor, accent, pillar), not from a mix of vanilla look-alikes, so they take the set's
     * block for each role directly. The Depths' wall is the set's middle wall: the outer wall is the authored dungeon above, and the
     * deep wall is kept for the Deep band, which does not have its own palette yet.
     */
    public static BlockState skinDepths(String type, int depthsRole, BlockState vanilla) {
        String role = switch (depthsRole) {
            case com.ascensiondungeons.gen.depths.Depths.WALL -> WALL_MID;
            case com.ascensiondungeons.gen.depths.Depths.FLOOR -> FLOOR;
            case com.ascensiondungeons.gen.depths.Depths.ACCENT -> ACCENT;
            case com.ascensiondungeons.gen.depths.Depths.PILLAR -> PILLAR;
            case com.ascensiondungeons.gen.depths.Depths.LAMP -> LIGHT;
            default -> null;
        };
        Block block = role == null ? null : custom(type, role);
        return block == null ? vanilla : block.defaultBlockState();
    }

    /** The block state to build with: this type's custom block for the vanilla block's role, or the vanilla state itself. */
    public static BlockState skin(String type, BlockState vanilla) {
        String role = roleOf(type, BuiltInRegistries.BLOCK.getKey(vanilla.getBlock()).toString());
        if (role == null) return vanilla;
        Block block = custom(type, role);
        return block == null ? vanilla : block.defaultBlockState();
    }
}
