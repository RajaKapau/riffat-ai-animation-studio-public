import bpy as b, hashlib, json, struct, math
from mathutils import Vector as V, Quaternion as Q
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
def check(name,sha):
    raw=(D/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha
    return raw
raw=check('pinned.glb','12c2b97e95e700783a6a550dc0eee2d7880aeedccef9ae67bc4c5a2f0f2631a2')
check('Dance.blend','2aded8fdc766cdada931b8b89a91bcba2010ea7d13a936294ab0a38621282d6b')
g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
vr=g['extensions']['VRMC_vrm']
(D/'meta.json').write_text(json.dumps(vr['meta'],indent=2))
names={k:g['nodes'][v['node']]['name'] for k,v in vr['humanoid']['humanBones'].items()}
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(D/'pinned.glb'),bone_heuristic='BLENDER')
s=b.context.scene
for o in list(s.objects):
    if o.name not in ['Root','Face','Body','Hair']:
        b.data.objects.remove(o,do_unlink=True)
rig=s.objects['Root']
rig.name='Riffat.Pixiv'
P=rig.pose.bones
s.frame_start=1
s.frame_end=120
s.render.fps=30
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=1
# Two lighting bands from world normals and original MToon shade factors.
for src in g['materials']:
    mat=b.data.materials[src['name']]
    nt=mat.node_tree
    new=nt.nodes.new
    link=nt.links.new
    im=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    assert im.image
    shade=src['extensions']['VRMC_materials_mtoon']['shadeColorFactor']
    geo=new('ShaderNodeNewGeometry')
    dot=new('ShaderNodeVectorMath')
    dot.operation='DOT_PRODUCT'
    dot.inputs[1].default_value=(-.37,-.59,.72)
    link(geo.outputs['Normal'],dot.inputs[0])
    band=new('ShaderNodeMath')
    band.operation='LESS_THAN'
    band.inputs[1].default_value=-.06
    link(dot.outputs['Value'],band.inputs[0])
    mix=new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[2].default_value=(*[.35+.65*c for c in shade],1)
    link(band.outputs[0],mix.inputs[0])
    link(im.outputs[0],mix.inputs[1])
    em=new('ShaderNodeEmission')
    link(mix.outputs[0],em.inputs[0])
    link(em.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
with b.data.libraries.load(str(D/'Dance.blend')) as (src,dst):
    dst.objects=['T01.Kirana']
actor=dst.objects[0]
s.collection.objects.link(actor)
assert actor.animation_data.action.name=='T01.KiranaAction'
mapping=dict(hips='root',spine='lowerback',chest='upperback',upperChest='thorax',neck='lowerneck',head='head')
for side in ('left','right'):
    for key,val in dict(Shoulder='clavicle',UpperArm='humerus',LowerArm='radius',Hand='hand',UpperLeg='femur',LowerLeg='tibia',Foot='foot',Toes='toes').items():
        mapping[side+key]=side[0]+val
keys=s.objects['Face'].data.shape_keys
blink=keys.key_blocks['Face_Blendshape.Fcl_EYE_Close']
joy=keys.key_blocks['Face_Blendshape.Fcl_ALL_Fun']
joy.value=.26
for f,v in [(1,0),(31,0),(33,1),(36,0),(91,0),(93,1),(96,0),(120,0)]:
    blink.value=v
    blink.keyframe_insert('value',frame=f)
def xyz(o):
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(e.data.vertices)*3,np.float32)
    e.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)@np.array(e.matrix_world)[:3,:3].T+np.array(e.matrix_world.translation)
def rest(p):
    return p.bone.matrix_local.to_quaternion()
prev={}
def key(p,r):
    if p.name in prev and r.dot(prev[p.name])<0:r.negate()
    prev[p.name]=r.copy()
    p.rotation_mode='QUATERNION'
    p.rotation_quaternion=r
    p.keyframe_insert('rotation_quaternion',frame=f)
hips=P[names['hips']]
bounds=[]
body=s.objects['Body']
feet={k:[v.index for v in body.data.vertices if any(g.weight>.3 and body.vertex_groups[g.group].name in [f'J_Bip_{k}_Foot',f'J_Bip_{k}_ToeBase'] for g in v.groups)] for k in 'LR'}
last={}
offset=V((0,0,0))
for f in range(1,121):
    s.frame_set(f)
    global_rot={}
    for role,bone in mapping.items():
        p=P[names[role]]
        src=actor.pose.bones[bone]
        delta=src.matrix.to_quaternion() @ rest(src).inverted()
        # CMU's neutral legs are splayed. Align limb axes to measured segments.
        if role.endswith(('UpperLeg','LowerLeg','UpperArm','LowerArm','Foot')):
            suffix=next(k for k in ['UpperLeg','LowerLeg','UpperArm','LowerArm','Foot'] if role.endswith(k))
            child=names[role[:-len(suffix)]+dict(UpperLeg='LowerLeg',LowerLeg='Foot',UpperArm='LowerArm',LowerArm='Hand',Foot='Toes')[suffix]]
            v=P[child].bone.head_local-p.bone.head_local
            direction=src.tail-src.head
            if suffix=='Foot':
                direction=actor.pose.bones[bone[0]+'toes'].tail-src.head
            delta=(delta@v).rotation_difference(direction)@delta
        if role.endswith('Toes'):
            delta=global_rot[p.parent.name]
        global_rot[p.name]=delta
        parent=global_rot[p.parent.name] if p.parent else Q()
        key(p,rest(p).inverted()@parent.inverted()@delta@rest(p))
    # Approximate auxiliary sleeve and hip constraints by baked parent-relative rotations.
    for side in ('L','R'):
        for aux,target,amount in [('Aim_UpperLeg','UpperLeg',.88),('Aim_Shoulder','UpperArm',.85),
                                  ('Aim_TopsUpperArm','UpperArm',.94),('Roll_Elbow','LowerArm',.5),
                                  ('Roll_Hand','Hand',.55)]:
            family,part=aux.split('_')
            p=P[f'J_{family}_{side}_{part}']
            rel=global_rot[p.parent.name].inverted()@global_rot[f'J_Bip_{side}_{target}']
            key(p,rest(p).inverted()@Q().slerp(rel,amount)@rest(p))
    root=actor.matrix_world@actor.pose.bones['root'].head
    hips.location=rest(hips).inverted()@(root+offset-hips.bone.head_local)
    b.context.view_layer.update()
    floor=xyz(s.objects['Body'])[:,2].min()
    hips.location+=rest(hips).inverted()@V((0,0,-floor))
    b.context.view_layer.update()
    sole=xyz(body)
    shifts=[]
    for k,idx in feet.items():
        foot=sole[idx]
        if k in last:
            contact=(foot[:,2]<.005)&(last[k][:,2]<.005)
            if contact.any():
                shifts.extend((last[k]-foot)[contact,:2])
    if shifts:
        correction=V((*np.median(shifts,axis=0),0))
        offset+=correction
        hips.location+=rest(hips).inverted()@correction
    hips.keyframe_insert('location',frame=f)
    b.context.view_layer.update()
    sole=xyz(body)
    last={k:sole[idx] for k,idx in feet.items()}
    b.context.view_layer.update()
    a=np.vstack([xyz(s.objects[n]) for n in ['Body','Face','Hair']])
    bounds.append([a.min(0),a.max(0)])
rig.animation_data.action.name='CMU.61_01.Salsa.120'
b.data.objects.remove(actor,do_unlink=True)
lo=np.min(bounds,0)[0]
hi=np.max(bounds,0)[1]
cam=b.data.objects.new('Riffat.Camera',b.data.cameras.new('Salsa'))
s.collection.objects.link(cam)
s.camera=cam
cam.data.type='ORTHO'
cam.data.ortho_scale=max((hi[0]-lo[0])*16/9,hi[2]-lo[2])/.86
cam.location=((hi[0]+lo[0])/2,-6,(hi[2]+lo[2])/2)
cam.rotation_euler=(math.pi/2,0,0)
s.render.resolution_x,s.render.resolution_y=288,512
s.render.resolution_percentage=100
s.render.engine='CYCLES'
s.cycles.samples=4
s.cycles.max_bounces=0
s.cycles.use_denoising=False
s.cycles.device='CPU'
s.view_settings.view_transform='Standard'
s.world=b.data.worlds.new('Studio')
s.world.color=(.44,.57,.73)
s.frame_set(1)
b.ops.outliner.orphans_purge(do_recursive=True)
b.ops.file.pack_all()
contract=dict(id='pixiv.twist.v1.0.1.cmu61_01',rig=rig.name,action=rig.animation_data.action.name,
              fps=30,frames=[1,120],units='m',up='Z',forward='-Y',camera=cam.name,
              meshes=['Body','Hair','Face'],humanoid=names,source_map=mapping,
              expressions=keys.key_blocks.keys(),secondary='disabled',blender=b.app.version_string)
(D/'manifest.json').write_text(json.dumps(contract,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(D/'Salsa.blend'),compress=True)
