# Native floor contract investigation — Lost Cities 8.4.1

Upstream revision: https://github.com/McJtyMods/LostCities/tree/1031e3dea09673fc8118ddbd7051eb5608eaa025 (gradle.properties identifies 1.21-8.4.1).

- BuildingInfo creates floor contexts -cellars through floors inclusive, whereas Scattered generates 0 through floors-1 and advances by actual slice count. ConditionContext top means floor >= floorsAboveGround; the scattered loop never reaches it. The city generator advances six blocks for every band.
- BuildingRE accepts overrideFloors, allowDoors, allowFillers (defaults false, true, true). OverrideFloors bypasses style/profile floor limits where explicitly specified, but does not eliminate build-height and transport restrictions. Authored fixed height city assets should opt into fixed native bounds.
- MultiBuilding.getBuilding(x,z) indexes buildings[x][z]; BuildingPart accesses z*xSize+x. Existing converter agrees.
- LostCityTerrainFeature.generatePart skips ordinary air and treats structure_void as hard air, clearing the existing block in AIR mode. Our source loader drops both. Preserve raw air/preserve/clear intent before deciding on a palette mapping; do not blindly carve all padding.
- ScatteredBuilding permits highest/lowest/average/ocean and none/clear/repeatslice. Stock cabin uses a direct buildings list, none and heightoffset=-3; stock gas station uses a direct list, rotation, dedicated roadside support part and clearhighwayrailing. Do not copy these settings indiscriminately.
- Current report inventory: 20 fixed city, 2 repeatable city, 9 scattered. These counts come from compilation and conversion reports, not in-game observations.
- The current script is a read-only diagnostic and includes a candidate zero-cellar fixed-height selector constructor. For city N>=2 bands it sets floors=N-1; for scattered floors=N. One-band city requires a distinct blank top. It does not yet modify production JSON, handle basement datums, or resolve the full native registry.

Seven pure logic assertions passed during this investigation. Four repository top-left building cells inspected through the same function:
```json
[
  {
    "id": "abandoned_bungalow",
    "issues": [
      "duplicate_city_top_band",
      "city_band_count_differs_from_source",
      "profile_citystyle_floor_constraints_not_overridden"
    ]
  },
  {
    "id": "wrecked_sedan",
    "issues": []
  },
  {
    "id": "kar_067_series_panel_block",
    "issues": [
      "profile_citystyle_floor_constraints_not_overridden"
    ]
  },
  {
    "id": "buried_bank_vault",
    "issues": [
      "duplicate_city_top_band",
      "city_band_count_differs_from_source",
      "profile_citystyle_floor_constraints_not_overridden"
    ]
  }
]
```
Full-corpus invocation: `node dev/scripts/audit_lostcities_native_floor_contract.js`. No native Minecraft runtime or installed jar was executed in this pass. Next: integrate corrected contract into converter and round-trip validator, regenerate representative assets, validate actual placement; then migrate remaining city assets. The fixedContract helper is not a production migration.
