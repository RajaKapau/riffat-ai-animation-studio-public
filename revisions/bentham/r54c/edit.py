"""Bake reversible retimed copies and camera-ray-only animated vector cards in Blender."""
from pathlib import Path
import sys,os
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from layers import *
from design import configuration,frame
def action(name,kind):
    act=b.data.actions.new(name)
    act.id_root=kind;act.use_fake_user=True
    return act
def retime(src,name,times):
    dst=action(name,src.id_root)
    for fc in src.fcurves:
        if fc.mute:continue
        values=[fc.evaluate(v) for v in times]
        curve(dst,fc.data_path,fc.array_index,values if min(values)!=max(values) else values[:1])
    return dst
def light(col,i):
    mat=b.data.materials.new('Porcelain %02d'%i)
    mat.use_nodes=True;tree=mat.node_tree
    tree.nodes.clear()
    em=tree.nodes.new('ShaderNodeEmission')
    rgb=np.array([int(col[j:j+2],16) for j in (1,3,5)])/255
    linear=(rgb**2.5)*(.65+2.2*rgb**6)
    em.inputs[0].default_value=(*linear,1)
    out=tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(em.outputs[0],out.inputs[0])
    mat.diffuse_color=(*rgb,1)
    return mat
def cinema(c,t,tag,mats):
    name='C3 • '+tag
    camera=b.data.cameras.new(name)
    ob=b.data.objects.new(name,camera);s.collection.objects.link(ob)
    ob.location=(.11,2.78,1.24);ob.rotation_euler=(np.pi/2,0,np.pi)
    camera.sensor_fit='VERTICAL';camera.sensor_height=36;camera.clip_start=.02
    camera.animation_data_create()
    a=camera.animation_data.action=action(name+' Lens','CAMERA')
    cx,cy,span=np.array(t['camera'][tag]).T
    for key,values in [('lens',36*2.6/span),('shift_x',cx/span),('shift_y',cy/span)]:curve(a,key,0,values)
    layers={}
    n=len(span)
    for i in range(n):
        for plane,shapes in enumerate(frame(c,t,tag,i+1)):
            for order,(key,color,poly) in enumerate(shapes):
                track=layers.setdefault((key,color),np.zeros((n,4,3),'f'))
                z=(.88 if plane else 4.1)-.012*order
                u,v=np.asarray(poly).T
                track[i,:,0]=.11-(cx[i]+(u-.5)*span[i]*c['aspect'])*z/2.6
                track[i,:,1]=2.78-z
                track[i,:,2]=1.24+(cy[i]+(.5-v)*span[i])*z/2.6
    data=b.data.meshes.new(name+' Cards')
    coords=np.concatenate(list(layers.values()),axis=1)
    coords[coords[:,:,1]==0]=[0,10,0]
    data.from_pydata(coords[0].tolist(),[],np.arange(coords.shape[1]).reshape(-1,4).tolist())
    for mat in mats:data.materials.append(mat)
    for poly,(_,index) in zip(data.polygons,layers):poly.material_index=index
    data.update()
    obj=b.data.objects.new(name+' Cards',data);s.collection.objects.link(obj)
    for prop in ['visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter']:
        setattr(obj,prop,False)
    data.animation_data_create()
    anim=data.animation_data.action=action(name+' Shapes','MESH')
    for k in range(coords.shape[1]):
        for axis in range(3):
            val=coords[:,k,axis]
            if np.ptp(val)>0:curve(anim,f'vertices[{k}].co',axis,val)
    return ob
def select(mode):
    is_edit=mode.startswith('edit')
    tag=mode[-1]
    if tag not in 'ABCD' or mode not in ('edit'+tag,'source'+tag):raise ValueError(mode)
    for v in 'ABCD':
        obj=b.data.objects['C3 • '+v+' Cards']
        obj.hide_viewport=obj.hide_render=not(is_edit and tag==v)
    for name in json.loads(s['C3 original decor']):
        obj=b.data.objects[name]
        obj.hide_render=is_edit
        obj.hide_viewport=is_edit
    if is_edit:
        arm.parent.animation_data.action=b.data.actions["C2 • Root"]
        arm.animation_data.action=b.data.actions['C2 • Motion']
        keys.animation_data.action=b.data.actions['C2 • Layers']
        s.camera=b.data.objects['C3 • '+tag]
    else:
        choose(tag)
        arm.parent.animation_data.action=b.data.actions[s["C2 root"]]
        s.camera=b.data.objects[s['C3 original camera']]
    s['C3 view']=mode
    s.frame_set(s.frame_current)
    b.context.view_layer.update()
def integrate(w):
    c=configuration();t=json.loads((w/'timeline.json').read_text())
    assert len(t['mapping'])==575 and s.render.fps==30
    choose('D')
    s['C3 original camera']=s.camera.name
    s['C3 original decor']=json.dumps([o.name for o in s.objects if o.type=='MESH' and o!=mesh and not o.hide_render])
    mats=[light(color,i)for i,color in enumerate(c['palette'])]
    s["C2 root"]=arm.parent.animation_data.action.name
    for ob,key in [(arm.parent,'C2 • Root'),(arm,'C2 • Motion'),(keys,'C2 • Layers')]:
        original=ob.animation_data.action
        original.use_fake_user=True
        retime(original,key,t['mapping'])
        print('Mapped',key,flush=True)
    for tag in c['edits']:
        cinema(c,t,tag,mats)
    b.data.texts.new('C3 timeline.json').write(json.dumps(t))
    b.data.texts.new('C3 design.json').write(json.dumps(c,indent=2))
    s['C3 approval']='Pending'
    select('editD')
    s.frame_set(1)
    print('Integrated',s.camera.name,len(keys.key_blocks),flush=True)
if __name__=='__main__':
    w=Path(sys.argv[-1]);build(w)
    integrate(w)
    target=w/'Scene.blend'
    assert not target.exists()
    b.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)
