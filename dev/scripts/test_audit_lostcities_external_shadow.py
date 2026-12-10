import unittest
from audit_lostcities_external_shadow import audit
CAT={'catalogQualified':True,'complete':False,'dimension':'minecraft:overworld',
     'claims':[{'id':'native-column:-1,0','bounds':[-16,-64,0,-1,319,15]}]}
def record(asset='minecraft:mineshaft',bounds='-20,20,0,-5,40,10',decision='UNKNOWN',conflicts=0,verified='false'):
    return f'ID_EXTERNAL_STRUCTURE_SHADOW dim=minecraft:overworld asset={asset} start=-2,0 target=-1,0 pieces=3 bounds={bounds} decision={decision} reason=incomplete_coverage conflicts={conflicts} envelopeVerified={verified}'
class ExternalTests(unittest.TestCase):
    def test_live_unknown_retrospective_conflict(self):
        r=audit([record()],CAT)
        self.assertTrue(r['externalShadowPassed'])
        self.assertEqual(r['counts']['live_UNKNOWN_retrospective_CONFLICT'],1)
        self.assertFalse(r['placementAuthorized'])
    def test_repeated_start_and_multiple_assets(self):
        r=audit([record(),record(),record('minecraft:village_plains')],CAT)
        self.assertEqual(r['counts']['observations'],3)
        self.assertEqual(r['counts']['uniqueStarts'],2)
        self.assertEqual(r['counts']['distinctAssets'],2)
    def test_known_and_unknown(self):
        r=audit([record(decision='CONFLICT',conflicts=1),record(bounds='0,20,0,5,40,5')],CAT)
        self.assertEqual(r['counts']['live_CONFLICT_retrospective_CONFLICT'],1)
        self.assertEqual(r['counts']['live_UNKNOWN_retrospective_UNKNOWN'],1)
    def test_reject_admission_and_malformed(self):
        for s in (record(decision='ALLOW'),record(verified='true'),record(decision='CONFLICT'),
                  record(bounds='5,0,0,0,1,1'),'ID_EXTERNAL_STRUCTURE_SHADOW invalid'):
            self.assertFalse(audit([s],CAT)['externalShadowPassed'])
        self.assertFalse(audit([],CAT)['externalShadowPassed'])
if __name__=='__main__':unittest.main()
