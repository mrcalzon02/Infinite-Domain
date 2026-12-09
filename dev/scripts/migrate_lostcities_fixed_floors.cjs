#!/usr/bin/env node
// Fixed-floor migration. Dry run by default; authored parts remain untouched.
"use strict";
function migrateFixedBuilding(building,bands,scattered){
  if(!Number.isInteger(bands)||bands<(scattered?1:2))throw Error("unsupported authored band count");
  if(building.mincellars!==0||building.maxcellars!==0||!Array.isArray(building.parts))throw Error("not a fixed cellar-free building");
  const authored=building.parts.slice(0,bands);
  if(authored.length!==bands||authored.some((p,i)=>!p||p.floor!==i||typeof p.part!=="string"||!p.part||Object.keys(p).length!==2))throw Error("unexpected authored floor references");
  const count=scattered?bands:bands-1;
  if(building.parts.length===bands&&building.minfloors===count&&building.maxfloors===count&&(scattered||building.overrideFloors===true))return {changed:false,building};
  const fallback=building.parts[bands];
  if(building.parts.length!==bands+1||building.minfloors!==bands||building.maxfloors!==bands||!fallback||Object.keys(fallback).length!==2||fallback.range!==`${bands},2147483647`||fallback.part!==authored[bands-1].part)throw Error("unrecognized legacy floor contract");
  return {changed:true,building:{...building,minfloors:count,maxfloors:count,...(scattered?{}:{overrideFloors:true}),parts:authored}};
}
function selfTest(){
 const check=(v,m)=>{if(!v)throw Error(m)};
 const fixture={mincellars:0,maxcellars:0,minfloors:3,maxfloors:3,parts:[{floor:0,part:"a"},{floor:1,part:"b"},{floor:2,part:"c"},{range:"3,2147483647",part:"c"}]};
 const c=migrateFixedBuilding(fixture,3,false);
 check(c.changed&&c.building.minfloors===2&&c.building.maxfloors===2&&c.building.overrideFloors===true,"city bounds");
 check(JSON.stringify(c.building.parts)===JSON.stringify(fixture.parts.slice(0,3)),"preserved part references");
 check(!migrateFixedBuilding(c.building,3,false).changed,"city idempotence");
 const s=migrateFixedBuilding(fixture,3,true);
 check(s.changed&&s.building.minfloors===3&&s.building.maxfloors===3&&s.building.parts.length===3,"scattered bounds");
 check(!migrateFixedBuilding(s.building,3,true).changed,"scattered idempotence");
 check(fixture.parts.length===4&&fixture.minfloors===3,"input immutable");
 let rejected=0;
 for(const malformed of [{...fixture,parts:[...fixture.parts.slice(0,3),{range:"3,2147483647",part:"wrong"}]},{...fixture,mincellars:1},{...fixture,parts:[fixture.parts[1],fixture.parts[0],...fixture.parts.slice(2)]}]){
   try{migrateFixedBuilding(malformed,3,false)}catch(e){rejected++;}
 }
 check(rejected===3,"malformed contracts rejected");
 return 9;
}

if(require.main===module){
 const fs=require("node:fs"),path=require("node:path");
 const args=process.argv.slice(2);
 if(args.includes("--self-test")){console.log(JSON.stringify({assertions:selfTest(),passed:true}));}
 else{
  const apply=args.includes("--apply");
  const slugs=args.filter(a=>a!=="--apply");
  if(!slugs.length||slugs.some(s=>!(/^[a-z0-9_]+$/).test(s))||new Set(slugs).size!==slugs.length)throw Error("Usage: node dev/scripts/migrate_lostcities_fixed_floors.cjs [--apply] <structure_slug> ... (default dry run)");
  const root=path.resolve(__dirname,"../.."),base="kubejs/data/infinite_domain/lostcities/";
  const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
  const report=read("dev/docs/lostcities-conversion-report.json"),plan=[],summary=[];
  for(const slug of slugs){
   const c=report.structures.find(x=>x.structure_id==="infinite_domain:"+slug);
   if(!c||c.repeatable_storey)throw Error("Missing or repeatable structure: "+slug);
   const m=read(base+"multibuildings/converted/"+slug+".json");
   if(m.dimx!==c.chunk_footprint[0]||m.dimz!==c.chunk_footprint[1]||m.buildings.length!==m.dimx||m.buildings.some(col=>col.length!==m.dimz)||new Set(m.buildings.flat()).size!==m.dimx*m.dimz)throw Error("Invalid multibuilding grid: "+slug);
   let changed=0;
   for(const id of m.buildings.flat()){
    if(!id.startsWith("infinite_domain:converted/"+slug+"_c")||!/^infinite_domain:converted\/[a-z0-9_]+_c\d+_\d+$/.test(id))throw Error("Unexpected cell ID: "+id);
    const p=base+"buildings/"+id.split(":")[1]+".json";
    const r=migrateFixedBuilding(read(p),c.floor_bands,!!c.scattered);
    if(r.changed){plan.push({p,building:r.building});changed++;}
   }
   summary.push({slug,kind:c.scattered?"scattered":"city",cells:m.dimx*m.dimz,changed});
  }
  // Preflight every selected cell before modifying any file.
  if(apply)for(const item of plan)fs.writeFileSync(path.join(root,item.p),JSON.stringify(item.building,null,2)+"\n","utf8");
  console.log(JSON.stringify({mode:apply?"apply":"dry-run",changes:plan.length,structures:summary},null,2));
 }
}
module.exports={migrateFixedBuilding,selfTest};
