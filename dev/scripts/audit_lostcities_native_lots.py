#!/usr/bin/env python3
"""Inventory materialized native lot/transport decisions. No clearance certification."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

LOT=re.compile(r'ID_NATIVE_LOT dim=(\S+) chunk=(-?\d+),(-?\d+) city=(true|false) building=(true|false) asset=(\S+) multi=(\S+) offset=(-?\d+),(-?\d+) size=(\d+),(\d+) ground=(-?\d+) floors=(-?\d+) cellars=(-?\d+) road=(\S+) street=(true|false) highway=(-?\d+),(-?\d+) bridgeCandidate=(true|false) corridorCandidate=(true|false) railDungeonCandidate=(true|false)\s*$')
RAIL=re.compile(r'ID_NATIVE_RAIL dim=(\S+) chunk=(-?\d+),(-?\d+) type=(\S+) level=(-?\d+)\s*$')
def audit(lines, planner):
    lots={};rails={};issues=[];counts=Counter();rows=[]
    gridcells={}
    for grid in planner.get('rows',[]):
        for lot in grid['lots']:
            x,z,xx,zz=lot['chunkBounds']
            for a in range(x,xx+1):
                for b in range(z,zz+1):
                    gridcells[grid['dimension'],a,b]=lot
    for line in lines:
        if 'Native lot evidence failed' in line:issues.append('native_extraction_failed')
        if 'ID_NATIVE_LOT ' in line:
            m=LOT.search(line)
            if not m:issues.append('malformed_lot');continue
            dim,x,z,city,building,asset,multi,mx,mz,mw,md,ground,floors,cellars,road,street,hx,hz,bridge,corridor,dungeon=m.groups()
            key=(dim,int(x),int(z))
            record=(city,building,asset,multi,*map(int,(mx,mz,mw,md,ground,floors,cellars)),road,street,int(hx),int(hz),bridge,corridor,dungeon)
            if key in lots and lots[key]!=record:issues.append('conflicting_lot');continue
            lots[key]=record
        elif 'ID_NATIVE_RAIL ' in line:
            m=RAIL.search(line)
            if not m:issues.append('malformed_rail');continue
            dim,x,z,kind,level=m.groups();key=(dim,int(x),int(z));record=(kind,int(level))
            if key in rails and rails[key]!=record:issues.append('conflicting_rail');continue
            rails[key]=record
    for key,v in sorted(lots.items()):
        dim,x,z=key
        city,building,asset,multi,mx,mz,mw,md,ground,floors,cellars,road,street,hx,hz,bridge,corridor,dungeon=v
        if (building=='true')!=(asset!='none'):issues.append('building_asset_mismatch')
        if multi!='none' and not (0<=mx<mw and 0<=mz<md):issues.append('invalid_multi_offset')
        if multi=='none' and (mx,mz,mw,md)!=(0,0,0,0):issues.append('invalid_absent_multi')
        rail=rails.get(key)
        flags=[]
        if building=='true':flags.append('building')
        if multi!='none':flags.append('multi')
        if road!='NONE' or street=='true':flags.append('street')
        if max(hx,hz)>=0:flags.append('highway')
        if rail and rail[0]!='NONE':flags.append('rail')
        for name,val in [('bridgeCandidate',bridge),('corridorCandidate',corridor),('railDungeonCandidate',dungeon)]:
            if val=='true':flags.append(name)
        counts.update(flags)
        if building=='true' and multi=='none':counts['singleBuildings']+=1
        if not flags:counts['unclassified']+=1
        if rail is None:counts['railUnknown']+=1
        match='not_observed'
        if multi!='none':
            native=gridcells.get(key)
            if native:
                bounds=native['chunkBounds']
                # Native grid asset names may omit namespace. Compare full IDs when available.
                asset_match=native['asset']==multi or (':' not in native['asset'] and multi=='lostcities:'+native['asset'])
                match='matched' if asset_match and bounds==[x-mx,z-mz,x-mx+mw-1,z-mz+md-1] else 'discrepancy'
                counts['grid_'+match]+=1
        rows.append({'dimension':dim,'chunk':[x,z],'buildingAsset':asset,'multiAsset':multi,
                     'multiGridComparison':match,'plannedGround':ground,'floors':floors,'cellars':cellars,
                     'road':road,'highway':[hx,hz],'rail':rail,'flags':flags,
                     'verticalEnvelopeCertified':False,'clearanceCertified':False})
    counts['lots']=len(lots);counts['railRecords']=len(rails)
    if set(rails)-set(lots):issues.append('orphan_rail')
    return {'schema':1,'counts':dict(counts),'issues':issues,
            'lotEvidencePassed':bool(lots) and counts['building']>0 and bool(rails) and not issues,
            'placementAuthorized':False,'rows':rows,
            'limitations':['Materialized lot decisions, not complete write envelopes.',
                           'Bridge/corridor/dungeon flags indicate candidates, not guaranteed generation.',
                           'No clearance from absent records or unclassified lots; grid discrepancies remain visible.']}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('trace','planner','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f:r=audit(f,json.loads(a.planner.read_text()))
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['lotEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
