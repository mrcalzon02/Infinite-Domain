#!/usr/bin/env python3
"""Stage a pinned, unchanged pack template for disposable Lost Cities experiments."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

ASSET = 'infinite_domain:wasteland/radio_mast'
SOURCE = 'kubejs/data/infinite_domain'
FILES = {
    'structure/wasteland/radio_mast.nbt': 'feecb8a42385ffac39323e1b652c4a6635ff09d0',
    'worldgen/structure/wasteland/radio_mast.json': '15797d9b81ceb8f89b194e5e7de6c2d63f611eb7',
    'worldgen/template_pool/wasteland/radio_mast.json': '23d77b56b51a3c9331916f542638596aeee76f8b',
}


def blob_id(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def stage(repo, world, pins=FILES):
    # Read and validate all source inputs before creating any output.
    repo, world = repo.resolve(), world.resolve()
    if world == repo or repo in world.parents:
        raise ValueError('disposable world must be outside repository')
    source = repo / SOURCE
    inputs = {name: (source / name).read_bytes() for name in FILES}
    for name, data in inputs.items():
        if blob_id(data) != pins[name]:
            raise ValueError(f'asset drift: {name}')
    template, definition, pool = FILES
    structure = json.loads(inputs[definition])
    if (structure.get('biomes') != '#infinite_domain:disabled_primitive_wasteland_settlements'
            or structure.get('start_pool') != ASSET or structure.get('size') != 1):
        raise ValueError('unexpected source registration')
    # Only disposable registration is changed. Preserve terrain adaptation and pool.
    structure['biomes'] = '#minecraft:is_overworld'
    output = dict(inputs)
    output[definition] = json.dumps(structure, indent=2).encode() + b'\n'
    output['worldgen/structure_set/wasteland/radio_mast_diagnostic.json'] = json.dumps({
        'structures': [{'structure': ASSET, 'weight': 1}],
        'placement': {'type': 'minecraft:random_spread', 'spacing': 3,
                      'separation': 1, 'salt': 743219}}, indent=2).encode() + b'\n'
    world.mkdir(exist_ok=False)
    root = world / 'datapacks' / 'id-real-asset-diagnostic'
    root.mkdir(parents=True, exist_ok=False)
    with (root / 'pack.mcmeta').open('x') as f:
        json.dump({'pack': {'pack_format': 48, 'description': 'Disposable real asset diagnostic'}}, f)
    for name, data in output.items():
        target = root / 'data/infinite_domain' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(data)
    return {'asset': ASSET, 'sourceBlobIds': {name: blob_id(data) for name, data in inputs.items()},
            'stagedSha256': {name: hashlib.sha256(data).hexdigest() for name, data in output.items()},
            'registrationChanges': ['overworld biome tag', 'isolated dense structure set'],
            'templateUnchanged': output[template] == inputs[template], 'placementAuthorized': False}


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / 'repo'
        self.world = Path(self.tmp.name) / 'world'
        self.inputs = dict(zip(FILES, [b'fixture-template', json.dumps({
            'biomes': '#infinite_domain:disabled_primitive_wasteland_settlements',
            'start_pool': ASSET, 'size': 1, 'terrain_adaptation': 'beard_box'}).encode(), b'{}']))
        for name, data in self.inputs.items():
            path = self.repo / SOURCE / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.pins = {name: blob_id(data) for name, data in self.inputs.items()}

    def test_unchanged_template_and_pool(self):
        result = stage(self.repo, self.world, self.pins)
        root = self.world / 'datapacks/id-real-asset-diagnostic/data/infinite_domain'
        template, definition, pool = FILES
        self.assertEqual((root / template).read_bytes(), self.inputs[template])
        self.assertEqual((root / pool).read_bytes(), self.inputs[pool])
        self.assertEqual(json.loads((root / definition).read_bytes())['terrain_adaptation'], 'beard_box')
        self.assertFalse(result['placementAuthorized'])

    def test_drift_no_output(self):
        with self.assertRaises(ValueError):
            stage(self.repo, self.world)
        self.assertFalse(self.world.exists())

    def test_existing_world_preserved(self):
        self.world.mkdir()
        marker = self.world / 'level.dat'
        marker.write_bytes(b'original')
        with self.assertRaises(FileExistsError):
            stage(self.repo, self.world, self.pins)
        self.assertEqual(marker.read_bytes(), b'original')
        self.assertFalse((self.world / 'datapacks').exists())

    def test_repository_output_rejected(self):
        with self.assertRaises(ValueError):
            stage(self.repo, self.repo / 'world', self.pins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path)
    parser.add_argument('--world', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if args.repo is None or args.world is None:
        parser.error('--repo and --world are required')
    print(json.dumps(stage(args.repo, args.world), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
