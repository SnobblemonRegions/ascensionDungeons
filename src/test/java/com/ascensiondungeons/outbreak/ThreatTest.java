package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import java.util.EnumMap;
import java.util.Map;
import java.util.Random;
import org.junit.jupiter.api.Test;

class ThreatTest {
    @Test
    void levelsRunFromThirtyToAHundred() {
        assertEquals(30, Threat.baseLevel(0));
        assertEquals(40, Threat.baseLevel(1));
        assertEquals(100, Threat.baseLevel(7));
        assertEquals(100, Threat.baseLevel(12), "clamped");
        assertEquals(30, Threat.baseLevel(-3), "clamped");
    }

    @Test
    void tacticsFollowThreat() {
        assertEquals(Tactics.Difficulty.CASUAL, Threat.tactics(0));
        assertEquals(Tactics.Difficulty.CASUAL, Threat.tactics(1));
        assertEquals(Tactics.Difficulty.NORMAL, Threat.tactics(3));
        assertEquals(Tactics.Difficulty.HARD, Threat.tactics(5));
        assertEquals(Tactics.Difficulty.NIGHTMARE, Threat.tactics(7));
    }

    /** The share of each rarity among many chests planned with the usual odds, at a Threat. */
    private static Map<ChestRarity, Double> shares(int threat) {
        Random rng = new Random(threat * 31L + 7);
        Map<ChestRarity, Integer> n = new EnumMap<>(ChestRarity.class);
        int total = 20_000;
        for (int i = 0; i < total; i++) n.merge(Threat.chest(ChestRarity.roll(rng, 1), threat, rng), 1, Integer::sum);
        Map<ChestRarity, Double> out = new EnumMap<>(ChestRarity.class);
        for (ChestRarity r : ChestRarity.values()) out.put(r, n.getOrDefault(r, 0) / (double) total);
        return out;
    }

    @Test
    void noThreatMeansAlmostOnlyCommonChestsAndNeverAnEpic() {
        Map<ChestRarity, Double> s = shares(0);
        assertTrue(s.get(ChestRarity.COMMON) > 0.85, "Common at Threat 0: " + s);
        assertEquals(0.0, s.get(ChestRarity.EPIC), "an Epic at Threat 0: " + s);
        for (ChestRarity r : ChestRarity.values()) assertNotEquals(ChestRarity.EPIC, Threat.chest(ChestRarity.EPIC, 0, new Random(r.ordinal())));
    }

    @Test
    void eachThreatMakesChestsBetterAndSevenIsMostlyEpic() {
        double previous = -1;
        for (int t = 0; t <= 7; t++) {
            Map<ChestRarity, Double> s = shares(t);
            double score = 0;
            for (ChestRarity r : ChestRarity.values()) score += r.ordinal() * s.get(r);
            assertTrue(score > previous, "Threat " + t + " is no better than " + (t - 1) + ": " + s);
            previous = score;
        }
        assertTrue(shares(7).get(ChestRarity.EPIC) > 0.6, "Epic at Threat 7: " + shares(7));
    }

    @Test
    void threatThreeLeavesThePlannedRarity() {
        Random rng = new Random(1);
        for (ChestRarity r : ChestRarity.values()) for (int i = 0; i < 50; i++) assertEquals(r, Threat.chest(r, 3, rng));
    }

    @Test
    void findsZoneTierAndLabels() {
        assertFalse(Threat.findsPokemon(0));
        assertTrue(Threat.findsPokemon(1));
        assertEquals(1, Threat.zoneTier(0));
        assertEquals(8, Threat.zoneTier(7));
        assertEquals(0, Threat.band(0));
        assertEquals(7, Threat.band(7));
        assertEquals("No threat", Threat.label(0));
        assertEquals("Threat 4", Threat.label(4));
        assertEquals("IV", Threat.numeral(4));
    }
}
