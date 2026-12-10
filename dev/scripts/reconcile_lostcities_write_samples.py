#!/usr/bin/env python3
"""Compare sampled native block-ID transitions with independently persisted Anvil chunks.

A saved match corroborates a sampled coordinate and block ID, not full write
geometry or exclusive attribution. Later writes can change the persisted state.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from audit_saved_spawner_integrity import region_chunks, block_at

PATTERN = re.compile(r'ID_NATIVE_WRITE_SAMPLE dim=([a-z0-9_.-]+:[a-z0-9_./-]+) origin=(-?\d+),(-?\d+) pos=(-?\d+),(-?\d+),(-?\d+) before=([a-z0-9_.-]+:[a-z0-9_./-]+) after=([a-z0-9_.-]+:[a-z0-9_./-]+)\s*$')

def samples(lines):
    found = defaultdict(list)
    malformed = 0
    for line in lines:
        if 'ID_NATIVE_WRITE_SAMPLE ' not in line:
            continue
        m = PATTERN.search(line)
        if not m:
            malformed += 1
            continue
        dim, ox, oz, x, y, z, before, after = m.groups()
        pos = tuple(map(int,(x,y,z)))
        origin = tuple(map(int,(ox,oz)))
        if before == after or dim != 'minecraft:overworld' or (pos[0]//16,pos[2]//16)!=origin:
            malformed += 1
            continue
        found[pos].append((before,after))
    return found,malformed

def reconcile(lines, loader):
    positions, malformed = samples(lines)
    counts = Counter()
    outcomes = []
    for pos, transitions in sorted(positions.items()):
        x,y,z = pos
        row = {'position':list(pos),'transitions':[list(t) for t in transitions]}
        if len(transitions)!=1:
            status='ambiguous_repeated_position'
        else:
            chunk,error=loader(x//16,z//16)
            if error or chunk is None:
                status='missing_or_unreadable_chunk'
                row['detail']=error
            elif (chunk.get('xPos'),chunk.get('zPos'))!=(x//16,z//16):
                status='coordinate_mismatch'
            elif chunk.get('Status')!='minecraft:full':
                status='chunk_not_full'
            else:
                try: saved=block_at(chunk,x,y,z)
                except (KeyError,IndexError,TypeError,ValueError):
                    saved=None
                row['savedBlock']=saved
                status=('unreadable_block' if saved is None else
                        'matches_observed_after' if saved==transitions[0][1] else
                        'matches_observed_before' if saved==transitions[0][0] else
                        'different_saved_block')
        counts[status]+=1
        row['status']=status
        outcomes.append(row)
    return {'schema':1,'samplePositions':len(positions),'malformedRecords':malformed,
            'counts':dict(counts),'hasCorroboratedSamples':counts['matches_observed_after']>0,
            'placementAuthorized':False,'independentBlockDeltaVerified':False,
            'limitations':['Saved block IDs corroborate sampled post-write values only.',
                           'Before-state is native instrumentation, not an independent baseline.',
                           'Later generation can alter sampled blocks; missing chunks are not empty space.',
                           'No property-state or comprehensive write-envelope certification.'],
            'outcomes':outcomes}

def world_loader(region, requested_chunks):
    cache={}
    errors={}
    def get(x,z):
        key=(x//32,z//32)
        if key not in cache:
            rx,rz=key
            p=region/f'r.{rx}.{rz}.mca'
            cache[key]={}
            if not p.is_file():
                errors[key]='region_missing'
            else:
                try:
                    for slot,chunk,error in region_chunks(p):
                        coord=(rx*32+slot%32,rz*32+slot//32)
                        if coord in requested_chunks:
                            cache[key][coord]=(chunk,error)
                except (OSError,ValueError) as e:
                    errors[key]=str(e)
        if key in errors:
            return None,errors[key]
        return cache[key].get((x,z),(None,'chunk_missing'))
    return get

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trace',type=Path,required=True)
    p.add_argument('--region',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    with a.trace.open(encoding='utf-8') as lines:
        found,_=samples(lines)
    requested={(x//16,z//16) for x,y,z in found}
    with a.trace.open(encoding='utf-8') as lines:
        report=reconcile(lines,world_loader(a.region,requested))
    with a.out.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='outcomes'},indent=2))
    # A diagnostic evidence gate, not a placement gate. Do not hide mismatches.
    return 0 if report['hasCorroboratedSamples'] and not report['malformedRecords'] else 2

if __name__=='__main__':
    raise SystemExit(main())
