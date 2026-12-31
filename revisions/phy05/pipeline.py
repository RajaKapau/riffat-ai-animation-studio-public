"""Offline Blender integration. Input is an isolated, explicitly prepared copy."""
import os
import subprocess
import time
from base import (np, json, Path, sys, HERE, f, p3, REFERENCE, evaluate, certify)
from adapter import TO_BLENDER, convert
from transfer import region, costume


def fixture(root):
    m=p3.prev.Fixture()
    p,r=f.stimulus('combined',120)
    verts=[]
    faces=[]
    pins=[]
    groups=[]
    for s,ids in enumerate(m.ids):
        points=list(m.bind[ids])
        t=m.shells[s]-ids[0]
        if s:
            mid={}
            tris=[]
            for i,j,k in t:
                for a,b in [(i,j),(j,k),(k,i)]:
                    if (a,b) not in mid:
                        mid[a,b]=mid[b,a]=len(points)
                        points.append((points[a]+points[b])/2)
                a,b,c=mid[i,j],mid[j,k],mid[k,i]
                tris.extend([[i,a,c],[a,j,b],[c,b,k],[a,b,c]])
            t=np.array(tris)
        x=np.array(points)
        # Distinct proportions with equal proxy volume.
        stretch=np.array([1.08,1/1.08,1]) if s else np.array([1/1.04,1.04,1])
        x=m.centers[s]+(x-m.centers[s])*stretch
        groups.extend([s]*len(x))
        pins.extend(x[:,2]>-.054)
        faces.extend(t+len(verts))
        verts.extend(x)
    x,t=np.array(verts),np.array(faces)
    front=np.flatnonzero(x[:,2]<-.101)
    idx=np.full(len(x),-1)
    idx[front]=np.arange(len(front))
    panels=idx[t[(idx[t]>=0).all(1)]]
    selected,panels=np.unique(panels,return_inverse=True)
    cloth=x[front[selected]]-[0,0,.0015]
    np.savez(root/'source.npz',p=p@TO_BLENDER.T,r=TO_BLENDER@r@TO_BLENDER.T,
             bind=x@TO_BLENDER.T,tri=t,groups=groups,pins=pins,cloth=cloth@TO_BLENDER.T,
             faces=panels.reshape(-1,3))


def stage(root,mode):
    subprocess.run(['blender','-b','-t','2','--factory-startup','--disable-autoexec',
                    '--python-exit-code','1','--python',str(HERE/'blender05.py'),
                    '--',str(root),mode],check=True,env=dict(os.environ,BLENDER_USER_CONFIG=str(root/'config')))


def check_profile(meta):
    if meta['subject'] not in ('synthetic_fixture','verified_adult'):
        raise ValueError('NatuPy requires explicitly verified adult body or neutral fixture')
    if meta['volume_ml']!=400:
        raise ValueError('only calibrated 400 mL proxy, never infer from Body Size')


def solve(root,levels,extreme=False):
    meta=json.loads((root/'rig.json').read_text())
    check_profile(meta)
    src=dict(np.load(root/'mesh.npz'))
    m=p3.prev.Fixture()
    p,r=convert(src['bones'],120)
    start=time.process_time()
    g=p3.Coupled().solve(m,p,r,120)
    a,u,info=evaluate(m,g,120,levels,extreme=extreme)
    report=dict(profile=info,proxy=certify(m,a,u))
    if not all(v['safe'] for v in report['proxy'].values()):
        raise ValueError(report)
    report['solver_cpu_s']=time.process_time()-start
    started=time.process_time()
    d=(a+u)[::4]
    x=src['bind']
    result=np.zeros((len(d),*x.shape))
    report['regions']=[]
    for side in (0,1):
        ids=np.flatnonzero(src['groups']==side)
        reverse=np.full(len(x),-1)
        reverse[ids]=np.arange(len(ids))
        t=reverse[src['tri']]
        t=t[(t>=0).all(1)]
        result[:,ids],row=region(m,side,x[ids],t,src['pins'][ids],d)
        report['regions'].append(row)
    cloth,ids,report['costume']=costume(x,result,src['cloth'],src['faces'])
    report['transfer_cpu_s']=time.process_time()-started
    np.savez(root/'payload.npz',core=result,outer=cloth,ids=ids)
    p3.dump(root/'solve.json',report)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('output',type=Path)
    cli.add_argument('--input',type=Path)
    cli.add_argument('--levels',nargs=3,metavar=('GMI','IMI','IMA'))
    cli.add_argument('--allow-extreme',action='store_true')
    args=cli.parse_args()
    levels=REFERENCE if args.levels is None else {
        k: ('OFF' if v=='OFF' else int(v)) for k,v in zip(('GMI','IMI','IMA'),args.levels)}
    root=args.output.resolve()
    root.mkdir()
    if args.input is None:
        fixture(root)
        stage(root,'fixture')
    else:
        (root/'input.txt').write_text(str(args.input.resolve()))
    stage(root,'extract')
    solve(root,levels,args.allow_extreme)
    stage(root,'bake')
    stage(root,'reload')
