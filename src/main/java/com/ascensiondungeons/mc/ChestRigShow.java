package com.ascensiondungeons.mc;

import com.ascensiondungeons.outbreak.ChestLook;
import com.ascensiondungeons.outbreak.ChestRig;
import com.mojang.math.Transformation;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Brightness;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * An animated chest in the world: one item display per {@link ChestRig} part, moved every tick to the next baked pose with a one-tick
 * interpolation, so the client blends smoothly. A display is only sent a change when its pose changed.
 *
 * <p>Each tick also hands (rig, animation, tick) to {@link ChestEffects}, which plays the particles and sounds timed to that moment.
 * Displays carry {@link #TAG}; leftovers after a restart are swept by {@link #sweep}.
 */
public final class ChestRigShow {
    public static final String TAG = "ascensiondungeons_rig";
    private static final List<ChestRigShow> LIVE = new ArrayList<>();

    private final ServerLevel level;
    private final ChestRig rig;
    private final float scale;
    private final BlockPos pos;
    private final Display.ItemDisplay[] parts;
    private final Transformation[] sent;
    private String anim = "idle";
    private int tick;
    private ChestRig.State state;
    /** What the effects should colour themselves by (the chest's rarity colour), 0 for none. */
    int colour;

    private ChestRigShow(ServerLevel level, ChestRig rig, float scale, BlockPos pos) {
        this.level = level; this.rig = rig; this.scale = scale; this.pos = pos;
        this.parts = new Display.ItemDisplay[rig.parts().size()];
        this.sent = new Transformation[parts.length];
        this.state = rig.rest();
    }

    /** Puts a rig on a block, its front facing north like the plain chest models, resting in {@code startAnim}. */
    public static ChestRigShow spawn(ServerLevel level, BlockPos pos, ChestRig rig, float scale, String startAnim) {
        ChestRigShow show = new ChestRigShow(level, rig, scale, pos.immutable());
        for (int i = 0; i < show.parts.length; i++) {
            ChestRig.Part p = rig.parts().get(i);
            Display.ItemDisplay d = EntityType.ITEM_DISPLAY.create(level);
            if (d == null) { show.remove(); return null; }
            d.moveTo(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 180f, 0f);
            d.setItemTransform(ItemDisplayContext.NONE);
            ItemStack stack = new ItemStack(BuiltInRegistries.ITEM.get(ResourceLocation.parse(ChestLook.DISPLAY_ITEM)));
            stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(p.model()));
            d.setItemStack(stack);
            d.setViewRange(1.0f);
            d.setTransformationInterpolationDuration(1);
            if (p.glow()) d.setBrightnessOverride(new Brightness(13, 15));
            d.addTag(TAG);
            level.addFreshEntity(d);
            show.parts[i] = d;
        }
        if (startAnim != null && rig.has(startAnim)) show.anim = startAnim;
        show.state = rig.sample(show.anim, 0, show.state);
        show.apply();
        LIVE.add(show);
        return show;
    }

    public static ChestRigShow spawn(ServerLevel level, BlockPos pos, ChestRig rig, float scale) { return spawn(level, pos, rig, scale, "idle"); }

    /** Starts an animation from its first tick; one-shots then hand on as the rig file says. */
    public void play(String animation) {
        if (!rig.has(animation)) return;
        anim = animation;
        tick = 0;
    }

    public ChestRig rig() { return rig; }
    public BlockPos pos() { return pos; }
    public String playing() { return anim; }
    public ServerLevel level() { return level; }
    public boolean removed() { return parts.length == 0 || parts[0] == null || parts[0].isRemoved(); }

    private boolean alive() {
        for (Display.ItemDisplay d : parts) if (d == null || d.isRemoved()) return false;
        return true;
    }

    private void step() {
        state = rig.sample(anim, tick, state);
        apply();
        ChestEffects.at(this, anim, tick);
        tick++;
        if (!rig.loops(anim) && tick >= rig.ticks(anim)) {
            String n = rig.next(anim);
            if (n != null && !n.equals(anim)) { anim = n; tick = 0; } else tick = rig.ticks(anim) - 1;
        }
    }

    private void apply() {
        for (int i = 0; i < parts.length; i++) {
            Transformation t = new Transformation(rig.transform(i, state, scale));
            if (t.equals(sent[i])) continue;
            parts[i].setTransformation(t);
            parts[i].setTransformationInterpolationDelay(0);      // (re)start the one-tick blend from where the client is now
            sent[i] = t;
        }
    }

    public void remove() {
        for (Display.ItemDisplay d : parts) if (d != null && !d.isRemoved()) d.discard();
        LIVE.remove(this);
    }

    /** Runs every live rig one tick; rigs whose displays were unloaded or removed are dropped. */
    public static void tickAll() {
        for (ChestRigShow s : new ArrayList<>(LIVE)) {
            if (!s.alive()) { s.remove(); continue; }
            s.step();
        }
    }

    /** The live rig nearest a point within {@code range} blocks, or null. */
    public static ChestRigShow nearest(ServerLevel level, Vec3 at, double range) {
        ChestRigShow best = null; double bd = range * range;
        for (ChestRigShow s : LIVE) {
            if (s.level != level || s.removed()) continue;
            double d = s.parts[0].distanceToSqr(at);
            if (d < bd) { bd = d; best = s; }
        }
        return best;
    }

    /** Removes every rig display near a point, live or left over from before a restart. */
    public static int sweep(ServerLevel level, Vec3 at, double range) {
        int n = 0;
        for (ChestRigShow s : new ArrayList<>(LIVE)) {
            if (s.level == level && !s.removed() && s.parts[0].distanceToSqr(at) < range * range) { s.remove(); n++; }
        }
        for (Display d : level.getEntitiesOfClass(Display.class, new AABB(at, at).inflate(range), d -> d.getTags().contains(TAG))) { d.discard(); n++; }
        return n;
    }

    public static void clearAll() {
        for (ChestRigShow s : new ArrayList<>(LIVE)) s.remove();
    }
}
