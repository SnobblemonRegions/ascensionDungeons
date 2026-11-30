package com.ascensiondungeons.compat.cobblestrike;

import com.ascensiondungeons.compat.CobbleStrikeDives;
import com.cobblemon.mod.common.entity.pokemon.PokemonEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The last word on who gets CobbleStrike's combat and order AI, whichever of its paths asks. */
@Mixin(targets = {"com.cobblestrike.combat.ai.CombatAi", "com.cobblestrike.orders.OrderAi"}, remap = false)
abstract class AiGate {
    @Inject(method = "ensure", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$onlyPlayersPokemonInDives(PokemonEntity pokemon, CallbackInfo ci) {
        if (!CobbleStrikeDives.drives(pokemon)) ci.cancel();
    }
}
