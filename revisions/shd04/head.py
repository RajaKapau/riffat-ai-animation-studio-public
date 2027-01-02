"""Native Cycles adapters for the SHD-02 regional SP and H06 socket contracts."""
import json
from pathlib import Path

PRESETS=json.loads(Path(__file__).with_name('presets.json').read_text())
ROLES=('face','iris','cornea','limbus','lash','length','fringe')
KEEP='shd04_baseline'


def validate(profile,mode):
    if mode not in ('A','B','C'):
        raise ValueError('candidate')
    slots=profile['slots']
    if set(slots)!=set(ROLES) or len(set(slots.values()))!=len(slots) or any(
            type(i)!=int or i<0 for i in slots.values()):
        raise ValueError('distinct material slots required')
    for key in ('nose','lips','cheek','lid','sclera','iris','pupil'):
        x,y,w,h=profile['atlas'][key]
        if not (0<=x<=1 and 0<=y<=1 and 0<w<=1 and 0<h<=1):
            raise ValueError(key)
    for k in ('iris_tint','hair_sheen'):
        if len(profile[k])!=4 or not all(0<=c<=1 for c in profile[k]):
            raise ValueError(k)
    if profile.get('sdf_verified') is not True:
        raise ValueError('validate UV, channel orientation and SP direction before using SDF')
    return PRESETS[mode]


class Patch:
    """Extend a copy. Existing SHD-02 data and color groups stay intact."""
    def __init__(self,tree):
        self.tree=tree
        self.n=tree.nodes
        self.rows={}
        self.low=min(n.location.y for n in self.n)-650

    def link(self,v,s):
        if hasattr(v,'node'):
            self.tree.links.new(v,s)
        else:
            for e in list(s.links):
                self.tree.links.remove(e)
            s.default_value=v

    def new(self,kind,title,inputs,**config):
        n=self.n.new('ShaderNode'+kind)
        n.label=title
        for k,v in config.items():
            setattr(n,k,v)
        x=0
        for k,v in inputs.items():
            self.link(v,n.inputs[k])
            if hasattr(v,'node'):
                x=max(x,int(v.node.location.x)+235)
        n.location=x,self.rows.get(x,self.low)
        self.rows[x]=n.location.y-365
        return n.outputs

    def op(self,k,a,b=0):
        return self.new('Math',k,{0:a,1:b},operation=k)[0]

    def mul(self,*args):
        a,*rest=args
        for b in rest:
            a=self.op('MULTIPLY',a,b)
        return a

    def add(self,a,b):return self.op('ADD',a,b)
    def sub(self,a,b):return self.op('SUBTRACT',a,b)
    def inv(self,a):return self.sub(1,a)
    def dot(self,a,b):return self.new('VectorMath','Direction',{0:a,1:b},operation='DOT_PRODUCT')['Value']
    def mix(self,f,a,b,title,kind='MIX'):
        return self.new('MixRGB',title,{0:f,1:a,2:b},blend_type=kind)[0]

    def smooth(self,value,lo,hi,label):
        return self.new('MapRange',label,{0:value,1:lo,2:hi},clamp=True,interpolation_type='SMOOTHSTEP')[0]

    def axes(self,uv):
        return self.new('SeparateXYZ','Atlas',{0:uv})[:2]

    def ellipse(self,axes,params,mirror=False):
        u,v=axes
        x,y,w,h=params
        if mirror:
            u=self.add(.5,self.op('ABSOLUTE',self.sub(u,.5)))
        a=self.mul(1/w,self.sub(u,x))
        b=self.mul(1/h,self.sub(v,y))
        return self.add(self.mul(a,a),self.mul(b,b))

    def tint(self,value,factor,color,label):
        return self.mix(factor,value,color,label,'MULTIPLY')


def face(g,p,c):
    n=g.n
    sdf=n['Map Range.001']
    tex=n['Image Texture.002'].image
    if not tex.packed_file or tex.colorspace_settings.name!='Non-Color' or min(tex.size)<32:
        raise ValueError('SDF data')
    sdf.inputs[1].default_value=-c['sdf_width']
    sdf.inputs[2].default_value=c['sdf_width']
    sdf.interpolation_type='SMOOTHSTEP'
    uv=g.axes(n['UV Map.001'].outputs[0])
    def region(name):
        return g.inv(g.smooth(g.ellipse(uv,p['atlas'][name],True),.01,1.2,name))
    nose,cheek,lips,lid,white=map(region,('nose','cheek','lips','lid','sclera'))
    key=n['Vector Math'].outputs[0]
    geo=n['Geometry'].outputs
    normal=g.mix(c['normal_wrap'],geo['Normal'],n['Attribute.001'].outputs['Vector'],'Wrap toward face')
    normal=g.new('VectorMath','Smooth face',{0:normal},operation='NORMALIZE')[0]
    wrap=g.smooth(g.dot(normal,key),-.55,.97,'Diffuse wrap')
    # Preserve the SP angular field at the perimeter, soften the central transition.
    central=.34 if 'key_bounce' in c else .74
    weight=g.mul(c['sdf_weight'],g.inv(g.mul(nose,central)),g.inv(g.mul(cheek,.4)))
    shade=g.add(g.mul(weight,sdf.outputs[0]),g.mul(g.inv(weight),wrap))
    shade=g.add(.095,g.mul(.905,shade))
    side=g.mul(n['Vector Math.005'].outputs['Value'],g.sub(uv[0],.5))
    local=g.smooth(side,-.031,.035,'Nose plane')
    shade=g.add(shade,g.mul(c['nose'],nose,g.sub(local,.58)))
    for e in list(sdf.outputs[0].links):
        if e.to_node.type!='MATH' or e.to_node.name=='Math.026':
            g.link(shade,e.to_socket)
    if 'key_bounce' in c:
        # Retain directional contrast while returning light to lit skin in the diffuse tint path.
        bounce=c['key_bounce']
        n['Math.027'].inputs[0].default_value=.77+.54*bounce
        n['Math.026'].inputs[0].default_value=.30+.46*bounce
    mix=n['Mix (Legacy)']
    mix.inputs[1].default_value=(.844,.706,.737,1)
    mix.inputs[2].default_value=(1.105,1.054,1.027,1)
    color=n['Mix (Legacy).001'].outputs[0]
    color=g.tint(color,g.mul(cheek,c['cheek']),(1.075,.84,.83,1),'Cheek warmth')
    color=g.tint(color,lips,(1.07,.835,.84,1),'Lip contour')
    color=g.tint(color,lid,(.90,.77,.72,1),'Eyelid fold')
    color=g.tint(color,white,(.97,.974,1.05,1),'Socket bounce')
    bs=n['Principled BSDF'].inputs
    g.link(color,bs['Base Color'])
    g.link(color,n['Mix (Legacy).002'].inputs[1])
    g.link(normal,bs['Normal'])
    bs['Roughness'].default_value=.61
    bs['Subsurface Weight'].default_value=c['scatter']
    bs['Subsurface Scale'].default_value=.0014
    n['Mix Shader'].inputs[0].default_value=c['physical']
    n['Math.029'].inputs[0].default_value=.064


def iris(g,p,c):
    n=g.n
    for name in ('Math','Math.001'):
        n[name].inputs[0].default_value=-c['parallax']
    xy=g.axes(n['Vector Math.005'].outputs[0])
    r=g.ellipse(xy,p['atlas']['iris'])
    core=g.inv(g.smooth(g.ellipse(xy,p['atlas']['pupil']),.23,1.05,'Pupil'))
    edge=g.smooth(r,.59,.976,'Limbal depth')
    top=g.smooth(xy[1],.48,.9,'Upper lid occlusion')
    bowl=g.mul(g.inv(g.smooth(xy[1],.14,.49,'Lower iris')),g.inv(edge),g.inv(core))
    col=n['Group'].outputs[0]
    col=g.tint(col,edge,(.53,.49,.58,1),'Outer ring')
    col=g.tint(col,core,(.42,.36,.33,1),'Pupil contrast')
    col=g.tint(col,g.mul(top,c['iris_depth']),(.18,.22,.37,1),'Upper depth')
    col=g.tint(col,bowl,(1.07,1.07,.89,1),'Gold transmission')
    g.link(col,n['Mix (Legacy)'].inputs[1])
    g.link(col,n['Principled BSDF'].inputs['Base Color'])
    n['Map Range.001'].inputs[1].default_value=-.21
    n['Map Range.001'].inputs[2].default_value=.21
    n['Math.024'].inputs[1].default_value=c['caustic']
    n['Mix (Legacy).001'].inputs[2].default_value=p['iris_tint']
    n['Math.025'].inputs[0].default_value=.038


def cornea(g,p,c):
    n=g.n
    # Project the light/view half-vector onto the local eye tangent frame.
    half=n['Vector Math.006'].outputs[0]
    x,y=g.axes(n['UV Map'].outputs[0])
    u=g.sub(g.sub(x,.5),g.mul(.37,g.dot(half,n['Tangent'].outputs[0])))
    v=g.sub(g.sub(y,.5),g.mul(.415,g.dot(half,n['Vector Math.002'].outputs[0])))
    radius=g.add(g.mul(u,u),g.mul(v,v))
    gate=g.smooth(n['Vector Math.003'].outputs['Value'],-.25,.5,'Key visibility')
    catch=g.inv(g.smooth(radius,.0011,.0039,'Corneal key'))
    haze=g.inv(g.smooth(radius,.0018,.023,'Specular shoulder'))
    blend=g.mul(gate,c['catch'],g.add(catch,g.mul(.105,haze)))
    # Replace most of the static map. Bound the directional glint by blending closures.
    n['Emission.002'].inputs['Strength'].default_value=.34
    n['Math.012'].inputs[0].default_value=.17
    n['Principled BSDF'].inputs['Roughness'].default_value=.155
    spec=g.new('Emission','Reflected softbox',{0:(1,.967,.922,1),1:1.04})[0]
    surface=g.new('MixShader','Key reflection',{0:blend,1:n['Add Shader.001'].outputs[0],2:spec})[0]
    g.link(surface,n['Material Output'].inputs[0])


def hair(tree,p,c):
    top=tree.nodes['Group']
    for k,v in dict(Primary='primary',Secondary='secondary',Roughness='rough',
                    Fiber='fiber',Window='window',Ink='ink').items():
        top.inputs[k].default_value=c[v]
    top.node_tree=top.node_tree.copy()
    g=Patch(top.node_tree)
    n=g.n
    bs=n['Principled BSDF'].inputs
    normal=bs['Normal'].links[0].from_socket
    tangent=bs['Tangent'].links[0].from_socket
    geo=n['Geometry'].outputs
    sun=g.new('Attribute','SP key',{},attribute_name='SP_LightDir')['Vector']
    h=g.new('VectorMath','Sun and view',{0:sun,1:geo['Incoming']},operation='ADD')[0]
    half=g.new('VectorMath','Half vector',{0:h},operation='NORMALIZE')[0]
    shift=g.mul(.23,n['Math.032'].outputs[0])
    along=g.add(g.dot(tangent,half),shift)
    # sin(T,H)^n with opposing shifts. Modulate the existing two-lobe energy budget.
    def peak(offset,power):
        a=g.add(along,offset)
        return g.op('POWER',g.op('MAXIMUM',0,g.inv(g.mul(a,a))),power*.5)
    key=g.smooth(g.dot(normal,sun),-.08,.65,'Light wrap')
    strength=g.mul(c['sheen'],key,n['Math.035'].outputs[0],
                   g.add(peak(-.055,62),g.mul(.43,peak(.19,25))))
    root=n['Attribute'].outputs['Fac']
    tint=g.mix(root,(.74,.69,.68,1),(1.11,1.07,1,1),'Length variation')
    base=bs['Base Color'].links[0].from_socket
    col=g.tint(base,g.mul(c['gradient'],2.8),tint,'Root value')
    dye=g.mix(strength,col,p['hair_sheen'],'Fiber highlights')
    g.link(dye,bs['Base Color'])
    g.link(dye,n['Vector Math.010'].inputs[0])
    bs['Anisotropic'].default_value=.79
    n['Glossy BSDF'].inputs['Anisotropy'].default_value=.64


def preflight(obj,profile):
    """Restrict graph surgery to the supported Silver Palace and H06 interfaces."""
    slots=profile['slots']
    for role,index in slots.items():
        if index>=len(obj.material_slots):
            raise ValueError('slot outside mesh')
        current=obj.material_slots[index].material
        if not current:
            raise ValueError('missing material')
        src=current.get(KEEP,current)
        n=src.node_tree.nodes
        if role in ('length','fringe'):
            group=n['Group']
            if not group.node_tree.name.startswith('H06 ') or 'Window' not in group.inputs:
                raise ValueError(role)
            has_window=any(x.label=='Window' for x in group.node_tree.nodes)
            if has_window!=(role=='fringe'):
                raise ValueError('unexpected transparency topology')
        if role in ('iris','face','cornea'):
            if n['Attribute'].attribute_name!='SP_LightDir' or 'Key' not in n['Group'].inputs:
                raise ValueError('SHD-02 regional graph required')
        if role in ('face','iris'):
            if n['UV Map.001'].uv_map!='UV1' or n['Attribute.001'].attribute_name!='SP_HeadFwd':
                raise ValueError('face basis')
            image=n['Image Texture.002' if role=='face' else 'Image Texture.001']
            if image.label!='SDF Shadow Map' or image.image.colorspace_settings.name!='Non-Color':
                raise ValueError('SDF')
        if role=='cornea' and n['Image Texture.001'].label!='MatcapMap':
            raise ValueError('cornea')
        if role=='limbus' and n['Math'].operation!='MULTIPLY':
            raise ValueError('limbus')
        if role=='lash' and n['Mix (Legacy)'].blend_type!='MIX':
            raise ValueError('lash')
    for name in ('SP_HeadRight','SP_HeadFwd','SP_LightDir','H05_root_tip','H05_strand_direction',
                 'H05_brow_overlap','H05_transparency_mask'):
        if not obj.data.attributes.get(name):
            raise ValueError(name)


def apply(obj,profile,mode):
    """Copy-on-write. Material ID references retain the complete original slot state."""
    c=validate(profile,mode)
    if mode!="A":
        preflight(obj,profile)
    changes=[]
    for role in ROLES:
        slot=obj.material_slots[profile['slots'][role]]
        orig=slot.material.get(KEEP,slot.material)
        if mode=='A':
            changes.append((slot,orig,slot.material.get(KEEP+'_link',slot.link)))
            continue
        m=orig.copy()
        m.name='Head '+mode+' '+role
        m[KEEP]=orig
        m[KEEP+'_link']=slot.material.get(KEEP+'_link',slot.link)
        tree=m.node_tree
        if role in ('fringe','length'):
            hair(tree,profile,c)
        elif role in ('face','iris','cornea'):
            {'face':face,'iris':iris,'cornea':cornea}[role](Patch(tree),profile,c)
        elif role=='limbus':
            tree.nodes['Math'].inputs[1].default_value=.71
        elif role=='lash':
            g=Patch(tree)
            mask=g.mul(.88,g.n['Image Texture'].outputs['Alpha'])
            g.link(mask,g.n['Mix (Legacy)'].inputs[0])
        changes.append((slot,m,'OBJECT'))
    for slot,material,link in changes:
        slot.link=link
        if link=='OBJECT':
            slot.material=material
        assert slot.material==material
