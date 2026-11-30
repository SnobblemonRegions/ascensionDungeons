package com.ascensiondungeons.compat;

import java.util.List;
import java.util.Set;
import net.fabricmc.loader.api.FabricLoader;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

/**
 * Applies the CobbleStrike mixins only when CobbleStrike is installed at the pinned version (its internals are not an API). Runs
 * before Minecraft's classes load, so it touches nothing but the loader.
 */
public final class CobbleStrikeMixinPlugin implements IMixinConfigPlugin {
    /** Keep in step with {@link CobbleStrikeDives#PINNED}. */
    static final String PINNED = "0.6.3";
    private boolean apply;

    @Override public void onLoad(String mixinPackage) {
        apply = FabricLoader.getInstance().getModContainer("cobblestrike")
                .map(c -> c.getMetadata().getVersion().getFriendlyString().equals(PINNED)).orElse(false);
    }
    @Override public String getRefMapperConfig() { return null; }
    @Override public boolean shouldApplyMixin(String targetClassName, String mixinClassName) { return apply; }
    @Override public void acceptTargets(Set<String> myTargets, Set<String> otherTargets) { }
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String targetClassName, ClassNode targetClass, String mixinClassName, IMixinInfo mixinInfo) { }
    @Override public void postApply(String targetClassName, ClassNode targetClass, String mixinClassName, IMixinInfo mixinInfo) { }
}
