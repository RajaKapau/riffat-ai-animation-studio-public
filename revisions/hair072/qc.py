"""Join evaluated triangle observations with head-local diagnostics. Separate shots at the cut."""
import sys,json
from pathlib import Path
from character import setup,enrich,np,write,norm
from metrics import triangles,gates,strain
from full import topology
from hierarchy import CFG

KEYS=['A','C3','C4','C5','C6']
NEW=KEYS[2:]


def read(file):
    return json.loads(file.read_text())


def compile_motion(root,parent):
    prior=read(parent/'QC.json')
    p,g,idx,x=setup(root)
    f=topology(root,p,idx)
    data=dict(stations=prior['stations'],stage='HAIR-07.2',solver_hz=[60,120],bake_fps=30,
        prior_commit=prior['commit'],profile=CFG,artistic='PENDING OWNER REVIEW',
        benchmark=[0,120],natural=dict(credit='NewYear67 · ⑨依くん',source=[62,91],bake=[122,151]),
        calibration=dict(seed=read(Path(__file__).with_name('sweep-seed.json')),
             grid=read(root/'sweep.json'),combined=read(root/'combined.json')))
    for k in KEYS+['C2']:
        m=read(root/f'{k}-metrics.json')
        m['motion']=enrich(root,k,read(root/f'{k}-motion.json'))
        if k not in NEW:
            m['triangle_counts']=prior[k]['triangle_counts']
        if k!='A':
            m['settling']=read(root/f'{k}-settle.json') if k in NEW else prior['settling'][k]
            if not k in NEW:
                m['settling']['recovery_s']=max(v['recovery_s'] for v in m['settling']['groups'])
        if k!='C2':
            d=np.load(root/f'clip{k}120.npy')
            diff=d-np.load(root/f'clip{k}60.npy')
            m['clip']=dict(peak_mm=norm(d).max()*1000,rate_rms_mm=np.sqrt(np.mean(norm(diff)**2))*1000,
                           strain=strain(x,np.concatenate([np.zeros_like(d[:1]),d]),f))
        data[k]=m
    write(root/'motion.json',data)


def validate(root):
    data=read(root/'motion.json')
    play=root/'play'
    rows=read(play/'surface.json')
    assert len(rows)==151
    data['triangle_series']=rows
    for k in NEW:
        m=data[k]
        m['reload']=read(play/f'{k}-reload.json')
        m['solve']=read(root/f'{k}-solve.json')
        m['evaluated_root_mm']=max(row[k]['root_mm'] for row in rows.values())
        m['triangle_counts']=triangles({i:r for i,r in rows.items() if int(i)<=120},k)
        clip={i:r for i,r in rows.items() if int(i)>120}
        m['clip']['triangle_counts']=triangles({str(int(i)-121):r for i,r in clip.items()},k)
        for name,z in m['clip']['triangle_counts'].items():
            z['rest']=rows['0']['static'][name]
        m['gates']=dict(gates(m),count=m['means']['free']['count']==29,
                         natural_eyes=m['clip']['triangle_counts']['eyes']['new_peak']==0,
                         natural_orientation=m['clip']['strain']['min_signed_area_ratio']>0,
                         settings=m['solve']['profile']==CFG[k])
        print(k,m['gates'],m['triangle_counts']['interlock'],flush=True)
        if not all(m['gates'].values()):
            raise ValueError('gate failed')
    write(root/'engineering.json',data)


if __name__=='__main__':
    root=Path(sys.argv[1])
    if sys.argv[2]=='motion':
        compile_motion(root,Path(sys.argv[3]))
    else:
        validate(root)
