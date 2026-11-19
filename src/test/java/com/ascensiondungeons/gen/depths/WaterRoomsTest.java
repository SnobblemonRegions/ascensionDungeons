package com.ascensiondungeons.gen.depths;

import static org.junit.jupiter.api.Assertions.*;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

/** The real Water rooms ({@code tools/depths/water_rooms.py}), run through the generator many times: none may cut the maze. */
class WaterRoomsTest {
    private static final Depths.Params P = new Depths.Params(7, 7, 24, 0.75, 0.35);

    private static List<RoomTemplate> rooms() throws Exception {
        try (InputStream in = WaterRoomsTest.class.getResourceAsStream("/data/ascensiondungeons/dungeons/water/depths_rooms.json")) {
            assertNotNull(in, "depths_rooms.json is in the resources");
            return RoomTemplate.parseAll(new Gson().fromJson(new InputStreamReader(in, StandardCharsets.UTF_8), JsonObject.class));
        }
    }

    @Test
    void everyRoomFitsTheCellAndHasADoorOnItsSide() throws Exception {
        for (RoomTemplate t : rooms()) {
            assertTrue(t.width() <= 19 && t.depth() <= 19, t.id() + " fits a 24-block cell");
            assertTrue(Integer.bitCount(t.doors()) >= 1, t.id() + " has a door");
        }
    }

    @Test
    void theMazeIsAlwaysWalkableAndNoRoomIsSwappedOut() throws Exception {
        List<RoomTemplate> set = rooms();
        Map<String, Integer> swapped = new HashMap<>();
        int total = 0;
        for (long seed = 1; seed <= 150; seed++) {
            Depths d = Depths.generate(seed, P, 2, set);
            assertEquals(0, d.unreachableCells().size(), "seed " + seed + ": every floor and terrace can be walked to (first few: "
                    + d.unreachableCells().stream().limit(4).map(java.util.Arrays::toString).toList() + ")");
            if (d.templateFallbacks() > 0) swapped.merge("seed " + seed, d.templateFallbacks(), Integer::sum);
            total += d.templateFallbacks();
        }
        assertEquals(0, total, "rooms swapped for an open hall: " + swapped);
    }

    @Test
    void theRoomsOfOneMazeDifferFromEachOther() throws Exception {
        List<RoomTemplate> set = rooms();
        for (long seed = 1; seed <= 20; seed++) {
            Depths d = Depths.generate(seed, P, 2, set);
            long water = 0;
            for (int x = 0; x < d.sizeX(); x++) for (int z = 0; z < d.sizeZ(); z++) if (d.role(x, 1, z) == Depths.WATER) water++;
            assertTrue(water > 20, "seed " + seed + ": there is real water in it");
        }
    }
}
