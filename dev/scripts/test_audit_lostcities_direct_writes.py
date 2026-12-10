import unittest
from audit_lostcities_direct_writes import audit

def summary(n=1,dropped=0,failures=0):
    return f'ID_NATIVE_DIRECT_SUMMARY origin=-1,0 recorded={n} dropped={dropped} readFailures={failures}'
def sample(accepted='true',outside='true',readable='true',changed='true',match='true'):
    return f'ID_NATIVE_DIRECT_SAMPLE origin=-1,0 pos=0,64,0 path=vine accepted={accepted} outside={outside} readable={readable} changed={changed} requestedMatch={match}'
def delta(n=1):
    return f'ID_NATIVE_SECTION_DELTA origin=-1,0 minBuildY=-64 cells=98304 changed=2 covered=2 unobserved=0 observedNoNetChange=0 outside={n} localBounds=0,0,0,15,15,15'

class DirectAuditTests(unittest.TestCase):
    def test_cross_chunk_observed_and_changed(self):
        r=audit([summary(),sample(),delta()])
        self.assertTrue(r['directEvidencePassed'])
        self.assertTrue(r['allAcceptedOutsideObservationsReconciled'])
        self.assertEqual(r['counts']['changedOutside'],1)
        self.assertFalse(r['placementAuthorized'])
    def test_rejected_is_not_accepted(self):
        r=audit([summary(),sample(accepted='false',changed='false',match='false'),delta(0)])
        self.assertEqual(r['counts']['rejectedOutside'],1)
        self.assertFalse(r['directEvidencePassed'])
    def test_gap_is_explicit(self):
        r=audit([summary(),sample(),delta(2)])
        self.assertEqual(r['counts']['outsideSnapshotUnreconciled'],1)
        self.assertFalse(r['allAcceptedOutsideObservationsReconciled'])
    def test_invalid_coordinates_and_missing_scope(self):
        for lines in ([summary(),sample(outside='false'),delta()],[sample(),delta()],
                      [summary(),sample()],[summary(2),sample(),delta()],[summary(),sample(),delta(0)]):
            self.assertTrue(audit(lines)['issues'])
            self.assertFalse(audit(lines)['directEvidencePassed'])
    def test_read_failure_or_truncation(self):
        for row in (summary(dropped=1),summary(failures=1)):
            self.assertFalse(audit([row,sample(),delta()])['directEvidencePassed'])
    def test_noop_and_request_mismatch(self):
        r=audit([summary(),sample(changed='false',match='false'),delta()])
        self.assertEqual(r['counts']['changedOutside'],0)
        self.assertEqual(r['counts']['acceptedOutsideRequestedMismatch'],1)
if __name__=='__main__':unittest.main()
