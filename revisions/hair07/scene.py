"""Private head-frame bake. The head-local material sees a stationary face."""
import hashlib
import json
from pathlib import Path
import resource
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/'hair06'))
from verify import graph
from qc03 import snapshot
from scene04 import orient


def read(path):
    return json.loads(path.read_text())


def opening(root,name):
    bpy.context.preferences.filepaths.use_scripts_auto_execute=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.open_mainfile(filepath=str(root/(name+'.blend')),use_scripts=False)
    p=read(root/'profile.json')
    s=bpy.context.scene
    obj=s.objects[p['object']]
    return s,obj,obj.find_armature(),p


def pose(obj,m,f):
    loc,rot,_=m.decompose()
    obj.rotation_mode='QUATERNION'
    obj.location=loc
    if rot.dot(obj.rotation_quaternion)<0:
        rot.negate()
    obj.rotation_quaternion=rot
    for k in ('location','rotation_quaternion'):
        obj.keyframe_insert(k,frame=f)


def camera(cam,angle,elev,center,span):
    cam.location=Vector(center)+orient(cam,angle,elev)*5
    cam.data.type='ORTHO'
    cam.data.sensor_fit='VERTICAL'
    cam.data.ortho_scale=span
    cam.data.shift_x=cam.data.shift_y=0


def bake(root,key,*,markers=()):
    s,obj,arm,p=opening(root,'Base')
    head=arm.pose.bones[p['head']]
    bind=head.bone.matrix_local
    poses=np.load(root/'drive.npz')
    paths=np.load(root/(key+'120.npy'),mmap_mode='r')
    idx=np.flatnonzero(np.load(root/'attrs.npz')['region']>=0)
    assert len(paths)==len(poses['H']) and paths.shape[1:]==(len(idx),3)
    assert np.max(abs(paths[0]))<1.e-7 and np.isfinite(paths).all()
    s.frame_start=1
    s.frame_end=len(paths)
    s.render.fps=30
    s.render.fps_base=1
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    basis=obj.data.shape_keys.key_blocks[0]
    coords=np.empty((len(obj.data.vertices),3),'f')
    basis.data.foreach_get('co',coords.ravel())
    start=coords[idx].copy()
    for f,(h,d,delta) in enumerate(zip(poses['H'],poses['D'],paths,strict=True),1):
        # Body in world D. The head bone alone cancels D and follows H.
        pose(obj,Matrix(h),f)
        pose(arm,Matrix(h),f)
        master=arm.pose.bones[p['root']]
        origin=master.bone.matrix_local
        pose(master,origin.inverted()@Matrix(h).inverted()@Matrix(d)@origin,f)
        pose(head,bind.inverted()@Matrix(d).inverted()@Matrix(h)@bind,f)
        if f>1 and delta.any():
            block=obj.shape_key_add(name=f'H07.{key}.{f:03}',from_mix=False)
            block.relative_key=basis
            coords[idx]=start+delta
            block.data.foreach_set('co',coords.ravel())
            for t,v in [(f-1,0),(f,1),(f+1,0)]:
                block.value=v
                block.keyframe_insert('value',frame=t)
    for f,label in [(1,'Rest'),(8,'Turn'),(30,'Tilt'),(47,'Vertical'),(72,'Travel'),
                    (86,'Stop'),(91,'Combined'),(103,'Recover')]:
        s.timeline_markers.new(label,frame=f)
    for f,label in markers:
        s.timeline_markers.new(label,frame=f)
    s.frame_set(1)
    s.render.resolution_x=480
    s.render.resolution_y=600
    s.render.resolution_percentage=100
    camera(s.camera,158,3,(0,.16,1.45),1.26)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(key+'.blend')),compress=True)


def check(root,key):
    s,o,arm,p=opening(root,key)
    base=read(root/'invariants.json')
    actual=snapshot(o)
    assert all(base['base'][k]==v for k,v in actual.items())
    assert [graph(o.material_slots[i].material)for i in p['layers']]==base['graphs']['C']
    from qc03 import graph_hash
    assert [graph_hash(slot.material) if slot.material else None for i,slot in
            enumerate(o.material_slots) if i not in p['layers']]==base['base']['other']
    attrs=np.load(root/'attrs.npz')
    for k in attrs:
        field=o.data.attributes['H05_'+k]
        data=np.empty_like(attrs[k])
        field.data.foreach_get('vector' if data.ndim==2 else 'value',data.ravel())
        np.testing.assert_array_equal(data,attrs[k])
    idx=np.flatnonzero(attrs['region']>=0)
    d=np.load(root/(key+'120.npy'),mmap_mode='r')
    poses=np.load(root/'drive.npz')
    x=np.load(root/'B-geom.npz')['x']
    # Neck-weighted scalp has zero dynamics and follows the native skin.
    loose=~np.isin(attrs['region'][idx],p['regions']['scalp'])
    rest=np.empty_like(x,dtype='f')
    basis=o.data.shape_keys.key_blocks[0]
    basis.data.foreach_get('co',rest.ravel())
    data=np.empty_like(rest)
    peak=0.
    for f in range(1,len(d)):
        if d[f].any():
            o.data.shape_keys.key_blocks[f'H07.{key}.{f+1:03}'].data.foreach_get('co',data.ravel())
            expected=rest.copy()
            expected[idx]+=d[f]
            np.testing.assert_array_equal(expected,data)
    samples={}
    for f in [0,16,29,38,52,79,85,97,110,len(d)-1]:
        s.frame_set(f+1)
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        ev.vertices.foreach_get('co',data.ravel())
        assert np.max(abs(np.array(o.matrix_world)-poses['H'][f]))<2e-6
        if f==0:
            assert np.max(abs(data-x))<1.e-5
        error=np.linalg.norm((data[idx]-x[idx]-d[f])[loose],axis=-1)
        samples[f]=float(error.max()*1000)
        peak=max(peak,samples[f])
    print('reload_mm',peak,samples,flush=True)
    (root/(key+'-reload.json')).write_text(json.dumps(dict(samples_mm=samples,peak_mm=peak,
        graphs=True,weights=True,rig=True,attrs=True,keys=len(d)-1)))
    if peak>.02:
        raise ValueError('carrier mismatch')


def render(root,key):
    s,o,arm,p=opening(root,key)
    r=s.render
    r.threads_mode='FIXED'
    r.threads=4
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    r.use_persistent_data=True
    s.cycles.seed=71
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=False
    s.cycles.denoising_prefilter='FAST'
    folder=root/key
    folder.mkdir(exist_ok=True)
    def shot(f,tag,view,w,h,spp):
        dst=folder/(tag+'.png')
        if dst.exists() and dst.with_suffix('.json').exists():
            return
        start,cpu=time.monotonic(),time.process_time()
        s.frame_set(f+1)
        camera(s.camera,*view)
        r.resolution_x=w
        r.resolution_y=h
        s.cycles.samples=spp
        r.filepath=str(dst)
        bpy.ops.render.render(write_still=True)
        stats=dict(wall=time.monotonic()-start,cpu=time.process_time()-cpu,
                   rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        dst.with_suffix('.json').write_text(json.dumps(stats))
    for f in range(s.frame_end):
        shot(f,f'{f:03}',view_at(f),216,264,2)
    for name,f,view in DETAILS:
        shot(f,name,view,384,292,6)


def view_at(f):
    if f<19:
        return (0,0,(0,0,1.70),.475)
    if 47<=f<72:
        return (58,1,(0,.01,1.694),.54)
    return (161,3,(.012,.18,1.424),1.21)


DETAILS=[('bangs',13,(9,0,(0,-.066,1.708),.256)),
         ('side',44,(65,1,(.052,-.025,1.689),.31)),
         ('tail',35,(172,2,(0,.274,1.233),.786))]


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    for step in sys.argv[3:]:
        {'bake':bake,'check':check,'render':render}[step](root,sys.argv[2])
