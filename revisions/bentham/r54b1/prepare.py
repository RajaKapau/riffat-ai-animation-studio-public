import sys, numpy as np
from pathlib import Path
from hair import *
folder=Path(sys.argv[1])
cfg=profile(Path(__file__).parent/'profiles/bentham.json')
g=dict(np.load(folder/'geometry.npz'))
p=dict(np.load(folder/'A/poses.npz'))
h=vertices(g,cfg['slots'])
H=local_transform(g,p,cfg['head'])
M=skin_matrix(g,p,H,h)
np.save(folder/'transport.npy',M)
A=np.lib.format.open_memmap(folder/'inverse.npy',mode='w+',dtype='f',shape=M.shape)
for q in range(0,len(H),25):A[q:q+25]=invert(M[q:q+25])
A.flush()
x=g['base'][h]*1000
for tag in 'ASV':
    if (folder/tag/'mesh.npy').exists():
        local=local_motion(g,H,np.load(folder/tag/'mesh.npy','r'),h)
        np.save(folder/(tag+'-local.npy'),local)
a=np.load(folder/'A-local.npy')
print('inverse roundtrip',np.max(abs(np.einsum('fnij,fnj->fni',M,np.einsum('fnij,fnj->fni',A,a))-a)))
np.save(folder/'H.npy',H)
