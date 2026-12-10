"""Tests for smoke evidence classification and no-touch preflight."""
import tempfile
from pathlib import Path
import unittest
import run_lostcities_diagnostic_smoke as smoke

def trace(x,z,normal=True,observations=1):
    return f'ID_NATIVE_WRITE_TRACE Summary[origin=Chunk[x={x}, z={z}], returnedNormally={str(normal).lower()}, observations={observations}]'

class SmokeTests(unittest.TestCase):
    def test_distinct_successful_nonempty_origins(self):
        traces=[trace(-1,0),trace(-1,0),trace(0,0),trace(1,0,False),trace(2,0,True,0)]
        self.assertEqual(smoke.trace_metrics(traces),(4,4,2))

    def test_failed_and_empty_do_not_combine(self):
        self.assertEqual(smoke.trace_metrics([trace(0,0,False,2),trace(1,1,True,0)]),(1,1,0))

    def test_missing_coordinates_cannot_qualify(self):
        self.assertEqual(smoke.trace_metrics(['returnedNormally=true, observations=42']),(1,1,0))

    def coverage_line(self,i,rotation):
        return (f'ID_EXTERNAL_TEMPLATE_TRANSFORM dim=minecraft:overworld asset=id_fixture:marker_lot '
                f'start={i},0 target={i},0 origin={i*16},64,0 rotation={rotation} '
                f'bounds={i*16-2},64,0,{i*16+2},66,4 envelopeVerified=false')

    def test_fixture_coverage_waits_for_all_rotations_and_chunks(self):
        coverage=smoke.FixtureCoverage()
        commands=[]
        rotations=('NONE','CLOCKWISE_90','CLOCKWISE_180','COUNTERCLOCKWISE_90')
        for i,r in enumerate(rotations[:3]):coverage.observe(self.coverage_line(i,r))
        coverage.advance(commands.append,0)
        self.assertEqual(commands,[])
        coverage.observe(self.coverage_line(3,rotations[3]))
        coverage.advance(commands.append,0)
        self.assertEqual(coverage.selected,{(-1,0),(0,0),(1,0),(2,0),(3,0)})
        self.assertIn('forceload add -16 0',commands)
        self.assertFalse(coverage.complete)
        for x,z in sorted(coverage.selected):coverage.observe(f'[Server] ID_FIXTURE_LOADED_{x}_{z}')
        self.assertTrue(coverage.complete)
        self.assertEqual(coverage.receipt()['missingChunks'],[])

    def test_fixture_coverage_freezes_and_ignores_unknown_ack(self):
        coverage=smoke.FixtureCoverage()
        for i,r in enumerate(('NONE','CLOCKWISE_90','CLOCKWISE_180','COUNTERCLOCKWISE_90')):
            coverage.observe(self.coverage_line(i,r))
        coverage.advance(lambda s:None,0)
        selected=set(coverage.selected)
        coverage.observe(self.coverage_line(20,'NONE'))
        coverage.observe('[Server] ID_FIXTURE_LOADED_20_0')
        self.assertEqual(coverage.selected,selected)
        self.assertEqual(coverage.loaded,set())

    def test_fixture_coverage_rejects_budget_overflow(self):
        coverage=smoke.FixtureCoverage()
        coverage.max_chunks=1
        for i,r in enumerate(('NONE','CLOCKWISE_90','CLOCKWISE_180','COUNTERCLOCKWISE_90')):
            coverage.observe(self.coverage_line(i,r))
        coverage.advance(lambda s:self.fail('unexpected command'),0)
        self.assertIn('fixture chunk budget exceeded',coverage.issues)
        self.assertFalse(coverage.complete)

    def test_existing_world_is_untouched(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            server=base/'server'; server.mkdir()
            (server/'run.sh').touch()
            (server/'libraries').mkdir()
            (server/'world').mkdir()
            sentinel=server/'world'/'preserve.txt'; sentinel.write_text('preserve')
            output=base/'output'; output.mkdir()
            with self.assertRaisesRegex(ValueError,'fresh disposable server'):
                smoke.run(server,output,base/'not-needed.jar',base/'evidence')
            self.assertEqual(sentinel.read_text(),'preserve')
            self.assertFalse((base/'evidence').exists())

if __name__=='__main__':
    unittest.main()
