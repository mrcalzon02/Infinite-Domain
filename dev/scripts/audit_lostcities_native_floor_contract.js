// Native Lost Cities 8.4.1 floor contract diagnostic (read-only).
// Source: McJtyMods/LostCities @ 1031e3dea09673fc8118ddbd7051eb5608eaa025
// BuildingInfo, ConditionContext, Scattered, BuildingRE.
// Models declared floor bounds, not terrain/rail-induced cellar truncation or
// inherited style constraints. Never an assertion of in-game placement.
// Run: node dev/scripts/audit_lostcities_native_floor_contract.js
// Or:  node dev/scripts/audit_lostcities_native_floor_contract.js --self-test
// Use --strict for a nonzero exit when placement findings exist.
"use strict";
function matchingParts(parts, floor, floors) {
  return parts.filter(p => {
    if (p.floor !== undefined && p.floor !== floor) return false;
    if (p.top !== undefined && p.top !== (floor >= floors)) return false;
    if (p.ground !== undefined && p.ground !== (floor === 0)) return false;
    if (p.cellar !== undefined && p.cellar !== (floor < 0)) return false;
    if (p.range !== undefined) {
      if(typeof p.range!=="string"||! /^-?\d+,-?\d+$/.test(p.range))return false;
      const [lo, hi] = p.range.split(",").map(Number);
      if (!Number.isSafeInteger(lo) || !Number.isSafeInteger(hi) || floor < lo || floor > hi) return false;
    }
    return true;
  }).map(p => p.part);
}

function inspectCell(building, conversion) {
  const kind=conversion.scattered?"scattered":"city", repeat=!!conversion.repeatable_storey,issues=[];
  const min=building.minfloors,max=building.maxfloors;
  if(!Number.isInteger(min)||!Number.isInteger(max)||min<0||max<min||max>256)return {kind,repeat,issues:["invalid_floor_bounds"]};
  const low=building.mincellars??0,high=building.maxcellars??0;
  if(!Number.isInteger(low)||!Number.isInteger(high)||low<0||high<low||high>256)return {kind,repeat,issues:["invalid_cellar_bounds"]};
  if(!Array.isArray(building.parts)||building.parts.length===0||building.parts.some(p=>!p||typeof p!=="object"||typeof p.part!=="string"||!p.part))return {kind,repeat,issues:["invalid_part_references"]};
  if(building.parts.some(p=>Object.keys(p).some(k=>!["part","floor","range","top","ground","cellar"].includes(k))))return {kind,repeat,issues:["unsupported_condition_for_static_model"]};
  if(building.parts.some(p=>(p.floor!==undefined&&!Number.isInteger(p.floor))||["top","ground","cellar"].some(k=>p[k]!==undefined&&typeof p[k]!=="boolean")||(p.range!==undefined&&(typeof p.range!=="string"||! /^-?\d+,-?\d+$/.test(p.range)||p.range.split(",").map(Number).some(n=>!Number.isSafeInteger(n))||Number(p.range.split(",")[0])>Number(p.range.split(",")[1])))))return {kind,repeat,issues:["invalid_part_conditions"]};
  const variants=[];
  if(kind==="scattered"&&(low!==0||high!==0))issues.push("scattered_cellars_not_supported");
  // Bound diagnostics; never silently accept an unchecked combination.
  if((max-min+1)*(kind==="city"?high-low+1:1)>1024)return {kind,repeat,issues:["floor_cellar_combination_limit"]};
  for(let count=min;count<=max;count++){
    const floors=kind==="scattered"?Math.max(1,count):count;
    for(let cellars=kind==="city"?low:0;cellars<=(kind==="city"?high:0);cellars++){
      const parts=[];
      for(let f=-cellars;f<=(kind==="city"?floors:floors-1);f++){
        const matches=matchingParts(building.parts,f,floors);
        parts.push({floor:f,matches});
        if(matches.length!==1)issues.push(`floor_${f}_of_${floors}_cellars_${cellars}_has_${matches.length}_matches`);
      }
      if(!repeat){
        if(parts.length!==conversion.floor_bands)issues.push(`${kind}_band_count_differs_from_source`);
        if(kind==="city"){
          const last=parts.at(-1),prev=parts.at(-2);
          if(last&&prev&&last.matches.length===1&&prev.matches.length===1&&last.matches[0]===prev.matches[0])issues.push("duplicate_city_top_band");
        }
      }
      variants.push({floors,cellars,parts});
    }
  }
  if(!repeat&&(min!==max||low!==high||low!==0))issues.push("fixed_structure_has_variable_or_cellar_bounds");
  if(kind==="city"&&building.overrideFloors!==true)issues.push("profile_citystyle_floor_constraints_not_overridden");
  if(kind==="scattered"&&repeat)issues.push("scattered_top_and_cellar_roles_not_supported_by_8_4_1");
  return {kind,repeat,issues:[...new Set(issues)],variants};
}

function additionalSelfTest(){
 const check=(v,m)=>{if(!v)throw Error(m)};
 const base={minfloors:2,maxfloors:2,mincellars:0,maxcellars:0,overrideFloors:true,parts:[{floor:0,part:"a"},{floor:1,part:"b"},{floor:2,part:"c"}]};
 const city={floor_bands:3};
 check(inspectCell(base,city).issues.length===0,"valid city");
 check(inspectCell({...base,maxfloors:3,parts:[...base.parts,{floor:3,part:"d"}]},city).issues.includes("city_band_count_differs_from_source"),"later floor count");
 check(inspectCell({...base,parts:base.parts.slice(0,2)},{...city,scattered:"s"}).issues.includes("scattered_band_count_differs_from_source"),"short scattered");
 check(inspectCell({...base,maxcellars:-1},city).issues.includes("invalid_cellar_bounds"),"negative cellar");
 check(inspectCell({...base,parts:null},city).issues.includes("invalid_part_references"),"missing parts");
 check(inspectCell({...base,parts:[{range:42,part:"a"}]},city).issues.includes("invalid_part_conditions"),"non-string range");
 check(inspectCell({...base,parts:[{range:"3,1",part:"a"}]},city).issues.includes("invalid_part_conditions"),"reversed range");
 const varied=inspectCell({...base,maxcellars:1,parts:[...base.parts,{floor:-1,part:"basement"}]},city);
 check(varied.variants.length===2&&varied.issues.includes("fixed_structure_has_variable_or_cellar_bounds"),"all cellar counts");
 check(inspectCell({...base,parts:[{floor:0,part:""}]},city).issues.includes("invalid_part_references"),"empty part");
 return 9;
}

function fixedContract(partIds, scattered, emptyTop) {
  if (!partIds.length) throw Error("no authored parts");
  const parts = partIds.map((part,floor)=>({floor,part}));
  let count = partIds.length;
  if (!scattered) {
    if (count === 1) {
      if (!emptyTop) throw Error("one-band city asset requires explicit empty top");
      parts.push({floor:1,part:emptyTop});
    } else count--;
  }
  return {mincellars:0,maxcellars:0,minfloors:count,maxfloors:count,overrideFloors:!scattered,parts};
}

function selfTest() {
  const check=(v,m)=>{if(!v) throw Error(m);};
  const src={floor_bands:3,scattered:null};
  const old={minfloors:3,maxfloors:3,parts:[{floor:0,part:"a"},{floor:1,part:"b"},{floor:2,part:"c"},{range:"3,2147483647",part:"c"}]};
  check(inspectCell(old,src).issues.includes("duplicate_city_top_band"),"duplicate detection");
  check(inspectCell(fixedContract(["a","b","c"],false),src).issues.length===0,"fixed city");
  check(inspectCell(fixedContract(["a","b","c"],true),{...src,scattered:"s"}).issues.length===0,"fixed scattered");
  check(matchingParts([{top:true,part:"roof"}],3,3).length===1,"city top");
  check(matchingParts([{top:true,part:"roof"}],2,3).length===0,"scattered last is not top");
  const one=fixedContract(["a"],false,"empty");
  check(one.parts[1].part==="empty"&&one.minfloors===1,"one-band fallback");
  const overlap={...old,parts:[...old.parts,{part:"any"}]};
  check(inspectCell(overlap,src).issues.some(i=>i.includes("_2_matches")),"overlap detection");
  return 7;
}

if (require.main === module) {
  const fs=require("node:fs"), path=require("node:path");
  const root=path.resolve(__dirname,"../..");
  const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
  const base="kubejs/data/infinite_domain/lostcities";
  const assertions=selfTest()+additionalSelfTest();
  if (process.argv.includes("--self-test")) {
    console.log(JSON.stringify({assertions,passed:true}));
  } else {
    const production=read("dev/docs/production-pool-compilation.json");
    const conversions=read("dev/docs/lostcities-conversion-report.json");
    const ids=new Set([...production.approved_structure_ids,...production.regional_citystyle_resources.map(x=>x.replace("converted/",""))]);
    const results=[];
    for (const conversion of conversions.structures.filter(c=>ids.has(c.structure_id))) {
      const multi=read(base+"/multibuildings/"+conversion.multibuilding.split(":")[1]+".json");
      const cells=[];
      for (const column of multi.buildings) for (const id of column) {
        const building=read(base+"/buildings/"+id.split(":")[1]+".json");
        const result=inspectCell(building,conversion);
        // One-band city assets can use one normal band plus a genuinely blank
        // top; review that special case separately, not as a duplicate roof.
        cells.push({id,issues:result.issues});
      }
      results.push({id:conversion.structure_id,kind:conversion.scattered?"scattered":"city",cells});
    }
    const missing=[...ids].filter(id=>!results.some(r=>r.id===id));
    console.log(JSON.stringify({assertions,missing,assets:results.length,cells:results.reduce((n,r)=>n+r.cells.length,0),assetsWithFindings:results.filter(r=>r.cells.some(c=>c.issues.length)).length,results},null,2));
    if (missing.length || (process.argv.includes("--strict") && results.some(r=>r.cells.some(c=>c.issues.length)))) process.exitCode=1;
  }
}
module.exports={matchingParts,inspectCell,fixedContract,selfTest};
