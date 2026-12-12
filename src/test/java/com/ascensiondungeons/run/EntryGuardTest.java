package com.ascensiondungeons.run;

import static org.junit.jupiter.api.Assertions.*;

import java.util.UUID;
import org.junit.jupiter.api.Test;

class EntryGuardTest {
    private final UUID pokemon = UUID.randomUUID(), first = UUID.randomUUID(), second = UUID.randomUUID(), third = UUID.randomUUID();

    @Test
    void aSendOutIsGuardedForItsTimeOnly() {
        EntryGuard guard = new EntryGuard(40, 200);
        assertTrue(guard.covers(pokemon, first, false, 100));
        assertTrue(guard.covers(pokemon, first, false, 139));
        assertFalse(guard.covers(pokemon, first, false, 140));
        assertFalse(guard.covers(pokemon, first, false, 5000), "staying out earns nothing");
        assertFalse(guard.covers(pokemon, first, true, 5001), "nor does being busy later on");
    }

    @Test
    void theTimeStartsWhenTheSendOutAnimationEnds() {
        EntryGuard guard = new EntryGuard(40, 200);
        for (int t = 0; t <= 60; t += 2) assertTrue(guard.covers(pokemon, first, true, t));
        assertTrue(guard.covers(pokemon, first, false, 99));
        assertFalse(guard.covers(pokemon, first, false, 100));
    }

    @Test
    void recallingItDoesNotRenewTheGuard() {
        EntryGuard guard = new EntryGuard(40, 200);
        guard.covers(pokemon, first, false, 0);
        assertFalse(guard.covers(pokemon, second, false, 50));
        assertFalse(guard.covers(pokemon, second, false, 250), "the same send-out never becomes guarded");
        assertTrue(guard.covers(pokemon, third, false, 251), "a new one after the rest is");
    }

    @Test
    void aFaintedOneIsAlwaysGuardedWhenItReturns() {
        EntryGuard guard = new EntryGuard(40, 200);
        guard.covers(pokemon, first, false, 0);
        int faintedAt = 40;
        assertTrue(guard.covers(pokemon, second, false, faintedAt + 200));
    }

    @Test
    void zeroIsOff() {
        assertFalse(new EntryGuard(0, 200).covers(pokemon, first, true, 0));
    }

    @Test
    void theSettingIsCheckedAtStartup() {
        assertEquals(40, new RunConfig().allyEntryGuardTicks);
        for (int bad : new int[] {-1, 201}) {
            RunConfig cfg = new RunConfig();
            cfg.allyEntryGuardTicks = bad;
            assertThrows(IllegalArgumentException.class, cfg::validate, "accepted " + bad);
        }
    }
}
