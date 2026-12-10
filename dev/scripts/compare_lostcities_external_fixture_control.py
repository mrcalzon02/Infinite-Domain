#!/usr/bin/env python3
"""Compare matched custom fixture starts in independent same-seed no-city generation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from audit_lostcities_external_fixture import footprints,requested,audit
from compare_lostcities_control_world import launch
from reconcile_lostcities_write_samples import world_loader

def select(treatment,limit=16):
    # Prefer complete damaged/absent starts, then complete intact starts.
    rows=[r for r in treatment['rows'] if r['status']!='incomplete']
    return sorted(rows,key=lambda r:(r['status']=='intact',r['start']))[:limit]

def compare(treatment,control_starts,control_issues,loader):
    counts=Counter();rows=[]
    for t in treatment:
        key=tuple(t['start']);c=control_starts.get(key)
        if c is None:status='missing_control_start';control=None
        elif list(c['bounds'])!=list(t['bounds']):status='different_footprint';control=None
        else:
            a=audit({key:c},[],loader)
            control=a['rows'][0]
            if control['status']=='incomplete':status='control_unavailable'
            elif control['status']=='intact' and t['status'] in ('partial','absent'):
                status='control_intact_treatment_damaged'
            elif control['status']=='intact' and t['status']=='intact':status='both_intact'
            else:status='other_integrity_difference'
        counts[status]+=1
        rows.append({'start':list(key),'status':status,'treatment':t,'control':control})
    counts['selectedStarts']=len(rows)
    counts['comparableStarts']=sum(v for k,v in counts.items() if k in
        ('control_intact_treatment_damaged','both_intact','other_integrity_difference'))
    return {'schema':1,'counts':dict(counts),'issues':list(control_issues),
            'fixtureControlEvidencePassed':counts['comparableStarts']>0 and not control_issues,
            'placementAuthorized':False,'rows':rows,
            'limitations':['Matches same seed, asset, start and exact piece bounds; not a causal per-write trace.',
                           'Disabling city generation can affect generation order, terrain and other feature writes.',
                           'Unmatched footprints or unavailable chunks are explicitly excluded.']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('treatment','control','evidence'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    ev=a.evidence.resolve(strict=True);source=a.treatment.resolve(strict=True);control=a.control.resolve()
    treatment=json.loads((ev/'fixture-audit.json').read_text())
    if not treatment.get('fixtureEvidencePassed'):raise ValueError('fixture treatment unqualified')
    selected=select(treatment)
    if not selected:raise ValueError('no complete treatment starts')
    chunks=requested({tuple(r['start']):r for r in selected})
    log=ev/'fixture-control-console.log'
    runtime=launch(source,control,chunks,log,fixture=True)
    with log.open(encoding='utf-8') as f:starts,issues=footprints(f)
    report=compare(selected,starts,issues,world_loader(control/'control-world/region',chunks))
    report['controlRuntime']=runtime
    report['fixtureControlEvidencePassed'] &= runtime['controlValid']
    with (ev/'fixture-control-comparison.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
    return 0 if report['fixtureControlEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
