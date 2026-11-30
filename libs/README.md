# Local-only jars

Optional integrations whose jars may not be committed (closed source, all rights reserved). Anything here is ignored by git.

| Jar | Where | What it enables |
|---|---|---|
| `cobblestrike-fabric-0.6.3.jar` | https://modrinth.com/mod/cobblestrike/version/0.6.3 (Fabric 1.21.1) | CobbleStrike as the players' real-time combat inside dives (`compat/cobblestrike` mixins) |
| `KopperLib-fabric-mc1.21.1-1.6.0.jar` | https://modrinth.com/mod/kopperlib | CobbleStrike's library, for compiling against it |

Without them the build still succeeds: the CobbleStrike mixins are left out and dives use their own combat engine. The integration
is pinned to CobbleStrike 0.6.3 (`CobbleStrikeDives.PINNED`); another version leaves the mixins off. Another path can be given with
`-PcobbleStrikeJar=<path>`.
