"""Private retargeted pose extract. Preserve integer samples and pre-roll, no audio or VMD export."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation,Slerp
from character import setup
from drive import affine

START,STOP=62,92


def extract(assets,root):
    rig=list(json.loads((assets/'rig.json').read_text())['bones'])
    d=np.load(assets/'run'/'pose.npz')
    axes=[0,2,1]
    def matrix(name):
        i=rig.index(name)
        rot=d['rot'][:STOP+1,i][:,axes][:,:,axes]
        pivot=d['rest'][i,axes]*.08
        return affine(rot,pivot,d['heads'][:STOP+1,i][:,axes]*.08-pivot)
    np.savez(root/'clip.npz',H=matrix('頭'),D=matrix('上半身3'))


def natural(root,hz):
    def interpolate(m):
        t=np.arange(len(m))
        u=np.arange((len(m)-1)*(hz//30)+1)*30/hz
        q=np.tile(np.eye(4),(len(u),1,1))
        q[:,:3,:3]=Slerp(t,Rotation.from_matrix(m[:,:3,:3]))(u).as_matrix()
        q[:,:3,3]=PchipInterpolator(t,m[:,:3,3])(u)
        q[::hz//30]=m
        return q
    with np.load(root/'clip.npz') as data:
        return tuple(interpolate(data[k]) for k in ('H','D'))


def join(root,key):
    # Hard cut. Bakes contain independent clips, with no handoff of simulation state.
    folder=root/'play'
    folder.mkdir(exist_ok=True)
    for name in ('Base.blend','profile.json','attrs.npz','B-geom.npz','invariants.json'):
        if not (folder/name).exists():
            (folder/name).symlink_to((root/name).resolve())
    if not (folder/'drive.npz').exists():
        with np.load(root/'drive.npz') as d:
            np.savez(folder/'drive.npz',**{k:np.concatenate([d[k],a[START:STOP]])
                    for k,a in zip(('H','D'),natural(root,30))})
    name=key+'120.npy'
    np.save(folder/name,np.concatenate([np.load(root/name),np.load(root/('clip'+name))]))


if __name__=='__main__':
    from legacy import old
    from full import configure,settings,simulate,law,project,topology
    from strain import constraints,project_edges
    assets,root=map(Path,sys.argv[1:])
    extract(assets,root)
    p,g,idx,x=setup(root)
    state=constraints(x,topology(root,p,idx),g,p)
    for hz in (120,60):
        d=old(root,assets,assets/'run/physics_bullet.so',assets/'model/Gratia_MMD/Gratia.pmx',
              hz,drive=natural(root,30))
        np.save(root/f'clipA{hz}.npy',d[START:STOP])
        profile=configure(p,settings('C3'))
        m,t,_=simulate(g,profile,*natural(root,hz),hz,True,root/'rod.so',profile_law=law)
        use=slice(START*(hz//30),STOP*(hz//30),hz//30)
        np.save(root/f'clipC3{hz}.npy',project_edges(project(g,m[use],t[use],profile),state))
    for key in ('A','C3'):
        join(root,key)
