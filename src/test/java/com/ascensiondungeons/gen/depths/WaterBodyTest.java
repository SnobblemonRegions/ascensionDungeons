package com.ascensiondungeons.gen.depths;

import static org.junit.jupiter.api.Assertions.*;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

/**
 * A creature three wide and six tall (the largest in the dungeons' pools) must be able to cross every Water room from any door to
 * any other, since the maze joins rooms through each other. Each room is tested alone, with a short corridor outside each door.
 */
class WaterBodyTest {
    private static final int[][] SIDE = {{0, -1}, {1, 0}, {0, 1}, {-1, 0}};      // N, E, S, W as (dx, dz)

    private static List<RoomTemplate> rooms() throws Exception {
        try (InputStream in = WaterBodyTest.class.getResourceAsStream("/data/ascensiondungeons/dungeons/water/depths_rooms.json")) {
            return RoomTemplate.parseAll(new Gson().fromJson(new InputStreamReader(in, StandardCharsets.UTF_8), JsonObject.class));
        }
    }

    /** The room at {@code (0, 0)} with five-wide, six-high corridors running out of each door for ten blocks. */
    private static BigBody.Space space(RoomTemplate t) {
        int cx = t.width() / 2, cz = t.depth() / 2;
        return (x, y, z) -> {
            if (y < 0 || y >= Depths.HEIGHT) return false;
            if (x >= 0 && x < t.width() && z >= 0 && z < t.depth()) {
                byte r = t.at(x, y, z);
                return r == Depths.AIR || r == Depths.LIGHT;
            }
            if (y < Depths.STAND || y > Depths.STAND + 5) return false;
            for (int s = 0; s < 4; s++) {
                if ((t.doors() & (1 << s)) == 0) continue;
                boolean ns = s % 2 == 0;
                int along = ns ? (s == 0 ? -z - 1 : z - t.depth()) : (s == 1 ? x - t.width() : -x - 1);
                int across = ns ? Math.abs(x - cx) : Math.abs(z - cz);
                if (along >= 0 && along < 10 && across <= 2 && (ns ? x >= 0 && x < t.width() : z >= 0 && z < t.depth())) return true;
            }
            return false;
        };
    }

    /** The standing cell a little way out in a door's corridor. */
    private static int[] mouth(RoomTemplate t, int side) {
        int cx = t.width() / 2, cz = t.depth() / 2;
        return switch (side) {
            case 0 -> new int[] {cx, Depths.STAND, -4};
            case 1 -> new int[] {t.width() + 3, Depths.STAND, cz};
            case 2 -> new int[] {cx, Depths.STAND, t.depth() + 3};
            default -> new int[] {-4, Depths.STAND, cz};
        };
    }

    @Test
    void aBigBodyCanCrossEveryRoomFromAnyDoorToAnother() throws Exception {
        List<String> blocked = new ArrayList<>();
        for (RoomTemplate t : rooms()) {
            BigBody.Space space = space(t);
            for (int a = 0; a < 4; a++)
                for (int b = a + 1; b < 4; b++) {
                    if ((t.doors() & (1 << a)) == 0 || (t.doors() & (1 << b)) == 0) continue;
                    int[] to = mouth(t, b);
                    int steps = BigBody.walk(space, mouth(t, a), at -> Math.abs(at[0] - to[0]) <= 1 && Math.abs(at[2] - to[2]) <= 1, 6);
                    if (steps < 0) blocked.add(t.id() + ": " + "NESW".charAt(a) + " to " + "NESW".charAt(b));
                }
        }
        assertTrue(blocked.isEmpty(), "a three-wide, six-tall body cannot cross: " + blocked);
    }
}
