# External structure inventory

Run from the authenticated instance checkout:

```sh
node dev/scripts/inventory_lostcities_external_structures.cjs --mods /path/to/instance/mods > external-structure-inventory.json
node dev/scripts/inventory_lostcities_external_structures.cjs --self-test
```

Use `--python` to select a Python 3 executable. The scan is read-only. It preserves JAR sources and loose KubeJS overrides, set weights and placement settings, nested biome tags, structure type, terrain adaptation, start pool and jigsaw bounds hints. Ambiguous definitions and unresolved tags remain explicit. A candidate intersecting the declared Lost Cities biome tag is a *potential* overlap, not a demonstrated collision. Jigsaw max_distance_from_center is not a verified footprint; all candidates still require generated piece bounds and terrain write envelopes.

Known repository overrides include dungeons_arise:major_structures (32 entries, spacing 50, separation 45, ocean-monument exclusion) and the_wasteland_reworked:sulfuric_ruins (spacing 40, separation 12). Neither exclusion nor spacing reserves Lost Cities lots. The cached inventory of 193 JARs is not evidence that the current authenticated install has been scanned.

No automatic protection configuration or spawn changes are made. Vanilla builtin resources, enabled third-party datapacks, nested JARs, and code-registered structures need further runtime inventory. Tag replacement order is intentionally conservative. Do not use this report as a runtime registry or approve unknown candidates.
