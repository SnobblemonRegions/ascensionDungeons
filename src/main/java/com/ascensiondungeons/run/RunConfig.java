package com.ascensiondungeons.run;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * {@code config/ascensiondungeons.json}. Public mutable fields so Gson maps the file directly; a missing key keeps its default here.
 * Every value is provisional.
 */
public final class RunConfig {
    // ---- run clock and capacity ----
    /** Exploration clock for district and type-pilot runs (default 20 minutes). */
    public int durationTicks = 20 * 60 * 20;
    /** Clock for Cinderforge runs (default 25 minutes). */
    public int cinderforgeDurationTicks = 25 * 60 * 20;
    /** Clock for authored type dungeons (default 25 minutes). */
    public int authoredDurationTicks = 25 * 60 * 20;
    /** Clock for Outbreak dives when the dungeon's outbreak.json does not set durationMinutes (default 45 minutes). */
    public int diveDurationTicks = 45 * 60 * 20;
    /** How long the final raid may take once the exploration clock ended. */
    public int bossPhaseTicks = 15 * 60 * 20;
    public int maxPartySize = 4;
    /** Runs that may hold a level at once; further requests wait in the queue. */
    public int maxConcurrentRuns = 2;
    public int maxQueuedRuns = 8;
    /** Chunks requested per tick while a level warms up. */
    public int chunksPerTick = 4;
    /** Ticks a level may take to delete before the run is flagged CLEANUP_FAILED. */
    public int cleanupTimeoutTicks = 20 * 30;
    /** Ticks a player who disconnects inside a run may take to log back in and carry on; 0 means a disconnect is leaving. */
    public int disconnectGraceTicks = 20 * 120;

    // ---- world ----
    public int districtRadius = 3;
    public int borderRadius = 256;
    public int prewarmRadiusChunks = 6;

    // ---- wild Pokemon (Cobblemon) ----
    public int wildPerRun = 48;
    public int wildPerDistrict = 6;
    public int spawnIntervalTicks = 40;
    public int spawnMinDistance = 16;
    public int spawnMaxDistance = 48;
    /** Spawn entries per biome (lower-case {@code BiomeKind} name). */
    public Map<String, List<SpawnTable.Entry>> spawns = defaultSpawns();

    // ---- raids (CobbleRaids) ----
    public boolean raidRewards = true;
    public boolean raidCatchable = false;
    public int raidBossLevel = 70;
    public int raidActivationSeconds = 5;
    public int raidRetryTicks = 20 * 30;
    /** CobbleRaids raid-definition ids per biome. */
    public Map<String, List<String>> raidBosses = defaultRaidBosses();

    // ---- authored dungeons ----
    public boolean authoredPokemon = true;
    public boolean authoredRaids = true;
    public boolean authoredCombat = false;
    /** Whether any player may open the dungeon picker with /dive. Off, the command needs operator rights (for servers that open it from an NPC). */
    public boolean playerDives = true;
    /**
     * How hard dives fight: casual, normal, hard or nightmare. It sets enemy tactics (how many close in at once, flanking,
     * focusing the hurt, falling back, boss charges). A per-run choice can replace this later.
     */
    public String diveDifficulty = "normal";
    /** The Threat (0-7) of a dive whose leader chose none and for which AscensionLib has no advice. */
    public int diveThreat = 2;
    /** How long a party invitation stands. */
    public int partyInviteSeconds = 60;
    public boolean authoredRealtimeBoss = false;
    public int combatFaintSeconds = 10;
    public double combatDamageMultiplier = 1.0;
    public double moveCooldownBaseSeconds = 2.0;
    public double moveCooldownSecondsPerPower = 0.02;
    /** Multiplies the damage the dungeon's own Pokémon deal (0 to 10). */
    public double enemyDamageMultiplier = 1.0;
    /** Multiplies the damage the players' Pokémon deal (0 to 10). */
    public double partnerDamageMultiplier = 1.0;
    /** Multiplies the dungeon's Pokémon's move cooldowns (0.25 to 4): above 1, each of their moves comes round more slowly. Their pace is set by enemyMinActionTicks. */
    public double enemyCooldownScale = 1.0;
    /** Multiplies the players' Pokémon's move cooldowns (0.25 to 4). */
    public double partnerCooldownScale = 1.0;
    /** The most Swift Strike percent a dungeon Pokémon's pace counts (0 to 200). */
    public int enemySwiftCapPercent = 25;
    /**
     * The fewest ticks between two actions of a dungeon Pokémon (8 to 200; 20 is one second). The pause between their attacks is the
     * player's window to dodge, swap or strike back, so it is well above a partner's one second.
     */
    public int enemyMinActionTicks = 50;
    /**
     * The fewest ticks between two moves of a dungeon Pokémon, shared across all its moves (0 to 1200; 0 = off). Each move also has
     * its own cooldown, but an enemy with four moves nearly always has one ready, so without this it used a move at every action.
     * Between moves it can still make its plain hit at the enemyMinActionTicks pace.
     */
    public int enemyMoveGapTicks = 100;
    /**
     * The most enemies that strike one target at a time, whichever wave they came in and however far their moves reach (0 to 20;
     * 0 = no limit). The rest circle until a turn is free. Bosses never wait and take nobody's turn.
     */
    public int enemyAttackersPerTarget = 2;
    /** The fewest ticks between two enemy strikes on one target, whoever makes them, bosses included (0 to 100; 0 = none). */
    public int enemyStrikeSpacingTicks = 20;
    /**
     * Ticks a player's Pokémon cannot be hurt in a dive after it is sent out (0 to 200; 0 = off), counted from the end of the send-out
     * animation. Sent out again within combatFaintSeconds of its last guard, it gets none.
     */
    public int allyEntryGuardTicks = 40;
    /**
     * The most one enemy hit takes from a player's Pokémon in a dive, as a percent of its full health (10 to 100; 100 = no cap), so a
     * healthy one always outlasts the first hit. Bosses have their own, {@link #bossAllyHitCapPercent}.
     */
    public double allyHitCapPercent = 50;
    /** The same for one boss hit (a gatekeeper's, an Alpha's or a real-time arena boss's) on a player's Pokémon (10 to 100; 100 = no cap). */
    public double bossAllyHitCapPercent = 75;
    /**
     * The most one boss hit (a gatekeeper's, an Alpha's or a real-time arena boss's) takes from a player, as a percent of their full
     * health before armour (10 to 100; 100 = no cap). At 40 it takes at least three.
     */
    public double bossPlayerHitCapPercent = 40;
    /** Logs every landed hit in a dive that involves a Pokémon (damage, health left), for balancing. Off by default: it is chatty. */
    public boolean logCombatHits = false;
    /**
     * How much of an enemy hit a level 1 player's Pokémon takes, rising in a straight line to all of it at level 100 (0.1 to 1; 1 = off).
     * Dive enemies near a mid-level Pokémon's own level dropped it in a few hits; this softens that. A level 100 one is unchanged.
     */
    public double allyLowLevelDamage = 0.5;
    /** Out of a fight, a player's Pokémon in a dive heals this share of its health each second (0 to 50; 0 = off). */
    public double allyRegenPercentPerSecond = 4.0;
    /** Seconds a player's Pokémon must go unhurt, with no enemy in sight, before it starts healing (1 to 120). */
    public int allyRegenCalmSeconds = 6;
    /**
     * Scales how fast the dungeon's Pokémon move (0.2 to 2; 1 is Cobblemon's own speed). Below 1 a player can outpace a charge, kite a
     * ranged attacker or reach cover; Cobblemon's walk speeds were made for the overworld, not for a chase in a corridor.
     */
    public double enemyMoveSpeedScale = 0.6;

    /** The per-side combat settings above, checked. */
    public CombatTuning combatTuning() {
        return new CombatTuning(enemyDamageMultiplier, partnerDamageMultiplier, enemyCooldownScale, partnerCooldownScale, enemySwiftCapPercent, enemyMinActionTicks);
    }

    /** Throws if a value would break the run state machine; fills in gaps a hand-edited file may have left. */
    public void validate() {
        if (durationTicks < 20) throw new IllegalStateException("durationTicks must be at least 20");
        if (cinderforgeDurationTicks < 20) throw new IllegalStateException("cinderforgeDurationTicks must be at least 20");
        if (authoredDurationTicks < 20) throw new IllegalStateException("authoredDurationTicks must be at least 20");
        if (diveDurationTicks < 20) throw new IllegalStateException("diveDurationTicks must be at least 20");
        if (bossPhaseTicks < 20) throw new IllegalStateException("bossPhaseTicks must be at least 20");
        if (maxPartySize < 1) throw new IllegalStateException("maxPartySize must be at least 1");
        if (maxConcurrentRuns < 1) throw new IllegalStateException("maxConcurrentRuns must be at least 1");
        if (maxQueuedRuns < 0) throw new IllegalStateException("maxQueuedRuns must not be negative");
        if (chunksPerTick < 1) throw new IllegalStateException("chunksPerTick must be at least 1");
        if (cleanupTimeoutTicks < 20) throw new IllegalStateException("cleanupTimeoutTicks must be at least 20");
        if (disconnectGraceTicks < 0) throw new IllegalStateException("disconnectGraceTicks must not be negative");
        if (districtRadius < 1) throw new IllegalStateException("districtRadius must be at least 1");
        if (borderRadius < 16) throw new IllegalStateException("borderRadius must be at least 16");
        if (prewarmRadiusChunks < 0) throw new IllegalStateException("prewarmRadiusChunks must not be negative");
        if (spawnIntervalTicks < 1) throw new IllegalStateException("spawnIntervalTicks must be at least 1");
        if (spawnMinDistance < 0 || spawnMaxDistance < spawnMinDistance) throw new IllegalStateException("spawn distances must satisfy 0 <= min <= max");
        if (raidBossLevel < 1 || raidBossLevel > 100) throw new IllegalStateException("raidBossLevel must be 1-100");
        if (raidActivationSeconds < 1) throw new IllegalStateException("raidActivationSeconds must be at least 1");
        if (raidRetryTicks < 1) throw new IllegalStateException("raidRetryTicks must be at least 1");
        for (double v : new double[] {combatDamageMultiplier, moveCooldownBaseSeconds, moveCooldownSecondsPerPower})
            if (!Double.isFinite(v) || v < 0) throw new IllegalArgumentException("combat values must be finite and not negative");
        if (combatFaintSeconds < 0) throw new IllegalArgumentException("combatFaintSeconds must not be negative");
        combatTuning();                                          // throws on any out-of-range per-side setting
        if (!Double.isFinite(enemyMoveSpeedScale) || enemyMoveSpeedScale < 0.2 || enemyMoveSpeedScale > 2)
            throw new IllegalArgumentException("enemyMoveSpeedScale must be 0.2-2, was " + enemyMoveSpeedScale);
        if (diveThreat < 0 || diveThreat > 7) throw new IllegalArgumentException("diveThreat must be 0-7, was " + diveThreat);
        if (enemyMoveGapTicks < 0 || enemyMoveGapTicks > 1200)
            throw new IllegalArgumentException("enemyMoveGapTicks must be 0-1200, was " + enemyMoveGapTicks);
        if (enemyAttackersPerTarget < 0 || enemyAttackersPerTarget > 20)
            throw new IllegalArgumentException("enemyAttackersPerTarget must be 0-20, was " + enemyAttackersPerTarget);
        if (enemyStrikeSpacingTicks < 0 || enemyStrikeSpacingTicks > 100)
            throw new IllegalArgumentException("enemyStrikeSpacingTicks must be 0-100, was " + enemyStrikeSpacingTicks);
        if (allyEntryGuardTicks < 0 || allyEntryGuardTicks > 200)
            throw new IllegalArgumentException("allyEntryGuardTicks must be 0-200, was " + allyEntryGuardTicks);
        if (!Double.isFinite(allyHitCapPercent) || allyHitCapPercent < 10 || allyHitCapPercent > 100)
            throw new IllegalArgumentException("allyHitCapPercent must be 10-100, was " + allyHitCapPercent);
        if (!Double.isFinite(bossAllyHitCapPercent) || bossAllyHitCapPercent < 10 || bossAllyHitCapPercent > 100)
            throw new IllegalArgumentException("bossAllyHitCapPercent must be 10-100, was " + bossAllyHitCapPercent);
        if (!Double.isFinite(bossPlayerHitCapPercent) || bossPlayerHitCapPercent < 10 || bossPlayerHitCapPercent > 100)
            throw new IllegalArgumentException("bossPlayerHitCapPercent must be 10-100, was " + bossPlayerHitCapPercent);
        if (!Double.isFinite(allyLowLevelDamage) || allyLowLevelDamage < 0.1 || allyLowLevelDamage > 1)
            throw new IllegalArgumentException("allyLowLevelDamage must be 0.1-1, was " + allyLowLevelDamage);
        if (!Double.isFinite(allyRegenPercentPerSecond) || allyRegenPercentPerSecond < 0 || allyRegenPercentPerSecond > 50)
            throw new IllegalArgumentException("allyRegenPercentPerSecond must be 0-50, was " + allyRegenPercentPerSecond);
        if (allyRegenCalmSeconds < 1 || allyRegenCalmSeconds > 120)
            throw new IllegalArgumentException("allyRegenCalmSeconds must be 1-120, was " + allyRegenCalmSeconds);
        if (spawns == null) spawns = defaultSpawns();
        if (raidBosses == null) raidBosses = defaultRaidBosses();
    }

    private static List<SpawnTable.Entry> table(Object... triples) {
        List<SpawnTable.Entry> out = new ArrayList<>();
        for (int i = 0; i < triples.length; i += 4)
            out.add(new SpawnTable.Entry((String) triples[i], (Integer) triples[i + 1], (Integer) triples[i + 2], (Integer) triples[i + 3]));
        return out;
    }

    /** Placeholder tables: a few common species per biome, levels 10-25. Edit freely; unknown species are dropped with a log line. */
    static Map<String, List<SpawnTable.Entry>> defaultSpawns() {
        Map<String, List<SpawnTable.Entry>> m = new LinkedHashMap<>();
        m.put("verdant_canopy", table("oddish", 10, 10, 20, "bulbasaur", 6, 12, 22, "caterpie", 10, 8, 16, "sunkern", 8, 10, 18));
        m.put("ashen_caldera", table("growlithe", 10, 12, 22, "slugma", 10, 12, 22, "numel", 8, 12, 22, "charmander", 6, 12, 22));
        m.put("glacial_vault", table("swinub", 10, 12, 22, "snorunt", 10, 12, 22, "snover", 8, 14, 24, "delibird", 5, 14, 24));
        m.put("crystal_cavern", table("geodude", 10, 10, 20, "nosepass", 8, 12, 22, "roggenrola", 10, 10, 20, "carbink", 4, 16, 26));
        m.put("flooded_ruins", table("psyduck", 10, 10, 20, "wooper", 10, 10, 20, "tentacool", 8, 12, 22, "lotad", 8, 10, 20));
        m.put("fungal_grotto", table("paras", 10, 10, 20, "shroomish", 10, 10, 20, "foongus", 8, 12, 22, "morelull", 6, 12, 22));
        m.put("sunken_garden", table("lotad", 10, 10, 20, "bellsprout", 10, 10, 20, "surskit", 8, 10, 20, "azurill", 6, 8, 16));
        m.put("ancient_foundry", table("magnemite", 10, 12, 22, "klink", 10, 12, 22, "ferroseed", 8, 12, 22, "beldum", 4, 14, 24));
        m.put("sunscorched_necropolis", table("sandshrew", 10, 12, 22, "trapinch", 10, 12, 22, "cubone", 8, 12, 22, "sandile", 8, 12, 22));
        m.put("painted_badlands", table("diglett", 10, 10, 20, "rhyhorn", 8, 14, 24, "hippopotas", 8, 12, 22, "baltoy", 8, 12, 22));
        m.put("cherry_grove", table("hoppip", 10, 10, 20, "cherubi", 10, 10, 20, "azurill", 8, 8, 16, "snubbull", 6, 12, 22));
        m.put("lapis_observatory", table("abra", 10, 10, 20, "natu", 8, 12, 22, "solosis", 8, 12, 22, "elgyem", 6, 14, 24));
        m.put("crimson_cathedral", table("gastly", 10, 12, 22, "misdreavus", 8, 14, 24, "litwick", 8, 12, 22, "shuppet", 8, 12, 22));
        m.put("gilded_library", table("rattata", 10, 8, 16, "meowth", 10, 10, 20, "abra", 6, 10, 20, "munna", 6, 12, 22));
        m.put("warped_hollow", table("zubat", 10, 10, 20, "drowzee", 8, 12, 22, "gothita", 8, 12, 22, "ralts", 6, 10, 20));
        m.put("end_spire", table("duskull", 10, 14, 24, "sableye", 8, 16, 26, "deino", 6, 16, 26, "dreepy", 6, 14, 24));
        return m;
    }

    /** Placeholder boss pools: ids that exist as CobbleRaids raid definitions. */
    static Map<String, List<String>> defaultRaidBosses() {
        Map<String, List<String>> m = new LinkedHashMap<>();
        m.put("ashen_caldera", List.of("cobbleraids:charizard", "cobbleraids:blaziken"));
        for (String biome : new String[] {"verdant_canopy", "glacial_vault", "crystal_cavern", "flooded_ruins", "fungal_grotto", "sunken_garden",
                "ancient_foundry", "sunscorched_necropolis", "painted_badlands", "cherry_grove", "lapis_observatory", "crimson_cathedral",
                "gilded_library", "warped_hollow", "end_spire"})
            m.put(biome, List.of("cobbleraids:blastoise", "cobbleraids:chandelure"));
        return m;
    }
}
