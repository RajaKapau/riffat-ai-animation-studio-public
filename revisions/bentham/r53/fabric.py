"""Secondary diagnostic independent of body size. Compare cloth edges with their own temporal median."""
from pathlib import Path
import sys,numpy as np,json
from fit import edges,norm

work,out=map(Path,sys.argv[1:])
cfg=json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())
d=np.load(work/'raw/data.npz')
e=edges(d['tri'][np.isin(d['slots'],cfg['fit']['slots'])])
results={}
for tag,folder in [('A','A'),('B','VB'),('C','VC'),('D','D')]:
    mesh=np.load(work/folder/'mesh.npy',mmap_mode='r')
    length=np.stack([norm(frame[e[:,0]]-frame[e[:,1]]) for frame in mesh])
    med=np.median(length,axis=0)
    mask=med>=.0005
    spread=abs(length[:,mask]/med[mask]-1)
    i,j=np.unravel_index(spread.argmax(),spread.shape)
    results[tag]=dict(measured=int(mask.sum()),short_skipped=int((~mask).sum()),edge=e[mask][j].tolist(),peak=float(spread[i,j]),
        p99=float(np.percentile(spread,99)),frame=int(i+1),above_20=int((spread>.20).sum()))
    print(tag,results[tag],flush=True)
out.write_text(json.dumps(results,indent=2)+'\n')
