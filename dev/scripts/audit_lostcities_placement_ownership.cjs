#!/usr/bin/env node
// Read-only inventory of central Lost Cities/native structure ownership.
// Does not resolve third-party datapack tag contributions or runtime avoidance.
"use strict";
function classify(id,definition,disabledTag,disabledTagValues,avoided){
 if(!definition)return "missing_definition";
 if(definition.biomes===disabledTag&&disabledTagValues.length===0)return "native_biome_gated";
 return avoided.has(id)?"native_avoidance_configured":"native_avoidance_missing";
}
function selfTest(){
 const tag="#infinite_domain:disabled_primitive_wasteland_settlements",id="infinite_domain:wasteland/church";
 const checks=[
 classify(id,{biomes:tag},tag,[],new Set())==="native_biome_gated",
 classify(id,{biomes:tag},tag,["minecraft:plains"],new Set())==="native_avoidance_missing",
 classify(id,{biomes:"#minecraft:is_overworld"},tag,[],new Set([id]))==="native_avoidance_configured",
 classify(id,{biomes:"#minecraft:is_overworld"},tag,[],new Set())==="native_avoidance_missing",
 classify(id,null,tag,[],new Set())==="missing_definition"
 ];
 if(checks.some(x=>!x))throw Error("ownership classification test failed");
 return checks.length;
}
if(require.main===module){
 const fs=require("node:fs"),path=require("node:path");
 const assertions=selfTest();
 if(process.argv.includes("--self-test"))console.log(JSON.stringify({assertions,passed:true}));
 else{
  const root=path.resolve(__dirname,"../..");
  const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
  const base="kubejs/data/infinite_domain/";
  const tag="#infinite_domain:disabled_primitive_wasteland_settlements";
  const values=read(base+"tags/worldgen/biome/disabled_primitive_wasteland_settlements.json").values;
  if(!Array.isArray(values))throw Error("Invalid disabled biome tag");
  const prod=read("dev/docs/production-pool-compilation.json");
  const active=new Set(prod.approved_structure_ids);
  const config=fs.readFileSync(path.join(root,"defaultconfigs/lostcities-server.toml"),"utf8");
  const list=config.match(/^\s*avoidStructures\s*=\s*(\[[^\n]+\])\s*$/m);
  if(!list)throw Error("Missing single-line avoidStructures list");
  const avoided=new Set(JSON.parse(list[1]));
  const dir=base+"worldgen/structure_set/wasteland";
  const rows=[];
  for(const name of fs.readdirSync(path.join(root,dir)).filter(n=>n.endsWith(".json")).sort()){
   for(const entry of read(dir+"/"+name).structures){
    const id=entry.structure;
    if(typeof id!=="string"||!id.startsWith("infinite_domain:wasteland/"))continue;
    const slug=id.split("/").at(-1);
    const filename=base+"worldgen/structure/wasteland/"+slug+".json";
    const def=fs.existsSync(path.join(root,filename))?read(filename):null;
    rows.push({id,set:name,alsoLostCities:active.has("infinite_domain:"+slug),biomes:def?.biomes??null,terrainAdaptation:def?.terrain_adaptation??null,status:classify(id,def,tag,values,avoided)});
   }
  }
  const counts={};for(const row of rows)counts[row.status]=(counts[row.status]||0)+1;
  const dual=rows.filter(r=>r.alsoLostCities);
  const unprotected=rows.filter(r=>r.status==="native_avoidance_missing"||r.status==="missing_definition");
  console.log(JSON.stringify({scope:"central pack structure sets only; biome gates are static, not runtime guarantees",assertions,counts,dualRegistrations:dual.length,dualNativeNotGated:dual.filter(r=>r.status!=="native_biome_gated").length,avoidanceMissing:unprotected.length,rows},null,2));
  if(process.argv.includes("--strict")&&unprotected.length)process.exitCode=1;
 }
}
module.exports={classify,selfTest};
