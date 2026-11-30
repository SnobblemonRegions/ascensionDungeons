package com.ascensiondungeons.compat.cobblestrike;

import com.ascensiondungeons.compat.CobbleStrikeDives;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** CobbleStrike's damage handler (rules, faint, defence, retreat) sees only hits by or on the players' Pokémon inside a dive. */
@Mixin(targets = "com.cobblestrike.fabric.FabricEvents", remap = false)
abstract class FabricEventsGate {
    @Inject(method = "allowDamage", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$onlyInDives(LivingEntity entity, DamageSource source, float amount, CallbackInfoReturnable<Boolean> cir) {
        if (!CobbleStrikeDives.handlesHit(entity, source.getEntity())) cir.setReturnValue(true);
    }
}
