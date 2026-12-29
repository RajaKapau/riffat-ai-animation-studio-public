"""D4 delta entry point. One in-memory candidate per fresh REC-05 file."""
from pathlib import Path
import sys,json,hashlib
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here if (here/'actor.py').exists() else here.parent/'r54d3'))
from actor import b,keys,np,actor,rig,s,write,warp,mesh_at
BASE='9b004742cfc61268cc7ef936f6f30559cb1473799c0e52d83820c55c0dab1bdf'


def install(root,tag):
    if not __debug__ or b.app.version!=(4,3,2) or tag not in list('FGHI'):
        raise ValueError('Use Blender 4.3.2 and a single D4 tag')
    path=Path(b.data.filepath)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==BASE and 'D4' not in s
    assert (s['Bounce'],s['bust_size'],s['bust_shape'])==(4,7,1)
    assert (s['D2 camera'],s['D2 surface'],s['D2 rotation'],s['D2 H1'])==('CU2','D','visible_rotation','clearance')
    assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,575,30,1)
    assert s.world['studio_light']=='L02' and s.view_settings.look=='AgX - High Contrast'
    assert all(Path(p).is_file() for p in b.utils.blend_paths(absolute=True) if p)
    maps=json.loads((root/'maps.json').read_text())
    warp(maps['B'],'B')
    a=keys.animation_data.action
    a.name='D4 '+tag
    xyz=np.empty((len(actor.data.vertices),3),'f')
    keys.key_blocks[0].data.foreach_get('co',xyz.ravel())
    layers=[('integrated','F')]+([('directions',tag)] if tag!='F' else [])
    for name,k in layers:
        z=dict(np.load(root/(name+'.npz')))
        assert z[k].shape==(575,len(z['basis'])) and np.max(abs(z[k]))<1
        for j,mode in enumerate(z['basis']):
            key=actor.shape_key_add(name=f'D4 {k} {j:02}',from_mix=False)
            key.slider_min=-1
            out=xyz.copy()
            out[z['ids']]+=mode@np.linalg.inv(np.asarray(actor.matrix_world)[:3,:3]).T
            key.data.foreach_set('co',out.ravel())
            write(a,key.path_from_id('value'),0,np.arange(1,576),z[k][:,j])
    s['D4']=tag
    s.frame_set(1)
    b.context.view_layer.update()
    return z['ids']


if __name__=='__main__':
    tag,*dest=sys.argv[sys.argv.index('--')+1:]
    install(here,tag)
    if dest:
        path=Path(b.data.filepath).with_name(dest[0])
        if len(dest)!=1 or path.suffix!='.blend' or path.exists():raise ValueError('Use a new sibling .blend file')
        b.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
