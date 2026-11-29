package com.ascensiondungeons.gen.depths;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * One hand-designed room of a dungeon's Depths. It is drawn as ASCII, one plan per height, and the generator stamps it into the
 * middle of a cell in place of one of the stock room shapes. Pure: no Minecraft types.
 *
 * <p>Heights are absolute slab heights: {@code y = 1} is the usual floor, {@code y = 2} the first standing level, and the slab
 * is {@link Depths#HEIGHT} high. A plan lists the rows from north to south; each row runs west to east. The legend:
 * <pre>
 *   ' ' leave as it is (a corridor that was carved through here stays open)     '#' wall
 *   '.' air     '=' floor     '+' accent     'P' pillar     '~' water     'L' a visible lamp     '*' an invisible light
 *   'c' air, and a place for a chest     's' air, and a place to spawn something
 * </pre>
 * A room should be open at the middle of each of its four sides (five wide at standing height) so corridors can reach it; the
 * generator proves every room can be walked to and replaces one that cannot.
 *
 * @param kind      {@code ENTRANCE}, {@code VAULT} or {@code HALL} (any other room): which rooms it may stand in for
 * @param weight    how often it is picked next to the others
 * @param rotatable whether it may be turned by quarter turns (a room that must face one way sets this false)
 * @param autoLight whether the generator may add its own lights; a template that places {@code '*'} itself leaves this false
 * @param doors     which sides the plan is open on, as bits ({@link #NORTH} and so on); a room is only put where every passage
 *                  that reaches its cell can come in through one of its doors
 */
public record RoomTemplate(String id, Depths.Kind kind, int weight, boolean rotatable, boolean autoLight, int doors, int width, int depth,
                           byte[][][] roles, List<int[]> chests, List<int[]> spawns) {
    public static final int NORTH = 1, EAST = 2, SOUTH = 4, WEST = 8, ALL_SIDES = 15;

    /** A block the plan leaves alone. */
    public static final byte KEEP = -1;

    /** The role at a plan position (x east, y up, z south), or {@link #KEEP}. */
    public byte at(int x, int y, int z) {
        if (y < 0 || y >= roles.length) return KEEP;
        return roles[y][z][x];
    }

    /** Reads one template: {"id", "kind", "weight", "rotatable", "autoLight", "layers": {"1": ["row", ...], "2": [...]}}. */
    public static RoomTemplate parse(JsonObject o) {
        String id = o.get("id").getAsString();
        Depths.Kind kind = o.has("kind") ? Depths.Kind.valueOf(o.get("kind").getAsString().toUpperCase()) : Depths.Kind.HALL;
        if (kind != Depths.Kind.ENTRANCE && kind != Depths.Kind.VAULT && kind != Depths.Kind.HALL)
            throw new IllegalArgumentException(id + ": a template's kind is ENTRANCE, VAULT or HALL");
        int weight = o.has("weight") ? o.get("weight").getAsInt() : 1;
        boolean rotatable = !o.has("rotatable") || o.get("rotatable").getAsBoolean();
        boolean autoLight = o.has("autoLight") && o.get("autoLight").getAsBoolean();
        int doors = 0;
        for (char side : (o.has("doors") ? o.get("doors").getAsString() : "NESW").toCharArray()) {
            int bit = "NESW".indexOf(Character.toUpperCase(side));
            if (bit < 0) throw new IllegalArgumentException(id + ": a door is one of N, E, S, W");
            doors |= 1 << bit;
        }
        JsonObject layers = o.getAsJsonObject("layers");
        int width = -1, depth = -1;
        for (Map.Entry<String, JsonElement> e : layers.entrySet()) {
            JsonArray rows = e.getValue().getAsJsonArray();
            if (depth < 0) { depth = rows.size(); width = rows.get(0).getAsString().length(); }
            if (rows.size() != depth) throw new IllegalArgumentException(id + ": layer " + e.getKey() + " has " + rows.size() + " rows, expected " + depth);
            for (JsonElement row : rows)
                if (row.getAsString().length() != width) throw new IllegalArgumentException(id + ": layer " + e.getKey() + " has a row of the wrong width");
        }
        if (width < 1 || depth < 1) throw new IllegalArgumentException(id + ": no layers");
        byte[][][] roles = new byte[Depths.HEIGHT][depth][width];
        for (byte[][] plane : roles) for (byte[] row : plane) java.util.Arrays.fill(row, KEEP);
        List<int[]> chests = new ArrayList<>(), spawns = new ArrayList<>();
        for (Map.Entry<String, JsonElement> e : layers.entrySet()) {
            int y = Integer.parseInt(e.getKey());
            if (y < 0 || y >= Depths.HEIGHT) throw new IllegalArgumentException(id + ": height " + y + " is outside the slab");
            JsonArray rows = e.getValue().getAsJsonArray();
            for (int z = 0; z < depth; z++) {
                String row = rows.get(z).getAsString();
                for (int x = 0; x < width; x++) {
                    char ch = row.charAt(x);
                    roles[y][z][x] = roleOf(id, ch);
                    if (ch == 'c') chests.add(new int[] {x, y, z});
                    if (ch == 's') spawns.add(new int[] {x, y, z});
                }
            }
        }
        return new RoomTemplate(id, kind, Math.max(1, weight), rotatable, autoLight, doors, width, depth, roles, List.copyOf(chests), List.copyOf(spawns));
    }

    /** Reads {"rooms": [ ... ]}. */
    public static List<RoomTemplate> parseAll(JsonObject root) {
        List<RoomTemplate> out = new ArrayList<>();
        for (JsonElement e : root.getAsJsonArray("rooms")) out.add(parse(e.getAsJsonObject()));
        return List.copyOf(out);
    }

    private static byte roleOf(String id, char ch) {
        return switch (ch) {
            case ' ' -> KEEP;
            case '#' -> Depths.WALL;
            case '.', 'c', 's' -> Depths.AIR;
            case '=' -> Depths.FLOOR;
            case '+' -> Depths.ACCENT;
            case 'P' -> Depths.PILLAR;
            case '*' -> Depths.LIGHT;
            case '~' -> Depths.WATER;
            case 'L' -> Depths.LAMP;
            default -> throw new IllegalArgumentException(id + ": unknown plan character '" + ch + "'");
        };
    }

    /** This room turned {@code quarters} clockwise (seen from above, north up). The markers turn with it. */
    public RoomTemplate rotated(int quarters) {
        RoomTemplate t = this;
        for (int q = Math.floorMod(quarters, 4); q > 0; q--) t = t.quarterTurn();
        return t;
    }

    private RoomTemplate quarterTurn() {
        int nw = depth, nd = width;
        byte[][][] out = new byte[roles.length][nd][nw];
        for (int y = 0; y < roles.length; y++)
            for (int z = 0; z < depth; z++)
                for (int x = 0; x < width; x++) out[y][x][nw - 1 - z] = roles[y][z][x];   // (x, z) -> (depth - 1 - z, x)
        return new RoomTemplate(id, kind, weight, rotatable, autoLight, ((doors << 1) | (doors >> 3)) & ALL_SIDES, nw, nd, out, turn(chests), turn(spawns));
    }

    private List<int[]> turn(List<int[]> points) {
        List<int[]> out = new ArrayList<>(points.size());
        for (int[] p : points) out.add(new int[] {depth - 1 - p[2], p[1], p[0]});
        return List.copyOf(out);
    }
}
