import unittest
from audit_lostcities_external_fixture import footprints,audit,requested
from create_lostcities_external_fixture import MARKER
def record(x,z,bounds,decision='UNKNOWN'):
    return f'ID_EXTERNAL_STRUCTURE_SHADOW dim=minecraft:overworld asset=id_fixture:marker_lot start={x},{z} target={x},{z} pieces=1 bounds={bounds} decision={decision} reason=incomplete_coverage conflicts=0 envelopeVerified=false'
class FixtureAuditTests(unittest.TestCase):
    def test_saved_markers_and_negative_chunk(self):
        s,i=footprints([record(-1,0,'-5,0,0,-1,2,4'),record(0,0,'0,0,0,4,2,4')])
        self.assertEqual(requested(s),{(-1,0),(0,0)})
        def loader(x,z):return {'xPos':x,'zPos':z,'Status':'minecraft:full','sections':[{'Y':0,'block_states':{'palette':[{'Name':MARKER}]}}]},None
        r=audit(s,i,loader)
        self.assertTrue(r['fixtureEvidencePassed'])
        self.assertEqual(r['counts']['marker'],150)
        self.assertEqual(r['counts']['intactStarts'],2)
    def test_unavailable_not_air(self):
        s,i=footprints([record(0,0,'0,0,0,4,2,4')])
        r=audit(s,i,lambda x,z:(None,'missing'))
        self.assertEqual(r['counts']['unavailable'],75)
        self.assertFalse(r['fixtureEvidencePassed'])
    def test_invalid_geometry(self):
        s,i=footprints([record(0,0,'0,0,0,3,2,4')])
        self.assertTrue(i);self.assertFalse(s)
if __name__=='__main__':unittest.main()
