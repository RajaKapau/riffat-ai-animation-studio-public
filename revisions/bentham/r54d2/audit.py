from pathlib import Path
import numpy as np,json,sys
w=Path(sys.argv[1]);g=dict(np.load(w/'geometry.npz'));a=json.load(open(w/'audit.json'))
base=g['base'];T=g['tri'];slots=g['slots'];v,b,k=g['weights'].T;v=v.astype(int);b=b.astype(int);M=np.load(w/'A-native.npz')['pose'];X=np.load(w/'A.npy','r')
def weight(ids):return np.bincount(v,weights=np.isin(b,ids)*k,minlength=len(base))
def local(M,x):
 F=M[:,carrier]@np.linalg.inv(g['rest'][carrier])
 return (x-F[:,None,:3,3])@F[:,:3,:3]
calibration=json.loads(Path(__file__).with_name('soft_profile.json').read_text())
carrier=calibration['carrier']
ch=weight(range(*calibration['region']));ids=np.where(ch>0)[0]
if __name__=='__main__':
 print(a['mods'],a['normals'],a['rigid'],len(a['keys']),[n for n in a['keys'] if any(t in n.lower() for t in ['support','size','bounce','soft','rig','shape'])]);print(a['materials'][6:9])
 for i in range(285,296):
    print(i,g['names'][i],a['bones'][g['names'][i]],(b==i).sum(),np.sum((b==i)&(k>.9)))
 print('region',len(ids),base[ids].min(0),base[ids].max(0),np.percentile(ch[ids],[10,25,50,75,90]))
 print('slots',np.unique(slots[ch[T].mean(1)>.01],return_counts=True))
 x=local(M,X[:,ids]);print('bounds',x[0].min(0),x[0].max(0))
 amp=np.sqrt(np.mean(np.sum((x-x.mean(0))**2,axis=2),0))*1e3
 for lo,hi in [(0,.1),(.1,.5),(.5,.9),(.9,1.01)]:
    use=(ch[ids]>lo)&(ch[ids]<=hi);print(lo,use.sum(),np.percentile(amp[use],[10,50,90]))
 print('pose',M.shape)
