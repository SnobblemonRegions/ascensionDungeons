package com.ascensiondungeons.mc;

import com.ascensiondungeons.gen.DistrictGrid;
import com.ascensiondungeons.gen.Template;
import com.ascensiondungeons.run.EndReason;
import com.ascensiondungeons.run.Run;
import com.ascensiondungeons.run.RunManager;
import com.ascensiondungeons.run.StartResult;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.Supplier;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/** /dungeon start [players] | leave | status, and operator tools: list, end, retry. */
public final class DungeonCommands {
    private final Supplier<RunManager> manager;

    public DungeonCommands(Supplier<RunManager> manager) { this.manager = manager; }

    public void register(CommandDispatcher<CommandSourceStack> d) {
        // /dive: the way in for players. A picker of the type dungeons, and a party made by invitation.
        d.register(Commands.literal("dive").requires(s -> { DiveEntry e = DiveEntry.current; return e == null || e.openToAll() || s.hasPermission(2); })
                .executes(ctx -> { DiveEntry e = entry(ctx); if (e == null) return 0; e.open(ctx.getSource().getPlayerOrException()); return 1; })
                .then(Commands.literal("invite").then(Commands.argument("player", EntityArgument.player()).executes(ctx -> {
                    DiveEntry e = entry(ctx);
                    return e != null && e.invite(ctx.getSource().getPlayerOrException(), EntityArgument.getPlayer(ctx, "player")) ? 1 : 0;
                })))
                .then(Commands.literal("accept").executes(ctx -> { DiveEntry e = entry(ctx); return e != null && e.accept(ctx.getSource().getPlayerOrException()) ? 1 : 0; }))
                .then(Commands.literal("leave").executes(ctx -> { DiveEntry e = entry(ctx); return e != null && e.leave(ctx.getSource().getPlayerOrException()) ? 1 : 0; }))
                .then(Commands.literal("party").executes(ctx -> { DiveEntry e = entry(ctx); if (e == null) return 0; reply(ctx, e.describe(ctx.getSource().getPlayerOrException())); return 1; })));

        d.register(Commands.literal("dungeon")
                .then(Commands.literal("types").executes(ctx -> {
                    com.ascensiondungeons.gen.type.TypeCatalogue.all().forEach(t -> reply(ctx, t.id() + ": 5 rooms, 15 landmarks, arena; " + (t.playable() ? "playable blockout" : "planned")));
                    return 1;
                }))
                .then(Commands.literal("type").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("type", StringArgumentType.word())
                                .suggests((ctx, builder) -> net.minecraft.commands.SharedSuggestionProvider.suggest(java.util.stream.Stream.concat(com.ascensiondungeons.gen.type.TypeCatalogue.all().stream().filter(t -> t.playable()).map(t -> t.id()), java.util.stream.Stream.concat(java.util.stream.Stream.of(RunManager.CINDERFORGE), com.ascensiondungeons.gen.authored.AuthoredDungeons.ids().stream())), builder))
                                .executes(ctx -> startType(ctx, Set.of(ctx.getSource().getPlayerOrException().getUUID())))
                                .then(Commands.argument("party", EntityArgument.players()).executes(ctx -> {
                                    Set<UUID> party = new LinkedHashSet<>();
                                    party.add(ctx.getSource().getPlayerOrException().getUUID());
                                    EntityArgument.getPlayers(ctx, "party").forEach(p -> party.add(p.getUUID()));
                                    return startType(ctx, party);
                                }))))
                .then(Commands.literal("start")
                        .executes(ctx -> start(ctx, Set.of(ctx.getSource().getPlayerOrException().getUUID())))
                        .then(Commands.argument("party", EntityArgument.players()).executes(ctx -> {
                            Set<UUID> party = new LinkedHashSet<>();
                            party.add(ctx.getSource().getPlayerOrException().getUUID());
                            EntityArgument.getPlayers(ctx, "party").forEach(p -> party.add(p.getUUID()));
                            return start(ctx, party);
                        })))
                .then(Commands.literal("sendout").requires(src -> src.hasPermission(2)).executes(ctx -> {
                    var ad = AuthoredDirector.current;
                    reply(ctx, ad == null ? "No authored director." : ad.testSendOut(ctx.getSource().getPlayerOrException()));
                    return 1;
                }))
                .then(Commands.literal("inflict").requires(src -> src.hasPermission(2))
                        .then(Commands.argument("kind", com.mojang.brigadier.arguments.StringArgumentType.word()).executes(ctx -> {
                            var ad = AuthoredDirector.current;
                            reply(ctx, ad == null ? "No authored director." : ad.testInflict(ctx.getSource().getPlayerOrException(), com.mojang.brigadier.arguments.StringArgumentType.getString(ctx, "kind")));
                            return 1;
                        })))
                .then(Commands.literal("bosswin").requires(src -> src.hasPermission(2)).executes(ctx -> {
                    var ad = AuthoredDirector.current;
                    boolean ok = ad != null && ad.forceBossVictory(ctx.getSource().getPlayerOrException().level());
                    reply(ctx, ok ? "Raid boss defeated (admin)." : "No raid-mode boss in this level.");
                    return ok ? 1 : 0;
                }))
                .then(Commands.literal("leave").executes(ctx -> {
                    boolean left = manager.get().leave(ctx.getSource().getPlayerOrException().getUUID());
                    reply(ctx, left ? "You left the dungeon." : "You are not in a dungeon run.");
                    return left ? 1 : 0;
                }))
                .then(Commands.literal("guide").executes(ctx -> {
                    // The tutorial's notes, for anyone, anywhere: a chest window of pages to hover over.
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    AuthoredDirector director = AuthoredDirector.current;
                    AuthoredDirector.Session s = director == null ? null : director.sessionFor(p.level());
                    GuideMenu.open(p, OnboardingStore.of(p.server).progress(p.getUUID()), s != null && s.dive() != null ? s.dive().tollPercent() : 35);
                    return 1;
                }))
                .then(Commands.literal("tutorial").executes(ctx -> {
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    var progress = OnboardingStore.of(p.server).progress(p.getUUID());
                    reply(ctx, "Dive tutorial: " + (progress.off() ? "off" : progress.graduated() ? "finished (you still get a tip the first time you meet something new)" : "on")
                            + ". Dives " + progress.dives() + ", extractions " + progress.extractions() + ", knock-outs " + progress.knockOuts()
                            + ". First extraction: " + (progress.firstExtractionFree() ? "free, still to come" : "used")
                            + ". First knock-out: " + (progress.firstKnockOutSoft() ? "softer, still to come" : "used")
                            + ". Use /dungeon tutorial on, off or reset; /dungeon guide opens the notes.");
                    return 1;
                }).then(Commands.literal("off").executes(ctx -> tutorial(ctx, "off")))
                        .then(Commands.literal("on").executes(ctx -> tutorial(ctx, "on")))
                        .then(Commands.literal("reset").executes(ctx -> tutorial(ctx, "reset"))))
                .then(Commands.literal("status").executes(ctx -> {
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    RunManager m = manager.get();
                    reply(ctx, m.runOf(p.getUUID()).map(r -> describe(r, m.now())).orElse("You are not in a dungeon run."));
                    return 1;
                }))
                .then(Commands.literal("list").requires(s -> s.hasPermission(2)).executes(ctx -> {
                    RunManager m = manager.get();
                    reply(ctx, m.runs().size() + " run(s), " + m.resourceCount() + " holding levels, " + m.queued() + " queued");
                    m.runs().forEach(r -> reply(ctx, r.id() + " " + describe(r, m.now())));
                    return 1;
                }))
                .then(Commands.literal("dive").requires(s -> s.hasPermission(2)).executes(ctx -> {
                    // Operator aid: the Outbreak dive of the run level the operator stands in, and where its features are.
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    AuthoredDirector director = AuthoredDirector.current;
                    AuthoredDirector.Session s = director == null ? null : director.sessionFor(p.level());
                    if (s == null || s.dive() == null) { ctx.getSource().sendFailure(Component.literal("You are not inside an Outbreak dive.")); return 0; }
                    reply(ctx, s.dive().describe());
                    for (String line : s.dive().featureLines()) reply(ctx, "feature " + line);
                    return 1;
                }).then(Commands.literal("bank").executes(ctx -> {
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    AuthoredDirector director = AuthoredDirector.current;
                    AuthoredDirector.Session s = director == null ? null : director.sessionFor(p.level());
                    if (s == null || s.dive() == null) { ctx.getSource().sendFailure(Component.literal("You are not inside an Outbreak dive.")); return 0; }
                    s.dive().operatorCheckpoint();
                    return 1;
                })).then(Commands.literal("find").then(Commands.argument("tier", StringArgumentType.word())
                        .suggests((ctx, builder) -> net.minecraft.commands.SharedSuggestionProvider.suggest(
                                java.util.Arrays.stream(com.ascensiondungeons.outbreak.PokemonFinds.Tier.values()).map(t -> t.name().toLowerCase(java.util.Locale.ROOT)), builder))
                        .executes(ctx -> {
                            // Operator aid for playtests: this player's next opened dive chest holds a Pokémon of this tier.
                            ServerPlayer p = ctx.getSource().getPlayerOrException();
                            AuthoredDirector director = AuthoredDirector.current;
                            AuthoredDirector.Session s = director == null ? null : director.sessionFor(p.level());
                            if (s == null || s.dive() == null) { ctx.getSource().sendFailure(Component.literal("You are not inside an Outbreak dive.")); return 0; }
                            com.ascensiondungeons.outbreak.PokemonFinds.Tier tier;
                            try { tier = com.ascensiondungeons.outbreak.PokemonFinds.Tier.valueOf(StringArgumentType.getString(ctx, "tier").toUpperCase(java.util.Locale.ROOT)); }
                            catch (IllegalArgumentException e) { ctx.getSource().sendFailure(Component.literal("Tiers: standard, starter, pseudo, legendary, mythical.")); return 0; }
                            s.dive().forceFind(p.getUUID(), tier);
                            reply(ctx, "Your next dive chest holds a " + tier.label() + " Pokémon, if this dungeon has one of that tier (else none). Open a dive chest you have not opened yet.");
                            return 1;
                        }))))
                .then(capsuleNode())
                .then(rigNode())
                .then(Commands.literal("chest").requires(s -> s.hasPermission(2)).executes(ctx -> {
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    var id = net.minecraft.resources.ResourceLocation.parse("lootr:lootr_chest");
                    var block = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getOptional(id);
                    if (block.isEmpty()) {
                        ctx.getSource().sendFailure(Component.literal("Lootr is not installed."));
                        return 0;
                    }
                    var level = p.serverLevel();
                    var pos = p.blockPosition().relative(p.getDirection(), 2);
                    level.setBlockAndUpdate(pos, block.get().defaultBlockState());
                    net.minecraft.world.RandomizableContainer.setBlockEntityLootTable(level, level.random, pos,
                            net.minecraft.world.level.storage.loot.BuiltInLootTables.SIMPLE_DUNGEON);
                    reply(ctx, "Placed a Lootr chest at " + pos.toShortString() + " in " + level.dimension().location());
                    return 1;
                }))
                .then(Commands.literal("wild").requires(s -> s.hasPermission(2)).executes(ctx -> {
                    var level = ctx.getSource().getPlayerOrException().serverLevel();
                    if (!(level.getChunkSource().getGenerator() instanceof DungeonChunkGenerator)) {
                        ctx.getSource().sendFailure(Component.literal("You are not inside a dungeon run."));
                        return 0;
                    }
                    var counts = new java.util.TreeMap<String, Integer>();
                    level.getEntities(net.minecraft.world.level.entity.EntityTypeTest.forClass(
                            com.cobblemon.mod.common.entity.pokemon.PokemonEntity.class), e -> true)
                            .forEach(e -> counts.merge(e.getPokemon().getSpecies().getName().toLowerCase(), 1, Integer::sum));
                    reply(ctx, counts.values().stream().mapToInt(Integer::intValue).sum() + " wild Pokemon in this run: " + counts);
                    return 1;
                }))
                .then(gotoNode())
                .then(Commands.literal("end").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("run", StringArgumentType.word()).executes(ctx -> {
                            boolean ok = withRun(ctx, id -> manager.get().end(id, EndReason.ADMIN));
                            reply(ctx, ok ? "Ending run." : "No such run.");
                            return ok ? 1 : 0;
                        })))
                .then(Commands.literal("retry").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("run", StringArgumentType.word()).executes(ctx -> {
                            boolean ok = withRun(ctx, id -> manager.get().retryCleanup(id));
                            reply(ctx, ok ? "Retrying cleanup." : "No such run in CLEANUP_FAILED.");
                            return ok ? 1 : 0;
                        }))));
    }

    /**
     * /dungeon rig: tries the animated Golden Sovereign chest. {@code rig} puts one two blocks in front of you; {@code rig <animation>}
     * plays an animation on the nearest one (unlock, opening, closing, ...; {@code open} runs unlock and on through opening,
     * {@code close} the closing); {@code rig clear} removes the ones near you.
     */
    private static com.mojang.brigadier.builder.LiteralArgumentBuilder<net.minecraft.commands.CommandSourceStack> rigNode() {
        // operators, or whoever hosts a singleplayer world (so it works there without turning cheats on)
        var node = Commands.literal("rig").requires(s -> s.hasPermission(2)
                || (s.getPlayer() != null && s.getServer().isSingleplayerOwner(s.getPlayer().getGameProfile()))).executes(ctx -> {
            ServerPlayer p = ctx.getSource().getPlayerOrException();
            var pos = p.blockPosition().relative(p.getDirection(), 2);
            ChestRigShow s = ChestRigShow.spawn(p.serverLevel(), pos, com.ascensiondungeons.outbreak.ChestRig.sovereign(), 0.78f);
            reply(ctx, s == null ? "Could not spawn the chest rig." : "Golden Sovereign Vault at " + pos.toShortString()
                    + ". Needs the Dungeon-chests-pack. Try /dungeon rig open, then /dungeon rig close.");
            return s == null ? 0 : 1;
        });
        node.then(Commands.literal("clear").executes(ctx -> {
            ServerPlayer p = ctx.getSource().getPlayerOrException();
            reply(ctx, "Removed " + ChestRigShow.sweep(p.serverLevel(), p.position(), 16) + " chest rig displays.");
            return 1;
        }));
        java.util.Map<String, String> plays = new java.util.LinkedHashMap<>();
        plays.put("open", "unlock");
        plays.put("close", "closing");
        for (String a : new String[] {"idle", "unlock", "opening", "opened_idle", "closing", "reward_reveal"}) plays.put(a, a);
        for (var e : plays.entrySet()) {
            node.then(Commands.literal(e.getKey()).executes(ctx -> {
                ServerPlayer p = ctx.getSource().getPlayerOrException();
                ChestRigShow s = ChestRigShow.nearest(p.serverLevel(), p.position(), 12);
                if (s == null) { ctx.getSource().sendFailure(Component.literal("No chest rig within 12 blocks. Make one with /dungeon rig.")); return 0; }
                s.play(e.getValue());
                reply(ctx, "Playing " + e.getValue() + ".");
                return 1;
            }));
        }
        return node;
    }

    /**
     * Operator aid: {@code /dungeon capsule give <species> [tier] [difficulty]} hands over a sealed capsule, at risk as if just
     * found in a dive; {@code /dungeon capsule bank} banks every test capsule you carry, so it clears and shows the Pokémon. Test
     * capsules are real ones: their finder can release them once banked, and like any dive loot they are lost at the next login
     * if still at risk.
     */
    private static com.mojang.brigadier.builder.LiteralArgumentBuilder<CommandSourceStack> capsuleNode() {
        var tiers = (com.mojang.brigadier.suggestion.SuggestionProvider<CommandSourceStack>) (ctx, b) -> net.minecraft.commands.SharedSuggestionProvider.suggest(
                java.util.Arrays.stream(com.ascensiondungeons.outbreak.PokemonFinds.Tier.values()).map(t -> t.name().toLowerCase(java.util.Locale.ROOT)), b);
        var difficulties = (com.mojang.brigadier.suggestion.SuggestionProvider<CommandSourceStack>) (ctx, b) -> net.minecraft.commands.SharedSuggestionProvider.suggest(
                java.util.Arrays.stream(com.ascensiondungeons.outbreak.Tactics.Difficulty.values()).map(t -> t.name().toLowerCase(java.util.Locale.ROOT)), b);
        return Commands.literal("capsule").requires(s -> s.hasPermission(2))
                .then(Commands.literal("give").then(Commands.argument("species", StringArgumentType.word())
                        .executes(ctx -> giveCapsule(ctx, "standard", "normal"))
                        .then(Commands.argument("tier", StringArgumentType.word()).suggests(tiers)
                                .executes(ctx -> giveCapsule(ctx, StringArgumentType.getString(ctx, "tier"), "normal"))
                                .then(Commands.argument("difficulty", StringArgumentType.word()).suggests(difficulties)
                                        .executes(ctx -> giveCapsule(ctx, StringArgumentType.getString(ctx, "tier"), StringArgumentType.getString(ctx, "difficulty")))))))
                .then(Commands.literal("bank").executes(ctx -> {
                    ServerPlayer p = ctx.getSource().getPlayerOrException();
                    int n = RunLoot.clearAll(p, Capsules.TEST_RUN);
                    reply(ctx, n == 0 ? "You carry no test capsules at risk." : "Banked " + n + " test capsule stack(s): they're clear now. Right-click one to release it.");
                    return n;
                }));
    }

    private static int giveCapsule(CommandContext<CommandSourceStack> ctx, String tierName, String difficultyName) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = ctx.getSource().getPlayerOrException();
        String species = StringArgumentType.getString(ctx, "species").toLowerCase(java.util.Locale.ROOT);
        com.ascensiondungeons.outbreak.PokemonFinds.Tier tier;
        try { tier = com.ascensiondungeons.outbreak.PokemonFinds.Tier.valueOf(tierName.toUpperCase(java.util.Locale.ROOT)); }
        catch (IllegalArgumentException e) { ctx.getSource().sendFailure(Component.literal("Tiers: standard, starter, pseudo, legendary, mythical.")); return 0; }
        var difficulty = com.ascensiondungeons.outbreak.Tactics.Difficulty.parse(difficultyName, null);
        if (difficulty == null) { ctx.getSource().sendFailure(Component.literal("Difficulties: casual, normal, hard, nightmare.")); return 0; }
        Capsules.Releaser r = Capsules.releaser;
        if (r != null && r.info(species) == null) { ctx.getSource().sendFailure(Component.literal("Cobblemon has no species called \"" + species + "\".")); return 0; }
        int level = tier == com.ascensiondungeons.outbreak.PokemonFinds.Tier.STANDARD ? 20 : tier.ordinal() >= 3 ? 40 : 10;
        var find = new com.ascensiondungeons.outbreak.PokemonFinds.Find(tier, species, level);
        var stack = Capsules.make(find, com.ascensiondungeons.outbreak.PokemonFinds.floor(difficulty), 2, p,
                new Capsules.Origin("Test capsule", "The Testing Halls", difficulty.label(), 2));
        RunLoot.tag(stack, Capsules.TEST_RUN);
        if (!p.getInventory().add(stack)) p.drop(stack, false);
        reply(ctx, "Gave you a sealed " + tier.label() + " capsule. /dungeon capsule bank clears it; then right-click to release.");
        return 1;
    }

    private int startType(CommandContext<CommandSourceStack> ctx, Set<UUID> party) {
        boolean cinderforge = RunManager.CINDERFORGE.equals(StringArgumentType.getString(ctx, "type")) || com.ascensiondungeons.gen.authored.AuthoredDungeons.isAuthored(StringArgumentType.getString(ctx, "type"));
        if (!cinderforge && (!net.fabricmc.loader.api.FabricLoader.getInstance().isModLoaded("cobblemon")
                || !net.fabricmc.loader.api.FabricLoader.getInstance().isModLoaded("cobbleraids"))) {
            ctx.getSource().sendFailure(Component.literal("The type pilot requires Cobblemon and CobbleRaids on the server."));
            return 0;
        }
        var result = manager.get().request(party, StringArgumentType.getString(ctx, "type"));
        if (!result.ok()) ctx.getSource().sendFailure(Component.literal(result.error()));
        else reply(ctx, "Queued " + StringArgumentType.getString(ctx, "type") + " run " + result.run().id());
        return result.ok() ? 1 : 0;
    }

    /** /dungeon goto <spot> [cx cz]: spots are entry, nav (alias grove), loot, explore (alias spring) and arena. */
    private com.mojang.brigadier.builder.LiteralArgumentBuilder<CommandSourceStack> gotoNode() {
        var node = Commands.literal("goto").requires(s -> s.hasPermission(2));
        for (String[] spot : new String[][] {{"entry", "entry"}, {"nav", "nav"}, {"grove", "nav"}, {"loot", "loot"},
                {"explore", "explore"}, {"spring", "explore"}, {"arena", "arena"}}) {
            node.then(Commands.literal(spot[0]).executes(ctx -> gotoSpot(ctx, spot[1], 0, 0)));
        }
        return node.then(Commands.literal("cell")
                .then(Commands.argument("cx", com.mojang.brigadier.arguments.IntegerArgumentType.integer(-4, 4))
                        .then(Commands.argument("cz", com.mojang.brigadier.arguments.IntegerArgumentType.integer(-4, 4))
                                .executes(ctx -> gotoSpot(ctx, "centre",
                                        com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(ctx, "cx"),
                                        com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(ctx, "cz"))))));
    }

    /** Operator test aid: teleports within the run level you are standing in to a spot in a district. */
    private int gotoSpot(CommandContext<CommandSourceStack> ctx, String what, int cx, int cz)
            throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = ctx.getSource().getPlayerOrException();
        if (!(p.serverLevel().getChunkSource().getGenerator() instanceof DungeonChunkGenerator gen)) {
            ctx.getSource().sendFailure(Component.literal("You are not inside a dungeon run."));
            return 0;
        }
        var cell = gen.grid().cell(cx, cz);
        if (cell == null) {
            ctx.getSource().sendFailure(Component.literal("No district at " + cx + "," + cz));
            return 0;
        }
        int[] spot = what.equals("centre") ? new int[] {Template.CENTER, Template.CENTER}
                : com.ascensiondungeons.gen.layout.Layouts.of(cell.biome()).spots().get(what);
        int[] d = cell.orientation().toWorld(spot[0] - Template.CENTER, spot[1] - Template.CENTER);
        double x = cx * DistrictGrid.CELL + d[0] + 0.5, z = cz * DistrictGrid.CELL + d[1] + 0.5;
        // Face where the template's north points in this district.
        var north = cell.orientation().toWorld(com.ascensiondungeons.gen.Side.N);
        float yaw = switch (north) { case N -> 180f; case E -> 270f; case S -> 0f; case W -> 90f; };
        p.teleportTo(p.serverLevel(), x, 5, z, yaw, 0);
        reply(ctx, "Teleported to the " + what + " of district " + cx + "," + cz + " (" + cell.biome().displayName() + ", doors " + cell.open() + ").");
        return 1;
    }

    private int start(CommandContext<CommandSourceStack> ctx, Set<UUID> party) {
        StartResult r = manager.get().request(party);
        if (!r.ok()) {
            ctx.getSource().sendFailure(Component.literal(r.error()));
            return 0;
        }
        reply(ctx, "Dungeon requested for " + party.size() + " player(s).");
        return 1;
    }

    private static boolean withRun(CommandContext<CommandSourceStack> ctx, java.util.function.Predicate<UUID> action) {
        try {
            return action.test(UUID.fromString(StringArgumentType.getString(ctx, "run")));
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    private static String describe(Run r, long now) {
        String left = r.state() == com.ascensiondungeons.run.RunState.ACTIVE
                ? ", " + Math.max(0, (r.deadline() - now) / 20) + "s left" : "";
        return r.state() + " (" + r.members().size() + " player(s)" + left + ")";
    }

    private static DiveEntry entry(CommandContext<CommandSourceStack> ctx) {
        DiveEntry e = DiveEntry.current;
        if (e == null) ctx.getSource().sendFailure(Component.literal("Dungeons are not available right now."));
        return e;
    }

    /** Turns a player's own dive tutorial on or off, or starts it over. It takes effect from their next dive. */
    private static int tutorial(CommandContext<CommandSourceStack> ctx, String what) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = ctx.getSource().getPlayerOrException();
        OnboardingStore store = OnboardingStore.of(p.server);
        var progress = store.progress(p.getUUID());
        switch (what) {
            case "off" -> { progress.setOff(true); reply(ctx, "Dive tutorial off: no Guide bar and no tips. /dungeon tutorial on brings it back."); }
            case "on" -> { progress.setOff(false); reply(ctx, "Dive tutorial on."); }
            default -> { progress.reset(); reply(ctx, "Dive tutorial started over: your next dive is taught from the beginning."
                    + (progress.firstExtractionFree() ? "" : " (Your free first extraction has been used; that does not come back.)")
                    + (progress.firstKnockOutSoft() ? "" : " (Your softer first knock-out has been used; that does not come back either.)")); }
        }
        store.setDirty();
        return 1;
    }

    private static void reply(CommandContext<CommandSourceStack> ctx, String text) {
        ctx.getSource().sendSuccess(() -> Component.literal(text), false);
    }
}
