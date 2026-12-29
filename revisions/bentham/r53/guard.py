"""Turn protection, collision-driven local correction and repeated-contact windowing."""
import numpy as np,re
from scipy.ndimage import distance_transform_edt
from scipy.spatial.transform import Rotation as R
from physics import unit

def window(flags,width,hold=0):
    if not np.any(flags):return np.zeros(len(flags))
    t=np.clip((distance_transform_edt(~np.asarray(flags,bool))-hold)/width,0,1)
    return 1-t*t*(3-2*t)

def protect(cfg,d,p,contacts,plans,fps):
    c=cfg['guard']
    names=d['names'].tolist()
    root=p['world'][:,names.index(cfg['roles']['root']),:3,:3]
    step=np.r_[0,np.rad2deg(R.from_matrix(root[1:]@root[:-1].transpose(0,2,1)).magnitude())]*fps
    spin=window(step>c['release_dps'],fps*c['blend_seconds'],int(c['guard_seconds']*fps))
    flags=np.zeros(len(root),bool)
    flags[contacts['panel_arm'][:,0].astype(int)-1]=True
    sleeve=window(flags,c['ease_seconds']*fps)
    limits=c['arm']
    center=d['base'][d['tri'][limits['source_triangle']]].mean(0)
    radius=np.linalg.norm(d['base']-center,axis=1)
    influence=np.exp(-(radius/limits['radius'])**2)
    eligible=np.zeros(len(radius),bool)
    eligible[d['tri'][np.isin(d['slots'],limits['allowed'])]]=True
    influence[~eligible|(radius>3*limits['radius'])]=0
    offset=influence[:,None]*np.asarray(limits['displacement'])
    # In a high speed turn, fade out the added cloth response until the new support settles.
    # The fitted hem stays active. The original skirt is already keyed during these pivots.
    for key in 'ABCD':
        q=plans[key]
        q['sleeve']=sleeve*(key==c['apply_to'])
        if key!=c['apply_to']:continue
        for i,name in enumerate(q['names']):
            if re.match(cfg['families'][c['gate_family']]['pattern'],name):
                old=p['rot'][:,names.index(name)]
                new=q['rot'][i]
                aligned=old*np.where((new*old).sum(1)>0,1,-1)[:,None]
                q['rot'][i]=unit(spin[:,None]*aligned+(1-spin[:,None])*new)
    return offset,spin

if __name__=='__main__':
    import sys,json
    from pathlib import Path
    home=Path(__file__).resolve().parent
    work,src,dest=map(Path,sys.argv[1:])
    cfg=json.loads((home/'profiles/bentham.json').read_text())
    dest.mkdir(exist_ok=False)
    load=lambda f:dict(np.load(f))
    fps=json.loads((work/'raw/audit.json').read_text())['fps']
    plans={k:load(src/(k+'.npz')) for k in 'ABCD'}
    layer=load(src/'layers.npz')
    layer['sleeve'],spin=protect(cfg,load(work/'raw/data.npz'),load(work/'raw/poses.npz'),load(work/'A/contacts.npz'),plans,fps)
    np.savez_compressed(dest/'layers.npz',**layer)
    print('protected',int((spin==1).sum()),'blended',int((spin>0).sum()),'arm',np.flatnonzero(plans['D']['sleeve'])+1)
    for k,v in plans.items():np.savez_compressed(dest/(k+'.npz'),**v)
