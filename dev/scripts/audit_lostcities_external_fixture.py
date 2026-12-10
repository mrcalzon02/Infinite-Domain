#!/usr/bin/env python3
"""Verify marker fixture placements against independently saved full Anvil chunks."""
import argparse
from collections import Counter
import json
from pathlib import Path
from audit_lostcities_external_shadow import RECORD
from create_lostcities_external_fixture import ASSET,MARKERS,SIZE
from reconcile_lostcities_write_samples import world_loader
from audit_saved_spawner_integrity import block_at

def footprints(lines):
    starts={};issues=[]
    for line in lines:
        if 'ID_EXTERNAL_STRUCTURE_SHADOW ' not in line:continue
        m=RECORD.search(line)
        if not m:continue
        dim,asset,sx,sz,tx,tz,n,*tail=m.groups()
        if dim!='minecraft:overworld' or asset!=ASSET:continue
        key=(int(sx),int(sz));bounds=tuple(map(int,tail[:6]))
        if int(n)!=1 or tuple(bounds[i+3]-bounds[i]+1 for i in range(3))!=SIZE:
            issues.append('unexpected_fixture_geometry');continue
        row=starts.setdefault(key,{'bounds':bounds,'decisions':set(),'targets':set()})
        if row['bounds']!=bounds:issues.append('inconsistent_fixture_bounds');continue
        row['decisions'].add(tail[6]);row['targets'].add((int(tx),int(tz)))
    return starts,issues
def requested(starts):
    return {(x,z) for row in starts.values() for x in range(row['bounds'][0]//16,row['bounds'][3]//16+1)
            for z in range(row['bounds'][2]//16,row['bounds'][5]//16+1)}
def audit(starts,issues,loader):
    counts=Counter();rows=[]
    for key,row in sorted(starts.items()):
        bounds=row['bounds'];local=Counter()
        for x in range(bounds[0],bounds[3]+1):
            for z in range(bounds[2],bounds[5]+1):
                chunk,error=loader(x//16,z//16)
                for y in range(bounds[1],bounds[4]+1):
                    if error or not chunk or (chunk.get('xPos'),chunk.get('zPos'))!=(x//16,z//16) or chunk.get('Status')!='minecraft:full':
                        local['unavailable']+=1;continue
                    try: block=block_at(chunk,x,y,z)
                    except (KeyError,IndexError,TypeError,ValueError):block=None
                    local['marker' if block in MARKERS else 'unavailable' if block is None else 'different']+=1
        decisions=sorted(row['decisions'])
        if 'ALLOW' in decisions:issues.append('unexpected_admission')
        status=('incomplete' if local['unavailable'] else 'intact' if local['marker']==75
                else 'absent' if not local['marker'] else 'partial')
        counts.update(local);counts[status+'Starts']+=1
        counts['conflictStarts']+=int('CONFLICT' in decisions)
        rows.append({'start':list(key),'bounds':bounds,'decisions':decisions,
                     'placementTargets':sorted(row['targets']),'counts':dict(local),'status':status})
    counts['starts']=len(starts)
    # Require actual persisted markers, not just registry loading or shadow logging.
    return {'schema':1,'counts':dict(counts),'issues':issues,
            'fixtureEvidencePassed':len(starts)>=2 and counts['marker']>0 and not issues,
            'placementAuthorized':False,'rows':rows,
            'limitations':['Different saved blocks are not proof of Lost Cities attribution.',
                           'Incomplete chunks remain unavailable, not empty.',
                           'Fixture is a single rigid piece without terrain adaptation.']}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('trace','region','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f:starts,issues=footprints(f)
    r=audit(starts,issues,world_loader(a.region,requested(starts)))
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['fixtureEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
