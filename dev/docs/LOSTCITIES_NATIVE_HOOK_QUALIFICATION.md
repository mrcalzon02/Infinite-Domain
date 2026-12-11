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

## Verified native call-site checkpoint

The corrected descriptor audit ([run 48460932298](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48460932298)) passed all eight classes and eleven fixture tests. The expanded call-site qualification ([run 48461429523](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48461429523), commit `01bf9cd3a0c735520e50a7f2de95b746f68c7b7d`) passed eighteen fixture tests and four native bytecode contracts, with [evidence artifact 16361546335](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48461429523/artifacts/16361546335).

Verified lexical offsets in the exact pinned JAR:

| Caller | Invocations |
|---|---|
| MultiChunk.calculateBuildings | canPlaceBuilding 613; placeBuilding 626 |
| LostCityTerrainFeature.generate | doCityChunk 295; doNormalChunk 306; generateDebris 685; ChunkDriver.actuallyGenerate 693; ChunkFixer.fix 732 |
| ChunkFixer.fix | generateVines 48; executePostTodo 53 |

Offsets are bytecode positions, not source lines, and do not prove branch dominance or executed order under mixins. The next diagnostic should observe generation from entry through post-todo completion without changing native decisions. Source review reveals additional cross-chunk hazards: ChunkDriver.updateAdjacent may directly update an already FULL neighbor; ChunkFixer.createVineStrip writes via LevelAccessor.setBlock on the neighboring edge; deferred callbacks can issue other writes. ChunkDriver.getBlock also populates the section cache during reads, so a cache insertion alone must not be labeled a newly changed voxel. Compare actual committed section writes and direct writes, tracking origin and destination chunks and distinguishing attempted from committed changes. Missing paths, asynchronous callbacks or truncated observations must prevent any claim of complete write-envelope certification.

The early native admission boundary is the canPlaceBuilding call before placeBuilding; do not invoke final BuildingInfo recursively from this boundary. The later StructureAvoidance check is not a complete native occupancy provider. Do not cancel native generation based on a diagnostic trace. Next deliverable: bounded, opt-in runtime write diagnostics with independently checked native signatures and controlled fresh-chunk evidence. No production mixin or compatibility JAR was changed here.

## Runtime write diagnostic staging checkpoint

- Starting revision: `11f33d3738b6e94ea1f26d4fa8698528f67c5c00`.
- NativeWriteTrace: `14fcd937c8e98d34bc6869b147c10dbdd24a65a4`; test: `b44bf8761c224f463469a3b988281662b361c0b0`; [Java qualification 48462641603](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48462641603) passed 2,318 assertions across ten suites (36 new).
- Expanded pinned bytecode qualification: [run 48462788626](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48462788626), commit `0f26e2df73e6e7391ea5c7520b1e173f88ffd5c5`, passed 20 regression tests and seven call-site contracts. New offsets: SectionCache.generate getSection 61, setBlockState 146; ChunkDriver.updateAdjacent direct setBlock 109; ChunkFixer.createVineStrip direct setBlock 29 and 80.
- Staged diagnostic-only Java sources under `src/diagnostic/java` (through `3f0ff6e7f1fa7bd5dca0096e75997875d416e46c`). They are deliberately outside the production compiler's src/main/java directory and unregistered. Proposed trace cap: 128 logged scopes per process, 16 retained destination chunks per scope; property `infinitedomain.lostcities.writeTrace`. Nested unlogged scopes stay isolated.

The wrappers preserve native return values and are intended to observe section writes after return, distinguishing equal previous state from changed state; direct neighboring writes report the native boolean, and post-todo callbacks flag an unknown path. Actual native compilation and mixin application have NOT been verified. Block entity, callback and other write paths remain incomplete; even a successful diagnostic summary cannot authorize placement. Before deployment, compile with the existing pinned Minecraft/NeoForge/MixinExtras classpath, stage a separate diagnostic JAR/config, verify exact injection counts, and run controlled fresh-chunk tests on the headed runner. Compare logged coordinates to independent block-state deltas. Do not replace production JAR or enable the staged mixins yet.

## Diagnostic replacement compilation checkpoint

- Starting revision: `dd6657e8b97ec268d25b8ea3bec23d7c292e7bde`.
- Diagnostic bridge separated from mixin-owned package: `e37fea789c511cf32c71e516be528ada0cb54dc6`.
- Isolated build and mixin configuration: `c7cbccad1d2f1733b8091fb3251f2113c14bb8a1`.
- [Native compile run 48466201737](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48466201737) succeeded against the actual Minecraft 1.21.1 server SRG JAR, NeoForge 21.1.248, nested MixinExtras 0.5.3 and exact Lost Cities 8.4.1 dependency. All 20 Java source files compiled; all four diagnostic mixin class files were checked. [Artifact 16363253366](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48466201737/artifacts/16363253366) contains the replacement JAR and build receipt. JAR SHA256: `7f0d51c7d578632dd85ebc25d1c667577ff95ecb49f0872fdd8449a4555bc2dc`.
- Production JAR SHA256 before and after build: `a5792c9317171bd8d4c8b512d98e1aa2ad01c1a52ae3da20506b682b8b83bd67`.
- [Placement regression run 48466201871](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48466201871) passed all 2,318 assertions across ten suites.
- Additional output collision and dependency preflight tests committed at `73a89c8762772d74107bbad1dbf2e1f3bc3941cd`; [follow-up build 48466313945](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48466313945) must be checked for final conclusion.

### Build/use boundary

The diagnostic artifact has the SAME mod ID as the production compatibility JAR and is a replacement, not an additional mod. Do not install both. Build output is explicitly prohibited inside mods directories; the script does not install anything. To reproduce, use Python 3.12, JDK 21 and a disposable or installed dependency library directory:

```sh
python dev/scripts/build_lostcities_diagnostic.py --libraries /path/to/libraries --lostcities /path/to/lostcities-1.21-8.4.1.jar --output /path/to/fresh-diagnostic-output
```

### Next runtime proof

Use a separate copied instance and disposable world, preserving the original compatibility JAR outside that instance's mods directory. Verify the selected diagnostic JAR against its build receipt. Enable tracing with JVM argument `-Dinfinitedomain.lostcities.writeTrace=true`. First verify launch and absence of mixin application errors, then generate fresh city, normal, multibuilding, rail and adjacent-structure chunks. Capture `ID_NATIVE_WRITE_TRACE` records and independent before/after block evidence, checking for truncated records, unknown paths, duplicate or missing observations and cross-chunk writes. Do not use this diagnostic package as a production release. Compilation does not establish runtime mixin application or write-envelope completeness, and no game launch or headed run has occurred in this checkpoint.

## Isolated runtime launch qualification

Follow-up compilation [48466313945](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48466313945) completed successfully, including five preflight tests. [Replacement artifact 16362703549](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48466313945/artifacts/16362703549), JAR SHA256 `ed197be1cec3f9c8bb9cf991f7ff701d436ec3a142d5caf29ae15925090292df`, preserved the production JAR hash.

Runtime harness `dev/scripts/run_lostcities_diagnostic_smoke.py`, introduced at `35c153db7534c0eab0fcee55c908bb1e0d9f8a70`, launches an isolated dedicated server with the exact dependency, diagnostic replacement, stock default Lost Cities profile and seed 73421. It refuses existing worlds, config and mods directories; binds loopback; enables write trace; requests a fresh 2x2 chunk area; logs startup, generation and shutdown; retains a runtime receipt, console log and trace records. The original production JAR is not installed in the disposable instance alongside its replacement.

At `2758604ce9d8379e133e0eb2ba065500d01a3b47` the smoke gate additionally requires four distinct origin chunks with both a normal return and nonzero observations, and the Linux timeout handler terminates the process group. Four new fixture tests cover duplicate origins, failed/empty observations, missing coordinates and existing-world preservation.

- Initial smoke execution: [48467527007](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48467527007).
- Strengthened smoke execution: [48467635048](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48467635048).

Consult actual run conclusion and artifacts; launch qualification remains pending until successful runtime evidence is read back. The stock profile is a controlled native baseline, not proof of Infinite Domain's full pack or third-party integration. Headed client proof, independent block delta comparisons and full write-path coverage are still required. No production JAR, live instance or existing world was changed.

### First verified native runtime execution

Run [48467527007](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48467527007), job 148883236293, completed successfully. Runtime receipt readback from job logs: serverReady=true, cleanStop=true, exitCode=0, traceCount=128, normalTraceCount=128, nonemptyTraceCount=81, errors=[], runtimeSmokePassed=true. [Runtime evidence artifact 16364074642](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48467527007/artifacts/16364074642) exists and was unexpired at verification. This qualifies the initial stock-profile headless runtime smoke only; the strengthened distinct-origin test is separately tracked. No independent block-delta or headed full-pack verification is implied. Next: analyze saved trace records, improve path coverage and reconcile trace coordinates with independently extracted saved block states before enabling any placement gate.

## Saved-world block-ID reconciliation checkpoint

Strengthened native runtime run [48467635048](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48467635048) completed successfully: nine build/smoke fixture tests passed, 128/128 normally returned traces, 81 distinct successful observed origins, clean shutdown, exit code 0 and no detected runtime errors. [Evidence artifact 16363922731](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48467635048/artifacts/16363922731) was verified available.

- `c2fd9001775ccb2d99993f4aa8084d17e04aedf6`: record up to 24 changed block-ID samples per generation scope, one per destination vertical section, updating the retained position on subsequent observed section writes in that scope. Log coordinates, origin, dimension, initial observed block ID and last observed written block ID. Native return values remain unchanged.
- `ec7b062a830002bfeacc903c4abe15372466e2d0`: independently decode saved Anvil chunks and compare sampled block IDs. Reject malformed records, flag non-full/missing/misaligned chunks and ambiguous repeated positions; retain before-state matches and other discrepancies. Initial qualification [48468289201](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468289201).
- `e5f219db2c508aab1e081d799e17e863f1ae60bf`: retain only requested saved chunks; add packed palette negative-coordinate and region cache fixture coverage. Follow-up qualification [48468348755](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468348755).

Reconciliation uses the existing saved-world NBT decoder. The diagnostic evidence gate requires at least one corroborated saved block ID and no malformed records, and reports all mismatches; it is not an occupancy or release gate. A match corroborates the sampled coordinate and persisted block ID, not full block-state properties, independent pre-generation deltas or exclusive attribution. Later writes can change a sampled block. Direct writes, callbacks and block entities still need further independent evidence. The next step after readback is to classify discrepancies and establish an independent before-state control for geometry comparison. No production JAR or world was modified.

## Independent same-seed control comparison checkpoint

Starting revision: `992376bb06fda35dc58da3dc12149aab4108f340`.

Both saved-world reconciliation runs succeeded:
- [48468289201](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468289201): 392 sample positions, 229 matched observed written block, 134 not-full, 27 different saved block, 2 matched observed before; zero malformed records. [Evidence artifact 16365016857](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468289201/artifacts/16365016857).
- [48468348755](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468348755): 390 sample positions, 227 matched observed written block, 134 not-full, 26 different saved block, 3 matched observed before; zero malformed records. Nine build/smoke tests and seven reconciliation tests passed. [Evidence artifact 16363948610](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468348755/artifacts/16363948610).

The two runs have slightly different sample counts despite the fixed seed; the trace budget and concurrent generation order need not select identical scopes. Do not combine positions across runs as a single experiment. Among fully generated positions, 229/258 (88.8%) and 227/256 (88.7%) corroborated the observed final written block ID. Neither run proves comprehensive geometry.

Commit `476b466b0686fbbb1dab08812630798a44055ebf` adds a same-seed no-city control world harness, prioritizing discrepancy-bearing completed treatment chunks (maximum 16). It uses the same Minecraft, NeoForge and mod JARs, copies the treatment generator settings, disables the Lost Cities dimension profile, checks for unexpected native traces and compares independently decoded saved block IDs. Five fixture tests cover selection, unavailable chunks, matching/different final states and before-to-after corroboration. Qualification run [48468648294](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468648294); verify final execution and evidence before claiming a result.

The control is an independent **final-state** comparison, not an instantaneous pre-write snapshot. Disabling native city generation can influence other generation operations and RNG ordering; a final difference alone does not certify ownership. The experiment does not set independentBlockDeltaVerified or placementAuthorized. Next: analyze control outcomes and independently snapshot relevant chunk sections immediately before and after native generation, then reconcile differences against the trace and account for external writes. No production assets, installed worlds or active placement enforcement were changed.

## Immediate origin-section delta checkpoint

Starting revision: `9c8cd4b5b1669e2c13c3f1da57e1b971b9af2383`.

The same-seed independent final-state control [48468648294](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468648294) passed: 16/16 requested control chunks loaded, zero unexpected native traces, 83 comparable positions (63 control-before/treatment-after, 12 same final block, seven unresolved final differences, one different control with treatment matching observed after). [Evidence artifact 16365661565](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468648294/artifacts/16365661565) verified available. This corroborates selected samples, not instantaneous before-state or full write geometry.

- `024254acc0d18f0e41798ef1d2ad8e58354ff19d`: independent origin chunk section reads immediately before and after native generate, with a bounded 64-section snapshot, opt-in property `infinitedomain.lostcities.sectionSnapshots`, separate from production builds and disabled by default. Compare exact block states, retain coordinates of observed changed section writes and accepted direct writes, and quantify changed positions covered by observations, unobserved changes, observed positions without a net change and observations outside the origin. No neighbor chunks are loaded. [Java regression run 48468969544](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48468969544) passed 2,332 assertions across eleven suites (14 new SectionDelta assertions).
- `68a1e6cd0315c3c8f29b6e72d6a58b9a9d4e9654`: native diagnostic smoke enables snapshots, audit validates arithmetic, bounds, unique origin records and meaningful evidence, retains absolute changed bounds and uncovered position counts. Four new Python fixtures. [Runtime qualification 48469083931](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48469083931) is the evidence checkpoint; inspect final conclusion and artifact before claiming runtime success.

The snapshot measures origin section net changes during the wrapped call, not all attempted writes, neighboring-chunk effects, block entity mutations or asynchronous callbacks. Coordinate coverage alone cannot prove exclusive attribution or exact final value. Unknown paths remain explicit. Geometry derived from completed generation is retrospective, not authoritative pre-placement occupancy. No live enforcement, production compatibility JAR, architecture or existing world was changed. Next: inspect uncovered origin deltas and extend diagnostic coverage for known direct writes/callbacks and relevant neighboring chunks without recursive loads.

## Cross-chunk direct-write evidence checkpoint

Starting revision: `392840938da9794025bbe2ab110f5967e5f28599`.

[Immediate origin-section qualification 48469083931](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48469083931) completed successfully, with 25 Python fixture tests, 128 captured scopes, 12,582,912 state comparisons, 319,344 changed positions, all 319,344 covered by an observed coordinate, zero unobserved origin changes, zero observed-no-net-change positions, 79 changed scopes, 65 outside-origin observations, and no audit issues. Saved-block reconciliation and independent control also passed. [Evidence artifact 16365018184](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48469083931/artifacts/16365018184) was verified available. This is 100% measured origin-delta coordinate coverage for this experiment, not global write completeness.

- `4674410f746e52b4755be7bc1157b4c0d8d52db8`: instrument known native adjacent-state and vine direct writes with block-state reads before and after the native call. Only access positions already read/resolved by the native path; no explicit chunk loading or enumeration. Preserve the immutable destination coordinate, native return value and generation behavior. Record accepted/rejected, outside-origin, readable, actual change and requested-state match. Cap direct samples at 256 per generation scope and explicitly report omissions/read failures.
- `333bf2c878dce86e483e372c9ad5085d15719968`: independently parse direct evidence, check scope membership, sample counts and negative-coordinate destination classification, reconcile accepted outside-origin observations against origin-snapshot accounting, retain unknown gaps. Six new Python tests. Qualification [48471937761](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48471937761); inspect final conclusion before claiming runtime proof.

No whole-neighbor snapshot, callback completeness or pre-placement owner catalog is implied. Retrospective geometry remains diagnostic; it must not become an authoritative clearance certificate. Next: use qualified direct-write results to isolate remaining paths; inspect native planner ownership decisions from the already-completed MultiChunk grid, without recursive BuildingInfo lookups. No production JAR or existing world was changed.

## Native planner ownership extraction checkpoint

Starting revision: `7e20840b9338ef7dbf406b283a103b874cd11c17`.

[Direct-write qualification 48471937761](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48471937761) passed: 82 direct samples, 53 outside-origin observations, all 53 accepted and independently changed to the requested state, zero dropped/read failures/request mismatches/unreconciled outside observations. [Evidence artifact 16366407758](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48471937761/artifacts/16366407758). Scope remains known direct paths in the tested run.

- `7f4e92a037a57b96d94d567beeeee0ef4a16f367`: read-only diagnostic mixins observe successful native MultiChunk.placeBuilding calls, then compare projected rectangles against the completed native MultiChunk grid by asset name and per-cell offsets. Native MB accessors avoid reflection; reads use completed grid getters, not recursive planner construction. 128-grid logging budget, max side 128. [Java core run 48473047384](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48473047384) passed 2,346 assertions across 12 suites, 14 new planner assertions. Native diagnostic compilation succeeded in [48473047428](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48473047428); runtime conclusion requires separate readback.
- `15096030a1521d9fcbcc8b62e830f0be62ceb6cd`: opt-in planner evidence enabled in disposable smoke; independent audit reconstructs absolute chunk rectangles and verifies counts/overlap/bounds. Three new Python fixture tests; [runtime qualification 48473124843](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48473124843) requires final readback. Empty verified grids are distinguished from nonempty owner evidence.

Horizontal multibuilding grid evidence is not a complete native occupancy catalog. Empty cells may contain single buildings, street/rail assets, terrain or other writes; vertical envelopes, pre-placement world/session identity and lifecycle revision remain unqualified. Next: inspect nonempty runtime evidence and extend the native owner inventory to single building lots and transportation before enabling any occupancy publication. Production JAR and existing worlds unchanged.

## Materialized native lot and transportation inventory checkpoint

Starting revision: `fca12265f9618cf3d0eaf72efff09b6a416b4cda`.

[Planner qualification 48473124843](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48473124843) completed successfully: four verified native grids, six multibuilding owners and 24 occupied chunks, nonempty grid evidence, successful native runtime and all 34 Python fixture tests. [Evidence artifact 16366337348](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48473124843/artifacts/16366337348) verified available.

- `78682a5e7f2dc0db078dfe7d131b29aeab774156`: diagnostic-only adapter wraps the existing native generate call sites for BuildingInfo.getBuildingInfo and getRailInfo. Observes materialized building asset, multi asset and offsets/dimensions, ground, floors/cellars, planned road/street, highway axes/levels, railway type/level and bridge/corridor/dungeon candidates. Does not invoke recursive planner lookups, lazy bridge/corridor resolution, or getBuildingBottomHeight (which mutates floor/cellar counts). Bounded 512 lot observations. Native compile passed in [48475743755](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48475743755); runtime still requires readback. [Placement core 48475743679](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48475743679) passed 2,346 assertions.
- `d8dc5835e6b8d302c5e61e4311029319ad85b128`: inventory audit with four new fixtures checks building asset identity, offsets, conflicting records, rail membership, cross-checks native multibuilding rectangles and retains classification and unknowns. [Runtime qualification 48475829774](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48475829774) requires final readback.

These are planning fields available during native generation, not a complete world-scoped pre-placement authority. Bridge/corridor/dungeon candidate flags do not prove actual placement. Planned ground/floors/cellars are not conservative write bounds. Grid discrepancies are reported, not treated as clearance; unknown rail data and unclassified cells cannot authorize placement. Next: qualify actual runtime lot records and cross-check against observed geometry; capture actual resolved transportation/part calls, then construct a conservative owner catalog with explicit missing coverage and lifecycle revision before using any gate. No production JAR, installed mods or existing world changed.

## Conservative geometry catalog and admission replay checkpoint

Starting revision: `590718490a42b4d9a9203d1b46eb427172be2397`.

[Expanded native lot qualification 48475829774](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48475829774) passed: 145 lots, 145 rail records, 24 building lots (9 single, 15 multi), 29 street/park, 9 highway and 19 railway classifications. All 15 observed multibuilding lots matched their native planner rectangles; no inventory audit issues. All 38 Python fixtures passed. [Evidence artifact 16369005131](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48475829774/artifacts/16369005131) verified available.

- `2d1902c4187f448414f2723315b0d0e6c217651f`: build a combined retrospective diagnostic catalog from same-run qualified native grids, materialized lots, independent origin deltas and direct-write evidence. Compare nominal six-block floor/cellar/roof bounds against measured origin changes, quantify escapes, preserve cross-chunk destination columns, reserve whole-height columns for recorded native owners or observed changes, and distinguish unclassified changed lots from apparently empty lots. Four fixture tests. [First catalog qualification 48476479962](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48476479962) passed catalog construction and saved-block reconciliation steps; full run conclusion and metrics require readback.
- `adbae5bb42660fda931162eb6587d7c277cf0b31`: export real qualified partial catalog claims and replay through the existing Java PlacementAdmission engine with explicitly incomplete snapshot. Each protected column probe must return CONFLICT; an outside probe must return UNKNOWN; no ALLOW permitted. [Replay qualification 48476606251](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48476606251) requires final readback.

Whole-height columns are intentionally conservative and may reject usable underground/overhead space. They are diagnostic conflict hypotheses, not authoritative geometry or a guarantee of coverage. Catalog complete and placementAuthorized remain false. Do not publish this offline catalog as a live occupancy snapshot or feed it to a planner that assumes complete rectangular coverage. Next: inspect measured nominal escape magnitudes and actual Java replay results; implement a world-scoped live deny-only bridge consuming already-materialized native plan ownership, with bounded lifetime, invalidation and no implicit clearance. Full write envelopes and complete native/foreign coverage remain prerequisites for live ALLOW. No production JAR or existing world changed.

## Live session conflict provider checkpoint

Starting revision: `5975e3ee32fa43714c4fb646231b68641bc4380c`.

[Combined geometry catalog 48476479962](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48476479962) and [Java admission replay 48476606251](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48476606251) passed. 154 reserved columns; 154/154 conflict probes and one unknown probe; zero ALLOW. 24 measured building lots escaped nominal bounds, maximum 69 blocks below and two above. [Evidence artifact 16369220768](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48476606251/artifacts/16369220768) verified available. Nominal building geometry is insufficient to cover native terrain effects.

- `ed5a2f08d3bb48ad216f8679a064cb9fb4c38989`: bounded synchronized conflict-only provider, full-height native columns, atomic rectangle insertion, explicit saturation and invalidation. Never grants clearance. Initial 25 Java assertions passed.
- `921ea3840e17ce0cb648af90752734a6be05e447`: opaque provider-specific epoch tokens prevent stale and foreign-provider records; live diagnostic bridge consumes already-materialized native lot and rail decisions, including full multibuilding rectangles. Weak ServerLevel keys, maximum 16 world sessions, 16,384 columns per world, and lifecycle invalidation at native cleanUpInternal. No recursive planner calls. [Java run 48477746292](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48477746292) passed 27 provider assertions, 2,373 total across 13 suites. [Diagnostic build 48477746206](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48477746206) passed native compilation; runtime pending at checkpoint.
- `2b0a8fea867ec32266b8b18b3b7f44e3537888f5`: four new Python audit fixtures and actual game self-probe qualification with session identifiers, known claim conflict responses, monotonic column count and cleanup reporting. [Live qualification 48477808899](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48477808899) requires final readback.

The bridge is opt-in diagnostic code only, not an active foreign-structure cancellation hook. Conflict hints cover recorded native ownership, not all future write destinations. Whole-height claims are intentionally broad; capacity omissions remain unknown. Cleanup hook runtime evidence and actual external candidate integration remain outstanding. The read-only preview cannot grant ALLOW. Next: verify live qualification, strengthen lifecycle and saturation evidence, and connect to real native external structure candidate observation in shadow mode before any enforcement. Production compatibility JAR, installed mods and existing worlds unchanged.

## External structure shadow integration checkpoint

Starting revision: `5809f76fb67e905c6cb27f65b3ed5ad809c44ab2`.

[Live conflict qualification 48477808899](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48477808899) completed successfully: 128 live probes, 128 CONFLICT, one observed session, one native cleanup invocation reporting zero closed sessions. Actual populated-session cleanup therefore remains unqualified. All 46 Python fixtures passed. [Evidence artifact 16368433462](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48477808899/artifacts/16368433462) verified available.

- `ff39d09f51a36471bde7d66dfae227eb1f26c61b`: opt-in non-cancelling shadow hook at Minecraft 1.21.1 StructureStart.placeInChunk HEAD. Observes registered structure asset ID, start and placement chunk, bounded piece count and union of native piece bounding boxes. Explicit footprint-only query through the live conflict provider; no verified foreign write envelope, no new chunk lookups or admission. Maximum 512 observations, 4,096 pieces per observation. The existing Java core passed [48479758315](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48479758315); pinned native compilation passed [48479758280](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48479758280).
- `37747068476a57fd477e7261b2349a5c0066d62d`: four additional Python fixtures and smoke-enabled shadow observation. Audit compares the live footprint result with same-run retrospective partial catalog, counts unique structure starts separately from chunk placement calls, distinguishes missing-at-query evidence from retrospective overlaps without asserting damage. [Shadow qualification 48479834826](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48479834826) requires final readback.

Only the observed piece union is evaluated; union boxes can include empty volume between pieces. Terrain adaptation, afterPlace callbacks, and other writes outside the pieces remain unverified. Shadow evaluation never cancels native placement or authorizes clearance; the stock test world does not include the full modpack's external structure assets. Next: verify shadow runtime evidence and quantify early UNKNOWN versus later overlap, qualify populated-session cleanup, and stage a controlled third-party structure fixture. Production compatibility JAR, installed mods and existing worlds remain unchanged.

## Controlled external structure fixture checkpoint

Starting revision: `7f2da1998c489e13b19aedbdff39f7febc2ec1a1`.

[External shadow qualification 48479834826](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48479834826) passed: 35 actual native placement calls, two unique starts/two registered assets (minecraft:mineshaft and minecraft:trial_chambers), 28 live CONFLICT matching retrospective CONFLICT and seven live UNKNOWN matching retrospective UNKNOWN. No mismatching recorded decisions or ALLOW; all 50 Python fixtures passed. [Evidence artifact 16370416692](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48479834826/artifacts/16370416692) verified available. Two starts are insufficient to generalize to the full pack or all generation orders.

- `a0c51480805af267c82644d0b487736cc2782d3b`: deterministic Minecraft 1.21.1 data pack generator for registered custom rigid jigsaw asset id_fixture:marker_lot, 5x3x5, 75 magenta glazed terracotta markers, no entities, no terrain adaptation, random-spread spacing three. Uses standard registry and template paths; exclusive creation in a fresh disposable world. Two fixtures independently decode generated NBT and validate exclusive data-pack paths. Optional smoke flag does not change the stock qualification world.
- `b98ee2a56ef79e14d87ac5c5a197b0970fa42013`: separate fixture server with shared read-only installer libraries, independent save/console and configuration, same dependency hashes. Actual custom placement footprints are joined with independently decoded full Anvil chunks. Count intact, partial, absent and unavailable starts; missing/full-status-incomplete chunks are not air. Three audit fixtures. Gate requires two distinct actual fixture starts and persisted marker evidence, not merely registry registration. [Fixture runtime qualification 48483903399](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48483903399) requires final readback.

The controlled fixture is a new test asset, not a substitute for the original modpack structures. Marker absence or a different saved block alone cannot establish which generator changed it. No generation-order correction or cancellation is justified by the stock two-start result. Next: qualify the actual fixture registry/loading and saved markers, then compare a matching no-city control with the same fixture and expand native conflict/marker correlation. Populated-session cleanup and real third-party pack assets remain outstanding. Production JAR and existing worlds unchanged.

## Custom fixture root publication repair and independent control

Starting revision: `0048dc7b83a070d5c67c2cbd4f46040be3ba3900`.

[Fixture qualification 48483903399](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48483903399) failed only the custom fixture evidence step. All 55 Python fixtures, stock native qualification and fixture-server smoke passed, but custom starts=0. Downloaded and inspected [fixture failure artifact 16371461892](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48483903399/artifacts/16371461892): server console confirms automatic discovery/loading of file/id-external-fixture, 35 vanilla shadow calls, no custom shadow calls, no relevant registry-loading errors. No marker survival conclusion is possible. The inspected 1.21-era JigsawPlacement implementation publishes its root piece list only within the positive-depth branch. This explains the likely failure mechanism; exact pinned runtime confirmation is still required.

- `6379d1a133dd1855bea34e17956e986e3e9c41f8`: fixture expansion size changed from zero to one. The template has no jigsaw connectors, retaining the intended single 5x3x5 piece. Regression checks positive depth and no terrain adaptation. [Corrected fixture qualification 48484662321](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48484662321) passed preflight; inspect final runtime and marker evidence.
- `a0f5c6c1ecab5bc11d53c655603a0be159afc659`: independent no-city fixture control using exact same seed, regenerated byte-identical datapack, verified file hashes, isolated world, matching start chunk and exact piece bounds. Select up to 16 complete treatment starts, prioritizing absent/partial markers. Classify both intact, control intact/treatment damaged, other differences, unavailable and unmatched. Four additional Python tests. [Combined fixture/control qualification 48484761024](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48484761024) requires final readback.

The first failed test is a fixture defect, not evidence of production generation interference. The repaired fixture may expose additional placement or saved-chunk issues. Independent matched control differences are not proof of individual native write attribution. No enforcement, production JAR, original assets or existing worlds changed. Next: verify repaired fixture and control outcomes, inspect exact matching start counts, then use native write evidence to isolate genuine interference before applying any correction.

## Exact voxel intersection checkpoint

Starting revision: `fb2ad4806f6894cad1dc2862b7cf0cd72eb8dfbd`.

[Corrected fixture 48484662321](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48484662321) and [matched no-city control 48484761024](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48484761024) passed. Positive jigsaw depth resolved the zero-start defect. 18 custom starts, all with a broad conflict indication, 930 saved markers, ten completely intact starts, eight incomplete starts (420 unavailable positions). Ten exact start/bounds control matches were both intact, no observed treatment damage in the complete matched sample. All 59 Python fixtures passed. [Evidence 16371689872](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48484761024/artifacts/16371689872).

**Decision:** Do not turn the full-height column conflict hint into cancellation. It would reject known intact coexisting fixtures. The earlier full-height protection catalog is deliberately a broad diagnostic, not an authoritative exclusion zone.

- `0fa66a05f320c1ca5dd306440c526cb05c02e73a`: opt-in fixture-only independent net changed-voxel mask capture, bounded to the existing 128 sampled origins and 64 sections. Little-endian Java BitSet compressed with zlib and Base64; population checked against the independent section comparison. Record marker removals/creations within those snapshots. No additional world reads beyond the existing before/after section snapshots. Native compile passed [48486871036](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48486871036); [core 48486870941](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48486870941) passed all 2,373 assertions.
- `8864605534fb94f9ac6fd106534f94630f1ad297`: independent bounded decompression, exact population and companion-summary membership/value checks, negative-coordinate-safe per-voxel fixture intersection. Report measured changes, no net change, unmeasured positions, broad conflict without measured intersection and marker changes. Five additional Python fixtures. [Voxel qualification 48486966883](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48486966883) requires final readback.

Net change masks do not prove every attempted write, cross-origin attribution, future clearance or ordering. Marker integrity alone cannot establish whether a structure was generated over a native building. Next: read voxel qualification, measure native architectural occupancy separately from terrain changes, select an unchanged real pack asset and test native coexistence/adjacency with actual pack data. Eight incomplete fixture starts remain unresolved. Production assets and existing worlds unchanged.

## Exact voxel readback and original asset staging

Starting revision: `fcc329c9b62234cae87db00f2232b09e84394a93`.

[Run 48486966883](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48486966883), job 148948145922, completed successfully; verified job steps and log receipt. All five new voxel tests passed (64 Python fixture tests total). 128 measured origins, 320,642 net changed voxels, 406 fixture positions intersected, 779 measured positions without net change, 165 unmeasured positions; 14 fully measured starts, eight starts intersected, six broad conflicts without measured intersection. Zero marker removals or creations and no audit issues. Ten comparable same-seed control starts were intact in both worlds. Placement authorization remained false. An intersection does not establish architectural damage or temporal ordering; zero marker removals is not evidence that native architecture survived.

Commit `25a2a9a8cab9bdb4f08df9a832319dda6f27a503` adds `dev/scripts/stage_lostcities_real_asset.py`. The selected existing template is `infinite_domain:wasteland/radio_mast`, blob `feecb8a42385ffac39323e1b652c4a6635ff09d0`, with pinned original structure and pool definitions. Its primitive wasteland biome registration is intentionally disabled in production. For a disposable stock-profile experiment only, the staging script replaces the biome tag and creates a dense single-asset structure set; it retains the original NBT bytes, rigid pool and beard_box terrain adaptation. Four local synthetic staging tests passed; local tested script blob matched remote readback `6c422b8bd7990209c90186ab40c678564a2dad67`. Actual template staging and runtime are not yet verified. Do not install this datapack in an existing world or use it as a production reactivation.

From a checkout at the pinned revision or later with unchanged pinned assets:

```sh
python dev/scripts/stage_lostcities_real_asset.py --self-test
python dev/scripts/stage_lostcities_real_asset.py --repo /path/to/checkout --world /path/to/new-disposable-world
```

Next: qualify the pinned template palette/dependencies, integrate staging into paired treatment/control smoke harnesses, verify original asset placements and saved-state survival, and independently classify native building/transport occupancy versus terrain changes. The diagnostic registration is not the production spawn policy. No production assets or installed worlds were changed. Local GitHub DNS was unavailable, so repository writes and readback used the authenticated connector; no new runner execution was performed in this checkpoint.

## Original asset sparse geometry and dependency preflight

Starting revision: `1706f7506e340184565a5e1e018f08d933a4728b`.

- `f10e8374e068bbbd5b1a84cbad633259e3d89e79`: original asset audit validates pinned NBT hash, dimensions, single palette, unique in-bounds coordinates, palette indexes and optionally supplied runtime block IDs; exports exact sparse local positions and states. Six local synthetic regression tests passed; actual pinned asset decoded locally using the repository decoder's NBT logic. Tested script blob `36e25a45ecb6413c9f9096e9b86a81d698433dab` matches remote readback.
- Radio mast actual NBT: 2,397 compressed bytes, DataVersion 3955, dimensions 15x28x15, 6,300 bounding-volume positions, 576 explicit entries (480 material, 96 explicit air, 5,724 omitted positions), 21 palette states / 20 distinct block IDs, one spawner block entity, zero template entities. Nonvanilla namespace entry counts: tfmg 272, immersiveengineering 90, create 7, wastelands 1, the_wasteland_reworked 1. The pinned original cannot be faithfully tested with only NeoForge and Lost Cities installed. No runtime registry dump was supplied, so missingBlockIds=null and registryIdsCovered=false; no placement authorization.
- `5fdea7071457eca26266019ef7e47e616870c7a3`: diagnostic CI now sparse-checks out the three pinned original asset inputs, runs audit/staging self-tests and actual isolated staging, retains geometry and staging receipts separately. It does not launch the original asset on the stock diagnostic server. Push-workflow lookup returned no runs yet at this checkpoint; CI execution and artifacts require readback.

Do not replace unavailable block IDs with vanilla surrogates. For a faithful experiment obtain an actual runtime registry inventory from the copied authenticated full pack (including its KubeJS registrations), verify all required IDs and properties, and retain identical dependency hashes between treatment and control. Sparse material positions are not certified native geometry; explicit air can overwrite blocks, omitted positions are not implicit air, and beard_box terrain adaptation can affect beyond the template. Resolve actual piece transform and native architecture independently before drawing coexistence conclusions. Production assets and installed worlds remain unchanged.

Reproduce offline:
```sh
python dev/scripts/audit_lostcities_real_asset.py --self-test
python dev/scripts/audit_lostcities_real_asset.py --template kubejs/data/infinite_domain/structure/wasteland/radio_mast.nbt --out /path/to/new-geometry.json
```
Supply `--registry /path/to/actual-block-ids.json` (JSON array of IDs) for dependency coverage comparison. A supplied registry with missing IDs exits 2 while preserving the report. A complete ID list is necessary but not sufficient for runtime qualification.

## Native template transform evidence checkpoint

Starting revision: `7475a9462473a9d7a59f1cb74caf80273ad5865f`.

[Original asset preflight 48621173476](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48621173476) completed successfully. Job 149419535836 confirms all preflight steps, six asset audit and four staging self-tests, actual pinned template decode and byte-preserving staging; `templateUnchanged=true`, `placementAuthorized=false`. All remaining stock diagnostic steps also passed. [Original asset evidence 16442680625](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48621173476/artifacts/16442680625) verified unexpired. Template SHA256 `1a80832331e3f387dbc63b6d5e70309800bbfaf4a5836eed5de656482fe3061d`. Actual runtime block registry and full-pack real asset launch remain unqualified.

- `6613d7a475c573e53f5ef5becc73cdd8f3f96deb`: existing opt-in external shadow bridge emits actual native pool piece origin, rotation, inclusive bounds, start and target chunks for controlled marker fixture and original radio mast only, when the start contains exactly one concrete SinglePoolElement piece. No additional planner/world lookup or placement cancellation. Commit readback verified. [Native compile/runtime qualification 48622308300](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48622308300) was in progress; [Java placement core 48622308397](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48622308397) completed successfully.
- `e7b931c40cc42888970baee8acd1939126d44139`: sparse local-to-world projection and native transform audit; all four Y-axis rotations, negative coordinates, exact inclusive native bounding-box check, deduplication, stable per-start transform and fixture target membership. Preserves explicit air/material/special roles and does not manufacture omitted positions. Seven new synthetic regression tests written; execution not yet verified.
- `e2374f068afa080705dc545c6288491df98d0884`: adds self-tests and runtime fixture transform qualification to diagnostic CI. Push-workflow lookup had not yet returned a run at this checkpoint. Read actual run and artifact before claiming qualification.

The zero-pivot rigid projection is a diagnostic hypothesis until compared to actual native piece receipts. Square fixture bounds cannot distinguish all directional transforms independently; require asymmetric controlled geometry with persisted marker coordinates for stronger proof. Block-state properties are retained in local form, not rotated; processors, jigsaw replacement, terrain adaptation and other external writes are not modeled. Template ID is inferred from the two controlled registrations, not verified from pool-element serialization. No placement authorization, live policy, production JAR or existing world changes.

Next: verify native compilation and fixture transform run; add asymmetric marker evidence and independent saved-state reconciliation. Obtain full-pack block registry and exact dependencies before launching original radio mast. Separate real architecture from terrain adaptation and avoid using the broad footprint or sparse projection as an unconditional exclusion zone.

## Asymmetric saved marker qualification

Starting revision: `43cf14de142fb3a7020268c057375225ea537ab6`.

[Transform run 48622505961](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48622505961) passed (job 149424313793): 18 projected starts, 36 placement targets, 1,350 projected material positions, rotations NONE 5, CLOCKWISE_90 6, CLOCKWISE_180 4, COUNTERCLOCKWISE_90 3; zero audit issues and no placement authorization. [Evidence 16445125954](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48622505961/artifacts/16445125954) verified available. Native compile/runtime run 48622308300 also passed.

This revision introduces two distinct glazed terracotta marker IDs at non-symmetric local coordinates in the existing isolated 5x3x5 marker fixture. The broad survival audit counts the three marker IDs without pretending to prove orientation; a separate saved-orientation auditor independently decodes final full Anvil chunks and compares exact marker IDs to native-transform-projected positions. Four new synthetic tests; CI requires at least one fully exact start per rotation and no detected wrong-marker permutation. Missing chunks remain unknown. All changes are atomic with CI and fixture tests. Previous magenta-only net-change counters are not directly comparable with the revised fixture: those counters still refer to magenta only. The no-city control continues to regenerate identical fixture bytes and compare broad survival; independent per-rotation control verification remains future work.

This is a diagnostic fixture revision, not a production asset edit. Runtime results require readback. A successful saved marker test does not prove directional state properties, complete native write envelopes, or full-pack adjacency. The real asset still requires its full-pack registered blocks. No production JAR or existing world modified.

## Asymmetric coverage repair

Starting revision: `3b9e8309bdd9e6fec15c00929354fbf24847afc8`.

[Run 48623869498](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48623869498) failed at saved asymmetric orientation qualification; preceding build, smoke, transform and fixture gates passed. Job 149429164285 reported 930 exact readable positions (23 accent matches), zero observed mismatches, ten fully exact starts (NONE 3, CLOCKWISE_90 5, COUNTERCLOCKWISE_90 2), eight incomplete starts and 420 unavailable positions. CLOCKWISE_180 had no complete saved start. [Failure evidence 16445191656](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48623869498/artifacts/16445191656) available. Missing coverage is the observed reason for failure; incorrect rotation in unavailable positions remains untested.

Commit `8193e9c23f162bbecc9c72646c5e31a5d8dc9d03` changes the disposable treatment smoke harness: collect actual fixture transform receipts, wait until all four rotations have been observed, freeze their destination-chunk union (96-chunk cap), explicitly force-load and poll each requested chunk, and initiate successful shutdown only after native smoke and coverage gates pass. Three new synthetic coverage tests written. The original orientation requirement remains unchanged. Timeout, invalid fixture bounds, inconsistent transform or budget exhaustion cannot qualify coverage. Report requested, loaded and missing chunks; loaded acknowledgments are not a substitute for independent saved Anvil FULL status checks. New CI execution requires readback.

No production data, assets, JAR or installed world changed. Next: verify complete saved orientation coverage; run the existing matched no-city control and then extend it to exact transform/marker comparison.

## Coverage harness source correction

Starting revision: `26ee508958fc7b92632279797d353a403df2d93f`.

[Run 48633694247](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48633694247), job 149464160366, failed in Python preflight: SyntaxError, unterminated string literal at line 67 of run_lostcities_diagnostic_smoke.py. No new Minecraft launch occurred. The source insertion accidentally expanded a JavaScript replacement-string token at the regex end anchor, duplicating and splitting the original run function. This is an implementation defect, not a runtime chunk-completion failure.

Commit `d6ca3d1938fb812c9f270a0523c26b7b3f8e8114` reconstructs the intended single FixtureCoverage class and run function, replaces the regex end anchor with Python's explicit end-of-string anchor, and removes the duplicated body. Exact committed source readback verified (blob c8ba0f34721073139687fe42d67eb828fdf2fcec, 208 lines). Existing three coverage regression tests retained. New Python execution and native runtime qualification remain pending; do not claim the repair passed until CI readback. Use literal replacement callbacks or direct string concatenation for future automated source edits, and verify syntax before claiming execution.

Production assets, installed mods and existing worlds unchanged. Next: verify the repaired preflight, then the fixture completion and saved orientation receipts before proceeding to matched control improvements.

## Paired orientation qualification

Starting revision: `0861d037330a022089db6624d4dbae73e7bfd291`.

[Run 48636405133](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48636405133), job 149473848045, completed successfully after source correction. All diagnostic steps passed. Coverage receipt complete, no missing requested chunks. Final saved orientation: 1,740 matched readable positions, 44 accent matches, zero mismatches, 19 exact starts (NONE 5, CLOCKWISE_90 8, CLOCKWISE_180 1, COUNTERCLOCKWISE_90 5), 15 incomplete starts / 810 unavailable positions. Broad control: 16/16 both intact. Native voxel evidence: 128 measured origins, 393,614 changed voxels, 599 intersected candidate positions, 706 measured no net change, 1,245 unmeasured; five broad conflicts without measured intersection; no observed magenta removals. [Artifact 16451650788](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48636405133/artifacts/16451650788) verified available.

This revision reserves a complete exact treatment start for each rotation in the existing 16-start control budget before prioritizing other complete starts. It compares actual native transform receipts (origin, rotation, bounds) for every selected start and independently decodes the control's saved marker IDs. The paired report requires matching transforms for all selected starts and at least one exact pair per rotation, with no incorrect marker permutation. It retains the prior broad comparison and reports missing, mismatched or unavailable controls explicitly. Five new synthetic tests written; execution and paired artifact remain pending. No production authorization; fixture evidence does not establish native architectural integrity or qualify the original modded template. No production or installed-world changes.

## Reciprocal city-preservation evidence

Starting revision: `41e2fb383edc07d9820f42219880d1b6fc115bc1`. [Run 48649489435](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48649489435), job 149520676241, completed successfully: all 16 selected starts had identical native transforms and exact saved markers in both worlds; NONE 3, CLOCKWISE_90 7, CLOCKWISE_180 1, COUNTERCLOCKWISE_90 5; no missing rotations or control transform issues. [Artifact 16457975641](https://github.com/mrcalzon02/Infinite-Domain/actions/runs/48649489435/artifacts/16457975641) verified available.

New diagnostic adds a city-enabled, fixture-absent same-seed baseline with identical JARs. It reads full saved palette states (including properties) at exact paired fixture positions and a two-block halo, deduplicates overlapping neighborhoods, and classifies baseline native net-change evidence separately from unmeasured regions. Limits: 96 requested chunks and 20,000 positions. Four synthetic regression tests written. The evidence gate requires comparable positions and actual comparable native-changed voxels, not zero differences: differences are observations for investigation rather than conclusive damage or causality. No architecture ownership or production placement authorization. New CI execution and results pending. Original asset dependencies and headed full-pack test still outstanding. No production assets or existing worlds modified.

## Actual Core30 modpack generation test — installer blocker

Diagnostic run 48652192494 completed successfully, but did not certify gameplay or architectural preservation. User requested direct actual-modpack testing, so further synthetic expansion was suspended.

[Core30 full-pack run 48672004877](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48672004877), job 149600217328, controller commit fbd744d6216405c48db9e20e6d81cf28077d6d69, failed before Minecraft launched. Runner identity, Java 21, all 183 pinned third-party dependencies and 11 tracked project JARs, and original radio mast staging passed. The disposable copy enabled the original pinned NBT via temporary overworld registration and dense structure set; production registration remained unchanged. NeoForge 21.1.248 installer downloaded and started, but failed retrieving the vanilla server manifest with java.net.SocketTimeoutException (connect timed out). No world generated, no saved structure results. [Failure evidence artifact 16467916293](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48672004877/artifacts/16467916293) verified available.

Retry controller [fdcf91fc09ac1014156a7ad32fc56f4e090c08b9](https://github.com/mrcalzon02/Dens-Mortis/commit/fdcf91fc09ac1014156a7ad32fc56f4e090c08b9) reuses an existing Core30 benchmark server runtime only when its exact argument-file and server-JAR hashes match a previous local launcher manifest and the current benchmark validator passes. Otherwise attempts the pinned installer up to three times with bounded backoff and validates completeness. Installs remain isolated; no live modpack or existing saves modified. Retry execution and results are not yet verified. The full-pack dedicated server uses the existing explicit client-only mod exclusion policy; it is not a headed client gameplay proof. Production adjacency enforcement remains unimplemented/unqualified.

## Real full-pack generation and LCI ownership

[Core30 retest 48676179400](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48676179400), job 149614694133: reused NeoForge 21.1.248 from id-smoke cache (win_args SHA256 eb15063cd3551f588c6dd211826da06b7f2d5a26f1eb5321ee6d40ab8d4b0ac3; server JAR SHA256 1808fab692dc44b2d474295d1cdd9f1fe8a7dceab4f594210873646fafdf1359), launched actual server, completed both 64-chunk regions, 282 saved full chunks, zero saved radio mast starts. The placement gate failed. [Runtime evidence 16470645779](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48676179400/artifacts/16470645779) independently retrieved and logs inspected; Lost Cities and both Dungeons Arise modules loaded, one valid Infinite Domain start in first tile and zero in second. Exact identity of that start and reason for no mast not yet established.

[Dens-Mortis e2cf32ab4b53cbf2173753895233fc558fed4931](https://github.com/mrcalzon02/Dens-Mortis/commit/e2cf32ab4b53cbf2173753895233fc558fed4931) changes the disposable mast's test biome tag from vanilla overworld to the pack's actual lostcities_city_biomes tag; adds registry presence probes and saved start/biome inventory. This tests a plausible biome eligibility cause, not a confirmed fix. It also exposes the existing fixed workflow via LCI owner runner profile infinite-domain.core30.worldgen, with workflow_dispatch and existing owner confirmation controls intact. [Real retest 48681881701](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48681881701) in progress at actual generation step as checked; no placement result yet.

[Dens-Mortis 45e044fa4d6bb6907ef7481296a1b02d9dcefed3](https://github.com/mrcalzon02/Dens-Mortis/commit/45e044fa4d6bb6907ef7481296a1b02d9dcefed3) adds direct LCI native capability minecraft.infinite_domain.worldgen, fixed radio-mast-smoke arguments, owner-approved runtime config and immutable job/result integration, machine lock, checked local source and full prepared input/library inventory hashes, fixed benchmark/audit subprocesses, unique disposable run IDs, and persisted report hash readback. Local provider requires a prepared id-real checkout containing the actual benchmark and saved-world auditor, verified Java and launcher cache, and an approved local LCI job; it does not use GitHub transport. Neither installation nor physical LCI execution is claimed. Five new adapter tests and one broker test written. [LCI acceptance 48682143511](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48682143511) reported failure; job logs returned BlobNotFound at first checks, so cause and test execution remain unverified. [Portable package run 48682143813](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48682143813) in progress at check. Preserve existing approval and authentication boundary; no automatic deployment or live game changes.

Next: obtain real mast retest and registry evidence; investigate actual missing start or block discrepancies; recover LCI acceptance logs and qualify the local provider on Core30 through native owner approval. Do not present either test launch or diagnostic receipt as gameplay acceptance. Production adjacency remains unimplemented; no production data or live saves changed.

## Original radio mast actual full-pack acceptance

[Core30 run 48681881701](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48681881701), job 149634605354, all steps passed. Actual saved world: 271 full chunks, 22 radio mast starts, all 22 intact by block-ID comparison, 10,560/10,560 expected material block IDs matched. Rotations: NONE 7, CLOCKWISE_90 8, CLOCKWISE_180 2, COUNTERCLOCKWISE_90 5. The real runtime registered both mast and diagnostic structure set; 290 Infinite Domain structures and 148 structure sets. Both 64-chunk generation tiles completed; Lost Cities, Dungeons Arise and Seven Seas loaded. [Artifact 16473027746](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48681881701/artifacts/16473027746) downloaded and inspected: selected exact id-real-48681881701 members, because broad historical upload glob also included earlier failed runs. Baseline 48676179400 and treatment manifests have matching seed, launcher and mod name/size inventory, and exactly two differing configuration paths (mast biome registration and read-only registry probe). One Moonlight/Fabric API compatibility warning logged as ERROR; no inference of a placement failure from that warning. Visual layout probes absent; production architectural preservation not qualified.

Project commit 24a15ff8c06f4d8ade3c126092392d73c5a0442c adds read-only comparison of the actual retained worlds using native saved start bounds, original sparse material/explicit-air/omitted positions and two-block external halo. Reports exact saved block-state differences, unavailable positions, and non-air-to-air transitions by role; does not infer native ownership or exclusive causation. Same-seed baseline registered the mast with ineligible vanilla biome tag and observed zero starts. Dens-Mortis e8314ef241768580d3f16982fbebe3e738b44a80 launches this actual saved-world readback and prepares owner-reviewable LCI native runtime config fragment from the successful physical pack. [Run 48694413839](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48694413839) in progress at check; no readback result claimed yet. No live LCI config, installed pack, existing saves, or production biome registration changed.

LCI offline acceptance 48682143511 rerun requested; latest job 149676938350 also failed and logs remained inaccessible (BlobNotFound). No claim that adapter tests ran or passed. Actual local LCI execution remains gated by installed owner-approved native configuration and job; the hosted runner must not bypass that boundary. Prior portable package run jobs skipped. Need scoped artifact uploads on future generation run and independent physical native LCI proof.

## Actual surrounding-world readback and terrain-adaptation mitigation

Readback 48694413839 failed before opening the worlds because a controller template incorrectly expanded the literal PowerShell GITHUB_RUN_ID variable. Fixed in Dens-Mortis 9793cf0edf459eea6e8aa04282f2c4e8b5aca66f. [Physical readback 48699174048](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48699174048), job 149694095557, subsequently completed successfully, including actual saved-world comparison and LCI inventory preparation. [Artifact 16480176802](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48699174048/artifacts/16480176802) downloaded and inspected. Compared baseline 48676179400 and treatment 48681881701: 254,144 positions; 229,753 identical, 22,023 different, 2,368 unavailable (all halo). Per role same/different/unavailable: material 49/10,511/0; explicit air 1,957/155/0; omitted 122,224/3,704/0; halo 105,523/7,653/2,368. Thus 11,357 differences outside explicit template writes, and 3,679 baseline non-air to treatment air transitions (halo 1,839; omitted 1,685; explicit air 155). Common halo transitions stone to dirt 1,958; air to dirt 1,098; dirt to air 715; coarse dirt to air 605; stone to air 428. Omitted coarse dirt to air 714, dirt to air 607. These include terrain changes and do not independently prove demolished city architecture or causation.

[Mitigation controller d125b8e913d89149fe86ec32aa8a62d02179d47e](https://github.com/mrcalzon02/Dens-Mortis/commit/d125b8e913d89149fe86ec32aa8a62d02179d47e) changes only mast terrain_adaptation from beard_box to none relative to the successful disposable treatment, preserving original NBT bytes, modpack source pin, city biome registration, dense diagnostic set, seed and tiles. It requires all saved starts intact (no incomplete starts) and compares the fresh real world with the same no-mast baseline using existing readback. Scope artifact upload to current run. [Actual mitigation run 48699818479](https://github.com/mrcalzon02/Dens-Mortis/actions/runs/48699818479), job 149696291434, in progress at checkout, runner/prerequisite verification passed. No mitigation result or production safety claimed. Do not infer improvement until actual saved comparison is available; differing structure origins/availability must be considered.

LCI config fragment successfully prepared from the successful original treatment checkout; owner-reviewed fragment in artifact 16480176802. Input inventory SHA256 50199cf13b935bc12318b1bf74040fe654bd5fbd1cc10a736b4532dee2f703ab; launcher inventory 4affdf8f3ee0eae722f7debbe3bdecfdc167453b1fc8eb7f55170a419c0c9fbe; Java 780196e053dbbcedd94682aa755d6af037a8fe844ae7e687f4ec10c109cbbcd0. No live config activation performed. LCI commit 63a8296e44163c652365387c9ba8c09edeec128f tightened result gate to complete unique saved starts, 480 matching material block IDs per mast, exact row/count agreement, known rotation and no incomplete evidence. Integrated acceptance run 48699425817 failed; job 149694952124 had no available steps/logs, so suite execution and failure cause not established. Direct installed LCI execution still not verified. No existing saves or production pack modified.
