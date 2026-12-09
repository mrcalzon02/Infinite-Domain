# Offline reservation planning prototype

Run `node dev/scripts/plan_lostcities_reservations.cjs --self-test` or pass a JSON snapshot filename. No world modifications or runtime hooks.

Input: dimension, coverage (inclusive chunk rectangle with minX/minZ/maxX/maxZ), protected claims (id, kind, bounds), candidates (unique id, integer priority, margin in chunks, requireRoad boolean, lots). Each lot has id, integer rank, bounds and writeBounds containing bounds; adapters must supply the complete rotated footprint and actual terrain write envelope, not just a start chunk. Snapshot coverage must represent fully known occupancy, not merely loaded chunks. Unavailable cells must be outside coverage or marked protected with kind unknown.

The prototype allocates whole lots in stable priority/ID order, tries alternatives, rejects collisions and unknown coverage, preserves roads/rails/highways, and optionally requires edge adjacency to a road. A nonzero margin may conflict with a road: use explicit write envelopes and frontage policy rather than allowing paving to overwrite streets. It does not generate roads, resolve vertical clearance, calculate native structure starts, or prove seed determinism across independently planned snapshots. A runtime adapter must produce a canonical complete candidate set and occupancy window, with consistent boundary ownership, before applying reservations. No candidate is automatically enabled by this tool.

Candidate IDs from cached mod-content-index.json (193 JAR signature entries, 193 placed structure IDs): create_structures_overhaul:storage, createcybernetics:ripper_clinic, create_structures_overhaul:greenhouse, dungeons_arise:fishing_hut. All require live biome, template/piece, terrain-envelope and loot/locate compatibility review. Do not infer their size from their names.

Next: scan actual installed JARs and datapack overrides; construct a snapshot from native Lost Cities plans and complete third-party structure starts; compare multiple chunk orders and seeds before enabling the runtime adapter.
