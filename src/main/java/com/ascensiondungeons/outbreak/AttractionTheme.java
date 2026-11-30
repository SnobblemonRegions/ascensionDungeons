package com.ascensiondungeons.outbreak;

import com.google.gson.JsonObject;

/**
 * How a dungeon dresses its attractions (the hidden merchant, the shrine and its tokens, the sealed tank): names and blocks, from the
 * {@code theme} object of {@code outbreak.json}'s {@code attractions}. Every field falls back to the Water dungeon's, where the
 * attractions were first built, so a dungeon only names what differs. Pure, so it is tested without a server.
 *
 * @param merchant      the merchant's name ("Tidewise Peddler")
 * @param shrine        the shrine's name ("Pearl Shrine")
 * @param token         one token, lower case ("pearl")
 * @param tokens        several tokens, lower case ("pearls")
 * @param shrineBase    the block under the shrine
 * @param shrineBlock   the shrine itself (what players click)
 * @param tokenBlock    a token lying in the Depths (what players click to pick it up)
 * @param tankBase      the block under a sealed tank's chest
 * @param tankWall      the tank's walls and lid (removed when it drains)
 * @param tankFill      what fills the tank over its chest (removed when it drains)
 * @param tank          the tank's label ("Sealed tank")
 * @param valveBase     the block under each valve lever
 */
public record AttractionTheme(String merchant, String shrine, String token, String tokens, String shrineBase, String shrineBlock,
                              String tokenBlock, String tankBase, String tankWall, String tankFill, String tank, String valveBase) {

    public static final AttractionTheme WATER = new AttractionTheme("Tidewise Peddler", "Pearl Shrine", "pearl", "pearls",
            "minecraft:dark_prismarine", "minecraft:conduit", "minecraft:sea_pickle[pickles=1,waterlogged=false]",
            "minecraft:prismarine_bricks", "minecraft:glass", "minecraft:water", "Sealed tank", "minecraft:waxed_cut_copper");

    /** The theme from an {@code attractions} object (its {@code theme} member); Water's for anything it leaves out. */
    public static AttractionTheme of(JsonObject attractions) {
        JsonObject t = attractions != null && attractions.has("theme") && attractions.get("theme").isJsonObject()
                ? attractions.getAsJsonObject("theme") : new JsonObject();
        AttractionTheme w = WATER;
        return new AttractionTheme(s(t, "merchant", w.merchant), s(t, "shrine", w.shrine), s(t, "token", w.token), s(t, "tokens", w.tokens),
                s(t, "shrineBase", w.shrineBase), s(t, "shrineBlock", w.shrineBlock), s(t, "tokenBlock", w.tokenBlock), s(t, "tankBase", w.tankBase),
                s(t, "tankWall", w.tankWall), s(t, "tankFill", w.tankFill), s(t, "tank", w.tank), s(t, "valveBase", w.valveBase));
    }

    /** "Pearls" from "pearls": for the start of a sentence. */
    public String Tokens() { return tokens.isEmpty() ? tokens : Character.toUpperCase(tokens.charAt(0)) + tokens.substring(1); }

    /** The block id of a block state string ("minecraft:sea_pickle" from "minecraft:sea_pickle[pickles=1]"). */
    public static String blockId(String state) {
        int i = state.indexOf('[');
        return i < 0 ? state : state.substring(0, i);
    }

    private static String s(JsonObject o, String key, String fallback) {
        return o.has(key) && o.get(key).isJsonPrimitive() && !o.get(key).getAsString().isBlank() ? o.get(key).getAsString() : fallback;
    }
}
