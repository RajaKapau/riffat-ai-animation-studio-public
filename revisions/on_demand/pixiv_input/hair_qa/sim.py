import bpy as b,sys,importlib,hashlib,json
from pathlib import Path
D=Path.cwd()
assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='2f6c24505564659ed90bf066294516bc52fa5bdbd21cd5da11559fd4ff605dc7'
assert hashlib.sha256(Path('../../sample.vrm').read_bytes()).hexdigest()=='12c2b97e95e700783a6a550dc0eee2d7880aeedccef9ae67bc4c5a2f0f2631a2'
s=b.context.scene
rig=s.objects['Riffat.Pixiv']
sys.path.insert(0,str(D))
plugin='VRM_Addon_for_Blender-release'
import addon_utils
addon=addon_utils.enable(plugin,default_set=True)
assert addon and tuple(addon.bl_info['version'])==(4,10,6)
h=importlib.import_module(plugin+'.editor.spring_bone1.handler')
print(b.ops.import_scene.vrm(filepath=str((D/'../../sample.vrm').resolve())))
sim=next(o for o in s.objects if o.type=='ARMATURE' and o!=rig)
sb=sim.data.vrm_addon_extension.spring_bone1
print(sim.name,sim.matrix_world,len(sb.springs),len(sb.colliders))
print([(x.name,len(x.joints),x.joints[0].node.bone_name) for x in sb.springs])
print([(k,tuple(sim.pose.bones[k].bone.head_local),tuple(rig.pose.bones[k].bone.head_local)) for k in ['J_Bip_C_Head','J_Sec_Hair1_01']]);print(b.app.handlers.frame_change_pre)
from mathutils import Matrix,Vector
import struct
raw=Path('../../sample.vrm').read_bytes()
g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
orig=g['extensions']['VRMC_springBone']
for i in reversed(range(len(sb.springs))):
    if not sb.springs[i].joints[0].node.bone_name.startswith('J_Sec_Hair'):
        sb.springs.remove(i)
names=[j.node.bone_name for chain in sb.springs for j in chain.joints]
assert len(names)==59 and len(sb.springs)==12 and len(sb.colliders)==13
assert names==[g['nodes'][j['node']]['name'] for x in orig['springs'] if x['name']=='Hair' for j in x['joints']]
S=sim.pose.bones
R=rig.pose.bones
for cb in list(b.app.handlers.frame_change_pre):
    if cb==h.frame_change_pre:b.app.handlers.frame_change_pre.remove(cb)
assert h.frame_change_pre not in b.app.handlers.frame_change_pre
b.context.view_layer.objects.active=sim
b.ops.object.mode_set(mode="EDIT")
for bone in sim.data.edit_bones:
    if bone.name.startswith("J_Bip_"):bone.use_connect=False
b.ops.object.mode_set(mode="OBJECT")
S=sim.pose.bones
for p in S:
    if p.name.startswith("J_Bip_"):
        for c in p.constraints:c.mute=True
sb.enable_animation=True
h.reset_state(b.context)
def rest(p):return p.bone.matrix_local.to_quaternion()
def conv(src,dst):
    q=rest(dst).inverted()@rest(src)
    return q@src.matrix_basis.to_quaternion()@q.inverted()
def tick(t):
    s.frame_set(int(t),subframe=t-int(t))
    poses={}
    for p in S:
        if p.name.startswith('J_Bip_') and p.name in R:
            src=R[p.name]
            world=src.matrix@src.bone.matrix_local.inverted()@p.bone.matrix_local
            world.translation=src.head
            poses[p.name]=world
            if p.parent:
                p.matrix_basis=p.bone.matrix_local.inverted()@p.parent.bone.matrix_local@poses.get(p.parent.name,p.parent.matrix).inverted()@world
            else:
                p.matrix_basis=p.bone.matrix_local.inverted()@world
    b.context.view_layer.update()
    h.update_pose_bone_rotations(b.context,1/60)
    b.context.view_layer.update()
result={}
for f in range(1,121):
    tick(max(1,f-.5))
    tick(f)
    error=max((S[c.node.bone_name].head-R[c.node.bone_name].head).length for c in sb.colliders)
    if error>.0001: print("mismatch",[(c.node.bone_name,(S[c.node.bone_name].head-R[c.node.bone_name].head).length) for c in sb.colliders]);break
    coll=[]
    for c,info in zip(sb.colliders,orig['colliders']):
        key=next(iter(info['shape']))
        shape=getattr(c.shape,key)
        W=S[c.node.bone_name].matrix
        a=W@Vector(shape.offset)
        z=W@Vector(shape.tail) if key=='capsule' else a
        coll.append([list(a),list(z),shape.radius])
    result[f]=dict(rot={n:list(conv(S[n],R[n])) for n in names},coll=coll,
        sim={n:list(S[n].head) for n in names},error=error)
(D/'simulation.json').write_text(json.dumps(result))

b.app.handlers.frame_change_pre.append(h.frame_change_pre)
assert len(result)==120
