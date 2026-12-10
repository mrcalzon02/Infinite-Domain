#!/usr/bin/env python3
"""Compare matched custom fixture starts in independent same-seed no-city generation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from audit_lostcities_external_fixture import footprints,requested,audit
from compare_lostcities_control_world import launch
from reconcile_lostcities_write_samples import world_loader
from audit_lostcities_template_transforms import audit as audit_transforms, fixture_geometry, ROTATIONS, FIXTURE
from audit_lostcities_saved_orientation import reconcile as audit_orientation

def select(treatment,limit=16):
    # Prefer complete damaged/absent starts, then complete intact starts.
    rows=[r for r in treatment['rows'] if r['status']!='incomplete']
    return sorted(rows,key=lambda r:(r['status']=='intact',r['start']))[:limit]

def select_balanced(treatment, orientation, limit=16):
    """Reserve one exact treatment start per rotation before filling the budget."""
    if not orientation.get('orientationEvidencePassed'):
        raise ValueError('treatment orientation unqualified')
    complete={tuple(r['start']):r for r in treatment['rows'] if r['status']!='incomplete'}
    chosen=[]
    for rotation in ROTATIONS:
        keys=sorted(tuple(r['start']) for r in orientation['rows']
                    if r['status']=='exact' and r['rotation']==rotation
                    and tuple(r['start']) in complete)
        if not keys or len(chosen)>=limit:
            raise ValueError('cannot cover all treatment rotations within budget')
        chosen.append(complete.pop(keys[0]))
    return chosen+select({'rows':list(complete.values())},limit-len(chosen))


def compare_orientation(selected, treatment_transforms, treatment_orientation,
                        control_transforms, loader, reader=None):
    """Match actual native transforms, then independently decode control marker IDs."""
    if not treatment_transforms.get('transformEvidencePassed') or not treatment_orientation.get('orientationEvidencePassed'):
        raise ValueError('unqualified treatment evidence')
    t={tuple(r['start']):r for r in treatment_transforms['rows']}
    o={tuple(r['start']):r for r in treatment_orientation['rows']}
    c={tuple(r['start']):r for r in control_transforms['rows']}
    counts=Counter()
    matched=[]
    rows=[]
    for row in selected:
        key=tuple(row['start'])
        tr,co=t.get(key),c.get(key)
        if tr is None or key not in o:
            status='missing_treatment_receipt'
        elif co is None:
            status='missing_control_transform'
        elif tr['rotation']!=co['rotation'] or any(tuple(tr[k])!=tuple(co[k]) for k in ('origin','bounds')):
            status='different_transform'
        else:
            status='matched_transform'
            matched.append(co)
        counts[status]+=1
        rows.append({'start':key,'transformStatus':status})
    normalized={'asset':FIXTURE,'transformEvidencePassed':control_transforms.get('transformEvidencePassed',False),
                'rows':matched}
    saved=None
    if normalized['transformEvidencePassed']:
        saved=audit_orientation(normalized,loader,**({'reader':reader} if reader is not None else {}))
    saved_rows={tuple(r['start']):r for r in saved['rows']} if saved else {}
    exact=Counter()
    for row in rows:
        key=row['start']
        if key not in saved_rows:continue
        control=saved_rows[key]
        treatment=o[key]
        row['treatmentStatus']=treatment['status']
        row['controlStatus']=control['status']
        row['rotation']=control['rotation']
        if treatment['status']=='exact' and control['status']=='exact':
            exact[control['rotation']]+=1
            counts['both_exact']+=1
        elif treatment['status']=='different' and control['status']=='exact':
            counts['treatment_different_control_exact']+=1
        else:counts['other_or_unavailable']+=1
    missing=sorted(set(ROTATIONS)-set(exact))
    passed=bool(saved and saved['orientationEvidencePassed'] and not missing
                and counts['matched_transform']==len(selected))
    return {'counts':dict(counts),'bothExactByRotation':dict(exact),'missingRotations':missing,
            'controlTransformIssues':control_transforms.get('issues',[]),
            'controlSavedOrientation':saved,'pairedOrientationEvidencePassed':passed,
            'placementAuthorized':False,'rows':rows}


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
    transforms=json.loads((ev/'template-transforms.json').read_text())
    orientation=json.loads((ev/'saved-orientation.json').read_text())
    selected=select_balanced(treatment,orientation)
    if not selected:raise ValueError('no complete treatment starts')
    chunks=requested({tuple(r['start']):r for r in selected})
    log=ev/'fixture-control-console.log'
    runtime=launch(source,control,chunks,log,fixture=True)
    with log.open(encoding='utf-8') as f:starts,issues=footprints(f)
    loader=world_loader(control/'control-world/region',chunks)
    report=compare(selected,starts,issues,loader)
    with log.open(encoding='utf-8') as f:control_transforms=audit_transforms(f,FIXTURE,fixture_geometry())
    paired=compare_orientation(selected,transforms,orientation,control_transforms,loader)
    paired['pairedOrientationEvidencePassed'] &= runtime['controlValid']
    with (ev/'paired-orientation.json').open('x',encoding='utf-8') as f:json.dump(paired,f,indent=2)
    print(json.dumps({k:v for k,v in paired.items() if k not in ('rows','controlSavedOrientation')},indent=2))
    report['controlRuntime']=runtime
    report['fixtureControlEvidencePassed'] &= runtime['controlValid']
    with (ev/'fixture-control-comparison.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
    return 0 if report['fixtureControlEvidencePassed'] and paired['pairedOrientationEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
