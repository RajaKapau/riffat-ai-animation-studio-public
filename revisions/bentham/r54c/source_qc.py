"""Read back the actual native modifiers and compare all vertices to the checkpoint."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from layers import *
w=Path(sys.argv[sys.argv.index('--')+1])
def evaluated():
    ev=mesh.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(ev.data.vertices)*3,'f')
    ev.data.vertices.foreach_get('co',a)
    M=np.array(ev.matrix_world,dtype='f')
    return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
if __name__=='__main__':
    X=np.load(w/'A/mesh.npy','r')
    g=dict(np.load(w/'geometry.npz'));hair=np.unique(g['tri'][np.isin(g['slots'],[11,12])])
    for t in sys.argv[-1]:
        choose(t);check=[];err=[];digest=hashlib.sha256()
        q=dict(np.load(w/'D.npz' if t=='A' else w/(t+'.npz')))
        idx=q['ids'];fixed=np.setdiff1d(np.arange(X.shape[1]),idx)
        frames=range(1,576) if t=='D' else [1,60,86,95,163,199,207,324,348,384,447,452,460,501,575]
        for f in frames:
            s.frame_set(f)
            y=evaluated();x=X[f-1]
            assert np.array_equal(y[fixed],x[fixed]),(t,f,abs(y[fixed]-x[fixed]).max())
            digest.update(y[hair].tobytes())
            error=float(abs((y[idx]-x[idx])-(q['delta'][f-1] if t!='A' else 0)).max()*1000)
            assert error<.03,(f,error)
            err.append(error)
            check.append(hashlib.sha256(y.tobytes()).hexdigest())
            if f%100==0:print(t,f,max(err),flush=True)
        (w/'qc'/('native-'+t+'.json')).write_text(json.dumps(dict(frames=list(frames),peak_error_mm=max(err),hair=digest.hexdigest(),hashes=check)))
