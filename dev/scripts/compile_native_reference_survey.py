#!/usr/bin/env python3
"""Compile the developer-only native survey against explicit installed JARs; never package or install it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

TARGETS = (
    'net/minecraft/server/level/WorldGenRegion.class',
    'net/minecraft/world/level/chunk/ChunkAccess.class',
    'net/minecraft/world/level/chunk/status/ChunkStatus.class',
    'net/minecraft/world/level/levelgen/structure/Structure.class',
    'net/minecraft/core/registries/Registries.class',
)
SOURCE = Path(__file__).resolve().parents[2] / 'dev/packdev/lostcities-highway-compat/src/probe/java/infinitedomain/lostcitiescompat/NativeReferenceSurvey.java'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def compile_probe(source, minecraft, dependencies, javac='javac', expected_sha256=None):
    report = {'schema': 1, 'compilePassed': False, 'runtimeVerified': False, 'placementAuthorized': False}
    try:
        source = Path(source).resolve(strict=True)
        jars = [Path(p).resolve(strict=True) for p in [minecraft, *dependencies]]
        if not source.is_file() or source.name != 'NativeReferenceSurvey.java':
            raise ValueError('expected NativeReferenceSurvey.java source')
        if len(set(jars)) != len(jars):
            raise ValueError('duplicate classpath path')
        if any(not p.is_file() or p.suffix.lower() != '.jar' for p in jars):
            raise ValueError('classpath must consist of explicit JAR files')
        hashes = [digest(p) for p in jars]
        source_hash = digest(source)
        report.update(source=str(source), sourceSha256=source_hash,
                      classpath=[{'path': str(p), 'sha256': h} for p, h in zip(jars, hashes)])
        if expected_sha256 is not None and hashes[0] != expected_sha256.lower():
            raise ValueError('Minecraft JAR SHA256 mismatch')
        for i, p in enumerate(jars):
            with zipfile.ZipFile(p) as archive:
                names = archive.namelist()
                if len(names) != len(set(names)):
                    raise ValueError(f'duplicate archive entries: {p}')
                present = set(names).intersection(TARGETS)
                if i == 0 and present != set(TARGETS):
                    raise ValueError('Minecraft JAR missing native survey target classes')
                if i != 0 and present:
                    raise ValueError(f'dependency shadows Minecraft target classes: {p}')
        version = subprocess.run([javac, '-version'], capture_output=True, text=True, timeout=15, check=False)
        report['compiler'] = (version.stdout + version.stderr).strip()
        if version.returncode:
            raise ValueError('javac version check failed')
        with tempfile.TemporaryDirectory(prefix='id-native-probe-') as tmp:
            root = Path(tmp)
            out = root / 'classes'
            empty = root / 'empty-sourcepath'
            out.mkdir(); empty.mkdir()
            result = subprocess.run([javac, '--release', '21', '-proc:none', '-implicit:none',
                                     '-sourcepath', str(empty), '-classpath', os.pathsep.join(map(str, jars)),
                                     '-d', str(out), str(source)], cwd=root, capture_output=True, text=True,
                                    timeout=120, check=False)
            report.update(compilerExit=result.returncode, stdout=result.stdout, stderr=result.stderr)
            if digest(source) != source_hash or [digest(p) for p in jars] != hashes:
                raise ValueError('source or dependency changed during compilation')
            expected = out / 'infinitedomain/lostcitiescompat/NativeReferenceSurvey.class'
            report['compilePassed'] = result.returncode == 0 and expected.is_file()
            if not report['compilePassed']:
                report['error'] = 'native probe compilation failed or expected class missing'
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        report['error'] = str(exc)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--minecraft-jar', type=Path, required=True)
    parser.add_argument('--dependency', type=Path, action='append', default=[])
    parser.add_argument('--javac', default='javac')
    parser.add_argument('--expected-minecraft-sha256')
    args = parser.parse_args()
    result = compile_probe(args.source, args.minecraft_jar, args.dependency, args.javac, args.expected_minecraft_sha256)
    print(json.dumps(result, indent=2))
    return 0 if result['compilePassed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
