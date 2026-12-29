"""Discrete triangles at representative poses using the R5.4C AABB kernel."""
from pathlib import Path
from direction import MeshCache,config
from observe import ptr,regions
import sys,numpy as np,ctypes as ct,csv
def assess(w,source):
    g=dict(np.load(w/'geometry.npz'));cache=MeshCache(source);c=config()
    labels,_,_=regions(g,c)
    # Face incl internal cards, hair, fingers, forearm, upper arm, hat, rest.
    t=g['tri'];base=g['base'].astype('f')
    labels[(g['slots']==6)&(labels==6)]=7
    faces=np.ascontiguousarray(np.c_[t,labels],'i')
    weld=np.unique(base,axis=0,return_inverse=True)[1].ravel().astype('i')
    movement=(labels<6).astype('i')
    run=ct.CDLL(str(w.resolve()/'contact.so')).audit;run.restype=None
    frames=sorted(int(p.stem)for p in (w/'checks').glob('*.npy'))
    names=['face','hair','fingers','forearm','arm','hat','costume','skin']
    n=len(names);res=np.zeros((2,len(frames),n,n,4));strain=[]
    z=t[np.isin(labels,[0,2,3,4,7])]
    a,b=np.unique(np.sort(np.vstack([z[:,[j-1,j]]for j in range(3)])),axis=0).T
    def edges(x):return np.linalg.norm(x[a]-x[b],axis=-1)
    reference=edges(base);use=reference>.001
    with open(w/'checks.csv','w')as fp:
        writer=csv.writer(fp);writer.writerow(['frame','pose','group A','group B','crossings','peak_mm','over_1_mm'])
        for r,f in enumerate(frames):
            poses=[cache[f-1],np.load(w/f'checks/{f:04d}.npy')]
            for j,x in enumerate(poses):
                x=np.ascontiguousarray(x,'f')
                run(ptr(base),ptr(faces),len(t),ptr(weld),ptr(movement),ptr(x),1,len(x),n,1,ptr(res[j,r]))
                for k in range(6):
                    for l in range(k+1,n):
                        count,peak,_,deep=res[j,r,k,l]
                        writer.writerow([f,['old','new'][j],names[k],names[l],int(count),round(peak,4),int(deep)])
            strain.append(np.percentile(abs(edges(poses[0])-edges(poses[1]))[use]/reference[use]*100,[95,99,100]))
    np.savez(w/'contacts.npz',data=res,frames=frames,groups=names,edge=strain)
    for k,l in [(0,1),(0,2),(0,3),(1,2),(1,3),(1,6),(2,6),(3,6),(4,6),(1,7)]:
        u=res[:,:,k,l]
        print(names[k],names[l],u[:,:,0].sum(1),u[:,:,1].max(1),flush=True)
    print('edges',np.max(strain,0))
if __name__=='__main__':assess(*map(Path,sys.argv[1:]))
