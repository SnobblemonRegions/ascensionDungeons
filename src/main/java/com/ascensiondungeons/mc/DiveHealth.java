package com.ascensiondungeons.mc;

import com.ascensiondungeons.outbreak.HealthPotions;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Unit;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.component.ItemLore;

/**
 * A trainer's health inside a dive, and the health potions found there.
 *
 * <p>Inside a dive a player has more health (40 by default, the dungeon's {@code playerHealth}): enemies are Pokémon and hit hard, and
 * a player whose Pokémon has just fainted needs time to react. It is a <b>transient</b> attribute modifier, never saved with the
 * player, and the server tick takes it off anyone who is not in a dive ({@link #release}), so no exit, logout or crash can carry it
 * into the overworld.
 */
public final class DiveHealth {
    private DiveHealth() {}

    public static final ResourceLocation MODIFIER = ResourceLocation.fromNamespaceAndPath("ascensiondungeons", "dive_health");
    /** A player's usual maximum health; {@code playerHealth} is counted from it. */
    static final int USUAL = 20;
    public static final int DEFAULT = 40;

    /** Keeps this player's maximum health at {@code total} while they are in the dive. True if the bonus was newly added. */
    public static boolean hold(ServerPlayer player, int total) {
        AttributeInstance a = player.getAttribute(Attributes.MAX_HEALTH);
        if (a == null) return false;
        double bonus = Math.max(0, total - USUAL);
        AttributeModifier m = a.getModifier(MODIFIER);
        if (m != null && m.amount() == bonus) return false;
        if (m != null) a.removeModifier(MODIFIER);
        if (bonus > 0) a.addTransientModifier(new AttributeModifier(MODIFIER, bonus, AttributeModifier.Operation.ADD_VALUE));
        return m == null && bonus > 0;
    }

    /** Takes the dive's bonus off, if they have it; health above the usual maximum goes with it. */
    public static void release(ServerPlayer player) {
        AttributeInstance a = player.getAttribute(Attributes.MAX_HEALTH);
        if (a == null || a.getModifier(MODIFIER) == null) return;
        a.removeModifier(MODIFIER);
        if (player.getHealth() > player.getMaxHealth()) player.setHealth(player.getMaxHealth());
    }

    /**
     * A health potion of this strength: an ordinary potion (so every client draws the bottle, tinted, with no pack) with its own name
     * and tooltip. The caller marks it dive-only.
     */
    public static ItemStack potion(HealthPotions.Strength s, int count) {
        List<MobEffectInstance> effects = new ArrayList<>();
        effects.add(new MobEffectInstance(MobEffects.HEAL, 1, s.healAmplifier));
        if (s.regenSeconds > 0) effects.add(new MobEffectInstance(MobEffects.REGENERATION, s.regenSeconds * 20, 1));
        ItemStack stack = new ItemStack(Items.POTION, count);
        stack.set(DataComponents.POTION_CONTENTS, new PotionContents(Optional.empty(), Optional.of(s.colour), effects));
        stack.set(DataComponents.ITEM_NAME, Component.literal(s.label).withStyle(Style.EMPTY.withColor(s.colour)));
        stack.set(DataComponents.HIDE_ADDITIONAL_TOOLTIP, Unit.INSTANCE);   // our own lines instead of "Instant Health III"
        stack.set(DataComponents.LORE, new ItemLore(List.of(
                Component.literal(HealthPotions.effectLine(s)).withStyle(Style.EMPTY.withItalic(false).withColor(ChatFormatting.GRAY)),
                Component.literal("Heals you, not your Pokémon").withStyle(Style.EMPTY.withItalic(false).withColor(ChatFormatting.DARK_GRAY)))));
        return stack;
    }
}
