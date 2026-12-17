#!/usr/bin/env python3
"""Read-only review of the pinned radio mast. No world writes or spawn approval."""
import argparse
from collections import Counter
import json
from pathlib import Path

from audit_lostcities_real_asset import AIR, inspect, read_template
from audit_lostcities_template_transforms import ROTATIONS, project, projected_bounds, transform
from audit_lostcities_city_preservation import saved
from compare_real_mast_saved_worlds import ASSET, WORLD, complete, native_transform, qualify, read
from reconcile_lostcities_write_samples import world_loader

# These are review hints, never a claim about ownership or collision shape.
BUILT = frozenset("minecraft:" + name for name in (
    "stone_bricks", "cracked_stone_bricks", "stone_brick_stairs", "smooth_stone_slab",
    "spruce_planks", "dark_oak_planks", "stripped_oak_log", "gray_stained_glass",
    "gray_stained_glass_pane", "quartz_block", "smooth_quartz", "iron_bars", "cobblestone_wall"))
GROUND = frozenset("minecraft:" + name for name in (
    "grass_block", "dirt", "coarse_dirt", "stone", "andesite", "granite", "diorite"))
SOFT = {"minecraft:dead_bush", "minecraft:short_grass"}
# Local coordinates verified against the original NBT. Exterior asphalt is one
# block below the interior floor, so check the step up as well as headroom.
MARKERS = {"door": (3, 2, 9), "doorTop": (3, 3, 9), "inside": (3, 2, 10),
           "outside": (3, 1, 8), "barrel": (4, 2, 12), "spawner": (3, 2, 11)}
APPROACH = [(3, y, z) for z in (7, 8) for y in (1, 2, 3)]
FACING = dict(zip(ROTATIONS, ("north", "east", "south", "west")))


def position(box, local):
    return transform(local, box["origin"], box["rotation"])


def zone(cell):
    if cell["role"] == "material":
        return "material"
    return "roomAir" if cell["pos"][1] <= 5 else "towerAir"


def check_geometry(geo):
    cells = {tuple(c["pos"]): c for c in geo["cells"]}
    if (geo["size"] != [15, 28, 15] or
            Counter(map(zone, geo["cells"])) != {"material": 480, "roomAir": 32, "towerAir": 64}):
        raise ValueError("Unexpected mast geometry")
    for key, name in (("door", "iron_door"), ("doorTop", "iron_door"),
                      ("barrel", "barrel"), ("spawner", "spawner")):
        if cells[MARKERS[key]]["state"]["Name"] != "minecraft:" + name:
            raise ValueError("Unexpected mast landmark")
    if any(p in cells for p in APPROACH) or cells[MARKERS["inside"]]["role"] != "explicitAir":
        raise ValueError("Unexpected door clearance geometry")


def archived(report, geo):
    """Use only what a bounded historical comparison actually retained."""
    check_geometry(geo)
    if (report.get("asset") != ASSET or report.get("placementAuthorized") is not False
            or report.get("comparisonMode", "original") not in ("original", "ignore-air-vs-no-mast")
            or not 1 <= len(report["starts"]) <= 64):
        raise ValueError("Expected a no-mast comparison")
    boxes = report["starts"]
    if len({tuple(b["start"]) for b in boxes}) != len(boxes):
        raise ValueError("Duplicate start")
    rows = []
    for b in boxes:
        for key, length in (("start", 2), ("origin", 3), ("bounds", 6)):
            if len(b[key]) != length or any(type(v) is not int or abs(v) > 30000000 for v in b[key]):
                raise ValueError("Invalid start coordinates")
        project(geo, b["origin"], b["rotation"], b["bounds"])
        rows.append({**b, "landmarks": {k: list(position(b, v)) for k, v in MARKERS.items()},
                     "expectedDoorFacing": FACING[b["rotation"]], "samples": Counter(), "firstExamples": {}})
    seen = set()
    for sample in report["outsideWriteSamples"]:
        p = tuple(sample["pos"])
        if p in seen or sample["role"] not in ("omitted", "halo"):
            raise ValueError("Duplicate or unexpected sample")
        seen.add(p)
        hits = [r for r in rows if all(r["bounds"][i]-2 <= p[i] <= r["bounds"][i+3]+2
                                      for i in range(3))]
        if len(hits) != 1:
            raise ValueError("No unique neighborhood for sample")
        a, b = sample["baseline"], sample["treatment"]
        if a == b:
            raise ValueError("Unchanged sample")
        category = ("stateOnly" if a["Name"] == b["Name"] else
                    "builtToAir" if a["Name"] in BUILT and b["Name"] in AIR else
                    "builtReplacement" if a["Name"] in BUILT else "other")
        hits[0]["samples"][category] += 1
        hits[0]["firstExamples"].setdefault(category, list(p))
    lower = Counter()
    transitions = set()
    for t in report["mostCommonTransitions"]:
        key = (t["role"], t["from"], t["to"])
        if key in transitions or type(t["count"]) is not int or t["count"] < 1:
            raise ValueError("Invalid transition table")
        transitions.add(key)
        if t["from"] in BUILT and t["from"] != t["to"]:
            lower[t["role"]] += t["count"]
    counts = report["counts"]
    total = sum(counts.get(k + ":different", 0) for k in ("omitted", "halo"))
    if len(seen) > total or any(v > counts.get(k + ":different", 0) for k, v in lower.items()):
        raise ValueError("Counts contradict retained evidence")
    rows.sort(key=lambda r: (-r["samples"]["builtToAir"], -r["samples"]["builtReplacement"],
                             -r["samples"]["stateOnly"], r["start"]))
    return {"schema": 1, "asset": ASSET, "baselineRun": report["baselineRun"],
            "treatmentRun": report["treatmentRun"], "placementAuthorized": False,
            "evidence": "archived-samples", "outsideDifferences": total,
            "outsideSamples": len(seen), "unsampledOutsideDifferences": total-len(seen),
            "builtBlockIds": sorted(BUILT), "builtIdChangeLowerBounds": dict(lower),
            "airCellsPerMast": {"room": 32, "tower": 64},
            "limitations": ["The transition table and coordinate samples are capped independently.",
                            "Landmarks are projected inspection coordinates. Saved access is unknown.",
                            "Block names alone cannot establish ownership or identify the writer."],
            "sites": rows}


def screen(box, geo, lookup):
    counts = Counter()
    examples = {}
    def probe(p, role):
        state = lookup(position(box, p))
        if state is None:
            issue = "unknown"
        elif role == "support":
            issue = None if state["Name"] in GROUND else "supportReview"
        elif state["Name"] in AIR:
            issue = None
        elif role == "material" and (state["Name"] in SOFT or (p[1] == 0 and state["Name"] in GROUND)):
            issue = None
        else:
            issue = "built" if state["Name"] in BUILT else "occupied"
        if issue:
            key = role + ":" + issue
            counts[key] += 1
            examples.setdefault(key, {"pos": position(box, p), "state": state})
    for cell in geo["cells"]:
        p = cell["pos"]
        probe(p, zone(cell))
        if p[1] == 0:
            probe((p[0], -1, p[2]), "support")
    for p in APPROACH:
        probe(p, "approach")
    return {"counts": dict(counts), "firstExamples": examples,
            "screen": "incomplete" if any(k.endswith(":unknown") for k in counts)
                      else "review" if counts else "no_flags"}


def rotation_review(box, geo, lookup):
    """Rotate about the centre, keeping all bounds fixed even at negative coordinates."""
    options = []
    for rotation in ROTATIONS:
        low = projected_bounds(geo["size"], (0, 0, 0), rotation)[:3]
        origin = [box["bounds"][i] - low[i] for i in range(3)]
        if projected_bounds(geo["size"], origin, rotation) != tuple(box["bounds"]):
            raise ValueError("Rotation would leave the original lot")
        candidate = {"origin": origin, "rotation": rotation}
        options.append({**candidate, **screen(candidate, geo, lookup)})
    return {"options": options, "unflaggedRotations": [
        r["rotation"] for r in options if r["screen"] == "no_flags"]}


def saved_checks(box, geo, loader):
    counts = Counter()
    examples = {}
    def record(k, pos):
        counts[k] += 1
        examples.setdefault(k, pos)
    for c in geo["cells"]:
        p = position(box, c["pos"])
        state = saved(loader, p)
        expected = c["state"]
        if state is None:
            record(zone(c) + ":unknown", p)
        elif c["role"] == "explicitAir":
            if state["Name"] not in AIR:
                record(zone(c) + ":nonAir", p)
        elif state["Name"] != expected["Name"]:
            record("material:idMismatch", p)
        else:
            props = dict(expected.get("Properties", {}))
            if expected["Name"] == "minecraft:iron_door":
                props["facing"] = FACING[box["rotation"]]
            for k, v in props.items():
                if (state.get("Properties") or {}).get(k) != v:
                    record(expected["Name"] + ":property:" + k, p)
    for p in APPROACH:
        pos = position(box, p)
        state = saved(loader, pos)
        if state is None or state["Name"] not in AIR:
            record("approach:unknown" if state is None else "approach:nonAir", pos)
    for key, expected in (("spawner", "minecraft:mob_spawner"), ("barrel", "minecraft:barrel")):
        pos = position(box, MARKERS[key])
        x, y, z = pos
        chunk, err = loader(x//16, z//16)
        if err or saved(loader, pos) is None:
            record(key + ":unknown", pos)
            continue
        entities = [e for e in chunk.get("block_entities", [])
                    if (e.get("x"), e.get("y"), e.get("z")) == pos]
        if len(entities) != 1 or entities[0].get("id") != expected:
            record(key + ":entityMismatch", pos)
        elif key == "spawner" and entities[0].get("SpawnData", {}).get("entity", {}).get("id") != "minecraft:zombie":
            record("spawner:spawnDataMismatch", pos)
    return {"counts": dict(counts), "firstExamples": examples}


def neighbors(bounds):
    for dx, dz in ((0, -16), (16, 0), (0, 16), (-16, 0)):
        yield [v + (dx, 0, dz)[i % 3] for i, v in enumerate(bounds)]


def nearby_review(sites, geo, lookup):
    """Dry run at the saved elevation. Reserve original sites and proposed alternatives."""
    reserved = [r["bounds"] for r in sites]
    for r in sorted(sites, key=lambda row: tuple(row["start"])):
        if r["rotationReview"]["unflaggedRotations"]:
            continue
        choices = []
        r["nearbyReview"] = choices
        for bounds in neighbors(r["bounds"]):
            row = {"bounds": bounds}
            choices.append(row)
            if any(all(bounds[i] <= b[i+3] and b[i] <= bounds[i+3] for i in (0, 2))
                   for b in reserved):
                row["status"] = "reserved"
                continue
            review = rotation_review({"bounds": bounds}, geo, lookup)
            row["screens"] = {v["rotation"]: v["screen"] for v in review["options"]}
            viable = [v for v in review["options"] if v["screen"] == "no_flags"]
            if not viable:
                row["status"] = "incomplete" if "incomplete" in row["screens"].values() else "review"
                continue
            pick = next((v for v in viable if v["rotation"] == r["rotation"]), viable[0])
            row.update(status="inspection_only", origin=pick["origin"], rotation=pick["rotation"],
                       door=list(position(pick, MARKERS["door"])))
            reserved.append(bounds)
            break


def full(report, geo, baseline, treatment):
    result = archived(report, geo)
    mode = report.get("comparisonMode", "original")
    a, b = [read(run/"manifest.json") for run in (baseline, treatment)]
    qualify(a, b, mode)
    for run, manifest, key in ((baseline, a, "baselineRun"), (treatment, b, "treatmentRun")):
        complete(run)
        receipt = read(run/"result.json")
        if (manifest["runId"] != report[key] or receipt["runId"] != report[key]
                or receipt["plannedChunks"] <= 0 or receipt["seed"] != manifest["seed"]
                or receipt["configurationFingerprint"] != manifest["configurationFingerprint"]):
            raise ValueError("Run identity mismatch")
    if a["runId"] == b["runId"]:
        raise ValueError("Two distinct runs required")
    chunks = {(x//16, z//16) for r in result["sites"]
              for x in (r["bounds"][0], r["bounds"][3]) for z in (r["bounds"][2], r["bounds"][5])}
    chunks.update(tuple(r["start"]) for r in result["sites"])
    nearby = {(x//16, z//16) for r in result["sites"] for b in neighbors(r["bounds"])
              for x in (b[0], b[3]) for z in (b[2], b[5])}
    if len(chunks | nearby) <= 256:
        chunks.update(nearby)
        result["nearbyStatus"] = "evaluated"
    else:
        result["nearbyStatus"] = "skipped_chunk_budget"
    if len(chunks) > 256:
        raise ValueError("Chunk budget exceeded")
    if not all((run/"runtime"/WORLD/"region").is_dir() for run in (baseline, treatment)):
        raise ValueError("Retained region files required")
    old, new = [world_loader(run/"runtime"/WORLD/"region", chunks) for run in (baseline, treatment)]
    for r in result["sites"]:
        if native_transform(new, *r["start"]) != (r["origin"], r["bounds"], r["rotation"]):
            raise ValueError("Saved transform mismatch")
        if native_transform(old, *r["start"]) is not None:
            raise ValueError("Unexpected mast in control")
        r["rotationReview"] = rotation_review(r, geo, lambda p: saved(old, p))
        r["baselineFootprint"] = next(option for option in r["rotationReview"]["options"]
                                      if option["rotation"] == r["rotation"])
        r["savedChecks"] = saved_checks(r, geo, new)
    result["evidence"] = "paired-saved-worlds"
    result["limitations"][1] = "Only explicit template properties and selected block entities are checked. Air occupancy does not prove door operation or player access."
    result["limitations"].append("Conservative support and terrain filters flag sites for inspection. No claim of native clearance.")
    if result["nearbyStatus"] == "evaluated":
        nearby_review(result["sites"], geo, lambda p: saved(old, p))
    result["baselineScreens"] = dict(Counter(r["baselineFootprint"]["screen"] for r in result["sites"]))
    result["flaggedSitesWithUnflaggedAlternative"] = [
        r["start"] for r in result["sites"] if r["baselineFootprint"]["screen"] == "review"
        and r["rotationReview"]["unflaggedRotations"]]
    result["savedFlags"] = dict(sum((Counter(r["savedChecks"]["counts"]) for r in result["sites"]), Counter()))
    return result


def inspection_list(result):
    """Plain coordinates for headed review. Never dispatch teleport or other game commands."""
    def xyz(values):
        return " ".join(map(str, values))
    lines = ["# Radio mast inspection list", "",
             f"Control `{result['baselineRun']}` and treatment `{result['treatmentRun']}`",
             "", "Coordinates refer to the benchmark overworld. Door positions use the lower half.",
             "The sample column counts retained changes near each mast. A zero can reflect the sample cap.",
             "", "| Start chunk | Door XYZ | Facing | Barrel XYZ | Spawner XYZ | Samples | First sample XYZ |",
             "|---|---|---|---|---|---:|---|"]
    for r in result["sites"]:
        loc = r["landmarks"]
        first = next((r["firstExamples"][k] for k in
                      ("builtToAir", "builtReplacement", "stateOnly", "other") if k in r["firstExamples"]), None)
        lines.append(f'| {xyz(r["start"])} | {xyz(loc["door"])} | {r["expectedDoorFacing"]} | '
                     f'{xyz(loc["barrel"])} | {xyz(loc["spawner"])} | {sum(r["samples"].values())} | '
                     f'{xyz(first) if first else "—"} |')
    if result["evidence"] == "paired-saved-worlds":
        lines.extend(["", "## Saved-world inspection", "",
                      "| Start chunk | Baseline screen | Rotations without flags | Saved findings |",
                      "|---|---|---|---|"])
        for r in result["sites"]:
            options = ", ".join(r["rotationReview"]["unflaggedRotations"]) or "—"
            flags = ", ".join(f"{k} ({v})" for k,v in sorted(r["savedChecks"]["counts"].items())) or "—"
            lines.append(f'| {xyz(r["start"])} | {r["baselineFootprint"]["screen"]} | {options} | {flags} |')
        lines.extend(["", "## Neighboring lots at the same elevation", "",
                      "These are inspection candidates only. No placements were moved.",
                      "Search status — " + result["nearbyStatus"], ""])
        for r in result["sites"]:
            if "nearbyReview" in r:
                candidate = next((v for v in r["nearbyReview"] if "door" in v), None)
                detail = (f'{candidate["rotation"]}, door XYZ {xyz(candidate["door"])}'
                          if candidate else ", ".join(v["status"] for v in r["nearbyReview"]))
                lines.append(f'- Start {xyz(r["start"])} — {detail}')
    lines.extend(["", *result["limitations"]])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("comparison", "template", "out", "baseline", "treatment"):
        parser.add_argument("--"+key, type=Path, required=key not in ("baseline", "treatment"))
    parser.add_argument("--review", type=Path, help="Optional Markdown inspection list")
    args = parser.parse_args()
    if bool(args.baseline) != bool(args.treatment):
        parser.error("Supply both retained runs or neither")
    geo = inspect(read_template(args.template))
    report = read(args.comparison)
    result = full(report, geo, args.baseline, args.treatment) if args.baseline else archived(report, geo)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    if args.review:
        with args.review.open("x", encoding="utf-8") as f:
            f.write(inspection_list(result))
    print(json.dumps({k: v for k, v in result.items() if k != "sites"}))


if __name__ == "__main__":
    main()
