#!/usr/bin/env python3
"""Build a retrospective, conflict-only native geometry catalog from one diagnostic run.

Never treat a missing claim as free space. Nominal building heights are hypotheses,
not conservative write bounds. Full-height reservations are intentionally broad.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

DIM='minecraft:overworld'
def inside(box,p):
    return all(box[i]<=p[i]<=box[i+3] for i in range(3))
def union(a,b):
    return [min(a[i],b[i]) for i in range(3)]+[max(a[i],b[i]) for i in range(3)]
def intersects(a,b):
    return all(a[i]<=b[i+3] and b[i]<=a[i+3] for i in range(3))
def box_for(x,z,lo,hi):
    return [16*x,lo,16*z,16*x+15,hi,16*z+15]
def build(lots,delta,direct,grid):
    if not all(r.get(k) is True and not r.get('issues') for r,k in (
        (lots,'lotEvidencePassed'),(delta,'originDeltaEvidencePassed'),
        (direct,'directEvidencePassed'),(grid,'gridEvidencePassed'))):
        raise ValueError('unqualified input evidence')
    ranges={(r['minBuildY'],r['minBuildY']+r['cells']//256-1) for r in delta['rows']}
    if len(ranges)!=1:raise ValueError('inconsistent dimension height')
    lo,hi=next(iter(ranges))
    plans={};measured={};writes=defaultdict(list);issues=[];counts=Counter()
    for row in lots['rows']:
        if row['dimension']!=DIM:raise ValueError('mixed dimension evidence')
        key=tuple(row['chunk'])
        if key in plans:raise ValueError('duplicate lot')
        plans[key]=row
    for row in delta['rows']:
        key=tuple(row['origin'])
        if key in measured:raise ValueError('duplicate delta')
        measured[key]=row
    for row in direct['rows']:
        if row['accepted'] or (row['readable'] and row['changed']):
            writes[tuple(row['origin'])].append(row['position'])
    claims={}
    # Reserve full horizontal multibuilding ownership, including members not yet generated.
    for g in grid['rows']:
        if g['dimension']!=DIM:raise ValueError('mixed grid dimension')
        for lot in g['lots']:
            x,z,xx,zz=lot['chunkBounds']
            if x>xx or z>zz or xx-x>=128 or zz-z>=128:raise ValueError('invalid grid extent')
            for a in range(x,xx+1):
                for b in range(z,zz+1):
                    claims.setdefault((a,b),set()).add('planned_multibuilding')
    rows=[]
    for key,plan in sorted(plans.items()):
        flags=plan['flags']
        if flags:claims.setdefault(key,set()).update(flags)
        counts['plannedLots']+=1
        d=measured.get(key)
        observed=d['absoluteBounds'] if d else None
        nominal=None
        if 'building' in flags:
            ground=plan['plannedGround'];f=plan['floors'];c=plan['cellars']
            if f>=0 and c>=0:
                # Lost Cities floor stride is six; top bound includes a candidate roof level.
                nominal=box_for(*key,ground-6*c,ground+6*(f+1)-1)
            else:counts['invalidNominalHeights']+=1
            if observed and nominal:
                counts['buildingWithMeasuredChanges']+=1
                below=max(0,nominal[1]-observed[1]);above=max(0,observed[4]-nominal[4])
                if below or above:counts['buildingNominalEscapes']+=1
                counts['maxBelowNominal']=max(counts['maxBelowNominal'],below)
                counts['maxAboveNominal']=max(counts['maxAboveNominal'],above)
        rows.append({'chunk':list(key),'flags':flags,'nominalBuildingBounds':nominal,
                     'observedOriginBounds':observed,'snapshotPresent':d is not None,
                     'nominalContainsMeasuredOrigin':None if not nominal or not observed else
                       all(nominal[i]<=observed[i] and observed[i+3]<=nominal[i+3] for i in range(3))})
    for key,d in measured.items():
        if d['absoluteBounds']:
            claims.setdefault(key,set()).add('observed_origin_change')
            if key not in plans:counts['changedWithoutLotRecord']+=1
            elif not plans[key]['flags']:counts['changedUnclassifiedLots']+=1
        if d['unobserved']:counts['unobservedOriginChanges']+=d['unobserved']
    for origin,positions in writes.items():
        for p in positions:
            if not lo<=p[1]<=hi:
                issues.append('direct_write_outside_dimension');continue
            key=(p[0]//16,p[2]//16)
            if key!=origin:
                if key not in claims:counts['newCrossChunkReservations']+=1
                claims.setdefault(key,set()).add('observed_cross_chunk_write')
                counts['crossChunkWriteRecords']+=1
    result_claims=[{'id':f'native-chunk:{x},{z}','chunk':[x,z],'bounds':box_for(x,z,lo,hi),
                   'reasons':sorted(reasons)} for (x,z),reasons in sorted(claims.items())]
    counts['reservedColumns']=len(result_claims)
    counts['observedScopes']=len(measured)
    counts['plannedWithoutSnapshot']=len(set(plans)-set(measured))
    return {'schema':1,'dimension':DIM,'minY':lo,'maxY':hi,'counts':dict(counts),'issues':issues,
            'catalogQualified':bool(result_claims) and not issues,'complete':False,'placementAuthorized':False,
            'claims':result_claims,'lotComparison':rows,
            'limitations':['Full-height column reservations are broad conflict-only diagnostic hypotheses.',
                           'No verified clearance: unrecorded lots and missing external origins remain unknown.',
                           'Nominal floor/cellar heights do not cover terrain, debris, transportation or all part writes.',
                           'Retrospective observations cannot authorize future placement.']}
def probe(catalog,bounds):
    if not catalog.get('catalogQualified'):return {'decision':'UNKNOWN','conflicts':[]}
    if len(bounds)!=6 or any(type(v) is not int for v in bounds) or any(bounds[i]>bounds[i+3] for i in range(3)):
        raise ValueError('invalid candidate bounds')
    conflicts=[c['id'] for c in catalog['claims'] if intersects(c['bounds'],bounds)]
    return {'decision':'CONFLICT' if conflicts else 'UNKNOWN','conflicts':conflicts}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('lots','delta','direct','grid','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    r=build(*(json.loads(getattr(a,k).read_text()) for k in ('lots','delta','direct','grid')))
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k not in ('claims','lotComparison')},indent=2))
    return 0 if r['catalogQualified'] else 2
if __name__=='__main__':raise SystemExit(main())
