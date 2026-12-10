#!/usr/bin/env python3
"""Validate completed native multibuilding rectangles; never certify free space."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
GRID=re.compile(r'ID_NATIVE_PLANNER_GRID dim=(\S+) origin=(-?\d+),(-?\d+) side=(\d+) occupied=(\d+) owners=(\d+) verified=(true|false) issues=(\d+)\s*$')
LOT=re.compile(r'ID_NATIVE_PLANNER_LOT dim=(\S+) origin=(-?\d+),(-?\d+) asset=(\S+) local=(-?\d+),(-?\d+) size=(\d+),(\d+)\s*$')
def audit(lines):
    grids={};lots=defaultdict(list);issues=[]
    for line in lines:
        if 'Planner evidence failed' in line:issues.append('native_extraction_failed')
        if 'ID_NATIVE_PLANNER_GRID ' in line:
            m=GRID.search(line)
            if not m:issues.append('malformed_grid');continue
            dim,x,z,side,occupied,owners,verified,n=m.groups()
            key=(dim,int(x),int(z))
            if key in grids:issues.append('duplicate_grid');continue
            grids[key]=(int(side),int(occupied),int(owners),verified=='true',int(n))
        elif 'ID_NATIVE_PLANNER_LOT ' in line:
            m=LOT.search(line)
            if not m:issues.append('malformed_lot');continue
            dim,x,z,asset,lx,lz,w,d=m.groups()
            lots[dim,int(x),int(z)].append((asset,int(lx),int(lz),int(w),int(d)))
    rows=[];total=0;occupied_total=0
    if set(lots)-set(grids):issues.append('orphan_lot')
    for key,(side,occupied,owners,verified,n) in sorted(grids.items()):
        dim,x,z=key;cells=set();rectangles=[]
        if not verified or n or not 1<=side<=128 or not 0<=occupied<=side*side:
            issues.append('unverified_grid');continue
        for asset,lx,lz,w,d in lots[key]:
            if not(0<=lx<side and 0<=lz<side and 1<=w<=side-lx and 1<=d<=side-lz):
                issues.append('out_of_grid_lot');continue
            area={(a,b) for a in range(lx,lx+w) for b in range(lz,lz+d)}
            if area&cells:issues.append('overlapping_lots')
            cells.update(area)
            rectangles.append({'asset':asset,'chunkBounds':[x+lx,z+lz,x+lx+w-1,z+lz+d-1]})
        if len(cells)!=occupied or len(rectangles)!=owners:issues.append('grid_count_mismatch')
        total+=len(rectangles);occupied_total+=len(cells)
        rows.append({'dimension':dim,'origin':[x,z],'side':side,'lots':rectangles})
    return {'schema':1,'grids':len(grids),'owners':total,'occupiedChunks':occupied_total,
            'issues':issues,'gridEvidencePassed':bool(grids) and not issues,
            'nonemptyGridEvidence':total>0 and not issues,'placementAuthorized':False,
            'rows':rows,'limitations':['Native multibuilding horizontal reservations only.',
            'Empty cells may contain single buildings, roads, rails, terrain or other writes.',
            'Vertical bounds, world session lifecycle and complete owner catalog are not certified.']}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trace',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f:r=audit(f)
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['gridEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
