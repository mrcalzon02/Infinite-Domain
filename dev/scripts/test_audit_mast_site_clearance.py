import copy
from pathlib import Path
import unittest
from unittest.mock import patch

import audit_mast_site_clearance as m

ROOT = Path(__file__).resolve().parents[2]
AIR = {"Name": "minecraft:air"}
STONE = {"Name": "minecraft:stone"}
BRICK = {"Name": "minecraft:stone_bricks"}


class ClearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = m.inspect(m.read_template(ROOT / "kubejs/data/infinite_domain/structure/wasteland/radio_mast.nbt"))
        cls.report = m.read(ROOT / "dev/fixtures/lostcities/mast-no-adaptation-48699818479.json")
        cls.box = {"bounds": [-15, 70, -15, -1, 97, -1], "origin": [-15, 70, -15], "rotation": "NONE"}

    def test_full_anvil_readback_and_mismatched_manifest(self):
        import json
        import struct
        import tempfile
        import zlib
        from create_lostcities_external_fixture import compound, integer, ints, listing, tag, text
        from compare_real_mast_saved_worlds import DEFINITION, PROBE

        # A complete sector header and zlib-compressed NBT chunk exercise the real
        # region reader. A claimed mast in an all-air chunk must show all 480 losses.
        def section(y, name):
            return compound(integer("Y", y), tag(10, "block_states", compound(
                listing("palette", 10, [compound(text("Name", name))]))))
        box = {"start": [0, 0], "origin": [0, 64, 0], "rotation": "NONE", "bounds": [0, 64, 0, 14, 91, 14]}
        piece = compound(integer("PosX",0), integer("PosY",64), integer("PosZ",0),
                         text("rotation","NONE"), ints("BB",box["bounds"]),
                         tag(10,"pool_element",compound(text("location",m.ASSET))))
        start = compound(text("id",m.ASSET),listing("Children",10,[piece]))
        with tempfile.TemporaryDirectory() as tmp:
            runs = [Path(tmp)/name for name in ("baseline","treatment")]
            for i, run in enumerate(runs):
                region = run/"runtime"/m.WORLD/"region"
                region.mkdir(parents=True)
                starts = compound(tag(10,m.ASSET,start)) if i else compound()
                data = tag(10,"",compound(integer("xPos",0),integer("zPos",0),text("Status","minecraft:full"),
                           tag(10,"structures",compound(tag(10,"starts",starts))),
                           listing("sections",10,[section(3,"minecraft:stone"),section(4,"minecraft:air"),
                                                  section(5,"minecraft:air")])))
                payload = b"\x02" + zlib.compress(data)
                (region/"r.0.0.mca").write_bytes(struct.pack(">I",513).ljust(8192,b"\0") +
                    (struct.pack(">I",len(payload))+payload).ljust(4096,b"\0"))
                manifest = {"seed":"4","worldName":m.WORLD,"gitHead":"x","launcher":{},"mods":[],
                            "serverModPolicy":{},"suite":"smoke","variant":"baseline","plan":{"tiles":[]},
                            "runId":run.name,"configurationFingerprint":run.name,
                            "configurationFiles":[{"path":k,"sha256":run.name} for k in (DEFINITION,PROBE)]}
                receipt = {"status":"complete","seed":"4","completedChunks":1,"plannedChunks":1,
                           "acceptance":{"loadedMods":{"lostcities":True}},"runId":run.name,
                           "configurationFingerprint":run.name}
                (run/"manifest.json").write_text(json.dumps(manifest))
                (run/"result.json").write_text(json.dumps(receipt))
            report = dict(self.report, starts=[box], outsideWriteSamples=[], mostCommonTransitions=[],
                          baselineRun="baseline", treatmentRun="treatment", counts={})
            result = m.full(report, self.geo, *runs)
            self.assertIn("material:idMismatch (480)", m.inspection_list(result))
            self.assertEqual(result["baselineScreens"], {"no_flags":1})
            self.assertEqual(result["savedFlags"], {"material:idMismatch":480,
                             "barrel:entityMismatch":1,"spawner:entityMismatch":1})
            self.assertFalse(result["placementAuthorized"])
            receipt["configurationFingerprint"] = "drift"
            (runs[1]/"result.json").write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError,"identity"):
                m.full(report, self.geo, *runs)

    def test_neighbor_search_reserves_original_and_proposed_lots(self):
        def site(x,z):
            return {"start":[x,z], "bounds":[16*x,70,16*z,16*x+14,97,16*z+14],
                    "rotation":"CLOCKWISE_90", "rotationReview":{"unflaggedRotations":[]}}
        a,b,c = site(0,0), site(0,-1), site(1,1)
        b["rotationReview"]["unflaggedRotations"] = ["NONE"]
        m.nearby_review([c,b,a],self.geo,lambda p: STONE if p[1]<70 else AIR)
        self.assertEqual(a["nearbyReview"][0]["status"], "reserved")
        self.assertEqual(a["nearbyReview"][1]["rotation"], "CLOCKWISE_90")
        self.assertEqual(c["nearbyReview"][0]["status"], "reserved")
        self.assertEqual(c["nearbyReview"][1]["status"], "inspection_only")
        self.assertNotIn("nearbyReview", b)

    def test_unknown_neighbors_never_proposed(self):
        site = dict(self.box,start=[-1,-1],rotationReview={"unflaggedRotations":[]})
        m.nearby_review([site],self.geo,lambda p: None)
        self.assertEqual([r["status"] for r in site["nearbyReview"]], ["incomplete"]*4)

    def test_real_archive(self):
        result = m.archived(self.report, self.geo)
        self.assertEqual(len(result["sites"]), 24)
        self.assertEqual(result["unsampledOutsideDifferences"], 8)
        self.assertEqual(result["builtIdChangeLowerBounds"], {"material": 324, "explicitAir": 46, "omitted": 11})
        self.assertEqual(result["sites"][0]["landmarks"]["door"], [999, 123, 1155])
        self.assertEqual(result["sites"][0]["samples"]["builtToAir"], 10)
        self.assertEqual(sum(r["samples"]["builtToAir"] for r in result["sites"]), 12)
        self.assertFalse(result["placementAuthorized"])
        self.assertNotIn("savedFlags", result)
        self.assertIn("999 123 1155", m.inspection_list(result))
        self.assertNotIn("Saved-world inspection", m.inspection_list(result))

    def test_duplicate_samples_or_misleading_baseline_refused(self):
        for key in ("outsideWriteSamples", "mostCommonTransitions", "starts"):
            r = copy.deepcopy(self.report)
            r[key].append(r[key][0])
            with self.assertRaises(ValueError):
                m.archived(r, self.geo)
        with self.assertRaises(ValueError):
            m.archived(dict(self.report, comparisonMode="ignore-air-vs-no-adaptation"), self.geo)

    def test_rotate_in_original_lot(self):
        conflict = m.position(self.box, m.MARKERS["inside"])
        def lookup(p):
            if p == conflict:
                return BRICK
            return STONE if p[1] < 70 else AIR
        result = m.rotation_review(self.box, self.geo, lookup)
        self.assertNotIn("NONE", result["unflaggedRotations"])
        self.assertTrue(result["unflaggedRotations"])
        self.assertEqual(result["options"][0]["counts"], {"roomAir:built": 1})
        for r in result["options"]:
            self.assertEqual(m.projected_bounds(self.geo["size"], r["origin"], r["rotation"]),
                             tuple(self.box["bounds"]))

    def test_foundation_collision_cannot_be_rotated_away(self):
        def lookup(p):
            if p == (-8, 70, -8):
                return BRICK
            return STONE if p[1] < 70 else AIR
        result = m.rotation_review(self.box, self.geo, lookup)
        self.assertEqual(result["unflaggedRotations"], [])
        for option in result["options"]:
            self.assertEqual(option["counts"]["material:built"], 1)

    def test_support_and_missing_sections(self):
        result = m.screen(self.box, self.geo, lambda _: None)
        self.assertEqual(result["screen"], "incomplete")
        self.assertEqual(result["counts"], {"material:unknown":480, "roomAir:unknown":32,
                                            "towerAir:unknown":64, "support:unknown":169, "approach:unknown":6})
        self.assertEqual(m.screen(self.box, self.geo, lambda _: AIR)["counts"], {"support:supportReview":169})

    def test_rotated_properties_and_persisted_entities(self):
        for rotation in m.ROTATIONS:
            box = dict(self.box, rotation=rotation)
            states = {m.position(box, c["pos"]): copy.deepcopy(c["state"]) for c in self.geo["cells"]}
            for key in ("door", "doorTop"):
                states[m.position(box, m.MARKERS[key])]["Properties"]["facing"] = m.FACING[rotation]
            entities = []
            for key, name in (("spawner","minecraft:mob_spawner"),("barrel","minecraft:barrel")):
                x,y,z = m.position(box,m.MARKERS[key])
                entities.append(dict(x=x,y=y,z=z,id=name,SpawnData={"entity":{"id":"minecraft:zombie"}}))
            def loader(*args):
                return {"block_entities": entities}, None
            with patch.object(m, "saved", side_effect=lambda _, p: states.get(p, AIR)):
                self.assertEqual(m.saved_checks(box,self.geo,loader)["counts"], {})
                states[m.position(box,m.MARKERS["outside"])] = BRICK
                states[m.position(box,m.MARKERS["door"])]["Properties"]["facing"] = "invalid"
                entities.pop()
                entities[0]["SpawnData"] = {}
                flags = m.saved_checks(box,self.geo,loader)["counts"]
                self.assertEqual(flags, {"minecraft:iron_door:property:facing":1,"barrel:entityMismatch":1,
                                         "spawner:spawnDataMismatch":1,"approach:nonAir":1})


if __name__ == "__main__":
    unittest.main()
