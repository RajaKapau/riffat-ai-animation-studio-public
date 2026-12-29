"""Run candidate sweeps and produce private mesh-space displacement fields."""
from pathlib import Path
import numpy as np,time,sys,json
from hair import *
from guides import reconstruct
from preserve import flow,temples

def solve(folder,c,tags):
    if not tags or set(tags)-set("BCDE"):raise ValueError(tags)
    g=dict(np.load(folder/'geometry.npz'))
    h=vertices(g,c['slots'])
    control=np.load(folder/'A-local.npy','r')
    H=np.load(folder/'H.npy')
    x=g['base'][h]*1000
    for tag in tags:
        start=time.monotonic()
        dest=folder/tag
        dest.mkdir(exist_ok=True)
        local,guides,push=reconstruct(x,H,c,tag,control)
        raw=local

        local=flow(x,graph(g,h)[1],raw,c,folder/"project.so",control)
        local,guard=temples(x,local,c)
        np.save(dest/"temple.npy",guard)
        np.save(dest/"surface.npy",np.linalg.norm(local-raw,axis=2).astype("f"))
        np.save(folder/(tag+'-local.npy'),local)
        np.save(dest/'correction.npy',push)
        np.save(dest/'guides.npy',guides)
        print(tag,round(time.monotonic()-start,2),np.round(np.percentile(np.linalg.norm(local-local.mean(0),axis=2).mean(0),[25,50,75,95,100]),2),'correction',push.max(),flush=True)
if __name__=='__main__':
    solve(Path(sys.argv[1]),profile(Path(__file__).parent/'profiles/bentham.json'),sys.argv[2])
