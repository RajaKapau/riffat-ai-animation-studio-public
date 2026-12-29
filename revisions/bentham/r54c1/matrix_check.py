"""Run under Blender 4.3.2 after loading Scene.blend. Changes only in memory."""
from pathlib import Path
from itertools import product
import sys
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import direct
w=Path(bpy.data.filepath).parent
s=bpy.context.scene
arm=s.objects['Bentham_arm']
for x,y in product('ABCD',repeat=2):
    pair=x+y
    clean=x!=y
    direct(w,pair,clean)
    assert s['C.1 selection']==pair and s['C.1 clean']==clean
    for f,letter in [(15,x),(117,y),(225,x),(350,y),(490,x)]:
        s.frame_set(f)
        with np.load(w/(letter+'.npz')) as d:
            a=d['camera'][f-1]
            C=np.asarray(s.camera.matrix_world)
            v=np.r_[C[:3,3],C[:3,:3].T.ravel(),s.camera.data.lens/36,
                    s.camera.data.shift_x,s.camera.data.shift_y]
            np.testing.assert_allclose(v,a,atol=2e-5,rtol=0)
            for j,M in zip(d['joints'],d['local'][f-1]):
                bone=arm.pose.bones[int(j)]
                np.testing.assert_allclose(bone.rotation_quaternion.to_matrix(),M,atol=2e-5,rtol=0)
    print('Verified',pair,flush=True)
print('16 combinations, 80 camera poses, 400 local rotations')
