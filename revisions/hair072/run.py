"""Build deterministic 30 fps keys from independent 60/120 Hz runs and a recovery extension."""
import sys,time,resource
from hierarchy import setup,profile,solve,np,Path,parameters
from character import norm,benchmark,write
from carrier import natural,join,START,STOP
from full import topology,project
from strain import constraints,project_edges
from metrics import summarize,strain


def separate(g,p,d):
    """Residual station contact pass at output, sharing correction by inverse mass."""
    r=np.array([v['bind'] for v in g])
    v=parameters(g,p,True)[0]
    w=v[:,:,0].copy()
    for j,h in enumerate(g):
        if h['role'] in ('tail','secondary'):
            w[j]/=p['tuning']['mass']
    free=np.flatnonzero(w[:,-1]>0)
    a,b=(free[k] for k in np.triu_indices(len(free),1))
    clearance=np.minimum(norm(r[a]-r[b]),v[a,:,6]+v[b,:,6])
    out=d.copy()
    for station in range(1,d.shape[2]):
        x=r[:,station]+d[:,:,station]
        for _ in range(2):
            e=x[:,a]-x[:,b]
            gap=norm(e)
            f,j=np.where(gap<clearance[:,station]-1.e-7)
            if not len(f):
                break
            i,k=a[j],b[j]
            u=w[i,station]
            z=w[k,station]
            correction=.72*(clearance[j,station]-gap[f,j])/(u+z)
            repair=e[f,j]*(correction/np.maximum(gap[f,j],1.e-10))[:,None]
            np.add.at(x,(f,i),repair*u[:,None])
            np.add.at(x,(f,k),-repair*z[:,None])
        out[:,:,station]=x-r[:,station]
    return out


def run(root,key):
    start=time.process_time()
    config,g,idx,x=setup(root)
    p=profile(config,key)
    faces=topology(root,p,idx)
    state=constraints(x,faces,g,p)
    def build(hz,clip):
        tracks=natural(root,hz) if clip else benchmark(hz,np.array(p['pivot']))
        if not clip and hz==120:
            tracks=tuple(np.concatenate([a,np.repeat(a[-1:],360,axis=0)]) for a in tracks)
        d,t,q=solve(root,g,p,hz,tracks)
        d=separate(g,p,d)
        step=hz//30
        use=slice(START*step,STOP*step,step) if clip else slice(None,None,step)
        mesh=project_edges(project(g,d[use],t[use],p),state,passes=6,tol=.038)
        return d,t,q,mesh
    for hz in (120,60):
        for clip in (False,True):
            name=('clip' if clip else '')+key+str(hz)
            d,t,q,mesh=build(hz,clip)
            if not np.isfinite(mesh).all() or (not clip and mesh[0].any()):
                raise ValueError('invalid motion')
            n=len(d) if clip else hz*4+1
            np.savez(root/f'{name}.npz',guide=d[:n],theta=t[:n],contacts=q[:n])
            np.save(root/f'{name}.npy',mesh[:121])
            if hz==120 and not clip:
                tail=mesh[102:]
                def recovery(y):
                    env=norm(y).max(1)*1000
                    high=np.flatnonzero(env>=5)
                    return None if env[-1]>=5 else (int(high[-1]+1)/30 if len(high) else 0.)
                write(root/f'{key}-settle.json',dict(recovery_s=recovery(tail),
                      groups={v['label']:recovery(tail[:,v['ids']]) for v in g},
                      peak_mm=norm(tail).max(1).tolist()))
                print(key,'recovery',recovery(tail),strain(x,mesh[:121],faces),flush=True)
            for a,b in zip((d,t,q,mesh),build(hz,clip)):
                np.testing.assert_array_equal(a,b)
            print(name,'exact rebuild',flush=True)
    write(root/f'{key}-solve.json',dict(deterministic=True,profile=p['tuning'],
          cpu_s=time.process_time()-start,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    join(root,key)
    data=summarize(root,key)
    print(key,data['proxy']['interlock'],data['means']['free'],flush=True)
    write(root/f'{key}-metrics.json',data)


if __name__=='__main__':
    for key in sys.argv[2:]:
        run(Path(sys.argv[1]),key)
