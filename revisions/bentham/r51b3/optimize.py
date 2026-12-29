"""Rank measured local profiles on identical poses with hard anchor and contact limits."""
import csv,json,sys
from pathlib import Path
import numpy as np
from measure import coords,island,dimensions

def admissible(r,ref):
    return (r['depth_error']<=ref['projection_tolerance'] and
            r['core_error']<=ref['core_tolerance'] and
            r['upper_z_error']<=ref['core_tolerance'] and
            r['width_gain']>0 and r['height_gain']>0 and
            not r['flips'] and not r['contact_changes'] and not r['outside_max'])

def choose(records,ref):
    valid={name:trial for name,trial in records.items()
           if all(admissible(r,ref) for r in trial['levels'].values())}
    if not valid:raise ValueError('No compatible profile. Preserve the approved anchors.')
    def cost(name):
        return tuple(max(r[field] for r in valid[name]['levels'].values())
                     for field in ('peak','p95'))
    return min(valid,key=cost)

def compare(p,approved,floor,folders):
    c=p['measurement']
    ref=p['approved_reference']
    v,axes=coords(approved['approved'],p['refinement'])
    _,area=island(v,approved['tri'],c)
    track=area & (v[:,1]>c['landmark_cut'])
    upper=area & (v[:,2]>=ref['core_floor'])
    core=upper & (abs(v[:,0])<=ref['upper_core_half_width'])
    def positions(src,k):
        assert np.array_equal(src['approved'],approved['approved'])
        return v+src['d'+k]@axes.T
    def table(folder):
        with (folder/'motion.csv').open() as f:
            rows=list(csv.DictReader(f))
        return {(int(x['frame']),x['size']):x for x in rows}
    tables=[table(f) for f in folders]
    common=sorted(set.intersection(*map(set,tables)))
    assert common
    records={}
    for f,rows in zip(folders,tables):
        src=np.load(f/'local.npz')
        params=json.loads((f/'profile.json').read_text())['size']
        levels={}
        for k in p['size']['anchors']:
            cur=positions(src,k)
            delta=cur-positions(approved,k)
            data=dimensions(cur,track,c)
            lower=dimensions(positions(floor,k),track,c)
            sample=[rows[t] for t in common if t[1]==k]
            def peak(key):return max(float(r[key]) for r in sample)
            levels[k]=dict(depth_error=float(abs(delta[:,1]).max()),
                core_error=float(np.linalg.norm(delta[core],axis=1).max()),
                upper_z_error=float(abs(delta[upper,2]).max()),
                width_gain=data['width']-lower['width'],height_gain=data['height']-lower['height'],
                flips=peak('flips'),outside_max=peak('outside_max'),
                contact_changes=sum(int(r[n]) for r in sample for n in
                    ['added_skin','removed_skin','added_arm','removed_arm']),
                p95=peak('strain_p95'),peak=peak('strain_max'))
        records[f.name]=dict(levels=levels,profile=params)
    return dict(frames=sorted({i for i,k in common}),profiles=records,selected=choose(records,ref))

if __name__=='__main__':
    cfg,old,mid,out,*folders=map(Path,sys.argv[1:])
    result=compare(json.loads(cfg.read_text()),np.load(old),np.load(mid),folders)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(result['selected'])
