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
POOL="kubejs/data/infinite_domain/worldgen/template_pool/wasteland/radio_mast.json"
PROCESSOR="kubejs/data/infinite_domain/worldgen/processor_list/wasteland/radio_mast_ignore_air_diagnostic.json"
EXPECTED_DIFF={DEFINITION,PROBE}
COMPARISONS={"original":EXPECTED_DIFF,
             "ignore-air-vs-no-mast":EXPECTED_DIFF|{POOL,PROCESSOR},
             "ignore-air-vs-no-adaptation":{POOL,PROCESSOR}}
WORLD="Infinite Domain - Worldgen Benchmark"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def qualify(baseline,treatment,mode="original"):
    for key in ("seed","worldName","gitHead","launcher","mods","serverModPolicy","suite","variant"):
        if baseline[key]!=treatment[key]:
            raise ValueError("Run input mismatch: "+key)
    if baseline["worldName"]!=WORLD or baseline["plan"]["tiles"]!=treatment["plan"]["tiles"]:
        raise ValueError("Different world or tile plan")
    def files(m):
        return {x["path"]:x["sha256"] for x in m["configurationFiles"]}
    a,b=files(baseline),files(treatment)
    diff={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
    if diff!=COMPARISONS[mode]:
        raise ValueError("Unexpected configuration differences: "+str(sorted(diff)))
    return sorted(diff)


def three_way_outcome(old, prior, new):
    """Classify exact block states; missing evidence is never equivalent to air."""
    if old is None or prior is None or new is None:
        return "unavailable"
    if old == prior == new:
        return "unchanged"
    if prior == new:
        return "persistent_difference"
    if old == new:
        return "restored_baseline"
    if old == prior:
        return "new_difference"
    return "different_from_both"


def complete(run):
    result=read(run/"result.json")
    if result["status"]!="complete" or result["completedChunks"]!=result["plannedChunks"]:
        raise ValueError("Incomplete real game execution")
    if not result["acceptance"]["loadedMods"]["lostcities"]:
        raise ValueError("Lost Cities not loaded")


def native_transform(loader, cx, cz):
    chunk,error=loader(cx,cz)
    if error or not chunk or chunk.get("Status")!="minecraft:full":
        return None
    if (chunk.get("xPos"),chunk.get("zPos"))!=(cx,cz):
        raise ValueError("Persisted chunk coordinate mismatch")
    s=chunk.get("structures",{}).get("starts",{}).get(ASSET)
    if not s or s.get("id")!=ASSET:
        return None
    p,=s["Children"]
    if p["pool_element"]["location"]!=ASSET:
        raise ValueError("Unexpected saved piece asset")
    return ([p[k] for k in ("PosX","PosY","PosZ")],p["BB"],p["rotation"])


def compare(baseline_run,treatment_run,template,placement,mode="original",reference_run=None):
    a,b=read(baseline_run/"manifest.json"),read(treatment_run/"manifest.json")
    changed=qualify(a,b,mode)
    for run in (baseline_run,treatment_run):
        complete(run)
    reference_manifest=None
    if reference_run is not None:
        if mode!="ignore-air-vs-no-mast":
            raise ValueError("Three-way comparison requires a no-mast baseline")
        reference_manifest=read(reference_run/"manifest.json")
        qualify(a,reference_manifest,"original")
        qualify(reference_manifest,b,"ignore-air-vs-no-adaptation")
        complete(reference_run)
        if len({a["runId"],b["runId"],reference_manifest["runId"]})!=3:
            raise ValueError("Three distinct real runs required")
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
    if len(starts)!=len(rows):raise ValueError("Duplicate saved start records")
    # First obtain only the known persisted start chunks and their native bounds.
    get=world_loader(br,set(starts))
    boxes=[]
    points={}
    paired_points=set()
    paired_starts=[]
    unpaired_starts=[]
    if reference_run is not None:
        rr=reference_run/"runtime"/WORLD/"region"
        if not rr.is_dir():raise ValueError("Retained reference world missing")
        reference_starts=world_loader(rr,set(starts))
    for (cx,cz),row in starts.items():
        transform=native_transform(get,cx,cz)
        if transform is None or transform[2]!=row["rotation"]:
            raise ValueError("Persisted structure receipt mismatch")
        origin,bounds,rotation=transform
        x0,y0,z0,x1,y1,z1=bounds
        cells=project(geo,origin,rotation,bounds)
        paired=False
        if reference_run is not None:
            prior_transform=native_transform(reference_starts,cx,cz)
            paired=prior_transform==transform
            if paired:
                paired_starts.append([cx,cz])
            else:
                unpaired_starts.append({"start":[cx,cz],"reason":"reference_start_missing" if prior_transform is None else "transform_mismatch"})
        roles={tuple(c["pos"]):c["role"] for c in cells}
        # Include all omitted cells within bounds and a two-block external halo.
        for pos in product(range(x0-2,x1+3),range(y0-2,y1+3),range(z0-2,z1+3)):
            x,y,z=pos
            role=roles.get(pos,"omitted" if x0<=x<=x1 and y0<=y<=y1 and z0<=z<=z1 else "halo")
            if pos in points:
                raise ValueError("Overlapping real mast inspection neighborhoods")
            points[pos]=role
            if paired:paired_points.add(pos)
        boxes.append({"start":[cx,cz],"origin":origin,"bounds":bounds,"rotation":rotation})
    if len(points)>300000:raise ValueError("Position budget exceeded")
    chunks={(x//16,z//16) for x,y,z in points}
    if len(chunks)>256:raise ValueError("Chunk budget exceeded")
    baseline=world_loader(ar,chunks)
    treatment=world_loader(br,chunks)
    counts=Counter()
    losses=Counter()
    changes=Counter()
    restored=Counter()
    examples=[]
    triple=Counter()
    air_openings=Counter()
    triple_examples=[]
    if reference_run is not None:
        if not paired_points:raise ValueError("No matching native reference transforms")
        reference=world_loader(rr,{(x//16,z//16) for x,y,z in paired_points})
    for pos,role in sorted(points.items()):
        old,new=saved(baseline,pos),saved(treatment,pos)
        if old is None or new is None:outcome="unavailable"
        elif old==new:outcome="same"
        else:
            outcome="different"
            if old["Name"] not in AIR and new["Name"] in AIR:
                losses[role]+=1
            if old["Name"] in AIR and new["Name"] not in AIR:
                restored[role]+=1
            changes[(role,old["Name"],new["Name"])]+=1
            if role in ("omitted","halo") and len(examples)<100:
                examples.append({"pos":pos,"role":role,"baseline":old,"treatment":new})
        counts[f"{role}:{outcome}"]+=1
        if pos in paired_points:
            prior=saved(reference,pos)
            classification=three_way_outcome(old,prior,new)
            triple[f"{role}:{classification}"]+=1
            if role=="explicitAir":
                for label,state in (("noMast",old),("noAdaptation",prior),("ignoreAir",new)):
                    status="unavailable" if state is None else "air" if state["Name"] in AIR else "nonAir"
                    air_openings[f"{label}:{status}"]+=1
                if classification!="unavailable" and new["Name"] not in AIR:
                    if old==new and prior["Name"] in AIR:
                        air_openings["restoredBaselineSolidFromPriorAir"]+=1
                    if prior["Name"] in AIR:
                        air_openings["newlyNonAirComparedWithPrior"]+=1
            if classification in ("restored_baseline","new_difference","different_from_both") and role!="material" and len(triple_examples)<100:
                triple_examples.append({"pos":pos,"role":role,"classification":classification,
                                        "noMast":old,"noAdaptation":prior,"ignoreAir":new})
    result={"schema":1,"asset":ASSET,"baselineRun":a["runId"],"treatmentRun":b["runId"],
            "expectedConfigurationDifferences":changed,"starts":boxes,"counts":dict(counts),
            "candidatePositions":len(points),"baselineNonAirToAir":dict(losses),
            "baselineAirToNonAir":dict(restored),"comparisonMode":mode,
            "mostCommonTransitions":[{"role":k[0],"from":k[1],"to":k[2],"count":v}
                                     for k,v in changes.most_common(100)],
            "outsideWriteSamples":examples,"architecturalPreservationVerified":False,
            "placementAuthorized":False,
            "limitations":["Same seed and matching manifest metadata; no actual native ownership map.",
                           "Two different live executions can differ for reasons other than the mast.",
                           "Missing saved sections are unavailable, not air.",
                           "Direct no-adaptation baseline contains generated masts; other baselines registered the mast with an ineligible biome tag and observed no starts."]}
    if reference_run is not None:
        result["threeWayMatchedTransforms"]={
            "referenceRun":reference_manifest["runId"],"matchedStarts":paired_starts,
            "unpairedTreatmentStarts":unpaired_starts,"candidatePositions":len(paired_points),
            "counts":dict(triple),"explicitAirOccupancy":dict(air_openings),
            "samples":triple_examples,
            "limitation":"Identical native transforms and saved states do not establish player access or Lost Cities ownership. Non-air in template air cells is a potential obstruction, not proof of an inaccessible route."}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("baseline","treatment","template","placement","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--mode",choices=sorted(COMPARISONS),default="original")
    p.add_argument("--reference",type=Path,help="Optional real no-adaptation run for exact matched-transform three-way evidence")
    a=p.parse_args()
    result=compare(a.baseline,a.treatment,a.template,read(a.placement),a.mode,a.reference)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in
                      ("starts","mostCommonTransitions","outsideWriteSamples")},indent=2))


if __name__=="__main__":main()

