"""One-at-a-time static probes in memory, never written back to the scene."""
from pathlib import Path
import sys
import bpy
from plates import prepare,frame,shoot
from recover import read,write


def run(root):
    out=root/'probe'
    out.mkdir(exist_ok=True)
    scene,obj=prepare(root,'A')
    shot=read(root/'shots.json')['front'][:2]+[288,252,4]
    write(out/'shot.json',shot)
    frame(scene,root,*shot)
    sun=next(o.data for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    vs=scene.view_settings
    shoot(scene,out/'standard')
    result=bpy.data.images['Render Result']
    def save(name):
        result.save_render(str(out/(name+'.png')),scene=scene)
    vs.exposure=.5
    save('exposure_plus_half')
    vs.exposure=0
    vs.view_transform='AgX'
    save('agx')
    vs.view_transform='Standard'
    vs.use_white_balance=True
    vs.white_balance_temperature=5000
    save('wb5000')
    vs.use_white_balance=False
    sun.color=(1,.83,.66)
    shoot(scene,out/'warm_light')
    sun.color=(1,1,1)
    # Each probe varies one family on the SP adapter. Hair subgroups remain untouched.
    for mode in ['tint_off','shadow_neutral','normal_flat','roughness_half','specular_off','ao_off','albedo']:
        restore=[]
        def set_value(socket,value):
            original=socket.links[0].from_socket if socket.is_linked else None
            t=socket.id_data
            if original:
                t.links.remove(socket.links[0])
            old=socket.default_value
            restore.append((socket,tuple(old) if hasattr(old,'__len__') else old,original))
            socket.default_value=value
        for i,slot in enumerate(obj.material_slots):
            t=slot.material.node_tree
            if i in (15,18,19):
                continue
            for n in list(t.nodes):
                if mode in ('tint_off','shadow_neutral') and i in (0,6) and n.type=='MIX_RGB' and n.blend_type=='MIX':
                    if mode=='tint_off':
                        set_value(n.inputs[1],(1,1,1,1))
                        set_value(n.inputs[2],(1,1,1,1))
                    else:
                        set_value(n.inputs[1],(.70,.70,.70,1))
                if mode=='normal_flat' and n.type=='NORMAL_MAP':
                    set_value(n.inputs['Strength'],0)
                if mode=='roughness_half' and n.type=='BSDF_PRINCIPLED':
                    set_value(n.inputs['Roughness'],.5)
                if mode=='specular_off' and n.type=='BSDF_PRINCIPLED':
                    set_value(n.inputs['Specular IOR Level'],0)
                if mode=='ao_off' and n.type=='TEX_IMAGE' and n.label in ('Skin Mask','MRA Map'):
                    for edge in list(n.outputs[0].links):
                        for link in list(edge.to_node.outputs['Blue'].links):
                            set_value(link.to_socket,1)
        if mode=='albedo':
            for i,slot in enumerate(obj.material_slots):
                if i==15:
                    continue
                t=slot.material.node_tree
                if i>=18:
                    t=next(n.node_tree for n in t.nodes if n.type=='GROUP')
                base=next(n for n in t.nodes if n.label=='BaseMap')
                target=next(n for n in t.nodes if n.type in ('OUTPUT_MATERIAL','GROUP_OUTPUT'))
                e=t.nodes.new('ShaderNodeEmission')
                t.links.new(base.outputs[0],e.inputs[0])
                t.links.new(e.outputs[0],target.inputs[0])
        shoot(scene,out/mode)
        for socket,old,src in restore:
            socket.default_value=old
            if src:
                socket.id_data.links.new(src,socket)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
