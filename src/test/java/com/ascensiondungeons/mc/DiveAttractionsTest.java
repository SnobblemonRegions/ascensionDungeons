package com.ascensiondungeons.mc;

import static org.junit.jupiter.api.Assertions.*;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import org.junit.jupiter.api.Test;

class DiveAttractionsTest {
    @Test
    void aTanksWaterStandsOnlyOverItsChestSealedInGlassOnEverySide() {
        BlockPos chest = new BlockPos(10, 64, -3);
        Map<BlockPos, String> put = new HashMap<>();
        DiveAttractions.tank(chest, com.ascensiondungeons.outbreak.AttractionTheme.WATER, (pos, name) -> assertNull(put.put(pos.immutable(), name), "placed twice: " + pos));
        assertFalse(put.containsKey(chest), "the chest's own block is left for the chest");
        assertEquals("minecraft:prismarine_bricks", put.get(chest.below()), "a solid floor, so the chest can be hidden under its rig");
        BlockPos water = chest.above();
        assertEquals("minecraft:water", put.get(water));
        assertEquals(1, put.values().stream().filter("minecraft:water"::equals).count());
        for (Direction d : Direction.values()) {
            if (d == Direction.DOWN) continue;                                   // the chest is under it
            assertEquals("minecraft:glass", put.get(water.relative(d)), "the water is held in on the " + d + " side");
        }
        assertEquals(27, put.size(), "a 3x3x3 tank less the chest, plus its floor");
    }
}
