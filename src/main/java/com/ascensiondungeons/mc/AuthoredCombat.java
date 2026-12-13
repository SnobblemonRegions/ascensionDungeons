package com.ascensiondungeons.mc;

import com.cobblemon.mod.common.api.Priority;
import com.cobblemon.mod.common.api.events.CobblemonEvents;
import com.cobblemon.mod.common.api.moves.Move;
import com.cobblemon.mod.common.entity.pokemon.PokemonEntity;
import com.cobblemon.mod.common.pokemon.Pokemon;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.Vec3;

/**
 * Real-time Pokemon combat inside authored dungeons (Cobblemon). Dungeon Pokemon hunt players and their Pokemon; a
 * player's sent-out Pokemon fight back. Damage is dealt by this class (Cobblemon has no real-time attack of its own),
 * scaled from the Pokemon's level. A player's Pokemon never dies in here: a lethal hit faints it, recalls it and
 * restores its health, and it cannot be sent out again until a cooldown ends. Everything is healed when the run ends.
 * Only constructed when Cobblemon is installed.
 */
public final class AuthoredCombat implements AuthoredBridges.Combat {
    private static final double SIGHT = 26.0;
    private static final double ALLY_SIGHT = 20.0;
    private static final int HIT_INTERVAL = 20;
    private static final double RANGED = 9.0;

    private final int cooldownTicks;
    private final double damageMultiplier;
    private final double moveBaseSeconds;
    private final double moveSecondsPerPower;
    /** Per-side pace and weight: the dungeon's Pokémon act less often than the players', so a fight can be read and answered. */
    private final com.ascensiondungeons.run.CombatTuning tuning;
    /** How fast the dungeon's Pokémon move, as a share of Cobblemon's own speed. */
    private final double enemyMoveSpeedScale;
    /** Ticks a dungeon Pokémon waits after any move before its next move (its plain hit keeps the action gap). 0 = no shared wait. */
    private final int enemyMoveGapTicks;
    private final Map<UUID, Long> nextEnemyMove = new HashMap<>();
    /** Whose turn it is to strike each target: a crowd takes turns instead of all landing their moves together. */
    private final com.ascensiondungeons.run.AttackTurns turns;
    /** Ticks a turn outlasts the attacker's own pause, so one that keeps striking keeps its turn. */
    private static final int TURN_SLACK = 10;
    /** Tag on a boss: it waits for no turn and takes nobody's, and its hits are not capped; its strikes are spaced like any. */
    static final String NO_TURNS = "ascensiondungeons_no_turns";
    /** Keeps a player's Pokémon safe for a moment after it is sent out. */
    private final com.ascensiondungeons.run.EntryGuard entryGuard;
    /** logCombatHits: every landed hit, killing blow and auto-target is logged. */
    private final boolean logHits;
    private final Map<UUID, UUID> loggedTarget = new HashMap<>();
    /** Share of an enemy hit's knockback that a player keeps (0.25 = a quarter). */
    private static final double ENEMY_KNOCKBACK_KEPT = 0.25;
    private static final net.minecraft.resources.ResourceLocation ENEMY_PACE = net.minecraft.resources.ResourceLocation.fromNamespaceAndPath("ascensiondungeons", "enemy_pace");
    private final Set<ServerLevel> watched = new HashSet<>();
    private final Map<UUID, Long> downedUntil = new HashMap<>();
    private final Map<UUID, Long> nextHit = new HashMap<>();
    private final Map<UUID, Pokemon> touched = new HashMap<>();
    private final Map<UUID, Double> empowered = new HashMap<>();
    private final Map<UUID, Map<String, Long>> moveReady = new HashMap<>();
    private final Set<UUID> firstMoveDone = new HashSet<>();
    private final Set<UUID> firstHitTaken = new HashSet<>();
    private final Map<UUID, Integer> kills = new HashMap<>();
    private final AffixFx affixes = AffixFx.tryCreate();
    private final Map<ServerLevel, RealtimeStatus> statuses = new HashMap<>();
    private final Set<UUID> seen = new HashSet<>();
    private final Set<UUID> survived = new HashSet<>();
    private static final Set<String> RECOVERY = Set.of("recover", "roost", "softboiled", "slackoff", "milkdrink", "moonlight", "morningsun", "synthesis", "shoreup", "healorder", "wish");
    private static final Set<String> DRAIN = Set.of("absorb", "megadrain", "gigadrain", "drainpunch", "leechlife", "hornleech", "drainingkiss", "oblivionwing", "paraboliclcharge", "bitterblade", "matchagotcha", "dreameater");

    private volatile AuthoredBridges.Targeting targeting;
    private volatile AuthoredBridges.Movement movement;
    /** How far each Pokémon's own moves work best from: its special attacks reach {@link #RANGED}, its physical ones need a touch. */
    private final Map<UUID, Double> preferredRange = new HashMap<>();

    @Override
    public void targeting(AuthoredBridges.Targeting targeting) { this.targeting = targeting; }

    @Override
    public void movement(AuthoredBridges.Movement movement) { this.movement = movement; }

    /** 7 blocks for a Pokémon whose strongest damaging move is special, 0 for one that must close in. */
    private double preferredRange(Mob attacker) {
        if (!(attacker instanceof PokemonEntity pe)) return 0;
        return preferredRange.computeIfAbsent(attacker.getUUID(), id -> {
            double special = 0, physical = 0;
            for (Move m : pe.getPokemon().getMoveSet().getMoves()) {
                String category = m.getDamageCategory().getName().toLowerCase(java.util.Locale.ROOT);
                if (category.equals("special")) special = Math.max(special, m.getPower());
                else if (category.equals("physical")) physical = Math.max(physical, m.getPower());
            }
            return special > 0 && special >= physical ? RANGED - 2 : 0.0;
        });
    }

    /** Heads for a point (or stands still on it), looking at the target. */
    private static void go(Mob mob, net.minecraft.world.phys.Vec3 to, LivingEntity target, double speed) {
        mob.getLookControl().setLookAt(target);
        if (to.distanceToSqr(mob.position()) < 0.6) { halt(mob); return; }
        try {
            mob.getBrain().setMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET, new net.minecraft.world.entity.ai.memory.WalkTarget(to, (float) speed, 0));
        } catch (RuntimeException ignored) { }
        mob.getNavigation().moveTo(to.x, to.y, to.z, speed);
    }

    /**
     * Care for the players' own Pokémon in a dive: how much of an enemy hit a level 1 one takes (rising to all of it at level 100), and
     * how fast it heals once it has gone {@code regenCalmSeconds} unhurt with no enemy in sight, how long nothing hurts it after it is
     * sent out, and the most one hit from an ordinary enemy and from a boss takes, as a percent of its full health.
     */
    public record AllyCare(double lowLevelDamage, double regenPercentPerSecond, int regenCalmSeconds, int entryGuardTicks, double hitCapPercent, double bossHitCapPercent) {
        public static final AllyCare OFF = new AllyCare(1.0, 0, 6, 0, 100, 100);
    }

    private final AllyCare care;
    private final double bossPlayerHitCapPercent;
    /** When each player's Pokémon last healed, so it heals once a second however often the fight ticks. */
    private final java.util.Map<UUID, Long> lastRegen = new java.util.HashMap<>();
    /** The fraction of an HP each player's Pokémon is still owed by its healing. */
    private final java.util.Map<UUID, Double> regenCarry = new java.util.HashMap<>();
    /**
     * When each player's Pokémon last took damage of any kind. Not vanilla's last-hurt-by-mob time: that skips poison and burns, and is
     * stamped afresh when the attacker dies or is forgotten after 5 seconds, which nearly doubled the wait.
     */
    private final java.util.Map<UUID, Long> lastHurt = new java.util.HashMap<>();

    @Override
    public void empower(Mob creature, double damageMultiplier) { empowered.put(creature.getUUID(), damageMultiplier); }

    @Override
    public double bossHit(ServerPlayer player, double damage) {
        // The game makes a creature's hit on a player half as hard again on Hard, after we hand it over.
        double factor = player.level().getDifficulty() == net.minecraft.world.Difficulty.HARD ? 1.5 : 1.0;
        return com.ascensiondungeons.run.PokemonDamage.bossHitOnPlayer(damage, player.getMaxHealth(), bossPlayerHitCapPercent, factor);
    }

    public AuthoredCombat(int cooldownSeconds, double damageMultiplier, double moveBaseSeconds, double moveSecondsPerPower,
                          com.ascensiondungeons.run.CombatTuning tuning, double enemyMoveSpeedScale, int enemyMoveGapTicks, int enemyAttackersPerTarget, int enemyStrikeSpacingTicks, boolean logHits,
                          AllyCare care, double bossPlayerHitCapPercent) {
        this.bossPlayerHitCapPercent = bossPlayerHitCapPercent;
        this.care = care == null ? AllyCare.OFF : care;
        if (affixes != null) affixes.refreshCaps();
        this.enemyMoveSpeedScale = enemyMoveSpeedScale;
        this.enemyMoveGapTicks = Math.max(0, enemyMoveGapTicks);
        this.turns = new com.ascensiondungeons.run.AttackTurns(enemyAttackersPerTarget, enemyStrikeSpacingTicks);
        this.tuning = tuning == null ? com.ascensiondungeons.run.CombatTuning.defaults() : tuning;
        this.moveBaseSeconds = moveBaseSeconds;
        this.moveSecondsPerPower = moveSecondsPerPower;
        this.cooldownTicks = Math.max(0, cooldownSeconds) * 20;
        this.entryGuard = new com.ascensiondungeons.run.EntryGuard(this.care.entryGuardTicks(), cooldownTicks);
        this.damageMultiplier = damageMultiplier;
        ServerLivingEntityEvents.ALLOW_DAMAGE.register(this::allowDamage);
        ServerLivingEntityEvents.AFTER_DAMAGE.register((entity, source, base, taken, blocked) -> markHurt(entity));
        this.logHits = logHits;
        if (logHits) {
            ServerLivingEntityEvents.AFTER_DAMAGE.register((entity, source, base, taken, blocked) -> logHit(entity, source.getEntity(), taken));
            // AFTER_DAMAGE skips a hit that kills, so killing blows are logged from the death.
            ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
                if (!(entity.level() instanceof ServerLevel level) || !watched.contains(level)) return;
                if (!(entity instanceof PokemonEntity) && !(source.getEntity() instanceof PokemonEntity)) return;
                com.ascensiondungeons.AscensionDungeonsLog.LOG.info("[hit] {} -> {}: killing blow", who(source.getEntity()), who(entity));
            });
        }
        // Dungeons fight in real time: a turn-based Cobblemon battle (thrown ball, challenge) must not open inside a run level.
        CobblemonEvents.BATTLE_STARTED_PRE.subscribe(Priority.HIGHEST, event -> {
            for (ServerPlayer p : event.getBattle().getPlayers()) {
                if (watched.contains(p.serverLevel())) {
                    event.cancel();
                    p.displayClientMessage(Component.literal("Turn-based battles are disabled in dungeons: fight in real time.").withStyle(ChatFormatting.RED), true);
                    break;
                }
            }
            return kotlin.Unit.INSTANCE;
        });
    }

    /**
     * One log line per landed hit in a dive that involves a Pokémon, whoever dealt it (this engine or CobbleStrike): who hit whom, at
     * what levels, the damage taken and the health left, and for a Pokémon its real HP too. For balancing; on with logCombatHits.
     */
    private void logHit(LivingEntity victim, Entity attacker, float taken) {
        if (!(victim.level() instanceof ServerLevel level) || !watched.contains(level)) return;
        if (!(victim instanceof PokemonEntity) && !(attacker instanceof PokemonEntity)) return;
        com.ascensiondungeons.AscensionDungeonsLog.LOG.info("[hit] {} -> {}: {} taken, health {}/{}{}", who(attacker), who(victim),
                String.format("%.1f", taken), String.format("%.1f", victim.getHealth()), String.format("%.1f", victim.getMaxHealth()),
                victim instanceof PokemonEntity pe ? " (HP " + pe.getPokemon().getCurrentHealth() + "/" + pe.getPokemon().getMaxHealth() + ")" : "");
    }

    private static String who(Entity e) {
        if (e == null) return "(none)";
        if (e instanceof PokemonEntity pe) {
            Pokemon p = pe.getPokemon();
            return (p.isPlayerOwned() ? "ally " : "enemy ") + e.getName().getString() + " Lv" + p.getLevel();
        }
        return e.getName().getString();
    }

    /** Whether this is a player's Pokémon that was only just sent out. */
    private boolean guarded(Entity e, long now) {
        return e instanceof PokemonEntity pe && pe.getPokemon().isPlayerOwned()
                && entryGuard.covers(pe.getPokemon().getUuid(), pe.getUUID(), pe.getBeamMode() != 0, now);
    }

    /** Players' Pokemon never drown, and nothing hurts one that was just sent out. A lethal hit: Last Breath / Stubborn leave 1 HP once; otherwise a player's Pokemon faints instead of dying. */
    private boolean allowDamage(LivingEntity entity, net.minecraft.world.damagesource.DamageSource source, float amount) {
        if (!(entity instanceof PokemonEntity pe) || !(pe.level() instanceof ServerLevel level) || !watched.contains(level)) return true;
        Pokemon p = pe.getPokemon();
        // Players' Pokemon wander into deep water on their own, with no easy way to steer them out.
        if (p.isPlayerOwned() && source.is(net.minecraft.tags.DamageTypeTags.IS_DROWNING)) return false;
        if (!source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY) && guarded(pe, level.getServer().getTickCount())) return false;
        boolean lethal = p.isPlayerOwned()
                ? com.ascensiondungeons.run.PokemonDamage.downs(pe.getHealth(), amount, pe.getMaxHealth(), p.getMaxHealth())
                : amount >= pe.getHealth();
        if (!lethal) return true;
        if (affixes != null && survived.add(pe.getUUID())) {
            java.util.List<AffixFx.Eff> eff = affixes.of(p, level);
            boolean last = AffixFx.has(eff, "last_breath");
            int stubborn = AffixFx.percentOf(eff, "stubborn");
            if (last || (stubborn > 0 && pe.getRandom().nextInt(100) < stubborn)) {
                pe.setHealth(1.0f);
                markHurt(pe);                                        // the hit is cancelled, so AFTER_DAMAGE never sees it
                level.sendParticles(net.minecraft.core.particles.ParticleTypes.TOTEM_OF_UNDYING, pe.getX(), pe.getY() + pe.getBbHeight() * 0.5, pe.getZ(), 20, 0.3, 0.4, 0.3, 0.3);
                announce(level, pe, p.getDisplayName(false).getString() + " hung on with 1 HP!");
                return false;
            }
        }
        if (!p.isPlayerOwned()) return true;
        // The hit is cancelled, so AFTER_DAMAGE never logs it, and these are the biggest hits there are.
        if (logHits) com.ascensiondungeons.AscensionDungeonsLog.LOG.info("[hit] {} -> {}: fainted, hit for {} at health {}/{}", who(source.getEntity()), who(pe),
                String.format("%.1f", amount), String.format("%.1f", pe.getHealth()), String.format("%.1f", pe.getMaxHealth()));
        faint(level, pe, p);
        return false;
    }

    private void faint(ServerLevel level, PokemonEntity pe, Pokemon p) {
        long now = level.getServer().getTickCount();
        downedUntil.put(p.getUuid(), now + cooldownTicks);
        p.setCurrentHealth(p.getMaxHealth());
        ServerPlayer owner = p.getOwnerPlayer();
        if (owner != null) {
            owner.sendSystemMessage(Component.literal(p.getDisplayName(false).getString() + " fainted! It can fight again in " + cooldownTicks / 20 + "s.").withStyle(ChatFormatting.RED));
            level.playSound(null, pe.blockPosition(), SoundEvents.ALLAY_DEATH, SoundSource.NEUTRAL, 1f, 0.8f);
        }
        level.getServer().execute(p::recall);
    }

    @Override
    public void tick(ServerLevel level, long now, Collection<? extends Mob> listed) {
        watched.add(level);
        // Every dungeon Pokemon fights, not only the ones the director spawned: anything in the level that no player owns is hostile.
        java.util.List<Mob> hostiles = new java.util.ArrayList<>(listed);
        java.util.Set<UUID> known = new HashSet<>();
        for (Mob m : listed) known.add(m.getUUID());
        for (Entity e : level.getAllEntities()) {
            if (e instanceof PokemonEntity pe && pe.isAlive() && !pe.getPokemon().isPlayerOwned() && known.add(pe.getUUID())) hostiles.add(pe);
        }
        statuses.computeIfAbsent(level, l -> new RealtimeStatus()).tick(now, new StatusSink(level));
        java.util.List<ServerPlayer> players = new java.util.ArrayList<>();
        for (ServerPlayer pl : level.players()) if (pl.isAlive() && !pl.isSpectator() && !pl.isCreative()) players.add(pl);
        java.util.List<PokemonEntity> allies = new java.util.ArrayList<>();
        for (Entity e : level.getAllEntities()) {
            if (e instanceof PokemonEntity pe && pe.isAlive() && pe.getPokemon().isPlayerOwned()) allies.add(pe);
        }
        for (PokemonEntity ally : allies) {
            Pokemon p = ally.getPokemon();
            touched.put(p.getUuid(), p);
            Long until = downedUntil.get(p.getUuid());
            if (until != null) {
                if (now < until) {
                    ServerPlayer owner = p.getOwnerPlayer();
                    if (owner != null) owner.sendSystemMessage(Component.literal(p.getDisplayName(false).getString() + " is recovering for " + (until - now + 19) / 20 + "s.").withStyle(ChatFormatting.GRAY), true);
                    p.recall();
                    continue;
                }
                downedUntil.remove(p.getUuid());
            }
            prepare(ally, level);
            guarded(ally, now);                                      // starts its guard, whether or not anything is near
            if (ally.isBattling()) continue;
            Mob target = null; double best = ALLY_SIGHT * ALLY_SIGHT;
            for (Mob h : hostiles) {
                if (!h.isAlive() || h.level() != level || h.isInvulnerable()) continue;
                double d = ally.distanceToSqr(h);
                if (d < best) { best = d; target = h; }
            }
            if (target == null) regen(ally, p, now);
            // With CobbleStrike, the players command their own Pokémon (move wheel, orders, its AI); the dive only drives enemies.
            if (target == null) continue;
            if (!com.ascensiondungeons.compat.CobbleStrikeDives.present()) { attack(ally, target, now, 2.0 + p.getLevel() * 0.15); continue; }
            // CobbleStrike fights (and picks the moves) only for a Pokémon with a target, which it gets from orders or from someone
            // hitting its trainer; dive enemies go for the Pokémon instead, so it stood there. Give an idle one the nearest enemy:
            // a target it already has (an order, a fight it is in) is never replaced.
            LivingEntity current = ally.getTarget();
            if (current == null || !current.isAlive() || current.level() != level) {
                ally.setTarget(target);
                if (logHits && !target.getUUID().equals(loggedTarget.put(ally.getUUID(), target.getUUID()))) com.ascensiondungeons.AscensionDungeonsLog.LOG.info("[hit] {} targets {} ({} blocks)", who(ally), who(target),
                        String.format("%.1f", Math.sqrt(best)));
            }
        }
        for (Mob h : hostiles) {
            if (!h.isAlive() || h.level() != level) continue;
            LivingEntity target = null; double best = SIGHT * SIGHT;
            java.util.List<LivingEntity> inSight = new java.util.ArrayList<>();
            for (ServerPlayer pl : players) {
                double d = h.distanceToSqr(pl);
                if (d < SIGHT * SIGHT) inSight.add(pl);
                if (d < best) { best = d; target = pl; }
            }
            for (PokemonEntity ally : allies) {
                if (downedUntil.containsKey(ally.getPokemon().getUuid()) || ally.isBattling()) continue;
                double d = h.distanceToSqr(ally);
                if (d < SIGHT * SIGHT) inSight.add(ally);
                if (d < best) { best = d; target = ally; }
            }
            // The dungeon may overrule the nearest target (aggro styles); a fault there must not stop the fight.
            AuthoredBridges.Targeting chooser = targeting;
            if (chooser != null) {
                try { target = chooser.choose(h, inSight, target); }
                catch (RuntimeException e) { com.ascensiondungeons.AscensionDungeonsLog.LOG.error("Targeting failed; using the nearest target", e); }
            }
            if (h instanceof PokemonEntity hp) prepare(hp, level);
            if (target == null) continue;
            int lvl = h instanceof PokemonEntity pe ? pe.getPokemon().getLevel() : 20;
            if (target instanceof net.minecraft.world.entity.player.Player) lvl = playerDamageLevel(h, lvl);
            attack(h, target, now, 2.0 + lvl * 0.1);
        }
    }

    /** Starts a player's Pokémon's calm time over: it was just hurt in a dive. */
    private void markHurt(LivingEntity entity) {
        if (entity instanceof PokemonEntity pe && pe.level() instanceof ServerLevel level && watched.contains(level) && pe.getPokemon().isPlayerOwned())
            lastHurt.put(pe.getPokemon().getUuid(), (long) level.getServer().getTickCount());
    }

    /**
     * Heals a player's Pokémon between fights: once a second, after it has gone unhurt for the calm time, by the configured share of
     * its real HP. Cobblemon redraws the bar from that HP, rounded up; setting the bar here too would count the rounding twice.
     */
    private void regen(PokemonEntity ally, Pokemon p, long now) {
        int max = p.getMaxHealth();
        // Right after a hit the bar can be ahead of the real HP: heal from whichever is lower (a sliver of bar is still 1 HP).
        int hp = Math.min(p.getCurrentHealth(), Math.max(1, (int) (max * ally.getHealth() / ally.getMaxHealth() + 1e-4f)));
        if (care.regenPercentPerSecond() <= 0 || hp <= 0 || hp >= max) return;
        Long hurt = lastHurt.get(p.getUuid());
        if (hurt != null && now - hurt < care.regenCalmSeconds() * 20L) return;
        Long last = lastRegen.get(p.getUuid());
        if (last != null && now - last < 20) return;
        double seconds = last == null || now - last > 40 ? 1 : (now - last) / 20.0;
        lastRegen.put(p.getUuid(), now);
        var healed = com.ascensiondungeons.run.PokemonDamage.regen(hp, regenCarry.getOrDefault(p.getUuid(), 0.0), max, care.regenPercentPerSecond(), seconds);
        regenCarry.put(p.getUuid(), healed.carry());
        p.setCurrentHealth(healed.hp());
    }

    /** Tag prefix on an enemy whose level was matched to the party: the level its hits on players are reckoned at. */
    static final String PLAYER_DAMAGE_LEVEL = "ascensiondungeons_plvl_";

    /** The level an enemy's hits on a player are reckoned at: its authored level when it was matched to the party, else its own. */
    static int playerDamageLevel(Mob enemy, int own) {
        for (String t : enemy.getTags()) {
            if (!t.startsWith(PLAYER_DAMAGE_LEVEL)) continue;
            try { return Integer.parseInt(t.substring(PLAYER_DAMAGE_LEVEL.length())); } catch (NumberFormatException e) { return own; }
        }
        return own;
    }

    /** First time a Pokemon is seen in a fight: Bracing Entry (a short resistance) and Swift Strike (faster movement). */
    private void prepare(PokemonEntity e, ServerLevel level) {
        pace(e);
        steady(e);
        if (affixes == null || !seen.add(e.getUUID())) return;
        java.util.List<AffixFx.Eff> eff = affixes.of(e.getPokemon(), level);
        int bracing = AffixFx.percentOf(eff, "bracing_entry");
        if (bracing > 0 && e.getRandom().nextInt(100) < bracing) {
            e.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.DAMAGE_RESISTANCE, 200, 0));
            announce(level, e, e.getPokemon().getDisplayName(false).getString() + " braced itself!");
        }
        int swift = tuning.swift(AffixFx.percentOf(eff, "swift_strike"), enemy(e));   // an enemy's is capped, as for its attacks
        var speed = e.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED);
        if (swift > 0 && speed != null) {
            speed.addPermanentModifier(new net.minecraft.world.entity.ai.attributes.AttributeModifier(
                    net.minecraft.resources.ResourceLocation.fromNamespaceAndPath("ascensiondungeons", "swift_strike"), swift / 100.0,
                    net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    /**
     * Ticks between two actions of this attacker: the base gap, shortened by Swift Strike. A dungeon creature (anything not a
     * player's Pokémon) never acts faster than the tuning's enemy gap, and its Swift Strike counts only up to the cap.
     */
    private int gap(Mob attacker) {
        boolean enemy = enemy(attacker);
        int swift = 0;
        if (affixes != null && attacker instanceof PokemonEntity pe)
            swift = AffixFx.percentOf(affixes.of(pe.getPokemon(), (ServerLevel) pe.level()), "swift_strike");
        return tuning.actionGap(swift, enemy);
    }

    /**
     * Slows a dungeon Pokémon to the configured share of its own speed, once (a modifier with its own id, so it is never stacked).
     * Cobblemon moves a Pokémon at its walk speed times this attribute, so the modifier holds whatever brain drives it.
     */
    private void pace(PokemonEntity e) {
        if (!enemy(e) || enemyMoveSpeedScale == 1.0) return;
        var speed = e.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED);
        if (speed == null || speed.hasModifier(ENEMY_PACE)) return;
        speed.addPermanentModifier(new net.minecraft.world.entity.ai.attributes.AttributeModifier(ENEMY_PACE, enemyMoveSpeedScale - 1.0,
                net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
    }

    private static final net.minecraft.resources.ResourceLocation STEADY = net.minecraft.resources.ResourceLocation.fromNamespaceAndPath("ascensiondungeons", "dive_steady");

    /**
     * No knockback for any Pokémon in a dive (players' and enemies'): a Wooper's hit shoved a level 100 Arceus about. Full knockback
     * resistance cancels the push of every hit; transient, so it never leaves the dive on a saved Pokémon.
     */
    private static void steady(PokemonEntity e) {
        var resist = e.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.KNOCKBACK_RESISTANCE);
        if (resist == null || resist.hasModifier(STEADY)) return;
        resist.addTransientModifier(new net.minecraft.world.entity.ai.attributes.AttributeModifier(STEADY, 1.0,
                net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_VALUE));
    }

    /** True for a dungeon creature: a wild Pokémon or any mob that is not a player's Pokémon. */
    private static boolean enemy(Mob attacker) {
        return !(attacker instanceof PokemonEntity pe) || !pe.getPokemon().isPlayerOwned();
    }

    /** One damaging action. Every hit goes through {@link #deal}, so affixes and Uniques cannot be skipped. */
    private record Strike(String name, String type, boolean physical, double power, double drain, boolean basic) { }

    /** Whether this attacker must wait for a turn, out of reach: enough other enemies are already on its target. */
    private boolean mustWait(Mob attacker, LivingEntity target, long now) {
        return enemy(attacker) && !attacker.getTags().contains(NO_TURNS) && !turns.open(target.getUUID(), attacker.getUUID(), now);
    }

    /** Whether an enemy must hold its strike for a moment, staying where it is: the target was just struck, or just sent out. */
    private boolean mustHold(Mob attacker, LivingEntity target, long now) {
        return enemy(attacker) && (turns.tooSoon(target.getUUID(), now) || guarded(target, now));
    }

    /** The attacker strikes: an ordinary enemy holds its turn on the target until just after its next action. */
    private void takeTurn(Mob attacker, LivingEntity target, long now) {
        if (!enemy(attacker)) return;
        turns.struck(target.getUUID(), now);
        if (!attacker.getTags().contains(NO_TURNS)) turns.take(target.getUUID(), attacker.getUUID(), now, gap(attacker) + TURN_SLACK);
    }

    /**
     * Picks and fires the best ready move that fits the range, or a recovery move when hurt; false when none is usable. One that is
     * {@code holding} its strike may only recover.
     */
    private boolean useMove(PokemonEntity attacker, LivingEntity target, long now, double damage, boolean holding) {
        if (now < nextHit.getOrDefault(attacker.getUUID(), 0L)) return false;
        boolean enemy = enemy(attacker);
        if (enemy && now < nextEnemyMove.getOrDefault(attacker.getUUID(), 0L)) return false;   // between moves: plain hits only
        boolean near = attacker.getBoundingBox().inflate(1.2).intersects(target.getBoundingBox());
        boolean clear = attacker.distanceToSqr(target) <= RANGED * RANGED && attacker.hasLineOfSight(target);
        Pokemon p = attacker.getPokemon();
        ServerLevel level = (ServerLevel) attacker.level();
        Map<String, Long> ready = moveReady.computeIfAbsent(attacker.getUUID(), k -> new HashMap<>());
        double bestScore = 0; Move best = null; Move recovery = null;
        for (Move m : p.getMoveSet().getMoves()) {
            if (now < ready.getOrDefault(m.getName(), 0L)) continue;
            if (RECOVERY.contains(m.getName())) {
                if (attacker.getHealth() < attacker.getMaxHealth() * 0.6) recovery = m;
                continue;
            }
            double power = m.getPower();
            String category = m.getDamageCategory().getName().toLowerCase(java.util.Locale.ROOT);
            if (power <= 0 || category.equals("status")) continue;
            if (category.equals("physical") ? !near : !clear) continue;
            double score = power * effectiveness(m.getType().getName(), target);
            if (score > bestScore) { bestScore = score; best = m; }
        }
        if (recovery != null) {
            halt(attacker);
            nextHit.put(attacker.getUUID(), now + gap(attacker));
            if (enemy) nextEnemyMove.put(attacker.getUUID(), now + enemyMoveGapTicks);
            ready.put(recovery.getName(), now + (long) tuning.cooldown(240, enemy));
            level.sendParticles(net.minecraft.core.particles.ParticleTypes.HAPPY_VILLAGER, attacker.getX(), attacker.getY() + attacker.getBbHeight() * 0.6, attacker.getZ(), 14, 0.4, 0.4, 0.4, 0.05);
            level.playSound(null, attacker.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.NEUTRAL, 1f, 1.2f);
            announce(level, attacker, p.getDisplayName(false).getString() + " used " + recovery.getDisplayName().getString() + "!");
            heal(attacker, attacker.getMaxHealth() * 0.5, true);
            return true;
        }
        if (best == null || holding) return false;
        takeTurn(attacker, target, now);
        halt(attacker);
        String type = best.getType().getName().toLowerCase(java.util.Locale.ROOT);
        boolean physical = best.getDamageCategory().getName().equalsIgnoreCase("physical");
        Vec3 from = attacker.position().add(0, attacker.getBbHeight() * 0.6, 0);
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.5, 0);
        nextHit.put(attacker.getUUID(), now + gap(attacker));
        if (enemy) nextEnemyMove.put(attacker.getUUID(), now + enemyMoveGapTicks);
        ready.put(best.getName(), now + (long) tuning.cooldown((moveBaseSeconds + best.getPower() * moveSecondsPerPower) * 20, enemy));
        double accuracy = best.getAccuracy();
        if (accuracy > 1.0) accuracy /= 100.0;
        boolean hits = accuracy <= 0 || attacker.getRandom().nextDouble() < accuracy;
        if (physical) MoveFx.melee(level, type, from, to); else MoveFx.ranged(level, type, from, to);
        // With CobbleStrike installed, the move also gets its animation and effects (no-op without it).
        com.ascensiondungeons.compat.CobbleStrikeDives.moveFx(attacker, best.getName(), target);
        double eff = effectiveness(type, target);
        String note = !hits ? " It missed!" : eff >= 2 ? " It's super effective!" : eff <= 0.5 ? " It's not very effective..." : "";
        announce(level, attacker, p.getDisplayName(false).getString() + " used " + best.getDisplayName().getString() + "!" + note);
        if (hits) deal(attacker, target, new Strike(best.getName(), type, physical, best.getPower(), DRAIN.contains(best.getName()) ? 0.5 : 0, false), damage, now);
        return true;
    }

    private static boolean isType(Pokemon p, String type) {
        for (var t : p.getTypes()) if (t.getName().equalsIgnoreCase(type)) return true;
        return false;
    }

    /** Type chart multiplier of an attacking type against a Pokemon target (1.0 against players and other mobs), kept within 0.25..4. */
    private static double effectiveness(String attackType, LivingEntity target) {
        if (!(target instanceof PokemonEntity pe)) return 1.0;
        String type = attackType.toLowerCase(java.util.Locale.ROOT);
        double mult = 1.0;
        for (var t : pe.getPokemon().getTypes()) mult *= MoveFx.effectiveness(type, t.getName().toLowerCase(java.util.Locale.ROOT));
        return Math.max(0.25, Math.min(4.0, mult));
    }

    /** Action-bar line "X used Y!" for the owner of a player's Pokemon, or for every player within 20 blocks of a dungeon one. */
    private static void announce(ServerLevel level, PokemonEntity user, String text) {
        Component line = Component.literal(text).withStyle(ChatFormatting.YELLOW);
        ServerPlayer owner = user.getPokemon().getOwnerPlayer();
        if (owner != null) { owner.displayClientMessage(line, true); return; }
        for (ServerPlayer pl : level.players()) if (pl.distanceToSqr(user) <= 400) pl.displayClientMessage(line, true);
    }

    private boolean hasStatus(LivingEntity e) {
        if (e instanceof PokemonEntity pe && pe.getPokemon().getStatus() != null) return true;
        RealtimeStatus st = statuses.get((ServerLevel) e.level());
        return st != null && st.has(e.getUUID());
    }

    /** Heals a Pokemon, scaled by Last Breath / Titan's Heart / Restorative. */
    private void heal(PokemonEntity e, double amount, boolean fromMove) {
        double scale = affixes == null ? 1.0 : affixes.healing(affixes.of(e.getPokemon(), (ServerLevel) e.level()), fromMove);
        if (amount * scale > 0) e.heal((float) (amount * scale));
    }

    /**
     * The single place real-time damage is dealt (moves, the basic hit): stab, type chart, outgoing and incoming affixes, Uniques,
     * criticals, then the effects of a hit that lands (slow, knockout heal, drain, burn/poison/bleed).
     */
    private boolean deal(Mob attacker, LivingEntity target, Strike s, double base, long now) {
        ServerLevel level = (ServerLevel) attacker.level();
        PokemonEntity ap = attacker instanceof PokemonEntity a ? a : null;
        PokemonEntity tp = target instanceof PokemonEntity t ? t : null;
        Pokemon p = ap == null ? null : ap.getPokemon();
        double eff = effectiveness(s.type(), target);
        double stab = p != null && isType(p, s.type()) ? 1.5 : 1.0;
        double factor = Math.max(0.5, Math.min(3.0, s.power() / 60.0));
        java.util.List<AffixFx.Eff> mine = p != null && affixes != null ? affixes.of(p, level) : java.util.List.of();
        java.util.List<AffixFx.Eff> theirs = tp != null && affixes != null ? affixes.of(tp.getPokemon(), level) : java.util.List.of();
        double affix = 1.0, flat = 0;
        boolean crit = false;
        if (affixes != null) {
            java.util.Set<String> types = new java.util.HashSet<>();
            if (p != null) for (var t : p.getTypes()) types.add(t.getName().toLowerCase(java.util.Locale.ROOT));
            boolean first = ap != null && firstMoveDone.add(ap.getUUID());
            AffixFx.Hit out = new AffixFx.Hit(s.type(), s.physical(), attacker.getHealth() / attacker.getMaxHealth(), hasStatus(attacker),
                    target.getHealth() / target.getMaxHealth(), eff >= 2, first, types, kills.getOrDefault(attacker.getUUID(), 0));
            affix = affixes.outgoing(mine, out);
            if (tp != null) {
                AffixFx.Hit in = new AffixFx.Hit(s.type(), s.physical(), target.getHealth() / target.getMaxHealth(), hasStatus(target),
                        attacker.getHealth() / attacker.getMaxHealth(), eff >= 2, false, java.util.Set.of(), 0);
                affix *= affixes.incoming(theirs, in, firstHitTaken.add(tp.getUUID()));
            }
            int keen = AffixFx.percentOf(mine, "keen_edge");
            if (keen > 0 && attacker.getRandom().nextInt(100) < keen) { crit = true; affix *= 1.5; }
            if (eff >= 2 && AffixFx.has(mine, "titans_heart")) flat = attacker.getMaxHealth() * 0.1;
        }
        boolean enemySide = !(attacker instanceof PokemonEntity ape) || !ape.getPokemon().isPlayerOwned();
        // With CobbleStrike the players' Pokémon hit enemies with the games' formula; an enemy Pokémon's hit on theirs uses it too, so
        // the defender's level and Defense count (a level 50 enemy barely scratches a level 100 Pokémon). Hits on players are unchanged.
        double raw = base * factor * stab * eff;
        if (enemySide && p != null && tp != null && tp.getPokemon().isPlayerOwned() && com.ascensiondungeons.compat.CobbleStrikeDives.present()) {
            Pokemon d = tp.getPokemon();
            double atk = s.physical() ? p.getAttack() : p.getSpecialAttack();
            double def = s.physical() ? d.getDefence() : d.getSpecialDefence();
            // Times CobbleStrike's own scale, as it does for the players' hits (0.5 by default): a bar is not the Pokémon's real HP.
            raw = com.ascensiondungeons.run.PokemonDamage.hit(p.getLevel(), s.power(), atk, def, stab > 1, eff, 0.85 + attacker.getRandom().nextDouble() * 0.15)
                    * com.ascensiondungeons.compat.CobbleStrikeDives.pokemonVsPokemonScale()
                    * com.ascensiondungeons.run.PokemonDamage.defenderScale(d.getLevel(), care.lowLevelDamage());
        }
        float dealt = (float) (tuning.damage(raw * affix * damageMultiplier * empowered.getOrDefault(attacker.getUUID(), 1.0), enemySide) + flat);
        boolean boss = attacker.getTags().contains(NO_TURNS);
        if (enemySide && tp != null && tp.getPokemon().isPlayerOwned())
            dealt = (float) com.ascensiondungeons.run.PokemonDamage.capped(dealt, tp.getMaxHealth(), boss ? care.bossHitCapPercent() : care.hitCapPercent());
        if (enemySide && boss && target instanceof ServerPlayer sp) dealt = (float) bossHit(sp, dealt);
        Vec3 before = target.getDeltaMovement();
        boolean hurt = target.hurt(level.damageSources().mobAttack(attacker), dealt);
        // Enemy hits shove the player far less: keep only a fraction of the knockback the hit added (the rest was pure frustration in playtests).
        if (hurt && enemySide && target instanceof net.minecraft.world.entity.player.Player) {
            Vec3 kick = target.getDeltaMovement().subtract(before);
            target.setDeltaMovement(before.add(kick.scale(ENEMY_KNOCKBACK_KEPT)));
            target.hurtMarked = true;
        }
        Vec3 at = target.position().add(0, target.getBbHeight() * 0.5, 0);
        if (crit) level.sendParticles(net.minecraft.core.particles.ParticleTypes.CRIT, at.x, at.y, at.z, 12, 0.3, 0.3, 0.3, 0.2);
        if (hurt && affixes != null) {
            int slow = AffixFx.percentOf(mine, "ensnaring");
            if (slow > 0 && attacker.getRandom().nextInt(100) < slow) target.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN, 60, 0));
            if (!target.isAlive()) {
                kills.merge(attacker.getUUID(), 1, Integer::sum);
                if (ap != null) heal(ap, ap.getMaxHealth() * affixes.knockoutHeal(mine), false);
            }
        }
        if (hurt && ap != null && s.drain() > 0) heal(ap, dealt * s.drain(), true);
        if (hurt && ap != null && tp != null && target.isAlive() && !s.basic()) inflict(ap, tp, s, mine, theirs, now, level);
        if (LOG) com.ascensiondungeons.AscensionDungeonsLog.LOG.info("Combat: {} used {} on {} for {} (affix x{}) -> {} (hp {})", attacker.getName().getString(), s.name(), target.getName().getString(), dealt, affix, hurt, target.getHealth());
        return hurt;
    }

    /** Burn (Fire moves), poison (Poison moves) and bleed (Rending, Rupture), unless the target's Wardstone stops it. */
    private void inflict(PokemonEntity ap, PokemonEntity tp, Strike s, java.util.List<AffixFx.Eff> mine, java.util.List<AffixFx.Eff> theirs, long now, ServerLevel level) {
        var rnd = ap.getRandom();
        java.util.List<RealtimeStatus.Kind> kinds = new java.util.ArrayList<>();
        if (s.type().equals("fire") && rnd.nextInt(100) < (LOG ? 100 : 10)) kinds.add(RealtimeStatus.Kind.BURN);
        if (s.type().equals("poison") && rnd.nextInt(100) < (LOG ? 100 : 30)) kinds.add(RealtimeStatus.Kind.POISON);
        boolean rupture = AffixFx.has(mine, "rupture") && s.physical();
        if (rupture || (AffixFx.percentOf(mine, "rending") > 0 && rnd.nextInt(100) < 30)) kinds.add(RealtimeStatus.Kind.BLEED);
        RealtimeStatus ledger = statuses.computeIfAbsent(level, l -> new RealtimeStatus());
        for (RealtimeStatus.Kind kind : kinds) {
            int ward = AffixFx.percentOf(theirs, "wardstone");
            if (ward > 0 && rnd.nextInt(100) < ward) { announce(level, tp, tp.getPokemon().getDisplayName(false).getString() + " shrugged off " + kind.label + "!"); continue; }
            RealtimeStatus.Entry e = ledger.apply(tp.getUUID(), kind, ap.getUUID(), ap.getPokemon().getLevel(), now);
            String affixId = kind == RealtimeStatus.Kind.BURN ? "smoldering" : kind == RealtimeStatus.Kind.POISON ? "venomous" : "rending";
            e.potency = 1.0 + Math.min(100, AffixFx.percentOf(mine, affixId)) / 100.0;
            if (kind == RealtimeStatus.Kind.BURN && AffixFx.has(mine, "ashen_heart")) e.potency *= 1.5;
            if (kind == RealtimeStatus.Kind.POISON && AffixFx.has(mine, "creeping_venom")) { e.growth = 0.2; e.maxGrowth = 0.8; }
            if (kind == RealtimeStatus.Kind.BLEED && rupture) e.stackWeights = new double[] {1.0, 0.8, 0.6};
            Pokemon target = tp.getPokemon();
            try {
                if (target.getStatus() == null && kind == RealtimeStatus.Kind.BURN) target.applyStatus(com.cobblemon.mod.common.api.pokemon.status.Statuses.BURN);
                if (target.getStatus() == null && kind == RealtimeStatus.Kind.POISON) target.applyStatus(com.cobblemon.mod.common.api.pokemon.status.Statuses.POISON);
            } catch (RuntimeException ignored) { }
            announce(level, tp, target.getDisplayName(false).getString() + " is " + (kind == RealtimeStatus.Kind.BLEED ? "bleeding" : kind == RealtimeStatus.Kind.BURN ? "burned" : "poisoned") + "!");
        }
    }

    /** One tick of burn/poison/bleed on one target: damage is a share of max HP, never more than a normal hit's budget. */
    private final class StatusSink implements RealtimeStatus.Sink {
        private final ServerLevel level;
        StatusSink(ServerLevel level) { this.level = level; }

        @Override
        public boolean tick(UUID id, RealtimeStatus.Entry e) {
            if (!(level.getEntity(id) instanceof LivingEntity t) || !t.isAlive()) return false;
            double dmg = Math.min(t.getMaxHealth() * e.fraction(), 2.0 + e.applierLevel * 0.15);
            t.hurt(level.damageSources().magic(), (float) dmg);
            if (LOG) com.ascensiondungeons.AscensionDungeonsLog.LOG.info("Status: {} tick on {} for {}", e.kind, t.getName().getString(), dmg);
            var particle = e.kind == RealtimeStatus.Kind.BURN ? net.minecraft.core.particles.ParticleTypes.FLAME
                    : e.kind == RealtimeStatus.Kind.POISON ? net.minecraft.core.particles.ParticleTypes.WITCH : net.minecraft.core.particles.ParticleTypes.DAMAGE_INDICATOR;
            level.sendParticles(particle, t.getX(), t.getY() + t.getBbHeight() * 0.6, t.getZ(), 6, 0.3, 0.4, 0.3, 0.02);
            return t.isAlive();
        }

        @Override
        public void ended(UUID id, RealtimeStatus.Entry e) {
            if (level.getEntity(id) instanceof PokemonEntity pe && e.kind != RealtimeStatus.Kind.BLEED) {
                RealtimeStatus st = statuses.get(level);
                if (st == null || (!st.has(id, RealtimeStatus.Kind.BURN) && !st.has(id, RealtimeStatus.Kind.POISON))) {
                    try { pe.getPokemon().setStatus(null); } catch (RuntimeException ignored) { }
                }
            }
        }
    }

    /** Cobblemon's own brain wanders, rests and follows its owner; push it toward the target on every combat tick so it cannot idle. */
    private static void drive(Mob mob, LivingEntity target, double speed) {
        if (mob instanceof PokemonEntity pe && pe.getPose() == net.minecraft.world.entity.Pose.SLEEPING) pe.setPose(net.minecraft.world.entity.Pose.STANDING);
        try {
            var brain = mob.getBrain();
            brain.setMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET, new net.minecraft.world.entity.ai.memory.WalkTarget(target, (float) speed, 1));
            brain.setMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LOOK_TARGET, new net.minecraft.world.entity.ai.behavior.EntityTracker(target, true));
        } catch (RuntimeException ignored) { }
        mob.getNavigation().moveTo(target, speed);
    }

    /** Stops moving to fire a ranged move or a heal. */
    private static void halt(Mob mob) {
        try { mob.getBrain().eraseMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.WALK_TARGET); } catch (RuntimeException ignored) { }
        mob.getNavigation().stop();
    }

    private static final double WAIT_RADIUS = com.ascensiondungeons.outbreak.Tactics.HOLD_RADIUS;

    /** The next step of a circle round the target, at the distance a waiting enemy holds. */
    private static Vec3 circle(Mob mob, LivingEntity target) {
        double[] at = com.ascensiondungeons.outbreak.Tactics.spacingPoint(mob.getX(), mob.getZ(), target.getX(), target.getZ(), WAIT_RADIUS,
                (mob.getUUID().getLeastSignificantBits() & 1) == 0);
        return new Vec3(at[0], target.getY(), at[1]);
    }

    private void attack(Mob attacker, LivingEntity target, long now, double damage) {
        attacker.setTarget(target);
        attacker.getLookControl().setLookAt(target);
        boolean waiting = mustWait(attacker, target, now);
        boolean holding = waiting || mustHold(attacker, target, now);
        if (attacker instanceof PokemonEntity pe && useMove(pe, target, now, damage, holding)) return;
        // No move ready: the dungeon may want this one somewhere other than in the target's face (keeping range, waiting its turn,
        // flanking, falling back, winding up a charge).
        AuthoredBridges.Movement mover = movement;
        if (mover != null) {
            net.minecraft.world.phys.Vec3 to = null;
            try { to = mover.position(attacker, target, preferredRange(attacker)); }
            catch (RuntimeException e) { com.ascensiondungeons.AscensionDungeonsLog.LOG.error("Movement failed; closing in", e); }
            // Waiting its turn, it circles out of reach instead of standing in the target's face.
            if (waiting && (to == null || to.distanceToSqr(target.position()) < WAIT_RADIUS * WAIT_RADIUS * 0.7)) to = circle(attacker, target);
            if (to != null) { go(attacker, to, target, 1.2); return; }
        }
        if (waiting) { go(attacker, circle(attacker, target), target, 1.2); return; }
        if (!attacker.getBoundingBox().inflate(1.2).intersects(target.getBoundingBox())) {
            drive(attacker, target, 1.2);
            return;
        }
        if (holding || now < nextHit.getOrDefault(attacker.getUUID(), 0L)) return;
        nextHit.put(attacker.getUUID(), now + gap(attacker));
        takeTurn(attacker, target, now);
        // The plain hit is a 40-power strike of the attacker's own type (a non-Pokemon mob: 60-power normal, no stab), so it takes the same affix path.
        String type = "normal";
        double power = 60;
        if (attacker instanceof PokemonEntity pe) {
            for (var t : pe.getPokemon().getTypes()) { type = t.getName().toLowerCase(java.util.Locale.ROOT); break; }
            power = 40;
        }
        deal(attacker, target, new Strike("tackle", type, true, power, 0, true), damage, now);
    }

    @Override
    public String sendOut(ServerPlayer player) {
        var party = com.cobblemon.mod.common.util.PlayerExtensionsKt.party(player);
        Pokemon p = party.get(0);
        if (p == null) return "Your party is empty.";
        if (!(player.level() instanceof ServerLevel level)) return "Not in a server level.";
        PokemonEntity pe = p.sendOut(level, player.position().add(1.5, 0, 0), null, e -> kotlin.Unit.INSTANCE);
        return pe == null ? "Could not send out " + p.getSpecies().getName() : "Sent out " + p.getSpecies().getName();
    }

    @Override
    public String testInflict(ServerPlayer player, String kind) {
        if (!(player.level() instanceof ServerLevel level)) return "Not in a server level.";
        RealtimeStatus.Kind k;
        try { k = RealtimeStatus.Kind.valueOf(kind.toUpperCase(java.util.Locale.ROOT)); } catch (IllegalArgumentException e) { return "Use burn, poison or bleed."; }
        PokemonEntity nearest = null; double best = 400;
        for (Entity e : level.getAllEntities()) {
            if (e instanceof PokemonEntity pe && pe.isAlive() && !pe.getPokemon().isPlayerOwned() && pe.distanceToSqr(player) < best) { best = pe.distanceToSqr(player); nearest = pe; }
        }
        if (nearest == null) return "No dungeon Pokemon within 20 blocks.";
        statuses.computeIfAbsent(level, l -> new RealtimeStatus()).apply(nearest.getUUID(), k, player.getUUID(), 40, level.getServer().getTickCount());
        return "Applied " + k.label + " to " + nearest.getPokemon().getSpecies().getName();
    }

    private static final boolean LOG = Boolean.getBoolean("ascensiondungeons.debug");

    @Override
    public void release(ServerLevel level) {
        watched.remove(level);
        if (!watched.isEmpty()) return;
        for (Pokemon p : touched.values()) {
            try { p.heal(); p.setStatus(null); } catch (RuntimeException ignored) { }
        }
        touched.clear();
        downedUntil.clear();
        lastRegen.clear();
        regenCarry.clear();
        lastHurt.clear();
        nextHit.clear();
        nextEnemyMove.clear();
        turns.clear();
        entryGuard.clear();
        moveReady.clear();
        firstMoveDone.clear();
        firstHitTaken.clear();
        kills.clear();
        if (affixes != null) affixes.clear();
        seen.clear();
        survived.clear();
        statuses.clear();
    }
}
