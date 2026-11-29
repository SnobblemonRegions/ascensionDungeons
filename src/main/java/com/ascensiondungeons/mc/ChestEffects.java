package com.ascensiondungeons.mc;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustColorTransitionOptions;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import org.joml.Vector3f;

/**
 * Particles, auras and sounds for animated chests, timed to their animation ticks (vanilla particle types only, so every client sees
 * them without mods). Positions are given in the chest's model space (16 = a block, the floor at y 0, the front at -z), which is the
 * world's own orientation for a rig, scaled by the rig's display scale about the block centre.
 *
 * <p>Each chest family has a choreography: the moment of unlocking, the burst as it opens, an aura while it stands open, a settle as it
 * closes. Colours follow the chest: its rarity's colour where it has one.
 */
final class ChestEffects {
    private ChestEffects() {}

    static void at(ChestRigShow s, String anim, int t) {
        String n = s.rig().name();
        if (n.startsWith("water_loot")) loot(s, anim, t, rarityColour(n));
        else if (n.equals("water_timer")) clam(s, anim, t);
        else if (n.equals("water_strongbox")) bell(s, anim, t);
        else if (n.startsWith("water_outbreak")) outbreak(s, anim, t, rarityColour(n));
        else if (n.equals("golden_sovereign")) sovereign(s, anim, t);
    }

    // ---- the Water chests ------------------------------------------------------------------------------------------------

    /** Loot chest: the hasp's clack and the gem's flare; a burst of bubbles from the seam as the lid goes; a rarity-coloured ring of light
     *  rising from the treasure; while open, motes and bubbles drifting up; a puff where the lid lands. */
    private static void loot(ChestRigShow s, String anim, int t, int rgb) {
        switch (anim) {
            case "unlock" -> {
                if (t == 3) { sound(s, SoundEvents.CHAIN_BREAK, 0.6f, 1.4f); burst(s, ParticleTypes.CRIT, 8, 0.6, 8, 5.4, 0.8, 0.15); }
                if (t >= 1 && t <= 6) burst(s, dust(rgb, 0.9f), 3, 0.35, 8, 6.6, 0.6, 0.0);
            }
            case "opening" -> {
                if (t == 4) { sound(s, SoundEvents.CHEST_OPEN, 0.8f, 0.8f); sound(s, SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, 0.6f, 1.1f); }
                if (t >= 4 && t <= 9) line(s, ParticleTypes.BUBBLE, 6, -1, 17, 9.2, 2.0, 0.08);
                if (t >= 10 && t <= 16) ring(s, dust(rgb, 1.3f), 14, 8, 9.4 + (t - 10) * 0.9, 8, 4.5 - (t - 10) * 0.35);
                if (t == 12 && (rgb == RARE || rgb == EPIC)) burst(s, ParticleTypes.END_ROD, rgb == EPIC ? 18 : 10, 1.2, 8, 10.5, 8, 0.06);
                if (t == 14 && rgb == EPIC) burst(s, ParticleTypes.GLOW, 14, 1.6, 8, 10.0, 8, 0.02);
            }
            case "opened_idle" -> {
                if (t % 6 == 0) burst(s, dust(rgb, 0.8f), 2, 2.4, 8, 10.6, 8, 0.0);
                if (t % 9 == 0) burst(s, ParticleTypes.BUBBLE, 2, 2.0, 8, 9.8, 8, 0.02);
                if (t % 20 == 0 && rgb == EPIC) burst(s, ParticleTypes.GLOW, 3, 2.0, 8, 11.0, 8, 0.01);
            }
            case "closing" -> {
                if (t == 12) { sound(s, SoundEvents.CHEST_CLOSE, 0.8f, 0.8f); line(s, ParticleTypes.BUBBLE_POP, 10, -1, 17, 9.0, 1.9, 0.05); }
            }
            case "reward_reveal" -> {
                if (t == 2) { burst(s, ParticleTypes.END_ROD, 14, 1.4, 8, 10.6, 8, 0.08); ring(s, dust(rgb, 1.5f), 20, 8, 10.0, 8, 3.0); }
            }
            default -> {}
        }
    }

    /** Clam: sparks as the padlock bursts, glitter where the chains dissolve, sand kicked up where the lock lands; bubbles out of the
     *  gape, a pearl-white glow and a slow halo round the pearl while it is open. */
    private static void clam(ChestRigShow s, String anim, int t) {
        int pearl = 0xF4E6FF;
        switch (anim) {
            case "unlock" -> {
                if (t == 2) { sound(s, SoundEvents.CHAIN_BREAK, 1f, 0.8f); burst(s, ParticleTypes.CRIT, 12, 0.8, 8, 5.5, 1.6, 0.25); }
                if (t >= 3 && t <= 9) burst(s, ParticleTypes.WAX_OFF, 6, 3.5, 8, 9.5, 8, 0.05);
                if (t == 9) { sound(s, SoundEvents.SAND_FALL, 1f, 1f); burst(s, new BlockParticleOption(ParticleTypes.BLOCK, Blocks.SAND.defaultBlockState()), 14, 0.8, 8, 1.4, 0.4, 0.1); }
            }
            case "opening" -> {
                if (t == 5) sound(s, SoundEvents.SHULKER_OPEN, 0.9f, 0.7f);
                if (t >= 6 && t <= 15) line(s, ParticleTypes.BUBBLE, 5, -1, 17, 6.6, 2.6, 0.08);
                if (t >= 12 && t <= 20) burst(s, dust(pearl, 1.0f), 4, 1.4, 8, 6.5 + (t - 12) * 0.2, 8.5, 0.0);
                if (t == 18) { sound(s, SoundEvents.AMETHYST_BLOCK_CHIME, 1f, 1.4f); burst(s, ParticleTypes.END_ROD, 12, 1.0, 8, 7.4, 8.5, 0.05); }
            }
            case "opened_idle" -> {
                double a = t * 0.31;                            // a slow halo circling the pearl
                point(s, dust(pearl, 0.9f), 8 + 2.2 * Math.cos(a), 7.6 + 0.3 * Math.sin(a * 2), 8.5 + 2.2 * Math.sin(a));
                point(s, dust(0xBFE8FF, 0.7f), 8 - 2.2 * Math.cos(a), 7.6 - 0.3 * Math.sin(a * 2), 8.5 - 2.2 * Math.sin(a));
                if (t % 15 == 0) burst(s, ParticleTypes.GLOW, 2, 1.0, 8, 7.8, 8.5, 0.01);
                if (t % 11 == 0) burst(s, ParticleTypes.BUBBLE, 2, 1.0, 8, 7.0, 8.5, 0.02);
            }
            case "closing" -> { if (t == 15) { sound(s, SoundEvents.SHULKER_CLOSE, 0.9f, 0.7f); line(s, ParticleTypes.BUBBLE_POP, 8, -1, 17, 5.6, 2.6, 0.05); } }
            case "reward_reveal" -> { if (t == 2) { burst(s, ParticleTypes.END_ROD, 16, 1.2, 8, 8.0, 8.5, 0.07); ring(s, dust(pearl, 1.4f), 18, 8, 7.6, 8.5, 2.6); } }
            default -> {}
        }
    }

    /** Diving bell: bubbles hissing out of the hatch seam while the wheel turns, a clank as it stops; a gush of bubbles as the hatch
     *  swings; golden glitter off the hoard while it stands open. */
    private static void bell(ChestRigShow s, String anim, int t) {
        int gold = 0xF2C846;
        switch (anim) {
            case "unlock" -> {
                if (t % 3 == 0 && t <= 15) { ring(s, ParticleTypes.BUBBLE, 8, 8, 5.4, 0.2, 3.3); }
                if (t == 2) sound(s, SoundEvents.GRINDSTONE_USE, 0.7f, 0.6f);
                if (t == 16) { sound(s, SoundEvents.IRON_TRAPDOOR_OPEN, 1f, 0.7f); burst(s, ParticleTypes.CRIT, 10, 0.5, 8, 5.4, -0.4, 0.2); }
            }
            case "opening" -> {
                if (t == 3) { sound(s, SoundEvents.IRON_DOOR_OPEN, 1f, 0.6f); sound(s, SoundEvents.BUBBLE_COLUMN_WHIRLPOOL_INSIDE, 0.7f, 1f); }
                if (t >= 3 && t <= 10) burst(s, ParticleTypes.BUBBLE, 6, 1.2, 8, 5.4, 0.4, 0.12);
                if (t >= 10 && t <= 18) burst(s, dust(gold, 1.1f), 3, 1.6, 8, 4.0 + (t - 10) * 0.25, 2.5, 0.0);
                if (t == 14) burst(s, ParticleTypes.WAX_ON, 10, 1.8, 8, 4.5, 4.0, 0.05);
            }
            case "opened_idle" -> {
                if (t % 7 == 0) burst(s, ParticleTypes.WAX_ON, 2, 1.6, 8, 4.5, 3.5, 0.01);
                if (t % 10 == 0) burst(s, dust(gold, 0.8f), 2, 1.4, 8, 5.5, 2.0, 0.0);
            }
            case "closing" -> { if (t == 11) { sound(s, SoundEvents.IRON_DOOR_CLOSE, 1f, 0.6f); ring(s, ParticleTypes.BUBBLE_POP, 10, 8, 5.4, 0.2, 3.3); } }
            case "reward_reveal" -> { if (t == 2) { burst(s, ParticleTypes.WAX_ON, 16, 1.6, 8, 4.5, 3.5, 0.08); burst(s, dust(gold, 1.4f), 12, 1.4, 8, 5.0, 2.5, 0.0); } }
            default -> {}
        }
    }

    /** Outbreak coffer: crystal-coloured sparks shaken loose while the slab rattles; shreds of kelp and a spiral of crystal light as it
     *  bursts open; while open a slow rising spiral aura in the rarity's colour (with soul light on the epic). */
    private static void outbreak(ChestRigShow s, String anim, int t, int rgb) {
        switch (anim) {
            case "unlock" -> {
                if (t % 3 == 0) { burst(s, dust(rgb, 1.0f), 4, 4.0, 8, 11.5, 8, 0.0); sound(s, SoundEvents.AMETHYST_CLUSTER_HIT, 0.5f, 0.6f + t * 0.03f); }
            }
            case "opening" -> {
                if (t == 4) { sound(s, SoundEvents.AMETHYST_BLOCK_BREAK, 1f, 0.7f); sound(s, SoundEvents.STONE_BREAK, 0.8f, 0.6f); }
                if (t >= 4 && t <= 8) burst(s, new ItemParticleOption(ParticleTypes.ITEM, new ItemStack(Items.KELP)), 6, 2.0, 8, 9.5, 2.0, 0.15);
                if (t >= 5 && t <= 18) {
                    for (int k = 0; k < 3; k++) {
                        double a = t * 0.55 + k * 2.094, r = 5.0 - (t - 5) * 0.25;
                        point(s, transition(rgb, 0xFFFFFF, 1.2f), 8 + r * Math.cos(a), 8.5 + (t - 5) * 0.5, 8 + r * Math.sin(a));
                    }
                }
                if (t == 10 && rgb == EPIC) burst(s, ParticleTypes.REVERSE_PORTAL, 24, 2.5, 8, 9.0, 8, 0.05);
            }
            case "opened_idle" -> {
                double a = t * 0.35;
                for (int k = 0; k < 2; k++) {
                    double ak = a + k * Math.PI;
                    point(s, dust(rgb, 0.9f), 8 + 5.5 * Math.cos(ak), 1.5 + (t % 40) * 0.25, 8 + 5.5 * Math.sin(ak));
                }
                if (t % 12 == 0 && rgb == EPIC) burst(s, ParticleTypes.SOUL, 1, 3.0, 8, 9.0, 8, 0.01);
                if (t % 9 == 0) burst(s, ParticleTypes.BUBBLE, 2, 3.0, 8, 8.5, 8, 0.02);
            }
            case "closing" -> { if (t == 11) { sound(s, SoundEvents.STONE_PLACE, 1f, 0.6f); line(s, new BlockParticleOption(ParticleTypes.BLOCK, Blocks.PRISMARINE.defaultBlockState()), 12, -0.5, 16.5, 8.0, 2.0, 0.1); } }
            case "reward_reveal" -> { if (t == 2) { ring(s, dust(rgb, 1.6f), 24, 8, 9.5, 8, 5.0); burst(s, ParticleTypes.END_ROD, 12, 2.0, 8, 10, 8, 0.06); } }
            default -> {}
        }
    }

    /** The Golden Sovereign keeps a light touch: a gold flare at unlock and a ring as it opens. */
    private static void sovereign(ChestRigShow s, String anim, int t) {
        int gold = 0xF0C64A;
        if (anim.equals("unlock") && t == 2) burst(s, dust(0x36CC76, 1.2f), 10, 0.6, 8, 8.9, 0.4, 0.0);
        if (anim.equals("opening") && t == 12) ring(s, dust(gold, 1.4f), 18, 8, 9.5, 8, 4.0);
        if (anim.equals("opened_idle") && t % 8 == 0) burst(s, dust(gold, 0.8f), 2, 3.0, 8, 9.0, 8, 0.0);
    }

    // ---- helpers ---------------------------------------------------------------------------------------------------------

    private static final int RARE = com.ascensiondungeons.outbreak.ChestRarity.RARE.colour();
    private static final int EPIC = com.ascensiondungeons.outbreak.ChestRarity.EPIC.colour();

    private static int rarityColour(String rigName) {
        for (com.ascensiondungeons.outbreak.ChestRarity r : com.ascensiondungeons.outbreak.ChestRarity.values())
            if (rigName.endsWith("_" + r.name().toLowerCase())) return r.colour();
        return 0xFFFFFF;
    }

    private static DustParticleOptions dust(int rgb, float size) {
        return new DustParticleOptions(new Vector3f(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f), size);
    }

    private static DustColorTransitionOptions transition(int from, int to, float size) {
        return new DustColorTransitionOptions(new Vector3f(((from >> 16) & 255) / 255f, ((from >> 8) & 255) / 255f, (from & 255) / 255f),
                new Vector3f(((to >> 16) & 255) / 255f, ((to >> 8) & 255) / 255f, (to & 255) / 255f), size);
    }

    /** A model-space point (16 = a block) of this chest, in the world. */
    private static double[] world(ChestRigShow s, double mx, double my, double mz) {
        float k = s.rig().scale();
        BlockPos p = s.pos();
        return new double[] {p.getX() + 0.5 + (mx / 16 - 0.5) * k, p.getY() + my / 16 * k, p.getZ() + 0.5 + (mz / 16 - 0.5) * k};
    }

    private static void point(ChestRigShow s, ParticleOptions o, double mx, double my, double mz) {
        double[] w = world(s, mx, my, mz);
        s.level().sendParticles(o, w[0], w[1], w[2], 1, 0, 0, 0, 0);
    }

    /** {@code n} particles spread over a cube of half-size {@code spread} model units round a point. */
    private static void burst(ChestRigShow s, ParticleOptions o, int n, double spread, double mx, double my, double mz, double speed) {
        double[] w = world(s, mx, my, mz);
        double d = spread / 16 * s.rig().scale();
        s.level().sendParticles(o, w[0], w[1], w[2], n, d, d, d, speed);
    }

    /** {@code n} particles along the front seam from x0 to x1 at height y, depth z. */
    private static void line(ChestRigShow s, ParticleOptions o, int n, double x0, double x1, double y, double z, double speed) {
        for (int i = 0; i < n; i++) {
            double x = x0 + (x1 - x0) * (i + 0.5) / n;
            double[] w = world(s, x, y, z);
            s.level().sendParticles(o, w[0], w[1], w[2], 1, 0.02, 0.02, 0.02, speed);
        }
    }

    /** A horizontal ring of {@code n} particles of radius {@code r} model units round (cx, y, cz); for z-facing rings pass y as the
     *  centre height and cz as the plane (a vertical ring in x-y when {@code cz} is small, as round the bell's hatch). */
    private static void ring(ChestRigShow s, ParticleOptions o, int n, double cx, double y, double cz, double r) {
        boolean vertical = cz < 1.0;                     // a ring on the chest's front face
        for (int i = 0; i < n; i++) {
            double a = 2 * Math.PI * i / n;
            double[] w = vertical ? world(s, cx + r * Math.cos(a), y + r * Math.sin(a), cz) : world(s, cx + r * Math.cos(a), y, cz + r * Math.sin(a));
            s.level().sendParticles(o, w[0], w[1], w[2], 1, 0, 0, 0, 0);
        }
    }

    private static void sound(ChestRigShow s, SoundEvent e, float vol, float pitch) {
        double[] w = world(s, 8, 6, 8);
        s.level().playSound(null, w[0], w[1], w[2], e, SoundSource.BLOCKS, vol, pitch);
    }
}
