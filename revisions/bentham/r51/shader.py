"""Native Cycles look development. All material edits apply to an in-memory scene."""
import bpy
from mathutils import Vector

class Graph:
    def __init__(self,material,assets,uv):
        self.tree=material.node_tree
        self.tree.nodes.clear()
        self.assets=assets
        self.uv=uv
        self.cache={}

    def assign(self,dst,val):
        if isinstance(val,bpy.types.NodeSocket):
            self.tree.links.new(val,dst)
        else:
            dst.default_value=val

    def node(self,kind,*args,**props):
        node=self.tree.nodes.new('ShaderNode'+kind)
        for k,v in props.items():
            setattr(node,k,v)
        for dest,val in zip(node.inputs,args):
            self.assign(dest,val)
        return node

    def math(self,op,*args,clip=False):
        return self.node('Math',*args,operation=op,use_clamp=clip).outputs[0]

    def mix(self,mode,t,x,y):
        return self.node('MixRGB',t,x,y,blend_type=mode).outputs[0]

    def dot(self,a,b):
        return self.node('VectorMath',a,b,operation='DOT_PRODUCT').outputs['Value']

    def image(self,key):
        if key not in self.cache:
            self.cache[key]=self.node('TexImage',image=self.assets[key],label=key).outputs
        return self.cache[key]

    def channel(self,key,c):
        return self.node('SeparateColor',self.image(key)[0]).outputs[c]

    def layout(self):
        levels={}
        def visit(node,depth):
            if levels.get(node,-1)>=depth:return
            levels[node]=depth
            for inp in node.inputs:
                for link in inp.links:visit(link.from_node,depth+1)
        visit(self.tree.nodes.get('Material Output'),0)
        pos={}
        for n,d in levels.items():
            n.location=(-330*d,pos.get(d,0))
            pos[d]=n.location.y-(900 if n.type in ('BSDF_PRINCIPLED','GROUP') else 390 if n.type=='TEX_IMAGE' else 260)

def shade(material,role,assets,params,game,uv,templates):
    g=Graph(material,assets,uv)
    new=g.node
    ch=game['channels']
    val=params['Scalars']
    def mul(a,b):return g.math('MULTIPLY',a,b)
    def add(a,b):return g.math('ADD',a,b)
    def sat(a):return g.math('MAXIMUM',a,0,clip=True)
    def power(a,k):return g.math('POWER',sat(a),k)
    def scale(a,b):return g.mix('MULTIPLY',1,a,b)
    def plus(a,b,f):return g.mix('ADD',f,a,b)
    def tint(rgb):return (*rgb,1)
    def tex(k):return g.image(k)[0]
    base=tex('base')
    geo=new('NewGeometry').outputs
    n=geo['Normal']
    view=geo['Incoming']
    key=new('CombineXYZ',*Vector(game['shader_direction']).normalized(),name='SP Direction').outputs[0]
    if 'normal' in assets:
        rgb=tex('normal')
        if ch['normalY']==-1:
            rgb=plus(scale(rgb,(1,-1,1,1)),(0,1,0,1),1)
        strength={'hair':.32,'skin':.22,'stocking':.26}.get(role,.58)
        n=new('NormalMap',strength,rgb,uv_map=uv).outputs[0]
    facing=sat(g.dot(n,view))
    lit=sat(add(.38,mul(.68,g.dot(n,key))))
    half=new('VectorMath',new('VectorMath',view,key,operation='ADD').outputs[0],operation='NORMALIZE').outputs[0]
    nh=g.dot(n,half)
    rim=power(add(1,mul(-1,facing)),3)
    metal=0.
    rough=.56
    real=.30
    if role in ('pupil','cornea'):
        if role=='pupil':
            glint=g.channel('caustic',ch['caustic'])
            color=plus(scale(base,(1.14,1.,1.17,1)),(.94,.53,.85,1),mul(glint,.60*val['Caustic Add Value']))
        else:
            color=plus(base,(1.,.93,.88,1),mul(2.1,power(tex('glow'),2)))
        shader=new('Emission',color,1.21).outputs[0]
    else:
        if role=='face':
            # Signed UV-U key direction interpolates the two asymmetric fields.
            u=new('Tangent',direction_type='UV_MAP',uv_map=uv).outputs[0]
            side=sat(add(.5,mul(.65,g.dot(u,key))))
            r,j=[g.channel('sdf',c) for c in ch['sdf']]
            sdf=g.mix('MIX',side,r,j)
            width=max(.06,val['SDF Shadow Smooth Hard'])
            soft=sat(mul(add(sdf,-.40),1/width))
            tone=add(.83,add(mul(.22,lit),mul(.13,soft)))
            tone=mul(tone,add(1,mul(-.18,g.channel('ao',ch['faceAO']))))
            color=scale(scale(base,(1.07,1.,.995,1)),tone)
            color=plus(color,(1.,.70,.68,1),mul(.065,mul(g.channel('spec',ch['faceSpec']),power(nh,16))))
            real=.115
        elif role=='skin':
            color=scale(base,add(.62,mul(.34,lit)))
            color=scale(color,add(.83,mul(.17,g.channel('mra',ch['occlusion']))))
            rough=.61
            real=.165
        elif role=='hair':
            tangent=new('Tangent',direction_type='UV_MAP',uv_map=uv).outputs[0]
            strand=new('VectorMath',n,tangent,operation='CROSS_PRODUCT').outputs[0]
            th=g.dot(strand,half)
            mask=g.channel('aniso',ch['aniso'])
            color=scale(base,add(.255,mul(.49,power(lit,1.65))))
            for idx,gain in [(1,.61),(2,.18)]:
                shift=val[f'Kajiya{idx}_Specular Shift']
                d=add(th,mul(shift,nh))
                lobe=power(add(1,mul(-1,mul(d,d))),26/val[f'Kajiya{idx} Roughness'])
                color=plus(color,(1.,.91,.84,1),mul(gain,mul(lobe,mul(sat(nh),add(.18,mul(.82,mask))))))
            color=plus(color,(.9,.85,.92,1),mul(.16,rim))
            real=.19
            rough=.51
        else:
            m=g.channel('mra',ch['metal'])
            metal=power(m,1.65)
            rough=add(.31,mul(.51,g.channel('mra',ch['rough'])))
            ao=add(.38,mul(.62,g.channel('mra',ch['occlusion'])))
            color=scale(scale(base,ao),add(.34,mul(.66,lit)))
            if 'aniso' in assets:
                a=g.channel('aniso',ch['aniso'])
                rgb=params['Colors'].get('AnisotropyHighLight01 Color',dict(R=.85,G=.75,B=.83))
                hue=tint([rgb[k] for k in 'RGB'])
                gloss=power(nh,12/val.get('Aniso Roughness',.7))
                color=plus(color,hue,mul(.23,mul(a,gloss)))
            if role=='stocking':
                color=plus(scale(color,(.57,.54,.58,1)),(.38,.30,.35,1),mul(.115,rim))
                rough=.48
            color=plus(color,(.97,.96,1.,1),mul(metal,add(mul(.75,rim),mul(1.55,power(nh,40)))))
            real=add(.26,mul(-.105,metal))
            if role=='fabric':
                satin=g.channel('aniso',1)
                edge=sat(add(.46,mul(.84,g.dot(n,(0.,0.,1.)))))
                color=scale(color,g.mix('MIX',satin,(1.,1.,1.,1),add(.54,mul(.60,edge))))
                sheen=mul(satin,mul(power(facing,2),power(nh,4)))
                color=plus(color,(.66,.28,.51,1),mul(.34,sheen))
            if role=='cloth':
                color=scale(color,(.78,.77,.79,1))
            color=scale(color,add(1,mul(-.54,metal)))
        bs=new('BsdfPrincipled')
        for sock,x in [('Base Color',scale(base,(.64,.64,.64,1) if role in ('cloth','stocking') else (.81,.81,.81,1))),('Normal',n),('Roughness',rough),('Metallic',metal),('Specular IOR Level',.28)]:
            g.assign(bs.inputs[sock],x)
        shader=new('MixShader',real,new('Emission',color,1.).outputs[0],bs.outputs[0]).outputs[0]
        if templates and role in ('hair','fabric','cloth'):
            name='Hair' if role=='hair' else 'Body'
            source=templates[name]
            foreign=new('Group',node_tree=source.node_tree)
            for inp in source.inputs:
                if inp.is_linked and inp.links[0].from_node.name=='Global Material Properties':
                    g.assign(foreign.inputs[inp.name],inp.links[0].from_socket.default_value)
            for sock,x in [('Base Color',base),('Light Direction',key),('Alpha',1.),('Normal Map',tex('normal')),('Aniso Mask',tex('aniso')),('Prom Mask' if name=='Hair' else 'MRA Map',tex('prom' if name=='Hair' else 'mra'))]:
                g.assign(foreign.inputs[sock],x)
            shader=new('MixShader',.58,shader,foreign.outputs[0]).outputs[0]
    return g,shader
