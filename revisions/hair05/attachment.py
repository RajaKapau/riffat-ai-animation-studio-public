"""Independent audit on reloaded meshes. Contact is not a weld or a dynamics constraint."""
from pathlib import Path
import json
import sys
import numpy as np
from build import tree,load,build,world


def check(root,k):
    d=json.loads((root/'blueprint.json').read_text())
    cfg=json.loads((root/'mapping.json').read_text())
    base=np.load(root/(k+'-geom.npz'))
    x,f,s,l=[base[name] for name in ('x','f','s','l')]
    scene,obj=load(root/(k+'.blend'),cfg)
    objects=sorted([o for o in scene.objects if o.get('hair05')],key=lambda o:o.name)
    labels={len(cfg['groups'])+1+j:o['hair05'] for j,o in enumerate(objects)}
    labels.update({i:g['id'] for i,g in enumerate(cfg['groups'])})
    hair=np.isin(s,cfg['slots'])
    mesh=tree(x,f[hair])
    ids=l[hair]
    graph={name:set() for name in labels.values()}
    for i,j in mesh.overlap(mesh):
        if ids[i]!=ids[j]:
            graph[labels[ids[i]]].add(labels[ids[j]])
    parents={o['hair05']:o['parent_surface'] for o in objects}
    base_names={name for i,name in labels.items() if i<len(cfg['groups']) and i in ids}
    seen=base_names|({'cap'} if 'cap' in parents else set())
    while True:
        links=set().union(*(graph[i] for i in seen))-seen
        if not links:
            break
        seen.update(links)
    detached=sorted(set(parents)-seen)
    groups={}
    if k in 'CD':
        parts=build(d,'partial' if k=='C' else 'full')
        for name,p in parts.items():
            if p.layer<0:
                continue
            path=world(d,p.guide)
            v=np.diff(path,axis=0)
            length=np.linalg.norm(v,axis=1)
            axis=v/length[:,None]
            turn=np.arccos(np.clip(np.sum(axis[1:]*axis[:-1],axis=1),-1,1))
            grid=world(d,p.vertices).reshape(len(path),-1,3)
            widths=np.linalg.norm(grid-grid[:,0:1],axis=2).max(1)
            z=grid-path[:,None]
            area=np.linalg.norm(np.cross(z,np.roll(z,-1,axis=1)).sum(1),axis=1)*.5
            groups[name]=dict(root_m=path[0].tolist(),direction=axis[0].tolist(),
                length_m=float(length.sum()),turn_rad=float(turn.sum()),
                max_step_deg=float(np.degrees(turn.max())),width_m=widths[::5].tolist(),
                area_m2=area[::5].tolist(),swept_m3=float(((area[1:]+area[:-1])*.5*length).sum()),
                layer=p.layer,contacts=sorted(graph[name]),parent=parents[name])
    audit=dict(detached=detached,groups=groups)
    (root/(k+'-attachment.json')).write_text(json.dumps(audit,indent=2))
    print(k,detached,flush=True)


if __name__=='__main__':
    for arg in sys.argv[2:]:
        check(Path(sys.argv[1]),arg)
