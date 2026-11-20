package com.ascensiondungeons.mc;

import java.util.Set;
import java.util.function.IntConsumer;
import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ClickType;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;

/**
 * A three-row chest window of buttons: the dive's hidden merchant and the pearl shrine's choice. Like {@link TollMenu}, nothing in it
 * can be taken: every click is answered here and nothing moves. Unlike it, it stays open, so a player can buy more than once; the
 * owner refills {@code shown} after each click and the menu sends the change.
 */
public final class ShopMenu extends ChestMenu {
    private final Set<Integer> buttons;
    private final IntConsumer onClick;

    public ShopMenu(int id, Inventory inventory, Container shown, Set<Integer> buttons, IntConsumer onClick) {
        super(MenuType.GENERIC_9x3, id, inventory, shown, 3);
        this.buttons = buttons;
        this.onClick = onClick;
    }

    @Override
    public void clicked(int slot, int button, ClickType type, Player player) {
        // Never call super: that is what moves items. Put the client back in step with what the server holds.
        sendAllDataToRemote();
        if (type == ClickType.PICKUP && buttons.contains(slot)) onClick.accept(slot);
    }

    @Override public ItemStack quickMoveStack(Player player, int slot) { return ItemStack.EMPTY; }
    @Override public boolean stillValid(Player player) { return true; }
    /** The shown items are copies for display; they must not fall into the player's inventory when the window closes. */
    @Override public void removed(Player player) { }
}
