package com.ascensiondungeons.outbreak;

import static org.junit.jupiter.api.Assertions.*;

import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

class AttractionThemeTest {
    @Test
    void noThemeIsWater() {
        assertEquals(AttractionTheme.WATER, AttractionTheme.of(null));
        assertEquals(AttractionTheme.WATER, AttractionTheme.of(JsonParser.parseString("{\"shrines\": 1}").getAsJsonObject()));
    }

    @Test
    void aThemeNamesOnlyWhatDiffers() {
        AttractionTheme t = AttractionTheme.of(JsonParser.parseString(
                "{\"theme\": {\"merchant\": \"Lantern Pedlar\", \"tokens\": \"soul candles\", \"tankFill\": \"minecraft:soul_fire\", \"tank\": \"\"}}").getAsJsonObject());
        assertEquals("Lantern Pedlar", t.merchant());
        assertEquals("Soul candles", t.Tokens());
        assertEquals("minecraft:soul_fire", t.tankFill());
        assertEquals(AttractionTheme.WATER.tank(), t.tank(), "a blank name keeps Water's");
        assertEquals(AttractionTheme.WATER.shrineBlock(), t.shrineBlock());
    }

    @Test
    void blockIdDropsTheState() {
        assertEquals("minecraft:sea_pickle", AttractionTheme.blockId("minecraft:sea_pickle[pickles=1,waterlogged=false]"));
        assertEquals("minecraft:glass", AttractionTheme.blockId("minecraft:glass"));
    }
}
