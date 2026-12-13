package com.ascensiondungeons.run;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class PokemonDamageTest {
    @Test
    void matchesTheGamesFormula() {
        // level 50, power 80, Attack 100 vs Defense 100, no STAB, neutral, top roll: (22 * 80 * 1 / 50) + 2 = 37.2
        assertEquals(37.2, PokemonDamage.hit(50, 80, 100, 100, false, 1, 1), 1e-9);
        assertEquals(37.2 * 1.5 * 2, PokemonDamage.hit(50, 80, 100, 100, true, 2, 1), 1e-9);
    }

    @Test
    void aStrongDefenderTakesFarLessThanAWeakOne() {
        // A level 50 enemy's 80-power move: into a level 100 Arceus's ~300 Defense, then into a level 10 Dratini's ~20.
        double arceus = PokemonDamage.hit(50, 80, 120, 300, false, 1, 1);
        double dratini = PokemonDamage.hit(50, 80, 120, 20, false, 1, 1);
        assertTrue(dratini > arceus * 8, "Defense counts: " + arceus + " vs " + dratini);
    }

    @Test
    void aHigherLevelAttackerHitsHarder() {
        assertTrue(PokemonDamage.hit(100, 80, 200, 150, false, 1, 1) > PokemonDamage.hit(50, 80, 200, 150, false, 1, 1));
    }

    @Test
    void immunityDealsNothingAndAnyOtherHitDealsAtLeastOne() {
        assertEquals(0, PokemonDamage.hit(100, 120, 300, 100, true, 0, 1));
        assertEquals(1, PokemonDamage.hit(1, 10, 1, 999, false, 0.25, 0.85));
    }

    @Test
    void theRollIsHeldToTheGamesRange() {
        double top = PokemonDamage.hit(50, 80, 100, 100, false, 1, 1);
        assertEquals(top, PokemonDamage.hit(50, 80, 100, 100, false, 1, 7), 1e-9);
        assertEquals(top * 0.85, PokemonDamage.hit(50, 80, 100, 100, false, 1, 0), 1e-9);
    }

    @Test
    void lowerLevelPokemonTakeSmallerHitsAndLevelHundredIsUnchanged() {
        assertEquals(1.0, PokemonDamage.defenderScale(100, 0.5), 1e-9);
        assertEquals(0.5, PokemonDamage.defenderScale(1, 0.5), 1e-9);
        assertEquals(0.67, PokemonDamage.defenderScale(35, 0.5), 0.01);
        assertTrue(PokemonDamage.defenderScale(40, 0.5) > PokemonDamage.defenderScale(35, 0.5));
        assertEquals(1.0, PokemonDamage.defenderScale(35, 1.0), 1e-9, "1.0 turns it off");
        assertEquals(1.0, PokemonDamage.defenderScale(250, 0.5), 1e-9, "clamped");
    }

    @Test
    void regenFillsAtItsRateAndStopsAtFull() {
        assertEquals(new PokemonDamage.Healed(15, 0), PokemonDamage.regen(10, 0, 100, 5, 1));
        assertEquals(new PokemonDamage.Healed(100, 0), PokemonDamage.regen(90, 0, 100, 5, 10));
        assertEquals(new PokemonDamage.Healed(10, 0), PokemonDamage.regen(10, 0, 100, 0, 5), "0 turns it off");
    }

    @Test
    void regenTakesTheSameTimeForSmallAndLargePokemon() {
        for (int max : new int[] {11, 90, 98, 134, 417}) {
            PokemonDamage.Healed h = new PokemonDamage.Healed(0, 0);
            int steps = 0;
            while (h.hp() < max && steps < 100) { h = PokemonDamage.regen(h.hp(), h.carry(), max, 4, 1); steps++; }
            assertEquals(25, steps, 1, "seconds from empty to full with " + max + " HP at 4% a second");
        }
    }

    @Test
    void aSliverOfBarWorthNoRealHpIsAFaint() {
        assertTrue(PokemonDamage.downs(13.0, 12.9, 23, 90), "0.1 of a 23 bar is 0 of 90 HP");
        assertFalse(PokemonDamage.downs(13.0, 12.7, 23, 90), "0.3 of the bar is still 1 HP");
        assertTrue(PokemonDamage.downs(5, 5, 23, 90));
        assertTrue(PokemonDamage.downs(5, 80, 23, 90));
        assertFalse(PokemonDamage.downs(23, 5, 23, 90));
    }

    @Test
    void aHealthyPokemonOutlastsAnyOneCappedHitButNotTwo() {
        for (int maxHp : new int[] {20, 89, 193, 400}) for (double bar : new double[] {20, 23, 25, 40}) {
            double hit = PokemonDamage.capped(500, bar, new RunConfig().allyHitCapPercent);
            assertFalse(PokemonDamage.downs(bar, hit, bar, maxHp));
            assertTrue(PokemonDamage.downs(bar - hit, hit, bar, maxHp));
        }
        assertEquals(3, PokemonDamage.capped(3, 23, 50), "a small hit is unchanged");
        assertEquals(500, PokemonDamage.capped(500, 23, 100), "100 is no cap");
    }

    @Test
    void theHitCapIsCheckedAtStartup() {
        for (double bad : new double[] {Double.NaN, 9, 101}) {
            RunConfig cfg = new RunConfig();
            cfg.allyHitCapPercent = bad;
            assertThrows(IllegalArgumentException.class, cfg::validate, "accepted " + bad);
        }
    }

    @Test
    void aBossNeedsAtLeastThreeHitsToDropAPlayerOnAnyDifficulty() {
        double cap = new RunConfig().bossPlayerHitCapPercent;
        for (double health : new double[] {20, 40}) for (double difficulty : new double[] {1, 1.5}) {
            double landed = PokemonDamage.bossHitOnPlayer(500, health, cap, difficulty) * difficulty;
            assertTrue(landed * 2 < health && landed * 3 >= health, health + " x" + difficulty + " took " + landed);
        }
        assertEquals(4, PokemonDamage.bossHitOnPlayer(4, 40, cap, 1), "a small hit is unchanged");
        assertEquals(500, PokemonDamage.bossHitOnPlayer(500, 40, 100, 1), "100 is no cap");
    }

    @Test
    void aHealthyPokemonOutlastsABossHitButNotTwo() {
        RunConfig cfg = new RunConfig();
        assertTrue(cfg.bossAllyHitCapPercent > cfg.allyHitCapPercent, "a boss still hits harder than the rest");
        double hit = PokemonDamage.capped(500, 40, cfg.bossAllyHitCapPercent);
        assertFalse(PokemonDamage.downs(40, hit, 40, 201));
        assertTrue(PokemonDamage.downs(40 - hit, hit, 40, 201));
        for (double bad : new double[] {9, 101, Double.NaN}) {
            RunConfig broken = new RunConfig();
            broken.bossAllyHitCapPercent = bad;
            assertThrows(IllegalArgumentException.class, broken::validate);
        }
    }

    @Test
    void theBossHitCapIsCheckedAtStartup() {
        for (double bad : new double[] {9, 101, Double.NaN}) {
            RunConfig cfg = new RunConfig();
            cfg.bossPlayerHitCapPercent = bad;
            assertThrows(IllegalArgumentException.class, cfg::validate);
        }
    }
}
