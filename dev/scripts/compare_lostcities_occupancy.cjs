#!/usr/bin/env node
// Observational chunk intersections only; not runtime enforcement or actual block collision proof.
"use strict";
function compareOccupancy(events,footprints){
 const issues=[],cells=new Map(),key=(x,z)=>`${x},${z}`,integer=Number.isSafeInteger;
 if(!Array.isArray(events)||!events.length||!footprints||!Array.isArray(footprints.starts))throw Error("missing occupancy or footprint evidence");
 const first=events[0],dim=first.dimension;
 if(first.occupancySchema!==1||typeof dim!=="string"||typeof first.seed!=="string"||typeof first.runId!=="string"||footprints.dimension!==dim)throw Error("layout schema or dimension mismatch");
 for(const e of events){
  if(e.occupancySchema!==1||e.dimension!==dim||e.seed!==first.seed||e.runId!==first.runId||!Array.isArray(e.chunks))throw Error("mixed layout provenance");
  for(const c of e.chunks){
   if(!c||!integer(c.x)||!integer(c.z)||typeof c.city!=="boolean"||(c.building!==null&&typeof c.building!=="string")||(c.road!==null&&typeof c.road!=="string")||typeof c.rail!=="string"||!integer(c.highwayLevel)||!integer(c.ground)||!integer(c.floors)||!integer(c.cellars)||c.floors<0||c.cellars<0){issues.push({reason:"invalid_occupancy_cell",cell:c?.x===undefined?null:[c.x,c.z]});continue;}
   if(c.multi!==null&&(!c.multi||typeof c.multi.id!=="string"||![c.multi.offsetX,c.multi.offsetZ,c.multi.width,c.multi.depth].every(integer)||c.multi.width<1||c.multi.depth<1||c.multi.width>128||c.multi.depth>128||c.multi.offsetX<0||c.multi.offsetZ<0||c.multi.offsetX>=c.multi.width||c.multi.offsetZ>=c.multi.depth)){issues.push({reason:"invalid_multibuilding",cell:[c.x,c.z]});continue;}
   const kinds=[];
   if(c.building!==null||c.multi!==null)kinds.push("building");
   if((c.road!==null&&c.road!=="NONE")||(c.city&&c.building===null&&c.multi===null))kinds.push("road_or_city_space");
   if(c.rail!=="NONE")kinds.push("rail");
   if(c.highwayLevel>=0)kinds.push("highway");
   const row={x:c.x,z:c.z,kinds,building:c.building,multi:c.multi,ground:c.ground,rail:c.rail,highwayLevel:c.highwayLevel};
   const k=key(c.x,c.z),previous=cells.get(k);
   if(previous&&JSON.stringify(previous)!==JSON.stringify(row)){issues.push({reason:"conflicting_occupancy_cell",cell:[c.x,c.z]});cells.set(k,{...previous,kinds:[...new Set([...previous.kinds,...row.kinds,"unknown"])]});}
   else if(!previous)cells.set(k,row);
  }
 }
 const missingMulti=new Set();
 for(const c of cells.values()){
  if(!c.multi)continue;
  const m=c.multi,ax=c.x-m.offsetX,az=c.z-m.offsetZ;
  for(let x=0;x<m.width;x++)for(let z=0;z<m.depth;z++){
   const other=cells.get(key(ax+x,az+z)),om=other?.multi;
   if(!om||om.id!==m.id||om.width!==m.width||om.depth!==m.depth||om.offsetX!==x||om.offsetZ!==z)missingMulti.add(`${m.id}@${ax},${az}`);
  }
 }
 for(const id of [...missingMulti].sort())issues.push({reason:"incomplete_or_inconsistent_multibuilding",id});
 const findings=[],ids=new Set();
 for(const start of footprints.starts){
  if(!start||typeof start.instanceId!=="string"||ids.has(start.instanceId)||!Array.isArray(start.pieceBounds)||!start.pieceBounds.length)throw Error("invalid native start");
  ids.add(start.instanceId);const seen=new Set(),hits=[],unobserved=[],unclassified=[];
  for(const p of start.pieceBounds){
   const b=p.chunkBounds;
   if(!b||![b.minX,b.minZ,b.maxX,b.maxZ].every(integer)||b.minX>b.maxX||b.minZ>b.maxZ||b.maxX-b.minX>=128||b.maxZ-b.minZ>=128)throw Error("invalid native piece bounds");
   for(let x=b.minX;x<=b.maxX;x++)for(let z=b.minZ;z<=b.maxZ;z++){
    const k=key(x,z);if(seen.has(k))continue;seen.add(k);
    const c=cells.get(k);
    if(!c)unobserved.push([x,z]);
    else if(c.kinds.length)hits.push({cell:[x,z],kinds:c.kinds,building:c.building});
    else unclassified.push([x,z]);
   }
  }
  findings.push({id:start.instanceId,observedOverlapCells:hits,unobservedCells:unobserved,unclassifiedCells:unclassified,status:hits.length?"potential_overlap":"no_observed_overlap"});
 }
 return {dimension:dim,runId:first.runId,seed:first.seed,provenance:"native report must be manually matched to benchmark save",planningSafe:false,occupancyCells:cells.size,nativeStarts:findings.length,potentialOverlapStarts:findings.filter(f=>f.status==="potential_overlap").length,issues,nativeReportIssues:footprints.issues??null,findings};
}

function selfTest(){
 const c=(x,z,extra={})=>({x,z,city:false,building:null,multi:null,road:"NONE",rail:"NONE",highwayLevel:-1,ground:64,floors:0,cellars:0,...extra});
 const e={occupancySchema:1,dimension:"minecraft:overworld",seed:"42",runId:"test",chunks:[c(0,0,{city:true,building:"city:a"}),c(1,0,{city:true}),c(2,0,{rail:"HORIZONTAL"}),c(3,0,{highwayLevel:0}),c(4,0)]};
 const p=(a,b,c,d)=>({chunkBounds:{minX:a,minZ:b,maxX:c,maxZ:d}});
 const f={dimension:e.dimension,starts:[{instanceId:"mod:a@0,0",pieceBounds:[p(0,0,1,0),p(1,0,3,0)]},{instanceId:"mod:b@4,0",pieceBounds:[p(4,0,5,0)]}],issues:[]};
 const run=(events=[e],footprints=f)=>compareOccupancy(events,footprints),check=(v,m)=>{if(!v)throw Error(m)};
 const out=run(),a=out.findings[0],b=out.findings[1];
 check(a.observedOverlapCells.length===4&&out.potentialOverlapStarts===1,"four protected kinds and deduplicated pieces");
 check(b.unclassifiedCells.length===1&&b.unobservedCells.length===1&&!out.planningSafe,"unknown land never safe");
 check(a.observedOverlapCells[2].kinds.includes("rail"),"rail outside city");
 check(a.observedOverlapCells[3].kinds.includes("highway"),"highway outside city");
 check(run([e,{...e,chunks:[c(0,0)]}]).issues.some(i=>i.reason==="conflicting_occupancy_cell"),"conflicting samples");
 check(run([{...e,chunks:[c(0,0,{multi:{id:"a",offsetX:0,offsetZ:0,width:2,depth:1}})]}]).issues.some(i=>i.reason==="incomplete_or_inconsistent_multibuilding"),"incomplete multi");
 check(run([{...e,chunks:[c(0,0,{multi:{id:"a",offsetX:0,offsetZ:0,width:2,depth:1}}),c(1,0,{multi:{id:"a",offsetX:1,offsetZ:0,width:2,depth:1}})]}]).issues.length===0,"complete multi");
 let bad=0;for(const call of [()=>run([e,{...e,seed:"99"}]),()=>run([e],{...f,dimension:"minecraft:the_nether"})]){try{call()}catch(err){bad++;}}
 check(bad===2,"mixed provenance rejected");
 return 8;
}

if(require.main===module){
 const fs=require("node:fs");
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==="--self-test")console.log(JSON.stringify({assertions:selfTest(),passed:true}));
 else{
  if(args.length!==2)throw Error("Usage: node dev/scripts/compare_lostcities_occupancy.cjs benchmark.log native-footprints.json");
  const prefix="[ID-WORLDGEN-BENCH] ";
  const events=fs.readFileSync(args[0],"utf8").split(/\r?\n/).filter(line=>line.includes(prefix)).map(line=>JSON.parse(line.slice(line.indexOf(prefix)+prefix.length))).filter(e=>e.event==="lostcities_layout");
  const report=compareOccupancy(events,JSON.parse(fs.readFileSync(args[1],"utf8")));
  console.log(JSON.stringify(report,null,2));
  if(!report.occupancyCells||!report.nativeStarts||report.issues.length||report.nativeReportIssues?.length)process.exitCode=1;
 }
}
module.exports={compareOccupancy,selfTest};
