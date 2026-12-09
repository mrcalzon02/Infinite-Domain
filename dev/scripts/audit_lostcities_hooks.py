#!/usr/bin/env python3
"""Read-only audit of an installed Lost Cities JAR; no class loading or world access."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

# Names from existing Infinite Domain mixins and the pinned source investigation.
# The output deliberately does not certify hook order or mixin injection compatibility.
TARGETS = {
    'mcjty.lostcities.worldgen.lost.MultiChunk': ('canPlaceBuilding',),
    'mcjty.lostcities.worldgen.lost.StructureAvoidance': (),
    'mcjty.lostcities.worldgen.lost.BuildingInfo': ('getCityLevelLocked', 'getCityLevelNormal'),
    'mcjty.lostcities.worldgen.LostCityTerrainFeature': ('generate', 'doCityChunk'),
    'mcjty.lostcities.worldgen.highway.IntercityHighwayPlanner': ('routePenalty',),
    'mcjty.lostcities.worldgen.lost.City': ('getCityStyleInt',),
}


def audit(jar, javap='javap'):
    jar = Path(jar).resolve(strict=True)
    with jar.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    with zipfile.ZipFile(jar) as archive:
        names = archive.namelist()
        entries = set(names)
        if len(names) != len(entries):
            raise ValueError('JAR contains duplicate ZIP entries')
        # Allow different packages for investigative targets; refuse ambiguity.
        classes = sorted(x[:-6].replace('/', '.') for x in entries
                         if x.startswith('mcjty/lostcities/') and x.endswith('.class'))
    if not classes:
        raise ValueError('Not a Lost Cities JAR: no mcjty/lostcities classes')
    results = []
    for expected, methods in TARGETS.items():
        matches = [c for c in classes if c.rsplit('.', 1)[-1] == expected.rsplit('.', 1)[-1]]
        row = {'expectedClass': expected, 'matches': matches, 'expectedMethods': list(methods)}
        if len(matches) != 1:
            row['status'] = 'missing_class' if not matches else 'ambiguous_class'
        else:
            cls = matches[0]
            # A path argument, not a shell command. javap inspects bytecode without executing it.
            out = subprocess.run([javap, '-classpath', str(jar), '-p', '-s', '-c', cls],
                                 capture_output=True, text=True, timeout=60, check=False)
            row['class'] = cls
            row['packageMatches'] = cls == expected
            row['disassembly'] = out.stdout
            row['stderr'] = out.stderr
            if out.returncode:
                row['status'] = 'javap_failed'
            else:
                # Pair method declarations with the following JVM descriptor line.
                signatures = []
                declaration = None
                for line in out.stdout.splitlines():
                    line = line.strip()
                    if line.endswith(';') and '(' in line and ')' in line and not re.match(r'^\d+:', line):
                        declaration = line
                    elif line.startswith('descriptor:'):
                        if declaration:
                            signatures.append({'declaration': declaration, 'descriptor': line.split(':', 1)[1].strip()})
                        declaration = None
                row['signatures'] = signatures
                row['missingMethods'] = [m for m in methods if not any(
                    re.search(r'\b' + re.escape(m) + r'\(', s['declaration']) for s in signatures)]
                row['status'] = ('needs_review' if row['missingMethods'] or cls != expected else 'inspected')
        results.append(row)
    with jar.open('rb') as source:
        if hashlib.file_digest(source, 'sha256').hexdigest() != digest:
            raise ValueError('JAR changed during inspection; retry with a stable copy')
    return {'schema': 1, 'jar': str(jar), 'sha256': digest, 'targets': results,
            'inspectionComplete': all(r['status'] == 'inspected' for r in results),
            'placementAuthorized': False,
            'limitations': ['Class and method presence is not proof of generation order, descriptor compatibility, or complete write envelopes.',
                            'StructureAvoidance methods require manual review; no production hook is authorized.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--jar', type=Path)
    group.add_argument('--mods', type=Path, help='Installed instance mods directory; exactly one Lost Cities JAR required')
    parser.add_argument('--javap', default='javap')
    args = parser.parse_args()
    try:
        jar = args.jar
        if args.mods:
            if not args.mods.is_dir():
                raise ValueError('mods directory does not exist')
            choices = sorted(p for p in args.mods.iterdir() if p.is_file() and p.suffix.lower() == '.jar'
                             and re.match(r'^lost[ _-]?cities(?:[-_.]|\d)', p.name, re.I))
            if len(choices) != 1:
                raise ValueError(f'Expected exactly one Lost Cities JAR, found {len(choices)}; pass --jar explicitly')
            jar = choices[0]
        report = audit(jar, args.javap)
        print(json.dumps(report, indent=2))
        return 0 if report['inspectionComplete'] else 2
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        print(json.dumps({'schema': 1, 'inspectionComplete': False, 'placementAuthorized': False, 'error': str(error)}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
