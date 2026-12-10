#!/usr/bin/env python3
"""Independently read saved marker IDs to qualify the observed native rotation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import unittest

from audit_saved_spawner_integrity import block_at
from audit_lostcities_template_transforms import ROTATIONS, fixture_geometry, project
from create_lostcities_external_fixture import ASSET, ACCENTS, MARKERS, MARKER
from reconcile_lostcities_write_samples import world_loader


def reconcile(report, loader, reader=block_at):
    if report.get('asset') != ASSET or not report.get('transformEvidencePassed'):
        raise ValueError('unqualified fixture transforms')
    counts = Counter()
    qualified = Counter()
    rows = []
    seen = set()
    issues = []
    for row in report['rows']:
        key = tuple(row['start'])
        if key in seen:
            issues.append('duplicate_start')
            continue
        seen.add(key)
        # Rebuild the expected coordinates from the controlled local fixture.
        cells = project(fixture_geometry(), row['origin'], row['rotation'], row['bounds'])
        local = Counter()
        for cell in cells:
            x,y,z = cell['pos']
            expected = cell['localState']['Name']
            chunk, error = loader(x//16,z//16)
            actual = None
            if not error and chunk and chunk.get('Status') == 'minecraft:full' and (
                    chunk.get('xPos'),chunk.get('zPos')) == (x//16,z//16):
                try:
                    actual = reader(chunk,x,y,z)
                except (KeyError,IndexError,TypeError,ValueError):
                    pass
            if actual is None:
                local['unavailable'] += 1
            elif actual == expected:
                local['matched'] += 1
                if expected != MARKER:
                    local['accentMatched'] += 1
            else:
                local['different'] += 1
                if actual in MARKERS:
                    local['wrongMarker'] += 1
                if expected != MARKER:
                    local['accentDifferent'] += 1
        counts.update(local)
        if local['unavailable']:
            status = 'incomplete'
        elif local['matched'] == len(cells) and local['accentMatched'] == len(ACCENTS):
            status = 'exact'
            qualified[row['rotation']] += 1
        else:
            status = 'different'
        counts[status+'Starts'] += 1
        rows.append({'start': key, 'rotation': row['rotation'], 'status': status,
                     'counts': dict(local)})
    # A complete but incorrect marker permutation must never qualify.
    # Require all four orientations; missing coverage is a diagnostic failure.
    missing = sorted(set(ROTATIONS) - set(qualified))
    return {'schema': 1, 'counts': dict(counts), 'exactStartsByRotation': dict(qualified),
            'missingRotations': missing, 'issues': issues,
            'orientationEvidencePassed': not missing and not issues and not counts['wrongMarker'],
            'placementAuthorized': False, 'rows': rows,
            'limitations': ['Saved marker IDs verify position, not directional block properties.',
                            'Missing or damaged blocks do not prove which generator wrote them.',
                            'Only complete exact starts qualify a rotation; no production admission.']}


class Tests(unittest.TestCase):
    def report(self):
        from audit_lostcities_template_transforms import projected_bounds
        return {'asset': ASSET, 'transformEvidencePassed': True,
                'rows': [{'start': [i*4,0], 'origin': [i*64,64,0], 'rotation': r,
                          'bounds': projected_bounds((5,3,5),(i*64,64,0),r)}
                         for i,r in enumerate(ROTATIONS)]}

    def run_fixture(self, mutate=None, missing=False):
        report = self.report()
        # Independent expected positions, using explicit coordinate equations.
        cells = {}
        for i,row in enumerate(report['rows']):
            for x in range(5):
                for y in range(3):
                    for z in range(5):
                        dx,dz = ((x,z),(-z,x),(-x,-z),(z,-x))[i]
                        cells[i*64+dx,64+y,dz] = ACCENTS.get((x,y,z),MARKER)
        if mutate:
            mutate(cells)
        def loader(x,z):
            if missing and x == 0:return None,'missing'
            return {'Status':'minecraft:full','xPos':x,'zPos':z},None
        return reconcile(report,loader,lambda c,x,y,z:cells.get((x,y,z)))

    def test_all_rotations(self):
        r = self.run_fixture()
        self.assertTrue(r['orientationEvidencePassed'])
        self.assertEqual(r['counts']['accentMatched'],8)
        self.assertEqual(r['counts']['matched'],300)

    def test_wrong_marker(self):
        r = self.run_fixture(lambda cells:cells.update({(0,64,0):MARKER}))
        self.assertFalse(r['orientationEvidencePassed'])
        self.assertEqual(r['counts']['wrongMarker'],1)

    def test_missing_chunk(self):
        r = self.run_fixture(missing=True)
        self.assertFalse(r['orientationEvidencePassed'])
        self.assertIn('NONE',r['missingRotations'])

    def test_missing_receipt(self):
        with self.assertRaises(ValueError):
            reconcile({},lambda x,z:(None,'missing'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--transforms',type=Path)
    p.add_argument('--region',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:
        return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if not a.transforms or not a.region or not a.out:
        p.error('--transforms, --region and --out required')
    report=json.loads(a.transforms.read_text())
    chunks={(x,z) for row in report['rows']
            for x in range(row['bounds'][0]//16,row['bounds'][3]//16+1)
            for z in range(row['bounds'][2]//16,row['bounds'][5]//16+1)}
    result=reconcile(report,world_loader(a.region,chunks))
    with a.out.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
    return 0 if result['orientationEvidencePassed'] else 2


if __name__=='__main__':
    raise SystemExit(main())
