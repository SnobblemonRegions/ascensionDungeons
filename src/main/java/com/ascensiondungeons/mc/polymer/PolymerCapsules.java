package com.ascensiondungeons.mc.polymer;

import com.ascensiondungeons.mc.Capsules;
import com.ascensiondungeons.outbreak.CapsuleLook;
import com.ascensiondungeons.outbreak.PokemonFinds;
import eu.pb4.polymer.core.api.item.PolymerItem;
import java.util.EnumMap;
import java.util.Map;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * The sealed Pokémon capsule as real item ids of its own ({@code ascensiondungeons:capsule_pseudo} and so on), done with Polymer so the
 * mod stays server-side: on the server the stack really is this item, and each client is sent a plain {@link #STAND_IN} with the tier's
 * custom model number, which the resource pack draws as the lab tank. A client with nothing installed can join and sees the stand-in.
 *
 * <p>Only this class touches Polymer. {@code AscensionDungeons} loads it when {@code polymer-core} is installed; without Polymer the
 * capsule is simply the stand-in item (see {@code Capsules#sealedItem}), so Polymer stays optional.
 */
public final class PolymerCapsules {
    private PolymerCapsules() {}

    /**
     * One tier's capsule: a real item on the server, and to a client the stand-in ({@link Capsules#STAND_IN}) with that tier's model
     * number. The stand-in is inert (no use action, no dispenser behaviour) and fire and lava proof, and no pack in the Snobblemon set
     * overrides it (AscensionLib's takes amethyst shard, echo shard, ender eye and others; the chest models take popped chorus fruit).
     */
    static final class CapsuleItem extends Item implements PolymerItem {
        private final int model;

        CapsuleItem(int model) {
            super(new Item.Properties().stacksTo(1).fireResistant());
            this.model = model;
        }

        @Override
        public Item getPolymerItem(ItemStack stack, ServerPlayer player) { return Capsules.STAND_IN; }

        @Override
        public int getPolymerCustomModelData(ItemStack stack, ServerPlayer player) { return model; }
    }

    /** Registers the five capsule items, once, during mod initialisation. */
    public static Map<PokemonFinds.Tier, Item> register() {
        Map<PokemonFinds.Tier, Item> out = new EnumMap<>(PokemonFinds.Tier.class);
        for (PokemonFinds.Tier tier : PokemonFinds.Tier.values()) {
            ResourceLocation id = ResourceLocation.fromNamespaceAndPath("ascensiondungeons", CapsuleLook.itemPath(tier));
            out.put(tier, Registry.register(BuiltInRegistries.ITEM, id, new CapsuleItem(CapsuleLook.modelId(tier))));
        }
        return Map.copyOf(out);
    }
}
