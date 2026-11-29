package com.ascensiondungeons.mc;

import com.cobblemon.mod.common.api.Priority;
import com.cobblemon.mod.common.api.events.CobblemonEvents;
import java.util.function.Predicate;
import net.minecraft.world.level.Level;

/**
 * Cobblemon's own spawner fills any level a player stands in with the biome's wild Pokémon; in a run level they would be off-theme
 * (Patrat and Nymble in a Ghost dive), battleable and catchable, and the dive's combat would set them on players. A run's creatures are
 * all placed by the run itself, never by Cobblemon's spawner, so every spawner spawn in a run level is cancelled. Loaded only when
 * Cobblemon is installed.
 */
public final class NoWildSpawns {
    private NoWildSpawns() {}

    public static void register(Predicate<Level> runLevel) {
        CobblemonEvents.ENTITY_SPAWN.subscribe(Priority.HIGHEST, event -> {
            if (runLevel.test(event.getEntity().level())) event.cancel();
            return kotlin.Unit.INSTANCE;
        });
    }
}
