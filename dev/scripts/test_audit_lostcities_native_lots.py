import unittest
from audit_lostcities_native_lots import audit

def lot(chunk='-1,0',building='true',asset='lostcities:house',multi='none',offset='0,0',size='0,0',road='NONE'):
    return f'ID_NATIVE_LOT dim=minecraft:overworld chunk={chunk} city=true building={building} asset={asset} multi={multi} offset={offset} size={size} ground=70 floors=3 cellars=1 road={road} street=false highway=-1,-1 bridgeCandidate=false corridorCandidate=false railDungeonCandidate=false'
def rail(chunk='-1,0',kind='NONE'):
    return f'ID_NATIVE_RAIL dim=minecraft:overworld chunk={chunk} type={kind} level=0'
class LotsTests(unittest.TestCase):
    def test_single_and_transport(self):
        r=audit([lot(),rail(kind='RAILS')],{})
        self.assertTrue(r['lotEvidencePassed'])
        self.assertEqual(r['counts']['singleBuildings'],1)
        self.assertEqual(r['counts']['rail'],1)
        self.assertFalse(r['placementAuthorized'])
    def test_multi_rectangle(self):
        p={'rows':[{'dimension':'minecraft:overworld','lots':[{'asset':'lostcities:test','chunkBounds':[-2,0,-1,1]}]}]}
        r=audit([lot(multi='lostcities:test',offset='1,0',size='2,2'),rail()],p)
        self.assertEqual(r['counts']['grid_matched'],1)
    def test_unclassified_not_clear(self):
        r=audit([lot(building='false',asset='none')],{})
        self.assertEqual(r['counts']['unclassified'],1)
        self.assertEqual(r['counts']['railUnknown'],1)
        self.assertFalse(r['rows'][0]['clearanceCertified'])
    def test_conflicting_or_invalid(self):
        for lines in ([lot(),lot(asset='lostcities:other'),rail()],[lot(building='false'),rail()],
                      [lot(multi='lostcities:a',offset='2,0',size='2,2'),rail()],[rail()]):
            self.assertFalse(audit(lines,{})['lotEvidencePassed'])
if __name__=='__main__':unittest.main()
