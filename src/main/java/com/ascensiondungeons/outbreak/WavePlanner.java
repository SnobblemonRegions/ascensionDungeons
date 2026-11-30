package com.ascensiondungeons.outbreak;

/**
 * How many enemies an Outbreak wave adds. Pure maths.
 *
 * @param base           enemies in a stage-0 wave for one player
 * @param perStage       extra enemies per Outbreak stage
 * @param perExtraPlayer extra enemies per player beyond the first
 * @param maxAlive       a solo party never has more than this many enemies alive: a wave waits until the last one has been thinned
 * @param maxAlivePerExtraPlayer how much more a larger party may face at once, per player beyond the first
 */
public record WavePlanner(int base, int perStage, int perExtraPlayer, int maxAlive, int maxAlivePerExtraPlayer) {
    public WavePlanner {
        if (base < 0 || perStage < 0 || perExtraPlayer < 0 || maxAlivePerExtraPlayer < 0) throw new IllegalArgumentException("wave sizes must not be negative");
        if (maxAlive < 1) throw new IllegalArgumentException("maxAlive must be at least 1");
    }

    /** With no allowance for extra players (older settings). */
    public WavePlanner(int base, int perStage, int perExtraPlayer, int maxAlive) { this(base, perStage, perExtraPlayer, maxAlive, 0); }

    /** The most enemies a party of this size faces alive at once. */
    public int cap(int players) { return maxAlive + maxAlivePerExtraPlayer * Math.max(0, players - 1); }

    public int count(int stage, int players, int alive) {
        if (players < 1) return 0;
        int wanted = base + perStage * Math.max(0, stage) + perExtraPlayer * (players - 1);
        return Math.max(0, Math.min(wanted, cap(players) - Math.max(0, alive)));
    }
}
