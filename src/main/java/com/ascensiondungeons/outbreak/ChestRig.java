package com.ascensiondungeons.outbreak;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * An animated chest built from several resource-pack models, one item display per part, and the animations that move them. Plain
 * data and maths, tested without a server.
 *
 * <p>Rig files are written by {@code tools/outbreak/rigkit.py} (and {@code sovereign.py}) into
 * {@code data/ascensiondungeons/chest_rig/<name>.json}: the parts (model number, pivot in model units with 16 = a block and the floor at
 * y 0, the part it rides on, the axis it turns about), the scale the game shows it at, which animation follows which, which parts glow,
 * and every animation baked to one value per game tick in physical units: a part's rotation in degrees about its axis (right-handed),
 * its move in model units, its uniform scale. A display entity blends linearly between transforms sent one tick apart, so playing
 * these values tick by tick reproduces what was checked in Blockbench.
 */
public final class ChestRig {
    /** One moving piece. */
    public record Part(String name, int model, Vector3f pivot, int parent, char axis, boolean glow) {}

    /** The pose of every part: rotation (degrees), move (model units), scale; indexed like {@link #parts()}. */
    public static final class State {
        final float[] rot, scale;
        final float[][] move;

        State(int n) {
            rot = new float[n]; scale = new float[n]; move = new float[n][3];
            Arrays.fill(scale, 1f);
        }

        State(State o) {
            rot = o.rot.clone(); scale = o.scale.clone(); move = new float[o.move.length][];
            for (int i = 0; i < move.length; i++) move[i] = o.move[i].clone();
        }

        public float rot(int part) { return rot[part]; }
        public float scale(int part) { return scale[part]; }
        public float[] move(int part) { return move[part].clone(); }

        @Override public boolean equals(Object o) {
            return o instanceof State s && Arrays.equals(rot, s.rot) && Arrays.equals(scale, s.scale) && Arrays.deepEquals(move, s.move);
        }
        @Override public int hashCode() { return Arrays.hashCode(rot) * 31 + Arrays.hashCode(scale); }
    }

    record Track(float[] rot, float[][] move, float[] scale) {}

    record Anim(boolean loop, int ticks, Map<Integer, Track> tracks) {}

    private final String name;
    private final float scale;
    private final List<Part> parts = new ArrayList<>();
    private final Map<String, Anim> anims = new HashMap<>();
    private final Map<String, String> next = new HashMap<>();

    private ChestRig(JsonObject o) {
        name = o.get("name").getAsString();
        scale = o.has("scale") ? o.get("scale").getAsFloat() : 0.78f;
        Set<String> glow = new java.util.HashSet<>();
        if (o.has("glow")) for (JsonElement e : o.getAsJsonArray("glow")) glow.add(e.getAsString());
        Map<String, Integer> index = new LinkedHashMap<>();
        JsonArray ps = o.getAsJsonArray("parts");
        for (int i = 0; i < ps.size(); i++) index.put(ps.get(i).getAsJsonObject().get("name").getAsString(), i);
        for (JsonElement e : ps) {
            JsonObject p = e.getAsJsonObject();
            String parent = p.has("parent") && !p.get("parent").isJsonNull() ? p.get("parent").getAsString() : null;
            String axis = p.has("axis") && !p.get("axis").isJsonNull() ? p.get("axis").getAsString() : "x";
            String n = p.get("name").getAsString();
            parts.add(new Part(n, p.get("model").getAsInt(), vec(p.getAsJsonArray("pivot")), parent == null ? -1 : index.get(parent),
                    axis.charAt(0), glow.contains(n)));
        }
        if (o.has("next")) for (var e : o.getAsJsonObject("next").entrySet()) next.put(e.getKey(), e.getValue().getAsString());
        for (var e : o.getAsJsonObject("animations").entrySet()) {
            JsonObject a = e.getValue().getAsJsonObject();
            Map<Integer, Track> tracks = new HashMap<>();
            for (var t : a.getAsJsonObject("tracks").entrySet()) {
                JsonObject tr = t.getValue().getAsJsonObject();
                tracks.put(index.get(t.getKey()), new Track(floats(tr, "rot"), moves(tr), floats(tr, "scale")));
            }
            anims.put(e.getKey(), new Anim(a.get("loop").getAsBoolean(), a.get("ticks").getAsInt(), tracks));
        }
    }

    public static ChestRig parse(InputStream in) {
        return new ChestRig(JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject());
    }

    private static final Map<String, ChestRig> LOADED = new HashMap<>();

    /** A rig shipped in the mod jar, read once; null if there is none by that name. */
    public static synchronized ChestRig named(String name) {
        if (LOADED.containsKey(name)) return LOADED.get(name);
        ChestRig rig = null;
        try (InputStream in = ChestRig.class.getResourceAsStream("/data/ascensiondungeons/chest_rig/" + name + ".json")) {
            if (in != null) rig = parse(in);
        } catch (IOException | RuntimeException e) {
            throw new IllegalStateException("chest rig " + name + " is unreadable", e);
        }
        LOADED.put(name, rig);
        return rig;
    }

    /** The Golden Sovereign Vault (the benchmark rig, used by /dungeon rig). */
    public static ChestRig sovereign() { return named("golden_sovereign"); }

    public String name() { return name; }
    public float scale() { return scale; }
    public List<Part> parts() { return parts; }
    public int part(String n) { for (int i = 0; i < parts.size(); i++) if (parts.get(i).name().equals(n)) return i; return -1; }
    public Set<String> animations() { return anims.keySet(); }
    public boolean has(String anim) { return anims.containsKey(anim); }
    public int ticks(String anim) { return anims.get(anim).ticks(); }
    public boolean loops(String anim) { return anims.get(anim).loop(); }
    /** The animation that follows a one-shot one (from the rig file), or null to hold its last pose. */
    public String next(String anim) { return next.get(anim); }
    public State rest() { return new State(parts.size()); }

    /**
     * The pose at a tick of an animation. A looping animation wraps (its last tick equals its first, so the period is one less); a
     * one-shot holds its last tick. Channels the animation does not move keep their values from {@code prev}.
     */
    public State sample(String anim, int tick, State prev) {
        Anim a = anims.get(anim);
        int t = a.loop() ? Math.floorMod(tick, Math.max(1, a.ticks() - 1)) : Math.min(Math.max(tick, 0), a.ticks() - 1);
        State s = new State(prev);
        for (var e : a.tracks().entrySet()) {
            int i = e.getKey(); Track tr = e.getValue();
            if (tr.rot() != null) s.rot[i] = tr.rot()[t];
            if (tr.scale() != null) s.scale[i] = tr.scale()[t];
            if (tr.move() != null) s.move[i] = tr.move()[t].clone();
        }
        return s;
    }

    /** A part's motion in the model's centred frame (model 0..16 is -0.5..0.5), including the parts it rides on. */
    Matrix4f motion(int i, State s) {
        Part p = parts.get(i);
        Vector3f q = local(p.pivot());
        float[] mv = s.move[i];
        Matrix4f m = new Matrix4f().translate(q).translate(mv[0] / 16f, mv[1] / 16f, mv[2] / 16f);
        float r = (float) Math.toRadians(s.rot[i]);
        switch (p.axis()) {
            case 'y' -> m.rotateY(r);
            case 'z' -> m.rotateZ(r);
            default -> m.rotateX(r);
        }
        m.scale(s.scale[i]).translate(-q.x, -q.y, -q.z);
        return p.parent() >= 0 ? motion(p.parent(), s).mul(m) : m;
    }

    /**
     * The transformation matrix for part {@code i}'s item display, the whole rig scaled by {@code k} and standing on the block's floor.
     * An item display draws its model centred and turned half a turn about y inside the transformation, so the motion is worked out
     * in the model's frame and then turned the same half turn: T = Y . fit . motion . Y^-1.
     */
    public Matrix4f transform(int i, State s, float k) {
        Matrix4f fit = new Matrix4f().translate(0, -0.5f + 0.5f * k, 0).scale(k);
        Matrix4f y = new Matrix4f().rotateY((float) Math.PI);
        return new Matrix4f(y).mul(fit).mul(motion(i, s)).mul(new Matrix4f().rotateY((float) -Math.PI));
    }

    /** Where a model-space point (16 = a block) of part {@code i} is drawn, in the entity's frame; for tests and placement checks. */
    public Vector3f place(int i, State s, float k, Vector3f modelPoint) {
        Vector3f p = new Quaternionf().rotateY((float) Math.PI).transform(local(modelPoint));
        return transform(i, s, k).transformPosition(p);
    }

    private static Vector3f local(Vector3f m) { return new Vector3f(m.x / 16f - 0.5f, m.y / 16f - 0.5f, m.z / 16f - 0.5f); }

    private static Vector3f vec(JsonArray a) { return new Vector3f(a.get(0).getAsFloat(), a.get(1).getAsFloat(), a.get(2).getAsFloat()); }

    private static float[] floats(JsonObject o, String k) {
        if (!o.has(k)) return null;
        JsonArray a = o.getAsJsonArray(k);
        float[] f = new float[a.size()];
        for (int i = 0; i < f.length; i++) f[i] = a.get(i).getAsFloat();
        return f;
    }

    private static float[][] moves(JsonObject o) {
        if (!o.has("move")) return null;
        JsonArray a = o.getAsJsonArray("move");
        float[][] f = new float[a.size()][];
        for (int i = 0; i < f.length; i++) { JsonArray v = a.get(i).getAsJsonArray(); f[i] = new float[] {v.get(0).getAsFloat(), v.get(1).getAsFloat(), v.get(2).getAsFloat()}; }
        return f;
    }
}
