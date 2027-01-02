"""Single-factor, in-memory Cycles tests, all derived independently from A."""
from studio import prepare,frame,shoot,read,key_light,Path,sys


def probe(root):
    cfg=read(root/'head.json')
    for test in ('control','soft_sdf','no_self','no_cast','forward_normal','terminator','unlit','rotate'):
        path=root/'probes'/test
        if path.with_suffix('.json').exists():
            continue
        s,o=prepare(root,'A')
        frame(s,root,*cfg['probe'])
        m=o.material_slots[cfg['slots']['face']].material
        t=m.node_tree
        n=t.nodes
        if test=='soft_sdf':
            r=n['Map Range.001']
            r.inputs[1].default_value=-.35
            r.inputs[2].default_value=.35
        if test=='no_self':
            a=n.new('ShaderNodeMixShader')
            t.links.new(n.new('ShaderNodeLightPath').outputs['Is Shadow Ray'],a.inputs[0])
            t.links.new(n['Mix Shader.001'].outputs[0],a.inputs[1])
            t.links.new(n['Transparent BSDF'].outputs[0],a.inputs[2])
            t.links.new(a.outputs[0],n['Material Output'].inputs[0])
        if test=='no_cast':
            o.visible_shadow=False
        if test=='forward_normal':
            t.links.new(n['Attribute.001'].outputs['Vector'],n['Principled BSDF'].inputs['Normal'])
        if test=='terminator':
            o.cycles.shadow_terminator_offset=.45
        if test=='unlit':
            t.links.new(n['Image Texture'].outputs['Color'],n['Emission'].inputs[0])
            n['Mix Shader'].inputs[0].default_value=0
        if test=='rotate':
            key_light(s,o,cfg['shots']['front']['sun'])
        shoot(s,path)


if __name__=='__main__':
    probe(Path(sys.argv[1]))
