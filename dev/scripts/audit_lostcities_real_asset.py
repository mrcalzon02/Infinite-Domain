#!/usr/bin/env python3
"""Audit sparse original template geometry without loading or changing a world."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import unittest

from audit_saved_spawner_integrity import NBT

PIN = 'feecb8a42385ffac39323e1b652c4a6635ff09d0'
AIR = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
SPECIAL = {'minecraft:structure_void', 'minecraft:jigsaw', 'minecraft:structure_block'}


def inspect(root, registered=None):
    size = root['size']
    if len(size) != 3 or any(type(v) is not int or not 0 < v <= 512 for v in size):
        raise ValueError('invalid template dimensions')
    if 'palettes' in root or 'palette' not in root:
        raise ValueError('multiple or missing palettes are not qualified')
    palette = root['palette']
    if not palette:
        raise ValueError('empty palette')
    names = [state['Name'] for state in palette]
    if any(not isinstance(n, str) or ':' not in n for n in names):
        raise ValueError('invalid block ID')
    cells = {}
    counts = Counter()
    namespaces = Counter()
    block_entities = Counter()
    for row in root['blocks']:
        pos = tuple(row['pos'])
        index = row['state']
        if (len(pos) != 3 or any(type(v) is not int or not 0 <= v < size[i]
                                for i, v in enumerate(pos)) or pos in cells):
            raise ValueError('invalid or duplicate template position')
        if type(index) is not int or not 0 <= index < len(palette):
            raise ValueError('invalid palette index')
        name = names[index]
        role = 'explicitAir' if name in AIR else 'special' if name in SPECIAL else 'material'
        counts[role] += 1
        namespaces[name.split(':', 1)[0]] += 1
        cells[pos] = {'pos': list(pos), 'state': palette[index], 'role': role}
        if 'nbt' in row:
            block_entities[row['nbt'].get('id', '<missing>')] += 1
    volume = size[0] * size[1] * size[2]
    counts['omitted'] = volume - len(cells)
    counts['explicit'] = len(cells)
    required = sorted(set(names))
    missing = None if registered is None else sorted(set(required) - set(registered))
    return {'size': size, 'volume': volume, 'paletteStates': len(palette),
            'counts': dict(counts), 'namespaceEntries': dict(sorted(namespaces.items())),
            'requiredBlockIds': required, 'missingBlockIds': missing,
            'registryIdsCovered': missing == [], 'blockEntities': dict(block_entities),
            'entities': len(root.get('entities', [])),
            'cells': [cells[pos] for pos in sorted(cells)], 'placementAuthorized': False,
            'limitations': ['Material is not a certified collision shape or ownership claim.',
                            'Explicit air is a potential write; omitted cells are not explicit air.',
                            'Registry ID coverage does not validate properties, block entities or callbacks.']}


def read_template(path):
    data = path.read_bytes()
    if hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() != PIN:
        raise ValueError('pinned original asset hash mismatch')
    with gzip.GzipFile(fileobj=__import__('io').BytesIO(data)) as stream:
        raw = stream.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError('template exceeds decode budget')
    return NBT(raw).root()


class Tests(unittest.TestCase):
    def fixture(self):
        return {'size': [3, 2, 2], 'palette': [{'Name': 'minecraft:air'},
                {'Name': 'tfmg:steel_block'}, {'Name': 'minecraft:structure_void'}],
                'blocks': [{'pos': [0, 0, 0], 'state': 0},
                           {'pos': [1, 0, 0], 'state': 1},
                           {'pos': [2, 1, 1], 'state': 2}]}

    def test_sparse(self):
        r = inspect(self.fixture())
        self.assertEqual(r['counts'], {'explicitAir': 1, 'material': 1, 'special': 1,
                                       'omitted': 9, 'explicit': 3})
        self.assertIsNone(r['missingBlockIds'])
        self.assertFalse(r['registryIdsCovered'])

    def test_registry(self):
        r = inspect(self.fixture(), ['minecraft:air', 'minecraft:structure_void'])
        self.assertEqual(r['missingBlockIds'], ['tfmg:steel_block'])
        r = inspect(self.fixture(), r['requiredBlockIds'])
        self.assertTrue(r['registryIdsCovered'])
        self.assertFalse(r['placementAuthorized'])

    def test_duplicate(self):
        r = self.fixture(); r['blocks'].append(r['blocks'][0])
        with self.assertRaises(ValueError): inspect(r)

    def test_bounds(self):
        r = self.fixture(); r['blocks'][0]['pos'] = [-1, 0, 0]
        with self.assertRaises(ValueError): inspect(r)

    def test_palette_index(self):
        r = self.fixture(); r['blocks'][0]['state'] = -1
        with self.assertRaises(ValueError): inspect(r)

    def test_multiple_palettes(self):
        r = self.fixture(); r['palettes'] = [r['palette']]
        with self.assertRaises(ValueError): inspect(r)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--template', type=Path)
    p.add_argument('--registry', type=Path, help='JSON list of actual runtime block IDs')
    p.add_argument('--out', type=Path)
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if a.template is None or a.out is None:
        p.error('--template and --out required')
    registered = json.loads(a.registry.read_text()) if a.registry else None
    if a.registry and (not isinstance(registered, list) or not all(isinstance(x, str) for x in registered)):
        p.error('registry must be a JSON list of block IDs')
    result = inspect(read_template(a.template), registered)
    result['sourceBlobId'] = PIN
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != 'cells'}, indent=2))
    return 2 if a.registry and not result['registryIdsCovered'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
