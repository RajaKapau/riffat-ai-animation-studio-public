import json,numpy as np
A,B,C=[json.load(open(x+'.json')) for x in ['frozen','reverse','random']]
delta=np.linalg.norm(np.load('reverse-hair.npy')-np.load('frozen-hair.npy'),axis=2)*1000
depth=[np.load(k+'-depth.npy')*1000 for k in ['frozen','reverse']]
print('motion mm peak, per-frame median peak, vertices >1 mm',delta.max(),np.median(delta.max(1)),(delta.max(0)>1).sum())
print('error',max(v['error'] for v in B.values()),max(v['error'] for v in C.values()))
for key in ['pairs','cross','geo','keys','margin','floor']:
 print(key,'identical',sum(A[f][key]==B[f][key] for f in A))
for key in ['face','body','count','worst']:
 print(key,[(sum(x[key] for x in d.values()),max((x[key],f) for f,x in d.items())) for d in [A,B]],'increase frames',sum(A[f][key]<B[f][key] for f in A))
print('max pair depth increase mm',(depth[1]-depth[0]).max())
print('sum depth mm worst frame',[(x.sum(),x.sum(1).max(),x.sum(1).argmax()+1) for x in depth])
print('margin',np.min([x['margin'] for x in B.values()],0))
print('joints',len(json.load(open('weights.json'))['moving']))
d=(np.load('reverse-hair.npy')-np.load('frozen-hair.npy'))*1000
print('frames >1 mm',int((np.linalg.norm(d,axis=2).max(1)>1).sum()))
print('max interframe change to relative displacement mm',np.linalg.norm(np.diff(d,axis=0),axis=2).max())
