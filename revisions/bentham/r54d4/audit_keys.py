"""Inspect underlying animation channels without running an old experiment."""
from pathlib import Path
import bpy as b,numpy as np,sys,json
w=Path(sys.argv[-1])
a=b.data.objects['Bentham_arm'].animation_data.action
r=b.data.actions['Amethyst | baseline R3']
ks=b.data.objects['Bentham_mesh'].data.shape_keys
ids=np.load(w/'integrated.npz')['ids']
def read(k):
    p=np.empty((len(ks.key_blocks[0].data),3),'f')
    k.data.foreach_get('co',p.ravel())
    return p[ids]
vectors=[];ref=[];active=[]
for name in ['Lateral','Depth','Lift']:
    k=ks.key_blocks['Bodice • '+name]
    vectors.append(read(k)-read(ks.key_blocks[0]))
    for dest,act,key in [(ref,r,name),(active,a,'R53_'+name)]:
        fc=act.fcurves.find('["'+key+'"]')
        dest.append([fc.evaluate(i) for i in range(1,576)])
    print(name,ks.animation_data.drivers.find(k.path_from_id('value')).driver.expression)
np.savez(w/'channels.npz',vectors=vectors,ref=np.array(ref).T,active=np.array(active).T)
