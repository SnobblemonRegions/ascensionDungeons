# Local-only jars

Optional integrations whose jars may not be committed (closed source, all rights reserved). Anything here is ignored by git.

| Jar | Where | What it enables |
|---|---|---|
| `cobblestrike-fabric-0.6.3.jar` | https://modrinth.com/mod/cobblestrike/version/0.6.3 (Fabric 1.21.1) | CobbleStrike as the players' real-time combat inside dives (`compat/cobblestrike` mixins) |
| `KopperLib-fabric-mc1.21.1-1.6.0.jar` | https://modrinth.com/mod/kopperlib | CobbleStrike's library, for compiling against it |

**Without the CobbleStrike jar the build fails**, on purpose: a jar built without the patches lets CobbleStrike run everywhere on a
server that has it, and dive enemies vanish instead of dying. To build without the integration on purpose (for servers that will
never have CobbleStrike), pass `-PnoCobbleStrike`. If such a jar ever meets CobbleStrike anyway, the server logs an error at
startup and tells operators when they join.

The integration is pinned to CobbleStrike 0.6.3 (`CobbleStrikeDives.PINNED`); another installed version gets the same startup error.
Another path to the jar can be given with `-PcobbleStrikeJar=<path>`.
