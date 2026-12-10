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
