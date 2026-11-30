"""Verify the two Lost Cities frontages in retained, freshly generated worlds."""

from __future__ import annotations

import argparse
import gzip
import json
import zlib
from collections import Counter
from functools import lru_cache
from pathlib import Path
from struct import unpack_from

from build_structure_qa_world import Reader
from convert_nbt_to_lostcities import load_structure, tag_value


PACK = Path("kubejs/data/infinite_domain")
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}
NO_SUPPORT = AIR | {"minecraft:water", "minecraft:lava"}
SETTLEMENTS = {
    "spawn_ring_northeast": "spawn_ring_positive",
    "spawn_ring_southwest": "spawn_ring_negative",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class World:
    def __init__(self, path: Path):
        self.path = path

    @lru_cache(maxsize=8)
    def region(self, x: int, z: int) -> bytes:
        return (self.path / "region" / f"r.{x}.{z}.mca").read_bytes()

    @lru_cache(maxsize=64)
    def sections(self, x: int, z: int) -> dict:
        region = self.region(x // 32, z // 32)
        location = unpack_from(">I", region, 4 * ((z % 32) * 32 + x % 32))[0]
        if not location:
            raise ValueError(f"Chunk ({x}, {z}) was not saved")
        offset = (location >> 8) * 4096
        length, compression = unpack_from(">IB", region, offset)
        payload = region[offset + 5:offset + 4 + length]
        if compression == 1:
            payload = gzip.decompress(payload)
        elif compression == 2:
            payload = zlib.decompress(payload)
        elif compression != 3:
            raise ValueError(f"Unsupported chunk compression {compression} at ({x}, {z})")
        chunk = tag_value(Reader(payload).root()[1])
        if chunk["Status"] != "minecraft:full":
            raise ValueError(f"Chunk ({x}, {z}) did not reach full generation")
        return {section["Y"]: section.get("block_states", {}) for section in chunk["sections"]}

    def block(self, x: int, y: int, z: int) -> dict:
        section = self.sections(x // 16, z // 16).get(y // 16, {})
        palette = section.get("palette", [])
        if not palette:
            return {"Name": "minecraft:air"}
        if len(palette) == 1:
            return palette[0]
        index = ((y % 16) * 16 + z % 16) * 16 + x % 16
        bits = max(4, (len(palette) - 1).bit_length())
        entries = 64 // bits
        word = section["data"][index // entries]
        return palette[(word >> ((index % entries) * bits)) & ((1 << bits) - 1)]

    def name(self, x: int, y: int, z: int) -> str:
        return self.block(x, y, z)["Name"]


def verify_settlement(world: World, pack: Path, asset_name: str, probes: list[dict]) -> dict:
    city = read_json(pack / f"lostcities/predefinedcities/{asset_name}.json")
    if len(city["buildings"]) != 1:
        return {"failures": [f"{asset_name} must reserve one multibuilding"]}
    lot, = city["buildings"]
    identifier = lot["building"]
    name = identifier.split("/")[-1]
    multi = read_json(pack / f"lostcities/multibuildings/converted/{name}.json")
    x0, z0 = (city[key] + lot[key] for key in ("chunkx", "chunkz"))
    rows = {(int(row["x"]), int(row["z"])): row for row in probes}
    failures = []
    grades = set()
    for dx, column in enumerate(multi["buildings"]):
        for dz, building in enumerate(column):
            row = rows[x0 + dx, z0 + dz]
            occupancy = row["multi"]
            if (not row["city"] or row["building"] != building or row["road"] != "NONE"
                    or not occupancy or occupancy["id"] != identifier
                    or (occupancy["offsetX"], occupancy["offsetZ"]) != (dx, dz)):
                failures.append(f"Lost Cities lot cell ({x0 + dx}, {z0 + dz}) does not match {building}")
            grades.add(int(row["ground"]))

    streets = sorted((city["chunkx"] + entry["chunkx"], city["chunkz"] + entry["chunkz"])
                     for entry in city["streets"])
    if streets != [(x, z0 - 1) for x in range(x0 - 1, x0 + multi["dimx"] + 1)]:
        failures.append("Predefined street does not span the north frontage")
    grades.update(int(rows[coord]["ground"]) for coord in streets)
    if len(grades) != 1:
        return {"lot": identifier, "originChunk": [x0, z0], "grades": sorted(grades),
                "failures": failures + ["The lot and street do not share a grade"]}
    grade = grades.pop()
    _, source = load_structure(pack / f"structure/wasteland/{name}.nbt")
    entrance_z = min(z for (x, y, z), (state, _) in source.items()
                     if y == 2 and "_door[" in state and "facing=north" in state)
    door_x = sorted(x for (x, y, z), (state, _) in source.items()
                    if (y, z) == (2, entrance_z) and "_door[" in state and "facing=north" in state)
    for local_x in door_x:
        x = x0 * 16 + local_x
        doorstep = z0 * 16 + entrance_z
        for half, y in (("lower", grade + 2), ("upper", grade + 3)):
            actual = world.block(x, y, doorstep)
            expected = source[local_x, y - grade, entrance_z][0].split("[", 1)[0]
            properties = actual.get("Properties", {})
            if (actual["Name"] != expected or properties.get("half") != half
                    or properties.get("facing") != "north"):
                failures.append(f"Expected the {half} authored door at ({x}, {y}, {doorstep})")
        if world.name(x, grade + 1, doorstep + 1) in NO_SUPPORT or any(
            world.name(x, grade + dy, doorstep + 1) not in AIR for dy in (2, 3)
        ):
            failures.append(f"The door has no clear, supported landing inside at x={x}")
        ramp_z = (z0 - 1) * 16 + 12
        for z in range(ramp_z - 1, doorstep):
            y = grade if z == ramp_z - 1 else grade + 1
            expected = "minecraft:stone_brick_stairs" if z == ramp_z else "minecraft:andesite"
            actual = world.block(x, y, z)
            if actual["Name"] != expected or (z == ramp_z and actual.get("Properties", {}).get("facing") != "south"):
                failures.append(f"Missing or misaligned approach at ({x}, {y}, {z})")
            if any(world.name(x, y + dy, z) not in AIR for dy in (1, 2)):
                failures.append(f"Obstructed approach at ({x}, {y}, {z})")

    road_blocks = 0
    for cx, cz in streets:
        for x in range(cx * 16, cx * 16 + 16):
            for local_z in range(5, 11):
                z = cz * 16 + local_z
                if world.name(x, grade, z) != "minecraft:cobbled_deepslate":
                    failures.append(f"Pavement gap at ({x}, {grade}, {z})")
                else:
                    road_blocks += 1

    foundation = {(x0 * 16 + x, z0 * 16 + z) for (x, y, z), (state, _) in source.items()
                  if y == 0 and state.split("[", 1)[0] not in NO_SUPPORT}
    gaps = Counter()
    for x, z in sorted(foundation):
        for depth in (0, 1, 2):
            if world.name(x, grade - depth, z) in NO_SUPPORT:
                gaps[depth] += 1
    if gaps:
        failures.append(f"Foundation and immediate support gaps by depth below grade: {dict(gaps)}")
    return {
        "lot": identifier,
        "originChunk": [x0, z0],
        "lotChunks": multi["dimx"] * multi["dimz"],
        "grade": grade,
        "pavedBlocks": road_blocks,
        "connectedRoadEdges": len(streets) - 1 if road_blocks == len(streets) * 16 * 6 else None,
        "doorBlocks": [[x0 * 16 + x, grade + 2, z0 * 16 + entrance_z] for x in door_x],
        "foundationColumnsChecked": len(foundation),
        "failures": failures,
    }


def verify_run(run: Path) -> dict:
    manifest = read_json(run / "manifest.json")
    result = read_json(run / "result.json")
    path = run / "runtime" / manifest["worldName"]
    level = tag_value(Reader(gzip.decompress((path / "level.dat").read_bytes())).root()[1])
    seed = level["Data"]["WorldGenSettings"]["seed"]
    if (seed != int(manifest["seed"]) or result["status"] != "complete"
            or result["completedChunks"] != result["plannedChunks"] or result["acceptance"]["probeErrors"]):
        raise ValueError(f"{run.name}: seed, generation completion, or acceptance probes failed")
    layouts = {tile["tile"]: tile["chunks"] for tile in result["acceptance"]["lostCities"]["layoutProbes"]}
    world = World(path)
    pack = run / "runtime" / PACK
    return {
        "run": manifest["runId"],
        "seed": str(seed),
        "settlements": {asset: verify_settlement(world, pack, asset, layouts[tile])
                        for asset, tile in SETTLEMENTS.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    reports = [verify_run(run) for run in args.runs]
    print(json.dumps(reports, indent=2))
    if len({report["seed"] for report in reports}) != len(reports):
        raise SystemExit("Use distinct seeds when verifying multiple runs.")
    raise SystemExit(any(settlement["failures"] for report in reports
                         for settlement in report["settlements"].values()))
