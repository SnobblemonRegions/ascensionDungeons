package com.ascensiondungeons.outbreak;

import java.util.List;

/**
 * Which resource-pack model a dungeon chest shows. The numbers are custom-model-data values on the display item
 * ({@code minecraft:popped_chorus_fruit}); {@code tools/outbreak/make_chest_pack.py} builds the pack that maps them, and
 * {@code ChestLookTest} fails if the two drift apart.
 *
 * <p>There is a generic set of eleven models (9101..9114) and, for each dungeon type that has designed chests of its own, a block of
 * {@link #TYPE_BLOCK} numbers starting at {@code TYPE_BASE + TYPE_BLOCK * index}, laid out by {@link #slot}. A type with no set
 * of its own keeps the generic chests.
 */
public final class ChestLook {
    public static final String DISPLAY_ITEM = "minecraft:popped_chorus_fruit";
    public static final int TIMER_SEALED = 9105, TIMER_OPEN = 9106, STRONGBOX = 9107, OUTBREAK_BASE = 9111;
    /** First number of the per-type blocks, and how many numbers each type is given (eleven are used; the rest are spare). */
    public static final int TYPE_BASE = 9200, TYPE_BLOCK = 20, SLOTS = 11;
    /**
     * The dungeon types that have chests of their own, in the order that fixes their number blocks. Only ever append: a type's
     * position is part of the resource pack, so moving one would change what every existing chest looks like.
     */
    public static final List<String> TYPES = List.of("water");

    private ChestLook() {}

    /**
     * @param kind   the feature
     * @param rarity the rarity it currently shows (an outbreak chest's grows over the run)
     * @param sealed a timer chest that has not unsealed yet
     * @return the model id, or 0 for a feature with no chest model (altars, the portal)
     */
    public static int model(FeaturePlanner.Kind kind, ChestRarity rarity, boolean sealed) {
        return switch (kind) {
            case CHEST -> rarity.modelId();
            case OUTBREAK_CHEST -> OUTBREAK_BASE + rarity.ordinal();
            case TIMER_CHEST -> sealed ? TIMER_SEALED : TIMER_OPEN;
            case STRONGBOX -> STRONGBOX;
            case NEST_CHEST, HOARD -> sealed ? TIMER_SEALED : rarity.modelId();
            case ALTAR, PORTAL, DESCENT, RETURN, NEST -> 0;
        };
    }

    /** As {@link #model(FeaturePlanner.Kind, ChestRarity, boolean)}, but the dungeon type's own chest when it has one. */
    public static int model(String type, FeaturePlanner.Kind kind, ChestRarity rarity, boolean sealed) {
        int generic = model(kind, rarity, sealed);
        int index = type == null ? -1 : TYPES.indexOf(type);
        if (generic == 0 || index < 0) return generic;
        return TYPE_BASE + TYPE_BLOCK * index + slot(kind, rarity, sealed);
    }

    /**
     * Dungeon types with a themed chest screen, in the order that fixes their glyphs (U+E000 + index in the pack's
     * {@code ascensiondungeons:chest_gui} font, written by {@code tools/outbreak/chest_gui.py}). Only ever append.
     */
    public static final List<String> SCREEN_TYPES = List.of("water");
    /** The font that holds the screens, and its two backspaces: to the panel's left edge, and back to where the title is drawn. */
    public static final String SCREEN_FONT = "ascensiondungeons:chest_gui";
    static final String BACK_TO_EDGE = "", BACK_TO_TITLE = "";
    private static final java.util.Map<String, String> SCREEN_INK = java.util.Map.of("water", "#2A1C0A");

    /**
     * The custom name that gives a chest its type's themed screen: the screen glyph drawn white from the panel's corner, then the
     * chest's own name in the type's ink. A container screen's title is the chest's name, so this is all it takes. As component
     * JSON (the form a chest stores as "CustomName"); null when the type has no screen.
     */
    public static String screenTitleJson(String type, String name) {
        int i = type == null ? -1 : SCREEN_TYPES.indexOf(type);
        if (i < 0) return null;
        com.google.gson.JsonArray a = new com.google.gson.JsonArray();
        com.google.gson.JsonObject art = new com.google.gson.JsonObject();
        art.addProperty("text", BACK_TO_EDGE + (char) (0xE000 + i) + BACK_TO_TITLE);
        art.addProperty("font", SCREEN_FONT);
        art.addProperty("color", "white");
        com.google.gson.JsonObject label = new com.google.gson.JsonObject();
        label.addProperty("text", name);
        label.addProperty("color", SCREEN_INK.getOrDefault(type, "#202020"));
        a.add(""); a.add(art); a.add(label);
        return a.toString();
    }

    /** A chest's own name, as its screen shows it. */
    public static String chestName(FeaturePlanner.Kind kind, ChestRarity rarity) {
        String r = rarity == null ? "" : rarity.label() + " ";
        return switch (kind) {
            case CHEST -> r + "Chest";
            case OUTBREAK_CHEST -> r + "Outbreak Chest";
            case TIMER_CHEST -> "Timer Chest";
            case STRONGBOX -> "Strongbox";
            case NEST_CHEST -> r + "Nest Cache";
            case HOARD -> r + "Alpha's Hoard";
            case ALTAR, PORTAL, DESCENT, RETURN, NEST -> "Chest";
        };
    }

    /**
     * The animated rig a dungeon type shows for a chest instead of a still model, or null (the type has none, or the feature is not a
     * chest). Rig names are files under {@code data/ascensiondungeons/chest_rig/}. A nest cache or alpha hoard shows the loot chest of its
     * rarity the whole time; while sealed it simply refuses to open (OutbreakDive.blockUsed).
     *
     * @param type   the dungeon type, e.g. "water"
     */
    public static String rig(String type, FeaturePlanner.Kind kind, ChestRarity rarity, boolean sealed) {
        if (!"water".equals(type) || rarity == null) return null;
        String r = rarity.name().toLowerCase(java.util.Locale.ROOT);
        return switch (kind) {
            case CHEST -> "water_loot_" + r;
            case NEST_CHEST, HOARD -> "water_loot_" + r;           // a guarded hoard is a loot chest locked until its guardian falls, not a timer
            case OUTBREAK_CHEST -> "water_outbreak_" + r;
            case TIMER_CHEST -> "water_timer";
            case STRONGBOX -> "water_strongbox";
            case ALTAR, PORTAL, DESCENT, RETURN, NEST -> null;
        };
    }

    /**
     * Where a chest's model sits in its type's block: 0..3 the four rarities, 4 and 5 a timer chest sealed and open, 6 the
     * strongbox, 7..10 the outbreak chest at each rarity. The same order as {@code SLOTS} in the pack script.
     */
    static int slot(FeaturePlanner.Kind kind, ChestRarity rarity, boolean sealed) {
        return switch (kind) {
            case CHEST -> rarity.ordinal();
            case OUTBREAK_CHEST -> 7 + rarity.ordinal();
            case TIMER_CHEST -> sealed ? 4 : 5;
            case STRONGBOX -> 6;
            case NEST_CHEST, HOARD -> sealed ? 4 : rarity.ordinal();
            case ALTAR, PORTAL, DESCENT, RETURN, NEST -> -1;
        };
    }
}
