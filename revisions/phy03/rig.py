"""Blender process only. Independent extract, bake and reopen invocations."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

root,mode = sys.argv[-2:]
root = Path(root)
path = str(root/'PHY-03.blend')
bpy.ops.wm.read_factory_settings(use_empty=True)


def carrier(p,r,fps):
    sc = bpy.context.scene
    sc.render.fps = fps
    sc.frame_start,sc.frame_end = 1,len(p)
    bpy.ops.object.armature_add(enter_editmode=True)
    obj = bpy.context.object
    obj.name = 'Carrier'
    edit = obj.data.edit_bones[0]
    edit.tail = (0,.1,0)
    edit.roll = 0
    bpy.ops.object.mode_set(mode='OBJECT')
    bone = obj.pose.bones[0]
    for f,(pos,rot) in enumerate(zip(p,r),1):
        bone.location = pos
        bone.rotation_quaternion = Matrix(rot).to_quaternion()
        for channel in ('location','rotation_quaternion'):
            bone.keyframe_insert(channel,frame=f)
    return obj


def extract(obj,count):
    out = []
    for f in range(1,count+1):
        bpy.context.scene.frame_set(f)
        out.append(np.array(obj.matrix_world@obj.pose.bones[0].matrix))
    return np.array(out)


def bake(name,bind,faces,delta,arm,color):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(bind.tolist(),[],faces.tolist())
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mesh.materials.append(mat)
    obj.vertex_groups.new(name=arm.pose.bones[0].name).add(list(range(len(bind))),1,'REPLACE')
    obj.modifiers.new('Carrier','ARMATURE').object = arm
    obj.shape_key_add(name='Basis')
    for f,d in enumerate(delta,1):
        key = obj.shape_key_add(name=f'F{f:03}',from_mix=False)
        key.data.foreach_set('co',np.asarray(bind+d,dtype=np.float32).ravel())
        for dt in (-1,0,1):
            key.value = float(dt==0)
            key.keyframe_insert('value',frame=f+dt)
    for curve in mesh.shape_keys.animation_data.action.fcurves:
        for pt in curve.keyframe_points:
            pt.interpolation = 'LINEAR'


def validate(data):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    coords = []
    intersections = 0
    for f in range(1,scene.frame_end+1):
        scene.frame_set(f)
        pair = []
        trees = []
        for name,faces in [('Core','tri'),('Veil','faces')]:
            obj = bpy.data.objects[name].evaluated_get(graph)
            pts = np.array([obj.matrix_world@v.co for v in obj.data.vertices])
            pair.append(pts)
            trees.append(BVHTree.FromPolygons(pts.tolist(),data[faces].tolist(),all_triangles=True))
        intersections += len(trees[0].overlap(trees[1]))
        coords.append(np.vstack(pair))
    coords = np.array(coords)
    local = (coords-data['p'][:,None])@data['r']
    n = len(data['bind'])
    delta = local[:,:n]-data['bind']
    gap = local[:,n:,1]-local[:,data['ids'],1]
    errs = [abs(delta-data['delta']).max(),abs(local[:,n:]-data['cloth']-data['cloth_d']).max()]
    results = dict(frames=len(coords),fps=scene.render.fps,blender=bpy.app.version_string,
                   world_to_local_error_mm=1000*max(errs),pin_mm=1000*abs(delta[:,data['pins']]).max(),
                   min_gap_mm=1000*gap.min(),intersections=intersections,
                   seam_error_mm=1000*abs(gap[:,data['seam']]-.0015).max())
    if mode=='bake':
        np.save(root/'evaluated.npy',coords)
    else:
        results['reopen_error_mm'] = 1000*abs(coords-np.load(root/'evaluated.npy')).max()
    if intersections or gap.min()<.000799 or max(errs)>1e-6 or results.get('reopen_error_mm',0)>.001:
        raise ValueError(results)
    (root/(mode+'.json')).write_text(json.dumps(results,indent=2)+'\n')


if mode=='extract':
    source = np.load(root/'source.npz')
    arm = carrier(source['p'],source['r'],120)
    np.save(root/'bone.npy',extract(arm,len(source['p'])))
else:
    payload = dict(np.load(root/'payload.npz'))
    if mode=='bake':
        arm = carrier(payload['p'],payload['r'],30)
        bake('Core',payload['bind'],payload['tri'],payload['delta'],arm,(.04,.32,.5,1))
        bake('Veil',payload['cloth'],payload['faces'],payload['cloth_d'],arm,(.96,.56,.13,1))
        bpy.context.scene.frame_set(24)
        bpy.ops.wm.save_as_mainfile(filepath=path)
    elif mode=='reload':
        bpy.ops.wm.open_mainfile(filepath=path,load_ui=False,use_scripts=False)
    validate(payload)
