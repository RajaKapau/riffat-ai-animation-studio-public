from pathlib import Path
import sys,json,hashlib
y=Path(sys.argv[-2]);tag=sys.argv[-1]
folder=y/'extracted'
sys.path.insert(0,str(folder))
from integrate import install,s,b,np,mesh_at,actor
install(tag)
for mod in ['integrate','actor','apply_bounce','activate','materials','surface']:
    assert Path(sys.modules[mod].__file__).parent==folder
d=Path(b.data.filepath).parent
w=y.parent/'R5.4E.1'
base=np.load(w/'G30.npy','r')
cam=np.load(d/'Release-native.npz')['cams']
assert len(actor.data.materials)==15 and all(mat.use_nodes for mat in actor.data.materials)
files=[Path(x) for x in b.utils.blend_paths(absolute=True) if x]
assert all(x.is_file() for x in files)
assert len([i for i in b.data.images if i.source=='FILE'])==27
assert (s.view_settings.look,s.world['studio_light'],s['bust_size'],s['bust_shape'])==('AgX - High Contrast','L02',7,1)
score=np.loadtxt(folder/'score.csv',delimiter=',')
colors=np.loadtxt(folder/'reflection.csv',delimiter=',')
assert np.array_equal(score,np.loadtxt(w/'score.csv',delimiter=','))
spans=json.loads((folder/'maps.json').read_text())['B']
assert [a for a,_,_,_ in spans]==[61,194,327,446]
assert all(abs(c-a-1800/114.994)<.0001 for a,_,c,_ in spans)
frames=range(1,576) if tag=='V2' else [1,16,61,77,110,194,200,209,319,327,334,350,351,352,446,452,464,490,503,575]
errors=[]
for f in frames:
    v,c=mesh_at(f)
    e=0
    if tag!='Base':
        n=next(n for n in s.world.node_tree.nodes if n.label=='E2 • Porcelain MG-B')
        e=np.max(abs(np.array([n.inputs[j].default_value[:3] for j in (1,2)]).ravel()-colors[f-1]*.54))
    errors.append([abs(v-base[f-1]).max(),abs(c-cam[f-1]).max(),float(e)])
    if f%100==0:print(f,np.max(errors,axis=0),flush=True)
err=np.max(errors,axis=0)
assert err[0]<1e-5 and err[1]==0 and err[2]<1e-6
info=dict(count=len(frames),mesh_m=err[0],camera=err[1],color=err[2],dependencies=len(files))
(y/(tag+'-replay.json')).write_text(json.dumps(info))
print(info)
