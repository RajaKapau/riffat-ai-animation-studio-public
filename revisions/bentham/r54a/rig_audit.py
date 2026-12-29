"""Read-only audit of baked R5.3D controls and material-assigned surfaces.
blender -b --factory-startup --disable-autoexec /private/Scene.blend -t 2 --python-exit-code 1 -P rig_audit.py -- /private/capture.npz
python3 rig_audit.py /private/capture.npz /private/R53 /private/R54/tracks.npz /private/report.json
"""
from pathlib import Path
import sys, hashlib, json, re
import numpy as np

def capture(path):
    import bpy
    scene=bpy.context.scene
    a=scene.objects['Bentham_arm']
    obj=scene.objects['Bentham_mesh']
    assert a.animation_data.action.name=='R5.3 • D'
    assert scene['bust_size']==7 and scene['bust_shape']==1 and scene['Bounce']==4
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='d778716bdb682dc542a0338ae8c1047c13b802eee67cc88e218c6133c101f17e'
    bones=a.pose.bones
    names=[p.name for p in bones]
    gids=[bones.find(v.name) for v in obj.vertex_groups]
    weights=[(i,gids[g.group],g.weight) for i,v in enumerate(obj.data.vertices) for g in v.groups if gids[g.group]>=0 and g.weight>0]
    curves={fc.data_path for fc in a.animation_data.action.fcurves}
    keyed=[p.path_from_id('rotation_quaternion') in curves for p in bones]
    constrained=[sum(not c.mute and c.influence>0 for c in p.constraints) for p in bones]
    mats=[]; root=[]
    for f in range(1,576):
        scene.frame_set(f)
        m=np.empty((len(names),16),'f')
        bones.foreach_get('matrix',m.ravel())
        mats.append(m.reshape(-1,4,4).transpose(0,2,1))
        root.append(np.array(a.matrix_world))
    np.savez(path,mats=mats,root=root,names=names,keyed=keyed,constrained=constrained,weights=weights,
             rigid=sum(o.rigid_body is not None for o in scene.objects),colliders=sum(m.type=='COLLISION' for o in scene.objects for m in o.modifiers),
             modifiers=[m.type for m in obj.modifiers],materials=[m.name for m in obj.data.materials])
    print('Audit snapshot',path,flush=True)

if '--' in sys.argv:
    capture(Path(sys.argv[sys.argv.index('--')+1]).resolve())

def analyse(snapshot,work,tracks,output):
    rig=dict(np.load(snapshot))
    data=dict(np.load(work/'raw/data.npz'))
    names=rig['names'].tolist()
    assert np.array_equal(data['names'],rig['names']) and np.array_equal(data['weights'],rig['weights'])
    weights=rig['weights']
    v,b,w=weights[:,0].astype(int),weights[:,1].astype(int),weights[:,2]
    parent=data['parent']
    X=np.load(work/'D/mesh.npy',mmap_mode='r')
    A=np.load(work/'A/mesh.npy',mmap_mode='r')
    t=np.load(tracks)
    M=t['A_P']
    assert np.allclose(M,np.load(work/'D/rig.npz')['cam'])
    assert np.allclose(M,np.load(work/'A/rig.npz')['cam'])
    count=np.bincount(b,minlength=len(names))
    R=rig['mats'][:,:,:3,:3].astype('d')
    # Root has no logical parent. Remove any numerical scale before measuring angular change.
    relative=np.linalg.inv(R[:,np.maximum(parent,0)])@R
    u,_,vh=np.linalg.svd(relative)
    relative=u@vh
    delta=np.linalg.norm(relative-relative[:1],axis=(2,3)).max(0)
    excursion=np.rad2deg(2*np.arcsin(np.clip(delta/np.sqrt(8),0,1)))
    movers=excursion>.01
    def indices(pat):return np.array([i for i,name in enumerate(names) if re.match(pat,name)],int)
    def group(ids):
        hits=np.isin(b,ids)
        mass=np.bincount(v[hits],weights=w[hits],minlength=X.shape[1])
        dyn=ids[count[ids]>0]
        return dict(bones=len(ids),weighted=len(dyn),active=int(movers[dyn].sum()),
                    keyed=int(rig['keyed'][dyn].sum()),constraints=int(rig['constrained'][dyn].sum()),
                    affected=int((mass>0).sum()),majority=int((mass>.5).sum()),
                    max_degrees=round(float(excursion[dyn].max(initial=0)),4))
    def slot(z):return np.unique(data['tri'][np.isin(data['slots'],z)])
    hair=slot([11,12])
    headweight=np.bincount(v[b==names.index('頭')],weights=w[b==names.index('頭')],minlength=X.shape[1])
    out=dict(frames=len(X),bones=len(names),weights=len(w),rigid=int(rig['rigid']),colliders=int(rig['colliders']),
             modifiers=rig['modifiers'].tolist(),hair_vertices=len(hair),hair_head_only=int((headweight[hair]>.99999).sum()),
             hat_vertices=len(slot(10)),hat_head_only=int((headweight[slot(10)]>.99999).sum()))
    pats={'hair':'dyn_.*hair','fringe':'dyn_fronthair','front_low':'dyn_frontlowhair','front_side':'dyn_frontsidehair',
        'lateral':'dyn_sidehair','crown':'dyn_(?:side|back|leftback)tophair','back':'dyn_back(?:side|low)?hair',
        'belt_a':'dyn_belt_a','belt_b':'dyn_belt_b','cuff':'cuff','leg_blade':'legblade',
        'pleats':'dyn_.*kilt','skirt':'スカート','unused_skirt':'dyn_.*skirt','thigh':'dyn_body_thigh'}
    out['groups']={k:group(indices(pat)) for k,pat in pats.items()}
    roots=np.where(parent==names.index('dyn_hair_main'))[0]
    branches={}
    def chains(start,path=()):
        assert start not in path
        children=np.flatnonzero(parent==start)
        if not children.size:
            yield (*path,start)
        for child in children:
            yield from chains(child,(*path,start))
    for start in roots:
        for chain in chains(start):
            a=[i for i in chain if count[i]>0]
            if not a:continue
            last=a[-1]
            mask=b==last
            branches[names[chain[-1]]]=dict(root=names[start],segments=len(a),rotating=[names[i] for i in a if movers[i]],
                distal=names[last],distal_rotates=bool(movers[last]),influenced=int(mask.sum()),majority=int((w[mask]>.5).sum()))
    out['roots']=len(roots)
    out['branches']=branches
    # Mixed weights matter for the short tabs, which are bound both to shoulder and arm.
    for key,pat in [('belt_a','dyn_belt_a'),('belt_b','dyn_belt_b'),('pleats','dyn_.*kilt'),('skirt','スカート')]:
        f=np.isin(b,indices(pat))
        ids=np.unique(v[f])
        ww=np.bincount(b[np.isin(v,ids)],weights=w[np.isin(v,ids)],minlength=len(names))/len(ids)
        out['groups'][key]['family_weight']=round(float(ww[indices(pat)].sum()),4)
        out['groups'][key]['shoulders_weight']=round(float(ww[indices('左肩$|右肩$')].sum()),4)
    def project(x):
        c=x@M[:,:3,:3].transpose(0,2,1)+M[:,None,:3,3]
        z=x@M[:,3:,:3].transpose(0,2,1)+M[:,None,3:,3]
        return c[:,:,:2]/z*np.array([180,320])
    def p95(v):return round(float(np.percentile(v,95)),4)
    def norm(v):return np.linalg.norm(v,axis=2)
    # Non-pivot stretches independent of future edit decisions.
    steady=np.zeros(len(X),bool)
    for i,j in [(1,53),(87,185),(211,311),(344,438),(470,575)]:steady[i-1:j]=True
    out['residual']={}
    sets={'fringe_centre':('dyn_fronthair_._0[34]_m$',8),'fringe_outer':('dyn_fronthair_._0[234]_[lr]$',8),
          'lateral':('dyn_sidehair_._0[23]_',8),'low_front':('dyn_frontlowhair_03_',8),
          'rear':('dyn_back(?:side|low)?hair.*_0[23]_',8),'crown':('dyn_.*tophair_0[234]_',8),
          'ribbon':('dyn_belt_b_0[56]_',6),'tab_l':('dyn_belt_a_02_l',162),'tab_r':('dyn_belt_a_02_r',225),
          'pleats':('dyn_.*kilt_03_',298),'skirt':('スカート_[789]_',298)}
    for key,(pat,mount) in sets.items():
        f=np.isin(b,indices(pat))
        idx=np.flatnonzero(np.bincount(v[f],weights=w[f],minlength=X.shape[1])>.5)
        if not len(idx):continue
        P=(rig['root']@rig['mats'][:,mount])
        B=P[:,:3,:3]
        T=P[:,None,:3,3]
        x=X[:,idx].astype('d')
        local=(x-T)@np.linalg.inv(B).transpose(0,2,1)
        fixed=np.median(local,axis=0)@B.transpose(0,2,1)+T
        uv=project(x)
        mm=norm(x-fixed)*1000
        px=norm(uv-project(fixed))
        bounded=(np.abs(uv)<np.array([180,320])).all(2)
        stable=bounded & steady[:,None]
        add=norm(uv-project(A[:,idx]))
        out['residual'][key]=dict(n=len(idx),mount=names[mount],fraction_in_frame=round(float(bounded.mean()),3),
                    p95_mm=p95(mm),peak_mm=round(float(mm.max()),3),peak_frame=int(np.argmax(mm.max(1)))+1,
                    calm_p95_mm=p95(mm[steady]),p95_px=p95(px[bounded]) if bounded.any() else None,
                    calm_p95_px=p95(px[stable]) if stable.any() else None,calm_R53_vs_R52_px=p95(add[stable]) if stable.any() else None)
    output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k!='branches'},ensure_ascii=False))

if __name__=='__main__' and '--' not in sys.argv:
    analyse(*map(Path,sys.argv[1:]))
