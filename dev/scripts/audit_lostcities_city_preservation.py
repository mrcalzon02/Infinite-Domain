#!/usr/bin/env python3
"""Three-world reciprocal preservation diagnostic, never a placement admission."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import unittest

from audit_lostcities_fixture_voxels import parse
from compare_lostcities_control_world import launch
from reconcile_lostcities_write_samples import world_loader

MARGIN=2
MAX_CHUNKS=96
MAX_POSITIONS=20000


def positions(transforms, paired):
    if not transforms.get('transformEvidencePassed') or not paired.get('pairedOrientationEvidencePassed'):
        raise ValueError('unqualified paired fixture evidence')
    exact={tuple(r['start']) for r in paired['rows']
           if r.get('treatmentStatus')=='exact' and r.get('controlStatus')=='exact'
           and r.get('transformStatus')=='matched_transform'}
    result={}
    for row in transforms['rows']:
        if tuple(row['start']) not in exact:continue
        a,b,c,d,e,f=row['bounds']
        if (d-a+1,e-b+1,f-c+1)!=(5,3,5):
            raise ValueError('unexpected fixture dimensions')
        for x,y,z in product(range(a-MARGIN,d+MARGIN+1),range(b-MARGIN,e+MARGIN+1),
                             range(c-MARGIN,f+MARGIN+1)):
            inside=a<=x<=d and b<=y<=e and c<=z<=f
            key=(x,y,z)
            result[key]='fixture' if inside or result.get(key)=='fixture' else 'halo'
            if len(result)>MAX_POSITIONS:raise ValueError('position budget exceeded')
    if not result:raise ValueError('no exact paired positions')
    return result


def state_at(chunk,x,y,z):
    """Read exact saved palette state; missing or malformed sections are unknown."""
    for section in chunk.get('sections',[]):
        if section.get('Y')!=y//16:continue
        states=section.get('block_states',{})
        palette=states.get('palette',[])
        if len(palette)==1:return palette[0]
        if not palette or not states.get('data'):return None
        bits=max(4,(len(palette)-1).bit_length())
        per=64//bits
        index=(y%16)*256+(z%16)*16+x%16
        value=(states['data'][index//per]>>((index%per)*bits))&((1<<bits)-1)
        return palette[value] if value<len(palette) else None
    return None


def saved(loader,pos):
    x,y,z=pos
    chunk,error=loader(x//16,z//16)
    if error or not chunk or chunk.get('Status')!='minecraft:full' or (
            chunk.get('xPos'),chunk.get('zPos'))!=(x//16,z//16):return None
    try:
        state=state_at(chunk,x,y,z)
        return state if isinstance(state,dict) and isinstance(state.get('Name'),str) else None
    except (IndexError,KeyError,ValueError,TypeError):return None


def measured(mask,pos):
    x,y,z=pos
    m=mask.get((x//16,z//16))
    if not m or not m['minY']<=y<m['minY']+m['cells']//256:return 'unmeasured'
    index=(y-m['minY'])*256+(z%16)*16+x%16
    return 'native_changed' if (m['bits']>>index)&1 else 'native_no_net_change'


def compare(points,treatment,baseline,masks,issues):
    counts=Counter()
    examples=[]
    for pos,role in sorted(points.items()):
        a,b=saved(treatment,pos),saved(baseline,pos)
        evidence=measured(masks,pos)
        outcome='unavailable' if a is None or b is None else 'same' if a==b else 'different'
        counts[f'{role}:{evidence}:{outcome}']+=1
        counts[outcome]+=1
        if outcome=='different' and len(examples)<80:
            examples.append({'pos':pos,'role':role,'baselineEvidence':evidence,
                             'withFixture':a,'withoutFixture':b})
    comparable=counts['same']+counts['different']
    native_comparable=sum(v for k,v in counts.items() if ':native_changed:' in k
                          and not k.endswith(':unavailable'))
    return {'schema':1,'counts':dict(counts),'candidatePositions':len(points),
            'comparablePositions':comparable,'nativeChangedComparable':native_comparable,
            'issues':issues,'reciprocalEvidencePassed':bool(comparable and native_comparable and not issues),
            'architecturalPreservationVerified':False,'placementAuthorized':False,
            'differenceSamples':examples,
            'limitations':['Baseline native net changes are not certified architectural ownership.',
                           'Final-state differences do not establish exclusive attribution or write order.',
                           'Two-block halo is a bounded sample, not the external write envelope.',
                           'Unmeasured and unavailable positions never authorize clearance.']}


class Tests(unittest.TestCase):
    def loader(self,name,properties=None):
        def get(x,z):
            state={'Name':name}
            if properties:state['Properties']=properties
            return {'xPos':x,'zPos':z,'Status':'minecraft:full',
                    'sections':[{'Y':4,'block_states':{'palette':[state]}}]},None
        return get

    def test_native_overlap_and_property_difference(self):
        points={(0,64,0):'fixture',(1,64,0):'halo'}
        m={(0,0):{'minY':64,'cells':4096,'bits':3}}
        r=compare(points,self.loader('minecraft:stone',{'test':'a'}),
                  self.loader('minecraft:stone',{'test':'b'}),m,[])
        self.assertEqual(r['counts']['fixture:native_changed:different'],1)
        self.assertEqual(r['counts']['halo:native_changed:different'],1)
        self.assertTrue(r['reciprocalEvidencePassed'])
        self.assertFalse(r['architecturalPreservationVerified'])

    def test_unknown_not_clear(self):
        r=compare({(-1,64,0):'halo'},self.loader('minecraft:stone'),
                  lambda x,z:(None,'missing'),{},[])
        self.assertEqual(r['counts']['unavailable'],1)
        self.assertFalse(r['reciprocalEvidencePassed'])

    def test_unmeasured_not_native_evidence(self):
        r=compare({(0,64,0):'halo'},self.loader('minecraft:stone'),
                  self.loader('minecraft:stone'),{},[])
        self.assertEqual(r['counts']['halo:unmeasured:same'],1)
        self.assertFalse(r['reciprocalEvidencePassed'])

    def test_halo_union(self):
        row={'start':[0,0],'bounds':[0,64,0,4,66,4]}
        t={'transformEvidencePassed':True,'rows':[row]}
        p={'pairedOrientationEvidencePassed':True,'rows':[{'start':[0,0],
             'treatmentStatus':'exact','controlStatus':'exact','transformStatus':'matched_transform'}]}
        pts=positions(t,p)
        self.assertEqual(len(pts),567)
        self.assertEqual(sum(v=='fixture' for v in pts.values()),75)
        self.assertEqual(pts[-2,62,-2],'halo')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    for key in ('treatment','baseline','evidence'):p.add_argument('--'+key,type=Path)
    a=p.parse_args()
    if a.self_test:
        return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if not a.treatment or not a.baseline or not a.evidence:p.error('runtime paths required')
    ev=a.evidence.resolve(strict=True)
    points=positions(json.loads((ev/'template-transforms.json').read_text()),
                     json.loads((ev/'paired-orientation.json').read_text()))
    chunks={(x//16,z//16) for x,y,z in points}
    if len(chunks)>MAX_CHUNKS:raise ValueError('chunk budget exceeded')
    source=a.treatment.resolve(strict=True)
    baseline=a.baseline.resolve()
    log=ev/'city-only-console.log'
    runtime=launch(source,baseline,chunks,log,cities=True)
    with log.open(encoding='utf-8') as f:masks,issues=parse(f)
    r=compare(points,world_loader(source/'trace-smoke-world/region',chunks),
              world_loader(baseline/'control-world/region',chunks),masks,issues)
    r['baselineRuntime']=runtime
    r['reciprocalEvidencePassed'] &= runtime['controlValid']
    with (ev/'city-preservation.json').open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({k:v for k,v in r.items() if k!='differenceSamples'},indent=2))
    return 0 if r['reciprocalEvidencePassed'] else 2


if __name__=='__main__':raise SystemExit(main())
