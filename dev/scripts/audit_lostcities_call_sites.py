#!/usr/bin/env python3
"""Check pinned javap call-site contracts, not runtime execution or mixin safety."""
import argparse
import json
import re
import sys

PIN = '270e59f8197b3d96e590099c590e44fb6443e8aceeb886d2f7106f70241ab1bc'
ROOT = 'mcjty/lostcities/worldgen/'
TERRAIN = ROOT + 'LostCityTerrainFeature'
MULTI = ROOT + 'lost/MultiChunk'
DRIVER = ROOT + 'ChunkDriver'
FIXER = ROOT + 'ChunkFixer'
CACHE = DRIVER + '$SectionCache'
SECTION = 'net/minecraft/world/level/chunk/LevelChunkSection'
BULK = 'net/minecraft/world/level/chunk/BulkSectionAccess'
LEVEL = 'net/minecraft/world/level/LevelAccessor'
POS = 'Lnet/minecraft/core/BlockPos;'
STATE = 'Lnet/minecraft/world/level/block/state/BlockState;'
CACHE_DESC = '(L' + BULK + ';)V'
GET_SECTION_DESC = '(' + POS + ')L' + SECTION + ';'
SECTION_WRITE_DESC = '(III' + STATE + 'Z)' + STATE
DIRECT_WRITE_DESC = '(' + POS + STATE + 'I)Z'
ADJACENT_DESC = '(' + STATE + 'Lnet/minecraft/core/Direction;' + POS + 'Lnet/minecraft/world/level/chunk/ChunkAccess;)' + STATE
VINE_DESC = '(L' + LEVEL + ';Lnet/minecraft/util/RandomSource;I' + STATE + POS + POS + ')V'
GEN_DESC = '(Lnet/minecraft/server/level/WorldGenRegion;Lnet/minecraft/world/level/chunk/ChunkAccess;)V'
PLAN_DESC = '(Lmcjty/lostcities/worldgen/IDimensionInfo;)Lmcjty/lostcities/worldgen/lost/MultiChunk;'
FIX_DESC = '(Lmcjty/lostcities/worldgen/IDimensionInfo;Lmcjty/lostcities/varia/ChunkCoord;)V'
FLUSH_DESC = '(Lnet/minecraft/world/level/chunk/ChunkAccess;)V'

def parse_methods(owner, disassembly):
    methods = {}
    name = None
    key = None
    for line in disassembly.splitlines():
        s = line.strip()
        if s.startswith('descriptor:'):
            key = (name, s.split(':', 1)[1].strip()) if name else None
            if key is not None:
                if key in methods:
                    raise ValueError('duplicate method descriptor: ' + str(key))
                methods[key] = []
            name = None
            continue
        decl = re.match(r'^\s{2}(\S.*)\([^)]*\).*;$', line)
        if decl and not re.match(r'^\s*\d+:', line):
            name = decl.group(1).split()[-1]
            key = None
            continue
        if key is None:
            continue
        m = re.match(r'^\s*(\d+):\s+(invokevirtual|invokespecial|invokestatic|invokeinterface)\s+.*?//\s+(?:InterfaceMethod|Method)\s+([^:]+):(\S+)', line)
        if m:
            target = m.group(3)
            if '.' in target:
                target_owner, target_name = target.rsplit('.', 1)
            else:
                target_owner, target_name = owner, target
            methods[key].append({'offset': int(m.group(1)), 'opcode': m.group(2),
                                 'owner': target_owner, 'method': target_name.strip('"'),
                                 'descriptor': m.group(4)})
    return methods

def evaluate(report):
    if report.get('sha256') != PIN or report.get('inspectionComplete') is not True:
        raise ValueError('requires complete audit of exact pinned JAR')
    classes = {}
    for row in report['targets']:
        owner = row['class'].replace('.', '/')
        if owner in classes or row.get('status') != 'inspected':
            raise ValueError('ambiguous or incomplete class evidence')
        classes[owner] = parse_methods(owner, row['disassembly'])
    checks = []
    def contract(label, owner, method, desc, expected):
        calls = classes.get(owner, {}).get((method, desc))
        if calls is None:
            checks.append({'label': label, 'passed': False, 'reason': 'caller_not_found'})
            return
        matches = [[c for c in calls if c['owner'] == target and c['method'] == name
                    and (descriptor is None or c['descriptor'] == descriptor)]
                   for target, name, descriptor in expected]
        unique = all(len(m) == 1 for m in matches)
        offsets = [m[0]['offset'] for m in matches if len(m) == 1]
        checks.append({'label': label, 'passed': unique and offsets == sorted(set(offsets)),
                       'matches': matches})
    contract('native_multibuilding_admission_before_reservation', MULTI, 'calculateBuildings', PLAN_DESC,
             [(MULTI, 'canPlaceBuilding', None), (MULTI, 'placeBuilding', None)])
    contract('city_generation_before_debris_and_final_flush', TERRAIN, 'generate', GEN_DESC,
             [(TERRAIN, 'doCityChunk', None), (TERRAIN, 'generateDebris', None),
              (DRIVER, 'actuallyGenerate', FLUSH_DESC), (FIXER, 'fix', FIX_DESC)])
    contract('normal_generation_before_final_flush', TERRAIN, 'generate', GEN_DESC,
             [(TERRAIN, 'doNormalChunk', None), (DRIVER, 'actuallyGenerate', FLUSH_DESC)])
    contract('post_flush_fixer_has_vines_and_todo', FIXER, 'fix', FIX_DESC,
             [(FIXER, 'generateVines', None), (FIXER, 'executePostTodo', None)])
    contract('section_destination_before_section_write', CACHE, 'generate', CACHE_DESC,
             [(BULK, 'getSection', GET_SECTION_DESC), (SECTION, 'setBlockState', SECTION_WRITE_DESC)])
    def count_contract(label, owner, method, desc, target, name, descriptor, count):
        calls = classes.get(owner, {}).get((method, desc))
        matches = [] if calls is None else [c for c in calls if
            c['owner'] == target and c['method'] == name and c['descriptor'] == descriptor]
        checks.append({'label': label, 'passed': len(matches) == count,
                       'expectedCount': count, 'matches': matches})
    count_contract('adjacent_direct_write', DRIVER, 'updateAdjacent', ADJACENT_DESC,
                   LEVEL, 'setBlock', DIRECT_WRITE_DESC, 1)
    count_contract('vine_direct_writes', FIXER, 'createVineStrip', VINE_DESC,
                   LEVEL, 'setBlock', DIRECT_WRITE_DESC, 2)
    return {'schema': 1, 'sha256': PIN, 'callSitesVerified': all(c['passed'] for c in checks),
            'placementAuthorized': False, 'checks': checks,
            'limitations': ['Lexical bytecode call-site order is not control-flow dominance or proof of execution.',
                            'Native mixin order, cross-chunk write bounds and runtime completeness remain unverified.']}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audit_json')
    a = p.parse_args()
    try:
        with open(a.audit_json, encoding='utf-8') as f:
            report = evaluate(json.load(f))
        print(json.dumps(report, indent=2))
        return 0 if report['callSitesVerified'] else 2
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(json.dumps({'callSitesVerified': False, 'placementAuthorized': False, 'error': str(e)}))
        return 2

if __name__ == '__main__':
    sys.exit(main())
