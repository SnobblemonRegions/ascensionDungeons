package com.ascensiondungeons.mc;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.util.datafix.DataFixTypes;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * Where each player stood before entering a run, kept with the world's saved data (the overworld's
 * {@code data/ascensiondungeons_returns.dat}) so it outlives the run's level and a server restart. A player who logs off inside a run
 * is out of it for good (the run marks them LEFT and deletes its level once empty); without this, their next login falls back to
 * the overworld at the run level's coordinates, in the air or inside rock. Written when a player enters a run, cleared when they are
 * sent back. Server thread only.
 */
public final class ReturnStore extends SavedData {
    private static final String NAME = "ascensiondungeons_returns";
    private static final Factory<ReturnStore> FACTORY = new Factory<>(ReturnStore::new, ReturnStore::load, DataFixTypes.SAVED_DATA_COMMAND_STORAGE);

    /** A place to send a player back to. */
    public record Point(ResourceKey<Level> dimension, double x, double y, double z, float yRot, float xRot) {}

    private final Map<UUID, Point> points = new HashMap<>();

    public static ReturnStore of(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(FACTORY, NAME);
    }

    /** Remembers where a player was before a run; an earlier point is kept (re-entering the same run must not overwrite home). */
    public void putIfAbsent(UUID player, Point point) {
        if (points.putIfAbsent(player, point) == null) setDirty();
    }

    public Point get(UUID player) { return points.get(player); }

    public void remove(UUID player) {
        if (points.remove(player) != null) setDirty();
    }

    public static ReturnStore load(CompoundTag tag, HolderLookup.Provider registries) {
        ReturnStore store = new ReturnStore();
        CompoundTag all = tag.getCompound("players");
        for (String key : all.getAllKeys()) {
            UUID id;
            try { id = UUID.fromString(key); } catch (IllegalArgumentException e) { continue; }
            CompoundTag p = all.getCompound(key);
            ResourceLocation dim = ResourceLocation.tryParse(p.getString("dimension"));
            if (dim == null) continue;
            store.points.put(id, new Point(ResourceKey.create(Registries.DIMENSION, dim), p.getDouble("x"), p.getDouble("y"), p.getDouble("z"),
                    p.getFloat("yRot"), p.getFloat("xRot")));
        }
        return store;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        CompoundTag all = new CompoundTag();
        for (Map.Entry<UUID, Point> e : points.entrySet()) {
            Point p = e.getValue();
            CompoundTag one = new CompoundTag();
            one.putString("dimension", p.dimension().location().toString());
            one.putDouble("x", p.x());
            one.putDouble("y", p.y());
            one.putDouble("z", p.z());
            one.putFloat("yRot", p.yRot());
            one.putFloat("xRot", p.xRot());
            all.put(e.getKey().toString(), one);
        }
        tag.put("players", all);
        return tag;
    }
}
