package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class WavePlannerTest {
    private final WavePlanner w = new WavePlanner(2, 1, 1, 14);

    @Test
    void growsWithStageAndParty() {
        assertEquals(2, w.count(0, 1, 0));
        assertEquals(5, w.count(3, 1, 0));
        assertEquals(8, w.count(3, 4, 0));
    }

    @Test
    void neverPassesTheCapOnEnemiesAlive() {
        assertEquals(4, w.count(5, 4, 10));
        assertEquals(0, w.count(5, 4, 14));
        assertEquals(0, w.count(5, 4, 99));
    }

    @Test
    void anEmptyDungeonGetsNoWave() { assertEquals(0, w.count(5, 0, 0)); }

    @Test
    void invalidSizesAreRejected() {
        assertThrows(IllegalArgumentException.class, () -> new WavePlanner(-1, 1, 1, 10));
        assertThrows(IllegalArgumentException.class, () -> new WavePlanner(1, 1, 1, 0));
    }

    @Test
    void aLargerPartyMayFaceMoreAtOnce() {
        WavePlanner p = new WavePlanner(2, 1, 1, 6, 2);
        assertEquals(6, p.cap(1));
        assertEquals(10, p.cap(3));
        assertEquals(0, p.count(5, 1, 6), "a solo player with six alive gets no new wave");
        assertEquals(2, p.count(5, 1, 4), "only up to the cap");
        assertEquals(4, p.count(5, 2, 4), "a pair's cap is eight");
        assertEquals(6, new WavePlanner(2, 1, 1, 6).cap(4), "older settings: no allowance for extra players");
        assertThrows(IllegalArgumentException.class, () -> new WavePlanner(1, 1, 1, 6, -1));
    }
}
