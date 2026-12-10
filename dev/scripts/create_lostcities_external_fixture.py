#!/usr/bin/env python3
"""Create a deterministic, isolated Minecraft 1.21.1 external jigsaw fixture datapack."""
import gzip
import json
from pathlib import Path
import struct

NAMESPACE='id_fixture'
ASSET='id_fixture:marker_lot'
MARKER='minecraft:magenta_glazed_terracotta'
SIZE=(5,3,5)
# Distinct IDs at non-symmetric local coordinates independently qualify rotation.
ACCENTS={(0,0,0):'minecraft:lime_glazed_terracotta',
         (1,2,3):'minecraft:cyan_glazed_terracotta'}
MARKERS=(MARKER,*ACCENTS.values())
def marker_at(pos):return ACCENTS.get(tuple(pos),MARKER)
def string(s):
    b=s.encode('utf-8');return struct.pack('>H',len(b))+b
def tag(kind,name,payload):
    return bytes([kind])+string(name)+payload
def integer(name,n):return tag(3,name,struct.pack('>i',n))
def text(name,s):return tag(8,name,string(s))
def compound(*items):return b''.join(items)+b'\0'
def listing(name,kind,items):
    return tag(9,name,bytes([kind])+struct.pack('>i',len(items))+b''.join(items))
def ints(name,values):
    return listing(name,3,[struct.pack('>i',v) for v in values])
def template():
    # A solid volume with two independently identifiable asymmetric markers.
    blocks=[compound(ints('pos',(x,y,z)),integer('state',MARKERS.index(marker_at((x,y,z)))))
            for y in range(SIZE[1]) for z in range(SIZE[2]) for x in range(SIZE[0])]
    root=compound(integer('DataVersion',3955),ints('size',SIZE),
                  listing('palette',10,[compound(text('Name',name)) for name in MARKERS]),
                  listing('blocks',10,blocks),listing('entities',10,[]))
    return gzip.compress(b'\x0a\x00\x00'+root,mtime=0)
def create(world):
    # Exclusive directory creation. The caller must provide a fresh disposable world.
    world.mkdir(exist_ok=False)
    root=world/'datapacks'/'id-external-fixture'
    root.mkdir(parents=True,exist_ok=False)
    def write(rel,value):
        p=root/rel;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
    write('pack.mcmeta',{'pack':{'pack_format':48,'description':'Disposable Infinite Domain external marker fixture'}})
    base=f'data/{NAMESPACE}/worldgen'
    # In 1.21-era JigsawPlacement the root pieces are published only when size > 0.
    # No connector blocks exist, so depth one still yields exactly one piece.
    write(f'{base}/structure/marker_lot.json', {
        'type':'minecraft:jigsaw','biomes':'#minecraft:is_overworld',
        'step':'surface_structures','spawn_overrides':{},'terrain_adaptation':'none',
        'start_pool':f'{NAMESPACE}:marker_pool','size':1,
        'start_height':{'absolute':0},'project_start_to_heightmap':'WORLD_SURFACE_WG',
        'max_distance_from_center':16,'use_expansion_hack':False})
    write(f'{base}/template_pool/marker_pool.json', {
        'fallback':'minecraft:empty','elements':[{'weight':1,'element':{
            'element_type':'minecraft:single_pool_element','location':ASSET,
            'processors':'minecraft:empty','projection':'rigid'}}]})
    write(f'{base}/structure_set/marker_lots.json', {
        'structures':[{'structure':ASSET,'weight':1}],
        'placement':{'type':'minecraft:random_spread','spacing':3,'separation':1,'salt':743219}})
    p=root/f'data/{NAMESPACE}/structure/marker_lot.nbt';p.parent.mkdir(parents=True)
    with p.open('xb') as f:f.write(template())
    return root
