"""Blender 4.3.2 in-memory variant. Only the three actor Actions are resampled."""
import bpy as b
import numpy as np
from pathlib import Path
import json, sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from retime import mapping,slerp
s=b.context.scene
actor=s.objects['Bentham_mesh']
rig=s.objects['Bentham_arm']
keys=actor.data.shape_keys
root=s.objects['Bentham']
base=[(ob,ob.animation_data.action) for ob in (root,rig,keys)]


def write(a,path,i,x,y):
    fc=a.fcurves.new(path,index=i)
    pts=fc.keyframe_points
    pts.add(len(x))
    pts.foreach_set('co',np.c_[x,y].astype('f').ravel())
    pts.foreach_set('interpolation',np.ones(len(x),dtype='i'))
    fc.update()
    assert pts[0].interpolation=='LINEAR'


def warp(spans,tag):
    x=np.unique(np.r_[1:576,[row[2] for row in spans]])
    src=mapping(x,spans)
    whole=np.floor(src).astype(int)
    assert np.all(np.diff(src)>0)
    for ob,orig in base:
        a=b.data.actions.new('D3A '+tag+' '+orig.name)
        a.id_root=orig.id_root
        groups={}
        for fc in orig.fcurves:
            path=fc.data_path
            if path.endswith('rotation_quaternion'):
                groups.setdefault(path,{})[fc.array_index]=fc
            else:
                write(a,path,fc.array_index,x,[fc.evaluate(t) for t in src])
        for path,curves in groups.items():
            assert len(curves)==4
            q=np.array([[curves[j].evaluate(t) for j in range(4)] for t in range(1,576)])
            out=q[whole-1].copy()
            use=src!=whole
            out[use]=slerp(out[use],q[whole[use]],src[use]-whole[use])
            signs=np.where(np.sum(out[1:]*out[:-1],axis=1)<0,-1,1)
            out[1:]*=np.cumprod(signs)[:,None]
            for j in range(4):
                write(a,path,j,x,out[:,j])
        ob.animation_data.action=a
    b.context.view_layer.update()


def mesh_at(frame):
    s.frame_set(int(frame),subframe=float(frame%1))
    dg=b.context.evaluated_depsgraph_get()
    ob=actor.evaluated_get(dg)
    v=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',v.ravel())
    m=np.asarray(ob.matrix_world)
    cam=s.camera.evaluated_get(dg)
    c=np.array(cam.matrix_world)
    return v@m[:3,:3].T+m[:3,3],np.r_[c[:3,3],c[:3,:3].T.ravel(),cam.data.lens/36,cam.data.shift_x,cam.data.shift_y]


def capture(d,w,tag,spans):
    control=np.load(d/'Release.npy','r')
    cams=np.load(d/'Release-native.npz')['cams']
    mesh=np.lib.format.open_memmap(w/(tag+'.npy'),'w+',dtype='f',shape=control.shape)
    errors=[]; camera=[]; ends=[]
    time=mapping(np.arange(1,576),spans)
    for i,t in enumerate(time):
        xyz,c=mesh_at(i+1)
        mesh[i]=xyz
        camera.append(float(abs(c-cams[i]).max()))
        if t==i+1:
            errors.append(float(abs(xyz-control[i]).max()))
        if i%100==0: print(tag,i,max(camera),max(errors),flush=True)
    mesh.flush()
    for start,old,end,join in spans:
        ends.append(float(abs(mesh_at(end)[0]-control[old-1]).max()))
    info=dict(max_static_m=max(errors),max_camera=max(camera),end_errors_m=ends,changed=int(sum(time!=np.arange(1,576))))
    print(tag,info,flush=True)
    (w/(tag+'-native.json')).write_text(json.dumps(info))
    assert max(errors)<1e-5 and max(camera)<1e-5 and max(ends)<1e-4


if __name__=='__main__':
    w=Path(sys.argv[-2]);d=Path(b.data.filepath).parent
    assert b.app.version==(4,3,2) and (s.frame_start,s.frame_end,s.render.fps)==(1,575,30)
    assert tuple(s[k] for k in ('D2 camera','D2 surface','D2 rotation','D2 H1'))==('CU2','D','visible_rotation','clearance')
    for tag in sys.argv[-1]:
        spans=json.loads((w/'maps.json').read_text())[tag]
        warp(spans,tag)
        capture(d,w,tag,spans)
