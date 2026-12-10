import unittest
from audit_lostcities_live_conflicts import audit
def probe(n=1,decision='CONFLICT',world='abc'):
    return f'ID_LIVE_CONFLICT_PROBE world={world} dim=minecraft:overworld chunk=-1,0 columns={n} decision={decision}'
class LiveTests(unittest.TestCase):
    def test_known_claims(self):
        r=audit([probe(),probe(3)])
        self.assertTrue(r['liveConflictEvidencePassed'])
        self.assertEqual(r['counts']['CONFLICT'],2)
        self.assertFalse(r['placementAuthorized'])
    def test_reset(self):
        r=audit([probe(3),'ID_LIVE_CONFLICT_RESET sessions=1',probe(1,world='def')])
        self.assertTrue(r['liveConflictEvidencePassed'])
        self.assertEqual(r['counts']['distinctSessions'],2)
        self.assertEqual(r['counts']['closedSessionsReported'],1)
    def test_invalid(self):
        for rows in ([probe(decision='ALLOW')],[probe(decision='UNKNOWN')],[probe(3),probe(2)],
                     [probe(16385)],['ID_LIVE_CONFLICT_PROBE invalid'],[probe(),'Live conflict evidence failed']):
            self.assertFalse(audit(rows)['liveConflictEvidencePassed'])
    def test_empty(self):self.assertFalse(audit([])['liveConflictEvidencePassed'])
if __name__=='__main__':unittest.main()
