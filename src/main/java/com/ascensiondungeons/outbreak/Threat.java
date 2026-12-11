package com.ascensiondungeons.outbreak;

import java.util.Random;

/**
 * A dive's Threat, 0 to 7, chosen by the party's leader: how strong its enemies are and how good its loot is. It replaced the old
 * Casual/Normal/Hard/Nightmare choice. Threat N (1-7) matches AscensionLib's {@code threat_N} band, whose rarity mix the enemies are
 * rated at; Threat 0 is no threat at all: plain enemies, poor loot. Pure, so it is tested without a server.
 *
 * <ul>
 *   <li>Enemy level: {@link #baseLevel} is 30 + 10 per Threat, so Threat 7 fights at level 100. The pools' spread and the deeper
 *       bands still add a little on top.</li>
 *   <li>Tactics: {@link #tactics} maps Threat to the old difficulty profiles (0-1 Casual, 2-3 Normal, 4-5 Hard, 6-7 Nightmare).</li>
 *   <li>Loot: {@link #chest} moves a planned chest's rarity down at low Threat and up at high, with Threat 3 as planned; Threat 0
 *       leaves almost everything Common and never an Epic. Pokémon finds start at Threat 1 ({@link #findsPokemon}).</li>
 *   <li>AscensionLib: the zone tier and payout tier are 1 + Threat ({@link #zoneTier}).</li>
 * </ul>
 */
public final class Threat {
    public static final int MIN = 0, MAX = 7;

    private Threat() {}

    /** A Threat in range: anything outside clamps to 0..7. */
    public static int clamp(int threat) { return Math.max(MIN, Math.min(MAX, threat)); }

    /** The enemies' base level: 30 at Threat 0, 10 more per Threat, 100 at Threat 7. */
    public static int baseLevel(int threat) { return 30 + 10 * clamp(threat); }

    /** The enemy tactics profile for a Threat. */
    public static Tactics.Difficulty tactics(int threat) {
        int t = clamp(threat);
        return t <= 1 ? Tactics.Difficulty.CASUAL : t <= 3 ? Tactics.Difficulty.NORMAL : t <= 5 ? Tactics.Difficulty.HARD : Tactics.Difficulty.NIGHTMARE;
    }

    /** AscensionLib's band for the enemies ({@code threat_N}), or 0 at Threat 0, where they are plain. */
    public static int band(int threat) { return clamp(threat); }

    /** The AscensionLib zone and payout tier: 1 at Threat 0 (the ordinary one) up to 8. */
    public static int zoneTier(int threat) { return 1 + clamp(threat); }

    /** Pokémon finds in chests: never at Threat 0. */
    public static boolean findsPokemon(int threat) { return clamp(threat) >= 1; }

    /** How many rarity steps a chest moves, on average, at a Threat: -1.8 at 0, none at 3, +2.4 at 7. */
    static double meanShift(int threat) { return (clamp(threat) - 3) * 0.6; }

    /**
     * A planned chest's rarity at this Threat. The shift is the whole part of {@link #meanShift} plus one more step at the chance of
     * its fraction, so the average is exact. Threat 0 never leaves an Epic. Seeded by the caller, so a chest is the same every time.
     */
    public static ChestRarity chest(ChestRarity planned, int threat, Random rng) {
        double mean = meanShift(threat);
        int whole = (int) Math.floor(mean);
        int shift = whole + (rng.nextDouble() < mean - whole ? 1 : 0);
        int r = Math.max(0, Math.min(ChestRarity.values().length - 1, planned.ordinal() + shift));
        if (clamp(threat) == 0 && r == ChestRarity.EPIC.ordinal()) r = ChestRarity.RARE.ordinal();
        return ChestRarity.values()[r];
    }

    /** "Threat 4", or "No threat" for 0. */
    public static String label(int threat) { return clamp(threat) == 0 ? "No threat" : "Threat " + clamp(threat); }

    /** A Roman numeral for a compact label ("IV"), or "0". */
    public static String numeral(int threat) {
        return new String[] {"0", "I", "II", "III", "IV", "V", "VI", "VII"}[clamp(threat)];
    }
}
