"""Generate and run an asset-free native Blender smoke test."""
import sys
import subprocess
from pathlib import Path
import numpy as np


def scene(out):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    d=np.load(out/'ribbons.npz')
    me=bpy.data.meshes.new('Mesh')
    me.from_pydata(d['x'].tolist(),[],d['faces'].tolist())
    me.update()
    uv=me.uv_layers.new()
    for loop in me.loops:
        p=me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(p.x+.5,p.z+.5)
    ob=bpy.data.objects.new('Ribbons',me)
    s.collection.objects.link(ob)
    mat=bpy.data.materials.new('Hair')
    mat.use_nodes=True
    me.materials.append(mat)
    group=ob.vertex_groups.new(name='Free')
    group.add(list(range(12,42)),1.,'REPLACE')
    bpy.ops.object.add(type='LATTICE')
    cage=bpy.context.object
    mod=ob.modifiers.new('Lattice','LATTICE')
    mod.object=cage
    mod.vertex_group=group.name
    for pt in cage.data.points:
        pt.co_deform.x+=.004
    bpy.context.view_layer.update()
    v=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
    assert abs(v[40].co.x-me.vertices[40].co.x)>.003
    assert v[0].co==me.vertices[0].co
    ob.modifiers.remove(mod)
    bpy.data.objects.remove(cage,do_unlink=True)
    bpy.ops.object.armature_add()
    rig=bpy.context.object
    rig.data.bones[0].name='Head'
    ob.vertex_groups.new(name='Head').add(list(range(84)),1.,'REPLACE')
    ob.modifiers.new('Armature','ARMATURE').object=rig
    bpy.ops.object.camera_add()
    s.camera=bpy.context.object
    bpy.ops.object.light_add(type='SUN')
    bpy.context.object.rotation_euler.x=1.1
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'source.blend'))


def exercise(out,bpy_python):
    import cv2
    from test_hair04 import fixture
    from analysis04 import write,load
    out.mkdir()
    m,c,_,_=fixture()
    np.savez(out/'ribbons.npz',**m)
    for i,v in enumerate(c['views']):
        v['image']=str(i)+'.png'
        im=np.zeros((256,256),np.uint8)
        for y,l,r in v['traces']['one']:
            im[int(y),int(l):int(r)+1]=255
        cv2.imwrite(str(out/v['image']),im)
    c.update(spp=3,views_render=[['front',0,[128,128,256],128,128]],
             turntable=dict(width=128,height=128,center=[0,0,0],span=.3,frames=3))
    write(out/'mapping.json',c)
    subprocess.run([bpy_python,__file__,str(out)],check=True)
    subprocess.run([sys.executable,str(Path(__file__).with_name('run.py')),
                    '--bpy-python',bpy_python,'--scene',str(out/'source.blend'),
                    '--references',str(out),'--output',str(out/'review')],check=True)
    row=load(out/'review/QC.json')['validation']['B']
    assert row['exact_reset'] and row['reload'] and 'fallback' not in row
    assert (out/'review/Turntable.mp4').stat().st_size>0


if __name__=='__main__':
    if len(sys.argv)==2:
        scene(Path(sys.argv[1]).resolve())
    else:
        exercise(Path(sys.argv[1]).resolve(),sys.argv[2])
