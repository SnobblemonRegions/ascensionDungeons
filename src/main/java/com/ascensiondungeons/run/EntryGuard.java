package com.ascensiondungeons.run;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * A player's Pokémon cannot be hurt for a moment after it is sent out, so a crowd with its moves ready cannot fell it before its
 * trainer can give an order. Recalling it and sending it straight back does not renew that: each Pokémon earns it again only after a
 * rest. Pure, so it is tested without a server.
 */
public final class EntryGuard {
    /** One send-out: the entity it came out as, when its guard ends, and when a later send-out may be guarded again. */
    private record Entry(UUID body, long until, long again) { }

    private final Map<UUID, Entry> entries = new HashMap<>();
    private final int ticks;
    private final int rest;

    /**
     * @param ticks how long a send-out is guarded; 0 = never
     * @param rest ticks from the start of one guard before the same Pokémon can have another
     */
    public EntryGuard(int ticks, int rest) {
        if (ticks < 0 || rest < 0) throw new IllegalArgumentException("ticks and rest must not be negative");
        this.ticks = ticks;
        this.rest = rest;
    }

    /**
     * Whether the Pokémon is guarded now. Ask every combat tick: the first time a new body is seen starts its guard.
     *
     * @param body the entity it is out as; every send-out makes a new one
     * @param arriving still coming out of its ball: the guard's time starts when that ends
     */
    public boolean covers(UUID pokemon, UUID body, boolean arriving, long now) {
        if (ticks == 0) return false;
        Entry e = entries.get(pokemon);
        if (e == null || !e.body().equals(body)) {
            e = e == null || now >= e.again() ? new Entry(body, now + ticks, now + rest) : new Entry(body, now, e.again());
            entries.put(pokemon, e);
        } else if (arriving && now < e.until()) {
            e = new Entry(body, now + ticks, now + rest);
            entries.put(pokemon, e);
        }
        return now < e.until();
    }

    public void clear() { entries.clear(); }
}
