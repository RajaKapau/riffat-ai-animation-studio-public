"""Kirana stage adaptations from validation/phase08/previs.py and revisions/t02/sweep."""
import bpy
import numpy as np
from mathutils import Vector as V


def senja(s):
    cam=s.camera
    o=s.objects['Kirana.Skin']
    for name in ['Sun','Cylinder']:
        bpy.data.objects.remove(s.objects[name],do_unlink=True)
    def shader(m,t):
     m.use_nodes=True;n=m.node_tree.nodes;n.clear();a=n.new('ShaderNode'+t);m.node_tree.links.new(a.outputs[0],n.new('ShaderNodeOutputMaterial').inputs[0]);return a
    for m in o.data.materials:
     p=shader(m,'BsdfPrincipled');p.inputs[0].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.52;p.inputs['Specular IOR Level'].default_value=.22
     if m.name in ('mint','snow'):
      p.inputs['Emission Color'].default_value=m.diffuse_color;p.inputs['Emission Strength'].default_value=.12
    p=shader(s.objects['Mint'].data.materials[0],'BsdfDiffuse');p.inputs[0].default_value=(.058,.045,.13,1)
    m=s.objects['Blush'].data.materials[0];p=shader(m,'Emission');n=m.node_tree.nodes;l=m.node_tree.links.new
    z=n.new('ShaderNodeSeparateXYZ');l(n.new('ShaderNodeNewGeometry').outputs['Position'],z.inputs[0]);k=n.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=.47;l(z.outputs[2],k.inputs[0])
    g=n.new('ShaderNodeValToRGB');l(k.outputs[0],g.inputs[0]);l(g.outputs[0],p.inputs[0])
    g.color_ramp.elements[0].color=(.26,.105,.37,1);g.color_ramp.elements[1].color=(.009,.008,.055,1);g.color_ramp.elements.new(.54).color=(.054,.043,.245,1)
    s.world.color=(.035,.03,.08)
    def lamp(name,loc,color,power,size):
     bpy.ops.object.light_add(type='AREA',location=loc);a=bpy.context.object;a.name=name;a.data.color=color;a.data.energy=power;a.data.shape='DISK';a.data.size=size;a.rotation_euler=(V((0,0,1.1))-a.location).to_track_quat('-Z','Y').to_euler()
    lamp('Honey',(-1.9,-2.7,3.2),(1,.59,.32),245,1.8)
    lamp('Ice',(1.45,1.15,2.15),(.055,.8,1),330,1.1)
    lamp('Fill',(.75,-2,1.85),(.48,.55,1),62,2.4)
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    axis=V((-.24,-1,.09)).normalized()
    q=(-axis).to_track_quat('-Z','Y')
    cam.rotation_euler=q.to_euler()
    frames=range(1,121)
    def points():
        obj=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if len(obj.data.vertices)!=3500: raise ValueError("mesh")
        xyz=np.empty((len(obj.data.vertices),3),dtype=np.float32)
        obj.data.vertices.foreach_get('co',xyz.ravel())
        return np.column_stack((xyz,np.ones(len(xyz)))) @ np.array(obj.matrix_world).T

    bounds=[]
    for f in frames:
        s.frame_set(f)
        local=points()[:,:3] @ np.array(q.to_matrix())
        bounds.append([local.min(0),local.max(0)])
    lo=np.min(bounds,0)[0]
    hi=np.max(bounds,0)[1]
    scale=max((hi[0]-lo[0])*16/9,hi[1]-lo[1])/.87
    cam.data.ortho_scale=scale
    cam.location=q @ V((lo+hi)/2)+axis*10
    bpy.context.view_layer.update()


def apply(s, template):
    if template == 'T03':
        return
    # The original pulse overlays are parented to Portrait.
    for o in list(s.camera.children):
        if not o.name.startswith(('Pulse','Sweep')):
            raise ValueError('unexpected overlay')
        bpy.data.objects.remove(o,do_unlink=True)
    s.node_tree.nodes.clear()
    s.use_nodes=False
    s.render.use_compositing=False
    s.camera.data.animation_data_clear()
    s.camera.data.ortho_scale=2.2145588397979736
    if template=='T02':
        s.camera.animation_data_clear()
        senja(s)
    elif template!='T01':
        raise ValueError('template')
    s.frame_set(1)
