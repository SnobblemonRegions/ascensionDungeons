package com.ascensiondungeons.outbreak;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Random;

/**
 * Things to do in a dive besides opening chests: where they go. Pure and deterministic per seed, like {@link FeaturePlanner}, whose
 * placements it keeps clear of.
 *
 * <ul>
 *   <li>MERCHANT: a hidden trader, only in some dives (a chance per dive), tucked in one of the smallest deep rooms.</li>
 *   <li>SHRINE: a clam altar; set three pearls in it and choose a safe vault or a guardian to fight.</li>
 *   <li>PEARL: the pearls the shrine wants, one per room, spread across the deep rooms.</li>
 *   <li>VALVE_TANK and VALVE: a sealed tank holding a chest, and the valves that drain it when turned in the right order. The valves
 *       share the tank's {@code group}; their {@code order} is the order to turn them (marked on each by its bands).</li>
 * </ul>
 */
public final class Attractions {
    public enum Kind { MERCHANT, SHRINE, PEARL, VALVE_TANK, VALVE }

    public record Spot(Kind kind, String room, int[] cell, int group, int order) {}

    /** merchantChance 0..1; how many shrines, pearls and valve puzzles. */
    public record Counts(double merchantChance, int shrines, int pearls, int valvePuzzles, int valvesPerPuzzle) {}

    /** Attractions keep this far from features and from each other. */
    public static final int SPACING = 5;
    /** A valve stands at least this far from its tank and from the other valves of its puzzle. */
    public static final int VALVE_GAP = 3;

    private Attractions() {}

    /** Open floor at a cell of a room: room id and cell in, true when a player could stand there. */
    @FunctionalInterface
    public interface Floor { boolean open(String room, int[] cell); }

    public static List<Spot> plan(List<FeaturePlanner.Room> rooms, String entryRoom, Counts counts, long seed, List<int[]> taken) {
        return plan(rooms, entryRoom, counts, seed, taken, null);
    }

    /**
     * @param floor where a room's floor is open. A room's cells are only a sample of its floor, so a tank needs this to see the floor
     *              round it; without it (null) only listed cells count, and a sparse room has no spot for a tank.
     */
    public static List<Spot> plan(List<FeaturePlanner.Room> rooms, String entryRoom, Counts counts, long seed, List<int[]> taken, Floor floor) {
        // java.util.Random's first outputs barely differ for neighbouring seeds, so scramble the seed first (SplitMix64): otherwise a
        // "half the dives" chance comes out the same for every dive.
        long z = seed ^ 0x4154545241435453L;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        Random rng = new Random(z ^ (z >>> 31));
        List<int[]> used = new ArrayList<>(taken);
        List<Spot> out = new ArrayList<>();
        List<FeaturePlanner.Room> deep = new ArrayList<>();
        for (FeaturePlanner.Room r : rooms) if (!r.cells().isEmpty() && !r.id().equals(entryRoom)) deep.add(r);
        if (deep.isEmpty()) return out;

        // The merchant: only sometimes, and in one of the smaller rooms, the kind a party walks past.
        if (rng.nextDouble() < counts.merchantChance()) {
            List<FeaturePlanner.Room> small = new ArrayList<>(deep);
            small.sort(Comparator.comparingInt(r -> r.cells().size()));
            List<FeaturePlanner.Room> pick = small.subList(0, Math.max(1, (small.size() + 2) / 3));
            Spot s = first(pick.get(rng.nextInt(pick.size())), Kind.MERCHANT, used, rng, 0, 0);
            if (s == null) s = anywhere(deep, Kind.MERCHANT, used, rng);
            if (s != null) out.add(s);
        }
        for (int i = 0; i < counts.shrines(); i++) {
            Spot s = anywhere(deep, Kind.SHRINE, used, rng);
            if (s != null) out.add(s);
        }
        // Pearls: one per room, in rooms taken round-robin from a shuffled list, so they spread out.
        List<FeaturePlanner.Room> order = new ArrayList<>(deep);
        java.util.Collections.shuffle(order, rng);
        for (int i = 0, placed = 0; placed < counts.pearls() && i < order.size() * 3; i++) {
            Spot s = first(order.get(i % order.size()), Kind.PEARL, used, rng, 0, 0);
            if (s != null) { out.add(s); placed++; }
        }
        // Valve puzzles: a room with room for a tank and its valves well apart.
        for (int g = 0; g < counts.valvePuzzles(); g++) {
            List<FeaturePlanner.Room> roomy = new ArrayList<>(deep);
            roomy.sort(Comparator.comparingInt((FeaturePlanner.Room r) -> r.cells().size()).reversed());
            for (FeaturePlanner.Room r : roomy) {
                List<Spot> puzzle = valvePuzzle(r, used, rng, g + 1, counts.valvesPerPuzzle(), floor);
                if (puzzle != null) { out.addAll(puzzle); break; }
            }
        }
        return out;
    }

    private static List<Spot> valvePuzzle(FeaturePlanner.Room r, List<int[]> used, Random rng, int group, int valves, Floor floor) {
        // Every cell of the room is tried once, in a seeded order: a handful of random tries missed the few good spots of a small room.
        List<int[]> order = new ArrayList<>(r.cells());
        java.util.Collections.shuffle(order, rng);
        for (int[] tank : order) {
            if (crowded(used, tank, SPACING) || !(floor == null ? interior(r, tank, 2) : interior(r.id(), floor, tank, 2))) continue;   // the tank's glass must not touch a wall or a door
            List<int[]> picked = new ArrayList<>();
            for (int[] c : r.cells()) {
                if (picked.size() == valves) break;
                if (c[1] != tank[1] || dist2(c, tank) < VALVE_GAP * VALVE_GAP || dist2(c, tank) > 81 || crowded(used, c, VALVE_GAP)) continue;
                boolean apart = true;
                for (int[] p : picked) if (dist2(p, c) < VALVE_GAP * VALVE_GAP) { apart = false; break; }
                if (apart) picked.add(c);
            }
            if (picked.size() < valves) continue;
            List<Spot> out = new ArrayList<>();
            out.add(new Spot(Kind.VALVE_TANK, r.id(), tank, group, 0));
            used.add(tank);
            List<Integer> turns = new ArrayList<>();
            for (int i = 1; i <= valves; i++) turns.add(i);
            java.util.Collections.shuffle(turns, rng);                 // the order is not where they stand
            for (int i = 0; i < valves; i++) { out.add(new Spot(Kind.VALVE, r.id(), picked.get(i), group, turns.get(i))); used.add(picked.get(i)); }
            return out;
        }
        return null;
    }

    /** Every cell within {@code reach} of {@code c} (on its level) is a cell of the room: well inside it, clear of doors and walls. */
    static boolean interior(FeaturePlanner.Room r, int[] c, int reach) {
        java.util.Set<Long> cells = new java.util.HashSet<>();
        for (int[] x : r.cells()) if (x[1] == c[1]) cells.add(((long) x[0] << 32) ^ (x[2] & 0xFFFFFFFFL));
        for (int dx = -reach; dx <= reach; dx++)
            for (int dz = -reach; dz <= reach; dz++)
                if (!cells.contains(((long) (c[0] + dx) << 32) ^ ((c[2] + dz) & 0xFFFFFFFFL))) return false;
        return true;
    }

    /** Every block within {@code reach} of {@code c} (on its level) is open floor of the room. */
    static boolean interior(String room, Floor floor, int[] c, int reach) {
        for (int dx = -reach; dx <= reach; dx++)
            for (int dz = -reach; dz <= reach; dz++)
                if (!floor.open(room, new int[] {c[0] + dx, c[1], c[2] + dz})) return false;
        return true;
    }

    private static Spot anywhere(List<FeaturePlanner.Room> rooms, Kind kind, List<int[]> used, Random rng) {
        int start = rng.nextInt(rooms.size());
        for (int i = 0; i < rooms.size(); i++) {
            Spot s = first(rooms.get((start + i) % rooms.size()), kind, used, rng, 0, 0);
            if (s != null) return s;
        }
        return null;
    }

    private static Spot first(FeaturePlanner.Room r, Kind kind, List<int[]> used, Random rng, int group, int order) {
        for (int tries = 0; tries < 24; tries++) {
            int[] c = r.cells().get(rng.nextInt(r.cells().size()));
            if (crowded(used, c, SPACING)) continue;
            used.add(c);
            return new Spot(kind, r.id(), c, group, order);
        }
        return null;
    }

    private static boolean crowded(List<int[]> used, int[] c, int gap) {
        for (int[] u : used) if (dist2(u, c) < gap * gap) return true;
        return false;
    }

    private static int dist2(int[] a, int[] b) {
        int dx = a[0] - b[0], dy = a[1] - b[1], dz = a[2] - b[2];
        return dx * dx + dy * dy + dz * dz;
    }
}
