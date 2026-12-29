"""Comparison data for locked sources. Use all hair vertices and all corrected panel vertices."""
from direction import *
import sys
w=Path(sys.argv[1]);cache=MeshCache(sys.argv[2])
p=dict(np.load(w/'pose.npz'));g=dict(np.load(w/'geometry.npz'))
h=config()['head'];base=p['root']@p['pose'][:,h]
shell=np.unique(g['tri'][np.isin(g['slots'],[11,12])])
v,b,a=g['weights'].T;ids=np.unique(v[np.char.startswith(g['names'][b.astype(int)],'dyn_belt_b')&(a>.5)]).astype(int)
skirt=cache.q['ids']
panel=[];ribbon=[]
hair=np.lib.format.open_memmap(w/'local.npy',mode='w+',shape=(575,len(shell),3),dtype='f')
for i,m in enumerate(base):
    x=cache[i];panel.append(x[skirt]);ribbon.append(x[ids])
    hair[i]=(x[shell]-m[:3,3])@m[:3,:3]
np.savez(w/'original.npz',panel=panel,panel_ids=skirt,ribbon=ribbon,rig_ids=ids)
