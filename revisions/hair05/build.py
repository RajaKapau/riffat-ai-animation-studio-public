"""Build a reversible composition over an immutable HAIR-04 scene."""
import sys
import json
from pathlib import Path
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from engine import build, world, filaments, silk, fingerprint

sys.path.append(str(Path(__file__).resolve().parents[1]/'hair04'))
from scene04 import load, field


def attributes(me,x,doc,t,flow,region,layer):
    bounds=doc['brow_box']
    brow=np.all((x>=bounds[0])&(x<=bounds[1]),axis=1)&(region>=0)
    for name,typ,value in [('root_tip','FLOAT',t),('strand_direction','FLOAT_VECTOR',flow),
                           ('region','INT',region),('layer','INT',layer),
                           ('brow_overlap','FLOAT',brow),('transparency_mask','FLOAT',brow*t)]:
        a=me.attributes.new('H05_'+name,typ,'POINT')
        a.data.foreach_set('vector' if typ=='FLOAT_VECTOR' else 'value',
                           np.ascontiguousarray(value,'i' if typ=='INT' else 'f').ravel())


def make(root,k):
    cfg=json.loads((root/'mapping.json').read_text())
    d=json.loads((root/'blueprint.json').read_text())
    s,obj=load(root/'A.blend',cfg)
    m=np.load(root/'mesh.npz')
    src=np.load(root/'positions.npz')
    extra=np.load(root/'enhanced.npz')
    label=src['labels']
    mode={'B':'enhancement','C':'partial','D':'full'}[k]
    if not np.array_equal(m['x'],field(obj.data.vertices,'co',3)):
        raise ValueError('source mesh mismatch')
    if k!='D':
        key=obj.shape_key_add(name='HAIR05.Enhance',from_mix=False)
        delta=extra['x']-src['B']
        key.data.foreach_set('co',np.asarray(m['x']+delta,'f').ravel())
        key.value=1
    attributes(obj.data,extra['x'],d,extra['t'],extra['flow'],label,label)
    if k!='B':
        keep=~np.isin(label,d['remove']) if k=='C' else label<0
        if np.any(np.ptp(keep[m['faces']].astype(int),axis=1)):
            raise ValueError('partial mask splits a face')
        group=obj.vertex_groups.new(name='H05.Source')
        group.add(np.flatnonzero(keep).tolist(),1.,'REPLACE')
        mask=obj.modifiers.new('H05.Source','MASK')
        mask.vertex_group=group.name
        add(s,obj,d,root,mode,cfg,m,extra,keep)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(k+'.blend')),compress=True)


def tree(x,f):
    return BVHTree.FromPolygons(x.tolist(),f.tolist(),all_triangles=True)


def add(s,obj,d,root,mode,cfg,m,extra,keep):
    parts=build(d,mode)
    s['H05_parts']=fingerprint(parts)
    guides=bpy.data.collections.new('H05 • editable centerlines')
    s.collection.children.link(guides)
    guides.hide_render=True
    guides.hide_viewport=True
    rig=obj.find_armature()
    head=cfg['head']
    if not rig or head not in rig.pose.bones:
        raise ValueError('missing head binding')

    def surface(name,group,v,f,uv,guide,layer,parent,kind,idx,closed=False):
        xyz=world(d,v)
        line=world(d,guide)
        ob=bpy.data.objects.new(name,bpy.data.meshes.new(name))
        s.collection.objects.link(ob)
        ob['hair05']=name
        ob['parent_surface']=parent
        ob['kind']=kind
        ob['region']=group
        ob['root']=list(map(float,line[0]))
        me=ob.data
        me.from_pydata(xyz.tolist(),[],f.tolist(),shade_flat=False)
        me.update()
        slot=d['slots'][group]
        ob['slot']=slot
        me.materials.append(obj.material_slots[slot].material)
        atlas=d['atlas'][str(slot)]
        u,v0,du,dv=atlas[idx%len(atlas)]
        mapped=uv.copy()
        if layer<0:
            mapped[:,:,0]*=12
            mapped[:,:,0]-=np.floor(mapped[:,:,0].mean(1))[:,None]
        mapped=mapped*[du,-dv]+[u,v0+dv]
        me.uv_layers.new(name='UV0').data.foreach_set('uv',mapped.astype('f').ravel())
        if layer<0:
            # Polar rings share a pole. Use their own azimuth, not the cap seam.
            rings=xyz[1:].reshape(len(line),-1,3)
            flow=np.vstack(([0.,-1.,0.],np.gradient(rings,axis=0).reshape(-1,3)))
            t=np.r_[0,np.repeat(np.linspace(0,1,len(line)),rings.shape[1])]
        else:
            n=len(xyz)//len(line)
            t=np.repeat(np.linspace(0,1,len(line)),n)
            flow=np.repeat(np.gradient(line,axis=0),n,axis=0)
        flow/=np.maximum(np.linalg.norm(flow,axis=1)[:,None],1.e-12)
        attributes(me,xyz,d,t,flow,np.full(len(t),len(cfg['groups'])+idx),np.full(len(t),layer))
        ob.vertex_groups.new(name=head).add(list(range(len(t))),1,'REPLACE')
        ob.modifiers.new('Head binding','ARMATURE').object=rig
        if layer>=0:
            cr=bpy.data.curves.new(name,'CURVE')
            cr.dimensions='3D'
            sp=cr.splines.new('POLY')
            sp.points.add(len(line)-1)
            sp.points.foreach_set('co',np.c_[line,np.ones(len(line))].astype('f').ravel())
            sp.use_cyclic_u=closed
            guides.objects.link(bpy.data.objects.new(name+' guide',cr))

    points=[extra['x']]
    faces=[m['faces'][np.isin(m['slots'],cfg['slots'])&keep[m['faces'][:,0]]]]
    for i,(name,p) in enumerate(parts.items()):
        parent=p.anchor['parent']
        if mode=='partial' and parent not in parts:
            parent=d['partial_parent_alias'].get(parent,parent)
        surface(name,p.anchor['group'],p.vertices,p.triangles,p.uv,p.guide,
                p.layer,parent,'lock',i,p.anchor.get('closed',False))
        faces.append(p.triangles+sum(map(len,points)))
        points.append(world(d,p.vertices))
    shell=tree(np.vstack(points),np.vstack(faces))
    protected=tree(m['x'],m['faces'][~np.isin(m['slots'],cfg['slots']+cfg['exclude'])])
    path=root/'solver/groom.npz'
    groom=np.load(path,allow_pickle=False) if path.is_file() else None
    quota={'guide':20,'follower':55,'native':100}
    for j,(parent,local,kind) in enumerate(filaments(d,parts,groom)):
        if not quota[kind]:
            continue
        line=world(d,local)
        if shell.find_nearest(line[0])[3]>.003:
            continue
        if any(protected.find_nearest(pt)[3]<.00065 for pt in line):
            continue
        region=parts[parent].anchor['group'] if parent in parts else 'bangs'
        v,f,uv=silk(local,.00022,d['blueprint']['head']['unit_m'])
        surface(f'{kind}.{j}',region,v,f,uv,local,3,parent,kind,len(parts)+j)
        quota[kind]-=1


if __name__=='__main__':
    make(Path(sys.argv[1]).resolve(),sys.argv[2])
