#!/usr/bin/env node
// Read-only structure inventory; Python stdlib handles ZIP/JAR extraction.
"use strict";
function inventory(records,cityBiomes,overworldBiomes,avoided=[]){
 const idx=new Map(),warnings=[];
 const sorted=x=>[...x].sort();
 for(const r of records){
  if(!r||!["structure","structure_set","biome_tag"].includes(r.kind)||typeof r.id!=="string"||typeof r.source!=="string"||!r.data||typeof r.data!=="object")throw Error("invalid inventory record");
  const k=r.kind+"|"+r.id;
  if(!idx.has(k))idx.set(k,[]);
  idx.get(k).push(r);
 }
 function effective(kind,id){
  const all=idx.get(kind+"|"+id)||[],loose=all.filter(r=>r.layer==="kubejs");
  // KubeJS is the intended pack override; other runtime datapack priorities are not established here.
  const selected=loose.length?loose:all;
  return {record:selected.length===1?selected[0]:null,sources:all.map(r=>r.source).sort(),ambiguous:selected.length>1};
 }
 function flatten(value,stack=new Set()){
  if(typeof value!=="string"||!value)return {values:new Set(),unknown:true};
  if(!value.startsWith("#"))return {values:new Set([value]),unknown:false};
  const id=value.slice(1);
  if(stack.has(id))return {values:new Set(),unknown:true};
  const entries=idx.get("biome_tag|"+id)||[];
  if(!entries.length)return {values:new Set(),unknown:true};
  // Union conservatively: replace and optional contributions require real reload ordering.
  const vals=new Set(),next=new Set([...stack,id]);
  let unknown=entries.some(r=>r.data.replace===true)&&entries.length>1;
  for(const r of entries){
   if(!Array.isArray(r.data.values)){unknown=true;continue;}
   for(const v of r.data.values){
    const child=flatten(typeof v==="string"?v:v?.id,next);
    child.values.forEach(x=>vals.add(x));unknown||=child.unknown;
   }
  }
  return {values:vals,unknown};
 }
 const city=new Set(cityBiomes),overworld=new Set(overworldBiomes),avoid=new Set(avoided),sets=new Map();
 for(const k of sorted(idx.keys()).filter(k=>k.startsWith("structure_set|"))){
  const id=k.slice("structure_set|".length),e=effective("structure_set",id);
  if(e.ambiguous)warnings.push({id,reason:"ambiguous_structure_set"});
  const selected=e.record?[e.record]:(idx.get(k)||[]);
  for(const r of selected){
   if(!Array.isArray(r.data.structures)){warnings.push({id,reason:"invalid_structure_set",source:r.source});continue;}
   for(const entry of r.data.structures){
    if(typeof entry?.structure!=="string")continue;
    if(!sets.has(entry.structure))sets.set(entry.structure,[]);
    sets.get(entry.structure).push({id,weight:entry.weight??null,placement:r.data.placement??null,source:r.source,ambiguous:e.ambiguous});
   }
  }
 }
 const rows=[];
 for(const id of sorted(sets.keys())){
  const e=effective("structure",id),d=e.record?.data;
  const filters=typeof d?.biomes==="string"?[d.biomes]:Array.isArray(d?.biomes)?d.biomes:[];
  const resolved=new Set();let unknown=!d||!filters.length||e.ambiguous;
  for(const filter of filters){const f=flatten(filter);f.values.forEach(v=>resolved.add(v));unknown||=f.unknown;}
  const cityOverlap=sorted([...resolved].filter(v=>city.has(v))),overworldOverlap=sorted([...resolved].filter(v=>overworld.has(v)));
  const membership=sets.get(id);
  unknown||=membership.some(s=>s.ambiguous);
  const status=cityOverlap.length?"potential_city_overlap":unknown?"unresolved_biome_or_definition":overworldOverlap.length?"overworld_outside_city_tag":"no_known_overworld_biome";
  rows.push({id,status,unknown,cityOverlap,overworldOverlap,biomeFilters:filters,type:d?.type??null,step:d?.step??null,terrainAdaptation:d?.terrain_adaptation??null,startPool:d?.start_pool??null,maxDistanceFromCenter:d?.max_distance_from_center??null,size:d?.size??null,avoidanceConfigured:avoid.has(id),definitionSources:e.sources,selectedDefinition:e.record?.source??null,sets:membership,footprintStatus:"requires_generated_piece_bounds"});
 }
 const counts={};for(const r of rows)counts[r.status]=(counts[r.status]||0)+1;
 return {rows,counts,warnings};
}

function selfTest(){
 const r=(kind,id,data,layer="jar",source="fixture.jar")=>({kind,id,data,layer,source});
 const a="mod:a",b="mod:b",c="mod:c",d="mod:d";
 const s=r("structure_set","mod:set",{structures:[{structure:a},{structure:b},{structure:c},{structure:d}],placement:{type:"minecraft:random_spread",spacing:40}});
 const defs=[s,r("structure",a,{biomes:"#mod:city",type:"minecraft:jigsaw",terrain_adaptation:"beard_box"}),r("biome_tag","mod:city",{values:["#mod:land"]}),r("biome_tag","mod:land",{values:["city:plain"]}),r("structure",b,{biomes:"#mod:missing"}),r("structure",c,{biomes:"city:plain"}),r("structure",c,{biomes:"mod:moon"},"kubejs","pack/c.json"),r("structure",d,{biomes:"#mod:cycle"}),r("biome_tag","mod:cycle",{values:["#mod:cycle"]})];
 const o=inventory(defs,["city:plain"],["city:plain"],[a]);
 const find=(id)=>o.rows.find(x=>x.id===id),check=(v,m)=>{if(!v)throw Error(m)};
 check(find(a).status==="potential_city_overlap"&&find(a).avoidanceConfigured,"nested tag/avoidance");
 check(find(b).status==="unresolved_biome_or_definition","unknown tag");
 check(find(c).status==="no_known_overworld_biome"&&find(c).definitionSources.length===2,"loose override");
 check(find(d).unknown,"tag cycle");
 check(find(a).footprintStatus==="requires_generated_piece_bounds","no fabricated dimensions");
 const override=r("structure_set","mod:set",{structures:[{structure:b}]},"kubejs","pack/set.json");
 check(inventory([...defs,override],["city:plain"],["city:plain"]).rows.length===1,"set override");
 const ambiguous=r("structure",a,{biomes:"city:plain"},"jar","other.jar");
 check(inventory([...defs,ambiguous],["city:plain"],["city:plain"]).rows.find(x=>x.id===a).unknown,"ambiguous definition");
 const replace=r("biome_tag","mod:land",{replace:true,values:["mod:moon"]},"kubejs","tag.json");
 check(inventory([...defs,replace],["city:plain"],["city:plain"]).rows.find(x=>x.id===a).unknown,"uncertain tag replacement");
 return 8;
}
const EXTRACTOR="\nimport json, pathlib, re, sys, zipfile\nroot = pathlib.Path(sys.argv[1])\nmods = pathlib.Path(sys.argv[2])\nrx = re.compile(r\"^data/([^/]+)/(worldgen/structure|worldgen/structure_set|tags/worldgen/biome)/(.+)\\.json$\")\nkinds = {\"worldgen/structure\":\"structure\",\"worldgen/structure_set\":\"structure_set\",\"tags/worldgen/biome\":\"biome_tag\"}\nrecords, errors, nested = [], [], []\ndef ingest(name, raw, source, layer):\n    m = rx.fullmatch(name)\n    if not m: return\n    try:\n        data = json.loads(raw.decode(\"utf-8-sig\"))\n        if not isinstance(data, dict): raise ValueError(\"expected JSON object\")\n        records.append({\"kind\":kinds[m[2]],\"id\":m[1]+\":\"+m[3],\"source\":source,\"layer\":layer,\"data\":data})\n    except (ValueError, UnicodeError) as e:\n        errors.append({\"source\":source,\"error\":str(e)})\njars = sorted(mods.glob(\"*.jar\"))\nfor jar in jars:\n    try:\n        with zipfile.ZipFile(jar) as z:\n            for name in sorted(z.namelist()):\n                if name.startswith(\"META-INF/jarjar/\") and name.endswith(\".jar\"): nested.append(jar.name+\"!\"+name)\n                if rx.fullmatch(name): ingest(name,z.read(name),jar.name+\"!\"+name,\"jar\")\n    except (OSError, zipfile.BadZipFile, RuntimeError) as e:\n        errors.append({\"source\":str(jar),\"error\":str(e)})\nfor p in sorted((root/\"kubejs\"/\"data\").rglob(\"*.json\")):\n    name = p.relative_to(root/\"kubejs\").as_posix()\n    if rx.fullmatch(name):\n        try: ingest(name,p.read_bytes(),p.relative_to(root).as_posix(),\"kubejs\")\n        except OSError as e: errors.append({\"source\":str(p),\"error\":str(e)})\nprint(json.dumps({\"records\":records,\"errors\":errors,\"nestedJarsNotScanned\":nested,\"jarCount\":len(jars)}))\n";

if(require.main===module){
 const fs=require("node:fs"),path=require("node:path"),cp=require("node:child_process");
 const args=process.argv.slice(2);
 if(args.length===1&&args[0]==="--self-test")console.log(JSON.stringify({assertions:selfTest(),passed:true}));
 else{
  const root=path.resolve(__dirname,"../..");
  let mods=path.join(root,"mods"),python=process.platform==="win32"?"python":"python3";
  for(let i=0;i<args.length;i++){
   if(args[i]==="--mods"&&args[i+1])mods=path.resolve(args[++i]);
   else if(args[i]==="--python"&&args[i+1])python=args[++i];
   else throw Error("Usage: node dev/scripts/inventory_lostcities_external_structures.cjs [--mods path] [--python executable] | --self-test");
  }
  const extracted=JSON.parse(cp.execFileSync(python,["-c",EXTRACTOR,root,mods],{encoding:"utf8",maxBuffer:128*1024*1024}));
  const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
  const city=read("kubejs/data/infinite_domain/tags/worldgen/biome/lostcities_city_biomes.json").values;
  const source=read("kubejs/data/minecraft/worldgen/world_preset/normal.json").dimensions["minecraft:overworld"].generator.biome_source;
  const overworld=[...new Set([source.fallback,...(source.rules||[]).map(r=>r.biome)].filter(v=>typeof v==="string"))];
  const config=fs.readFileSync(path.join(root,"defaultconfigs/lostcities-server.toml"),"utf8");
  const list=config.match(/^\s*avoidStructures\s*=\s*(\[[^\n]+\])\s*$/m);
  if(!list)throw Error("Missing avoidance list");
  const result=inventory(extracted.records,city,overworld,JSON.parse(list[1]));
  console.log(JSON.stringify({scope:"JAR and loose KubeJS static inventory; not effective runtime registries",jarCount:extracted.jarCount,complete:false,errors:extracted.errors,nestedJarsNotScanned:extracted.nestedJarsNotScanned,limitations:["No vanilla builtin pack or other enabled datapacks","Tag replacement priority not resolved","No code-registered structures or generated piece bounds","Biome reachability does not prove generation"],...result},null,2));
  if(!extracted.jarCount||extracted.errors.length)process.exitCode=1;
 }
}
module.exports={inventory,selfTest};
