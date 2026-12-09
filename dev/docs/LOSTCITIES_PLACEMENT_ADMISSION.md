# Three-dimensional placement admission

Dependency-free Java 21 decision core. This is a pre-placement component, not an active Minecraft hook. It requires a canonical world/dimension/region context, complete protected write envelopes, full candidate piece geometry, and independently verified terrain write bounds. Unknown is not approval. It does not reserve accepted candidates atomically by itself; the caller must serialize reservation admission or plan a deterministic batch, including cross-region ownership.

## Why not simply change StructureAvoidance?

At pinned upstream revision 1031e3dea09673fc8118ddbd7051eb5608eaa025, MultiChunk.canPlaceBuilding checks the city grid, planned roads, railway constraints and highways before writing the multibuilding reservation. StructureAvoidance later inspects available structure references in a radius of one chunk and caches an allow decision for an incomplete multibuilding when no visible conflict is found. Rejecting all incomplete references at that late stage risks suppressing large buildings and is not a substitute for earlier complete reservations.

A future adapter must assemble native starts and Lost Cities candidate reservations before committing generation, without recursive chunk loading or querying final BuildingInfo during native start creation. Verify actual installed JAR signatures and generation order first. Do not attach a production mixin yet.

## Reproducible test

From repo root, compile the two classes with JDK 21 to an external temporary directory, then run infinitedomain.lostcitiescompat.PlacementAdmissionTest. Source files are under dev/packdev/lostcities-highway-compat/src/main/java and src/test/java.

Local JDK 21 compilation and 12 synthetic assertions passed. No Minecraft classes were loaded, no companion JAR was rebuilt, and no world was generated. Tested source blob hashes: f32bb8cc41340d0e475b07aa91ff942319d2470c and 57eb26d477fe033adb814a4bd07a0cbd414f4c16. Acceptance requires real verified write envelopes, complete snapshots, an atomic reservation adapter, and runtime proof.
