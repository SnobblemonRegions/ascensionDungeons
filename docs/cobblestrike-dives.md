# CobbleStrike inside dives

[CobbleStrike](https://modrinth.com/mod/cobblestrike) gives players real-time control of their Pokémon (a move wheel, follow /
wander / guard orders, its own fight AI, faint and recall). Here it is the **players' side of a dive's combat, and nothing else**:

| | Inside a dive (any run level) | Everywhere else |
|---|---|---|
| Players' Pokémon | CobbleStrike drives them (wheel, orders, AI, faint) | CobbleStrike does nothing |
| The dive's enemies | The dive's own engine (tactics, spells, boss phases, affixes), with CobbleStrike's move animations | n/a |
| Wild Pokémon | n/a (dives have none) | CobbleStrike does nothing |

It is optional. Without it installed, dives fight with their own engine for both sides.

**Unguarded CobbleStrike is the danger:** a server with CobbleStrike but without the patches (another CobbleStrike version, or a jar
built with `-PnoCobbleStrike`) runs CobbleStrike everywhere and dive enemies vanish instead of dying. The build therefore fails
without the CobbleStrike jar unless `-PnoCobbleStrike` is given, and at run time the server logs an error at startup and warns
operators on join (`CobbleStrikeDives.unguardedReason`).

## How it is gated

CobbleStrike has no per-world setting (one global `gameplay.mode`), no source and no gating API, so the mod patches its entry points
with mixins (`compat/cobblestrike`, applied by `CobbleStrikeMixinPlugin` only when CobbleStrike **0.6.3** is installed). Each asks
`CobbleStrikeDives`: *is this a player's Pokémon standing in a run level?*

| CobbleStrike method | Gate |
|---|---|
| `combat.ai.CombatAi.ensure`, `orders.OrderAi.ensure` | its AI only on players' Pokémon in a dive |
| `combat.CombatEvents.onJoin`, `onLivingTick`, `ensureAll` | same, on every path that installs the AI |
| `fabric.FabricEvents.allowDamage`, `CombatEvents.onDamaged` | only hits by or on a player's Pokémon in a dive; a player's own hits and enemy hits on players stay vanilla |
| `combat.Faint.onDeath` | only players' Pokémon faint; the dive's enemies die (essence, the shrine, hoards, the gatekeeper depend on it) |
| `CombatEvents.onMobDeath`, `onBallImpact` | its kill rewards and ball provocation only in a dive |
| `server.ManualAttackHandler.handleExecute`, `handleSetBehavior` | the wheel and orders only in a dive; elsewhere "Real-time moves work in dives only" |

The dive's engine stops attacking with players' Pokémon when CobbleStrike is present, and plays `CobbleStrikeApi.playMoveFx` for its
enemies' moves (by reflection: no compile dependency).

## Checked on the test rig (29 Nov, CobbleStrike 0.6.3, Cobblemon 1.8.2)

- The server starts with every injection applied (the mixin config requires each to land).
- In a dive, the player's Lapras gets CobbleStrike's goals, targets the dive's enemies and defeats them; the dive credits the player.
- The dive's enemies stay and die normally; the player's own hits on them work.
- In the overworld neither the Lapras nor wild Pokémon get any CobbleStrike goal.
- Not checked: using the move wheel by hand (needs a focused client).

## Updating CobbleStrike

Its internals are not an API. On a new version: decompile it, confirm each method in the table still exists with the same name and
arguments (they are matched by name, `remap = false`, so each must stay unique in its class), then bump `CobbleStrikeDives.PINNED`,
`CobbleStrikeMixinPlugin.PINNED` and the jar name in `build.gradle` / `libs/README.md`. Cobblemon's `playerDamagePokemon` must stay
true or its hits do nothing.
