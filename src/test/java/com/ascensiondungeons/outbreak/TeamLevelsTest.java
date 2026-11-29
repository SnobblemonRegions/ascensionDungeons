package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

class TeamLevelsTest {
    final TeamLevels levels = TeamLevels.of(null);

    @Test
    void aTeamIsItsThreeStrongest() {
        assertEquals(50, TeamLevels.teamLevel(new int[] {5, 50, 48, 52, 10, 3}));
        assertEquals(30, TeamLevels.teamLevel(new int[] {30}));
        assertEquals(0, TeamLevels.teamLevel(new int[0]));
    }

    @Test
    void enemiesFollowTheTeamWhateverTheAuthoredLevels() {
        // wild_low is 12..20 in the data: its weakest roll sits at the bottom of the band, its strongest at the top
        assertEquals(44, levels.level("wild_low", 12, 12, 20, 50));
        assertEquals(48, levels.level("wild_low", 20, 12, 20, 50));
        assertEquals(14, levels.level("wild_low", 12, 12, 20, 20));
        assertEquals(60, levels.level("boss", 60, 55, 60, 50));
        // ordinary enemies stay below the team, bosses above
        for (int r = 12; r <= 20; r++) assertTrue(levels.level("wild_low", r, 12, 20, 40) < 40);
        for (int r = 55; r <= 60; r++) assertTrue(levels.level("boss", r, 55, 60, 40) > 40);
    }

    @Test
    void noTeamOrNoBandKeepsTheAuthoredLevel() {
        assertEquals(17, levels.level("wild_low", 17, 12, 20, 0));
        assertEquals(17, levels.level("raid", 17, 12, 20, 60));
        assertFalse(levels.scales("raid"));
    }

    @Test
    void levelsStayInTheGame() {
        assertEquals(TeamLevels.FLOOR, levels.level("wild_low", 12, 12, 20, 1));
        assertEquals(100, levels.level("boss", 60, 55, 60, 98));
    }

    @Test
    void aDungeonCanMoveABand() {
        TeamLevels hard = TeamLevels.of(JsonParser.parseString("{\"wild_low\": [0, 4], \"junk\": 3, \"bad\": [1]}").getAsJsonObject());
        assertEquals(52, hard.level("wild_low", 16, 12, 20, 50));
        assertArrayEquals(new int[] {50, 54}, hard.range("wild_low", 50));
        assertArrayEquals(new int[] {56, 60}, hard.range("boss", 50), "untouched bands keep the defaults");
    }
}
