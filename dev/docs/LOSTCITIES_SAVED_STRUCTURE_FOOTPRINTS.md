# Saved structure footprint extraction

Run against a **closed world or a consistent backup**, one dimension at a time:

```sh
node dev/scripts/extract_saved_structure_footprints.cjs /path/to/world/region minecraft:overworld > native-footprints.json
node dev/scripts/extract_saved_structure_footprints.cjs --self-test
```

The reader reuses the pack's existing Anvil/NBT reader. It enumerates saved native structure starts, verifies start coordinates and all child piece BB arrays, computes an inclusive block-space union and chunk coverage, and resolves packed signed chunk references to start identities. Negative coordinates use mathematical floor division. INVALID starts are skipped. Missing starts and unreadable, duplicate or non-full chunks remain explicit findings.

The report is observational and always sets planningSafe=false. Bounding boxes describe serialized pieces, not actual terrain adaptation writes, processor effects, jigsaw expansion before start creation, or Lost Cities occupancy. Saved chunks do not establish prospective empty land. Do not feed the bounds directly into the reservation planner as a known-safe write envelope. A native adapter must obtain generated piece and terrain envelope data before placement and use the observed report for verification.

No world data is modified. The command exits nonzero for empty or incomplete evidence. It only supports the existing Anvil reader's supported compression schemes. Run on the authenticated instance's benchmark save and compare the resulting native footprint report with a Lost Cities occupancy export for the same dimension and seed.
