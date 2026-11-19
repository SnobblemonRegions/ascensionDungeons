package com.ascensiondungeons.mc.polymer;

import com.ascensiondungeons.AscensionDungeonsLog;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import eu.pb4.polymer.blocks.api.BlockModelType;
import eu.pb4.polymer.blocks.api.PolymerBlockModel;
import eu.pb4.polymer.blocks.api.PolymerBlockResourceUtils;
import eu.pb4.polymer.blocks.api.PolymerTexturedBlock;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The dungeon block sets as real block ids of their own ({@code ascensiondungeons:water_wall_outer} and so on), done with Polymer so the
 * mod stays server-side: on the server each is a real block, and each client is sent a vanilla block state that Polymer has set aside
 * for it, which the resource pack draws with the set's texture. A client without the pack sees that vanilla state instead.
 *
 * <p>The blocks to register come from {@code data/ascensiondungeons/dungeon_blocks.json} (written by {@code tools/blocks/export_pack.py}
 * together with each block's model and texture), so a new set is data, not code. Only this class touches Polymer's block API;
 * {@code AscensionDungeons} loads it when {@code polymer-core} is installed, and without Polymer the dungeons stay vanilla
 * (see {@code DungeonSkin}).
 */
public final class PolymerDungeonBlocks {
    private PolymerDungeonBlocks() {}

    /** What the glowing "light" block of a set gives off, on the server. Clients still light from the vanilla state they are sent. */
    private static final int GLOW = 12;

    /** One whole-cube block: a real block to the server, and to a client the vanilla state Polymer reserved for its model. */
    static final class DungeonBlock extends Block implements PolymerTexturedBlock {
        private final BlockState clientState;

        DungeonBlock(BlockBehaviour.Properties properties, BlockState clientState) {
            super(properties);
            this.clientState = clientState;
        }

        @Override
        public BlockState getPolymerBlockState(BlockState state) { return clientState; }
    }

    /** Registers every block listed in dungeon_blocks.json, once, during mod initialisation. Returns how many were registered. */
    public static int register() {
        JsonObject listing = listing();
        // Polymer only puts a mod's models and textures into its pack when asked to; without this the pack maps the blocks to models it lacks.
        if (!eu.pb4.polymer.resourcepack.api.PolymerResourcePackUtils.addModAssets("ascensiondungeons")) {
            AscensionDungeonsLog.LOG.warn("Polymer could not add this mod's assets to its resource pack; the dungeon blocks will have no textures");
        }
        int before = PolymerBlockResourceUtils.getBlocksLeft(BlockModelType.FULL_BLOCK);
        int count = 0;
        for (Map.Entry<String, JsonElement> type : listing.entrySet()) {
            JsonArray roles = type.getValue().getAsJsonArray();
            for (JsonElement role : roles) {
                String path = type.getKey() + "_" + role.getAsString();
                ResourceLocation model = ResourceLocation.fromNamespaceAndPath("ascensiondungeons", "block/dungeon/" + path);
                BlockState client = PolymerBlockResourceUtils.requestBlock(BlockModelType.FULL_BLOCK, PolymerBlockModel.of(model));
                if (client == null) {
                    AscensionDungeonsLog.LOG.warn("Polymer has no spare block state left for {}; it will look like stone bricks", path);
                    client = Blocks.STONE_BRICKS.defaultBlockState();
                }
                BlockBehaviour.Properties props = BlockBehaviour.Properties.ofFullCopy(Blocks.STONE_BRICKS);
                if (path.endsWith("_light")) props = props.lightLevel(s -> GLOW);
                Registry.register(BuiltInRegistries.BLOCK, ResourceLocation.fromNamespaceAndPath("ascensiondungeons", path), new DungeonBlock(props, client));
                count++;
            }
        }
        AscensionDungeonsLog.LOG.info("Dungeon block sets: {} Polymer blocks registered; {} spare full-block states left of {}", count,
                PolymerBlockResourceUtils.getBlocksLeft(BlockModelType.FULL_BLOCK), before);
        return count;
    }

    private static JsonObject listing() {
        try (InputStream in = PolymerDungeonBlocks.class.getResourceAsStream("/data/ascensiondungeons/dungeon_blocks.json")) {
            if (in == null) return new JsonObject();
            return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
        } catch (IOException e) {
            throw new IllegalStateException("Cannot read dungeon_blocks.json", e);
        }
    }
}
