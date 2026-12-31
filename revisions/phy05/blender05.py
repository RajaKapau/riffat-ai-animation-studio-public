"""Blender 4.3 side of the isolated adapter. Do not import from the host."""
import bpy
import numpy as np
import sys
import json
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

root,mode=sys.argv[-2:]
root=Path(root)
basis=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
weighted=mode.startswith('weighted-')
if weighted:
    mode=mode.removeprefix('weighted-')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phy06'))
    from skin06 import capture
out=root/('candidate.blend' if weighted else 'PHY-05.blend')


def group(obj,name,ids):
    obj.vertex_groups.new(name=name).add(list(map(int,ids)),1.,'REPLACE')


def members(obj,name):
    idx=obj.vertex_groups[name].index
    return np.array([any(g.group==idx and g.weight>.9999 for g in v.groups)
                     for v in obj.data.vertices])


def fixture():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=30
    s.frame_start,s.frame_end=1,180
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=.1
    s['subject']='synthetic_fixture'
    s['volume_ml']=400
    data=np.load(root/'source.npz')
    bpy.ops.object.armature_add(enter_editmode=True)
    arm=bpy.context.object
    arm.name='Rig'
    bone=arm.data.edit_bones[0]
    bone.tail=(0,1,0)
    bone.roll=0
    bone.name='Carrier'
    if weighted:
        support=arm.data.edit_bones.new('Support')
        support.head,support.tail=(0,0,0),(0,1,0)
        support.parent=bone
        s.frame_end=len(data['p'])//4
    bpy.ops.object.mode_set(mode='OBJECT')
    bone=arm.pose.bones['Carrier']
    arm.hide_render=True
    for i,(p,r) in enumerate(zip(data['p'],data['r'])):
        if weighted:
            aux=arm.pose.bones['Support']
            aux.rotation_mode='XYZ'
            aux.rotation_euler[1]=float(p[0])*.8
            aux.keyframe_insert('rotation_euler',frame=1+i/4)
        bone.location=p*10
        bone.rotation_quaternion=Matrix(r).to_quaternion()
        for k in ('location','rotation_quaternion'):
            bone.keyframe_insert(k,frame=1+i/4)
    for name,x,tri,color in [('Region','bind','tri',(.035,.19,.44,1)),
                             ('Panel','cloth','faces',(.94,.51,.12,1))]:
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata((10*data[x]).tolist(),[],data[tri].tolist())
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        s.collection.objects.link(obj)
        group(obj,'Carrier',range(len(mesh.vertices)))
        if weighted:
            aux=obj.vertex_groups.new(name='Support')
            for v in mesh.vertices:
                weight=.4+.25*v.co.z
                aux.add([v.index],weight,'REPLACE')
                obj.vertex_groups['Carrier'].add([v.index],1-weight,'REPLACE')
        obj.modifiers.new('Rig','ARMATURE').object=arm
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=color
        mesh.materials.append(mat)
        if name=='Region':
            for side in (0,1):
                group(obj,f'DM.{side}',np.where(data['groups']==side)[0])
            group(obj,'DM.pins',np.flatnonzero(data['pins']))
    bpy.ops.object.camera_add(location=(1.4,5,1.8))
    s.camera=bpy.context.object
    s.camera.rotation_euler=(Vector((0,.8,.18))-s.camera.location).to_track_quat('-Z','Y').to_euler()
    s.camera.data.type='ORTHO'
    s.camera.data.ortho_scale=3.6
    bpy.ops.object.light_add(type='AREA',location=(-2,3,4))
    light=bpy.context.object
    light.data.energy=320
    light.data.size=4
    light.rotation_euler=(Vector((0,.8,.18))-light.location).to_track_quat('-Z','Y').to_euler()
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=12
    s.cycles.use_denoising=False
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,270,100
    s.frame_set(1)
    path=root/'input.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    (root/'input.txt').write_text(str(path))


def arrays(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    tri=np.array([tuple(t.vertices) for t in mesh.loop_triangles])
    pts=np.array([v.co[:] for v in mesh.vertices])
    return pts,tri


def key(obj,change):
    if obj.data.shape_keys or obj.data.users!=1:
        raise ValueError('require isolated single-user mesh without existing keys')
    x=arrays(obj)[0]
    obj.shape_key_add(name='Basis')
    for i,d in enumerate(change,scene.frame_start):
        sk=obj.shape_key_add(name=f'DM-{i}',from_mix=False)
        sk.data.foreach_set('co',np.asarray(x+d,dtype=np.float32).ravel())
        for time in (-1,0,1):
            sk.value=float(time==0)
            sk.keyframe_insert('value',frame=i+time)
    for curve in obj.data.shape_keys.animation_data.action.fcurves:
        for pt in curve.keyframe_points:
            pt.interpolation='LINEAR'


def rig_world():
    a=np.array(arm.matrix_world@arm.pose.bones['Carrier'].matrix)
    a[:3,3]*=unit
    return a


def transform(obj):
    rest=arm.matrix_world@arm.data.bones['Carrier'].matrix_local
    return np.array(rest.inverted()@obj.matrix_world)


def extract():
    if scene.render.fps/scene.render.fps_base!=30 or unit<=0:
        raise ValueError('use a metric 30 fps copy')
    bones=[]
    for i in range(count*4):
        scene.frame_set(scene.frame_start+i//4,subframe=(i%4)/4)
        bones.append(rig_world())
    scene.frame_set(scene.frame_start)
    data=dict(bones=bones)
    for obj,x,t in [(core,'bind','tri'),(panel,'cloth','faces')]:
        if len(obj.modifiers)!=1 or obj.modifiers[0].type!='ARMATURE' or obj.modifiers[0].object!=arm:
            raise ValueError('require one armature modifier')
        pts,data[t]=arrays(obj)
        mat=transform(obj)
        data[x]=(pts@mat[:3,:3].T+mat[:3,3])@basis*unit
        if weighted:
            data[x+'_weights'],data[x+'_matrices']=capture(obj,arm,scene,unit,basis)
            continue
        if any(any(obj.vertex_groups[g.group].name in arm.pose.bones and
                       obj.vertex_groups[g.group].name!='Carrier' and g.weight>0 for g in v.groups)
               for v in obj.data.vertices):
            raise ValueError('mixed weights require a separate calibrated region')
        if not members(obj,'Carrier').all():
            raise ValueError('isolate fully carrier-weighted meshes')
    a,b=members(core,'DM.0'),members(core,'DM.1')
    if not (a^b).all():
        raise ValueError('partition region into two disjoint groups')
    data.update(groups=b.astype(int),pins=members(core,'DM.pins'))
    np.savez(root/'mesh.npz',**data)
    (root/'rig.json').write_text(json.dumps(dict(subject=scene['subject'],volume_ml=scene['volume_ml'])))


def verify():
    src=dict(np.load(root/'mesh.npz'))
    payload=dict(np.load(root/'payload.npz'))
    dg=bpy.context.evaluated_depsgraph_get()
    errors=[]
    coords=[]
    pins=[]
    gaps=[]
    hits=0
    for i in range(count):
        scene.frame_set(scene.frame_start+i)
        bone=rig_world()
        trees=[]
        pair=[]
        for obj,x,t,k in [(core,'bind','tri','core'),(panel,'cloth','faces','outer')]:
            ev=obj.evaluated_get(dg)
            pts,tri=arrays(ev)
            if not np.array_equal(tri,src[t]):
                raise ValueError('topology changed')
            mat=np.array(ev.matrix_world)
            world=(pts@mat[:3,:3].T+mat[:3,3])*unit
            local=(world-bone[:3,3])@bone[:3,:3]@basis
            rest=payload[x+'_posed'][i] if weighted else src[x]
            errors.append(abs(local-rest-payload[k][i]).max())
            if obj==core:
                pins.append(abs(local-rest)[src['pins']].max())
            trees.append(BVHTree.FromPolygons(world.tolist(),tri.tolist(),all_triangles=True))
            pair.append(local)
            coords.append(world.ravel())
        hits+=len(trees[0].overlap(trees[1]))
        gaps.append((pair[0][payload['ids'],2]-pair[1][:,2]).min())
    result=dict(blender=bpy.app.version_string,frames=count,intersections=hits,min_gap_mm=min(gaps)*1000,
                pin_mm=max(pins)*1000,error_mm=max(errors)*1000)
    coords=np.concatenate(coords)
    if mode=='bake':
        np.save(root/'evaluated.npy',coords)
    else:
        result['reload_mm']=1000*abs(coords-np.load(root/'evaluated.npy')).max()
    if not np.isfinite(coords).all() or hits or min(gaps)<.000799 or max(errors)>1e-6 or result.get('reload_mm',0)>.001:
        raise ValueError(result)
    if mode=='reload' and scene['subject']=='synthetic_fixture':
        scene.frame_set(scene.frame_start+32)
        scene.render.engine='CYCLES'
        scene.cycles.device='CPU'
        bpy.ops.render.render()
        bpy.data.images['Render Result'].save_render(str(root/'smoke.png'))
        result['smoke']='Cycles CPU, 480x270, 12 samples'
    (root/(mode+'.json')).write_text(json.dumps(result,indent=2)+'\n')


if mode=='fixture':
    fixture()
else:
    source=Path((root/'input.txt').read_text())
    if source.resolve()==out.resolve():
        raise ValueError('source cannot be output')
    bpy.ops.wm.open_mainfile(filepath=str(out if mode=='reload' else source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    unit=scene.unit_settings.scale_length
    count=scene.frame_end-scene.frame_start+1
    arm,core,panel=[bpy.data.objects[n] for n in ('Rig','Region','Panel')]
    if mode=='extract':
        extract()
    elif mode=='bake':
        with np.load(root/'payload.npz') as data:
            for obj,k in [(core,'core'),(panel,'outer')]:
                change=data[k+'_key'] if weighted else data[k]
                key(obj,change@basis.T@np.linalg.inv(transform(obj)[:3,:3]).T/unit)
        verify()
        scene.frame_set(scene.frame_start+32)
        bpy.ops.wm.save_as_mainfile(filepath=str(out))
    elif mode=='reload':
        verify()
