from solve import *
w=Path(sys.argv[1]);q=dict(np.load(w/'first.npz'));c=q['cam']
b=np.load(w/'qc/H1-visibility.npz');good=q['good']
for start,end,*_,j in json.loads(Path(__file__).with_name('match.json').read_text())['shots']:
 if j:continue
 sel=(good>=start-1)&(good<end);x=good[sel]
 left,right=b['bounds'][sel,2,:2].T
 mid=(left-right)*.5
 shift=blur(mid,2.6,mode='nearest')
 extent=np.maximum(.5+shift-left,.5-shift-right)
 scale=min(.96,.492/max(extent))
 print(start,scale)
 c[x,12]*=scale;c[x,13]=c[x,13]*scale+shift*scale*.5625
 c[x,14]=c[x,14]*scale-.12*(1-scale)
for col in c.T:col[:]=np.interp(np.arange(len(c)),good,col[good])
u,_,vh=np.linalg.svd(c[:,3:12].reshape(-1,3,3))
c[:,3:12]=(u@vh).reshape(-1,9)
np.savez(w/'fit.npz',**q)
