package com.ascensiondungeons.gen.depths;

import static org.junit.jupiter.api.Assertions.*;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.util.List;
import org.junit.jupiter.api.Test;

class RoomTemplateTest {
    private static final Depths.Params P = new Depths.Params(7, 7, 24, 0.75, 0.35);

    /** A square room, open all round, with a pool in the middle: floor at y = 1, air from y = 2 to 7. */
    private static String pool(String id, String kind, int size, boolean autoLight) {
        StringBuilder floor = new StringBuilder(), air = new StringBuilder(), water = new StringBuilder();
        int lo = size / 2 - 1, hi = size / 2 + 1;
        for (int z = 0; z < size; z++) {
            StringBuilder f = new StringBuilder(), w = new StringBuilder();
            for (int x = 0; x < size; x++) {
                boolean in = x >= lo && x <= hi && z >= lo && z <= hi;
                f.append(in ? '~' : '=');
                w.append(in ? '~' : ' ');
            }
            floor.append(z > 0 ? "," : "").append('"').append(f).append('"');
            water.append(z > 0 ? "," : "").append('"').append(w).append('"');
            air.append(z > 0 ? "," : "").append('"').append(".".repeat(size)).append('"');
        }
        return "{\"id\":\"" + id + "\",\"kind\":\"" + kind + "\",\"autoLight\":" + autoLight + ",\"layers\":{\"1\":[" + floor + "],\"2\":[" + air + "],\"3\":[" + air + "],\"4\":[" + air + "],\"5\":[" + air + "],\"6\":[" + air + "]}}";
    }

    private static List<RoomTemplate> set() {
        JsonObject root = JsonParser.parseString("{\"rooms\":[" + pool("entry", "ENTRANCE", 13, true) + "," + pool("lock", "VAULT", 11, true) + "," + pool("cistern", "HALL", 15, true) + "," + pool("sump", "HALL", 17, true) + "]}").getAsJsonObject();
        return RoomTemplate.parseAll(root);
    }

    @Test
    void aPlanParsesAndKeepsItsMarkers() {
        JsonObject o = JsonParser.parseString("{\"id\":\"t\",\"layers\":{\"2\":[\"c.#\",\"s..\"]}}").getAsJsonObject();
        RoomTemplate t = RoomTemplate.parse(o);
        assertEquals(3, t.width());
        assertEquals(2, t.depth());
        assertEquals(Depths.WALL, t.at(2, 2, 0));
        assertEquals(RoomTemplate.KEEP, t.at(0, 3, 0));
        assertEquals(1, t.chests().size());
        assertArrayEquals(new int[] {0, 2, 0}, t.chests().get(0));
        assertArrayEquals(new int[] {0, 2, 1}, t.spawns().get(0));
    }

    @Test
    void fourQuarterTurnsGiveTheRoomBack() {
        JsonObject o = JsonParser.parseString("{\"id\":\"t\",\"layers\":{\"2\":[\"c.#.\",\"s...\"],\"3\":[\"~...\",\"....\"]}}").getAsJsonObject();
        RoomTemplate t = RoomTemplate.parse(o), turned = t.rotated(1);
        assertEquals(2, turned.width());
        assertEquals(4, turned.depth());
        // The chest in the north-west corner is now in the north-east corner.
        assertArrayEquals(new int[] {1, 2, 0}, turned.chests().get(0));
        RoomTemplate back = t.rotated(4);
        for (int y = 0; y < Depths.HEIGHT; y++) for (int z = 0; z < t.depth(); z++) for (int x = 0; x < t.width(); x++) assertEquals(t.at(x, y, z), back.at(x, y, z));
        assertArrayEquals(t.chests().get(0), back.chests().get(0));
    }

    @Test
    void badPlansAreRefused() {
        assertThrows(IllegalArgumentException.class, () -> RoomTemplate.parse(JsonParser.parseString("{\"id\":\"t\",\"layers\":{\"2\":[\"..\",\"...\"]}}").getAsJsonObject()));
        assertThrows(IllegalArgumentException.class, () -> RoomTemplate.parse(JsonParser.parseString("{\"id\":\"t\",\"layers\":{\"2\":[\"x\"]}}").getAsJsonObject()));
        assertThrows(IllegalArgumentException.class, () -> RoomTemplate.parse(JsonParser.parseString("{\"id\":\"t\",\"layers\":{\"12\":[\".\"]}}").getAsJsonObject()));
        assertThrows(IllegalArgumentException.class, () -> RoomTemplate.parse(JsonParser.parseString("{\"id\":\"t\",\"kind\":\"RING\",\"layers\":{\"2\":[\".\"]}}").getAsJsonObject()));
    }

    @Test
    void templateRoomsAreUsedAndEveryRoomCanStillBeReached() {
        for (long seed = 1; seed <= 25; seed++) {
            Depths d = Depths.generate(seed, P, 2, set());
            int[] w = d.walkability();
            assertEquals(w[0], w[1], "seed " + seed + ": every standing cell is reachable");
            assertEquals(0, d.templateFallbacks(), "seed " + seed + ": no sound template is swapped out");
            boolean water = false;
            for (int x = 0; x < d.sizeX() && !water; x++) for (int z = 0; z < d.sizeZ() && !water; z++) water = d.role(x, 1, z) == Depths.WATER;
            assertTrue(water, "seed " + seed + ": a pool was stamped");
        }
    }

    @Test
    void theSeedDecidesTheLayoutAndTemplatesVaryTheRooms() {
        Depths a = Depths.generate(7, P, 2, set()), b = Depths.generate(7, P, 2, set());
        for (int x = 0; x < a.sizeX(); x++) for (int z = 0; z < a.sizeZ(); z++) for (int y = 0; y < Depths.HEIGHT; y++) assertEquals(a.role(x, y, z), b.role(x, y, z));
        // The entrance is always the entrance template, and a dead end is the vault one when it is chosen as a vault.
        assertEquals(Depths.Kind.ENTRANCE, a.rooms().stream().filter(r -> r.depth() == 0).findFirst().orElseThrow().kind());
        // With four templates for ordinary rooms, no two rooms in a row should all be the same: usage spreads them.
        long distinct = a.rooms().stream().map(r -> r.kind() + ":" + r.cells().size()).distinct().count();
        assertTrue(distinct > 2, "rooms differ from each other");
    }

    @Test
    void noTemplatesLeavesTheOldMazeAlone() {
        Depths with = Depths.generate(11, P, 2, List.of()), without = Depths.generate(11, P, 2);
        for (int x = 0; x < with.sizeX(); x++) for (int z = 0; z < with.sizeZ(); z++) for (int y = 0; y < Depths.HEIGHT; y++) assertEquals(with.role(x, y, z), without.role(x, y, z));
    }

    @Test
    void waterIsNotSomethingToStandOn() {
        // A room whose whole floor is water has nowhere to stand; the generator must notice and replace it with an open hall.
        String lake = pool("lake", "HALL", 15, true).replace("=", "~");
        JsonObject root = JsonParser.parseString("{\"rooms\":[" + lake + "]}").getAsJsonObject();
        int swapped = 0;
        for (long seed = 1; seed <= 10; seed++) {
            Depths d = Depths.generate(seed, P, 2, RoomTemplate.parseAll(root));
            int[] w = d.walkability();
            assertEquals(w[0], w[1], "seed " + seed);
            assertTrue(w[0] > 0);
            swapped += d.templateFallbacks();
        }
        assertTrue(swapped > 0, "the unwalkable rooms were noticed and replaced");
    }
}
