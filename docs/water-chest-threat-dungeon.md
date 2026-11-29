# Water (Drowned Reservoir): the "is the next chest worth it?" testbed

Design brief: *make players debate whether the next chest is worth making the boss harder.*
Source of truth: `tools/dungeons/water.py` (run `python tools/dungeons/run.py water --write`). Kit checks pass (containment, enclosure,
playthrough ordering, 5/5/5 landmarks). The normal Gradle build and Survival bot mechanics passed. The bot used teleports, supplied keys and controlled enemy kills. A two-player real-time Pokémon run remains to verify revives and payout.

## Ownership line
Authored here: rooms, structures, spawns, objectives, hazards, boss cues, chest placement and chest loot-table choice.
Not authored here (extraction/reward owner): what a secured chest does, how threat changes combat, payout, delivery to player or Lost & Found.
Every reward chest is a plain `loot` entry in `layout.json`, so each claim goes through the existing `chestClicked` -> `claimCargo` path unchanged.

## Room map (schematic coordinates, entry 12,8,20)

```
 R1 Reservoir Grotto --corridor--> R2 Aqueduct Gallery --south exit--> R3 Canal Crossing --> R4 Tidal Court --east door (Tide Key)--> R6 Drowned Crown Basin
   C1 niche (common)                C2 Diver's Cache (uncommon)         C3 Coral Tunnel (rare)   levers -> well -> R5 Sunken Archive (Tide Key, C5 altar epic)
   pearl trial pool                 cracked-channel drips               V1 Vigil (secret, C4 epic)  Chart Alcove C6 (rare, needs pearl)
```

**Main route (must do):** R1 -> R2 -> canal -> court -> 3 sluice levers (lowest first) -> flooded tunnel -> Archive lighthouse (Tide Key) -> back -> arena door -> boss.
**Measured by the kit's walker** (final-state grid, canal drained, so optimistic; steps are cell moves): entry to lever 1 178, to lever 3 14, to key 86, to arena door 80, to boss 28 = **~386 steps, about 2 minutes of walking before fights**. Optional round trips from the nearest main-route waypoint: C1 ~50, C2 ~208, C3 ~212, C4 ~242, C5 ~78, C6 ~74 steps (C6 excludes the pearl trial). So the main route is short, and the cache, coral tunnel and Vigil are the long detours.
**Optional chest route:** every chest except the key chest. Each has its own price, so threat is a choice rather than a toll.

| # | Chest | Where | Table | Price to reach it |
|---|---|---|---|---|
| C1 | Grotto niche | 34,5,22 | tiers/common | none: next to the start (the free "yes") |
| C2 | Diver's Cache | 108,8,10 | tiers/uncommon | far end of the gallery past the collapsed span; `cache_drips` telegraphed splashes |
| C3 | Coral Tunnel | 63,9,46 | tiers/rare | side tunnel off the canal; canal tide until the floodgate lever is pulled |
| C4 | Vigil nook (secret) | 48,8,46 | tiers/epic | find the hidden lever, then a 3-wave plate trial |
| C5 | Cathedral altar | 13,5,96 | tiers/epic | ~39 steps each way of flooded detour from the key; `altar_undertow` splashes |
| C6 | Lost Chart Alcove | 84,8,132 | tiers/rare | 2-wave Pearl Trial, then the pearl offering |
| key | Lighthouse lantern | 38,10,114 | (key, not reward) | main route; never counted as cargo |

## Secret objective: Tidekeeper's Vigil
A lever at **66,10,43** in the Coral Tunnel, on the north wall between two lit candles, opens a passage west (`vigil_lever`).
Standing on the plate (55,8,46) starts trial `vigil` (3, 4, 5 drowned with tridents, pokemon pool `trial`). Winning opens `vigil_gate` to the C4 nook.
It is a real `trial`, so it appears as a grade objective (pearl_trial + vigil = 2, within the catalogue's cap of 3).
The Vigil uses three blocks of spawn clearance. The server retries any missing spawns before it advances a wave. The bot counted 3, 4 and 5 actual Keepers.

## Boss: the Tide Warden (arena centre 134,102)
Wards (3 sea lanterns on crown pillars) must be struck first, as before. Attacks only run while the boss is awake (`after: boss_awake:tide_warden`):

| Attack | Cue | Telegraph | Effect |
|---|---|---|---|
| Tide Slam (all phases) | bubbles gather on one player | 2.5 s | 4 dmg + upward push, r3, splash sound |
| Moat Surge (HP < 66%) | nautilus glow rings at 6 cells round the dais | 3 s, bell toll | 3 dmg, r2.6 |
| Deep Call (HP < 33%) | two scattered bubble clusters | 2.5 s, sonic-boom sound | 5 dmg, r3.5 |

**Revive room:** two Tide Shrines (north 130-138 x 74-81, south 130-138 x 123-130) with benches and lanterns, in line of sight of the dais.
Slams only target the inner floor (x116-152, z89-115), so the outer ring and both shrines are safe ground. No regen zone is placed there on purpose,
so shrine rest does not compete with the healing credit in grading.
Caveat: in CobbleRaids raid mode the wards start a raid and the boss entity's HP phases never fire, so only the Tide Slam runs. Moat Surge and Deep Call need non-raid (realtime) boss mode.

## Hooks requested, and the extraction owner's decisions (2026-11-10)
1. **Per-chest `threat` weight**: **declined for now: one threat point per chest.** The ladder therefore differs in loot and in the price of reaching each chest, not in threat. Playtest question: does a uniform +1 still make players debate the *epic* chests but not the *common* one?
2. **Chest-claimed event** (`onClaim` effects): **Implemented for saved B1 reward claims.** The party receives the threat total, and the chest emits a chime and particles. A reward chest can add up to four optional messages with `"onClaim": [{"do":"say","text":"The reservoir stirs."}]`. Each message is limited to 160 characters. Key chests have no claim effects.
3. Optional `minThreat` gates are implemented for B1 hazards and boss phases after the first two-player playtest. Values are integral secured-chest counts from 0 through 30. Deferred phase effects can start when the threshold is reached later, and already scheduled telegraphs resolve normally. The Water author can now add threshold content after installing the verified updated engine. See `docs/combat-tuning-threat-gates.md`.
4. **Revive-aware pulses**: **Implemented for B1 player-targeted pulses.** Downed players are excluded when choosing a target. Rescuers remain eligible, and fixed-location or already telegraphed pulses still resolve.

## Verification status
- November 11 automated follow-up passed all 19 checks on the full-mod test server after restarting with its own native account data. Log is `validation/water-existing-profile-verification.log`. The runner now uses an admitted Survival bot with resistance/water-breathing, server teleports and stationary scripted physics. It requires explicit wrong-order rejection plus native unpowered-lever proof, observes only loaded air/water at the tide probe, limits trial cleanup to authored spawn rooms while preserving boss entities, and proves a live tagged realtime boss before its controlled kill. It checks fresh defeat messages and both standard server error-log formats.
- Fresh-world testing exposed three Cobblemon 1.8.2 datastore fallback errors on the first login for absent tm_moves, pokedex and cobblemonplayerdata files. They remain recorded in `validation/water-full-survival-physics.log`. The existing-account restart produced zero server error lines. Fresh-account compatibility and the real two-client B1 run remain separate open checks.
- Normal Gradle build passed; the jar contains this Water layout and schematic (`build/water-vigil-verification/libs/`).
- Full-mods two-client e2e (`validation/water-full-two-client-controlled.log`): tide, all locks, the Vigil lever, 3/4/5 Vigil Pokemon, Pearl Trial, boss wards, and the real-time Tide Warden kill pass. One failure: the wrong-order sluice rejection check, which is intermittent (an earlier run saw the rejection; in the last run the captured chat was only Pokemon battle messages). Treat as a flaky test, not a layout fault.
- Native server tests verified that saved chest feedback reaches each party member once. Water's player-targeted slam skips downed players, can target a rescuer, and leaves previously scheduled pulses in place.
- Unattended two-bot probe (`tools/playtest/water_probe.py`, results in `playtest-rigs/probe-results.md`, 18/18 pass, B1 off, Pokemon/real-time combat off so the boss is the vanilla drowned): both players enter the run and are not kicked; all six reward chests carry the intended loot table (common, uncommon, rare, epic, rare, epic) and the key chest has none; the Tide Slam hit a player on the arena floor for 4 each time and never touched a player in a shrine; after the boss was set below 66% the phase-2 cue chat arrived and the Moat Surge hit a player standing on a surge cell for 3; below 33% the phase-3 cue arrived and the Deep Call hit for 5 while the shrine player stayed untouched. The probe sets boss health directly and freezes the boss AI, so it proves the hazard geometry, damage values and cue text, not how the fight feels.
- First real two-client playtest (B1 on, 2026-11-11): entry works. Feedback: enemy Pokemon too fast/attack too quickly with hard-to-hit hitboxes, partner Pokemon do too little (engine balance: `swift` affix and shared damage/cooldown knobs in `AuthoredCombat`, reported to Codex), and players could not damage the Tide Warden because nothing said the wards must be left-clicked. The last is fixed in the layout: explicit boss intro, an arena-entry "how to beat the Warden" message, and a 30 s exposed window (was 18 s). It needs a jar rebuild or repack to reach a server.
- First complete real two-client B1 run (2026-11-11, Codex's fixed jars, scratch rig): both clients entered, two reward chests were secured ("Dungeon threat: 1", then "Dungeon threat: 2"), the sluices, tide key and arena door worked, the three wards were broken with left-clicks, the phase-2 and phase-3 cue messages fired, the Tide Warden died ("The Tide Warden sinks"), the exit countdown ran (30/10/5 s), "Expedition chest collected", and "Expedition grade C / 3340. Your spoils chest is ready." No contribution-proof or null-pointer errors in the log. Not yet judged: whether threat 2 vs 0 felt like a real choice, pacing, a teammate revive, and the Pokemon speed/damage complaints.
- Baseline pressure (2026-11-11): the first full run logged 182 enemy attacks on the players in 269 s (0.7/s, peak 5 in one second, up to 4 species attacking at once; `tools/playtest/combat_stats.py` reproduces the numbers). That drowned out threat, which adds only +2.5% damage and +4% future spawn health per point. Water's enemy counts were cut by about 40% (R2 6 to 3, R4 5 to 3, Pearl Trial 3+4 to 2+3, Vigil 3+4+5 to 2+3+4, boss adds 2/3 to 1/2, relapse adds 2 to 1) so threat has a calmer baseline to show against; enemy speed and attack rate are engine settings and remain with Codex. Needs a jar rebuild or repack and a rerun to confirm the effect.
- **Not yet verified:** the same hazards with B1 on and the Gilded hazard path (damage is routed through `GildedHealthHooks.hazard` there), route pacing, a real teammate revive, and physical payout. Real Gilded clients cannot enter a B1 run until the `RecoveryInputMixin` Netty-thread defect reported to Codex is fixed.

## Playtest checklist
Use an isolated server with `authoredRpgB1` enabled, matching GildedTooltips clients, and two trainers at level 45 or higher. Register a Lost & Found counter and two available physical payout lockers in a loaded overworld hub. With both trainers online, start the party run using `/dungeon type water <teammate>` from the operator trainer.
- [ ] Main route alone: time it. Target <= 8 min; if longer, the first cut is the Archive detour (move the Tide Key chest closer to the tunnel mouth).
- [ ] Each optional chest is reachable and openable, claims once, and the loot table matches the ladder (C1 common ... C4/C5 epic).
- [ ] Cache drips: splash is visible 2 s ahead, deals the same damage each time, and the chest is still reachable without taking more than 1-2 hits.
- [ ] Coral Tunnel: the tide pushes you out of the tunnel; waiting in a dry niche is a valid answer; pulling the floodgate removes the risk and is not required.
- [ ] Hidden lever is findable within ~3 minutes by a player who explores the tunnel, but not noticed on a straight crossing.
- [ ] Vigil: plate starts waves, 12 drowned total, gate opens on the last kill, nook chest claimable, grade shows 2 objectives.
- [ ] Arena: Slam bubbles visible and fair (can dodge on foot); Surge only after the 66% phase; Deep Call after 33%.
- [ ] Revive: downed player in either shrine can be reached and revived without Slam/Surge landing on the reviver.
- [ ] Debate test: with 4 optional chests claimed vs 0, does the boss feel meaningfully harder *and* is the loot meaningfully better? Note when players first hesitate.
- [ ] Raid mode vs realtime mode: confirm which one is active; expect only Slam in raid mode.
- [ ] No water leaks after the floodgate or sluice (re-run `python tools/dungeons/run.py water`); `vanilla_world_test.py` and `e2e.py water` per `docs/type-dungeons-plan.md`.
