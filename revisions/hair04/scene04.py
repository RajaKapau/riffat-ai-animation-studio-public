"""Private scene adapter, run under bpy with scripts disabled."""
import sys
import json
import time
import resource
import math
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair03'))
from qc03 import snapshot, graph_hash


def load(scene, cfg):
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.open_mainfile(filepath=str(scene.resolve()),use_scripts=False)
    s = bpy.context.scene
    obj = s.objects[cfg['object']]
    if not np.allclose(obj.matrix_world,np.eye(4)) or obj.type!='MESH':
        raise ValueError('require mesh in identity world space')
    return s,obj


def field(items,name,n,dtype='f'):
    data = np.empty(len(items)*n,dtype=dtype)
    items.foreach_get(name,data)
    return data.reshape(len(items),n)


def extract(obj,cfg,out):
    mesh = obj.data
    if mesh.shape_keys or len(mesh.loops)!=3*len(mesh.polygons):
        raise ValueError('require triangular rest mesh without active keys')
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.index_update()
    edges = [(e.verts[0].index,e.verts[1].index) for e in bm.edges
             if any(f.material_index in cfg['slots'] for f in e.link_faces)]
    bm.free()
    names = [g.name for g in obj.vertex_groups]
    bones = [max(v.groups,key=lambda g:g.weight).group if v.groups else -1 for v in mesh.vertices]
    np.savez(out/'mesh.npz',x=field(mesh.vertices,'co',3),
             faces=field(mesh.loops,'vertex_index',1,'i').reshape(-1,3),
             slots=field(mesh.polygons,'material_index',1,'i').ravel(),
             uv=field(mesh.uv_layers.active.data,'uv',2).reshape(-1,3,2),
             normal=field(mesh.corner_normals,'vector',3).reshape(-1,3,3),
             bones=bones,names=names,edges=np.array(edges,dtype=int).reshape(-1,2))


def orient(cam,az,elev):
    a,e=map(math.radians,(az,elev))
    direction=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    return direction


def render(s,cfg,out,tag,mode):
    cam=s.camera
    r=s.render
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    r.threads_mode='FIXED'
    r.threads=4
    r.resolution_percentage=100
    r.use_persistent_data=True
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    s.cycles.use_adaptive_sampling=False
    s.cycles.seed=53
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_prefilter='FAST'
    s.cycles.denoising_use_gpu=False
    folder=out/tag
    folder.mkdir(exist_ok=True)
    def shot(name,w,h,spp):
        r.resolution_x=w
        r.resolution_y=h
        r.filepath=str((folder/(name+'.png')).resolve())
        s.cycles.samples=spp
        start,cpu=time.monotonic(),time.process_time()
        bpy.ops.render.render(write_still=True)
        info=dict(name=name,wall=time.monotonic()-start,cpu=time.process_time()-cpu,
                  rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,spp=spp)
        (folder/(name+'.stats')).write_text(json.dumps(info))
    if mode!='turn':
        fit=json.loads((out/'fit.json').read_text())
        for name,i,(cx,cy,width),w,h in cfg['views_render']:
            a,e,x,y,scale,f=fit[i]['camera']
            px,py=cfg['views'][i]['principal']
            orient(cam,a,e)
            cam.data.type='PERSP'
            cam.data.sensor_fit='HORIZONTAL'
            cam.data.sensor_width=36
            cam.data.lens=36*f/width
            cam.data.shift_x=(cx-px)/width
            cam.data.shift_y=(py-cy)/width
            offset=Vector((px-x,y-py,f))*cfg['unit']/scale
            cam.location=Vector(cfg['pivot'])+cam.rotation_euler.to_matrix()@offset
            shot(name,w,h,cfg['spp'])
    if mode!='still':
        turn=cfg['turntable']
        cam.data.type='ORTHO'
        cam.data.sensor_fit='VERTICAL'
        cam.data.ortho_scale=turn['span']
        cam.data.shift_x=cam.data.shift_y=0
        for j in range(turn['frames']):
            cam.location=Vector(turn['center'])+orient(cam,j*360/turn['frames'],4)*5
            shot('turn%03d'%j,turn['width'],turn['height'],max(5,cfg['spp']-3))



def suggest(scene,out,request):
    # Unknown assets have no accepted correspondences. Only offer a baseline.
    bpy.context.preferences.filepaths.use_scripts_auto_execute=False
    bpy.ops.wm.open_mainfile(filepath=str(scene.resolve()),use_scripts=False)
    candidates=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or not obj.find_armature():
            continue
        slots=[i for i,m in enumerate(obj.material_slots)
               if any(t in m.name.lower() for t in ('hair','髪'))]
        heads=[b.name for b in obj.find_armature().pose.bones if b.name.lower() in ('head','頭')]
        if slots and len(heads)==1:
            candidates.append((obj,slots,heads[0]))
    if len(candidates)!=1:
        raise ValueError('ambiguous hair or rig, supply mapping.json')
    obj,slots,head=candidates[0]
    ids=[v for poly in obj.data.polygons if poly.material_index in slots for v in poly.vertices]
    points=field(obj.data.vertices,'co',3)[ids]
    center=((points.min(0)+points.max(0))/2).tolist()
    span=float(np.ptp(points,axis=0).max())*1.45
    w,h=request['size']
    side=min(w,h)
    view=dict(image=request['image'],viewport=[w,h],principal=[w/2,h/2],
              camera=[0,0,w/2,h/2,side/span,w*2],confidence=0)
    cfg=dict(object=obj.name,slots=slots,head=head,face=[],pivot=center,unit=1,
             views=[view],views_render=[['front',0,[w/2,h/2,side],384,384]],spp=9,
             turntable=dict(center=center,span=span,width=320,height=360,frames=24))
    (out/'mapping.json').write_text(json.dumps(cfg,indent=2))


if __name__=='__main__':
    mode,path,root,*args=sys.argv[1:]
    out=Path(root)
    cfg=json.loads((out/'mapping.json').read_text())
    if mode=='suggest':
        suggest(Path(path),out,cfg)
        sys.exit(0)
    s,obj=load(Path(path),cfg)
    if mode=='extract':
        extract(obj,cfg,out)
    elif mode=='build':
        from validate04 import build
        build(obj,cfg,out)
    else:
        render(s,cfg,out,args[0],mode)
