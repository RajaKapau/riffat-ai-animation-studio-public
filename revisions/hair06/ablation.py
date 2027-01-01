"""One matched crop per switch. Never save the ablations as candidate scenes."""
import json
import sys
from pathlib import Path
from render06 import load,render
from builder import SOURCE


def color_only(obj,profile):
    for idx in profile['slots']:
        slot=obj.material_slots[int(idx)]
        mat=slot.material[SOURCE].copy()
        tree=mat.node_tree
        group=next(n.node_tree for n in slot.material.node_tree.nodes if n.type=='GROUP')
        group.interface.new_socket(name='Dye output',in_out='OUTPUT',socket_type='NodeSocketColor')
        principled=next(n for n in group.nodes if n.type=='BSDF_PRINCIPLED')
        dst=next(n for n in group.nodes if n.type=='GROUP_OUTPUT')
        group.links.new(principled.inputs['Base Color'].links[0].from_socket,dst.inputs['Dye output'])
        node=tree.nodes.new('ShaderNodeGroup')
        node.node_tree=group
        original=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        for key in ('Base Color','Emission Color'):
            tree.links.new(node.outputs['Dye output'],original.inputs[key])
        slot.material=mat


def probes(root):
    cfg=json.loads((root/'mapping.json').read_text())
    profile=json.loads((root/'profile.json').read_text())
    cfg.update(views_render=json.loads((root/'plan.json').read_text())['probe'],spp=8)
    for tag,values in [('color',None),('window',(.9,0,0)),('layer',(0,.75,0)),('fiber',(0,0,1))]:
        s,obj=load(root/('C.blend' if values else 'B.blend'),cfg)
        if values:
            for i in profile['slots']:
                mat=obj.material_slots[int(i)].material
                node=next(n for n in mat.node_tree.nodes if n.type=='GROUP')
                for k,v in zip(('Window','Ink','Fiber'),values):
                    node.inputs[k].default_value=v
        else:
            color_only(obj,profile)
        render(s,cfg,root,tag,'still')


if __name__=='__main__':
    probes(Path(sys.argv[1]).resolve())
