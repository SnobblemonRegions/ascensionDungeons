package com.ascensiondungeons.run;

import static org.junit.jupiter.api.Assertions.*;

import java.util.UUID;
import org.junit.jupiter.api.Test;

class AttackTurnsTest {
    private final UUID pokemon = UUID.randomUUID(), trainer = UUID.randomUUID();
    private final UUID a = UUID.randomUUID(), b = UUID.randomUUID(), c = UUID.randomUUID();

    @Test
    void aThirdAttackerWaitsUntilATurnRunsOut() {
        AttackTurns turns = new AttackTurns(2, 0);
        turns.take(pokemon, a, 0, 60);
        turns.take(pokemon, b, 10, 60);
        assertFalse(turns.open(pokemon, c, 59));
        assertTrue(turns.open(pokemon, c, 60), "a stopped striking, so its turn is free");
        turns.take(pokemon, c, 60, 60);
        assertFalse(turns.open(pokemon, a, 61), "and a now waits like anyone else");
    }

    @Test
    void anAttackerKeepsItsTurnWhileItKeepsStriking() {
        AttackTurns turns = new AttackTurns(2, 0);
        turns.take(pokemon, b, 0, 1000);
        for (int t = 0; t < 500; t += 50) {
            assertTrue(turns.open(pokemon, a, t));
            turns.take(pokemon, a, t, 60);
            assertFalse(turns.open(pokemon, c, t + 49));
        }
    }

    @Test
    void eachTargetHasItsOwnTurns() {
        AttackTurns turns = new AttackTurns(1, 0);
        turns.take(pokemon, a, 0, 60);
        assertFalse(turns.open(pokemon, b, 1));
        assertTrue(turns.open(trainer, b, 1));
    }

    @Test
    void aLimitOfZeroIsNoLimit() {
        AttackTurns turns = new AttackTurns(0, 0);
        turns.take(pokemon, a, 0, 60);
        turns.take(pokemon, b, 0, 60);
        assertTrue(turns.open(pokemon, c, 0));
    }

    @Test
    void strikesOnOneTargetAreSpacedWhoeverMakesThem() {
        AttackTurns turns = new AttackTurns(2, 20);
        assertFalse(turns.tooSoon(pokemon, 0));
        turns.struck(pokemon, 100);
        assertTrue(turns.tooSoon(pokemon, 119));
        assertFalse(turns.tooSoon(pokemon, 120));
        assertFalse(turns.tooSoon(trainer, 101), "another target is not affected");
        assertTrue(turns.open(pokemon, a, 101), "a strike without a turn takes nobody's");
        AttackTurns off = new AttackTurns(2, 0);
        off.struck(pokemon, 100);
        assertFalse(off.tooSoon(pokemon, 100));
    }

    @Test
    void theSpacingIsCheckedAtStartup() {
        for (int bad : new int[] {-1, 101}) {
            RunConfig cfg = new RunConfig();
            cfg.enemyStrikeSpacingTicks = bad;
            assertThrows(IllegalArgumentException.class, cfg::validate, "accepted " + bad);
        }
    }

    @Test
    void theSettingIsCheckedAtStartup() {
        RunConfig cfg = new RunConfig();
        assertEquals(2, cfg.enemyAttackersPerTarget);
        assertDoesNotThrow(cfg::validate);
        for (int bad : new int[] {-1, 21}) {
            cfg.enemyAttackersPerTarget = bad;
            assertThrows(IllegalArgumentException.class, cfg::validate, "accepted " + bad);
        }
    }
}
