#!/usr/bin/env python3
"""Same-seed no-city control world; diagnostic comparisons, not occupancy proofs."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import queue
import shutil
import signal
import subprocess
import threading
import time

from reconcile_lostcities_write_samples import world_loader
from audit_saved_spawner_integrity import block_at
from run_lostcities_diagnostic_smoke import BAD, TRACE, JAR, digest, PIN

def select_chunks(report, limit=16):
    # Select completed treatment chunks; prioritize discrepancy investigations.
    ranks={}
    for row in report['outcomes']:
        if row['status'] not in ('matches_observed_after','matches_observed_before','different_saved_block'):
            continue
        x,y,z=row['position']
        key=(x//16,z//16)
        ranks[key]=max(ranks.get(key,0),int(row['status']!='matches_observed_after'))
    return sorted(ranks,key=lambda k:(-ranks[k],k))[:limit]

def compare(report, selected, loader):
    counts=Counter()
    outcomes=[]
    for row in report['outcomes']:
        x,y,z=row['position']
        if (x//16,z//16) not in selected or row['status'] not in ('matches_observed_after','matches_observed_before','different_saved_block'):
            continue
        before,after=row['transitions'][0]
        treatment=row['savedBlock']
        control=None
        chunk,error=loader(x//16,z//16)
        if not error and chunk and (chunk.get('xPos'),chunk.get('zPos'))==(x//16,z//16) and chunk.get('Status')=='minecraft:full':
            try: control=block_at(chunk,x,y,z)
            except (KeyError,IndexError,TypeError,ValueError): pass
        if control is None: status='control_unavailable'
        elif control==before and treatment==after: status='control_before_treatment_after'
        elif control==treatment: status='same_final_block'
        elif treatment==after: status='different_control_treatment_after'
        else: status='different_final_unresolved'
        counts[status]+=1
        outcomes.append({'position':[x,y,z],'observedBefore':before,'observedAfter':after,
                         'controlSaved':control,'treatmentSaved':treatment,'status':status})
    return {'schema':1,'selectedChunks':[list(k) for k in sorted(selected)],'counts':dict(counts),
            'comparablePositions':len(outcomes)-counts['control_unavailable'],
            'outcomes':outcomes,'placementAuthorized':False,'independentBlockDeltaVerified':False,
            'limitations':['Independent final-state control, not a snapshot immediately before native writes.',
                           'Disabling city generation can change feature ordering, random state and spawn location.',
                           'Block IDs only; sampled positions do not establish complete write envelopes.']}

def launch(source, control, selected, log, timeout=240, fixture=False, cities=False):
    if cities and fixture:raise ValueError('city baseline must omit fixture')
    if not selected or len(selected)>96:raise ValueError('control chunk budget exceeded')
    # Use the same installer and exact mod jars. Do not copy any world or server configuration.
    control.mkdir(exist_ok=False)
    (control/'libraries').symlink_to(source/'libraries',target_is_directory=True)
    shutil.copyfile(source/'run.sh',control/'run.sh')
    (control/'mods').mkdir()
    for name in (JAR,'lostcities-1.21-8.4.1.jar'):
        shutil.copyfile(source/'mods'/name,control/'mods'/name)
    if digest(control/'mods'/'lostcities-1.21-8.4.1.jar')!=PIN:
        raise ValueError('Control dependency mismatch')
    config=control/'config/lostcities'
    config.mkdir(parents=True)
    profile='[profiles]\ndimensionsWithProfiles = ["minecraft:overworld=default"]\n' if cities else '[profiles]\ndimensionsWithProfiles = []\n'
    (config/'common.toml').write_text(profile)
    (control/'eula.txt').write_text('eula=true\n')
    properties=(source/'server.properties').read_text()
    # Retain the resolved treatment seed and generator settings.
    # The harness writes seed 73421 before launch; reject drift.
    if 'level-seed=73421' not in properties.splitlines():
        raise ValueError('Unexpected treatment seed')
    (control/'server.properties').write_text(properties.replace('level-name=trace-smoke-world','level-name=control-world').replace('server-port=25579','server-port=25580'))
    args='-Xms1G\n-Xmx4G\n-Dinfinitedomain.lostcities.writeTrace=true\n'
    if cities:
        args+='-Dinfinitedomain.lostcities.sectionSnapshots=true\n-Dinfinitedomain.lostcities.voxelEvidence=true\n'
    if fixture:
        from create_lostcities_external_fixture import create
        generated=create(control/'control-world')
        source_pack=source/'trace-smoke-world/datapacks/id-external-fixture'
        original={p.relative_to(source_pack):digest(p) for p in source_pack.rglob('*') if p.is_file()}
        recreated={p.relative_to(generated):digest(p) for p in generated.rglob('*') if p.is_file()}
        if original!=recreated:raise ValueError('Fixture datapack differs from treatment')
        args+='-Dinfinitedomain.lostcities.externalShadow=true\n'
    (control/'user_jvm_args.txt').write_text(args)
    proc=subprocess.Popen(['bash','run.sh','nogui'],cwd=control,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1,start_new_session=True)
    lines=queue.Queue()
    def pump():
        with log.open('w',encoding='utf-8') as f:
            for line in proc.stdout:
                f.write(line); lines.put(line)
        lines.put(None)
    thread=threading.Thread(target=pump,daemon=True);thread.start()
    ready=False; stopped=False; errors=[]; unexpected=0; loaded=set()
    deadline=time.monotonic()+timeout
    next_check=0
    def send(cmd):
        proc.stdin.write(cmd+'\n');proc.stdin.flush()
    try:
        while time.monotonic()<deadline:
            try: line=lines.get(timeout=.5)
            except queue.Empty: line=''
            if line is None: break
            if BAD.search(line): errors.append(line.strip()[:1000])
            if TRACE in line: unexpected+=1
            if 'Done (' in line and 'For help' in line and not ready:
                ready=True
                for x,z in selected: send(f'forceload add {x*16} {z*16}')
            if ready:
                for x,z in selected:
                    if f'ID_CONTROL_LOADED_{x}_{z}' in line: loaded.add((x,z))
                if not stopped and ((len(loaded)==len(selected) and (not cities or unexpected)) or errors or (unexpected and not cities)):
                    send('save-all flush');send('stop');stopped=True
                if not stopped and time.monotonic()>=next_check:
                    for x,z in selected:
                        if (x,z) not in loaded:
                            send(f'execute if loaded {x*16} 64 {z*16} run say ID_CONTROL_LOADED_{x}_{z}')
                    next_check=time.monotonic()+3
        if proc.poll() is None and not stopped:
            try: send('stop')
            except (OSError,ValueError): pass
        try: proc.wait(timeout=30)
        except subprocess.TimeoutExpired: pass
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        thread.join(timeout=5)
    # Re-read full log: late errors and native trace lines cannot be missed.
    with log.open(encoding='utf-8') as f:
        all_lines=f.readlines()
    unexpected=sum(TRACE in l for l in all_lines)
    errors=[l.strip()[:1000] for l in all_lines if BAD.search(l)]
    return {'ready':ready,'exitCode':proc.returncode,'cleanStop':stopped and proc.returncode==0,
            'requestedChunks':len(selected),'loadedChunks':len(loaded),'unexpectedNativeTraces':0 if cities else unexpected,'nativeTraces':unexpected,'citiesEnabled':cities,
            'errors':errors[:20],'controlValid':ready and stopped and proc.returncode==0 and
                len(loaded)==len(selected) and not errors and (unexpected>0 if cities else not unexpected)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('treatment','control','evidence'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    source=a.treatment.resolve(strict=True);control=a.control.resolve();ev=a.evidence.resolve(strict=True)
    report=json.loads((ev/'saved-write-reconciliation.json').read_text())
    selected=set(select_chunks(report))
    if not selected: raise ValueError('No full treatment chunks to compare')
    runtime=launch(source,control,selected,ev/'control-console.log')
    result=compare(report,selected,world_loader(control/'control-world/region',selected))
    result['controlRuntime']=runtime
    result['controlComparisonPassed']=runtime['controlValid'] and result['comparablePositions']>0
    (ev/'control-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='outcomes'},indent=2))
    return 0 if result['controlComparisonPassed'] else 2

if __name__=='__main__':
    raise SystemExit(main())
