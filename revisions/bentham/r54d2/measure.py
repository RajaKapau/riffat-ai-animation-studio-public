"""Compare deformation against the same evaluated pose, not world travel."""
from audit import *
from soft import *
norm=lambda x:np.linalg.norm(x,axis=-1)
q=np.load(w/'surface.npz');p=q['p'];outer=q['outer'];skin=q['skin']
faces=T[np.any(np.isin(T,ids),1)]
roi,tri=np.unique(faces,return_inverse=True);tri=tri.reshape(-1,3)
edges=np.unique(np.sort(np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),1),axis=0)
def lengths(x):return norm(x[:,edges[:,1]]-x[:,edges[:,0]])
def normal(x):
 a,b,c=[x[:,i] for i in tri.T]
 return np.cross(b-a,c-a)
ref=X[:,roi].astype(float);bl=lengths(ref);n=normal(ref)
def hulls(x):
 return np.array([volume(x[:,s],shell(p[s])) for s in (p[:,0]>0,p[:,0]<0)])
refx=local(M,X[:,ids]);V=hulls(refx)
def stats(x):return np.round(np.percentile(x,[10,50,90,99,100]),6).tolist()
def peak(a):return int(np.argmax(np.max(a.reshape(len(a),-1),1))+1)
def metrics(Y):
 x=local(M,Y[:,ids]);d=x-refx;dm=norm(d)*1000
 xx=Y[:,roi].astype(float);nn=normal(xx)
 angle=np.degrees(np.arctan2(norm(np.cross(nn,n)),(nn*n).sum(-1)))
 use=bl.min(0)>.001
 strain=abs(lengths(xx)[:,use]/bl[:,use]-1)*100
 anchored=p[:,1]>=-.087
 movement=x-x.mean(0)
 residual=movement[:,outer]-movement[:,outer].mean(1,keepdims=True)
 rms=lambda a:float(np.sqrt((a**2).mean())*1000)
 amp=np.sqrt((dm**2).mean(0))
 return dict(delta_mm=stats(dm),peak=peak(dm),rms_bins=np.histogram(amp,[0,.01,.1,.25,.5,1,2,10])[0].tolist(),outer_residual_mm=stats(norm(residual)*1000),outer_z_rms=rms(movement[:,outer,2].mean(1)),skin=stats(dm[:,skin]),garment=stats(dm[:,~skin]),anchor_max=dm[:,anchored].max(),max_volume_pct=abs(hulls(x)/V-1).max()*100,edge_pct=stats(strain),edge_peak=peak(strain),normal_degrees=stats(angle),inversions=int((angle>=90).sum()),acceleration_mss=stats(norm(np.diff(x,n=2,axis=0))*900),delta_acceleration_mss=stats(norm(np.diff(d,n=2,axis=0))*900))
if __name__=='__main__':
 report={}
 for tag in sys.argv[2:] or 'ABCD':
    report[tag]=metrics(np.load(w/(tag+'.npy'),'r'))
    print(tag,report[tag],flush=True)
 (w/'qc/surface.json').write_text(json.dumps(report,indent=2))
