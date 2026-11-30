package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import java.util.EnumMap;
import java.util.Map;
import java.util.Random;
import org.junit.jupiter.api.Test;

class HealthPotionsTest {
    @Test
    void strengthsAreSizedAgainstFortyHealth() {
        assertEquals(8, HealthPotions.Strength.MINOR.instantHeal());
        assertEquals(16, HealthPotions.Strength.STANDARD.instantHeal());
        assertEquals(16, HealthPotions.Strength.GREATER.instantHeal());
        assertEquals(6, HealthPotions.Strength.GREATER.regenHeal());
        assertEquals("Heals 4 hearts at once", HealthPotions.effectLine(HealthPotions.Strength.MINOR));
        assertEquals("Heals 8 hearts at once, then 3 hearts over 8 s", HealthPotions.effectLine(HealthPotions.Strength.GREATER));
    }

    @Test
    void betterChestsGiveMoreAndStrongerPotions() {
        Map<ChestRarity, Integer> found = new EnumMap<>(ChestRarity.class);
        Map<ChestRarity, Integer> greater = new EnumMap<>(ChestRarity.class);
        Random rng = new Random(7);
        int n = 20_000;
        for (ChestRarity r : ChestRarity.values())
            for (int i = 0; i < n; i++) {
                HealthPotions.Roll roll = HealthPotions.roll(r, rng);
                if (roll == null) continue;
                found.merge(r, 1, Integer::sum);
                if (roll.strength() == HealthPotions.Strength.GREATER) greater.merge(r, 1, Integer::sum);
            }
        assertEquals(0.35, found.get(ChestRarity.COMMON) / (double) n, 0.02);
        assertEquals(0.50, found.get(ChestRarity.UNCOMMON) / (double) n, 0.02);
        assertEquals(0.65, found.get(ChestRarity.RARE) / (double) n, 0.02);
        assertEquals(n, found.get(ChestRarity.EPIC));
        assertNull(greater.get(ChestRarity.COMMON), "no Greater potion in a common chest");
        assertNull(greater.get(ChestRarity.UNCOMMON));
        assertEquals(new HealthPotions.Roll(HealthPotions.Strength.GREATER, 2), HealthPotions.roll(ChestRarity.EPIC, rng));
    }
}
