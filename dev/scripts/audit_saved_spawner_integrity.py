"""Read-only Minecraft 1.21.1 Anvil saved-chunk spawner integrity audit.

Require actual persisted spawners for acceptance. An empty or unreadable world
cannot pass. Audit all supplied region files; never modify a world.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import io
import json
import pathlib
import struct
import zlib


class NBT:
    def __init__(self, data):
        self.f = io.BytesIO(data)

    def read(self, n):
        if n < 0:
            raise ValueError("negative NBT length")
        b = self.f.read(n)
        if len(b) != n:
            raise EOFError("truncated NBT")
        return b

    def number(self, fmt):
        return struct.unpack(">" + fmt, self.read(struct.calcsize(">" + fmt)))[0]

    def string(self):
        return self.read(self.number("H")).decode("utf-8", "replace")

    def payload(self, tag):
        if tag in (1, 2, 3, 4, 5, 6):
            return self.number({1:"b", 2:"h", 3:"i", 4:"q", 5:"f", 6:"d"}[tag])
        if tag == 7:
            return self.read(self.number("i"))
        if tag == 8:
            return self.string()
        if tag == 9:
            kind, n = self.number("B"), self.number("i")
            if n < 0:
                raise ValueError("negative list length")
            return [self.payload(kind) for _ in range(n)]
        if tag == 10:
            out = {}
            while (kind := self.number("B")) != 0:
                name = self.string()
                out[name] = self.payload(kind)
            return out
        if tag in (11, 12):
            n = self.number("i")
            if n < 0:
                raise ValueError("negative array length")
            return [self.number("i" if tag == 11 else "q") for _ in range(n)]
        raise ValueError(f"unknown tag {tag}")

    def root(self):
        if self.number("B") != 10:
            raise ValueError("NBT root is not a compound")
        self.string()
        return self.payload(10)


def block_at(chunk, x, y, z):
    for section in chunk.get("sections", []):
        if section.get("Y") != y // 16:
            continue
        states = section.get("block_states", {})
        palette = states.get("palette", [])
        if len(palette) == 1:
            return palette[0]["Name"]
        if palette and states.get("data"):
            bits = max(4, (len(palette)-1).bit_length())
            per = 64 // bits
            index = (y & 15)*256 + (z & 15)*16 + (x & 15)
            value = (states["data"][index // per] >> ((index % per)*bits)) & ((1 << bits)-1)
            if value < len(palette):
                return palette[value]["Name"]
        return None
    return None


def region_chunks(path):
    rx, rz = map(int, path.stem.split(".")[1:3])
    with path.open("rb") as f:
        size = path.stat().st_size
        table = f.read(4096)
        if len(table) != 4096 or size < 8192:
            raise ValueError("truncated region header")
        for i in range(1024):
            loc = int.from_bytes(table[i*4:i*4+4], "big")
            offset, sectors = loc >> 8, loc & 255
            if not loc:
                continue
            try:
                if offset < 2 or not sectors or (offset+sectors)*4096 > size:
                    raise ValueError("invalid sector allocation")
                f.seek(offset*4096)
                length = int.from_bytes(f.read(4), "big")
                if length < 1 or length > sectors*4096-4:
                    raise ValueError("invalid chunk length")
                kind = f.read(1)[0]
                payload = f.read(length-1)
                if len(payload) != length-1:
                    raise ValueError("truncated chunk payload")
                if kind & 128:
                    ext = path.with_name(f"c.{rx*32+i%32}.{rz*32+i//32}.mcc")
                    payload = ext.read_bytes()
                    kind &= 127
                raw = {1:gzip.decompress, 2:zlib.decompress, 3:lambda x:x}[kind](payload)
                yield i, NBT(raw).root(), None
            except Exception as ex:
                yield i, None, str(ex)


def audit(paths):
    counts = collections.Counter()
    invalid = []
    sample = []
    for path in sorted(set(paths)):
        counts["regions"] += 1
        try:
            for slot, chunk, error in region_chunks(path):
                if error:
                    counts["unreadable_chunks"] += 1
                    if len(invalid)<20: invalid.append({"region":str(path),"slot":slot,"error":error})
                    continue
                counts["saved_chunks"] += 1
                if chunk.get("Status") == "minecraft:full":
                    counts["full_chunks"] += 1
                for entity in chunk.get("block_entities", []):
                    if entity.get("id") != "minecraft:mob_spawner":
                        continue
                    counts["spawner_entities"] += 1
                    x,y,z = (entity[k] for k in ("x","y","z"))
                    state = block_at(chunk,x,y,z)
                    spawn = entity.get("SpawnData", {}).get("entity", {}).get("id")
                    record = {"region":str(path),"pos":[x,y,z],"block":state,"entity":spawn}
                    if state == "minecraft:spawner":
                        counts["valid_spawners"] += 1
                        if spawn:
                            counts["spawners_with_spawn_data"] += 1
                        else:
                            counts["missing_spawn_data"] += 1
                        if len(sample)<15: sample.append(record)
                    else:
                        counts["invalid_spawners"] += 1
                        if len(invalid)<20: invalid.append(record)
        except Exception as ex:
            counts["unreadable_regions"] += 1
            if len(invalid)<20: invalid.append({"region":str(path),"error":str(ex)})
    bad = any(counts[k] for k in ("unreadable_chunks","unreadable_regions","invalid_spawners","missing_spawn_data"))
    status = "failed" if bad else "passed" if counts["valid_spawners"] else "inconclusive"
    return {"status":status,"counts":dict(counts),"invalid":invalid,"sample":sample}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=pathlib.Path, help="World directory (recursively finds region/r.*.*.mca)")
    parser.add_argument("--out",type=pathlib.Path)
    args = parser.parse_args()
    report = audit(p for p in args.world.rglob("r.*.*.mca") if p.parent.name == "region")
    result = json.dumps(report,indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(result+"\n",encoding="utf-8")
    print(result)
    return 0 if report["status"]=="passed" else 1


if __name__=="__main__":
    raise SystemExit(main())
