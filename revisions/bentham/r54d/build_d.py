"""Build native Porcelain motion graphics from the C.2 recovery file. No drivers or media needed."""
from pathlib import Path
import sys,json,bpy as b,numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from motif import layout,model,ASPECT
s=b.context.scene
def curve(obj,key,j,v):
    act=obj.animation_data.action
    fc=act.fcurves.new(key,index=j)
    if np.ptp(v)<1e-9:v=v[:1]
    pts=fc.keyframe_points;pts.add(len(v))
    pts.foreach_set('co',np.c_[1+np.arange(len(v)),v].astype('f').ravel())
    for p in pts:p.interpolation='LINEAR'
    fc.update()
def create(cam,mode):
    assert s.camera.name=='C.1 • Portrait' and len(cam)==575
    assert s.objects['Bentham_mesh'].data.shape_keys.animation_data.action.name=='C.2 • Local clearance'
    paper=s.objects['C.1 • Portrait Cards']
    paper.hide_viewport=paper.hide_render=True
    collection=b.data.collections.new('R5.4D • Porcelain '+mode);s.collection.children.link(collection)
    colors=json.loads((here/'profiles/enamel.json').read_text())
    mats=[]
    for i,rgb in enumerate(colors):
        m=b.data.materials.new(f'Porcelain D • {i:02d}');m.use_nodes=True
        m.diffuse_color=(*rgb,1)
        t=m.node_tree;t.nodes.clear()
        e=t.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*rgb,1)
        o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs[0])
        if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
        mats.append(m)
    frames=[layout(i,mode)for i in range(1,576)]
    for group in zip(*frames,strict=True):
        name,shape,k,*_=group[0]
        assert all(a[:3]==(name,shape,k) for a in group)
        vertices=[];faces=[];labels=[]
        for mat,pts in model(shape,k):
            faces.append(tuple(range(len(vertices),len(vertices)+len(pts))))
            vertices.extend(pts);labels.append(mat)
        me=b.data.meshes.new('Enamel '+name);me.from_pydata(vertices,[],faces);me.update()
        unique=sorted(set(labels))
        for mat in unique:me.materials.append(mats[mat])
        for polygon,idx in zip(me.polygons,labels):polygon.material_index=unique.index(idx)
        obj=b.data.objects.new('D • '+name,me);collection.objects.link(obj)
        obj.parent=s.camera
        for prop in ['visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter']:setattr(obj,prop,False)
        obj.animation_data_create().action=b.data.actions.new(obj.name+' timing')
        depth,x,y,r,angle,spin=np.array([v[3:] for v in group]).T
        scale=depth/cam[:,12]
        for i,v in enumerate([(x+cam[:,13])*scale,(y+cam[:,14])*scale,-depth]):curve(obj,'location',i,v)
        for i in range(3):curve(obj,'scale',i,scale*(.21 if i==0 and shape=='sash' else r))
        curve(obj,'rotation_euler',2,angle)
        curve(obj,'rotation_euler',1,spin)
    s['R5.4D review']=mode+' | CU-B + corrected NC-C | Collision C.2 provisional'
    s['R5.4D accents']=[77,194,334,453]
    s.frame_set(1);b.context.view_layer.update()
    print('Artwork',len(collection.objects),flush=True)
if __name__=='__main__':
    seq,dest,mode=sys.argv[-3:]
    assert mode in ('B','C') and not Path(dest).exists()
    create(np.load(seq)['cams'],mode)
    b.ops.wm.save_as_mainfile(filepath=str(Path(dest).resolve()),relative_remap=False,compress=True)
