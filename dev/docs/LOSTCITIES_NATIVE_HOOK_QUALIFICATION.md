# Native hook qualification and integration handoff

## Pinned inputs

- Pack: Minecraft 1.21.1, NeoForge, Lost Cities 8.4.1, CurseForge file 8602197.
- Required JAR SHA1: `20d2b334e5a7c0c41ead82cef16cc64f779f334d`, matching the existing compatibility build script.
- Upstream reference: [1031e3dea09673fc8118ddbd7051eb5608eaa025](https://github.com/McJtyMods/LostCities/commit/1031e3dea09673fc8118ddbd7051eb5608eaa025). Source observations below are not proof that installed bytecode is identical.
- Isolated placement qualification baseline: `15cc9ebb89d044a1b20b3b3bf1ef4f75b34a0fb1`, [run 48459172372](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48459172372), 2,282 assertions in nine Java suites.
- Pinned native audit workflow: `78c3f3191728eb1224d288823f9ffdacf7e1e590`, [run 48460764542](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48460764542). Consult actual run conclusion and evidence; this document does not certify the run.

## Source-level findings

| Boundary | Observation | Consequence |
|---|---|---|
| MultiChunk.canPlaceBuilding / placeBuilding | Candidate grid checks city occupancy, planned streets, rail constraints, raw city status, highways and style before assigning all footprint cells. | Investigate before reservation; do not overwrite the native grid or replace planner selection. |
| StructureAvoidance.check / resolveFootprint | Native reference lookup is bounded and non-loading; incomplete multibuilding references can still yield a cached allow. | Absence of visible references is not proof of complete occupancy. Do not turn every UNKNOWN into a permanent native rejection. |
| LostCityTerrainFeature.generate | City/normal branch, optional sphere part, railways/dungeons, torches, damage/debris, final driver flush and ChunkFixer.fix. | A building's visible bounding box is not its complete write envelope. A final flush hook alone is too late for initial reservation. |
| ChunkDriver | Range and individual block writes plus section-buffer application. | Instrument actual write paths for diagnostic comparisons; include other direct writes and post-flush fixes before certifying bounds. |
| Existing FrontageTerrainMixin | Pavement, headroom clearing and support fill toward the bottom of the chunk. | Include pack-authored terrain writes, not just upstream structures. |

## Adapter exit criteria

1. Verify installed JAR identity, descriptors, call sites, injection ordering and native dependency compatibility.
2. Obtain already-available, world-scoped planning observations without triggering recursive chunk loads. Determine coverage and external-origin membership independently.
3. Compare conservative protected write envelopes against actual writes in controlled fresh chunks, including foundations, air carving, transport, damage and pack frontage. Distinguish incomplete observations from certified empty space.
4. Connect complete occupancy publication to the existing reservation gate on a shared mutation boundary. Never treat a successful bytecode audit as authorization to place.
5. Demonstrate deterministic native selection and legitimate adjacency for a single lot, rectangular multibuilding, native road, underground rail and external structure start. Preserve original architecture and approved asset ownership.
6. Rebuild the compatibility JAR with the pinned dependency, then perform fresh multi-seed headed validation before deployment.

## Repeatable qualification

Run from the repository root with Python 3.12 and JDK 21:

```sh
python -m unittest discover -s dev/scripts -p test_audit_lostcities_hooks.py -v
python dev/scripts/audit_lostcities_hooks.py --jar /path/to/lostcities-1.21-8.4.1.jar --expected-sha1 20d2b334e5a7c0c41ead82cef16cc64f779f334d > native-hook-audit.json
```

The separate CI workflow retrieves only the pinned dependency, rejects a hash mismatch before disassembly and retains the JSON bytecode evidence. It does not modify the installed mod, generate a world, compile the production compatibility JAR or authorize a mixin. If retrieval fails, run the same command against the authenticated instance's pinned local JAR. No live placement behavior was changed by this checkpoint.

## Exact dependency retrieval checkpoint

Run 48460764542 downloaded the dependency and matched the required SHA1. Observed SHA256: `270e59f8197b3d96e590099c590e44fb6443e8aceeb886d2f7106f70241ab1bc`. Ten audit fixture tests passed; native inspection returned incomplete and retained an evidence artifact. Do not interpret that first report's missing object-return methods as confirmed absence: the audit parser consumed descriptors ending in semicolons as declarations. Fixed in `c0f3cdb80a19ad2b6dd5b214903f6ca29f1f2209`, with object/array regression coverage in `ae5f276a052d745aa527b9f1a396ac58e9327dfd`. Review the subsequent pinned audit before selecting a hook. No production JAR or mixin changes.
