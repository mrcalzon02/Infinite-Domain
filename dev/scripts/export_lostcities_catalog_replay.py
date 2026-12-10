#!/usr/bin/env python3
"""Export qualified retrospective claims and explicit negative/unknown probes."""
import argparse
import json
from pathlib import Path
from build_lostcities_geometry_catalog import probe

def rows(catalog):
    if not catalog.get('catalogQualified') or catalog.get('complete') is not False or catalog.get('placementAuthorized') is not False:
        raise ValueError('expected qualified incomplete diagnostic catalog')
    claims=catalog['claims']
    if not claims or len(claims)>4096:raise ValueError('invalid claim count')
    for claim in claims:
        yield ['claim',claim['id'],*claim['bounds']]
    for claim in claims:
        b=claim['bounds'];p=[b[0],b[1],b[2]]*2
        yield ['probe','CONFLICT',*p]
    # Probe an unreserved horizontal column beyond all known bounds.
    # Never infer that the absence of a claim grants placement clearance.
    p=[max(c['bounds'][3] for c in claims)+1,catalog['minY'],0]*2
    if probe(catalog,p)['decision']!='UNKNOWN':raise ValueError('unexpected outside probe')
    yield ['probe','UNKNOWN',*p]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    with a.out.open('x',encoding='utf-8') as f:
        for row in rows(json.loads(a.catalog.read_text())):
            f.write('\t'.join(map(str,row))+'\n')
if __name__=='__main__':main()
