#!/usr/bin/env python3
"""Qualify immediate origin-chunk block-state differences, not placement clearance."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

PATTERN=re.compile(r'ID_NATIVE_SECTION_DELTA origin=(-?\d+),(-?\d+) minBuildY=(-?\d+) cells=(\d+) changed=(\d+) covered=(\d+) unobserved=(\d+) observedNoNetChange=(\d+) outside=(\d+) localBounds=(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+)\s*$')

def audit(lines):
    counts=Counter()
    rows=[]
    seen=set()
    issues=[]
    for line in lines:
        if 'ID_NATIVE_SECTION_DELTA ' not in line: continue
        m=PATTERN.search(line)
        if not m:
            issues.append('malformed_record');continue
        x,z,min_y,cells,changed,covered,unobserved,no_net,outside,*bounds=map(int,m.groups())
        a,b,c,d,e,f=bounds
        valid=(0<cells<=64*4096 and cells%4096==0 and min_y%16==0
            and changed==covered+unobserved and changed+no_net<=cells
            and ((changed==0 and bounds==[-1]*6) or
                 (changed>0 and 0<=a<=d<16 and 0<=b<=e<cells//256 and 0<=c<=f<16
                  and changed<=(d-a+1)*(e-b+1)*(f-c+1))))
        if not valid:
            issues.append('inconsistent_record');continue
        if (x,z) in seen:
            issues.append('duplicate_origin');continue
        seen.add((x,z))
        counts.update(scopes=1,cells=cells,changed=changed,covered=covered,
                      unobserved=unobserved,observedNoNetChange=no_net,outside=outside,
                      changedScopes=int(changed>0),unobservedScopes=int(unobserved>0))
        rows.append({'origin':[x,z],'minBuildY':min_y,'cells':cells,'changed':changed,
                     'covered':covered,'unobserved':unobserved,'observedNoNetChange':no_net,
                     'outsideObservations':outside,'localBounds':bounds,
                     'absoluteBounds':None if not changed else [x*16+a,min_y+b,z*16+c,x*16+d,min_y+e,z*16+f]})
    return {'schema':1,'counts':dict(counts),'issues':issues,
            'originDeltaEvidencePassed':not issues and counts['changedScopes']>=4 and counts['covered']>0,
            'allObservedOriginDeltasCovered':bool(counts['changed']) and not issues and counts['unobserved']==0,
            'placementAuthorized':False,'rows':rows,
            'limitations':['Origin sections only; independent reads immediately around native generate.',
                           'Coverage means coordinate observed, not exclusive attribution or final-state equality.',
                           'Unobserved changes remain explicit; later writes and external origins are outside certification.']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trace',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f: result=audit(f)
    with a.out.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
    return 0 if result['originDeltaEvidencePassed'] else 2
if __name__=='__main__':
    raise SystemExit(main())
