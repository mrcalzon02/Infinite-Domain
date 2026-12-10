import gzip
import json
from pathlib import Path
import tempfile
import unittest
from create_lostcities_external_fixture import create,template,MARKER,SIZE,ACCENTS,marker_at
from audit_saved_spawner_integrity import NBT
class FixtureTests(unittest.TestCase):
    def test_template_geometry(self):
        n=NBT(gzip.decompress(template())).root()
        self.assertEqual(n['size'],list(SIZE))
        self.assertEqual(n['palette'][0]['Name'],MARKER)
        self.assertEqual(len(n['blocks']),75)
        self.assertEqual(len({tuple(b['pos']) for b in n['blocks']}),75)
        self.assertEqual(n['entities'],[])
        decoded={tuple(b['pos']):n['palette'][b['state']]['Name'] for b in n['blocks']}
        self.assertEqual({p:v for p,v in decoded.items() if v!=MARKER},ACCENTS)
        self.assertTrue(all(v==marker_at(p) for p,v in decoded.items()))
    def test_exclusive_world_and_registry_paths(self):
        with tempfile.TemporaryDirectory() as td:
            world=Path(td)/'fixture'
            root=create(world)
            self.assertEqual(json.loads((root/'pack.mcmeta').read_text())['pack']['pack_format'],48)
            self.assertTrue((root/'data/id_fixture/structure/marker_lot.nbt').is_file())
            definition=json.loads((root/'data/id_fixture/worldgen/structure/marker_lot.json').read_text())
            self.assertEqual(definition['size'],1)
            self.assertEqual(definition['terrain_adaptation'],'none')
            self.assertTrue((root/'data/id_fixture/worldgen/structure_set/marker_lots.json').is_file())
            with self.assertRaises(FileExistsError):create(world)
if __name__=='__main__':unittest.main()
