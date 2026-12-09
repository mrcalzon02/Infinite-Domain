#!/usr/bin/env node
// Read-only saved-world structure start extraction. Does not authorize live placement.
"use strict";
function extractFootprints(chunks,dimension){
 const starts=new Map(),references=[],issues=[],coverage=new Set();
 const key=(id,x,z)=>JSON.stringify([id,x,z]),coord=(x,z)=>`${x},${z}`;
 const validBox=b=>Array.isArray(b)&&b.length===6&&b.every(Number.isSafeInteger)&&b[0]<=b[3]&&b[1]<=b[4]&&b[2]<=b[5];
 const chunkBox=b=>({minX:Math.floor(b[0]/16),minZ:Math.floor(b[2]/16),maxX:Math.floor(b[3]/16),maxZ:Math.floor(b[5]/16)});
 const union=boxes=>[Math.min(...boxes.map(b=>b[0])),Math.min(...boxes.map(b=>b[1])),Math.min(...boxes.map(b=>b[2])),Math.max(...boxes.map(b=>b[3])),Math.max(...boxes.map(b=>b[4])),Math.max(...boxes.map(b=>b[5]))];
 for(const c of chunks){
  if(c.error){issues.push({chunk:[c.x,c.z],reason:"unreadable_chunk",detail:c.error});continue;}
  if(!Number.isInteger(c.x)||!Number.isInteger(c.z)||c.x!==c.xPos||c.z!==c.zPos){issues.push({chunk:[c.x,c.z],reason:"chunk_coordinate_mismatch"});continue;}
  if(coverage.has(coord(c.x,c.z))){issues.push({chunk:[c.x,c.z],reason:"duplicate_chunk"});continue;}
  coverage.add(coord(c.x,c.z));
  if(c.status!=="minecraft:full")issues.push({chunk:[c.x,c.z],reason:"not_full_chunk",status:c.status});
  if(!c.starts||typeof c.starts!=="object"||Array.isArray(c.starts)||!c.references||typeof c.references!=="object"||Array.isArray(c.references)){issues.push({chunk:[c.x,c.z],reason:"missing_structure_metadata"});continue;}
  for(const [id,s] of Object.entries(c.starts)){
   if(s?.id==="INVALID")continue;
   if(!s||s.id!==id||s.ChunkX!==c.x||s.ChunkZ!==c.z||!Array.isArray(s.Children)||!s.Children.length||s.Children.some(p=>!validBox(p?.BB))){issues.push({id,chunk:[c.x,c.z],reason:"invalid_or_incomplete_start"});continue;}
   const boxes=s.Children.map(p=>p.BB),bounds=union(boxes),k=key(id,c.x,c.z);
   if(starts.has(k)){issues.push({id,chunk:[c.x,c.z],reason:"duplicate_start"});continue;}
   starts.set(k,{id,instanceId:`${id}@${c.x},${c.z}`,startChunk:[c.x,c.z],pieces:boxes.length,blockBounds:bounds,chunkBounds:chunkBox(bounds),pieceBounds:boxes.map(b=>({blockBounds:b,chunkBounds:chunkBox(b)})),terrainEnvelopeStatus:"unknown_requires_runtime_adapter"});
  }
  for(const [id,refs] of Object.entries(c.references)){
   if(!Array.isArray(refs)||refs.some(r=>!Array.isArray(r)||r.length!==2||!r.every(Number.isInteger))){issues.push({id,chunk:[c.x,c.z],reason:"invalid_reference"});continue;}
   for(const [x,z] of refs)references.push({id,chunk:[c.x,c.z],startChunk:[x,z]});
  }
 }
 for(const r of references){
  const [x,z]=r.startChunk;
  if(!starts.has(key(r.id,x,z)))issues.push({...r,reason:"unresolved_start_reference"});
 }
 const sorted=[...starts.values()].sort((a,b)=>a.instanceId<b.instanceId?-1:a.instanceId>b.instanceId?1:0);
 return {dimension,mode:"saved_world_observation",planningSafe:false,scannedChunks:coverage.size,starts:sorted,referenceCount:references.length,issues};
}

function selfTest(){
 const id="mod:site",make=(x,z,starts={},references={})=>({x,z,xPos:x,zPos:z,status:"minecraft:full",starts,references});
 const start={id,ChunkX:-1,ChunkZ:0,Children:[{BB:[-17,60,0,-1,70,15]},{BB:[0,58,16,31,80,32]}]};
 const a=make(-1,0,{[id]:start}),b=make(0,1,{}, {[id]:[[-1,0]]});
 const run=chunks=>extractFootprints(chunks,"minecraft:overworld"),check=(v,m)=>{if(!v)throw Error(m)};
 const good=run([a,b]),s=good.starts[0];
 check(good.issues.length===0&&s.pieces===2,"complete start");
 check(JSON.stringify(s.blockBounds)===JSON.stringify([-17,58,0,31,80,32]),"piece union");
 check(s.chunkBounds.minX===-2&&s.chunkBounds.maxX===1&&s.chunkBounds.maxZ===2,"negative floor division");
 check(run([b]).issues.some(x=>x.reason==="unresolved_start_reference"),"missing start");
 check(run([make(-1,0,{[id]:{...start,Children:[{BB:[1,0,0,0,1,1]}]}})]).starts.length===0,"bad piece rejected");
 check(run([{...a,xPos:5}]).issues[0].reason==="chunk_coordinate_mismatch","coordinate mismatch");
 check(run([make(0,0,{[id]:{id:"INVALID"}})]).issues.length===0,"invalid sentinel skipped");
 check(run([a,a]).issues.some(x=>x.reason==="duplicate_chunk"),"duplicate chunk");
 check(run([{...a,status:"minecraft:features"}]).issues.some(x=>x.reason==="not_full_chunk"),"incomplete status");
 check(good.planningSafe===false&&s.terrainEnvelopeStatus.startsWith("unknown"),"never invent clearance");
 check(run([{x:0,z:0,error:"fixture"}]).issues[0].reason==="unreadable_chunk","read failures");
 return 11;
}
const EXTRACTOR="\nimport json, pathlib, sys\nsys.path.insert(0,sys.argv[1])\nfrom audit_saved_spawner_integrity import region_chunks\nregion = pathlib.Path(sys.argv[2])\ndef signed(n):\n    n &= 0xffffffff\n    return n - 0x100000000 if n >= 0x80000000 else n\ndef unpack(n):\n    if type(n) is not int: return None\n    return [signed(n), signed(n >> 32)]\nfor p in sorted(region.glob(\"r.*.*.mca\")):\n    try:\n        rx,rz=map(int,p.stem.split(\".\")[1:3])\n        for slot,c,error in region_chunks(p):\n            row={\"x\":rx*32+slot%32,\"z\":rz*32+slot//32}\n            if error:\n                row[\"error\"]=error\n            else:\n                structures=c.get(\"structures\")\n                starts=structures.get(\"starts\") if isinstance(structures,dict) else None\n                refs=structures.get(\"References\") if isinstance(structures,dict) else None\n                row.update(xPos=c.get(\"xPos\"),zPos=c.get(\"zPos\"),status=c.get(\"Status\"))\n                if isinstance(starts,dict):\n                    row[\"starts\"]={}\n                    for id,s in starts.items():\n                        if not isinstance(s,dict):\n                            row[\"starts\"][id]=None\n                            continue\n                        children=s.get(\"Children\")\n                        row[\"starts\"][id]={\"id\":s.get(\"id\"),\"ChunkX\":s.get(\"ChunkX\"),\"ChunkZ\":s.get(\"ChunkZ\"),\"Children\":[{\"BB\":child.get(\"BB\")} if isinstance(child,dict) else None for child in children] if isinstance(children,list) else None}\n                if isinstance(refs,dict):\n                    row[\"references\"]={id:[unpack(n) for n in arr] if isinstance(arr,list) else None for id,arr in refs.items()}\n            print(json.dumps(row))\n    except Exception as e:\n        print(json.dumps({\"error\":str(e),\"region\":str(p)}))\n";

if(require.main===module){
 const fs=require("node:fs"),path=require("node:path"),cp=require("node:child_process");
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==="--self-test")console.log(JSON.stringify({assertions:selfTest(),passed:true}));
 else{
  const region=args[0],dimension=args[1],python=args[2]||(process.platform==="win32"?"python":"python3");
  if(!region||!dimension||args.length>3||!fs.statSync(region).isDirectory())throw Error("Usage: node dev/scripts/extract_saved_structure_footprints.cjs <region-directory> <dimension-id> [python-executable]");
  const raw=cp.execFileSync(python,["-c",EXTRACTOR,__dirname,path.resolve(region)],{encoding:"utf8",maxBuffer:128*1024*1024});
  const report=extractFootprints(raw.split(/\r?\n/).filter(Boolean).map(s=>JSON.parse(s)),dimension);
  console.log(JSON.stringify(report,null,2));
  if(!report.scannedChunks||!report.starts.length||report.issues.length)process.exitCode=1;
 }
}
module.exports={extractFootprints,selfTest};
