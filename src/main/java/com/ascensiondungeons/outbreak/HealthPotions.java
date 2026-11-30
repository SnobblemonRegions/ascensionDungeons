package com.ascensiondungeons.outbreak;

import java.util.Random;

/**
 * The trainer's health potions found in dive chests. Pure rules: which strength a chest of a given rarity gives, and what each does.
 * Inside a dive a player has 40 health (see {@code DiveHealth}), so the strengths are sized against that: a Minor potion is a fifth of
 * it, a Greater one more than half, then keeps healing.
 *
 * <p>They are plain potions drunk by the player (1.6 s, so drinking in a crowd is a risk) and they heal the trainer, never Pokémon.
 * Like everything bought with essence they are dive-only: gone when the dive ends, so dives can't be farmed for potions to use outside.
 */
public final class HealthPotions {
    private HealthPotions() {}

    /**
     * One strength. {@code healAmplifier} is the amplifier of the instant-healing effect, which heals 4 &lt;&lt; amplifier;
     * {@code regenSeconds} of Regeneration II follow it (0 for none).
     */
    public enum Strength {
        MINOR("Minor Health Potion", 0xF0646E, 1, 0),
        STANDARD("Health Potion", 0xD02A3C, 2, 0),
        GREATER("Greater Health Potion", 0xE8A93A, 2, 8);

        public final String label;
        public final int colour;
        public final int healAmplifier;
        public final int regenSeconds;

        Strength(String label, int colour, int healAmplifier, int regenSeconds) {
            this.label = label;
            this.colour = colour;
            this.healAmplifier = healAmplifier;
            this.regenSeconds = regenSeconds;
        }

        /** Health restored at once. */
        public int instantHeal() { return 4 << healAmplifier; }

        /** Regeneration II heals one health every 25 ticks. */
        public int regenHeal() { return regenSeconds * 20 / 25; }
    }

    /** A chest's potions: which strength and how many. */
    public record Roll(Strength strength, int count) {}

    /**
     * What a chest of this rarity holds for one player, or null for none. Common 35% a Minor; Uncommon 50%, mostly Minor; Rare 65%,
     * a Health potion or now and then a Greater; Epic always two Greater.
     */
    public static Roll roll(ChestRarity rarity, Random rng) {
        return switch (rarity) {
            case COMMON -> rng.nextInt(100) < 35 ? new Roll(Strength.MINOR, 1) : null;
            case UNCOMMON -> rng.nextInt(100) < 50 ? new Roll(rng.nextInt(100) < 70 ? Strength.MINOR : Strength.STANDARD, 1) : null;
            case RARE -> rng.nextInt(100) < 65 ? new Roll(rng.nextInt(100) < 60 ? Strength.STANDARD : Strength.GREATER, 1) : null;
            case EPIC -> new Roll(Strength.GREATER, 2);
        };
    }

    /** The tooltip line saying what it does, in hearts (two health to a heart). */
    public static String effectLine(Strength s) {
        String now = hearts(s.instantHeal()) + " at once";
        return s.regenSeconds == 0 ? "Heals " + now : "Heals " + now + ", then " + hearts(s.regenHeal()) + " over " + s.regenSeconds + " s";
    }

    private static String hearts(int health) {
        return health % 2 == 0 ? (health / 2) + (health == 2 ? " heart" : " hearts") : (health / 2.0) + " hearts";
    }
}
