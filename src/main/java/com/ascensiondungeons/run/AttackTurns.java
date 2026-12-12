package com.ascensiondungeons.run;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Whose turn it is to attack a target: only so many enemies may be striking one target at a time, whatever wave they came in and
 * however far their moves reach. A strike takes a turn (or renews the attacker's own) for a short hold; an attacker that stops
 * striking loses it, so the turns pass round a crowd by themselves. Strikes on one target are also spaced: after any, the next
 * waits a moment, whoever makes it. Pure, so it is tested without a server.
 */
public final class AttackTurns {
    /** Target -> attacker -> the tick its turn runs out. */
    private final Map<UUID, Map<UUID, Long>> held = new HashMap<>();
    /** Target -> the tick the next strike may come. */
    private final Map<UUID, Long> nextStrike = new HashMap<>();
    private final int limit;
    private final int spacing;

    /**
     * @param limit the most attackers a target has at once; 0 = no limit
     * @param spacing the fewest ticks between two strikes on one target, whoever makes them; 0 = none
     */
    public AttackTurns(int limit, int spacing) {
        if (limit < 0 || spacing < 0) throw new IllegalArgumentException("limit and spacing must not be negative");
        this.limit = limit;
        this.spacing = spacing;
    }

    /** Whether the target was struck too recently for anyone to strike it now. */
    public boolean tooSoon(UUID target, long now) { return now < nextStrike.getOrDefault(target, Long.MIN_VALUE); }

    /** Someone struck the target, with or without a turn: the next strike waits for the spacing. */
    public void struck(UUID target, long now) { if (spacing > 0) nextStrike.put(target, now + spacing); }

    /** Whether this attacker may strike the target now: it holds a turn, or one is free. Takes nothing. */
    public boolean open(UUID target, UUID attacker, long now) {
        if (limit == 0) return true;
        Map<UUID, Long> turns = held.get(target);
        if (turns == null) return true;
        turns.values().removeIf(until -> now >= until);
        return turns.size() < limit || turns.containsKey(attacker);
    }

    /** The attacker is striking: it holds a turn on the target until {@code now + hold}. Ask {@link #open} first. */
    public void take(UUID target, UUID attacker, long now, int hold) {
        if (limit > 0) held.computeIfAbsent(target, t -> new HashMap<>()).put(attacker, now + hold);
    }

    public void clear() {
        held.clear();
        nextStrike.clear();
    }
}
