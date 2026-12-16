import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import compare_real_mast_saved_worlds as m


AIR={"Name":"minecraft:air"}
STONE={"Name":"minecraft:stone"}
GLASS={"Name":"minecraft:glass_pane","Properties":{"north":"true"}}
GLASS_CHANGED={"Name":"minecraft:glass_pane","Properties":{"north":"false"}}


class ThreeWayTests(unittest.TestCase):
    def test_exact_state_classes(self):
        for args,expected in [
            ((AIR,AIR,AIR),"unchanged"),
            ((STONE,AIR,AIR),"persistent_difference"),
            ((STONE,AIR,STONE),"restored_baseline"),
            ((STONE,STONE,AIR),"new_difference"),
            ((STONE,AIR,GLASS),"different_from_both"),
            ((GLASS,GLASS_CHANGED,GLASS),"restored_baseline"),
            ((AIR,None,AIR),"unavailable"),
        ]:
            with self.subTest(args=args):self.assertEqual(m.three_way_outcome(*args),expected)

    def test_native_transform_rejects_wrong_chunk(self):
        with self.assertRaisesRegex(ValueError,"coordinate mismatch"):
            m.native_transform(lambda *_:({"Status":"minecraft:full","xPos":8,"zPos":0},None),0,0)

    def test_three_way_uses_only_matched_transforms_and_reports_air_occupancy(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs=[Path(tmp)/name for name in ("baseline","reference","treatment")]
            common={"seed":1,"worldName":m.WORLD,"gitHead":"x","launcher":{},"mods":[],
                    "serverModPolicy":{},"suite":"smoke","variant":"baseline","plan":{"tiles":[]}}
            config_sets=[{}, {m.DEFINITION:"d",m.PROBE:"p"},
                         {m.DEFINITION:"d",m.PROBE:"p",m.POOL:"x",m.PROCESSOR:"y"}]
            for run,files in zip(runs,config_sets):
                (run/"runtime"/m.WORLD/"region").mkdir(parents=True)
                manifest={**common,"runId":run.name,"configurationFiles":
                          [{"path":p,"sha256":sha} for p,sha in files.items()]}
                (run/"manifest.json").write_text(json.dumps(manifest))
                (run/"result.json").write_text(json.dumps({"status":"complete","completedChunks":1,
                    "plannedChunks":1,"acceptance":{"loadedMods":{"lostcities":True}}}))
            def loader(region,chunks):
                name=region.parents[2].name
                def get(cx,cz):
                    if name=="baseline" or (name=="reference" and cx==2):return None,"missing"
                    x=cx*16
                    chunk={"Status":"minecraft:full","xPos":cx,"zPos":cz,"structures":{"starts":{
                        m.ASSET:{"id":m.ASSET,"Children":[{"PosX":x,"PosY":0,"PosZ":0,
                            "BB":[x,0,0,x+1,0,0],"rotation":"NONE","pool_element":{"location":m.ASSET}}]}}}}
                    return chunk,None
                get.name=name
                return get
            def states(get,pos):
                if pos==(0,0,0):return AIR if get.name=="reference" else STONE
                if pos==(1,0,0):return GLASS if get.name=="treatment" else AIR
                return None if pos==(-2,-2,-2) and get.name=="baseline" else AIR
            def project(geo,origin,rotation,bounds):
                return [{"pos":origin,"role":"explicitAir"},{"pos":[origin[0]+1,0,0],"role":"material"}]
            placement={"asset":m.ASSET,"actualPlacementPassed":True,
                       "rows":[{"start":[0,0],"status":"intact","rotation":"NONE"},
                               {"start":[2,0],"status":"intact","rotation":"NONE"}]}
            with patch.object(m,"world_loader",side_effect=loader),patch.object(m,"saved",side_effect=states),patch.object(m,"read_template"),patch.object(m,"inspect"),patch.object(m,"project",side_effect=project):
                result=m.compare(runs[0],runs[2],Path(tmp)/"asset",placement,"ignore-air-vs-no-mast",runs[1])
            t=result["threeWayMatchedTransforms"]
            self.assertEqual(result["candidatePositions"],300)
            self.assertEqual(t["candidatePositions"],150)
            self.assertEqual(t["matchedStarts"],[[0,0]])
            self.assertEqual(t["unpairedTreatmentStarts"],[{"start":[2,0],"reason":"reference_start_missing"}])
            self.assertEqual(t["counts"]["explicitAir:restored_baseline"],1)
            self.assertEqual(t["counts"]["material:new_difference"],1)
            self.assertEqual(t["counts"]["halo:unavailable"],1)
            self.assertEqual(sum(t["counts"].values()),150)
            self.assertEqual(t["explicitAirOccupancy"]["restoredBaselineSolidFromPriorAir"],1)
            self.assertEqual(t["explicitAirOccupancy"]["newlyNonAirComparedWithPrior"],1)
            self.assertFalse(result["placementAuthorized"])


if __name__=="__main__":unittest.main()
