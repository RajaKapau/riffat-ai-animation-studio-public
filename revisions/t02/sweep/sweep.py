"""Fixed orthographic framing computed from evaluated poses, Blender 4.3.2."""
import hashlib, json, time
from pathlib import Path
import bpy as b
import numpy as np
from mathutils import Vector as V

D = Path(__file__).resolve().parent
source = D.parents[2] / 'validation/phase08/previs.py'
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'fc2a34d2abaaa70f4b93bdc2c0f2a9021aedbea742295dec5afed65bae39386c'
exec(compile(raw.split(b'log=[]')[0],str(source),'exec'))
assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,120,30,1)
assert cam.data.type=='ORTHO' and s.render.pixel_aspect_x==s.render.pixel_aspect_y
s.render.resolution_percentage=100
s.render.threads_mode='FIXED'
s.cycles.use_adaptive_sampling=False
cam.data.dof.use_dof=False
axis=V((-.24,-1,.09)).normalized()
q=(-axis).to_track_quat('-Z','Y')
cam.rotation_euler=q.to_euler()
frames=range(1,121)
def points():
    obj=o.evaluated_get(b.context.evaluated_depsgraph_get())
    assert len(obj.data.vertices)==len(o.data.vertices)
    xyz=np.empty((len(obj.data.vertices),3),dtype=np.float32)
    obj.data.vertices.foreach_get('co',xyz.ravel())
    return np.column_stack((xyz,np.ones(len(xyz)))) @ np.array(obj.matrix_world).T

bounds=[]
for f in frames:
    s.frame_set(f)
    local=points()[:,:3] @ np.array(q.to_matrix())
    bounds.append([local.min(0),local.max(0)])
lo=np.min(bounds,0)[0]
hi=np.max(bounds,0)[1]
scale=max((hi[0]-lo[0])*16/9,hi[1]-lo[1])/.87
cam.data.ortho_scale=scale
cam.location=q @ V((lo+hi)/2)+axis*10
b.context.view_layer.update()
pose=np.array(cam.matrix_world)
groups={'eyes':sorted(eye)}
for key,names in [('head',['head']),('left',['lfoot','ltoes']),('right',['rfoot','rtoes'])]:
    groups[key]=[v.index for v in o.data.vertices if any(o.vertex_groups[g.group].name in names and g.weight>0 for g in v.groups)]
    assert groups[key]
report=dict(blender=b.app.version_string,scale=scale,pose=pose.tolist(),minima=lo.tolist(),maxima=hi.tolist(),
            groups={k:len(v) for k,v in groups.items()},frames={},renders={})
def margin(xy):
    return np.minimum(xy.min(0),1-xy.max(0)).tolist()
for f in frames:
    s.frame_set(f)
    dep=b.context.evaluated_depsgraph_get()
    c=cam.evaluated_get(dep)
    delta=float(np.max(np.abs(np.array(c.matrix_world)-pose)))
    assert delta<1e-6 and abs(c.data.ortho_scale-scale)<1e-6
    matrix=c.calc_matrix_camera(dep,x=540,y=960) @ c.matrix_world.inverted()
    clip=points() @ np.array(matrix).T
    assert np.max(np.abs(clip[:,2]/clip[:,3]))<1
    xy=.5+.5*clip[:,:2]/clip[:,3,None]
    m=margin(xy)
    assert min(m)>=.05,(f,m)
    bottom=sorted(c.data.view_frame(scene=s),key=lambda p:p.y)[:2]
    hits=[]
    for v in bottom:
        origin=c.matrix_world @ V((v.x,v.y,-c.data.clip_start))
        hit,loc,_,_,obj,_=s.ray_cast(dep,origin,-axis,distance=c.data.clip_end)
        assert hit and obj.name=='Mint',(f,obj)
        hits.append(list(loc))
    report['frames'][f]=dict(margin=m,delta=delta,floor=hits,
        **{k:margin(xy[indices]) for k,indices in groups.items()})
def save():
    (D/'sweep.json').write_text(json.dumps(report,indent=1))
save()
def render(f,width,samples):
    s.frame_set(f)
    s.render.resolution_x=width
    s.render.resolution_y=width*16//9
    s.cycles.samples=samples
    name=f'B-{width}-{f:03}.png'
    s.render.filepath=str(D/name)
    start=time.monotonic()
    b.ops.render.render(write_still=True)
    report['renders'][name]=dict(samples=samples,seconds=time.monotonic()-start)
    save()
for f in sorted(set([1,30,53,54,69,81,90,120]+list(range(54,84,2))+[
        min(frames,key=lambda i:report['frames'][i]['margin'][j]) for j in range(2)])):
    render(f,216,6)
render(69,540,64)
