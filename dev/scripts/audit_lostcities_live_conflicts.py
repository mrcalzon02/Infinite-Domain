#!/usr/bin/env python3
"""Validate live conflict-provider probe records; never authorize placement."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
PROBE=re.compile(r'ID_LIVE_CONFLICT_PROBE world=([0-9a-f-]+) dim=(\S+) chunk=(-?\d+),(-?\d+) columns=(\d+) decision=(CONFLICT|UNKNOWN|ALLOW)\s*$')
RESET=re.compile(r'ID_LIVE_CONFLICT_RESET sessions=(\d+)\s*$')
def audit(lines):
    counts=Counter();issues=[];sessions={};rows=[]
    for line in lines:
        if 'Live conflict evidence failed' in line:issues.append('native_bridge_failure')
        if 'ID_LIVE_CONFLICT_RESET ' in line:
            m=RESET.search(line)
            if not m:issues.append('malformed_reset');continue
            counts['resetEvents']+=1;counts['closedSessionsReported']+=int(m.group(1))
            sessions.clear()
        elif 'ID_LIVE_CONFLICT_PROBE ' in line:
            m=PROBE.search(line)
            if not m:issues.append('malformed_probe');continue
            world,dim,x,z,n,decision=m.groups();x,z,n=map(int,(x,z,n))
            key=(world,dim)
            if not 1<=n<=16384 or n<sessions.get(key,0):issues.append('invalid_column_count')
            sessions[key]=n
            counts[decision]+=1
            if decision!='CONFLICT':issues.append('unexpected_known_claim_decision')
            rows.append({'session':world,'dimension':dim,'chunk':[x,z],'columns':n,'decision':decision})
    counts['probes']=len(rows)
    counts['distinctSessions']=len({r['session'] for r in rows})
    return {'schema':1,'counts':dict(counts),'issues':issues,
            'liveConflictEvidencePassed':len(rows)>0 and not issues,
            'placementAuthorized':False,'rows':rows,
            'limitations':['Self-probes test the live conflict bridge, not an actual foreign structure placement.',
                           'Cleanup events are counted; stale-token rejection is independently tested in Java.',
                           'No clearance or complete occupancy certification.']}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trace',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with a.trace.open(encoding='utf-8') as f:r=audit(f)
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    return 0 if r['liveConflictEvidencePassed'] else 2
if __name__=='__main__':raise SystemExit(main())
