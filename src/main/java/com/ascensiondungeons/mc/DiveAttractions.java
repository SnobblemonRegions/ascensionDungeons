package com.ascensiondungeons.mc;

import com.ascensiondungeons.AscensionDungeonsLog;
import com.ascensiondungeons.gen.authored.Jx;
import com.ascensiondungeons.outbreak.Attractions;
import com.ascensiondungeons.outbreak.ChestRarity;
import com.ascensiondungeons.outbreak.Essence;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.BiConsumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.network.chat.TextColor;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Things to do in a dive besides opening chests, run for one dive ({@link Attractions} plans where they go; the chunk generator puts
 * their blocks in with {@link #blocks}):
 * <ul>
 *   <li>Essence: every dungeon Pokémon defeated leaves some for whoever beat it. It lasts this dive only.</li>
 *   <li>The hidden merchant: in some dives, tucked in a small room. It sells dive-only goods and capsule rerolls for essence.</li>
 *   <li>The pearl shrine: pearls lie about the Depths; set three in the shrine and choose a Rare chest now or a guardian to beat for an
 *       Epic one.</li>
 *   <li>Valve tanks: a chest sealed in a flooded glass tank, drained by turning its valves in order, fewest bands first. A wrong turn
 *       slams them all shut.</li>
 * </ul>
 */
final class DiveAttractions {
    static final String MERCHANT_TAG = "ascensiondungeons_merchant";
    static final String LABEL_TAG = "ascensiondungeons_attraction_label";
    static final int PEARLS_NEEDED = 3;
    private static final int SAFE = 11, GUARDIAN = 15;
    private static final int INFO = 4, REROLL = 22;
    private static final int[] GOODS = {10, 12, 14, 16};

    private enum ShrineState { WAITING, CHOOSING, GUARDED, DONE }

    private static final class Shrine {
        final BlockPos pos;
        final int[] cell;
        final String room;
        int pearls;
        ShrineState state = ShrineState.WAITING;
        Mob guardian;
        Shrine(BlockPos pos, int[] cell, String room) { this.pos = pos; this.cell = cell; this.room = room; }
    }

    private static final class Tank {
        final BlockPos chest;
        final List<BlockPos> valves = new ArrayList<>();      // index = turn order - 1
        int turned;
        boolean drained;
        Tank(BlockPos chest) { this.chest = chest; }
    }

    private record Good(ItemStack stack, int cost) {}

    private final OutbreakDive dive;
    private final com.ascensiondungeons.outbreak.AttractionTheme theme;
    private final Essence essence = new Essence();
    private final String essenceName;
    private final List<Good> goods = new ArrayList<>();
    private final int rerollCost;

    private BlockPos merchantAt;
    /** Its hideaway's facing (1-4, see Attractions.into), 0 for an old plan where it stands on the floor; and the hatch. */
    private int merchantFacing;
    private BlockPos merchantHatch, merchantNook;
    private final Set<UUID> heardMerchant = new HashSet<>();
    private WanderingTrader merchant;
    private final Set<UUID> metMerchant = new HashSet<>();
    private final List<Shrine> shrines = new ArrayList<>();
    private final Set<BlockPos> pearls = new HashSet<>();
    private final Map<UUID, Integer> pearlsHeld = new HashMap<>();
    private final Map<Integer, Tank> tanks = new LinkedHashMap<>();
    private final Map<BlockPos, Tank> valveOf = new HashMap<>();
    private final Map<BlockPos, Display.TextDisplay> labels = new HashMap<>();
    private final Map<BlockPos, String> labelText = new HashMap<>();

    DiveAttractions(OutbreakDive dive, List<Attractions.Spot> spots, JsonObject cfg, String type) {
        this.dive = dive;
        this.theme = com.ascensiondungeons.outbreak.AttractionTheme.of(cfg);
        this.essenceName = Essence.name(type);
        this.rerollCost = Math.max(1, Jx.i(cfg, "rerollCost", 8));
        for (JsonElement e : Jx.a(cfg, "shop")) {
            if (goods.size() == GOODS.length) break;
            ItemStack s = good(e.getAsJsonObject());
            if (!s.isEmpty()) goods.add(new Good(s, Math.max(1, Jx.i(e.getAsJsonObject(), "cost", 5))));
        }
        for (Attractions.Spot s : spots) {
            BlockPos pos = dive.host().world(s.cell());
            switch (s.kind()) {
                case MERCHANT -> {
                    merchantAt = pos;
                    merchantFacing = s.order() >= 1 && s.order() <= 4 ? s.order() : 0;
                    if (merchantFacing > 0) {
                        int[] c = s.cell(), h = Attractions.hatch(c, merchantFacing), n = Attractions.nookCentre(c, merchantFacing);
                        merchantHatch = pos.offset(h[0] - c[0], h[1] - c[1], h[2] - c[2]);
                        merchantNook = pos.offset(n[0] - c[0], n[1] - c[1], n[2] - c[2]);
                    }
                }
                case SHRINE -> shrines.add(new Shrine(pos, s.cell(), s.room()));
                case PEARL -> pearls.add(pos);
                case VALVE_TANK -> {
                    tanks.computeIfAbsent(s.group(), g -> new Tank(pos));
                    // The tank's chest is an ordinary dive chest (its rig, its screen, Lootr's loot), refused while the tank is full.
                    dive.addChest(pos, ChestRarity.RARE, s.cell(), s.room(), false);
                }
                case VALVE -> { }
            }
        }
        for (Attractions.Spot s : spots) {
            if (s.kind() != Attractions.Kind.VALVE) continue;
            Tank t = tanks.get(s.group());
            if (t == null) continue;
            while (t.valves.size() < s.order()) t.valves.add(null);
            BlockPos pos = dive.host().world(s.cell());
            t.valves.set(s.order() - 1, pos);
            valveOf.put(pos, t);
        }
    }

    // ---- the blocks, put in by the chunk generator -----------------------------------------------------------------

    /**
     * The blocks an attraction stands for at its spot, as (position, block state) pairs. Pure, so the chunk generator places exactly
     * what the dive later changes. The tank chest itself is placed by the caller (a Lootr chest with its loot table).
     */
    static void blocks(Attractions.Spot s, BlockPos at, com.ascensiondungeons.outbreak.AttractionTheme theme, BiConsumer<BlockPos, String> put) {
        switch (s.kind()) {
            case MERCHANT -> {
                // Its hideaway: a nook carved into the wall, lit by a lantern, shut by a hatch at head height. The hatch is placed
                // "open" (standing upright, flush with the wall face); flipping it lays it flat at the top, an awning over the window.
                int f = s.order();
                if (f < 1 || f > 4) return;                        // an old plan with no hideaway: it stands on the floor
                int[] c = s.cell();
                java.util.function.Function<int[], BlockPos> pos = b -> at.offset(b[0] - c[0], b[1] - c[1], b[2] - c[2]);
                for (int[] b : Attractions.nook(c, f)) put.accept(pos.apply(b), "minecraft:air");
                put.accept(pos.apply(Attractions.lantern(c, f)), "minecraft:lantern[hanging=true]");
                put.accept(pos.apply(Attractions.hatch(c, f)), theme.hatch() + "[facing=" + Attractions.facingName(f) + ",half=top,open=true]");
            }
            case SHRINE -> { put.accept(at.below(), theme.shrineBase()); put.accept(at, theme.shrineBlock()); }
            case PEARL -> put.accept(at, theme.tokenBlock());
            case VALVE -> { put.accept(at.below(), theme.valveBase()); put.accept(at, "minecraft:lever[face=floor,facing=north,powered=false]"); }
            case VALVE_TANK -> tank(at, theme, put);
        }
    }

    /** A 3x3 glass tank round the chest, two blocks high under a glass lid, with water standing over the chest. */
    static void tank(BlockPos chest, com.ascensiondungeons.outbreak.AttractionTheme theme, BiConsumer<BlockPos, String> put) {
        put.accept(chest.below(), theme.tankBase());
        for (int dy = 0; dy <= 2; dy++)
            for (int dx = -1; dx <= 1; dx++)
                for (int dz = -1; dz <= 1; dz++) {
                    if (dx == 0 && dz == 0 && dy == 0) continue;
                    put.accept(chest.offset(dx, dy, dz), dx == 0 && dz == 0 && dy == 1 ? theme.tankFill() : theme.tankWall());
                }
    }

    // ---- essence ----------------------------------------------------------------------------------------------------

    /** A dungeon Pokémon was defeated: its essence goes to whoever beat it (or their trainer). */
    void enemyDefeated(ServerPlayer by, int level, boolean elite) {
        if (by == null) return;
        int got = Essence.worth(level, elite);
        int total = essence.add(by.getUUID(), got);
        by.displayClientMessage(Component.literal("+" + got + " " + essenceName + "  (" + total + ")").withStyle(ChatFormatting.AQUA), true);
        ServerLevel lv = dive.host().level();
        lv.sendParticles(ParticleTypes.GLOW, by.getX(), by.getY() + 1.0, by.getZ(), 6 + got * 2, 0.4, 0.5, 0.4, 0.02);
    }

    int essence(UUID player) { return essence.balance(player); }

    // ---- ticking: the merchant appears, labels and sparkles near players -------------------------------------------

    void tick(long now, List<ServerPlayer> players) {
        if (now % 10 != 0) return;
        ServerLevel level = dive.host().level();
        if (merchantAt != null) merchantTick(level, players);
        for (BlockPos p : pearls) {
            if (!near(players, p, 24) || !level.isLoaded(p)) continue;
            level.sendParticles(ParticleTypes.GLOW, p.getX() + 0.5, p.getY() + 0.5, p.getZ() + 0.5, 3, 0.2, 0.3, 0.2, 0.01);
        }
        for (Shrine s : shrines) {
            if (s.state == ShrineState.GUARDED && (s.guardian == null || s.guardian.isRemoved() && !s.guardian.isDeadOrDying())) {
                // The guardian went without being beaten (an operator, a lost chunk): the choice is open again rather than lost.
                s.guardian = null;
                s.state = ShrineState.CHOOSING;
                AscensionDungeonsLog.LOG.info("[dive] pearl shrine at {} lost its guardian unbeaten: the choice is open again", s.pos);
            }
            if (!near(players, s.pos, 40) || !level.isLoaded(s.pos)) continue;
            String text = switch (s.state) {
                case WAITING -> theme.shrine() + ": " + s.pearls + " of " + PEARLS_NEEDED + " " + theme.tokens() + " set";
                case CHOOSING -> theme.shrine() + ": choose your reward";
                case GUARDED -> theme.shrine() + ": defeat its guardian";
                case DONE -> null;
            };
            label(s.pos, 1.4, text, 0xF2E6C9);
            if (s.state != ShrineState.DONE)
                level.sendParticles(ParticleTypes.NAUTILUS, s.pos.getX() + 0.5, s.pos.getY() + 1.6, s.pos.getZ() + 0.5, 4, 0.3, 0.2, 0.3, 0.3);
        }
        for (Tank t : tanks.values()) {
            if (!near(players, t.chest, 40) || !level.isLoaded(t.chest)) continue;
            label(t.chest, 3.4, t.drained ? null : theme.tank() + ": turn its valves, fewest bands first", 0x7FD8E8);
            for (int i = 0; i < t.valves.size(); i++) {
                BlockPos v = t.valves.get(i);
                if (v == null) continue;
                // the bands: one bar per turn of the order, so the order is read off the valves themselves
                label(v, 1.0, t.drained ? null : "▌".repeat(i + 1), i < t.turned ? 0x6BE38F : 0xD9A55A);
            }
            if (!t.drained)
                level.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP, t.chest.getX() + 0.5, t.chest.getY() + 1.2, t.chest.getZ() + 0.5, 3, 0.25, 0.3, 0.25, 0.02);
        }
    }

    private void merchantTick(ServerLevel level, List<ServerPlayer> players) {
        BlockPos stand = merchantNook != null ? merchantNook : merchantAt;
        if ((merchant == null || merchant.isRemoved()) && near(players, merchantAt, 24) && level.isLoaded(stand)) {
            WanderingTrader t = EntityType.WANDERING_TRADER.create(level);
            if (t != null) {
                // In its nook it faces the hatch (back out the way the nook goes in); on an old plan's floor it faces anywhere.
                float yaw = merchantFacing > 0
                        ? net.minecraft.core.Direction.byName(Attractions.facingName(merchantFacing)).getOpposite().toYRot()
                        : level.getRandom().nextFloat() * 360f;
                t.moveTo(stand.getX() + 0.5, stand.getY(), stand.getZ() + 0.5, yaw, 0f);
                t.setYHeadRot(yaw);
                t.setYBodyRot(yaw);
                t.setNoAi(true);
                t.setInvulnerable(true);
                t.setPersistenceRequired();
                t.setDespawnDelay(0);
                t.setCustomName(Component.literal(theme.merchant()).withStyle(ChatFormatting.AQUA));
                t.setCustomNameVisible(merchantFacing == 0);       // behind a shut hatch its name would give it away
                t.addTag(MERCHANT_TAG);
                level.addFreshEntity(t);
                merchant = t;
            }
        }
        if (merchantFacing == 0) {
            for (ServerPlayer p : players) {
                if (p.blockPosition().distSqr(merchantAt) > 6 * 6 || !metMerchant.add(p.getUUID())) continue;
                p.sendSystemMessage(Component.literal("You found the " + theme.merchant() + ", hiding down here. It trades for " + essenceName
                        + ": right-click it.").withStyle(ChatFormatting.AQUA));
                dive.sound(merchantAt, SoundEvents.WANDERING_TRADER_YES, 0.8f, 1f);
            }
            return;
        }
        boolean open = hatchOpen(level);
        if (merchant != null && !merchant.isRemoved()) merchant.setCustomNameVisible(open);
        for (ServerPlayer p : players) {
            double d2 = p.blockPosition().distSqr(merchantHatch);
            if (!open && d2 <= 5 * 5 && heardMerchant.add(p.getUUID())) {
                // A hint, once: someone is behind that hatch.
                p.displayClientMessage(Component.literal("Something shuffles behind a hatch in the wall...").withStyle(ChatFormatting.GRAY), true);
                dive.sound(merchantHatch, SoundEvents.WANDERING_TRADER_AMBIENT, 0.5f, 0.8f);
            }
            if (open && d2 <= 6 * 6 && metMerchant.add(p.getUUID())) {
                p.sendSystemMessage(Component.literal("The " + theme.merchant() + " peers out: it has been hiding here from the outbreak. It trades for "
                        + essenceName + ": right-click it.").withStyle(ChatFormatting.AQUA));
                dive.sound(merchantHatch, SoundEvents.WANDERING_TRADER_YES, 0.8f, 1f);
            }
        }
    }

    /** The hatch is up: flipped from its shut, upright state (open=true) to lying flat as an awning (open=false), or gone. */
    private boolean hatchOpen(ServerLevel level) {
        if (merchantHatch == null || !level.isLoaded(merchantHatch)) return false;
        BlockState s = level.getBlockState(merchantHatch);
        return !(s.getBlock() instanceof net.minecraft.world.level.block.TrapDoorBlock)
                || !s.getValue(net.minecraft.world.level.block.TrapDoorBlock.OPEN);
    }

    // ---- clicks -------------------------------------------------------------------------------------------------------

    /** A block was clicked. Null when it is none of the attractions' business. */
    InteractionResult blockUsed(ServerPlayer p, BlockPos pos, boolean mainHand) {
        for (Tank t : tanks.values()) {
            if (!t.drained && t.chest.equals(pos)) {
                if (mainHand) p.displayClientMessage(Component.literal(theme.tank() + ": drain it first. Turn its valves, fewest bands first.").withStyle(ChatFormatting.YELLOW), true);
                return InteractionResult.FAIL;
            }
        }
        if (pearls.contains(pos)) {
            if (!mainHand) return InteractionResult.FAIL;
            pearls.remove(pos);
            dive.host().level().setBlock(pos, Blocks.AIR.defaultBlockState(), 3);
            int held = pearlsHeld.merge(p.getUUID(), 1, Integer::sum);
            p.displayClientMessage(Component.literal("A " + theme.token() + " (" + held + " held). Set " + PEARLS_NEEDED + " in the " + theme.shrine() + ".").withStyle(ChatFormatting.AQUA), true);
            dive.sound(pos, SoundEvents.AMETHYST_CLUSTER_BREAK, 0.8f, 1.6f);
            return InteractionResult.SUCCESS;
        }
        for (Shrine s : shrines) if (s.pos.equals(pos)) return mainHand ? shrineUsed(p, s) : InteractionResult.FAIL;
        Tank t = valveOf.get(pos);
        if (t != null) return mainHand ? valveTurned(p, t, pos) : InteractionResult.FAIL;
        return null;
    }

    private InteractionResult shrineUsed(ServerPlayer p, Shrine s) {
        switch (s.state) {
            case WAITING -> {
                int held = pearlsHeld.getOrDefault(p.getUUID(), 0);
                if (held == 0) {
                    p.displayClientMessage(Component.literal("Three " + theme.tokens() + " belong here. Find them around the Depths.").withStyle(ChatFormatting.YELLOW), true);
                    return InteractionResult.FAIL;
                }
                int set = Math.min(held, PEARLS_NEEDED - s.pearls);
                s.pearls += set;
                pearlsHeld.put(p.getUUID(), held - set);
                dive.sound(s.pos, SoundEvents.CONDUIT_ACTIVATE, 0.7f, 1.2f);
                if (s.pearls < PEARLS_NEEDED) {
                    p.displayClientMessage(Component.literal(theme.Tokens() + " set: " + s.pearls + " of " + PEARLS_NEEDED + ".").withStyle(ChatFormatting.AQUA), true);
                    return InteractionResult.SUCCESS;
                }
                s.state = ShrineState.CHOOSING;
                dive.host().say(p.getGameProfile().getName() + " woke the " + theme.shrine() + ".", ChatFormatting.AQUA);
                choose(p, s);
                return InteractionResult.SUCCESS;
            }
            case CHOOSING -> { choose(p, s); return InteractionResult.SUCCESS; }
            case GUARDED -> {
                p.displayClientMessage(Component.literal("Beat the shrine's guardian first.").withStyle(ChatFormatting.YELLOW), true);
                return InteractionResult.FAIL;
            }
            default -> { return null; }
        }
    }

    /** The shrine's choice: a Rare chest now, or a guardian to beat for an Epic one. Whoever picks first picks for everyone. */
    private void choose(ServerPlayer p, Shrine s) {
        SimpleContainer box = new SimpleContainer(27);
        box.setItem(SAFE, button(Items.CHEST, "Take the safe vault", ChatFormatting.GREEN, "A Rare chest, here and now."));
        box.setItem(GUARDIAN, button(Items.TRIDENT, "Wake the guardian", ChatFormatting.LIGHT_PURPLE,
                "A strong guardian rises from the shrine.", "Beat it for an Epic chest."));
        p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new ShopMenu(id, inv, box, Set.of(SAFE, GUARDIAN),
                slot -> dive.host().later(1, () -> chosen(p, s, slot))), dive.screenTitle(theme.shrine())));
    }

    private void chosen(ServerPlayer p, Shrine s, int slot) {
        if (p.containerMenu instanceof ShopMenu) p.closeContainer();
        if (s.state != ShrineState.CHOOSING) return;                    // someone else already chose
        if (slot == SAFE) {
            vault(s, ChestRarity.RARE);
            dive.host().say(p.getGameProfile().getName() + " took the shrine's safe vault: a Rare chest.", ChatFormatting.GREEN);
            return;
        }
        Mob g = dive.spawnShrineGuardian(s.pos, s.cell);
        if (g == null) {                                                // nowhere to stand: the safe vault, then
            vault(s, ChestRarity.RARE);
            return;
        }
        s.guardian = g;
        s.state = ShrineState.GUARDED;
        dive.sound(s.pos, SoundEvents.ELDER_GUARDIAN_CURSE, 0.8f, 1.1f);
        dive.host().say(p.getGameProfile().getName() + " woke the shrine's guardian! Beat it for an Epic chest.", ChatFormatting.LIGHT_PURPLE);
    }

    /** A chest still sealed in a full valve tank: the guide does not send a new player to it. */
    boolean sealed(BlockPos chest) {
        for (Tank t : tanks.values()) if (!t.drained && t.chest.equals(chest)) return true;
        return false;
    }

    /** A shrine's guardian: never let go when the party walks off, or the shrine would wait for it forever. */
    boolean guards(Mob mob) {
        for (Shrine s : shrines) if (s.guardian == mob) return true;
        return false;
    }

    /** Something died: if it was a shrine's guardian, its Epic chest rises. True when it was. */
    boolean died(Mob mob) {
        for (Shrine s : shrines) {
            if (s.guardian != mob || s.state != ShrineState.GUARDED) continue;
            vault(s, ChestRarity.EPIC);
            dive.host().say("The shrine's guardian has fallen: an Epic chest rises from the shrine.", ChatFormatting.LIGHT_PURPLE);
            return true;
        }
        return false;
    }

    private void vault(Shrine s, ChestRarity rarity) {
        s.state = ShrineState.DONE;
        s.guardian = null;
        label(s.pos, 1.4, null, 0);
        dive.addChest(s.pos, rarity, s.cell, s.room, true);
        dive.sound(s.pos, SoundEvents.CONDUIT_ACTIVATE, 1f, 0.8f);
        dive.host().level().sendParticles(ParticleTypes.NAUTILUS, s.pos.getX() + 0.5, s.pos.getY() + 1.2, s.pos.getZ() + 0.5, 60, 0.6, 0.6, 0.6, 0.6);
        AscensionDungeonsLog.LOG.info("[dive] pearl shrine at {} gave a {} chest", s.pos, rarity);
    }

    private InteractionResult valveTurned(ServerPlayer p, Tank t, BlockPos pos) {
        ServerLevel level = dive.host().level();
        if (t.drained) return InteractionResult.FAIL;
        int order = t.valves.indexOf(pos);
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof LeverBlock) || state.getValue(LeverBlock.POWERED)) return InteractionResult.FAIL;
        if (order != t.turned) {
            // A wrong turn: the pressure slams every valve shut again.
            for (BlockPos v : t.valves) {
                BlockState vs = v == null ? null : level.getBlockState(v);
                if (vs != null && vs.getBlock() instanceof LeverBlock) level.setBlock(v, vs.setValue(LeverBlock.POWERED, false), 3);
            }
            t.turned = 0;
            dive.sound(pos, SoundEvents.IRON_DOOR_CLOSE, 1f, 0.6f);
            level.sendParticles(ParticleTypes.BUBBLE_POP, pos.getX() + 0.5, pos.getY() + 0.6, pos.getZ() + 0.5, 20, 0.3, 0.3, 0.3, 0.05);
            p.displayClientMessage(Component.literal("Wrong valve: the pressure slams them all shut. Fewest bands first.").withStyle(ChatFormatting.RED), true);
            return InteractionResult.FAIL;
        }
        level.setBlock(pos, state.setValue(LeverBlock.POWERED, true), 3);
        t.turned++;
        dive.sound(pos, SoundEvents.LEVER_CLICK, 1f, 0.7f + 0.15f * t.turned);
        if (t.turned < t.valves.size()) {
            p.displayClientMessage(Component.literal("The valve turns. " + (t.valves.size() - t.turned) + " to go.").withStyle(ChatFormatting.AQUA), true);
            return InteractionResult.SUCCESS;
        }
        drain(t);
        dive.host().say(p.getGameProfile().getName() + " drained the sealed tank: its chest is open.", ChatFormatting.AQUA);
        return InteractionResult.SUCCESS;
    }

    private void drain(Tank t) {
        t.drained = true;
        ServerLevel level = dive.host().level();
        // Whatever the theme sealed it with (water and glass in Water) goes; anything else standing there is left alone.
        String fill = com.ascensiondungeons.outbreak.AttractionTheme.blockId(theme.tankFill()), wall = com.ascensiondungeons.outbreak.AttractionTheme.blockId(theme.tankWall());
        List<BlockPos> sealed = new ArrayList<>();
        tank(t.chest, theme, (pos, name) -> {
            String id = com.ascensiondungeons.outbreak.AttractionTheme.blockId(name);
            if (id.equals(fill) || id.equals(wall)) sealed.add(pos);
        });
        for (BlockPos pos : sealed) {
            String here = BuiltInRegistries.BLOCK.getKey(level.getBlockState(pos).getBlock()).toString();
            if (here.equals(fill) || here.equals(wall)) level.setBlock(pos, Blocks.AIR.defaultBlockState(), 3);
        }
        level.sendParticles(ParticleTypes.SPLASH, t.chest.getX() + 0.5, t.chest.getY() + 1, t.chest.getZ() + 0.5, 80, 0.8, 0.8, 0.8, 0.1);
        dive.sound(t.chest, SoundEvents.BUCKET_EMPTY, 1f, 0.7f);
        dive.sound(t.chest, SoundEvents.GLASS_BREAK, 0.8f, 0.9f);
    }

    // ---- the merchant -------------------------------------------------------------------------------------------------

    /** A player right-clicked the merchant. */
    void merchantUsed(ServerPlayer p) {
        SimpleContainer box = new SimpleContainer(27);
        fillShop(p, box);
        Set<Integer> buttons = new HashSet<>();
        for (int i = 0; i < goods.size(); i++) buttons.add(GOODS[i]);
        buttons.add(REROLL);
        p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new ShopMenu(id, inv, box, buttons, slot -> buy(p, box, slot)),
                dive.screenTitle(theme.merchant())));
    }

    private void fillShop(ServerPlayer p, SimpleContainer box) {
        int have = essence.balance(p.getUUID());
        box.setItem(INFO, button(Items.PRISMARINE_CRYSTALS, essenceName + ": " + have, ChatFormatting.AQUA,
                "Defeat the dungeon's Pokémon to gather more.", "It fades when the dive ends."));
        for (int i = 0; i < goods.size(); i++) {
            Good g = goods.get(i);
            ItemStack shown = g.stack.copy();
            lore(shown, price(g.cost, have), "Usable in this dive only.");
            box.setItem(GOODS[i], shown);
        }
        box.setItem(REROLL, button(Items.HEART_OF_THE_SEA, "Reroll the capsule in your hand", ChatFormatting.LIGHT_PURPLE,
                "Hold a sealed capsule from this dive: it becomes", "another Pokémon of the same tier.", price(rerollCost, have)));
    }

    private String price(int cost, int have) { return "Costs " + cost + " " + essenceName + (have < cost ? " (you have " + have + ")" : ""); }

    private void buy(ServerPlayer p, SimpleContainer box, int slot) {
        if (slot == REROLL) {
            if (!essence.spend(p.getUUID(), rerollCost)) { short_(p); return; }
            if (!dive.rerollCapsule(p)) essence.add(p.getUUID(), rerollCost);   // nothing to reroll: refund
            else dive.sound(p.blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, 1f, 1.4f);
        } else {
            int i = indexOf(slot);
            if (i < 0 || i >= goods.size()) return;
            Good g = goods.get(i);
            if (p.getInventory().getFreeSlot() < 0) {
                p.displayClientMessage(Component.literal("Your pack is full.").withStyle(ChatFormatting.YELLOW), true);
                return;
            }
            if (!essence.spend(p.getUUID(), g.cost)) { short_(p); return; }
            ItemStack bought = g.stack.copy();
            RunLoot.markDiveOnly(bought, dive.run());
            p.getInventory().add(bought);
            dive.sound(p.blockPosition(), SoundEvents.WANDERING_TRADER_TRADE, 0.8f, 1f);
        }
        fillShop(p, box);
    }

    private void short_(ServerPlayer p) {
        p.displayClientMessage(Component.literal("Not enough " + essenceName + ".").withStyle(ChatFormatting.RED), true);
        dive.sound(p.blockPosition(), SoundEvents.WANDERING_TRADER_NO, 0.8f, 1f);
    }

    private static int indexOf(int slot) { for (int i = 0; i < GOODS.length; i++) if (GOODS[i] == slot) return i; return -1; }

    // ---- the end ------------------------------------------------------------------------------------------------------

    void close() {
        essence.clear();
        pearlsHeld.clear();
        if (merchant != null && !merchant.isRemoved()) merchant.discard();
        merchant = null;
        for (Display.TextDisplay d : labels.values()) if (d != null && !d.isRemoved()) d.discard();
        labels.clear();
        for (Shrine s : shrines) if (s.guardian != null && s.guardian.isAlive()) s.guardian.discard();
    }

    // ---- helpers ------------------------------------------------------------------------------------------------------

    private static boolean near(List<ServerPlayer> players, BlockPos pos, int r) {
        for (ServerPlayer p : players) if (p.blockPosition().distSqr(pos) < r * r) return true;
        return false;
    }

    /** A floating label over a spot; null text removes it. */
    private void label(BlockPos at, double height, String text, int colour) {
        Display.TextDisplay d = labels.get(at);
        if (text == null) {
            if (d != null && !d.isRemoved()) d.discard();
            labels.remove(at);
            labelText.remove(at);
            return;
        }
        if (d == null || d.isRemoved()) {
            d = EntityType.TEXT_DISPLAY.create(dive.host().level());
            if (d == null) return;
            d.moveTo(at.getX() + 0.5, at.getY() + height, at.getZ() + 0.5);
            d.setBillboardConstraints(Display.BillboardConstraints.CENTER);
            d.setViewRange(0.5f);
            d.addTag(LABEL_TAG);
            dive.host().level().addFreshEntity(d);
            labels.put(at, d);
            labelText.remove(at);
        }
        String key = text + "#" + colour;
        if (!key.equals(labelText.get(at))) {
            d.setText(Component.literal(text).withStyle(st -> st.withColor(TextColor.fromRgb(colour))));
            labelText.put(at, key);
        }
    }

    private static ItemStack button(Item item, String name, ChatFormatting colour, String... lore) {
        ItemStack s = new ItemStack(item);
        s.set(DataComponents.CUSTOM_NAME, Component.literal(name).withStyle(Style.EMPTY.withItalic(false).withColor(colour)));
        lore(s, lore);
        return s;
    }

    private static void lore(ItemStack s, String... lines) {
        List<Component> out = new ArrayList<>(s.getOrDefault(DataComponents.LORE, ItemLore.EMPTY).lines());
        for (String l : lines) out.add(Component.literal(l).withStyle(Style.EMPTY.withItalic(false).withColor(ChatFormatting.GRAY)));
        s.set(DataComponents.LORE, new ItemLore(out));
    }

    /** One of the shop's goods from the config: {"item": id, "count": n, "potion": id?, "name": text?}. Empty if unknown. */
    private static ItemStack good(JsonObject o) {
        ResourceLocation id = ResourceLocation.tryParse(Jx.s(o, "item", ""));
        if (id == null || !BuiltInRegistries.ITEM.containsKey(id)) return ItemStack.EMPTY;
        ItemStack s = new ItemStack(BuiltInRegistries.ITEM.get(id), Math.max(1, Jx.i(o, "count", 1)));
        String potion = Jx.s(o, "potion", null);
        if (potion != null) {
            var holder = BuiltInRegistries.POTION.getHolder(ResourceLocation.parse(potion));
            if (holder.isEmpty()) return ItemStack.EMPTY;
            s.set(DataComponents.POTION_CONTENTS, new PotionContents(holder.get()));
        }
        String name = Jx.s(o, "name", null);
        if (name != null) s.set(DataComponents.CUSTOM_NAME, Component.literal(name).withStyle(Style.EMPTY.withItalic(false).withColor(ChatFormatting.AQUA)));
        return s;
    }

    /** For the operator's report. */
    List<String> lines() {
        List<String> out = new ArrayList<>();
        out.add("merchant: " + (merchantAt == null ? "not this dive" : merchantAt.toShortString() + (merchant != null ? " (spawned)" : "")));
        for (Shrine s : shrines) out.add("shrine " + s.pos.toShortString() + ": " + s.state + " " + s.pearls + "/" + PEARLS_NEEDED);
        out.add("pearls left: " + pearls.size());
        for (Map.Entry<Integer, Tank> e : tanks.entrySet())
            out.add("tank " + e.getKey() + " " + e.getValue().chest.toShortString() + ": " + (e.getValue().drained ? "drained" : e.getValue().turned + "/" + e.getValue().valves.size() + " turned"));
        return out;
    }
}
