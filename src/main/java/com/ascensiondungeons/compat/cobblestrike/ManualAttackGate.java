package com.ascensiondungeons.compat.cobblestrike;

import com.ascensiondungeons.compat.CobbleStrikeDives;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Using a move from the wheel, and the follow / wander / guard orders, answer only inside a dive; elsewhere the player is told so.
 * (Opening the wheel only lists the moves, so it is left alone.) Matched by name: these names are unique in their class.
 */
@Mixin(targets = "com.cobblestrike.server.ManualAttackHandler", remap = false)
abstract class ManualAttackGate {
    @Inject(method = "handleSetBehavior", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$orders(ServerPlayer player, int attackerId, int mode, Vec3 dest, int slot, CallbackInfo ci) {
        if (CobbleStrikeDives.inDive(player)) return;
        CobbleStrikeDives.outsideDive(player);
        ci.cancel();
    }

    @Inject(method = "handleExecute", remap = false, at = @At("HEAD"), cancellable = true)
    private static void ascensiondungeons$execute(ServerPlayer player, int attackerId, int slot, int targetId, boolean hasBlock, long blockPos, int face,
                                                  Vec3 aim, int keys, CallbackInfo ci) {
        if (CobbleStrikeDives.inDive(player)) return;
        CobbleStrikeDives.outsideDive(player);
        ci.cancel();
    }
}
