"""Compare D/E/F with the same H1 pose and original undeformed reference."""
import sys,json
from pathlib import Path
import numpy as np
from measure import ids, M, local, outer, metrics, hulls, roi, lengths, norm
from direction import project

d,w=map(Path,sys.argv[1:3])
z=np.load(d/'Release.npy','r')
cams=np.load(d/'Release-native.npz')['cams']
base=local(M,z[:,ids]);ref=hulls(base)
bl=lengths(z[:,roi].astype(float));use=bl.min(0)>.001
out={}
for tag in 'DEF':
    y=z if tag=='D' else np.load(w/(tag+'.npy'),'r')
    m=metrics(y)
    assert m['inversions']==0
    x=local(M,y[:,ids])
    length=lengths(y[:,roi].astype(float))
    delta=x-base
    px=np.stack([norm(project(u[ids],c)[:,:2]-project(v[ids],c)[:,:2])*640 for u,v,c in zip(y,z,cams)])
    m.update(vs_D_max_edge_pct=100*abs(length[:,use]/bl[:,use]-1).max(),
             vs_D_max_volume_pct=100*abs(hulls(x)/ref-1).max(),
             vs_D_mm=np.percentile(norm(delta)*1000,[50,95,100]).tolist(),
             vs_D_px=np.percentile(px.max(1),[50,95,100]).tolist(),
             vs_D_accel_peak=float(norm(np.diff(delta,2,axis=0)*900).max()),
             vs_D_speed_peak=float(norm(np.diff(delta,axis=0)*30).max()))
    out[tag]=m
    print(tag,m['outer_residual_mm'],m['max_volume_pct'],m['vs_D_max_volume_pct'],m['edge_pct'][-1],m['vs_D_max_edge_pct'],m['vs_D_px'],flush=True)
(w/'tissue.json').write_text(json.dumps(out,indent=2))
