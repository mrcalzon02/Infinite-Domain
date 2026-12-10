#!/usr/bin/env python3
"""Disposable Linux dedicated-server runtime smoke; never uses live worlds."""
import argparse
import hashlib
import json
import os
import signal
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading
import time

PIN = '270e59f8197b3d96e590099c590e44fb6443e8aceeb886d2f7106f70241ab1bc'
JAR = 'infinite-domain-lostcities-highway-compat-DIAGNOSTIC.jar'
TRACE = 'ID_NATIVE_WRITE_TRACE Summary['
BAD = re.compile(r'MixinApplyError|InvalidInjectionException|InjectionError|MixinTransformerError|Error generating chunk|Write trace (setup|finalization) failed|Failed to start the minecraft server', re.I)

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def trace_metrics(traces):
    normal=0
    nonempty=0
    qualified=set()
    for line in traces:
        returned='returnedNormally=true' in line
        observed=bool(re.search(r'\bobservations=[1-9]\d*',line))
        normal+=returned
        nonempty+=observed
        origin=re.search(r'origin=Chunk\[x=(-?\d+), z=(-?\d+)\]',line)
        if returned and observed and origin:
            qualified.add(tuple(map(int,origin.groups())))
    return normal,nonempty,len(qualified)

class FixtureCoverage:
    """Freeze a bounded set of observed starts and await destination chunks."""
    def __init__(self):
        self.starts={}
        self.selected=None
        self.loaded=set()
        self.next_check=0
        self.issues=[]
        self.max_chunks=96

    def observe(self,line):
        from audit_lostcities_template_transforms import RECORD, ROTATIONS
        m=RECORD.search(line)
        if m:
            dim,asset,sx,sz,tx,tz,ox,oy,oz,rotation,*bounds=m.groups()
            if dim=='minecraft:overworld' and asset=='id_fixture:marker_lot':
                bounds=tuple(map(int,bounds))
                key=(int(sx),int(sz))
                signature=(rotation,bounds)
                if (rotation not in ROTATIONS or
                    tuple(bounds[i+3]-bounds[i]+1 for i in range(3))!=(5,3,5)):
                    self.issues.append('invalid fixture transform')
                elif key in self.starts and self.starts[key]!=signature:
                    self.issues.append('inconsistent fixture transform')
                elif self.selected is None:
                    if len(self.starts)>=128 and key not in self.starts:
                        self.issues.append('fixture start budget exceeded')
                    else:self.starts[key]=signature
        m=re.search(r'\bID_FIXTURE_LOADED_(-?\d+)_(-?\d+)\s*
    server=server.resolve(strict=True)
    output=output.resolve(strict=True)
    evidence=evidence.resolve()
    if not (server/'run.sh').is_file() or not (server/'libraries').is_dir():
        raise ValueError('Not a NeoForge server installation')
    if any((server/p).exists() for p in ('world','trace-smoke-world','server.properties','eula.txt','mods','config')):
        raise ValueError('Expected a fresh disposable server; existing instance not modified')
    receipt=json.loads((output/'diagnostic-build-receipt.json').read_text())
    artifact=output/JAR
    if digest(artifact)!=receipt['sha256'] or digest(lostcities)!=PIN:
        raise ValueError('Artifact or dependency hash mismatch')
    evidence.mkdir(parents=True,exist_ok=False)
    (server/'mods').mkdir()
    shutil.copyfile(artifact,server/'mods'/JAR)
    shutil.copyfile(lostcities,server/'mods'/'lostcities-1.21-8.4.1.jar')
    config=server/'config/lostcities'
    config.mkdir(parents=True)
    (config/'common.toml').write_text('[profiles]\ndimensionsWithProfiles = ["minecraft:overworld=default"]\n')
    (server/'eula.txt').write_text('eula=true\n')
    (server/'server.properties').write_text('level-name=trace-smoke-world\nlevel-seed=73421\nserver-ip=127.0.0.1\nserver-port=25579\nonline-mode=true\nview-distance=3\nsimulation-distance=3\nmax-tick-time=120000\nallow-nether=false\n')
    (server/'user_jvm_args.txt').write_text('-Xms1G\n-Xmx4G\n-Dinfinitedomain.lostcities.writeTrace=true\n-Dinfinitedomain.lostcities.sectionSnapshots=true\n-Dinfinitedomain.lostcities.plannerEvidence=true\n-Dinfinitedomain.lostcities.externalShadow=true\n')
    if fixture:
        with (server/'user_jvm_args.txt').open('a',encoding='utf-8') as f:
            f.write('-Dinfinitedomain.lostcities.voxelEvidence=true\n')
        from create_lostcities_external_fixture import create
        create(server/'trace-smoke-world')
    log=evidence/'server-console.log'
    lines=queue.Queue(maxsize=4096)
    proc=subprocess.Popen(['bash','run.sh','nogui'],cwd=server,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                          encoding='utf-8',errors='replace',bufsize=1,start_new_session=True)
    def pump():
        with log.open('w',encoding='utf-8') as f:
            for line in proc.stdout:
                f.write(line); f.flush()
                lines.put(line)
        lines.put(None)
    reader=threading.Thread(target=pump,daemon=True)
    reader.start()
    ready=False; stop_sent=False; requested=False; traces=[]; errors=[]; ended=False
    coverage=FixtureCoverage() if fixture else None
    deadline=time.monotonic()+timeout
    def send(command):
        proc.stdin.write(command+'\n'); proc.stdin.flush()
    try:
        while time.monotonic()<deadline:
            try: line=lines.get(timeout=1)
            except queue.Empty:
                if proc.poll() is not None and not reader.is_alive(): break
                line=''
            if line is None:
                ended=True; break
            if coverage:coverage.observe(line)
            if BAD.search(line): errors.append(line.strip()[:1000])
            if TRACE in line: traces.append(line.strip())
            if 'Done (' in line and 'For help' in line and not ready:
                ready=True
                send('forceload add 0 0 31 31')
                requested=True
            normal,observed,qualified=trace_metrics(traces)
            if ready and coverage and not stop_sent and not coverage.issues:
                coverage.advance(send,time.monotonic())
            if ready and (errors or (coverage and coverage.issues)) and not stop_sent:
                send('stop'); stop_sent=True
            if ready and requested and qualified>=4 and not stop_sent and (coverage is None or coverage.complete):
                send('save-all flush'); send('stop'); stop_sent=True
        if proc.poll() is None and not stop_sent:
            try: send('stop')
            except (OSError,ValueError): pass
        # Drain the queue while waiting, so the output reader cannot block shutdown.
        until=time.monotonic()+30
        while not ended and time.monotonic()<until:
            try: line=lines.get(timeout=.5)
            except queue.Empty:
                if proc.poll() is not None and not reader.is_alive(): break
                continue
            if line is None: ended=True; break
            if BAD.search(line): errors.append(line.strip()[:1000])
            if TRACE in line: traces.append(line.strip())
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL); proc.wait()
        else: proc.wait()
    normal,observed,qualified=trace_metrics(traces)
    if coverage and not coverage.complete:errors.extend(coverage.issues or ['fixture chunk coverage incomplete'])
    report={'serverReady':ready,'forceloadRequested':requested,'cleanStop':stop_sent and proc.returncode==0,
            'exitCode':proc.returncode,'traceCount':len(traces),'normalTraceCount':normal,
            'nonemptyTraceCount':observed,'distinctSuccessfulObservedOrigins':qualified,'errors':errors[:20],
            'runtimeSmokePassed':ready and stop_sent and proc.returncode==0 and qualified>=4 and not errors,
            'placementAuthorized':False,'independentBlockDeltaVerified':False,
            'artifactSha256':receipt['sha256'],'profile':'default','seed':73421,'externalFixture':fixture,
            'fixtureCoverage':coverage.receipt() if coverage else None}
    (evidence/'native-traces.log').write_text('\n'.join(traces)+'\n')
    (evidence/'runtime-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return report['runtimeSmokePassed']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('server','output','lostcities','evidence'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--fixture',action='store_true')
    a=p.parse_args()
    raise SystemExit(0 if run(a.server,a.output,a.lostcities,a.evidence,fixture=a.fixture) else 2)
,line)
        if m and self.selected is not None:
            key=tuple(map(int,m.groups()))
            if key in self.selected:self.loaded.add(key)

    def advance(self,send,now):
        from audit_lostcities_template_transforms import ROTATIONS
        if self.selected is None:
            if set(ROTATIONS)-{r for r,b in self.starts.values()}:return
            chunks={(x,z) for r,b in self.starts.values()
                    for x in range(b[0]//16,b[3]//16+1)
                    for z in range(b[2]//16,b[5]//16+1)}
            if not chunks or len(chunks)>self.max_chunks:
                self.issues.append('fixture chunk budget exceeded')
                return
            self.selected=chunks
            for x,z in sorted(chunks):send(f'forceload add {x*16} {z*16}')
        if now>=self.next_check:
            for x,z in sorted(self.selected-self.loaded):
                send(f'execute if loaded {x*16} 64 {z*16} run say ID_FIXTURE_LOADED_{x}_{z}')
            self.next_check=now+3

    @property
    def complete(self):
        return self.selected is not None and self.selected==self.loaded and not self.issues

    def receipt(self):
        return {'observedStarts':len(self.starts),
                'requestedChunks':sorted(self.selected or set()),
                'loadedChunks':sorted(self.loaded),
                'missingChunks':sorted((self.selected or set())-self.loaded),
                'coverageComplete':self.complete,'issues':self.issues}

def run(server, output, lostcities, evidence, timeout=240, fixture=False):
    server=server.resolve(strict=True)
    output=output.resolve(strict=True)
    evidence=evidence.resolve()
    if not (server/'run.sh').is_file() or not (server/'libraries').is_dir():
        raise ValueError('Not a NeoForge server installation')
    if any((server/p).exists() for p in ('world','trace-smoke-world','server.properties','eula.txt','mods','config')):
        raise ValueError('Expected a fresh disposable server; existing instance not modified')
    receipt=json.loads((output/'diagnostic-build-receipt.json').read_text())
    artifact=output/JAR
    if digest(artifact)!=receipt['sha256'] or digest(lostcities)!=PIN:
        raise ValueError('Artifact or dependency hash mismatch')
    evidence.mkdir(parents=True,exist_ok=False)
    (server/'mods').mkdir()
    shutil.copyfile(artifact,server/'mods'/JAR)
    shutil.copyfile(lostcities,server/'mods'/'lostcities-1.21-8.4.1.jar')
    config=server/'config/lostcities'
    config.mkdir(parents=True)
    (config/'common.toml').write_text('[profiles]\ndimensionsWithProfiles = ["minecraft:overworld=default"]\n')
    (server/'eula.txt').write_text('eula=true\n')
    (server/'server.properties').write_text('level-name=trace-smoke-world\nlevel-seed=73421\nserver-ip=127.0.0.1\nserver-port=25579\nonline-mode=true\nview-distance=3\nsimulation-distance=3\nmax-tick-time=120000\nallow-nether=false\n')
    (server/'user_jvm_args.txt').write_text('-Xms1G\n-Xmx4G\n-Dinfinitedomain.lostcities.writeTrace=true\n-Dinfinitedomain.lostcities.sectionSnapshots=true\n-Dinfinitedomain.lostcities.plannerEvidence=true\n-Dinfinitedomain.lostcities.externalShadow=true\n')
    if fixture:
        with (server/'user_jvm_args.txt').open('a',encoding='utf-8') as f:
            f.write('-Dinfinitedomain.lostcities.voxelEvidence=true\n')
        from create_lostcities_external_fixture import create
        create(server/'trace-smoke-world')
    log=evidence/'server-console.log'
    lines=queue.Queue(maxsize=4096)
    proc=subprocess.Popen(['bash','run.sh','nogui'],cwd=server,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                          encoding='utf-8',errors='replace',bufsize=1,start_new_session=True)
    def pump():
        with log.open('w',encoding='utf-8') as f:
            for line in proc.stdout:
                f.write(line); f.flush()
                lines.put(line)
        lines.put(None)
    reader=threading.Thread(target=pump,daemon=True)
    reader.start()
    ready=False; stop_sent=False; requested=False; traces=[]; errors=[]; ended=False
    deadline=time.monotonic()+timeout
    def send(command):
        proc.stdin.write(command+'\n'); proc.stdin.flush()
    try:
        while time.monotonic()<deadline:
            try: line=lines.get(timeout=1)
            except queue.Empty:
                if proc.poll() is not None and not reader.is_alive(): break
                continue
            if line is None:
                ended=True; break
            if BAD.search(line): errors.append(line.strip()[:1000])
            if TRACE in line: traces.append(line.strip())
            if 'Done (' in line and 'For help' in line and not ready:
                ready=True
                send('forceload add 0 0 31 31')
                requested=True
            normal,observed,qualified=trace_metrics(traces)
            if ready and requested and qualified>=4 and not stop_sent:
                send('save-all flush'); send('stop'); stop_sent=True
            if ready and errors and not stop_sent:
                send('stop'); stop_sent=True
        if proc.poll() is None and not stop_sent:
            try: send('stop')
            except (OSError,ValueError): pass
        # Drain the queue while waiting, so the output reader cannot block shutdown.
        until=time.monotonic()+30
        while not ended and time.monotonic()<until:
            try: line=lines.get(timeout=.5)
            except queue.Empty:
                if proc.poll() is not None and not reader.is_alive(): break
                continue
            if line is None: ended=True; break
            if BAD.search(line): errors.append(line.strip()[:1000])
            if TRACE in line: traces.append(line.strip())
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL); proc.wait()
        else: proc.wait()
    normal,observed,qualified=trace_metrics(traces)
    report={'serverReady':ready,'forceloadRequested':requested,'cleanStop':stop_sent and proc.returncode==0,
            'exitCode':proc.returncode,'traceCount':len(traces),'normalTraceCount':normal,
            'nonemptyTraceCount':observed,'distinctSuccessfulObservedOrigins':qualified,'errors':errors[:20],
            'runtimeSmokePassed':ready and stop_sent and proc.returncode==0 and qualified>=4 and not errors,
            'placementAuthorized':False,'independentBlockDeltaVerified':False,
            'artifactSha256':receipt['sha256'],'profile':'default','seed':73421,'externalFixture':fixture}
    (evidence/'native-traces.log').write_text('\n'.join(traces)+'\n')
    (evidence/'runtime-receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return report['runtimeSmokePassed']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('server','output','lostcities','evidence'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--fixture',action='store_true')
    a=p.parse_args()
    raise SystemExit(0 if run(a.server,a.output,a.lostcities,a.evidence,fixture=a.fixture) else 2)
