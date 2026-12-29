"""Summarize occlusion, contact and diagnostic silhouette from the real captures."""
from pathlib import Path
import numpy as np,json,sys,cv2
cv2.setNumThreads(1)
def measure(w):
    q=w/'qc'
    result={}
    for tag in 'ABCDE':
        groups={}
        for key,table in np.load(q/f'{tag}-contacts.npz').items():
            assert table.shape==(575,4)
            a,b,_,d=table.T
            groups[key]=dict(frames=int((a>0).sum()),pairs=int(a.sum()),over1=int(d.sum()),
                             peak_mm=round(float(b.max()),4),peak_frame=int(b.argmax()+1))
        vis=np.loadtxt(q/f'{tag}-visible.csv',delimiter=',',skiprows=1)
        assert vis.shape==(575,6)
        groups['face_frontal']=dict(unblocked=int(vis[:,3].sum()),frames=int((vis[:,3]>0).sum()),
                                    over1=int(vis[:,4].sum()),peak_mm=round(float(vis[:,5].max()),4),
                                    peak_frame=int(vis[:,5].argmax()+1))
        if tag in 'DE':
            for v in ('portrait','rear'):
                seq=[]
                for f in range(1,54):
                    a,b=[cv2.imread(str(w/'sil'/t/v/f'{f:04d}.jpg'),0)>128 for t in ('A',tag)]
                    seq.append(100*(a^b).sum()/(a|b).sum())
                groups[v+'_xor']=dict(median_pct=round(float(np.median(seq)),3),peak_pct=round(float(max(seq)),3),
                                      peak_frame=int(np.argmax(seq)+1))
        result[tag]=groups
    (q/'collisions.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':measure(Path(sys.argv[1]))
