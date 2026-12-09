#!/usr/bin/env node
// Offline deterministic chunk reservation prototype; no Minecraft hooks or world writes.
"use strict";
function planReservations(input){
 const key=(x,z)=>`${x},${z}`;
 const integer=n=>Number.isSafeInteger(n);
 const rect=r=>r&&[r.minX,r.minZ,r.maxX,r.maxZ].every(integer)&&r.minX<=r.maxX&&r.minZ<=r.maxZ&&r.maxX-r.minX<128&&r.maxZ-r.minZ<128&&[r.minX,r.minZ,r.maxX,r.maxZ].every(n=>Math.abs(n)<=2000000);
 const points=r=>{const out=[];for(let x=r.minX;x<=r.maxX;x++)for(let z=r.minZ;z<=r.maxZ;z++)out.push(key(x,z));return out;};
 if(!input||typeof input.dimension!=="string"||!rect(input.coverage)||!Array.isArray(input.protected)||!Array.isArray(input.candidates))throw Error("invalid planning snapshot");
 const known=new Set(points(input.coverage)),occupied=new Map(),roads=new Set(),ids=new Set();
 for(const claim of input.protected){
  if(!claim||typeof claim.id!=="string"||!claim.id||!rect(claim.bounds)||!["building","road","rail","highway","native","unknown"].includes(claim.kind))throw Error("invalid protected claim");
  for(const k of points(claim.bounds)){
   if(!known.has(k))continue;
   if(claim.kind==="road")roads.add(k);
   if(!occupied.has(k))occupied.set(k,claim.id);
  }
 }
 for(const c of input.candidates){
  if(!c||typeof c.id!=="string"||!c.id||ids.has(c.id)||!Array.isArray(c.lots)||!integer(c.priority)||!integer(c.margin)||c.margin<0||c.margin>8||typeof c.requireRoad!=="boolean")throw Error("invalid candidate");
  ids.add(c.id);
  const lotIds=new Set();
  for(const lot of c.lots){
   if(!lot||typeof lot.id!=="string"||!lot.id||lotIds.has(lot.id)||!integer(lot.rank)||!rect(lot.bounds)||!rect(lot.writeBounds)||lot.writeBounds.minX>lot.bounds.minX||lot.writeBounds.minZ>lot.bounds.minZ||lot.writeBounds.maxX<lot.bounds.maxX||lot.writeBounds.maxZ<lot.bounds.maxZ)throw Error("invalid lot or incomplete terrain write envelope: "+c.id);
   lotIds.add(lot.id);
  }
 }
 const ordered=(a,b)=>a<b?-1:a>b?1:0;
 const results=[];
 for(const c of [...input.candidates].sort((a,b)=>b.priority-a.priority||ordered(a.id,b.id))){
  const rejected=[];let chosen=null;
  for(const lot of [...c.lots].sort((a,b)=>a.rank-b.rank||ordered(a.id,b.id))){
   const w=lot.writeBounds,m=c.margin,expanded={minX:w.minX-m,minZ:w.minZ-m,maxX:w.maxX+m,maxZ:w.maxZ+m};
   if(!rect(expanded)){rejected.push({lot:lot.id,reason:"envelope_limit"});continue;}
   const cells=points(expanded);
   if(cells.some(k=>!known.has(k))){rejected.push({lot:lot.id,reason:"unknown_coverage"});continue;}
   const conflict=cells.find(k=>occupied.has(k));
   if(conflict!==undefined){rejected.push({lot:lot.id,reason:"occupied",cell:conflict,owner:occupied.get(conflict)});continue;}
   const b=lot.bounds;
   let adjacent=false;
   for(let x=b.minX;x<=b.maxX;x++)if(roads.has(key(x,b.minZ-1))||roads.has(key(x,b.maxZ+1)))adjacent=true;
   for(let z=b.minZ;z<=b.maxZ;z++)if(roads.has(key(b.minX-1,z))||roads.has(key(b.maxX+1,z)))adjacent=true;
   if(c.requireRoad&&!adjacent){rejected.push({lot:lot.id,reason:"no_road_frontage"});continue;}
   for(const k of cells)occupied.set(k,c.id);
   chosen={lot:lot.id,bounds:lot.bounds,writeBounds:w,reservation:expanded,cells:cells.length};break;
  }
  results.push({id:c.id,status:chosen?"accepted":"rejected",chosen,rejected});
 }
 return {dimension:input.dimension,results,accepted:results.filter(x=>x.status==="accepted").length,rejected:results.filter(x=>x.status==="rejected").length};
}

function selfTest(){
 const r=(a,b,c,d)=>({minX:a,minZ:b,maxX:c,maxZ:d});
 const lot=(id,b,rank=0,w=b)=>({id,rank,bounds:b,writeBounds:w});
 const cand=(id,lots,priority=0,margin=0,requireRoad=false)=>({id,lots,priority,margin,requireRoad});
 const snap={dimension:"minecraft:overworld",coverage:r(-8,-8,8,8),protected:[{id:"city",kind:"building",bounds:r(0,0,2,2)},{id:"street",kind:"road",bounds:r(3,-4,3,4)},{id:"rail",kind:"rail",bounds:r(-4,-4,-4,4)}],candidates:[]};
 const run=(...candidates)=>planReservations({...snap,candidates});
 const check=(v,m)=>{if(!v)throw Error(m)};
 const A=cand("a",[lot("overlap",r(1,1,1,1)),lot("roadside",r(4,0,5,1),1)],10,0,true);
 const B=cand("b",[lot("same",r(5,1,5,1)),lot("alternative",r(6,0,6,0),1)]);
 const p=run(A,B);
 check(p.accepted===2&&p.results[0].chosen.lot==="roadside"&&p.results[1].chosen.lot==="alternative","atomic alternative allocation");
 check(JSON.stringify(p)===JSON.stringify(run(B,A)),"input order independence");
 check(run(cand("x",[lot("x",r(5,0,5,0),0,r(2,0,5,0))])).rejected===1,"terrain envelope collision");
 check(run(cand("x",[lot("x",r(4,0,4,0))],0,1)).rejected===1,"margin protects road");
 check(run(cand("x",[lot("x",r(8,0,9,0))])).results[0].rejected[0].reason==="unknown_coverage","unknown fail closed");
 check(run(cand("x",[lot("x",r(6,0,6,0))],0,0,true)).results[0].rejected[0].reason==="no_road_frontage","frontage requirement");
 check(run(cand("x",[lot("x",r(-4,-1,-3,0))])).rejected===1,"rail protection negative coordinates");
 check(run(cand("x",[lot("x",r(-2,-2,-1,-1))])).accepted===1,"negative coordinates safe");
 const tie1=cand("a",[lot("x",r(6,0,6,0))]),tie2=cand("b",[lot("x",r(6,0,6,0))]);
 check(run(tie2,tie1).results[0].id==="a"&&run(tie2,tie1).accepted===1,"stable tie-break");
 let rejected=0;for(const c of [[A,A],[cand("x",[lot("x",r(4,0,5,0),0,r(4,0,4,0))])]]){try{run(...c)}catch(e){rejected++;}}
 check(rejected===2,"invalid duplicate and incomplete envelopes rejected");
 return 10;
}
if(require.main===module){
 const fs=require("node:fs");
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==="--self-test")console.log(JSON.stringify({assertions:selfTest(),passed:true}));
 else if(args.length===1)console.log(JSON.stringify(planReservations(JSON.parse(fs.readFileSync(args[0],"utf8"))),null,2));
 else throw Error("Usage: node dev/scripts/plan_lostcities_reservations.cjs --self-test | snapshot.json");
}
module.exports={planReservations,selfTest};
