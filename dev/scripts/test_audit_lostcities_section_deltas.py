import unittest
from audit_lostcities_section_deltas import audit

def row(x,changed=2,covered=1,unobserved=1,bounds='0,0,0,15,15,15'):
    return f'ID_NATIVE_SECTION_DELTA origin={x},-2 minBuildY=-64 cells=4096 changed={changed} covered={covered} unobserved={unobserved} observedNoNetChange=3 outside=1 localBounds={bounds}'

class SectionDeltaAuditTests(unittest.TestCase):
    def test_valid_gap_and_negative_world_bounds(self):
        r=audit([row(x) for x in range(-2,2)])
        self.assertTrue(r['originDeltaEvidencePassed'])
        self.assertFalse(r['allObservedOriginDeltasCovered'])
        self.assertEqual(r['counts']['unobserved'],4)
        self.assertEqual(r['rows'][0]['absoluteBounds'],[-32,-64,-32,-17,-49,-17])
        self.assertFalse(r['placementAuthorized'])
    def test_full_coordinate_coverage_is_not_authorization(self):
        r=audit([row(x,2,2,0) for x in range(4)])
        self.assertTrue(r['allObservedOriginDeltasCovered'])
        self.assertFalse(r['placementAuthorized'])
    def test_duplicate_and_invalid_rejected(self):
        for lines in ([row(0),row(0)],[row(0,2,2,1)],[row(0,bounds='0,0,0,16,15,15')],
                      ['ID_NATIVE_SECTION_DELTA invalid'],[row(0,2,1,1,'0,0,0,0,0,0')]):
            self.assertTrue(audit(lines)['issues'])
            self.assertFalse(audit(lines)['originDeltaEvidencePassed'])
    def test_empty_bounds(self):
        r=audit([row(0,0,0,0,'-1,-1,-1,-1,-1,-1')])
        self.assertEqual(r['issues'],[])
        self.assertIsNone(r['rows'][0]['absoluteBounds'])
        self.assertFalse(r['originDeltaEvidencePassed'])
if __name__=='__main__':unittest.main()
