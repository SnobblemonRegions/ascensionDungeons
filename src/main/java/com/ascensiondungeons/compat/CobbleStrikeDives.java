package com.ascensiondungeons.compat;

import com.ascensiondungeons.AscensionDungeonsLog;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.function.Predicate;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

/**
 * CobbleStrike (modrinth "cobblestrike") as the players' real-time combat inside dives, and nowhere else.
 *
 * <p>The hybrid: in a run level CobbleStrike drives what belongs to players (their Pokémon: its move wheel, orders, AI, faint and
 * recall); the dive's own engine keeps driving the enemies (tactics, spells, boss phases, affixes) and plays CobbleStrike's move
 * animations for them. Outside run levels CobbleStrike is switched off by the mixins in {@code compat.cobblestrike}, which ask
 * {@link #drives(Entity)} and {@link #inDive(Entity)} at each of its entry points. Without CobbleStrike installed nothing here does
 * anything and dives fight as before.
 *
 * <p>No compile-time dependency: the mixins are built only when a local CobbleStrike jar is supplied, and the animations go through
 * its public API by reflection.
 */
public final class CobbleStrikeDives {
    /** The CobbleStrike version the mixins were written against; another version leaves them off (its internals may differ). */
    public static final String PINNED = "0.6.3";

    private static volatile Predicate<Level> runLevel = l -> false;
    private static Boolean present;
    private static MethodHandle playMoveFx;
    private static boolean fxLookedUp;

    private CobbleStrikeDives() {}

    /** CobbleStrike is installed at the version the integration was written for. */
    public static boolean present() {
        Boolean p = present;
        if (p == null) {
            p = FabricLoader.getInstance().getModContainer("cobblestrike")
                    .map(c -> c.getMetadata().getVersion().getFriendlyString().equals(PINNED)).orElse(false);
            present = p;
        }
        return p;
    }

    /** This jar was built with the CobbleStrike patches (a build with -PnoCobbleStrike leaves them out). */
    public static boolean patchesBuiltIn() {
        return CobbleStrikeDives.class.getClassLoader().getResource("com/ascensiondungeons/compat/cobblestrike/AiGate.class") != null;
    }

    /**
     * Why CobbleStrike is installed but NOT held to dives, or null when it is held (or absent). Unheld, it drives every Pokémon
     * everywhere, and dive enemies vanish instead of dying: an operator must hear about it.
     */
    public static String unguardedReason() {
        if (!FabricLoader.getInstance().isModLoaded("cobblestrike")) return null;
        if (!present()) {
            String v = FabricLoader.getInstance().getModContainer("cobblestrike").map(c -> c.getMetadata().getVersion().getFriendlyString()).orElse("?");
            return "CobbleStrike " + v + " is installed, but the dive integration is written for " + PINNED + " only";
        }
        if (!patchesBuiltIn()) return "CobbleStrike " + PINNED + " is installed, but this Ascension Dungeons jar was built without its patches (-PnoCobbleStrike)";
        return null;
    }

    /** Set once the run host exists: which levels are run levels. */
    public static void runLevels(Predicate<Level> isRunLevel) { runLevel = isRunLevel == null ? l -> false : isRunLevel; }

    /** A run level. */
    public static boolean isRunLevel(Level level) { return level != null && runLevel.test(level); }

    /** In a dive (any run level). */
    public static boolean inDive(Entity e) { return e != null && runLevel.test(e.level()); }

    private static final java.util.Map<java.util.UUID, Long> told = new java.util.concurrent.ConcurrentHashMap<>();

    /** A player reached for the move wheel or an order outside a dive: say why nothing happens, at most every ten seconds. */
    public static void outsideDive(net.minecraft.server.level.ServerPlayer p) {
        long now = p.serverLevel().getGameTime();
        Long last = told.get(p.getUUID());
        if (last != null && now - last < 200 && now >= last) return;
        told.put(p.getUUID(), now);
        p.displayClientMessage(net.minecraft.network.chat.Component.literal("Real-time moves work in dives only.")
                .withStyle(net.minecraft.ChatFormatting.GRAY), true);
    }

    /** CobbleStrike's own default for {@link #pokemonVsPokemonScale()}, used when its setting cannot be read. */
    public static final double DEFAULT_PVP_SCALE = 0.5;
    private static java.lang.reflect.Field fxCommon, fxCombat, fxScale;
    private static boolean scaleLookedUp;

    /**
     * CobbleStrike's {@code pokemon_vs_pokemon_scale} (cobblestrike-common.toml): what it multiplies the games' formula by before a
     * hit between Pokémon lands on a health bar. Dive enemies use it too, so both sides of a fight are reckoned alike. Read each
     * time (its config can be reloaded); {@link #DEFAULT_PVP_SCALE} when CobbleStrike is absent or its internals have moved.
     */
    public static double pokemonVsPokemonScale() {
        if (!present()) return DEFAULT_PVP_SCALE;
        try {
            if (!scaleLookedUp) {
                scaleLookedUp = true;
                fxCommon = Class.forName("com.cobblestrike.FxConfig").getField("COMMON");
                fxCombat = fxCommon.getType().getField("combat");
                fxScale = fxCombat.getType().getField("pokemonVsPokemonScale");
            }
            if (fxScale == null) return DEFAULT_PVP_SCALE;
            Object value = fxScale.get(fxCombat.get(fxCommon.get(null)));
            Object v = value.getClass().getMethod("get").invoke(value);
            double d = v instanceof Number n ? n.doubleValue() : DEFAULT_PVP_SCALE;
            return Double.isFinite(d) && d > 0 ? d : DEFAULT_PVP_SCALE;
        } catch (ReflectiveOperationException | RuntimeException | LinkageError e) {
            if (fxScale != null || !scaleWarned) {
                scaleWarned = true;
                AscensionDungeonsLog.LOG.warn("Could not read CobbleStrike's pokemon_vs_pokemon_scale; dive enemies use {}", DEFAULT_PVP_SCALE, e);
            }
            fxScale = null;
            return DEFAULT_PVP_SCALE;
        }
    }

    private static boolean scaleWarned;

    /** A player, or a Pokémon (any tamed creature) belonging to one. */
    public static boolean playersSide(Entity e) {
        if (e instanceof Player) return true;
        return e instanceof OwnableEntity o && o.getOwnerUUID() != null;
    }

    /** CobbleStrike may drive this creature: one of the players' Pokémon, inside a dive. Never an enemy, never outside a dive. */
    public static boolean drives(Entity e) {
        return e != null && !(e instanceof Player) && playersSide(e) && inDive(e);
    }

    /** A hit CobbleStrike should handle: inside a dive, dealt by or to one of the players' Pokémon. */
    public static boolean handlesHit(Entity victim, Entity attacker) {
        return drives(victim) || drives(attacker);
    }

    /**
     * Plays CobbleStrike's animation and effects for a move used by the dive's own engine (an enemy's move), when CobbleStrike is
     * there. Silent otherwise, and on any failure.
     */
    public static void moveFx(Entity user, String move, Entity target) {
        if (!present() || user == null || move == null) return;
        MethodHandle h = fx();
        if (h == null) return;
        try { h.invoke(user, move, target); }
        catch (Throwable t) { fxFailed(t); }
    }

    private static MethodHandle fx() {
        if (fxLookedUp) return playMoveFx;
        fxLookedUp = true;
        try {
            Class<?> api = Class.forName("com.cobblestrike.api.CobbleStrikeApi");
            playMoveFx = MethodHandles.publicLookup().findStatic(api, "playMoveFx", MethodType.methodType(boolean.class, Entity.class, String.class, Entity.class));
        } catch (ReflectiveOperationException | RuntimeException e) {
            AscensionDungeonsLog.LOG.warn("CobbleStrike's move animations are unavailable: {}", e.toString());
        }
        return playMoveFx;
    }

    private static void fxFailed(Throwable t) {
        playMoveFx = null;
        AscensionDungeonsLog.LOG.warn("CobbleStrike move animation failed; turning them off: {}", t.toString());
    }
}
