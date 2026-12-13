package com.ascensiondungeons.run;

/**
 * The games' damage formula, as CobbleStrike uses it between Pokémon (its DamageModel.againstPokemon): the attacker's level and
 * Attack against the defender's Defense, so a level 50 enemy barely scratches a level 100 Pokémon. With CobbleStrike installed the
 * players' Pokémon hit enemies with this formula; dive enemies use it on the players' Pokémon too, so both sides are reckoned alike.
 */
public final class PokemonDamage {
    private PokemonDamage() {}

    /**
     * One hit, before the dive's own multipliers (elite, affixes, enemyDamageMultiplier).
     *
     * @param level    the attacker's level
     * @param power    the move's power (a plain hit's 40)
     * @param attack   the attacker's Attack (physical) or Special Attack
     * @param defense  the defender's Defense (physical) or Special Defense
     * @param stab     the move matches one of the attacker's types
     * @param eff      the type chart multiplier; 0 deals nothing
     * @param roll     the games' random roll, 0.85 to 1
     * @return the damage, at least 1 unless the type chart says 0
     */
    public static double hit(int level, double power, double attack, double defense, boolean stab, double eff, double roll) {
        if (eff <= 0 || power <= 0) return 0;
        double atk = Math.max(1, attack), def = Math.max(1, defense);
        double base = (2.0 * Math.max(1, level) / 5.0 + 2.0) * power * atk / def / 50.0 + 2.0;
        return Math.max(1.0, base * (stab ? 1.5 : 1.0) * eff * Math.max(0.85, Math.min(1.0, roll)));
    }

    /**
     * How much of an enemy hit a player's Pokémon takes, by its level: {@code atLevelOne} at level 1, rising in a straight line to all
     * of it at level 100. A level 100 Pokémon is unchanged; a level 35 one takes about two thirds with the default 0.5.
     */
    public static double defenderScale(int level, double atLevelOne) {
        double floor = Math.max(0, Math.min(1, atLevelOne));
        double t = (Math.max(1, Math.min(100, level)) - 1) / 99.0;
        return floor + (1 - floor) * t;
    }

    /**
     * Whether a hit downs a player's Pokémon: it empties the health bar, or leaves less of it than one real HP. Cobblemon rounds real HP
     * down, so a bar of 0.1 out of 23 is 0 of 90 HP: fainted for good, with the dive never told and no recovery started.
     */
    public static boolean downs(double health, double amount, double maxHealth, int maxHp) {
        return amount >= health || (health - amount) * maxHp / maxHealth < 1;
    }

    /** A hit held to {@code capPercent} of the defender's full health, so a healthy Pokémon outlasts any one hit; 100 = not held. */
    public static double capped(double damage, double maxHealth, double capPercent) {
        return capPercent >= 100 ? damage : Math.min(damage, maxHealth * capPercent / 100.0);
    }

    /**
     * A boss hit on a player, held so that it lands for at most {@code capPercent} of their full health. The game multiplies a
     * creature's hit on a player after this ({@code difficultyFactor}: 1.5 on Hard), so the hit is held that much lower; 100 = not held.
     */
    public static double bossHitOnPlayer(double damage, double maxHealth, double capPercent, double difficultyFactor) {
        return capped(damage, maxHealth / Math.max(1, difficultyFactor), capPercent);
    }

    /** Real HP after a step of healing, and the fraction of a point still owed to the next step. */
    public record Healed(int hp, double carry) { }

    /**
     * A Pokémon's real HP after {@code seconds} of healing at {@code percentPerSecond} of its maximum, never above it. The fraction
     * below a whole point is carried, not rounded: rounding up each step healed small Pokémon at twice the rate.
     */
    public static Healed regen(int hp, double carry, int max, double percentPerSecond, double seconds) {
        if (hp >= max || percentPerSecond <= 0 || seconds <= 0) return new Healed(Math.min(hp, Math.max(0, max)), 0);
        double exact = hp + carry + max * percentPerSecond / 100.0 * seconds;
        if (exact >= max) return new Healed(max, 0);
        int whole = (int) Math.floor(exact + 1e-9);
        return new Healed(whole, Math.max(0, exact - whole));
    }
}
