#!/usr/bin/env python3
"""Build an isolated replacement diagnostic JAR; never install or update production."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

PIN = '270e59f8197b3d96e590099c590e44fb6443e8aceeb886d2f7106f70241ab1bc'
ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / 'dev/packdev/lostcities-highway-compat'
CONFIG = 'infinite_domain_lostcities_write_diagnostic.mixins.json'
PRODUCTION = ROOT / 'mods/infinite-domain-lostcities-highway-compat-1.0.0.jar'
OUTPUT_NAME = 'infinite-domain-lostcities-highway-compat-DIAGNOSTIC.jar'

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def build(libraries, lostcities, output, javac='javac'):
    libraries = libraries.resolve(strict=True)
    lostcities = lostcities.resolve(strict=True)
    output = output.resolve()
    if output == ROOT or ROOT / 'mods' == output or (ROOT / 'mods') in output.parents:
        raise ValueError('Diagnostic output must not be the repository mods directory')
    if output.name.lower() == 'mods' or any(p.name.lower() == 'mods' for p in output.parents):
        raise ValueError('Diagnostic output must not be an installed mods directory')
    if digest(lostcities) != PIN:
        raise ValueError('Lost Cities dependency does not match exact pinned SHA256')
    jars = sorted(libraries.rglob('*.jar'))
    neo = [p for p in jars if p.name == 'neoforge-21.1.248-universal.jar']
    mc = [p for p in jars if p.name in ('server-1.21.1-20240808.144430-srg.jar',
                                      'client-1.21.1-20240808.144430-srg.jar')]
    if len(neo) != 1 or len(mc) != 1:
        raise ValueError(f'Expected one pinned NeoForge universal and one Minecraft SRG JAR; found {len(neo)}/{len(mc)}')
    before = digest(PRODUCTION) if PRODUCTION.is_file() else None
    output.mkdir(parents=True, exist_ok=True)
    target = output / OUTPUT_NAME
    receipt_path = output / 'diagnostic-build-receipt.json'
    if any(p.exists() or p.is_symlink() for p in (target, receipt_path)):
        raise ValueError('Use a fresh diagnostic output directory; existing artifact not overwritten')
    with tempfile.TemporaryDirectory(prefix='id-lc-diagnostic-') as work:
        temp = Path(work)
        classes = temp / 'classes'
        classes.mkdir()
        pinned = temp / 'lostcities.jar'
        shutil.copyfile(lostcities, pinned)
        if digest(pinned) != PIN:
            raise ValueError('Lost Cities changed while staging')
        extras = temp / 'mixinextras-neoforge-0.5.3.jar'
        with zipfile.ZipFile(neo[0]) as z:
            extras.write_bytes(z.read('META-INF/jarjar/mixinextras-neoforge-0.5.3.jar'))
        # Installer libraries may contain both original and patched game jars.
        # Put the exact selected runtime jar first.
        cp = os.pathsep.join(str(p) for p in [mc[0], neo[0], pinned, extras, *[j for j in jars if j not in (mc[0], neo[0])]])
        sources = sorted((PROJECT/'src/main/java').rglob('*.java')) + sorted((PROJECT/'src/diagnostic/java').rglob('*.java'))
        subprocess.run([javac, '--release', '21', '-proc:none', '-classpath', cp, '-d', str(classes), *map(str,sources)], check=True)
        shutil.copytree(PROJECT/'src/main/resources', classes, dirs_exist_ok=True)
        config = PROJECT/'src/diagnostic/resources'/CONFIG
        shutil.copyfile(config, classes/CONFIG)
        metadata = classes/'META-INF/neoforge.mods.toml'
        with metadata.open('a', encoding='utf-8') as f:
            f.write('\n[[mixins]]\nconfig = "'+CONFIG+'"\n')
        required = ['GenerationWriteTraceMixin','SectionWriteTraceMixin','AdjacentWriteTraceMixin','PostFlushWriteTraceMixin','PlannerCellMixin','NativePlannerGridMixin','NativeLotEvidenceMixin','NativeConflictLifecycleMixin','ExternalStructureShadowMixin']
        for name in required:
            if not (classes/'infinitedomain/lostcitiescompat/diagnostic'/f'{name}.class').is_file():
                raise ValueError('Missing compiled mixin: '+name)
        staged = temp / OUTPUT_NAME
        with zipfile.ZipFile(staged,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for p in sorted(classes.rglob('*')):
                if p.is_file():
                    z.write(p,p.relative_to(classes).as_posix())
        after = digest(PRODUCTION) if PRODUCTION.is_file() else None
        if before != after:
            raise ValueError('Production JAR changed during diagnostic build')
        # Exclusive creation prevents an existing artifact from being replaced.
        with target.open('xb') as out, staged.open('rb') as inp:
            shutil.copyfileobj(inp,out)
    receipt = {'artifact':str(target),'sha256':digest(target),'lostCitiesSha256':PIN,
               'minecraftJar':mc[0].name,'neoForgeJar':neo[0].name,
               'sourceCount':len(sources),'productionJarUnchanged':True,
               'productionJarSha256':before,'runtimeVerified':False,
               'replacementOnly':True,'placementAuthorized':False}
    with receipt_path.open('x',encoding='utf-8') as f:
        json.dump(receipt,f,indent=2)
    print(json.dumps(receipt,indent=2))

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--libraries',type=Path,required=True)
    p.add_argument('--lostcities',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--javac',default='javac')
    a=p.parse_args()
    build(a.libraries,a.lostcities,a.output,a.javac)
