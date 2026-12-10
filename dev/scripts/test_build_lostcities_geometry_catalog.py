import unittest
from build_lostcities_geometry_catalog import build,probe
def fixture():
    lots={'lotEvidencePassed':True,'rows':[{'dimension':'minecraft:overworld','chunk':[-1,0],
        'flags':['building'],'plannedGround':64,'floors':2,'cellars':1},
        {'dimension':'minecraft:overworld','chunk':[0,0],'flags':[]}]}
    delta={'originDeltaEvidencePassed':True,'rows':[{'origin':[-1,0],'minBuildY':-64,'cells':98304,
        'absoluteBounds':[-16,40,0,-1,88,15],'unobserved':0},
        {'origin':[0,0],'minBuildY':-64,'cells':98304,'absoluteBounds':[0,63,0,15,64,15],'unobserved':0}]}
    direct={'directEvidencePassed':True,'rows':[{'origin':[-1,0],'position':[-17,70,0],'accepted':True,'readable':True,'changed':True}]}
    grid={'gridEvidencePassed':True,'rows':[{'dimension':'minecraft:overworld','lots':[{'chunkBounds':[3,0,4,0]}]}]}
    return lots,delta,direct,grid
class CatalogTests(unittest.TestCase):
    def test_nominal_escape_and_cross_chunk(self):
        r=build(*fixture())
        self.assertEqual(r['counts']['buildingNominalEscapes'],1)
        self.assertEqual(r['counts']['maxBelowNominal'],18)
        self.assertEqual(r['counts']['maxAboveNominal'],7)
        self.assertEqual(r['counts']['newCrossChunkReservations'],1)
        self.assertEqual(r['counts']['changedUnclassifiedLots'],1)
        self.assertEqual(r['counts']['reservedColumns'],5)
    def test_conflict_only_never_allow(self):
        r=build(*fixture())
        self.assertEqual(probe(r,[-17,0,0,-17,0,0])['decision'],'CONFLICT')
        self.assertEqual(probe(r,[64,100,0,64,100,0])['decision'],'CONFLICT')
        self.assertEqual(probe(r,[1000,0,0,1000,0,0])['decision'],'UNKNOWN')
        self.assertFalse(r['complete'])
        self.assertFalse(r['placementAuthorized'])
    def test_unqualified_and_mixed_height_rejected(self):
        l,d,w,g=fixture();w['directEvidencePassed']=False
        with self.assertRaises(ValueError):build(l,d,w,g)
        l,d,w,g=fixture();d['rows'][0]['minBuildY']=0
        with self.assertRaises(ValueError):build(l,d,w,g)
    def test_unknown_observation_never_clear(self):
        l,d,w,g=fixture();d['rows'][1]['absoluteBounds']=None
        r=build(l,d,w,g)
        self.assertEqual(probe(r,[0,64,0,15,70,15])['decision'],'UNKNOWN')
if __name__=='__main__':unittest.main()
