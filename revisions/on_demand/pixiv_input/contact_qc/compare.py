import numpy as np,json,itertools
d=json.load(open('base-data.json'))
assert d==json.load(open('revised-data.json'))
A,B=[np.load(n+'.npy').astype(float)*1000 for n in ('base','revised')]
out={}
for side,idx in d['feet'].items():
    events=[]
    z=A[:,idx,2].min(1)
    for yes,group in itertools.groupby(range(120),lambda i:z[i]<5):
        run=list(group)
        if not yes or len(run)<3:continue
        i=run[0]+int(run[0]!=0)
        j=run[-1]-int(run[-1]!=119)
        if j<=i:continue
        # Same sole IDs across both exports and all frames of the event.
        heights=A[i:j+1,idx,2].mean(0)
        ids=np.array(idx)[np.argsort(heights)[:8]].tolist()
        events.append([i+1,j+1,ids])
    out[side]=dict(events=events)
    for tag,a in [('base',A),('revised',B)]:
        steps={}
        runs=[]
        for start,end,ids in events:
            points=a[start-1:end,ids,:2].mean(1)
            dist=np.linalg.norm(np.diff(points,axis=0),axis=1)
            steps.update(dict(zip(range(start+1,end+1),dist.tolist())))
            runs.append([start,end,float(np.linalg.norm(points-points[0],axis=1).max())])
        floor={k:a[:,v,2].min(1).tolist() for k,v in d['patch'][side].items()}
        stats=np.percentile(list(steps.values()),[50,95,100]).tolist()
        print(side,tag,len(steps),np.round(stats,3),max(steps,key=steps.get),np.round(runs,2).tolist())
        print('toe heel minima',*(min(x) for x in floor.values()))
        out[side][tag]=dict(steps=steps,runs=runs,stats=stats,floor=floor)
        if side=='L':
            print('L 65–72',np.round(a[64:72,idx,2].min(1),2))
for tag,a in [('base',A),('revised',B)]:
    clip=np.array(d['clip'])
    xy=a@clip[:2,:3].T/1000+clip[:2,3]
    margins=.5-abs(xy).max(1)/2
    print(tag,'margins',margins.min(0),'floor',a[:,:,2].min(),a[:,:,2].min(1).max())
    out[tag]=dict(margin=margins.tolist(),floor=a[:,:,2].min(1).tolist())
    assert margins.min()>.05 and np.max(abs(a[:,:,2].min(1)))<.001
screen=(B-A)@np.array(d['clip'])[:2,:3].T/1000*[144,256]
print('screen delta',np.linalg.norm(screen,axis=2).max(),abs(screen[:,7977:]).max())
out['screen_px']=np.linalg.norm(screen,axis=2).max(1).tolist()
json.dump(out,open('metrics.json','w'),indent=1)
