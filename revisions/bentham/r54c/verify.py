"""Read back native source actions and remapped curves after a fresh load."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from edit import *
from source_qc import evaluated
def check_files():
    paths=sorted(set(b.utils.blend_paths(absolute=False)))
    assert all(x.startswith('//') and Path(b.path.abspath(x)).is_file() for x in paths),paths
    return {x:hashlib.sha256(Path(b.path.abspath(x)).read_bytes()).hexdigest() for x in paths}
def digest(y):return hashlib.sha256(y.tobytes()).hexdigest()
def run(w):
    r={'deps':check_files(),'look':[s.view_settings.view_transform,s.view_settings.look,s.render.engine,s.render.resolution_x,s.render.resolution_y,s.render.fps,s.frame_end]}
    assert s['C3 view']=='editD'
    print(r['look'],len(r['deps']),flush=True)
    X=np.load(w/'A/mesh.npy','r')
    q=dict(np.load(w/'D.npz'));idx=q['ids']
    fixed=np.setdiff1d(np.arange(X.shape[1]),idx)
    g=dict(np.load(w/'geometry.npz'));hair=np.unique(g['tri'][np.isin(g['slots'],[11,12])])
    assert not np.intersect1d(idx,hair).size
    t=json.loads((w/'timeline.json').read_text())
    err=[];h=hashlib.sha256();orig={};sub={};edited=[];error=[]
    def test(y,f):
        x=X[f-1]
        assert abs(y[fixed]-x[fixed]).max()<3e-5,(f,abs(y[fixed]-x[fixed]).max())
        return float(max(abs(y[fixed]-x[fixed]).max(),abs((y[idx]-x[idx])-q['delta'][f-1]).max())*1000)
    for f,u in enumerate(t['mapping'],1):
        s.frame_set(f)
        y=evaluated();assert np.isfinite(y).all()
        edited.append(digest(y))
        if int(u)==u:
            error.append(test(y,int(u)))
        else:sub[f]=y
        if f%100==0:print('edit',f,max(error),flush=True)
    select('sourceD')
    for f in range(1,576):
        s.frame_set(f);y=evaluated()
        err.append(test(y,f));h.update(y[hair].tobytes())
        orig[f]=digest(y)
        if f%100==0:print('source',f,max(err),flush=True)
    diff=[]
    for f,y in sub.items():
        u=t['mapping'][f-1];s.frame_set(int(u),subframe=u-int(u))
        diff.append(float(np.max(abs(y-evaluated()))*1000))
    r.update(source=orig,edit=edited,hair=h.hexdigest(),source_max_mm=max(err),edit_integer_mm=max(error),fractional_max_mm=max(diff),fractional_count=len(sub),fixed=len(fixed),hair_vertices=len(hair))
    print(max(err),max(error),max(diff),flush=True)
    for mode in ['source'+i for i in 'ABC']+['edit'+i for i in 'ABCD']:
        select(mode);a=mode[-1]
        if mode.startswith('source') and a!='A':z=dict(np.load(w/(a+'.npz')))
        for f in [575,95,1,348,452,73]:
            s.frame_set(f);y=evaluated()
            if mode.startswith('edit'):
                assert digest(y)==edited[f-1] and s.camera.name=='C3 • '+a
            else:
                v=X[f-1].copy()
                if a!='A':v[z['ids']]+=z['delta'][f-1]
                assert np.max(abs(v-y))<3e-5
    (w/'qc/native.json').write_text(json.dumps(r))
    assert max(err+error+diff)<.03 and len(set(edited))==575
if __name__=='__main__':run(Path(sys.argv[-1]))
