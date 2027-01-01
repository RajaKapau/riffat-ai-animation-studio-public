"""Private HAIR-04 review. Run in a fresh output directory."""
import argparse
from pathlib import Path
import subprocess
import sys
import shutil
import hashlib
import cv2
import numpy as np
from analysis04 import inspect, load, write
from alignment import align
from geometry import groups, describe, rebuild
from optimize import solve


def propose(out,cfg,m,fit,strength):
    mapping,labels=groups(m,cfg)
    proposals={k:{} for k in 'ABCD'}
    results={}
    anchors=[]
    selected=[]
    for j,(name,g) in enumerate(mapping.items()):
        if not g['selected']:
            continue
        selected.append(j)
        anchors.extend(g['vertices'][describe(m,g)['u']==0])
        results[name],accepted=solve(m,cfg,fit,g,strength)
        for k,v in accepted.items():
            proposals[k][name]=v
    pos={}
    for k,preset in proposals.items():
        pos[k]=rebuild(m,mapping,preset,strength)
        if not np.array_equal(pos[k],rebuild(m,mapping,preset,strength)):
            raise ValueError('non-deterministic rebuild')
    write(out/'fits.json',results)
    write(out/'trial.json',proposals)
    np.savez(out/'positions.npz',labels=labels,selected=np.array(selected,int),
             anchors=np.array(anchors,int),**pos)


def finalize(out,strength):
    checks=load(out/'validation.json')
    presets=load(out/'trial.json')
    rows=load(out/'fits.json')
    scores={}
    for tag in 'BCD':
        if 'fallback' in checks[tag]:
            presets[tag]={}
            continue
        scores[tag]=sum(rows[name][tag]['held_gain'] for name in presets[tag])
    # Prefer fewer controls when improvements are within a half-pixel per patch.
    best='A'
    for k,gain in scores.items():
        if gain>scores.get(best,0)+(0 if best=='A' else .5*len(presets[k])):
            best=k
    write(out/'presets.json',dict(strength=strength,corrections=presets,recommendation=best))
    return best


def summarize(out):
    final=load(out/'presets.json')
    checks=load(out/'validation.json')
    fit=load(out/'fits.json')
    result={}
    for k,preset in final['corrections'].items():
        stats=[load(path) for path in (out/k).glob('*.stats')]
        row=dict(render=dict(frames=len(stats),wall_s=sum(s['wall'] for s in stats),
                 cpu_s=sum(s['cpu'] for s in stats),peak_mib=max([s['rss_mib'] for s in stats] or [0])))
        for part in ('train','held'):
            measures=[v for name,r in fit.items() if 'A' in r
                      for v in (r[k]['metrics'] if name in preset else r['A'])[part].values()]
            row[part]={'observations':len(measures)}
            if measures:
                for field in measures[0]:
                    data=[a[field] for a in measures if a[field] is not None]
                    row[part][field]=float(np.mean(data)) if data else None
        result[k]=row
    write(out/'QC.json',dict(validation=checks,metrics=result,fit=load(out/'fit.json'),
                            recommendation=final['recommendation'],artistic='PENDING'))


def visibility_gate(out,refs,cfg,m,fit,base):
    validation=load(out/'validation.json')
    eyes={a['view']:a['eye_pixels'] for a in base}
    for k in 'BCD':
        if 'fallback' in validation[k]:
            continue
        data=inspect(out,refs,cfg,m,fit,k)
        loss=max([eyes[a['view']]-a['eye_pixels'] for a in data] or [0])
        validation[k]['max_eye_pixel_loss']=loss
        if loss>0:
            validation[k]['fallback']='eye occlusion'
            shutil.copyfile(out/'A.blend',out/(k+'.blend'))
    write(out/'validation.json',validation)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('scene','references','output','config'):
        parser.add_argument('--'+name,type=Path,required=name!='config')
    parser.add_argument('--strength',type=float,default=1.)
    parser.add_argument('--bpy-python',default=sys.executable)
    a=parser.parse_args()
    if not 0<=a.strength<=1:
        parser.error('strength must be 0..1')
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    refs=a.references.resolve()
    def blender(mode,path,*args):
        subprocess.run([a.bpy_python,str(Path(__file__).with_name('scene04.py')),
                        mode,str(path.resolve()),str(out),*args],check=True)
    src=a.config or refs/'mapping.json'
    if a.config or src.is_file():
        cfg=load(src)
    else:
        images=sorted(p for p in refs.iterdir() if p.suffix.lower() in ('.png','.jpg','.jpeg'))
        if not images:
            parser.error('no references')
        h,w=cv2.imread(str(images[0]),0).shape
        write(out/'mapping.json',dict(image=images[0].name,size=[w,h]))
        blender('suggest',a.scene)
        cfg=load(out/'mapping.json')
    cv2.setNumThreads(1)
    for name,*_ in cfg['views_render']:
        if not name.isidentifier():
            raise ValueError('invalid shot name')
    write(out/'mapping.json',cfg)
    blender('extract',a.scene)
    m=dict(np.load(out/'mesh.npz'))
    fit=[]
    for view in cfg['views']:
        w,h=view['viewport']
        im=cv2.imread(str(refs/view['image']),0)
        if im is None:
            raise ValueError('missing reference '+view['image'])
        fit.append(align(m['x'],m['faces'],m['slots'],cfg,view,im[:h,:w]))
    write(out/'fit.json',fit)
    base=inspect(out,refs,cfg,m,fit)
    propose(out,cfg,m,fit,a.strength)
    blender('build',a.scene)
    visibility_gate(out,refs,cfg,m,fit,base)
    best=finalize(out,a.strength)
    seen={}
    for k in ['A']+([best] if best!='A' else [])+[j for j in 'BCD' if j!=best]:
        data=np.load(out/'positions.npz')
        digest=hashlib.sha256(data['A' if 'fallback' in load(out/'validation.json')[k] else k]).hexdigest()
        if digest in seen:
            shutil.copytree(out/seen[digest],out/k,ignore=shutil.ignore_patterns('*.stats'))
        else:
            seen[digest]=k
            blender('both' if k in ('A',best) and best!='A' else 'still',out/(k+'.blend'),k)
    summarize(out)
    from review04 import layout
    layout(out,refs,out)


if __name__=='__main__':
    main()
