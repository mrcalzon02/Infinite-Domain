# Native Lost Cities placement compatibility rebuild

Baseline: main b61482c36fed802fa8aa0a66113744db6a2d3625 (2026-12-07).
Target: Minecraft 1.21.1 / NeoForge / recorded lostcities-1.21-8.4.1.jar.

## Scope

Repair the representation, reconstruction, registration and native placement eligibility of Infinite Domain assets intended for Lost Cities. Lost Cities remains the placement authority. No custom spawning engine, save/reload work, lifecycle management, unrelated terrain redesign, third-party jar modification, or blanket admission of quarantined assets. Preserve architectural source NBTs and existing placement-owner distinctions, including independently owned regional, narrative and deep-sea assets.

## Evidence and initial suspects

- `dev/scripts/convert_nbt_to_lostcities.py`: load_structure discards air, cave_air, void_air and structure_void; empty cells become space. This conflates potential intentional carving and untouched terrain. The exact installed runtime semantics must be verified.
- Fixed-height output sets min/max floors equal to authored band count and emits an overflow selector pointing to the last authored part. Lost Cities requests an extra top part. This may repeat a roof or other top geometry; verify exact floor indexing rather than guessing.
- Converter assumes source Y=0 is the first above-ground band for non-repeatable buildings, regardless of authored ground datum. It always emits a multibuilding and uses a chunk-aligned padded footprint. Road-facing metadata is reported but not shown to be applied by this conversion path.
- All converted scattered assets receive rotatable=true, terrainheight=highest and terrainfix=repeatslice. Compiler gives them uniform maxheightdiff=12 and weight=10, optionally nearhighway. These are suspects, not established root causes.
- `dev/scripts/validate_lostcities_conversion.py` uses the same normalized source loader and validates JSON reconstruction, not native floor selection, carving or placement. The existing report claims 184 conversions pass.
- `dev/docs/production-pool-compilation.json` records 20 central and 2 regional multibuildings plus 9 scattered assets, with five other regional approvals owned outside Lost Cities. Keep approvals and ownership intact.
- `dev/docs/WASTELAND_SETTLEMENT_REPLACEMENT_STATUS.md` records a prior 200-chunk benchmark and a four-chunk bungalow with 699/712 sampled ground-floor matches, but broader placement coverage remains open.

## Ordered diagnostic and repair program

| Phase | Action | Evidence and exit criteria |
|---|---|---|
| 0. Pin contract | Verify actual installed Lost Cities jar/version/hash and matching upstream codecs, selectors and stock examples for Part, Palette, Building, Multibuilding, Scattered, CityStyle and WorldStyle. Record exact accepted keys, defaults, axes, floors/cellars/top, air semantics, terrain modes and footprint rules. | Version-pinned reference manifest; actual runtime accepts unmodified stock fixtures. No inferred 1.20-only fields treated as authoritative. |
| 1. Reference controls | Prepare temporary native-format fixtures: asymmetric 1x1 city building, asymmetric rectangular 2x3 multibuilding, fixed-height building with a distinct roof, cellar example, repeatable tower, scattered landmark and road-facing scattered asset. | Stock-equivalent control loads via the same pack path; each forced/native selected instance has unique X/Z/Y markers and known expected blocks. |
| 2. Audit existing data | Resolve profile -> worldstyle -> citystyle inheritance/selectors -> building/multibuilding/scattered -> part/palette references. Verify registry IDs, native structure owners, biome exclusions, approval filters, actual eligible footprint sizes and planner settings. Inventory unreachable and multiply owned assets separately. | Machine-readable per-asset reachability and defect ledger; no orphan production refs, duplicate owners or unsupported fields. |
| 3. Geometry compiler | Establish per-asset ground datum, entrance edge, intended footprint, explicit air-carve versus preserve versus solid states, cellar/ground/upper/top bands, roof padding and part/palette encodings. Verify grid axis order with asymmetric markers and cross-chunk seams. Select single-chunk vs multi paths only where intended and supported. | Independent decoder compares raw source block/state intent to expected native assembly at all coordinates, not to the converter's filtered loader; no overlapping/missing selectors or unintentional repeated roofs. |
| 4. Placement classes | Reconstruct city lots, fixed landmarks, repeatable buildings, scattered roadside objects, embedded terrain sites according to native rules. Set elevation reference, supported rotation, terrain-height and terrainfix per class; road-facing assets require measured orientation and connector elevations. Classify incompatible footprints instead of silently cropping or forcing them into a wrong pool. | Each representative type succeeds in native placement. All cells of a multibuilding share the intended origin and floor counts. No unsupported rotation or terrain assumptions. |
| 5. Registry and selectors | Repair authoritative converter and production-pool compiler, including native city vs scattered paths, qualified references, biome/style routing and approved assets. Validate inherited pools and explain no-pick reasons. Do not globally raise frequency to hide reachability or geometry failures. | Runtime registry decodes all intended production assets; per-asset eligible style/biome/footprint documented. No reactivation of quarantined assets. |
| 6. Controlled native generation | Use fresh diagnostic chunks, the existing worldgen benchmark and the installed game, first with damage disabled in a diagnostic profile, then with real production settings. Observe actual native selections, anchor chunks, footprint cells, floor parts, ground Y, transformations and applicable roads. Compare with expected voxel markers and source geometry. | Each representative case has block-level verification plus headed screenshots; native selection distinguishes rejected candidates from wrongly assembled assets. |
| 7. Corpus rollout | Repair representative assets first, then rebuild affected source families through existing generators and converter, and regenerate selectors once per batch. Run static, runtime and headed checks. Preserve clean masters and approvals. | Per-asset disposition, verified native output, repeatable multi-seed placement measurements; no unfinished item claimed as repaired. |

## First actual repair batch

Start with abandoned_bungalow (known multi-chunk baseline), ruined_gas_station or wrecked_sedan (road-facing scattered case), buried_bank_vault (ground datum/cellar), and kar_067_series_panel_block (repeatable storeys). Confirm exact source dimensions, classes and existing approval before changing each. Add a synthetic asymmetric 2x3 fixture so X/Z transposition cannot hide in square footprints.

Run stock controls before altering conversion. Fix the air/void normalization and fixed-height top-band contract only after exact runtime semantics are demonstrated. Change authoritative source generator or converter, not thousands of generated files by hand. Expand only after the first native placements pass.

## Proposed diagnostic record

asset_id, owner, source_hash, runtime_version, conversion_target, source_size, ground_datum, footprint, grid_axis_order, floor_role_map, palette_resolution, intentional_air_count, preserve_count, style_path, biome_eligibility, native_selected_id, anchor_chunk, base_y, rotation, expected_cell_count, actual_cell_count, sampled_block_mismatches, rejection_reason, screenshot_path, disposition.

Use existing scripts: convert_nbt_to_lostcities.py, validate_lostcities_conversion.py, compile_production_structure_pools.py, audit_lostcities_biome_attachment.py, audit_structure_biome_reachability.py, validate_structure_placement_contracts.py, validate_structure_seating.py and the existing benchmark. Extend them rather than creating parallel production systems.

## References / limitations

Upstream documentation (orientation only until exact 8.4.1 jar/source is pinned): https://mcjty.eu/docs/mods/lost-cities/asset_structure and https://mcjty.eu/docs/mods/lost-cities/asset-datapack . Installed jar and native generation have not been executed during this planning pass. Suspects are not yet experimentally confirmed. This plan is not a release gate change or permission to modify unrelated systems.
