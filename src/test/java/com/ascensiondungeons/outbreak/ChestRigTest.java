package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import com.ascensiondungeons.outbreak.ChestRig.State;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import org.joml.Vector3f;
import org.junit.jupiter.api.Test;

class ChestRigTest {
    private static final Path DIR = Path.of("src/main/resources/data/ascensiondungeons/chest_rig");

    private static ChestRig rig(String name) throws Exception {
        try (InputStream in = Files.newInputStream(DIR.resolve(name + ".json"))) { return ChestRig.parse(in); }
    }

    private static List<ChestRig> all() throws Exception {
        List<ChestRig> out = new ArrayList<>();
        try (Stream<Path> s = Files.list(DIR)) {
            for (Path p : s.filter(f -> f.toString().endsWith(".json")).toList()) try (InputStream in = Files.newInputStream(p)) { out.add(ChestRig.parse(in)); }
        }
        return out;
    }

    @Test
    void everyShippedRigIsCompleteAndChainsOnlyToAnimationsItHas() throws Exception {
        List<ChestRig> rigs = all();
        assertTrue(rigs.size() >= 11, "the Golden Sovereign and ten Water rigs");
        for (ChestRig r : rigs) {
            for (String a : List.of("idle", "unlock", "opening", "opened_idle", "closing")) assertTrue(r.has(a), r.name() + " lacks " + a);
            for (String a : r.animations()) {
                String n = r.next(a);
                if (n != null) assertTrue(r.has(n), r.name() + ": " + a + " hands on to a missing " + n);
            }
            assertEquals(0, r.part("base"), r.name() + ": the base is the first part");
            for (ChestRig.Part p : r.parts()) assertTrue(p.model() >= 9900, r.name() + " " + p.name() + " has no model number");
        }
    }

    @Test
    void eachHandOffStartsWhereThePreviousAnimationEnded() throws Exception {
        for (ChestRig r : all()) {
            for (String first : List.of("unlock", "closing")) {
                State s = r.rest();
                for (String a = first; r.next(a) != null; a = r.next(a)) {
                    State end = r.sample(a, r.ticks(a) - 1, s);
                    State start = r.sample(r.next(a), 0, end);
                    for (int i = 0; i < r.parts().size(); i++) {
                        assertEquals(end.rot(i), start.rot(i), 0.25, r.name() + " " + a + " -> " + r.next(a) + " part " + r.parts().get(i).name());
                        assertEquals(end.scale(i), start.scale(i), 0.02, r.name() + " " + a + " -> " + r.next(a) + " part " + r.parts().get(i).name());
                    }
                    s = end;
                    if (a.equals(r.next(a))) break;
                }
            }
        }
    }

    @Test
    void hingedPartsTurnAboutTheirPivotsAndRidersFollow() throws Exception {
        ChestRig r = rig("golden_sovereign");
        int lid = r.part("lid"), gem = r.part("gem");
        State open = r.sample("opened_idle", 0, r.rest());
        Vector3f hinge = r.parts().get(lid).pivot();
        assertTrue(r.place(lid, r.rest(), 0.78f, hinge).distance(r.place(lid, open, 0.78f, hinge)) < 1e-4, "the hinge stays put");
        Vector3f front = new Vector3f(8, 10, 0.5f);
        assertTrue(r.place(lid, open, 0.78f, front).y > r.place(lid, r.rest(), 0.78f, front).y + 0.4f, "the lid's front rises");
        Vector3f g = r.parts().get(gem).pivot();
        assertTrue(r.place(gem, open, 0.78f, g).y > r.place(gem, r.rest(), 0.78f, g).y + 0.3f, "the gem rides the lid");
    }

    @Test
    void theStrongboxHatchSwingsOutwardAndTheClamOpensUpward() throws Exception {
        ChestRig box = rig("water_strongbox");
        int hatch = box.part("hatch");
        State open = box.sample("opened_idle", 0, box.rest());
        Vector3f edge = new Vector3f(5.0f, 5.4f, 0.6f);         // the hatch's far edge, away from its hinge
        // in the entity's frame the chest's front (model -z) is +z: outward means the far edge moves to larger z
        assertTrue(box.place(hatch, open, 0.78f, edge).z > box.place(hatch, box.rest(), 0.78f, edge).z + 0.2f, "the hatch swings out, not in");

        ChestRig clam = rig("water_timer");
        int top = clam.part("top");
        Vector3f lip = new Vector3f(8, 6, 3);
        State gaped = clam.sample("opened_idle", 0, clam.rest());
        assertTrue(clam.place(top, gaped, 0.78f, lip).y > clam.place(top, clam.rest(), 0.78f, lip).y + 0.2f, "the clam's lip lifts");
    }

    @Test
    void aSealedHoardLooksLikeTheLootChestOfItsRarityNotTheTimerClam() {
        for (FeaturePlanner.Kind k : new FeaturePlanner.Kind[] {FeaturePlanner.Kind.HOARD, FeaturePlanner.Kind.NEST_CHEST}) {
            assertEquals("water_loot_epic", ChestLook.rig("water", k, ChestRarity.EPIC, true), k + " while sealed");
            assertEquals("water_loot_epic", ChestLook.rig("water", k, ChestRarity.EPIC, false), k + " once unsealed: no change of look");
        }
        assertEquals("water_timer", ChestLook.rig("water", FeaturePlanner.Kind.TIMER_CHEST, ChestRarity.RARE, true));
    }

    @Test
    void aWaterChestsNameCarriesTheScreenGlyphAndItsOwnNameAndTheFontExistsInThePack() throws Exception {
        String json = ChestLook.screenTitleJson("water", ChestLook.chestName(FeaturePlanner.Kind.CHEST, ChestRarity.RARE));
        var a = com.google.gson.JsonParser.parseString(json).getAsJsonArray();
        var art = a.get(1).getAsJsonObject();
        assertEquals("ascensiondungeons:chest_gui", art.get("font").getAsString());
        assertEquals("", art.get("text").getAsString(), "back to the panel's edge, the water screen, back to the title");
        assertEquals("Rare Chest", a.get(2).getAsJsonObject().get("text").getAsString());
        assertNull(ChestLook.screenTitleJson("dragon", "Chest"), "a type with no screen keeps vanilla's");
        var font = com.google.gson.JsonParser.parseString(Files.readString(Path.of("resourcepack/assets/ascensiondungeons/font/chest_gui.json"))).getAsJsonObject();
        boolean found = false;
        for (var p : font.getAsJsonArray("providers")) {
            var o = p.getAsJsonObject();
            if (o.get("type").getAsString().equals("bitmap") && o.getAsJsonArray("chars").get(0).getAsString().equals("")) {
                found = true;
                assertEquals(168, o.get("height").getAsInt(), "one screen pixel per glyph pixel");
                assertTrue(Files.exists(Path.of("resourcepack/assets/ascensiondungeons/textures/gui/chest/water.png")));
            }
        }
        assertTrue(found, "the water screen glyph is in the pack's font");
    }

    @Test
    void everyRigStandsOnTheFloor() throws Exception {
        for (ChestRig r : all()) {
            assertEquals(-0.5f, r.place(0, r.rest(), r.scale(), new Vector3f(8, 0, 8)).y, 1e-4, r.name());
        }
    }

    @Test
    void loopsWrapAndOneShotsHold() throws Exception {
        ChestRig r = rig("water_loot_epic");
        int n = r.ticks("idle"), gem = r.part("gem");
        assertEquals(r.sample("idle", 3, r.rest()).scale(gem), r.sample("idle", 3 + (n - 1), r.rest()).scale(gem), 1e-6);
        assertEquals(r.sample("opening", r.ticks("opening") - 1, r.rest()), r.sample("opening", 500, r.rest()));
    }
}
