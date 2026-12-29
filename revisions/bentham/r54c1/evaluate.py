"""Four plans and the prior camera, one time base. Check every presented pose."""
from direction import *
from observe import Visibility,separation
import sys
def original(row):
    return np.r_[.11,2.78,1.24,np.array([[-1,0,0],[0,0,1],[0,1,0]]).ravel(),2.6/row[2],row[0]/row[2],row[1]/row[2]]
def analyze(w,source):
    c=config();g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'pose.npz'))
    t=json.loads((w/'timeline.json').read_text());vis=Visibility(w,g,c)
    regions=groups(g,c);cache=MeshCache(source)
    Q={k:dict(np.load(w/(k+'.npz')))for k in 'ABCD'}
    M=p['root'][:,None]@p['pose']
    axes=M[:,:,:3,:3]@g['rest'][:,:3,:3].transpose(0,2,1)@c['rig_front']
    out={k:{key:[]for key in ['bounds','occlusion','angles','marks','correction','lever']}for k in ['old',*Q]}
    for i in range(len(M)):
        x=cache[i];world=M[i];h=c['head']
        for key,z in out.items():
            y=x;a=original(t['camera']['D'][i])
            ds={j:np.eye(3)for j in Q['D']['joints']}
            if key!='old':
                q=Q[key];a=q['camera'][i];ds=dict(zip(q['joints'],q['delta'][i]))
                y=approximate(x,world,ds,regions,c)
            occ,bd,points=vis.read(y,a);angles=[];lever=[]
            for j in [h,*c['eyes']]:
                v=ds[h]@ds[j]@axes[i,j] if j!=h else ds[h]@axes[i,h]
                pivot=world[h,:3,3]+ds[h]@(world[j,:3,3]-world[h,:3,3])
                angles.append(separation(v,a[:3]-pivot))
                if j!=h:lever.append(separation(ds[h]@axes[i,j],a[:3]-pivot))
            corr=np.degrees(np.linalg.norm(vector(np.array(list(ds.values()))),axis=1))
            for name,value in zip(z,[bd,occ,angles,points,corr,lever]):z[name].append(value)
        if i%50==0:print(i,flush=True)
    for key,z in out.items():np.savez(w/('eval-'+key+'.npz'),**z)
if __name__=='__main__':analyze(*map(Path,sys.argv[1:]))
