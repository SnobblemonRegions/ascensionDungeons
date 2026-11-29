package com.ascensiondungeons.outbreak;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Map;

/**
 * Enemy levels that follow the party's Pokémon instead of fixed numbers. Pure, so it is tested without a server.
 *
 * <p>A player's <b>team level</b> is the average of their three strongest Pokémon; a dive uses the highest of its players' (a strong
 * player is never made easier by a weak friend), and it only rises during the dive, so swapping in a weak team after entering never
 * softens the enemies. Each pool is a band around that level: the dungeon's pools keep which species appear and where each sits in its
 * pool's range, and that place is laid over the band. The dive's own bonuses (deeper bands, the Outbreak stage, a gatekeeper's growth)
 * are added after this, as before.
 */
public final class TeamLevels {
    /** The band each pool takes around the team level, as {low, high} offsets. A dungeon can override any of them. */
    public static final Map<String, int[]> DEFAULT_BANDS = Map.of(
            "wild_low", new int[] {-6, -2},
            "wild_mid", new int[] {-2, 3},
            "trial", new int[] {1, 5},
            "boss", new int[] {6, 10});
    /** Never below this, so a team of level-1 Pokémon still meets something that can fight. */
    public static final int FLOOR = 5;
    public static final int CAP = 100;

    private final Map<String, int[]> bands;

    public TeamLevels(Map<String, int[]> bands) { this.bands = Map.copyOf(bands); }

    /** The defaults with a dungeon's {@code teamLevels} object laid over them: {"wild_low": [-6, -2], ...}. Malformed entries are ignored. */
    public static TeamLevels of(JsonObject overrides) {
        Map<String, int[]> b = new HashMap<>(DEFAULT_BANDS);
        if (overrides != null) {
            for (Map.Entry<String, JsonElement> e : overrides.entrySet()) {
                if (!e.getValue().isJsonArray()) continue;
                JsonArray a = e.getValue().getAsJsonArray();
                if (a.size() != 2 || !a.get(0).isJsonPrimitive() || !a.get(1).isJsonPrimitive()) continue;
                int lo = a.get(0).getAsInt(), hi = a.get(1).getAsInt();
                b.put(e.getKey(), new int[] {Math.min(lo, hi), Math.max(lo, hi)});
            }
        }
        return new TeamLevels(b);
    }

    /** One player's team level: the average of their three strongest Pokémon (fewer if they carry fewer); 0 with none. */
    public static int teamLevel(int[] levels) {
        if (levels == null || levels.length == 0) return 0;
        int[] sorted = levels.clone();
        Arrays.sort(sorted);
        int n = Math.min(3, sorted.length), sum = 0;
        for (int i = 0; i < n; i++) sum += sorted[sorted.length - 1 - i];
        return Math.round(sum / (float) n);
    }

    /** True when this pool is scaled (it has a band). Pools without one keep their authored levels. */
    public boolean scales(String pool) { return pool != null && bands.containsKey(pool); }

    /**
     * The level for an enemy whose authored roll was {@code rolled} in a pool spanning {@code poolMin..poolMax}, for a party whose team
     * level is {@code team}. Pools without a band, or no team level yet, keep the authored roll.
     */
    public int level(String pool, int rolled, int poolMin, int poolMax, int team) {
        int[] band = bands.get(pool);
        if (band == null || team <= 0) return rolled;
        double t = poolMax > poolMin ? (rolled - poolMin) / (double) (poolMax - poolMin) : 0.5;
        t = Math.max(0, Math.min(1, t));
        int lvl = (int) Math.round(team + band[0] + t * (band[1] - band[0]));
        return Math.max(FLOOR, Math.min(CAP, lvl));
    }

    /** The lowest and highest level a pool gives a team of this level, for the picker. */
    public int[] range(String pool, int team) {
        int[] band = bands.get(pool);
        if (band == null) return null;
        return new int[] {Math.max(FLOOR, Math.min(CAP, team + band[0])), Math.max(FLOOR, Math.min(CAP, team + band[1]))};
    }
}
