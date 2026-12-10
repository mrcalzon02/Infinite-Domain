import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from reconcile_lostcities_write_samples import reconcile, world_loader

def sample(x,y,z,before='minecraft:dirt',after='minecraft:stone'):
    return f'ID_NATIVE_WRITE_SAMPLE dim=minecraft:overworld origin={x//16},{z//16} pos={x},{y},{z} before={before} after={after}'

def chunk(x,z,block='minecraft:stone',status='minecraft:full'):
    return {'xPos':x,'zPos':z,'Status':status,'sections':[{'Y':-1,'block_states':{'palette':[{'Name':block}]}}]}

class ReconcileTests(unittest.TestCase):
    def test_negative_coordinate_saved_match(self):
        r=reconcile([sample(-1,-1,-17)],lambda x,z:(chunk(x,z),None))
        self.assertEqual(r['counts'],{'matches_observed_after':1})
        self.assertFalse(r['placementAuthorized'])
        self.assertFalse(r['independentBlockDeltaVerified'])

    def test_missing_and_partial_are_not_clear(self):
        for loader,status in [(lambda x,z:(None,'missing'),'missing_or_unreadable_chunk'),
                              (lambda x,z:(chunk(x,z,status='minecraft:features'),None),'chunk_not_full'),
                              (lambda x,z:(chunk(x+1,z),None),'coordinate_mismatch')]:
            self.assertEqual(reconcile([sample(0,-1,0)],loader)['counts'],{status:1})

    def test_before_and_other_values(self):
        for block,status in [('minecraft:dirt','matches_observed_before'),('minecraft:air','different_saved_block')]:
            self.assertEqual(reconcile([sample(0,-1,0)],lambda x,z:(chunk(x,z,block),None))['counts'],{status:1})

    def test_duplicates_and_malformed(self):
        s=sample(0,-1,0)
        r=reconcile([s,s,'ID_NATIVE_WRITE_SAMPLE invalid'],lambda x,z:(chunk(x,z),None))
        self.assertEqual(r['counts'],{'ambiguous_repeated_position':1})
        self.assertEqual(r['malformedRecords'],1)
        self.assertFalse(r['hasCorroboratedSamples'])

    def test_packed_palette_coordinates(self):
        c=chunk(-1,-2)
        data=[0]*256
        # local x=15,z=15,y=15 maps to index 4095.
        data[255]=1<<60
        c['sections'][0]['block_states']={'palette':[{'Name':'minecraft:dirt'},{'Name':'minecraft:stone'}],'data':data}
        r=reconcile([sample(-1,-1,-17)],lambda x,z:(c,None))
        self.assertEqual(r['counts'],{'matches_observed_after':1})

    def test_region_loader_keeps_requested_chunks_only(self):
        with TemporaryDirectory() as temp:
            region=Path(temp)
            (region/'r.-1.-1.mca').touch()
            with patch('reconcile_lostcities_write_samples.region_chunks',return_value=iter([
                (1023,chunk(-1,-1),None),(1022,chunk(-2,-1),None)
            ])):
                get=world_loader(region,{(-1,-1)})
                self.assertEqual(get(-1,-1)[0]['xPos'],-1)
                self.assertEqual(get(-2,-1),(None,'chunk_missing'))

    def test_origin_mismatch_rejected(self):
        s=sample(0,-1,0).replace('origin=0,0','origin=1,0')
        self.assertEqual(reconcile([s],lambda x,z:(chunk(x,z),None))['malformedRecords'],1)

if __name__=='__main__':
    unittest.main()
