"""Measure predecessor response before changing the distribution of compliance."""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair07'))
from engine import parameters,simulate,transfer
from measure import norm,rms
from drive import benchmark
from solve import source


def audit(root):
    p,g,idx=source(root)
    h,b=benchmark(120,np.asarray(p['pivot']))
    dump=np.load(root/'C120.npz')
    d=dump['guide']
    both=transfer(g,d[::4],dump['theta'][::4],True)
    free,_,_=simulate(g,{**p,'capsules':[]},h,b,120,True,root/'rod.so')
    prop,load,twist=parameters(g,p,True)
    out=[]
    for j,a in enumerate(g):
        s=a['u']
        r=prop[j]
        out.append(dict(label=a['label'],region=a['kind'],count=len(s),pins=int(sum(s<=.05)),
            exact=int(sum(s==0)),locked=not bool(load[j].any()),length_mm=a['length']*1000,
            station_spacing_mm=(norm(np.diff(a['bind'],axis=0))*1000).tolist(),
            velocity_cap_m_s=r[0,8],over_cap=int((norm(np.diff(d[:,j],axis=0))*120>r[0,8]).sum()),
            bend_rate=r[:,3].tolist(),omega=r[:,1].tolist(),damping=r[:,2].tolist(),
            load=load[j].tolist(),twist_drive=twist[j].tolist(),tie=r[:,5].tolist(),
            attachment_alpha=(r[:,0]/(r[:,1]/120)**2).tolist(),
            capsule_effect_rms_mm=rms(d[:,j]-free[:,j])*1000,
            face_guard_rms_mm=rms(np.load(root/'C120.npy',mmap_mode='r')[:,a['ids']]-both[:,a['ids']])*1000))
    (root/'audit.json').write_text(json.dumps(out,indent=2,default=float))
    print('pins',sum(i['pins'] for i in out if not i['locked']),'max cap',sum(i['over_cap'] for i in out))
    for k in ['capsule_effect_rms_mm','face_guard_rms_mm']:
        print(k,max(i[k] for i in out))


if __name__=='__main__':
    audit(Path(sys.argv[1]))
