from pathlib import Path
import sys,json
w=Path(sys.argv[sys.argv.index('--')+1]);tag=sys.argv[-1]
replay='--replay' in sys.argv
loc=w/'extracted' if replay else Path(__file__).resolve().parent
sys.path.insert(0,str(loc))
from apply_bounce import apply,b,np,mesh_at,actor
d=Path(b.data.filepath).parent
o=w.parent/'R5.4D.4'
ids=apply(loc if replay else w,tag)
cam=np.load(d/'Release-native.npz')['cams']
err=[]
if replay:
    for name in ['apply_bounce','activate','actor','retime']:
        assert Path(sys.modules[name].__file__).parent==loc
    x=np.load(w/(tag+'.npy'),'r')
    for f in [1,16,61,71,77,158,194,200,209,210,240,319,327,334,343,365,446,452,457,464,503,575]:
        y,c=mesh_at(f)
        err.append(max(abs(y-x[f-1]).max(),abs(c-cam[f-1]).max()))
    print('REPLAY',tag,len(err),max(err))
else:
    base=np.load(o/(tag[0]+'.npy'),'r')
    rest=np.load(d/'geometry.npz')['rest']
    rot=(np.load(o/'pose.npy')[:,6].astype(float)@np.linalg.inv(rest[6]))[:,:3,:3]
    pred=np.load(w/(tag+'-local.npy'),'r')
    y=np.lib.format.open_memmap(w/(tag+'.npy'),'w+',dtype='f',shape=base.shape)
    for i in range(575):
        v,c=mesh_at(i+1)
        y[i]=v
        delta=v-base[i]
        delta[ids]-=pred[i]@rot[i].T
        err.append([abs(delta).max(),abs(c-cam[i]).max()])
        if i%100==0: print(tag,i,np.max(err,axis=0),flush=True)
    y.flush()
    (w/(tag+'-native.json')).write_text(json.dumps(np.max(err,axis=0).tolist()))
assert np.max(err)<1e-5
