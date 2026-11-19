package com.ascensiondungeons.mc;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import org.junit.jupiter.api.Test;

class DungeonSkinTest {
    @Test void waterAndDragonPlayTheirRoles() {
        assertEquals(DungeonSkin.WALL_OUTER, DungeonSkin.roleOf("water", "minecraft:stone_bricks"));
        assertEquals(DungeonSkin.WALL_MID, DungeonSkin.roleOf("water", "minecraft:mossy_stone_bricks"));
        assertEquals(DungeonSkin.WALL_OUTER, DungeonSkin.roleOf("dragon", "minecraft:blackstone"));
        assertEquals(DungeonSkin.ACCENT, DungeonSkin.roleOf("dragon", "minecraft:gilded_blackstone"));
    }

    @Test void theSameVanillaBlockCanPlayDifferentRolesInDifferentTypes() {
        assertEquals(DungeonSkin.PILLAR, DungeonSkin.roleOf("water", "minecraft:deepslate_tiles"));
        assertEquals(DungeonSkin.BORDER, DungeonSkin.roleOf("dragon", "minecraft:deepslate_tiles"));
    }

    @Test void anythingWithoutARoleStaysVanilla() {
        assertNull(DungeonSkin.roleOf("water", "minecraft:sea_lantern"));
        assertNull(DungeonSkin.roleOf("water", "minecraft:chest"));
        assertNull(DungeonSkin.roleOf("dragon", "minecraft:water"));
        assertNull(DungeonSkin.roleOf("fire", "minecraft:stone_bricks"), "a type with no set is untouched");
    }

    @Test void everyRoleNamedHereHasATextureInTheExport() throws Exception {
        var listing = com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(
                DungeonSkinTest.class.getResourceAsStream("/data/ascensiondungeons/dungeon_blocks.json"), java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
        for (String type : new String[] {"water", "dragon", "ghost"}) {
            var roles = new java.util.HashSet<String>();
            listing.getAsJsonArray(type).forEach(e -> roles.add(e.getAsString()));
            for (String block : new String[] {"minecraft:stone_bricks", "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks", "minecraft:prismarine_bricks",
                    "minecraft:dark_prismarine", "minecraft:prismarine", "minecraft:deepslate_tiles", "minecraft:blackstone", "minecraft:polished_blackstone_bricks",
                    "minecraft:cracked_polished_blackstone_bricks", "minecraft:gilded_blackstone", "minecraft:obsidian", "minecraft:bone_block",
                    "minecraft:red_nether_bricks", "minecraft:deepslate_bricks", "minecraft:cobbled_deepslate", "minecraft:mossy_cobblestone"}) {
                String role = DungeonSkin.roleOf(type, block);
                if (role != null) org.junit.jupiter.api.Assertions.assertTrue(roles.contains(role), type + " maps " + block + " to a role with no block: " + role);
            }
        }
    }
}
