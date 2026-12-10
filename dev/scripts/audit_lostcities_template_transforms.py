#!/usr/bin/env python3
"""Reconcile native piece transforms and project sparse template coordinates.

Diagnostic only: positions are candidate writes, not certified occupancy.
"""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re
import unittest

from create_lostcities_external_fixture import ASSET as FIXTURE, SIZE
from stage_lostcities_real_asset import ASSET as REAL
from audit_lostcities_real_asset import PIN

INT = r'(-?\d+)'
PAIR = INT + ',' + INT
TRIPLE = PAIR + ',' + INT
RECORD = re.compile(
    r'ID_EXTERNAL_TEMPLATE_TRANSFORM dim=(\S+) asset=(\S+) start=' + PAIR
    + r' target=' + PAIR + r' origin=' + TRIPLE
    + r' rotation=(\S+) bounds=' + TRIPLE + ',' + TRIPLE
    + r' envelopeVerified=false\s*$')
ROTATIONS = ('NONE', 'CLOCKWISE_90', 'CLOCKWISE_180', 'COUNTERCLOCKWISE_90')


def transform(pos, origin, rotation):
    x, y, z = pos
    if rotation not in ROTATIONS:
        raise ValueError('unknown rotation')
    rx, rz = {'NONE': (x, z), 'CLOCKWISE_90': (-z, x),
              'CLOCKWISE_180': (-x, -z), 'COUNTERCLOCKWISE_90': (z, -x)}[rotation]
    return origin[0] + rx, origin[1] + y, origin[2] + rz


def projected_bounds(size, origin, rotation):
    corners = [transform(p, origin, rotation)
               for p in product(*[(0, n-1) for n in size])]
    return tuple(min(p[i] for p in corners) for i in range(3)) + tuple(
        max(p[i] for p in corners) for i in range(3))


def project(geometry, origin, rotation, bounds):
    size = geometry['size']
    if len(size) != 3 or any(type(n) is not int or not 0 < n <= 512 for n in size):
        raise ValueError('invalid dimensions')
    if projected_bounds(size, origin, rotation) != tuple(bounds):
        raise ValueError('native piece bounds disagree with projection')
    seen = set()
    rows = []
    for cell in geometry['cells']:
        pos = cell['pos']
        if (len(pos) != 3 or any(type(n) is not int or not 0 <= n < size[i]
                                 for i, n in enumerate(pos))
                or cell['role'] not in ('material', 'explicitAir', 'special')):
            raise ValueError('invalid sparse cell')
        world = transform(pos, origin, rotation)
        if world in seen:
            raise ValueError('duplicate projected cell')
        seen.add(world)
        rows.append({'pos': list(world), 'chunk': [world[0]//16, world[2]//16],
                     'role': cell['role'], 'localState': cell['state']})
    return rows


def audit(lines, asset, geometry, fixture=None):
    starts = {}
    issues = []
    for line in lines:
        if 'ID_EXTERNAL_TEMPLATE_TRANSFORM ' not in line:
            continue
        m = RECORD.search(line)
        if not m:
            issues.append('malformed_transform')
            continue
        dim, name, sx, sz, tx, tz, ox, oy, oz, rotation, *bounds = m.groups()
        if dim != 'minecraft:overworld' or name != asset:
            continue
        start = int(sx), int(sz)
        target = int(tx), int(tz)
        signature = ((int(ox), int(oy), int(oz)), rotation, tuple(map(int, bounds)))
        entry = starts.setdefault(start, {'signature': signature, 'targets': set()})
        if entry['signature'] != signature:
            issues.append('inconsistent_start_transform')
        entry['targets'].add(target)
    if fixture is not None:
        expected = {tuple(row['start']): row for row in fixture['rows']}
        if set(expected) != set(starts):
            issues.append('fixture_start_membership_mismatch')
        for start in set(expected) & set(starts):
            if (tuple(expected[start]['bounds']) != starts[start]['signature'][2]
                    or {tuple(p) for p in expected[start]['placementTargets']} != starts[start]['targets']):
                issues.append('fixture_bounds_or_targets_mismatch')
    counts = Counter()
    rotations = Counter()
    rows = []
    for start, entry in sorted(starts.items()):
        origin, rotation, bounds = entry['signature']
        try:
            cells = project(geometry, origin, rotation, bounds)
        except ValueError as error:
            issues.append(str(error))
            continue
        rotations[rotation] += 1
        counts.update(c['role'] for c in cells)
        counts['projectedStarts'] += 1
        counts['placementTargets'] += len(entry['targets'])
        rows.append({'start': start, 'origin': origin, 'rotation': rotation,
                     'bounds': bounds, 'targets': sorted(entry['targets']), 'cells': cells})
    return {'asset': asset, 'counts': dict(counts), 'rotations': dict(rotations),
            'issues': issues, 'transformEvidencePassed': len(rows) >= 2 and not issues,
            'placementAuthorized': False, 'rows': rows,
            'limitations': ['Zero-pivot rigid single-pool element hypothesis; native box agreement is required.',
                            'Symmetric fixture bounds do not independently prove all rotation directions.',
                            'Local block properties are not rotated; no processors or terrain adaptation modeled.',
                            'Omitted positions are not explicit air; special cells have unresolved write behavior.']}


def fixture_geometry():
    return {'size': SIZE, 'cells': [{'pos': p, 'role': 'material',
            'state': {'Name': 'minecraft:magenta_glazed_terracotta'}}
            for p in product(*(range(n) for n in SIZE))]}


class Tests(unittest.TestCase):
    def test_asymmetric_rotations(self):
        origin = (-16, 60, -17)
        self.assertEqual(transform((2, 1, 4), origin, 'NONE'), (-14, 61, -13))
        self.assertEqual(transform((2, 1, 4), origin, 'CLOCKWISE_90'), (-20, 61, -15))
        self.assertEqual(transform((2, 1, 4), origin, 'CLOCKWISE_180'), (-18, 61, -21))
        self.assertEqual(transform((2, 1, 4), origin, 'COUNTERCLOCKWISE_90'), (-12, 61, -19))

    def test_sparse_and_negative_chunk(self):
        g = {'size': [3, 2, 5], 'cells': [
            {'pos': [2, 1, 4], 'role': 'explicitAir', 'state': {'Name': 'minecraft:air'}}]}
        bounds = (-20, 60, -17, -16, 61, -15)
        rows = project(g, (-16, 60, -17), 'CLOCKWISE_90', bounds)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['chunk'], [-2, -1])
        self.assertEqual(rows[0]['role'], 'explicitAir')

    def test_bounds_rejected(self):
        with self.assertRaises(ValueError):
            project(fixture_geometry(), (0, 0, 0), 'NONE', (0, 0, 0, 5, 2, 4))

    def test_duplicate_rejected(self):
        g = fixture_geometry()
        g['cells'].append(g['cells'][0])
        with self.assertRaises(ValueError):
            project(g, (0, 0, 0), 'NONE', (0, 0, 0, 4, 2, 4))

    def line(self, start=0, target=0, rotation='NONE'):
        return (f'ID_EXTERNAL_TEMPLATE_TRANSFORM dim=minecraft:overworld asset={FIXTURE}'
                f' start={start},0 target={target},0 origin=0,60,0 rotation={rotation}'
                ' bounds=0,60,0,4,62,4 envelopeVerified=false')

    def test_repeat_targets(self):
        r = audit([self.line(), self.line(target=1), self.line(start=1)], FIXTURE,
                  fixture_geometry())
        self.assertTrue(r['transformEvidencePassed'])
        self.assertEqual(r['counts']['material'], 150)
        self.assertEqual(r['counts']['placementTargets'], 3)

    def test_conflicting_transform(self):
        r = audit([self.line(), self.line(rotation='CLOCKWISE_90')], FIXTURE, fixture_geometry())
        self.assertIn('inconsistent_start_transform', r['issues'])
        self.assertFalse(r['transformEvidencePassed'])

    def test_missing_fixture_start(self):
        r = audit([], FIXTURE, fixture_geometry(), {'rows': [{'start': [0, 0]}]})
        self.assertIn('fixture_start_membership_mismatch', r['issues'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trace', type=Path)
    p.add_argument('--fixture', type=Path)
    p.add_argument('--geometry', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if not a.trace or not a.out or bool(a.fixture) == bool(a.geometry):
        p.error('--trace, --out and exactly one of --fixture or --geometry required')
    fixture = json.loads(a.fixture.read_text()) if a.fixture else None
    if fixture is not None and not fixture.get('fixtureEvidencePassed'):
        p.error('unqualified fixture receipt')
    g = fixture_geometry() if fixture is not None else json.loads(a.geometry.read_text())
    if fixture is None and g.get('sourceBlobId') != PIN:
        p.error('unqualified real asset geometry')
    with a.trace.open(encoding='utf-8') as f:
        report = audit(f, FIXTURE if fixture is not None else REAL, g, fixture)
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != 'rows'}, indent=2))
    return 0 if report['transformEvidencePassed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
