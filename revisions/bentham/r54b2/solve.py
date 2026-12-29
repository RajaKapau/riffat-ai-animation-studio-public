"""Solve a private sweep. Keep the control unmodified and compare deterministic repeats."""
from motion import *
from protect import tune,predict
import time,hashlib
def run(w,tags,mode):
    c=read_cfg()
    g,p=inputs(w)
    folder=w/mode
    folder.mkdir(exist_ok=True)
    for tag in tags:
        def make():
            q=solve(g,p,c,tag)
            diag=tune(w,g,p,c,q)
            return finish(p,q),diag
        start=time.monotonic()
        q,rec=make()
        seconds=time.monotonic()-start
        if mode=='plans':
            q2,d=make()
            for k in q:assert np.array_equal(q[k],q2[k]),k
        np.savez(folder/f'{tag}.npz',**q)
        report=dict(controls=len(q['ids']),seconds=round(seconds,3),repeat=mode=='plans',
               guard=rec,sha=hashlib.sha256(q['rot'].tobytes()).hexdigest())
        (folder/f'{tag}.json').write_text(json.dumps(report,indent=2)+'\n')
        print(tag,report,flush=True)
        if mode!='plans':
            ids,delta=predict(g,p,q,np.ones(len(q['ids']),bool))
            d=w/tag
            d.mkdir(exist_ok=True)
            np.savez(d/'offset.npz',ids=ids,delta=delta)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
