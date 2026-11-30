package com.ascensiondungeons.compat.cobblestrike;

import com.ascensiondungeons.compat.CobbleStrikeDives;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * CobbleStrike turns a Pokémon's death into a faint. Only for the players' Pokémon inside a dive: a dive's enemies must really die,
 * or the dive never hears of it (essence, the shrine's guardian, an Alpha's hoard, the gatekeeper).
 */
@Mixin(targets = "com.cobblestrike.combat.Faint", remap = false)
abstract class FaintGate {
    @Inject(method = "onDeath", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$enemiesDie(LivingEntity entity, DamageSource source, CallbackInfoReturnable<Boolean> cir) {
        if (!CobbleStrikeDives.drives(entity)) cir.setReturnValue(false);
    }
}
