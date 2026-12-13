# Combat tuning and threat gates

The server captures an immutable tuning snapshot when it constructs the real-time combat engine. Existing configurations get neutral damage/cooldown defaults. Existing four- and five-argument engine constructors remain supported.

| Configuration field | Default | Accepted values |
| --- | --- | --- |
| enemyDamageMultiplier | 1.0 | 0 through 10 |
| partnerDamageMultiplier | 1.0 | 0 through 10 |
| enemyCooldownScale | 1.0 | 0.25 through 4 |
| partnerCooldownScale | 1.0 | 0.25 through 4 |
| enemySwiftCapPercent | 25 | 0 through 200 |
| enemyMinActionTicks | 50 | 8 through 200 |
| enemyMoveGapTicks | 100 | 0 through 1200 (0 = off) |
| enemyAttackersPerTarget | 2 | 0 through 20 (0 = no limit) |
| enemyStrikeSpacingTicks | 20 | 0 through 100 (0 = off) |
| allyEntryGuardTicks | 40 | 0 through 200 (0 = off) |
| allyHitCapPercent | 50 | 10 through 100 (100 = off) |
| bossAllyHitCapPercent | 75 | 10 through 100 (100 = off) |
| bossPlayerHitCapPercent | 40 | 10 through 100 (100 = off) |

enemyMoveGapTicks is one wait shared by all of an enemy's moves: after any move (recovery moves included) it uses no other move for that long, and only its plain hit comes at the enemyMinActionTicks pace. The per-move cooldowns alone could not slow an enemy down, since with four moves one was nearly always ready.

enemyAttackersPerTarget is how many enemies may strike one target at a time, across waves and at any range. A strike holds a turn until just after that enemy's next action; the others circle and take a turn when one is free. Gatekeepers, Alphas and real-time arena bosses need no turn and take nobody's. The tactics profile's maxPressing still decides how many of a wave close in.

enemyStrikeSpacingTicks is the shortest time between two enemy strikes (moves or plain hits, landed or missed) on one target, whoever makes them, bosses included. An enemy held back by it stays where it is. Telegraphed spells, boss charges and burn, poison and bleed ticks are not strikes and are not spaced.

allyEntryGuardTicks is how long nothing hurts a player's Pokémon after it is sent out, counted from the end of Cobblemon's send-out animation; enemies hold their strikes at it meanwhile. A Pokémon sent out again within combatFaintSeconds of the start of its last guard gets none, so recalling it does not renew the guard.

allyHitCapPercent is the most one enemy move or plain hit takes from a player's Pokémon, as a percent of its full health, after every multiplier (type chart, criticals, affixes, elite strength). Hits from gatekeepers, Alphas and real-time arena bosses are held to bossAllyHitCapPercent instead. Ordinary enemies' hits on players are unchanged.

bossPlayerHitCapPercent is the most one hit from a gatekeeper, an Alpha or a real-time arena boss takes from a player, as a percent of their full health before armour, after every multiplier and the game's own Hard difficulty bonus. It covers moves, plain hits and the charge; telegraphed spells are weaker than the cap. Gatekeepers and Alphas also go for a player's Pokémon first, as ordinary enemies do: while one is within 12 blocks a trainer counts as three times as far away. An Alpha still only picks from whoever is on its own ground.

Per-side damage composes once with the existing global combatDamageMultiplier before native damage execution. Per-side cooldown scales apply to move and recovery-move reuse timers. Global action spacing still applies. Finite nonnegative shared damage/base cooldown values are required. Very long cooldowns saturate before they can wrap the action clock.

B1 Swift limits apply to enemies registered by the authored session. Owned companions keep their existing affix pacing. With the defaults, an enemy's Swift movement bonus is capped at 25 percent and its action spacing is at least 16 ticks. An enemy with no Swift retains the normal 20-tick base spacing. Explicit focus ownership remains required for companion combat. The new settings do not select or rotate companions.

## Threat-gated content

Hazards and boss phases accept optional minThreat, an integral JSON number from 0 through 30. Omission means zero. B1 reads the authoritative cargo chest-claim count. Legacy runs have threat zero. Threshold syntax is validated by the B1 hazard catalog before admission.

A gated pulse can be authored as follows.

```json
{
  "id": "high_threat_slam",
  "type": "pulse",
  "target": "players",
  "after": "boss_awake:tide_warden",
  "minThreat": 2,
  "period": 160,
  "warn": 50,
  "damage": 4
}
```

Boss phases retain their HP progression and can additionally require minThreat. Deferred effects are reconsidered as threat rises, including an earlier phase deferred while a later eligible phase ran. Each phase effect starts once. Raising a gate or adding later claims leaves already scheduled telegraphs intact.

Content with these keys requires the updated engine jar. Older jars ignore unknown JSON keys. Add gated Water hazards only after verifying the new artifact hash. This change supplies the engine gate. Existing Water content remains the content author's separate lane. Per-layout threat scaling, automatic affix-tier escalation and threat-driven hazard frequency are further work.

## Verification

Twelve additional unit tests cover independent side factors, neutral defaults, bounds/nonfinite values, cooldown overflow, authored-only pacing and threshold validation. The complete dungeon unit run has 231 tests with zero failures/errors and three existing Windows symlink skips. The paired server suite passes with 36 native contribution checks and 42 native cargo checks. Those native checks verify listed-hostile versus incidental-Pokemon cadence, immutable tuning, actual saved chest thresholds, deferred one-shot phases and committed pulse preservation.

Evidence is in validation/combat-tuning-paired.log, validation/combat-threat-gates-paired.log and validation/combat-threat-normal-build.log. Live balance and hitbox usability still need playtest observations.
