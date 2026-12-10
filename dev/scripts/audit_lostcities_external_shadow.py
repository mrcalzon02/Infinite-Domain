#!/usr/bin/env python3
"""Compare actual native external footprints with same-run retrospective reservations."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from build_lostcities_geometry_catalog import probe
RECORD=re.compile(r'ID_EXTERNAL_STRUCTURE_SHADOW dim=(\S+) asset=(\S+) start=(-?\d+),(-?\d+) target=(-?\d+),(-?\d+) pieces=(\d+) bounds=(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+) decision=(CONFLICT|UNKNOWN|ALLOW) reason=(\S+) conflicts=(\d+) envelopeVerified=(true|false)\s*$')

def audit(lines,catalog):
    counts=Counter();issues=[];rows=[];starts=set();assets=set()
    if catalog.get('catalogQualified') is not True or catalog.get('complete') is not False:
        raise ValueError('expected qualified partial catalog')
    for line in lines:
        if 'External shadow evidence failed' in line:issues.append('native_shadow_failure')
        if 'External shadow evidence incomplete' in line:counts['incompleteObservations']+=1
        if 'ID_EXTERNAL_STRUCTURE_SHADOW ' not in line:continue
        m=RECORD.search(line)
        if not m:issues.append('malformed_observation');continue
        dim,asset,sx,sz,tx,tz,n,*tail=m.groups()
        sx,sz,tx,tz,n=map(int,(sx,sz,tx,tz,n))
        bounds=list(map(int,tail[:6]));live,reason,conflicts,verified=tail[6:];conflicts=int(conflicts)
        if not 1<=n<=4096 or any(bounds[i]>bounds[i+3] for i in range(3)):
            issues.append('invalid_footprint');continue
        if live=='ALLOW' or verified!='false' or (live=='CONFLICT')!=(conflicts>0):
            issues.append('invalid_shadow_decision')
        if dim!=catalog['dimension']:
            counts['otherDimensionObservations']+=1;continue
        retrospective=probe(catalog,bounds)['decision']
        counts['observations']+=1;counts['live_'+live]+=1;counts['retrospective_'+retrospective]+=1
        counts['live_'+live+'_retrospective_'+retrospective]+=1
        starts.add((dim,asset,sx,sz));assets.add(asset)
        rows.append({'dimension':dim,'asset':asset,'start':[sx,sz],'target':[tx,tz],'pieces':n,
                     'footprint':bounds,'liveFootprintDecision':live,'liveReason':reason,
                     'liveConflictCount':conflicts,'retrospectiveDecision':retrospective,
                     'writeEnvelopeVerified':False})
    counts['uniqueStarts']=len(starts);counts['distinctAssets']=len(assets)
    return {'schema':1,'counts':dict(counts),'assets':sorted(assets),'issues':issues,
            'externalShadowPassed':bool(rows) and not issues,'placementAuthorized':False,'rows':rows,
            'limitations':['Repeated placement calls may represent the same start; count separately.',
                           'Piece union excludes unverified terrain adaptation and callback writes.',
                           'Retrospective overlap is not a pre-placement live conflict or proof of damage.',
                           'Vanilla stock structures in the smoke environment are not full modpack coverage.']}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('trace','catalog','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f:r=audit(f,json.loads(a.catalog.read_text()))
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['externalShadowPassed'] else 2
if __name__=='__main__':raise SystemExit(main())
