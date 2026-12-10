import copy
import unittest
import audit_lostcities_call_sites as audit

def method(name, descriptor, targets):
    rows = [f'  private void {name}();', f'    descriptor: {descriptor}', '    Code:']
    for i, (owner, target, desc) in enumerate(targets):
        prefix = owner + '.' if owner else ''
        rows.append(f'       {i*5}: invokevirtual #42 // Method {prefix}{target}:{desc or "()V"}')
    return '\n'.join(rows)

def fixture():
    a = audit
    definitions = {
        a.MULTI: method('calculateBuildings', a.PLAN_DESC,
                        [('', 'canPlaceBuilding', '()Z'), ('', 'placeBuilding', '()V')]),
        a.TERRAIN: method('generate', a.GEN_DESC,
                          [('', 'doCityChunk', None), ('', 'doNormalChunk', None),
                           ('', 'generateDebris', None), (a.DRIVER, 'actuallyGenerate', a.FLUSH_DESC),
                           (a.FIXER, 'fix', a.FIX_DESC)]),
        a.FIXER: method('fix', a.FIX_DESC,
                        [('', 'generateVines', None), ('', 'executePostTodo', None)]) + '\n' +
                 method('createVineStrip', a.VINE_DESC,
                        [(a.LEVEL, 'setBlock', a.DIRECT_WRITE_DESC)] * 2),
        a.CACHE: method('generate', a.CACHE_DESC,
                        [(a.BULK, 'getSection', a.GET_SECTION_DESC), (a.SECTION, 'setBlockState', a.SECTION_WRITE_DESC)]),
        a.DRIVER: method('updateAdjacent', a.ADJACENT_DESC,
                         [(a.LEVEL, 'setBlock', a.DIRECT_WRITE_DESC)]),
    }
    return {'sha256': a.PIN, 'inspectionComplete': True,
            'targets': [{'class': k.replace('/', '.'), 'status': 'inspected', 'disassembly': v}
                        for k, v in definitions.items()]}

class CallSiteTests(unittest.TestCase):
    def test_complete(self):
        result = audit.evaluate(fixture())
        self.assertTrue(result['callSitesVerified'])
        self.assertFalse(result['placementAuthorized'])
        self.assertEqual(len(result['checks']), 7)

    def test_unpinned_or_incomplete(self):
        for k, v in [('sha256', '0'*64), ('inspectionComplete', False)]:
            r = fixture()
            r[k] = v
            with self.assertRaises(ValueError):
                audit.evaluate(r)

    def test_order_and_duplicate(self):
        for bad in ['placeBuilding', 'canPlaceBuilding']:
            r = fixture()
            r['targets'][0]['disassembly'] = r['targets'][0]['disassembly'].replace(bad, 'unknown')
            self.assertFalse(audit.evaluate(r)['callSitesVerified'])
        r = fixture()
        r['targets'][0]['disassembly'] += '\n       10: invokevirtual #42 // Method placeBuilding:()V'
        self.assertFalse(audit.evaluate(r)['callSitesVerified'])
        r = fixture()
        r['targets'][0]['disassembly'] = r['targets'][0]['disassembly'].replace('0: invokevirtual', '9: invokevirtual')
        self.assertFalse(audit.evaluate(r)['callSitesVerified'])

    def test_wrong_overload(self):
        r = fixture()
        r['targets'][1]['disassembly'] = r['targets'][1]['disassembly'].replace(audit.GEN_DESC, '()V')
        self.assertFalse(audit.evaluate(r)['callSitesVerified'])

    def test_wrong_target_descriptor(self):
        r = fixture()
        r['targets'][1]['disassembly'] = r['targets'][1]['disassembly'].replace(audit.FLUSH_DESC, '()V')
        self.assertFalse(audit.evaluate(r)['callSitesVerified'])

    def test_unrelated_method_cannot_supply_calls(self):
        r = fixture()
        r['targets'][0]['disassembly'] = method('other', '()V', [('', 'placeBuilding', None)]) + '\n' + method('calculateBuildings', audit.PLAN_DESC, [('', 'canPlaceBuilding', None)])
        self.assertFalse(audit.evaluate(r)['callSitesVerified'])

    def test_incomplete_direct_write_coverage(self):
        r = fixture()
        row = next(t for t in r['targets'] if t['class'] == audit.FIXER.replace('/', '.'))
        row['disassembly'] = row['disassembly'].replace('setBlock:', 'untrackedWrite:', 1)
        result = audit.evaluate(r)
        self.assertFalse(result['callSitesVerified'])
        self.assertFalse(next(c for c in result['checks'] if c['label'] == 'vine_direct_writes')['passed'])

    def test_wrong_section_write_descriptor(self):
        r = fixture()
        row = next(t for t in r['targets'] if t['class'] == audit.CACHE.replace('/', '.'))
        row['disassembly'] = row['disassembly'].replace(audit.SECTION_WRITE_DESC, '()V')
        self.assertFalse(audit.evaluate(r)['callSitesVerified'])

    def test_duplicate_class_rejected(self):
        r = fixture()
        r['targets'].append(copy.deepcopy(r['targets'][0]))
        with self.assertRaises(ValueError):
            audit.evaluate(r)

if __name__ == '__main__':
    unittest.main()
