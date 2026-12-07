// Native Lost Cities 8.4.1 floor contract diagnostic (read-only).
// Source: McJtyMods/LostCities @ 1031e3dea09673fc8118ddbd7051eb5608eaa025
// BuildingInfo, ConditionContext, Scattered, BuildingRE.
// Models declared floor bounds, not terrain/rail-induced cellar truncation or
// inherited style constraints. Never an assertion of in-game placement.
// Run: node dev/scripts/audit_lostcities_native_floor_contract.js
// Or:  node dev/scripts/audit_lostcities_native_floor_contract.js --self-test
"use strict";
function matchingParts(parts, floor, floors) {
  return parts.filter(p => {
    if (p.floor !== undefined && p.floor !== floor) return false;
    if (p.top !== undefined && p.top !== (floor >= floors)) return false;
    if (p.ground !== undefined && p.ground !== (floor === 0)) return false;
    if (p.cellar !== undefined && p.cellar !== (floor < 0)) return false;
    if (p.range !== undefined) {
      const [lo, hi] = p.range.split(",").map(Number);
      if (!Number.isInteger(lo) || !Number.isInteger(hi) || floor < lo || floor > hi) return false;
    }
    return true;
  }).map(p => p.part);
}

function inspectCell(building, conversion) {
  const kind = conversion.scattered ? "scattered" : "city";
  const repeat = !!conversion.repeatable_storey;
  const issues = [];
  const min = building.minfloors, max = building.maxfloors;
  if (!Number.isInteger(min) || !Number.isInteger(max) || min < 0 || max < min || max > 256) {
    return {kind, repeat, issues:["invalid_floor_bounds"]};
  }
  const unsupported = building.parts.some(p => Object.keys(p).some(k => !["part","floor","range","top","ground","cellar"].includes(k)));
  if (unsupported) return {kind, repeat, issues:["unsupported_condition_for_static_model"]};
  const variants = [];
  const cellars = kind === "city" ? Math.max(0, building.maxcellars || 0) : 0;
  if (cellars > 256) return {kind,repeat,issues:["invalid_cellar_bounds"]};
  for (let count = min; count <= max; count++) {
    const floors = kind === "scattered" ? Math.max(1, count) : count;
    const first = kind === "city" ? -cellars : 0;
    const last = kind === "city" ? floors : floors - 1;
    const parts = [];
    for (let f = first; f <= last; f++) {
      const matches = matchingParts(building.parts, f, floors);
      parts.push({floor:f,matches});
      if (matches.length !== 1) issues.push(`floor_${f}_of_${floors}_has_${matches.length}_matches`);
    }
    variants.push({floors,parts});
  }
  if (!repeat && kind === "city") {
    const v = variants[0];
    const last = v.parts.at(-1), prev = v.parts.at(-2);
    if (last && prev && last.matches.length === 1 && last.matches[0] === prev.matches[0]) issues.push("duplicate_city_top_band");
    if (v.parts.length !== conversion.floor_bands) issues.push("city_band_count_differs_from_source");
  }
  if (kind === "city" && building.overrideFloors !== true) issues.push("profile_citystyle_floor_constraints_not_overridden");
  if (kind === "scattered" && repeat) issues.push("scattered_top_and_cellar_roles_not_supported_by_8_4_1");
  return {kind,repeat,issues:[...new Set(issues)],variants};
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
  const assertions=selfTest();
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
    if (missing.length) process.exitCode=1;
  }
}
module.exports={matchingParts,inspectCell,fixedContract,selfTest};
