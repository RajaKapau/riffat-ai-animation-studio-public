import bpy as b,numpy as np,json,struct,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
s=b.context.scene
face=s.objects['Face']
body=s.objects['Body']
raw=Path('../pinned.glb').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='12c2b97e95e700783a6a550dc0eee2d7880aeedccef9ae67bc4c5a2f0f2631a2'
g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
spring=g['extensions']['VRMC_springBone']
hair=[x for x in spring['springs'] if any('Hair' in g['nodes'][j['node']]['name'] for j in x['joints'])]
print('hair springs',len(hair),sum(len(x['joints']) for x in hair))
assert g['extensions']['VRMC_vrm']['meta']==json.load(open('meta.json'))
json.dump(spring,open('spring.json','w'),indent=1)
materials={}
for m in b.data.materials:
    if not m.users:continue
    nodes=m.node_tree.nodes
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    src=output.inputs[0].links[0].from_node
    mix=src.inputs[0].links[0].from_node
    assert src.type=='EMISSION' and mix.type=='MIX_RGB'
    assert mix.inputs[0].links[0].from_node.operation=='LESS_THAN'
    im=mix.inputs[1].links[0].from_node.image
    assert im.packed_file and im.size[0]>0
    materials[m.name]=[im.name,list(im.size),hashlib.sha256(im.packed_file.data).hexdigest()]
print('materials',len(materials))
keys=face.data.shape_keys
s.frame_set(1)
keys.animation_data_clear()
blink=keys.key_blocks['Face_Blendshape.Fcl_EYE_Close']
smile=keys.key_blocks['Face_Blendshape.Fcl_MTH_Fun']
def pose(x,y):
    blink.value=x
    smile.value=y
    b.context.view_layer.update()
    a=np.empty(len(face.data.vertices)*3,np.float32)
    face.evaluated_get(b.context.evaluated_depsgraph_get()).data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)
neutral=pose(0,0)
seq=[]
for x,y in [(0,0),(.5,0),(1,0),(.5,0),(0,0),(0,.5),(0,1),(0,.5),(0,0)]:
    dist=np.linalg.norm(pose(x,y)-neutral,axis=1)*1000
    seq.append([x,y,int((dist>.01).sum()),float(dist.max())])
print(seq)
assert seq[2][3]>1 and seq[6][3]>1 and seq[-1][3]<.001
# Inter-leg triangle overlap on distinct dominant left/right leg surfaces.
ids={}
for side in 'LR':
    vids={v.index for v in body.data.vertices if any(g.weight>.45 and body.vertex_groups[g.group].name in ['J_Bip_'+side+'_'+k for k in ['UpperLeg','LowerLeg','Foot','ToeBase']] for g in v.groups)}
    ids[side]=[tuple(p.vertices) for p in body.data.polygons if set(p.vertices)<=vids]
hits={}
for name in ['base','revised']:
    a=np.load(name+'.npy')
    hits[name]={}
    for f in range(66,76):
        verts=a[f-1,:len(body.data.vertices)].tolist()
        L,R=[BVHTree.FromPolygons(verts,ids[k]) for k in 'LR']
        hits[name][f]=len(L.overlap(R))
print(hits)
json.dump(dict(materials=materials,seq=seq,hits=hits),open('checks.json','w'),indent=1)
