# Lost Cities occupancy evidence

The opt-in worldgen benchmark now emits occupancySchema 1 on lostcities_layout events: seed, dimension, run ID, multibuilding offsets and dimensions, rail type and level, highway level, floor/cellar counts, building ID and road type. These are observed API values, not a pre-generation reservation feed. Existing benchmark behavior is otherwise unchanged.

Run the saved footprint extractor on the **same closed benchmark save and dimension**. Compare:

```sh
node dev/scripts/compare_lostcities_occupancy.cjs benchmark.log native-footprints.json > overlap-report.json
node dev/scripts/compare_lostcities_occupancy.cjs --self-test
```

The comparator checks chunk-level intersections with building, city-space/street, rail and highway occupancy, including individual native pieces rather than just start coordinates. It flags incomplete multibuildings, conflicting samples, mixed layout runs and unseen cells. It does not infer that non-city cells are free: scattered structures, terrain write envelopes, vertical separation and actual damaged blocks are not measured. A native structure overlapping a rail chunk may be vertically separated; report it as a potential overlap, never a demonstrated collision. The native report does not yet carry independent seed/run provenance, so the operator must verify the same save. No report authorizes placement.

Next: run benchmark with updated script, verify API access in Rhino, obtain corresponding saved starts, inspect overlaps and capture actual terrain changes. Use a pre-placement adapter for enforcement rather than the post-generation benchmark.
