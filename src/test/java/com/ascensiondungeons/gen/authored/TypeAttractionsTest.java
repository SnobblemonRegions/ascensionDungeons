package com.ascensiondungeons.gen.authored;

import static org.junit.jupiter.api.Assertions.*;

import com.ascensiondungeons.outbreak.Attractions;
import org.junit.jupiter.api.Test;

/**
 * Every type dungeon's real layout, not synthetic rooms: a room's cells are only a sample of its floor, and the valve tank once found a spot in 1
 * dive of 400 because it judged the floor from that sample. Every Water dive gets its puzzle, the merchant comes about half the time,
 * and everything stays in the Depths.
 */
class TypeAttractionsTest {
    @Test
    void everyTypeDungeonsDivesHaveTheirAttractionsInTheDepths() {
        for (String type : WaterOutbreakTest.TYPES) check(type);
    }

    private static void check(String type) {
        AuthoredLayout water = AuthoredLayout.get(type);
        int dives = 100, tanks = 0, merchants = 0;
        for (long n = 1; n <= dives; n++) {
            long seed = n * 0x9E3779B97F4A7C15L;
            boolean shrine = false;
            int pearls = 0, valves = 0;
            for (Attractions.Spot s : water.attractions(seed)) {
                assertTrue(s.room().startsWith("D"), type + ": attraction outside the Depths: " + s.kind() + " in " + s.room() + ", seed " + seed);
                switch (s.kind()) {
                    case VALVE_TANK -> tanks++;
                    case VALVE -> valves++;
                    case MERCHANT -> merchants++;
                    case SHRINE -> shrine = true;
                    case PEARL -> pearls++;
                }
            }
            assertTrue(shrine, type + ": no shrine, seed " + seed);
            assertEquals(5, pearls, type + ": tokens, seed " + seed);
            assertTrue(valves == 0 || valves == 3, "valves, seed " + seed);
        }
        assertTrue(tanks >= dives * 95 / 100, type + ": valve tanks placed in only " + tanks + " of " + dives + " dives");
        assertTrue(merchants > dives / 4 && merchants < dives * 3 / 4, type + ": merchant in " + merchants + " of " + dives + " dives");
    }
}
