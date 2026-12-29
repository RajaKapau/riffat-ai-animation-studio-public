import numpy as np,json
d=json.load(open('base-data.json'))
for name in ['base','revised']:
 a=np.load(name+'.npy')*1000
 for side,idx in d['feet'].items():
    v=a[:,idx]
    for f in [66,69,70,71,72]:
        x,y=v[f-2:f]
        mask=(x[:,2]<5)&(y[:,2]<5)
        print(name,side,f,round(float(y[:,2].min()),3),int(mask.sum()),round(float(np.median(np.linalg.norm((y-x)[mask,:2],axis=1))),3) if mask.any() else None)
