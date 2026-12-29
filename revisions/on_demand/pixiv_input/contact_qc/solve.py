import bpy as b,numpy as np,json
from mathutils import Vector as V
a=np.load('base.npy')
d=json.load(open('base-data.json'))
s=b.context.scene
p=s.objects['Riffat.Pixiv'].pose.bones
th,k,ank=[p['J_Bip_L_'+i] for i in ('UpperLeg','LowerLeg','Foot')]
L=(th.head-k.head).length+(k.head-ank.head).length
def shift(f):
    v=a[:,d['feet']['L']]
    return V((*np.median((v[64]-v[f-1])[v[64,:,2]<.005,:2],0),0))
import hashlib
from pathlib import Path
assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='06a51e84ff9446354780e067d22c463c4c5356515ddb6e2d4304d6cfabe03ca4'
def rotate(bone,delta):
    old=bone.rotation_quaternion.copy()
    m=bone.matrix.copy()
    xyz=m.translation.copy()
    m=delta.to_matrix().to_4x4()@m
    m.translation=xyz
    bone.matrix=m
    bone.rotation_quaternion.make_compatible(old)
    bone.keyframe_insert('rotation_quaternion',frame=f)
    b.context.view_layer.update()
for f in range(66,76):
    s.frame_set(f)
    correction=shift(min(f,69))
    if f>=70:
        t=(f-69)/7
        correction*=1-t*t*(3-2*t)
        correction.z=[.009,.014,.016,.013,.007,.002][f-70]
    A,B,C=th.head.copy(),k.head.copy(),ank.head.copy()
    rot=ank.matrix.to_quaternion()
    target=C+correction
    axis=(target-A).normalized()
    pole=B-A-axis*(B-A).dot(axis)
    dist=(target-A).length
    x=((B-A).length_squared-(C-B).length_squared+dist*dist)/(2*dist)
    knee=A+axis*x+pole.normalized()*((B-A).length_squared-x*x)**.5
    rotate(th,(B-A).rotation_difference(knee-A))
    rotate(k,(ank.head-k.head).rotation_difference(target-k.head))
    rotate(ank,rot@ank.matrix.to_quaternion().inverted())
    print(f,(ank.head-target).length)
    assert (ank.head-target).length<1e-5
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Salsa-QC.blend'),compress=True)
