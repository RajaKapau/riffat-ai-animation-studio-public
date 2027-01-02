"""Characterize motion in the rigid head frame. Distances in SI unless tagged."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair071'))
from full import setup,unit,benchmark
from metrics import sample,write,norm
from engine import inputs

TAIL={'tail','secondary'}


def lag(a,b):
    # Positive shift means the hair response follows the excitation.
    if not a.any() or not b.any():
        return None
    def score(i):
        left,right=(a[:len(a)-i],b[i:]) if i>=0 else (a[-i:],b[:len(a)+i])
        return (left*right).sum()/max(1e-12,np.linalg.norm(left)*np.linalg.norm(right))
    return (int(np.argmax([score(i) for i in range(-9,16)]))-9)/30


def projected(x,d,angle,span):
    # Counter-rotate carrier before a fixed orthographic projection.
    a=np.radians(angle)
    basis=np.array([[np.cos(a),np.sin(a),0],[0,0,1]]).T
    y=(x+d)@basis*(384/span)
    v=d@basis*(384/span)
    extent=np.stack([y.min(1),y.max(1)],1)
    contour=np.abs(extent-extent[0]).max((1,2))
    return dict(angle_deg=angle,span_m=span,peak_envelope_px=contour.max(),
                rms_px=np.sqrt((v**2).sum(-1).mean()),peak_px=norm(v).max(),
                envelope_px=contour.tolist(),peak_step_px=norm(np.diff(v,axis=0)).max())


def stats(x,d,axis,tip,force,corr):
    amp=norm(d)*1000
    speed=norm(np.diff(d,axis=0))*30
    accel=norm(np.diff(d,n=2,axis=0))*900
    net=tip.mean(1)
    lengths=norm(tip).mean(1)
    use=lengths>1e-5
    env=amp.max(1)
    start=np.flatnonzero(env[7:]>=1)
    after=np.flatnonzero(env[102:]>=5)
    power=(abs(np.fft.rfft(net,axis=0))**2).sum(1)
    power[0]=0
    view=projected(x,d,*axis)
    return dict(peak_mm=env.max(),rms_mm=np.sqrt((amp**2).mean()),
                peak_velocity_m_s=speed.max(),peak_acceleration_m_s2=accel.max(),
                onset_s=start[0]/30 if len(start) else None,
                phase_lag_s=lag(force.mean(1),net),
                peak_after_stop_mm=env[85:91].max(),
                overshoot_mm=max(0.,env[85:91].max()-env[85]),
                recovery_s=None if env[-1]>=5 else ((after[-1]+1)/30 if len(after) else 0.),
                follow_through_mm=np.sqrt((amp[102:]**2).mean()),
                dominant_hz=np.fft.rfftfreq(len(net),1/30)[power.argmax()],
                coherence=(norm(net)[use]/lengths[use]).mean() if use.any() else None,
                mean_pair_correlation=np.mean(corr) if len(corr) else None,
                tip_net_peak_mm=norm(net).max()*1000,
                tip_net_mm=(net*1000).tolist(),projection=view,
                peak_per_frame_mm=env.tolist(),peak_speed_m_s=speed.max(1).tolist())


def audit(root,key):
    p,groups,_,x=setup(root)
    g=[v for v in groups if v['role'] not in ('braid','scalp')]
    mesh=np.load(root/(key+'120.npy')).astype(float)
    h,_=benchmark(30,np.array(p['pivot']))
    force=inputs(np.stack([v['bind'] for v in g]),h,30)[:,:,-1]
    weights=[sample(v['u']) for v in g]
    tips=np.stack([(w@mesh[:,v['ids']])[:,-1] for v,w in zip(g,weights)],1)
    flat=(tips-tips.mean(0)).transpose(1,0,2).reshape(len(g),-1)
    valid=norm(flat)>1e-9
    corr=unit(flat)@unit(flat).T
    def row(ids,axis,others):
        sel=np.concatenate([g[i]['ids'] for i in ids])
        data=stats(x[sel],mesh[:,sel],axis,tips[:,ids],force[:,ids],others)
        regions=[]
        angles=[]
        for i in ids:
            use=g[i]['ids']
            w=weights[i]
            pts=x[use]+mesh[:,use]
            vec=unit(w@pts-x[use][g[i]['u']==0].mean(0))
            angles.append(np.degrees(np.arccos(np.clip((vec*vec[0]).sum(-1),-1,1))).max(0))
            regions.append(np.sqrt(w@(norm(mesh[:,use])**2).mean(0))*1000)
        return dict(**data,angular_peak_deg=np.max(angles,0).tolist(),
                    station_rms_mm=np.mean(regions,0).tolist())
    out=dict(ids=[v['label'] for v in g],valid=valid.tolist(),correlation=corr.tolist(),
             groups={},regions={})
    for role in sorted(set(v['role'] for v in g)|{'ponytail','front','all'}):
        roles={'ponytail':TAIL,'front':{'fringe','side','temple','frame'},
               'all':{v['role'] for v in g}}.get(role,{role})
        ids=[i for i,v in enumerate(g) if v['role'] in roles]
        axis=(168,1.05) if role in TAIL|{'ponytail','all','nape'} else (0,.415)
        pairs=[corr[i,j] for i in ids for j in ids if i<j and valid[i] and valid[j]]
        result=row(ids,axis,pairs)
        out['regions'][role]=result
        if role in ('front','ponytail','all'):
            continue
        for i in ids:
            peers=[corr[i,j] for j in ids if i!=j and valid[j] and valid[i]]
            out['groups'][g[i]['label']]=dict(role=role,**row([i],axis,peers))
    write(root/f'{key}-motion.json',out)
    for r in ['front','ponytail','tail','secondary']:
        z=out['regions'][r]
        print(key,r,np.round([z[k] or 0 for k in ['peak_mm','rms_mm','peak_velocity_m_s',
            'peak_acceleration_m_s2','tip_net_peak_mm','phase_lag_s','dominant_hz','coherence',
            'mean_pair_correlation','overshoot_mm','follow_through_mm']]+[z['projection']['peak_envelope_px'],
            z['projection']['peak_step_px'],z['angular_peak_deg'][-1]],3),flush=True)


def enrich(root,key,records):
    """Within-lock coherence and region settling, including short hair and singletons."""
    _,g,_,x=setup(root)
    mesh=np.load(root/(key+'120.npy'),mmap_mode='r')
    for v in g:
        if v['role'] in ('braid','scalp'):
            continue
        a=records['groups'][str(v['label'])]
        d=mesh[:,v['ids']].astype(float)
        active=norm(d).mean(1)
        use=active>1e-5
        a['coherence']=float((norm(d.mean(1))[use]/active[use]).mean()) if use.any() else None
        a['side_projection']=projected(x[v['ids']],d,68,.465)
    for role in ('front','ponytail'):
        ids=np.concatenate([v['ids'] for v in g if
             v['role'] in (TAIL if role=='ponytail' else ('fringe','frame','side','temple'))])
        d=mesh[:,ids].astype(float)
        row=records['regions'][role]
        row['turn_peak_mm']=float(norm(d[7:47]).max()*1000)
        row['turn_envelope_px']=max(row['projection']['envelope_px'][7:47])
        row['stop_envelope_px']=max(row['projection']['envelope_px'][72:91])
    return records


if __name__=='__main__':
    for key in sys.argv[2:]:
        audit(Path(sys.argv[1]),key)
