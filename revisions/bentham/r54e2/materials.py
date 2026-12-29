"""Non-destructive additions to the live SP Pearlescent shader branches."""
import sys,json
from pathlib import Path
import bpy,numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here if (here/'surface.py').exists() else here.parent/'r51c'))
from surface import Graph

class Refine(Graph):
    def __init__(self,material):
        self.tree=material.node_tree
        self.cache={n.label:n.outputs for n in self.tree.nodes if n.type=='TEX_IMAGE'}
    def mul(self,a,b):return self.math('MULTIPLY',a,b)
    def add(self,a,b):return self.math('ADD',a,b)
    def power(self,a,b):return self.math('POWER',self.math('MAXIMUM',0,a),b)
    def inv(self,a):return self.add(1,self.mul(-1,a))
    def ramp(self,a,start,end):
        return self.node('MapRange',a,start,end,0.,1.,interpolation_type='SMOOTHSTEP').outputs[0]
    def paint(self,inp,value):
        if inp.is_linked and not isinstance(value,bpy.types.NodeSocket):
            self.tree.links.remove(inp.links[0])
        self.assign(inp,value)

def src(socket):
    return socket.links[0].from_socket if socket.is_linked else socket.default_value

def layer(mat,role,p):
    g=Refine(mat)
    nodes=g.tree.nodes
    bs=next(n for n in nodes if n.label=='Surface • '+role)
    emit=next(n for n in nodes if n.type=='EMISSION')
    blend=next(n for n in nodes if n.type=='MIX_SHADER' and n.inputs[2].links[0].from_node==bs)
    geo=next(n for n in nodes if n.type=='NEW_GEOMETRY')
    col=src(emit.inputs[0])
    norm=src(bs.inputs['Normal'])
    nv=g.dot(norm,geo.outputs['Incoming'])
    rim=g.power(g.inv(g.math('MAXIMUM',nv,0,clip=True)),2.55)
    def setval(name,val):g.paint(bs.inputs[name],val)
    def normal(value):
        m=next((n for n in nodes if n.type=='NORMAL_MAP'),None)
        if m:m.inputs[0].default_value=value
    if role in ('face','skin'):
        a=p['skin'];face=role=='face'
        setval('Subsurface Weight',a['sss'] if face else a['sss']*.88)
        setval('Specular IOR Level',a['gloss'])
        mask=g.channel('spec',1) if face else g.inv(g.channel('mra',1))
        setval('Roughness',g.add(.655 if face else .61,g.mul(-.175,mask)))
        g.paint(blend.inputs[0],a['soft'] if face else a['soft']+.128)
        ao=next(n for n in nodes if n.type=='AMBIENT_OCCLUSION')
        ao.inputs['Distance'].default_value*=a['occlusion']
        if not face:normal(.23)
        # Broader warm terminator, bounded by existing dynamic AO.
        key=nodes['SP Direction'].outputs[0]
        shade=g.inv(g.ramp(g.dot(norm,key),-.23,.68))
        col=g.mix('MULTIPLY',g.mul(shade,a['warmth']),col,(1.25,.78,.83,1))
        col=g.mix('ADD',g.mul(rim,.024),col,(1.,.72,.68,1.))
    elif role in ('pupil','cornea'):
        a=p['eye']
        hue=next(n for n in nodes if n.type=='HUE_SAT')
        hue.inputs[1].default_value=a['chroma']
        uv=g.node('SeparateXYZ',next(n for n in nodes if n.type=='UVMAP').outputs[0]).outputs
        def sq(i):
            x=g.add(uv[i],-.5)
            return g.mul(x,x)
        r2=g.add(sq(0),sq(1))
        # Guard the existing two catchlights. Darken upper vault, pupil and limbus.
        dark=g.add(g.mul(a['dome'],g.ramp(uv[1],.31,.73)),g.mul(a['rim'],g.ramp(r2,.145,.23)))
        dark=g.add(dark,g.mul(.24,g.inv(g.ramp(r2,.004,.026))))
        bright=g.ramp(g.node('RGBToBW',col).outputs[0],.59,1.15)
        col=g.mix('MULTIPLY',g.mul(dark,g.inv(bright)),col,(.18,.09,.41,1))
        lower=g.mul(g.inv(g.ramp(uv[1],.25,.54)),g.ramp(r2,.018,.067))
        col=g.mix('ADD',g.mul(a['caustic'],g.mul(lower,g.inv(g.ramp(r2,.135,.201)))),col,(.78,.33,.96,1))
        setval('Roughness',.17 if role=='cornea' else .25)
        setval('Specular IOR Level',a['wet'])
    elif role=='hair':
        a=p['hair']
        setval('Roughness',a['rough']);setval('Anisotropic',a['anisotropy'])
        setval('Specular IOR Level',a['spec']);normal(a['normal'])
        strand=g.channel('aniso',1)
        root=g.mul(a['root'],g.inv(strand))
        col=g.mix('MULTIPLY',root,col,(.24,.16,.37,1))
        # Accent follows the authored tangent and the same SP key as the two original lobes.
        half=g.node('VectorMath',geo.outputs['Incoming'],nodes['SP Direction'].outputs[0],operation='ADD').outputs[0]
        half=g.node('VectorMath',half,operation='NORMALIZE').outputs[0]
        shift=g.add(g.dot(src(bs.inputs['Tangent']),half),.17)
        band=g.power(g.inv(g.mul(shift,shift)),52.)
        strength=g.mul(a['ribbon'],g.mul(band,g.channel('aniso',0)))
        col=g.mix('ADD',strength,col,(1.,.765,.585,1))
        col=g.mix('ADD',g.mul(a['edge'],rim),col,(.80,.71,1.,1))
    else:
        a=p['costume']
        metal=src(bs.inputs['Metallic'])
        satin=g.channel('aniso',1) if role=='fabric' else 0.
        scale=g.add(a['weave'],g.mul(satin,a['satin']-a['weave']))
        scale=g.add(g.mul(scale,g.inv(metal)),g.mul(metal,a['metal']))
        setval('Roughness',g.mul(src(bs.inputs['Roughness']),scale))
        normal(a['relief'] if role!='stocking' else .29)
        coat=g.add(g.mul(metal,.24),g.mul(g.inv(metal),g.mul(satin,a['glaze'])))
        setval('Coat Weight',coat);setval('Coat Roughness',.21)
        if role=='stocking':setval('Sheen Weight',.086)
        # Keep existing metal hue. Restrict champagne reflections to trim.
        col=g.mix('ADD',g.mul(g.mul(metal,rim),.38),col,(1.,.855,.64,1))
        depth=g.mul(g.inv(metal),a['cloth_depth'])
        col=g.mix('MULTIPLY',depth,col,(.42,.29,.71,1))
        col=g.mix('ADD',g.mul(rim,a['edge']),col,(.68,.61,1.,1))
        if role=='fabric':
            setval('Anisotropic',g.mul(.73,satin))
            col=g.mix('ADD',g.mul(satin,g.mul(a['glaze'],rim)),col,(.82,.46,1.,1))
    g.paint(emit.inputs[0],col)
    g.layout()

def environment(scene,p,folder):
    for name,factor in p['lighting'].items():
        scene.objects['Studio • '+name].data.energy*=factor
    world=scene.world.node_tree
    g=Refine(scene.world)
    path=next(n for n in world.nodes if n.type=='LIGHT_PATH')
    mix=next(n for n in world.nodes if n.type=='MIX_RGB' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node==path)
    sky=src(mix.inputs[1])
    a=p['environment']
    weight=g.add(a['bounce'],g.mul(a['reflect'],path.outputs['Is Glossy Ray']))
    colors=np.loadtxt(folder/'reflection.csv',delimiter=',').reshape(575,2,3)
    proxy=g.node('MixRGB',src(sky.node.inputs[0]),label='E2 • Porcelain MG-B')
    for i,frame in enumerate(colors,1):
        for k,c in enumerate(frame,1):
            proxy.inputs[k].default_value=(*(.54*c),1.)
            proxy.inputs[k].keyframe_insert('default_value',frame=i)
    reflect=g.mix('MIX',weight,sky,proxy.outputs[0])
    proxy.location=(-350,-530);reflect.node.location=(0,-320)
    g.paint(mix.inputs[1],reflect)

def style(tag,folder=here):
    scene=bpy.context.scene
    if 'E2' in scene or scene.get('D41')!='G30':raise ValueError('Use a fresh G30 scene')
    cfg=json.loads((here/'character.json').read_text())
    p=json.loads((here/'profiles.json').read_text())[tag]
    for mat in scene.objects[cfg['mesh']].data.materials:
        role=cfg['roles'][mat.name]
        if role!='keep':layer(mat,role,p)
    environment(scene,p,folder)
    scene['E2']=tag
    scene.frame_set(1)
