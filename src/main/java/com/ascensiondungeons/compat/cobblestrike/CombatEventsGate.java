package com.ascensiondungeons.compat.cobblestrike;

import com.ascensiondungeons.compat.CobbleStrikeDives;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.phys.HitResult;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * CobbleStrike gives its AI (fight or flee, orders) only to the players' Pokémon inside a dive: never to a wild Pokémon, never to a
 * dive's enemies (the dive drives those), never outside a dive.
 */
@Mixin(targets = "com.cobblestrike.combat.CombatEvents", remap = false)
abstract class CombatEventsGate {
    @Inject(method = "onJoin", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$join(Entity entity, CallbackInfo ci) {
        if (!CobbleStrikeDives.drives(entity)) ci.cancel();
    }

    @Inject(method = "onLivingTick", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$tick(LivingEntity entity, CallbackInfo ci) {
        if (!CobbleStrikeDives.drives(entity)) ci.cancel();
    }

    @Inject(method = "ensureAll", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$sweep(ServerLevel level, CallbackInfo ci) {
        if (!CobbleStrikeDives.isRunLevel(level)) ci.cancel();
    }

    @Inject(method = "onDamaged", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$damaged(LivingEntity entity, DamageSource source, float amount, CallbackInfo ci) {
        if (!CobbleStrikeDives.handlesHit(entity, source.getEntity())) ci.cancel();
    }

    /** Its mob-kill rewards: the dive pays for its own kills. */
    @Inject(method = "onMobDeath", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$death(LivingEntity dead, DamageSource source, CallbackInfo ci) {
        if (!CobbleStrikeDives.drives(source.getEntity())) ci.cancel();
    }

    /** A thrown ball provoking a wild Pokémon into a real-time fight: only in a dive. */
    @Inject(method = "onBallImpact", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$ball(Projectile projectile, HitResult result, CallbackInfo ci) {
        if (!CobbleStrikeDives.inDive(projectile)) ci.cancel();
    }
}
