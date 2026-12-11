#!/usr/bin/env python3
"""Read actual full-pack saved worlds; no new generation or world mutation."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

from audit_lostcities_real_asset import inspect, read_template, AIR
from audit_lostcities_template_transforms import project
from audit_lostcities_city_preservation import saved
from reconcile_lostcities_write_samples import world_loader

ASSET="infinite_domain:wasteland/radio_mast"
DEFINITION="kubejs/data/infinite_domain/worldgen/structure/wasteland/radio_mast.json"
PROBE="kubejs/server_scripts/worldgen_benchmark.js"
EXPECTED_DIFF={DEFINITION,PROBE}
WORLD="Infinite Domain - Worldgen Benchmark"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def qualify(baseline,treatment):
    for key in ("seed","worldName","gitHead","launcher","mods","serverModPolicy","suite","variant"):
        if baseline[key]!=treatment[key]:
            raise ValueError("Run input mismatch: "+key)
    if baseline["worldName"]!=WORLD or baseline["plan"]["tiles"]!=treatment["plan"]["tiles"]:
        raise ValueError("Different world or tile plan")
    def files(m):
        return {x["path"]:x["sha256"] for x in m["configurationFiles"]}
    a,b=files(baseline),files(treatment)
    diff={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
    if diff!=EXPECTED_DIFF:
        raise ValueError("Unexpected configuration differences: "+str(sorted(diff)))
    return sorted(diff)


def compare(baseline_run,treatment_run,template,placement):
    a,b=read(baseline_run/"manifest.json"),read(treatment_run/"manifest.json")
    changed=qualify(a,b)
    for run in (baseline_run,treatment_run):
        result=read(run/"result.json")
        if result["status"]!="complete" or result["completedChunks"]!=result["plannedChunks"]:
            raise ValueError("Incomplete real game execution")
        if not result["acceptance"]["loadedMods"]["lostcities"]:
            raise ValueError("Lost Cities not loaded")
    if placement.get("actualPlacementPassed") is not True or placement.get("asset")!=ASSET:
        raise ValueError("Original asset acceptance absent")
    rows=placement["rows"]
    if not rows or len(rows)>64 or any(row["status"]!="intact" for row in rows):
        raise ValueError("Unqualified real asset starts")
    ar=baseline_run/"runtime"/WORLD/"region"
    br=treatment_run/"runtime"/WORLD/"region"
    if not ar.is_dir() or not br.is_dir():raise ValueError("Retained saved world missing")
    geo=inspect(read_template(template))
    starts={tuple(row["start"]):row for row in rows}
    # First obtain only the known persisted start chunks and their native bounds.
    get=world_loader(br,set(starts))
    boxes=[]
    points={}
    for (cx,cz),row in starts.items():
        chunk,error=get(cx,cz)
        if error or not chunk or chunk.get("Status")!="minecraft:full":
            raise ValueError("Persisted start unavailable")
        s=chunk["structures"]["starts"][ASSET]
        p,=s["Children"]
        if p["pool_element"]["location"]!=ASSET or p["rotation"]!=row["rotation"]:
            raise ValueError("Persisted structure receipt mismatch")
        origin=[p[k] for k in ("PosX","PosY","PosZ")]
        x0,y0,z0,x1,y1,z1=p["BB"]
        cells=project(geo,origin,p["rotation"],p["BB"])
        roles={tuple(c["pos"]):c["role"] for c in cells}
        # Include all omitted cells within bounds and a two-block external halo.
        for pos in product(range(x0-2,x1+3),range(y0-2,y1+3),range(z0-2,z1+3)):
            x,y,z=pos
            role=roles.get(pos,"omitted" if x0<=x<=x1 and y0<=y<=y1 and z0<=z<=z1 else "halo")
            if pos in points and points[pos]!=role:
                raise ValueError("Overlapping real mast inspection neighborhoods")
            points[pos]=role
        boxes.append({"start":[cx,cz],"origin":origin,"bounds":p["BB"],"rotation":p["rotation"]})
    if len(points)>300000:raise ValueError("Position budget exceeded")
    chunks={(x//16,z//16) for x,y,z in points}
    if len(chunks)>256:raise ValueError("Chunk budget exceeded")
    baseline=world_loader(ar,chunks)
    treatment=world_loader(br,chunks)
    counts=Counter()
    losses=Counter()
    changes=Counter()
    examples=[]
    for pos,role in sorted(points.items()):
        old,new=saved(baseline,pos),saved(treatment,pos)
        if old is None or new is None:outcome="unavailable"
        elif old==new:outcome="same"
        else:
            outcome="different"
            if old["Name"] not in AIR and new["Name"] in AIR:
                losses[role]+=1
            changes[(role,old["Name"],new["Name"])]+=1
            if role in ("omitted","halo") and len(examples)<100:
                examples.append({"pos":pos,"role":role,"baseline":old,"treatment":new})
        counts[f"{role}:{outcome}"]+=1
    return {"schema":1,"asset":ASSET,"baselineRun":a["runId"],"treatmentRun":b["runId"],
            "expectedConfigurationDifferences":changed,"starts":boxes,"counts":dict(counts),
            "candidatePositions":len(points),"baselineNonAirToAir":dict(losses),
            "mostCommonTransitions":[{"role":k[0],"from":k[1],"to":k[2],"count":v}
                                     for k,v in changes.most_common(100)],
            "outsideWriteSamples":examples,"architecturalPreservationVerified":False,
            "placementAuthorized":False,
            "limitations":["Same seed and matching manifest metadata; no actual native ownership map.",
                           "Two different live executions can differ for reasons other than the mast.",
                           "Missing saved sections are unavailable, not air.",
                           "The baseline registered the mast with the vanilla biome tag but had no saved starts."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("baseline","treatment","template","placement","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    result=compare(a.baseline,a.treatment,a.template,read(a.placement))
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in
                      ("starts","mostCommonTransitions","outsideWriteSamples")},indent=2))


if __name__=="__main__":main()
