package com.ascensiondungeons.outbreak;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Dungeon essence: what a wild Pokémon of the dungeon leaves when a player or their Pokémon defeats it, spent at the dungeon's hidden
 * merchant. It belongs to one dive only (the owner's call, 2026-11-18): never banked, never carried out, gone when the dive ends.
 * Named for the dungeon's type ("Water Essence").
 */
public final class Essence {
    private final Map<UUID, Integer> held = new HashMap<>();

    /** What a defeated Pokémon of this level is worth: 1, plus 1 for every 10 levels, doubled for an elite (an Alpha or a guardian). */
    public static int worth(int level, boolean elite) {
        int base = 1 + Math.max(0, level) / 10;
        return elite ? base * 2 : base;
    }

    public int add(UUID player, int amount) {
        if (amount <= 0) return balance(player);
        return held.merge(player, amount, Integer::sum);
    }

    public int balance(UUID player) { return held.getOrDefault(player, 0); }

    /** Takes {@code cost} if the player has it; false (and nothing taken) otherwise. */
    public boolean spend(UUID player, int cost) {
        int have = balance(player);
        if (cost < 0 || have < cost) return false;
        held.put(player, have - cost);
        return true;
    }

    /** The dive is over: all essence is gone. */
    public void clear() { held.clear(); }

    /** "Water Essence" for "water"; "Essence" with no type. */
    public static String name(String type) {
        if (type == null || type.isBlank()) return "Essence";
        return Character.toUpperCase(type.charAt(0)) + type.substring(1) + " Essence";
    }
}
