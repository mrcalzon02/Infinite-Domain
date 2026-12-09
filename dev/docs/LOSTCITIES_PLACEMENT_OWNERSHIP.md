# Lost Cities placement ownership and collision control

## Current evidence
All 29 central Lost Cities production entries also appear in conventional Wasteland structure sets. Registration is not equivalent to generation: the generator normally assigns approved structures the empty disabled biome tag. The roadside church is an explicit exception because FTB Quests needs a conventional structure start for its map reward. Preserve that start and list the church in the native Lost Cities avoidance configuration. Do not remove its quest structure without replacing the map contract.

## Architecture
- City-native assets: Lost Cities owns the entire footprint, including all rotated chunks, roads, cellar clearance and terrain support.
- Native Minecraft and third-party jigsaw assets: inventory their registered structure IDs and full generated bounding boxes, including all pieces and terrain adaptation. Prefer reserved lots outside city footprints with road frontage; retain native starts, loot, processors and locate semantics.
- Native avoidance is a fallback, not an adjacency allocator. The pinned upstream reference 1031e3dea09673fc8118ddbd7051eb5608eaa025 resolves structure references within a one-chunk radius at FEATURES and explicitly allows multibuildings when no conflicting reference is visible, even if other references are unknown. Verify the installed JAR matches this source before choosing a hook.
- Do not call chunk generation recursively or infer safety from an empty current chunk. Integrate at planning/structure-start reservation before placement, derive decisions from seed and dimension, reserve complete footprints and margins atomically, and keep roads/rail/highways protected.
- Never perform destructive post-generation cleanup to make space. If information is unavailable, defer or reject a candidate at a bounded planning phase; do not independently veto individual pieces.

## Acceptance
Inventory actual mod JAR structure sets and biome filters, identify live surface candidates, select representative jigsaw assets, verify whole rotated footprints and terrain write envelopes, then compare fixed seeds across chunk-order and parallel-generation variants. Record actual starts, city occupancy, planned adjacency, overlaps, incomplete structures and road damage. Native runner screenshots plus machine-readable collision counts required. Existing worlds are not repaired by new-world config defaults.

## Diagnostic
`node dev/scripts/audit_lostcities_placement_ownership.cjs` (read-only).
`--strict` optionally reports missing avoidance as a nonzero exit; it is not a release gate.
