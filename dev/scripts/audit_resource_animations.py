"""Read-only Last Days animation preflight; directory or release ZIP input."""
import argparse
import json
from pathlib import Path
import struct
import zipfile

REPAIRED = frozenset("assets/" + p + ".png.mcmeta" for p in (
    "spore/textures/item/scythe", "spore/textures/item/great_sword",
    "spore/textures/item/rapier", "spore/textures/item/halberd",
    "spore/textures/item/mace",
    *("enviromine/textures/block/" + name for name in
      ("block_gas", "block_gas_fire", "davy_lamp_gas", "davy_lamp_lit")),
    "biggerreactors/textures/block/cyanite_reprocessor_active",
    "ae2/textures/block/mysterious_cube_end_emissive",
    "ae2lt/textures/block/overload_crystal_block",
    *("ae2lt/textures/item/lightning_cell_component_" + suffix
      for suffix in ("i", "ii", "iii", "iv", "v")),
))


def inspect_metadata(raw, header):
    """Return frame capacity and invalid explicit indices without decoding pixels."""
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError("invalid PNG header")
    width, height = struct.unpack(">II", header[16:24])
    if not width or not height:
        raise ValueError("zero-sized image")
    animation = json.loads(raw).get("animation")
    if animation is None:
        return None
    if not isinstance(animation, dict):
        raise ValueError("animation must be an object")
    w, h = animation.get("width"), animation.get("height")
    if w is None and h is None:
        w = h = min(width, height)
    else:
        w = width if w is None else w
        h = height if h is None else h
    if type(w) is not int or type(h) is not int or w <= 0 or h <= 0 or width % w or height % h:
        raise ValueError("invalid frame dimensions")
    capacity = (width // w) * (height // h)
    frames = animation.get("frames", [])
    if not isinstance(frames, list):
        raise ValueError("frames must be an array")
    invalid = []
    for pos, frame in enumerate(frames):
        index = frame.get("index") if isinstance(frame, dict) else frame
        if type(index) is not int or not 0 <= index < capacity:
            invalid.append({"position": pos, "index": index})
    return {"image": [width, height], "frame": [w, h], "capacity": capacity,
            "invalid": invalid}


def audit(names, read, header, full=False):
    names = set(names)
    candidates = {p for p in names if p.startswith("assets/") and p.endswith(".png.mcmeta")
                  and "/optifine/" not in p} if full else REPAIRED
    candidates |= REPAIRED
    failures, diagnostics = [], []
    checked = 0
    for name in sorted(candidates):
        try:
            if name not in names:
                raise ValueError("metadata missing")
            # Non-animation metadata need not have an associated sprite.
            raw = read(name)
            if "animation" not in json.loads(raw):
                if name in REPAIRED:
                    raise ValueError("repaired animation missing")
                continue
            result = inspect_metadata(raw, header(name[:-7]))
            checked += 1
            if result["invalid"]:
                issue = {"resource": name, **result}
            else:
                continue
        except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
            issue = {"resource": name, "error": str(exc)}
        (failures if name in REPAIRED else diagnostics).append(issue)
    return {"checked": checked, "repaired_targets": len(REPAIRED),
            "target_failures": failures, "other_diagnostics": diagnostics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--full", action="store_true", help="also report non-target diagnostics")
    parser.add_argument("--json", type=Path, help="write complete report")
    args = parser.parse_args()
    if args.pack.is_dir():
        names = [p.relative_to(args.pack).as_posix() for p in args.pack.rglob("*.png.mcmeta")] if args.full else REPAIRED
        names = [p for p in names if (args.pack / p).is_file()]
        def header(name):
            with (args.pack / name).open("rb") as f:
                return f.read(24)
        result = audit(names, lambda n: (args.pack / n).read_bytes(), header, args.full)
    else:
        with zipfile.ZipFile(args.pack) as z:
            def header(name):
                with z.open(name) as f:
                    return f.read(24)
            result = audit(z.namelist(), z.read, header, args.full)
    output = json.dumps(result, indent=2)
    if args.json:
        args.json.write_text(output + "\n", encoding="utf-8")
    print(output)
    return int(bool(result["target_failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
