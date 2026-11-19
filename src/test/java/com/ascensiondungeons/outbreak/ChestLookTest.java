package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.Set;
import org.junit.jupiter.api.Test;

class ChestLookTest {
    private static Set<Integer> everyModelTheCodeCanShow() {
        Set<Integer> ids = new HashSet<>();
        for (ChestRarity r : ChestRarity.values()) {
            ids.add(ChestLook.model(FeaturePlanner.Kind.CHEST, r, false));
            ids.add(ChestLook.model(FeaturePlanner.Kind.OUTBREAK_CHEST, r, false));
        }
        ids.add(ChestLook.model(FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, true));
        ids.add(ChestLook.model(FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, false));
        ids.add(ChestLook.model(FeaturePlanner.Kind.STRONGBOX, ChestRarity.EPIC, false));
        return ids;
    }

    /** The models of every dungeon type that has chests of its own, as the code would show them. */
    private static Set<Integer> everyTypedModelTheCodeCanShow() {
        Set<Integer> ids = new HashSet<>();
        for (String type : ChestLook.TYPES) {
            for (ChestRarity r : ChestRarity.values()) {
                ids.add(ChestLook.model(type, FeaturePlanner.Kind.CHEST, r, false));
                ids.add(ChestLook.model(type, FeaturePlanner.Kind.OUTBREAK_CHEST, r, false));
            }
            ids.add(ChestLook.model(type, FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, true));
            ids.add(ChestLook.model(type, FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, false));
            ids.add(ChestLook.model(type, FeaturePlanner.Kind.STRONGBOX, ChestRarity.EPIC, false));
        }
        return ids;
    }

    @Test
    void aTypeWithItsOwnChestsGetsItsOwnBlockOfNumbers() {
        assertEquals(ChestLook.TYPES.size() * ChestLook.SLOTS, everyTypedModelTheCodeCanShow().size(), "every state of every type is a different model");
        for (int id : everyTypedModelTheCodeCanShow()) {
            int index = (id - ChestLook.TYPE_BASE) / ChestLook.TYPE_BLOCK;
            assertTrue(id >= ChestLook.TYPE_BASE && index < ChestLook.TYPES.size(), "inside its type's block: " + id);
            assertFalse(everyModelTheCodeCanShow().contains(id), "never a generic chest's number: " + id);
        }
        // A type with no set of its own, and a feature with no chest, keep what they had.
        assertEquals(ChestLook.model(FeaturePlanner.Kind.CHEST, ChestRarity.RARE, false), ChestLook.model("fire", FeaturePlanner.Kind.CHEST, ChestRarity.RARE, false));
        assertEquals(ChestLook.model(FeaturePlanner.Kind.CHEST, ChestRarity.RARE, false), ChestLook.model(null, FeaturePlanner.Kind.CHEST, ChestRarity.RARE, false));
        assertEquals(0, ChestLook.model("water", FeaturePlanner.Kind.ALTAR, null, false));
        assertNotEquals(ChestLook.model("water", FeaturePlanner.Kind.CHEST, ChestRarity.RARE, false), ChestLook.model(FeaturePlanner.Kind.CHEST, ChestRarity.RARE, false));
    }

    @Test
    void everyChestStateHasItsOwnModel() {
        assertEquals(11, everyModelTheCodeCanShow().size());
        assertEquals(0, ChestLook.model(FeaturePlanner.Kind.ALTAR, null, false));
        assertEquals(0, ChestLook.model(FeaturePlanner.Kind.PORTAL, null, false));
        assertNotEquals(ChestLook.model(FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, true), ChestLook.model(FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, false));
    }

    /** The committed resource pack maps exactly the ids the code shows, and every model and texture it names exists. */
    @Test
    void theResourcePackMatchesTheCode() throws Exception {
        Path pack = Path.of("resourcepack");
        Path overrides = pack.resolve("assets/minecraft/models/item/popped_chorus_fruit.json");
        assertTrue(Files.exists(overrides), "run: python tools/outbreak/make_chest_pack.py resourcepack");
        JsonObject root = JsonParser.parseString(Files.readString(overrides)).getAsJsonObject();
        Set<Integer> inPack = new HashSet<>();
        for (JsonElement e : root.getAsJsonArray("overrides")) {
            JsonObject o = e.getAsJsonObject();
            inPack.add(o.getAsJsonObject("predicate").get("custom_model_data").getAsInt());
            String model = o.get("model").getAsString();
            assertTrue(model.startsWith("ascensiondungeons:chest/"), model);
            String name = model.substring("ascensiondungeons:chest/".length());
            Path modelFile = pack.resolve("assets/ascensiondungeons/models/chest/" + name + ".json");
            assertTrue(Files.exists(modelFile), modelFile.toString());
            JsonObject m = JsonParser.parseString(Files.readString(modelFile)).getAsJsonObject();
            JsonObject shape = m;                                   // a reskin takes its geometry from its parent
            while (!shape.has("elements") && shape.has("parent")) {
                String parent = shape.get("parent").getAsString().replace("ascensiondungeons:", "");
                shape = JsonParser.parseString(Files.readString(pack.resolve("assets/ascensiondungeons/models/" + parent + ".json"))).getAsJsonObject();
            }
            int min = o.getAsJsonObject("predicate").get("custom_model_data").getAsInt() >= 9900 ? 1 : 3;   // a rig's moving part may be small
            assertTrue(shape.has("elements") && shape.getAsJsonArray("elements").size() >= min, name + " has geometry");
            String texture = m.getAsJsonObject("textures").get("0").getAsString();
            assertTrue(Files.exists(pack.resolve("assets/ascensiondungeons/textures/" + texture.substring("ascensiondungeons:".length()) + ".png")), texture);
        }
        Set<Integer> expected = new HashSet<>(everyModelTheCodeCanShow());
        expected.addAll(everyTypedModelTheCodeCanShow());
        try (var rigs = Files.list(Path.of("src/main/resources/data/ascensiondungeons/chest_rig"))) {   // every animated chest's parts
            for (Path p : rigs.filter(f -> f.toString().endsWith(".json")).toList())
                try (var in = Files.newInputStream(p)) { for (ChestRig.Part part : ChestRig.parse(in).parts()) expected.add(part.model()); }
        }
        assertEquals(expected, inPack);
        assertTrue(ChestLook.DISPLAY_ITEM.endsWith("popped_chorus_fruit"));
    }
}
