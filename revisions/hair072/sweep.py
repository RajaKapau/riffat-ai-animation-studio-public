"""Low-cost 120 Hz calibration in guide space. Validate selected runs on the mesh."""
import sys
from hierarchy import setup,profile,solve,np,TAIL,Path,CFG,json
from character import benchmark,norm,write,unit
from metrics import contacts

GRID={'rear_rate':[.78,1.12],'mass':[.83,1.22],'swing_hz':[.88,1.32],
      'swing_zeta':[.23,.42],'group_hz':[1.22,1.95],'damping':[.85,1.38],
      'torque':[.8,1.25],'bend':[.85,1.45],'proximal':[4,9],
      'tie':[.5,5.0],'common':[.4,1.],'rear_load':[.9,1.16],'front_load':[.88,1.08]}


def probe(root,g,config,k,values):
    seed=json.loads(Path(__file__).with_name('sweep-seed.json').read_text())[k]
    p=profile(config,k,{**seed,**values})
    h,b=benchmark(120,np.array(p['pivot']))
    d,t,q=solve(root,g,p,120,(h,b))
    ids=[i for i,v in enumerate(g) if v['role'] in TAIL]
    tail=d[::4,ids,-1]
    front=d[::4,[i for i,v in enumerate(g) if v['role'] in CFG['families']['front']]]
    mean=tail.mean(1)
    depth=contacts(p,g,dict(guide=d),120)
    return dict(key=k,overrides=values,net_mm=norm(mean).max()*1000,
        peak_mm=norm(tail).max()*1000,velocity=norm(np.diff(tail,axis=0)).max()*30,
        coherence=norm(unit(tail[8:]).mean(1)).mean(),
        relative_mm=norm(tail-mean[:,None]).mean()*1000,
        residual_mm=norm(tail[-1]).max()*1000,
        torque_deg=np.degrees(abs(t).max()),near_mm=norm(d[:,ids,1:4]).mean()*1000,
        front_mm=norm(front).mean()*1000,
        contact_mm=depth['interlock']['peak_mm'])


def sweep(root):
    p,g,_,_=setup(root)
    data=[]
    for key,changes in ([(k,{}) for k in ('C4','C5','C6')]+
                        [('C5',{k:v}) for k,vs in GRID.items() for v in vs]):
        z=probe(root,g,p,key,changes)
        data.append(z)
        print(key,changes,*[round(v,3) for v in list(z.values())[2:]],flush=True)
    write(root/'sweep.json',data)
    combined=[]
    for key in ('C4','C5','C6'):
        for rate,load,damping,hz in [(.78,1.12,1.05,.99),(.77,1.19,.98,.94),
                (.89,1.17,1,1),(.84,1.24,1,.97),(.86,1.25,.9,1.1),
                (.75,1.24,1.1,1.04),(.80,1.27,1.04,1.22)]:
            combined.append(probe(root,g,p,key,dict(rear_rate=rate,rear_load=load,
                damping=damping,swing_hz=hz,swing_zeta=.245,common=.64,group_hz=1.22)))
    write(root/'combined.json',combined)


if __name__=='__main__':
    sweep(Path(sys.argv[1]))
