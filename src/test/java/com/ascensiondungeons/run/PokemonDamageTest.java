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
}
