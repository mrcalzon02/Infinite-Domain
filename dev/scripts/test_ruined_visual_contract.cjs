#!/usr/bin/env node
// Source-only regression: does not claim Minecraft model baking or visual acceptance.
const fs = require('node:fs');
const path = require('node:path');
function audit(visual,registry){
  const contract=JSON.parse(visual.match(/const RUINED_VISUAL_CONTRACT = (\{[\s\S]*?\n\})\s*ClientEvents/)[1]);
  const definitions=[...registry.matchAll(/\{\s*id:\s*'([^']+)'[^}]*\}/g)].map(m=>({id:m[1],source:m[0].match(/sourceModel:\s*'([^']+)'/)[1],horizontal:/horizontal:\s*true/.test(m[0]),face:/attachFace:\s*true/.test(m[0])}));
  const errors=[];const check=(condition,message)=>{if(!condition)errors.push(message)};
  check(definitions.length===18 && new Set(definitions.map(d=>d.id)).size===18,"expected 18 unique registry IDs");
  check(Object.keys(contract).length===definitions.length,"visual/registry count mismatch");
  let variants=0,multipart=0;
  for(const d of definitions){
    const v=contract[d.id];check(!!v,"missing model "+d.id);if(!v)continue;
    check(v.parent===d.source,"parent mismatch "+d.id);
    const state=v.blockstate;
    if(d.id==="ruined_brewing_stand"){
      const expected=["kubejs:block/ruined_brewing_stand","minecraft:block/brewing_stand_empty0","minecraft:block/brewing_stand_empty1","minecraft:block/brewing_stand_empty2"];
      const parts=state.multipart||[];multipart+=parts.length;
      check(JSON.stringify(parts.map(p=>p.apply.model))===JSON.stringify(expected)&&parts.every(p=>!p.when),"brewing stand multipart mismatch");
    }else{
      const directions=["east","north","south","west"];
      const keys=d.face?["ceiling","floor","wall"].flatMap(f=>directions.map(x=>"face="+f+",facing="+x)):d.horizontal?directions.map(x=>"facing="+x):[""];
      const actual=state.variants||{};variants+=Object.keys(actual).length;
      check(JSON.stringify(Object.keys(actual).sort())===JSON.stringify(keys.sort()),"state coverage mismatch "+d.id);
      for(const [key,value] of Object.entries(actual)){
        check(value.model==="kubejs:block/"+d.id,"model namespace mismatch "+d.id+" "+key);
        for(const axis of ["x","y"])check(value[axis]===undefined||[0,90,180,270].includes(value[axis]),"invalid rotation "+d.id+" "+key);
      }
    }
  }
  check(!/destroy_stage|damage_shell/i.test(JSON.stringify(contract)),"permanent damage overlay detected");
  check(visual.includes("event.json(`kubejs:blockstates/${id}.json`")&&visual.includes("event.json(`kubejs:models/block/${id}.json`")&&visual.includes("event.json(`kubejs:models/item/${id}.json`"),"generated asset namespace contract missing");
  return {blocks:definitions.length,variants,multipart,errors};
}
const root=path.resolve(__dirname,'../..');
const result=audit(fs.readFileSync(path.join(root,'kubejs/client_scripts/ruined_worldgen_assets.js'),'utf8'),fs.readFileSync(path.join(root,'kubejs/startup_scripts/ruined_worldgen_furnaces.js'),'utf8'));
console.log(JSON.stringify(result,null,2));
process.exitCode=result.errors.length?1:0;
