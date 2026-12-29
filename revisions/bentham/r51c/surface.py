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
            dst.default_value=(val,val,val,1) if dst.type=='RGBA' and isinstance(val,(float,int)) else val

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

def rebuild(obj,config,game,preset,direction):
    """Use existing named texture sockets. Stable atlas masks follow rig deformation."""
    for mat in obj.data.materials:
        role=config['roles'][mat.name]
        if role=='keep':continue
        nodes=mat.node_tree.nodes
        clip=any(n.type=='BSDF_TRANSPARENT' for n in nodes)
        assets={n.label:n.image for n in nodes if n.type=='TEX_IMAGE'}
        g=Graph(mat,assets,config['uv'])
        surface=shade(g,role,game['presets'][preset],game['channels'],direction,config)
        if clip:
            cut=g.math('GREATER_THAN',g.image('base')[1],.38)
            surface=g.node('MixShader',cut,g.node('BsdfTransparent').outputs[0],surface).outputs[0]
        g.node('OutputMaterial',surface,name='Material Output')
        g.layout()
        for n in list(g.tree.nodes):
            if n.type!='OUTPUT_MATERIAL' and not any(o.is_linked for o in n.outputs):
                g.tree.nodes.remove(n)

def shade(g,role,p,ch,direction,config):
    new=g.node
    def mul(a,b):return g.math('MULTIPLY',a,b)
    def add(a,b):return g.math('ADD',a,b)
    def sat(a):return g.math('MAXIMUM',a,0,clip=True)
    def power(a,k):return g.math('POWER',sat(a),k)
    def scale(a,b):return g.mix('MULTIPLY',1,a,b)
    def plus(a,b,f):return g.mix('ADD',f,a,b)
    def blend(a,b,t):return g.mix('MIX',t,a,b)
    def fit(a,lo,hi):
        node=new('MapRange',a,lo,hi,0.,1.,interpolation_type='SMOOTHSTEP')
        return node.outputs[0]
    def tex(k):return g.image(k)[0]
    def channel(k,c):return g.channel(k,ch[c])
    def tint(x,s):return new('HueSaturation',.5,s,1.,1.,x).outputs[0]
    geo=new('NewGeometry').outputs
    n=geo['Normal']
    view=geo['Incoming']
    uv=new('UVMap',uv_map=g.uv).outputs[0]
    tangent=new('Tangent',direction_type='UV_MAP',uv_map=g.uv).outputs[0]
    key=new('CombineXYZ',*direction,name='SP Direction').outputs[0]
    base=tex('base')
    if 'normal' in g.assets:
        rgb=tex('normal')
        if ch['normal_y']==-1:
            rgb=plus(scale(rgb,(1,-1,1,1)),(0,1,0,1),1)
        n=new('NormalMap',{'hair':.34,'skin':.19,'pupil':.16,'stocking':.28}.get(role,.61),rgb,uv_map=g.uv).outputs[0]
    nv=sat(g.dot(n,view))
    light=fit(g.dot(n,key),-.35,.89)
    half=new('VectorMath',new('VectorMath',view,key,operation='ADD').outputs[0],operation='NORMALIZE').outputs[0]
    nh=sat(g.dot(n,half))
    edge=power(add(1,mul(-1,nv)),3.3)
    bs=new('BsdfPrincipled',label='Surface • '+role)
    def setval(name,x):g.assign(bs.inputs[name],x)
    setval('Normal',n)
    setval('Specular IOR Level',.24)
    setval('Roughness',.54)
    if role in ('cornea','pupil'):
        # UV-aligned caustic and soft two-point reflection, bounded by the existing alpha cut.
        sep=new('SeparateXYZ',uv).outputs
        u,v=sep[0],sep[1]
        def glint(x,y,w,h):
            dx=mul(add(u,-x),1/w)
            dy=mul(add(v,-y),1/h)
            return fit(add(1,mul(-1,add(mul(dx,dx),mul(dy,dy)))),0,.8)
        hue=tint(base,p.get('eye_chroma',1.28))
        col=scale(hue,add(1.36,mul(-.72,fit(v,.28,.75))))
        if role=='pupil':
            col=plus(col,(.97,.52,.88,1),mul(.19,channel('caustic','caustic')))
        else:
            col=plus(col,(1.,.88,.85,1),mul(1.85,power(tex('glow'),2)))
        x,y=p.get('glint_x',.339),p.get('glint_y',.627)
        reflection=add(mul(1.55,glint(x,y,.049,.054)),mul(.82,glint(x+.074,y+.022,.022,.023)))
        col=plus(col,(1,.97,.92,1),reflection)
        setval('Roughness',.23)
        setval('Specular IOR Level',.15)
        pigment=hue
        floor=scale(col,p['iris'])
        real=p.get('cornea',.14)
    elif role in ('face','skin'):
        face=role=='face'
        real=p[role]
        pigment=scale(tint(base,1.12 if face else 1.2),(1.13,.995,.96,1))
        if face:
            side=fit(g.dot(tangent,key),-.65,.65)
            sd=blend(*[g.channel('sdf',i) for i in ch['sdf']],side)
            lit=fit(sd,.30,.61)
            tone=add(.73,add(mul(.19,lit),mul(.15,light)))
            tone=mul(tone,add(1,mul(-.22,channel('ao','ao'))))
            gloss=mul(.055,mul(channel('spec','spec'),power(nh,18)))
            setval('Roughness',.62)
        else:
            tone=mul(add(.67,mul(.36,light)),add(.85,mul(.15,channel('mra','occlusion'))))
            gloss=mul(.026,power(nh,22))
        ao=new('AmbientOcclusion',samples=2,only_local=True)
        g.assign(ao.inputs['Distance'],.034*config['height'])
        tone=mul(tone,add(1-p['ao'],mul(p['ao'],ao.outputs['AO'])))
        floor=plus(scale(pigment,tone),(1.,.68,.62,1),gloss)
        setval('Subsurface Weight',p['sss'])
        setval('Subsurface Scale',.0021*config['height'])
        setval('Specular IOR Level',.18)
    elif role=='hair':
        real=p['hair']
        strands=new('VectorMath',n,tangent,operation='CROSS_PRODUCT').outputs[0]
        th=g.dot(strands,half)
        mask=channel('aniso','aniso')
        variation=mul(p.get('hair_base',1.),add(.89,mul(.12,g.channel('aniso',1))))
        pigment=scale(scale(tint(base,1.25),(1.02,.985,1.,1)),variation)
        floor=scale(pigment,add(.235,mul(.62,power(light,1.25))))
        for shift,width,gain,col in [(.052,112,1.,(1.,.865,.74,1)),(-.42,72,.53,(.85,.79,1.,1))]:
            d=add(th,mul(shift,nh))
            lobe=power(add(1,mul(-1,mul(d,d))),width*p.get('strand',1.))
            weight=mul(lobe,mul(nh,add(.12,mul(.88,mask))))
            floor=plus(floor,col,mul(p['hair_spec']*gain,weight))
        floor=plus(floor,(.97,.86,.82,1),mul(.11,edge))
        setval('Roughness',.42)
        setval('Specular IOR Level',.21)
        setval('Anisotropic',.66)
        setval('Tangent',strands)
    else:
        m=fit(channel('mra','metal'),.39,.93)
        rough=channel('mra','rough')
        ao=add(.51,mul(.49,channel('mra','occlusion')))
        pigment=scale(tint(base,1.17),ao)
        pigment=scale(pigment,blend((.84,.84,.86,1),(1.45,1.43,1.42,1),m))
        r=add(.46,mul(.26,rough))
        sheen=.09
        if role=='fabric':
            satin=channel('aniso','satin')
            pigment=scale(pigment,blend((1.,1.,1.,1),(1.38,1.02,1.33,1),satin))
            r=blend(r,add(.275,mul(.19,rough)),satin)
            setval('Anisotropic',mul(.56,satin))
            setval('Tangent',tangent)
            setval('Specular IOR Level',add(.18,mul(.19,satin)))
            sheen=add(.065,mul(.085,satin))
        if role=='stocking':
            pigment=scale(pigment,(.69,.63,.68,1))
            r=.49
            sheen=.065
        if role=='cloth':
            r=add(.395,mul(.26,rough))
            sheen=.12
        setval('Roughness',blend(r,add(.20,mul(.26,rough)),m))
        setval('Sheen Weight',mul(sheen,add(1,mul(-1,m))))
        setval('Sheen Tint',pigment)
        setval('Metallic',m)
        floor=scale(pigment,add(.26,mul(.78,light)))
        if role=='fabric':
            gloss=mul(satin,mul(power(nh,9),add(.32,mul(.68,nv))))
            floor=plus(floor,(.86,.32,.69,1),mul(p['satin'],gloss))
        floor=plus(floor,(.95,.89,1.,1),mul(m,add(mul(.55,edge),mul(.81,power(nh,32)))))
        real=add(p['cloth'],mul(.18,m))
    setval('Base Color',pigment)
    return new('MixShader',real,new('Emission',floor,1.).outputs[0],bs.outputs[0]).outputs[0]
