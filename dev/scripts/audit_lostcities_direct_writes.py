#!/usr/bin/env python3
"""Reconcile direct native write evidence with independently read states and origin counters."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

SUMMARY=re.compile(r'ID_NATIVE_DIRECT_SUMMARY origin=(-?\d+),(-?\d+) recorded=(\d+) dropped=(\d+) readFailures=(\d+)\s*$')
SAMPLE=re.compile(r'ID_NATIVE_DIRECT_SAMPLE origin=(-?\d+),(-?\d+) pos=(-?\d+),(-?\d+),(-?\d+) path=(adjacent|vine) accepted=(true|false) outside=(true|false) readable=(true|false) changed=(true|false) requestedMatch=(true|false)\s*$')
DELTA=re.compile(r'ID_NATIVE_SECTION_DELTA origin=(-?\d+),(-?\d+) .*? outside=(\d+) localBounds=')

def audit(lines):
    summaries={}
    samples=defaultdict(list)
    expected={}
    issues=[]
    counts=Counter()
    for line in lines:
        if 'ID_NATIVE_DIRECT_SUMMARY ' in line:
            m=SUMMARY.search(line)
            if not m: issues.append('malformed_summary');continue
            x,z,n,dropped,failures=map(int,m.groups())
            if (x,z) in summaries: issues.append('duplicate_summary');continue
            summaries[x,z]=(n,dropped,failures)
            if n>256:issues.append('sample_limit_exceeded')
            counts.update(dropped=dropped,readFailures=failures)
        elif 'ID_NATIVE_DIRECT_SAMPLE ' in line:
            m=SAMPLE.search(line)
            if not m:issues.append('malformed_sample');continue
            ox,oz,x,y,z=map(int,m.groups()[:5])
            path=m.group(6)
            accepted,outside,readable,changed,matched=(v=='true' for v in m.groups()[6:])
            if outside!=((x//16,z//16)!=(ox,oz)) or (changed and not readable):
                issues.append('inconsistent_sample');continue
            row={'origin':[ox,oz],'position':[x,y,z],'path':path,'accepted':accepted,
                 'outside':outside,'readable':readable,'changed':changed,'requestedMatch':matched}
            samples[ox,oz].append(row)
            counts.update(samples=1,outside=int(outside),acceptedOutside=int(outside and accepted),
                          rejectedOutside=int(outside and not accepted),
                          readableOutside=int(outside and readable),
                          changedOutside=int(outside and readable and changed),
                          acceptedChangedOutside=int(outside and accepted and readable and changed),
                          acceptedOutsideRequestedMatch=int(outside and accepted and matched),
                          acceptedOutsideRequestedMismatch=int(outside and accepted and readable and not matched),
                          rejectedChangedOutside=int(outside and not accepted and readable and changed))
            counts[path+'Samples']+=1
        elif 'ID_NATIVE_SECTION_DELTA ' in line:
            m=DELTA.search(line)
            if not m:issues.append('malformed_delta');continue
            x,z,n=map(int,m.groups())
            if (x,z) in expected:issues.append('duplicate_delta');continue
            expected[x,z]=n
    if set(summaries)!=set(expected):issues.append('scope_membership_mismatch')
    if set(samples)-set(summaries):issues.append('orphan_samples')
    for origin,(n,dropped,failures) in summaries.items():
        rows=samples.get(origin,[])
        if len(rows)!=n:issues.append('record_count_mismatch')
        # The origin counter includes accepted out-of-bounds writes from all observed paths.
        # A gap may indicate non-direct section coordinates, not clearance.
        accepted=sum(r['accepted'] and r['outside'] for r in rows)
        outside=expected.get(origin,0)
        if accepted>outside:issues.append('outside_count_exceeds_snapshot')
        counts['outsideSnapshotObservations']+=outside
        counts['outsideSnapshotUnreconciled']+=max(0,outside-accepted)
    counts['scopes']=len(summaries)
    result={'schema':1,'counts':dict(counts),'issues':issues,
            'directEvidencePassed':bool(summaries) and counts['acceptedOutside']>0 and not issues
                and counts['dropped']==0 and counts['readFailures']==0,
            'allAcceptedOutsideObservationsReconciled':bool(counts['outsideSnapshotObservations']) and not issues
                and counts['dropped']==0 and counts['readFailures']==0 and counts['outsideSnapshotUnreconciled']==0,
            'placementAuthorized':False,
            'limitations':['Independent read before and after known direct calls, not whole neighbor snapshots.',
                           'Successful calls may be no-ops; callbacks and other paths remain outside certification.',
                           'No neighbor chunk forced loading is requested by the diagnostic itself.'],
            'rows':[r for origin in sorted(samples) for r in samples[origin]]}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trace',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f:r=audit(f)
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['directEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
