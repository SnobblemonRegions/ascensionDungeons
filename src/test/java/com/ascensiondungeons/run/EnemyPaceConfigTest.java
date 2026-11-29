package com.ascensiondungeons.run;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class EnemyPaceConfigTest {
    @Test
    void dungeonPokemonActAndMoveSlowerThanPartnersByDefault() {
        RunConfig cfg = new RunConfig();
        cfg.validate();
        CombatTuning t = cfg.combatTuning();
        assertEquals(50, t.actionGap(0, true), "an enemy waits 2.5 s between actions");
        assertEquals(50, t.actionGap(200, true), "however much Swift Strike it has");
        assertEquals(20, t.actionGap(0, false), "a partner keeps its one second");
        assertTrue(cfg.enemyMoveSpeedScale < 1.0, "enemies move slower than Cobblemon's own speed");
    }

    @Test
    void anEnemyMoveSpeedOutsideItsRangeIsRefusedAtStartup() {
        for (double bad : new double[] {Double.NaN, Double.POSITIVE_INFINITY, 0.1, 2.5}) {
            RunConfig cfg = new RunConfig();
            cfg.enemyMoveSpeedScale = bad;
            assertThrows(IllegalArgumentException.class, cfg::validate, "accepted " + bad);
        }
        RunConfig ok = new RunConfig();
        ok.enemyMoveSpeedScale = 1.0;
        assertDoesNotThrow(ok::validate);
    }
}
