package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class AttractionsTest {
    /** A grid of rooms, each a 12 x 12 floor of cells, rooms 30 apart; room 0 is the entry. */
    private static List<FeaturePlanner.Room> rooms(int n) {
        List<FeaturePlanner.Room> out = new ArrayList<>();
        for (int r = 0; r < n; r++) {
            List<int[]> cells = new ArrayList<>();
            for (int x = 0; x < 12; x++) for (int z = 0; z < 12 + (r % 3) * 6; z++) cells.add(new int[] {r * 30 + x, 64, z});
            out.add(new FeaturePlanner.Room("R" + r, cells, 1));
        }
        return out;
    }

    private static final Attractions.Counts ALL = new Attractions.Counts(1.0, 1, 5, 1, 3);

    @Test
    void everythingIsPlacedAwayFromTheEntryRoomTheFeaturesAndEachOther() {
        List<int[]> taken = List.of(new int[] {35, 64, 5}, new int[] {65, 64, 6});
        List<Attractions.Spot> plan = Attractions.plan(rooms(8), "R0", ALL, 42, taken);
        assertEquals(1, plan.stream().filter(s -> s.kind() == Attractions.Kind.MERCHANT).count());
        assertEquals(1, plan.stream().filter(s -> s.kind() == Attractions.Kind.SHRINE).count());
        assertEquals(5, plan.stream().filter(s -> s.kind() == Attractions.Kind.PEARL).count());
        assertEquals(1, plan.stream().filter(s -> s.kind() == Attractions.Kind.VALVE_TANK).count());
        assertEquals(3, plan.stream().filter(s -> s.kind() == Attractions.Kind.VALVE).count());
        for (Attractions.Spot s : plan) {
            assertNotEquals("R0", s.room(), s.kind() + " in the entry room");
            for (int[] t : taken) assertTrue(d2(s.cell(), t) >= Attractions.VALVE_GAP * Attractions.VALVE_GAP, s.kind() + " on top of a feature");
        }
        for (int i = 0; i < plan.size(); i++)
            for (int j = i + 1; j < plan.size(); j++) assertFalse(java.util.Arrays.equals(plan.get(i).cell(), plan.get(j).cell()), "two attractions on one spot");
    }

    @Test
    void aValvePuzzleKeepsItsValvesInItsTanksRoomAndTheirOrderIsOneToThree() {
        List<Attractions.Spot> plan = Attractions.plan(rooms(8), "R0", ALL, 7, List.of());
        Attractions.Spot tank = plan.stream().filter(s -> s.kind() == Attractions.Kind.VALVE_TANK).findFirst().orElseThrow();
        List<Integer> orders = new ArrayList<>();
        for (Attractions.Spot v : plan) {
            if (v.kind() != Attractions.Kind.VALVE) continue;
            assertEquals(tank.room(), v.room());
            assertEquals(tank.group(), v.group());
            assertTrue(d2(v.cell(), tank.cell()) >= Attractions.VALVE_GAP * Attractions.VALVE_GAP, "valve against its tank");
            orders.add(v.order());
        }
        orders.sort(null);
        assertEquals(List.of(1, 2, 3), orders);
    }

    @Test
    void theMerchantOnlyComesSometimesAndThePlanIsTheSameForTheSameSeed() {
        int seen = 0;
        for (long seed = 0; seed < 200; seed++) {
            var c = new Attractions.Counts(0.5, 0, 0, 0, 0);
            if (!Attractions.plan(rooms(6), "R0", c, seed, List.of()).isEmpty()) seen++;
        }
        assertTrue(seen > 60 && seen < 140, "about half the dives have a merchant: " + seen + " of 200");
        var a = Attractions.plan(rooms(8), "R0", ALL, 99, List.of());
        var b = Attractions.plan(rooms(8), "R0", ALL, 99, List.of());
        assertEquals(a.size(), b.size());
        for (int i = 0; i < a.size(); i++) assertArrayEquals(a.get(i).cell(), b.get(i).cell());
    }

    @Test
    void essenceIsWorthMoreFromStrongerPokemonAndCannotBeOverspent() {
        assertEquals(1, Essence.worth(5, false));
        assertEquals(4, Essence.worth(35, false));
        assertEquals(8, Essence.worth(35, true));
        Essence e = new Essence();
        UUID p = UUID.randomUUID();
        e.add(p, 5);
        assertFalse(e.spend(p, 6), "not enough");
        assertEquals(5, e.balance(p));
        assertTrue(e.spend(p, 5));
        assertEquals(0, e.balance(p));
        e.add(p, 3);
        e.clear();
        assertEquals(0, e.balance(p), "gone when the dive ends");
        assertEquals("Water Essence", Essence.name("water"));
    }

    @Test
    void aTankStandsWellInsideItsRoomSoItsGlassNeverTouchesAWallOrADoor() {
        int tanks = 0;
        for (long seed = 0; seed < 60; seed++) {
            List<FeaturePlanner.Room> rooms = rooms(6);
            for (Attractions.Spot s : Attractions.plan(rooms, "R0", ALL, seed, List.of())) {
                if (s.kind() != Attractions.Kind.VALVE_TANK) continue;
                tanks++;
                FeaturePlanner.Room room = rooms.stream().filter(r -> r.id().equals(s.room())).findFirst().orElseThrow();
                assertTrue(Attractions.interior(room, s.cell(), 2), "tank at " + java.util.Arrays.toString(s.cell()) + " seed " + seed);
            }
        }
        assertTrue(tanks > 50, "tanks still find a place: " + tanks + " in 60 dives");
        FeaturePlanner.Room room = rooms(1).get(0);
        assertFalse(Attractions.interior(room, new int[] {1, 64, 5}, 2), "one from the edge is too close");
        assertTrue(Attractions.interior(room, new int[] {2, 64, 5}, 2));
    }

    /** The world round {@link #rooms}: each room's floor cells open three high from y 64, solid rock in a box round them, void beyond. */
    private static Attractions.Walls rock(List<FeaturePlanner.Room> rooms) {
        java.util.Set<String> open = new java.util.HashSet<>();
        for (FeaturePlanner.Room r : rooms)
            for (int[] c : r.cells()) for (int up = 0; up < 3; up++) open.add(c[0] + "," + (c[1] + up) + "," + c[2]);
        return (x, y, z) -> x >= -10 && x <= 260 && z >= -10 && z <= 40 && y >= 60 && y <= 70 && !open.contains(x + "," + y + "," + z);
    }

    @Test
    void theMerchantHidesInANookBehindAHatchCarvedIntoSolidWall() {
        int hidden = 0;
        for (long seed = 0; seed < 40; seed++) {
            List<FeaturePlanner.Room> rooms = rooms(8);
            Attractions.Walls walls = rock(rooms);
            for (Attractions.Spot s : Attractions.plan(rooms, "R0", ALL, seed, List.of(), null, walls)) {
                if (s.kind() != Attractions.Kind.MERCHANT) continue;
                hidden++;
                int f = s.order();
                assertTrue(f >= 1 && f <= 4, "a hideaway has a facing");
                assertTrue(Attractions.fits(s.cell(), f, walls));
                assertFalse(walls.solid(s.cell()[0], s.cell()[1], s.cell()[2]), "the player stands in the open in front of it");
                int[] h = Attractions.hatch(s.cell(), f), d = Attractions.into(f);
                assertArrayEquals(new int[] {s.cell()[0] + d[0], s.cell()[1] + 1, s.cell()[2] + d[2]}, h, "the hatch is in the wall face, head high");
                assertTrue(walls.solid(h[0], h[1], h[2]), "the hatch replaces wall");
                for (int[] b : Attractions.nook(s.cell(), f)) assertTrue(walls.solid(b[0], b[1], b[2]), "the nook is carved from rock");
                int[] m = Attractions.nookCentre(s.cell(), f);
                assertTrue(Attractions.nook(s.cell(), f).stream().anyMatch(b -> java.util.Arrays.equals(b, m)), "the merchant stands in the nook");
            }
        }
        assertEquals(40, hidden, "every dive with a merchant finds a wall to hide it in");
    }

    @Test
    void withNoSolidWallAnywhereThereIsNoMerchantRatherThanOneStandingAround() {
        for (Attractions.Spot s : Attractions.plan(rooms(8), "R0", ALL, 5, List.of(), null, (x, y, z) -> false))
            assertNotEquals(Attractions.Kind.MERCHANT, s.kind());
    }

    @Test
    void aHideawayDoesNotFitWhereItWouldBreakIntoAnotherSpace() {
        List<FeaturePlanner.Room> rooms = rooms(1);
        Attractions.Walls walls = rock(rooms);
        int[] edge = {0, 64, 5};                                          // west edge of room 0: rock to the west
        assertTrue(Attractions.fits(edge, 3, walls));
        assertFalse(Attractions.fits(edge, 4, walls), "east is the room itself");
        Attractions.Walls pocket = (x, y, z) -> walls.solid(x, y, z) && !(x == -4 && y == 66 && z == 5);   // an air pocket in its shell
        assertFalse(Attractions.fits(edge, 3, pocket), "its shell must be whole");
    }

    private static int d2(int[] a, int[] b) { int x = a[0] - b[0], y = a[1] - b[1], z = a[2] - b[2]; return x * x + y * y + z * z; }
}
