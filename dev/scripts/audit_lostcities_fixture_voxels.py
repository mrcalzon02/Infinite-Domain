#!/usr/bin/env python3
"""Compare custom fixture occupied voxels with measured native net-state changes."""
import argparse
import base64
import binascii
from collections import Counter
import json
from pathlib import Path
import re
import zlib

MASK=re.compile(r'ID_NATIVE_VOXEL_MASK origin=(-?\d+),(-?\d+) minBuildY=(-?\d+) cells=(\d+) changed=(\d+) removedMarkers=(\d+) createdMarkers=(\d+) encoding=zlib-bitset-le data=([A-Za-z0-9+/=]+)\s*$')

def decode(data,cells):
    limit=(cells+7)//8
    if len(data)>4*(limit+128):raise ValueError('encoded mask too large')
    dec=zlib.decompressobj()
    raw=dec.decompress(base64.b64decode(data,validate=True),limit+1)
    if len(raw)>limit or dec.unconsumed_tail or not dec.eof or dec.unused_data:
        raise ValueError('invalid compressed mask')
    return int.from_bytes(raw,'little')

def parse(lines):
    masks={};issues=[]
    for line in lines:
        if 'ID_NATIVE_VOXEL_MASK ' not in line:continue
        m=MASK.search(line)
        if not m:issues.append('malformed_mask');continue
        x,z,y,cells,changed,removed,created=map(int,m.groups()[:7])
        key=(x,z)
        if key in masks:issues.append('duplicate_origin');continue
        if not 0<cells<=262144 or cells%4096 or y%16 or removed+created>changed:
            issues.append('invalid_mask_metadata');continue
        try:bits=decode(m.group(8),cells)
        except (ValueError,binascii.Error,zlib.error):issues.append('invalid_mask_data');continue
        if bits.bit_length()>cells or bits.bit_count()!=changed:
            issues.append('mask_population_mismatch');continue
        masks[key]={'minY':y,'cells':cells,'changed':changed,'removed':removed,'created':created,'bits':bits}
    return masks,issues

def compare(lines,fixture):
    masks,issues=parse(lines)
    # Section summary is independently parsed; each mask must agree with its companion.
    delta={}
    pattern=re.compile(r'ID_NATIVE_SECTION_DELTA origin=(-?\d+),(-?\d+) minBuildY=(-?\d+) cells=(\d+) changed=(\d+) ')
    for line in lines:
        m=pattern.search(line)
        if not m:continue
        x,z,y,c,n=map(int,m.groups())
        if (x,z) in delta:issues.append('duplicate_delta')
        delta[x,z]=(y,c,n)
    if set(delta)!=set(masks):issues.append('mask_delta_membership_mismatch')
    for key,m in masks.items():
        if delta.get(key)!=(m['minY'],m['cells'],m['changed']):issues.append('mask_delta_value_mismatch')
    counts=Counter();rows=[]
    counts['measuredOrigins']=len(masks)
    counts['changedVoxels']=sum(m['changed'] for m in masks.values())
    counts['removedMarkers']=sum(m['removed'] for m in masks.values())
    counts['createdMarkers']=sum(m['created'] for m in masks.values())
    for row in fixture['rows']:
        x0,y0,z0,x1,y1,z1=row['bounds']
        local=Counter()
        if (x1-x0+1,y1-y0+1,z1-z0+1)!=(5,3,5):
            issues.append('invalid_fixture_dimensions');continue
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                m=masks.get((x//16,z//16))
                for y in range(y0,y1+1):
                    if m is None or not m['minY']<=y<m['minY']+m['cells']//256:
                        local['unmeasured']+=1;continue
                    index=(y-m['minY'])*256+(z%16)*16+x%16
                    local['intersected' if (m['bits']>>index)&1 else 'measuredNoNetChange']+=1
        counts.update(local)
        counts['fullyMeasuredStarts']+=int(not local['unmeasured'])
        counts['intersectedStarts']+=int(local['intersected']>0)
        counts['broadConflictNoMeasuredIntersection']+=int('CONFLICT' in row['decisions'] and not local['unmeasured'] and not local['intersected'])
        rows.append({'start':row['start'],'savedStatus':row['status'],'broadDecisions':row['decisions'],'counts':dict(local)})
    return {'schema':1,'counts':dict(counts),'issues':issues,
            'voxelEvidencePassed':bool(masks) and counts['fullyMeasuredStarts']>0 and not issues,
            'placementAuthorized':False,'rows':rows,
            'limitations':['Measured immediate origin net changes only, not all attempted or future writes.',
                           'An intersection does not establish temporal ordering or damage.',
                           'Marker removal counts refer to independently read states during native generation.',
                           'Unmeasured origins cannot authorize clearance.']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('trace','fixture','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    fixture=json.loads(a.fixture.read_text())
    if not fixture.get('fixtureEvidencePassed'):raise ValueError('unqualified fixture')
    with a.trace.open(encoding='utf-8') as f:r=compare(f.readlines(),fixture)
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['voxelEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
