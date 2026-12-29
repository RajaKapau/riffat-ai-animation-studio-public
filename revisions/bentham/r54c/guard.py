"""Taper all shape modes near the seam opposite the treatment zone."""
from pathlib import Path
import numpy as np,sys,json
def run(w,out):
    g=np.load(w/'geometry.npz')
    q=dict(np.load(w/'bake.npz'))
    x,y,z=(g['base'][q['ids']]*1000).T
    c=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())['guard']
    def fade(v,limits):
        a,b=limits;t=np.clip((v-a)/(b-a),0,1)
        return t*t*(3-2*t)
    f=np.where(x<0,fade(y,c['y'])*fade(z,c['z']),1).astype('f')
    q['basis']*=f[None,:,None]
    np.savez(out/'bake.npz',**q)
    for tag in 'BCD':
        r=dict(np.load(w/f'{tag}.npz'))
        r['delta']*=f[None,:,None]
        np.savez(out/f'{tag}.npz',**r)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
