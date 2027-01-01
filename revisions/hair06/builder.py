"""Cycles material adapter. Input is a HAIR-03 B scene with HAIR-05 attributes."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'hair03'))
from material03 import Graph

REG = json.loads((HERE/'artist.json').read_text())
SOURCE = 'hair06_original'
FIELDS = dict(root_tip='FLOAT', region='INT', layer='INT', brow_overlap='FLOAT',
              transparency_mask='FLOAT', strand_direction='FLOAT_VECTOR')


def controls(variant, overrides=None):
    if variant not in ('B','C'):
        raise ValueError(variant)
    values = {k:r[0] for k,r in REG['controls'].items()}
    values.update(REG.get(variant,{}))
    values.update(overrides or {})
    for key,v in values.items():
        _,lo,hi = REG['controls'][key]
        if not lo <= v <= hi:
            raise ValueError(key)
    return values


def check(a, ids, count):
    for key in FIELDS:
        v = a[key][ids]
        if not np.isfinite(v).all():
            raise ValueError(key)
        if key == 'strand_direction':
            if not np.allclose(np.linalg.norm(v,axis=1),1,atol=.01):
                raise ValueError('non-unit flow')
        elif key in ('region','layer'):
            if v.min()<0 or v.max()>=count:
                raise ValueError(key)
        elif v.min()<0 or v.max()>1:
            raise ValueError(key)


def validate(obj,p):
    mesh = obj.data
    a = {}
    for k,t in FIELDS.items():
        attr = mesh.attributes['H05_'+k]
        if attr.domain!='POINT' or attr.data_type!=t:
            raise ValueError(k)
        dim = 3 if t=='FLOAT_VECTOR' else 1
        buf = np.empty(len(mesh.vertices)*dim,'i' if t=='INT' else 'f')
        attr.data.foreach_get('vector' if dim==3 else 'value',buf)
        a[k] = buf.reshape(-1,3) if dim==3 else buf
    for slot in p['slots']:
        ids = np.array([i for face in mesh.polygons if face.material_index==int(slot)
                        for i in face.vertices]).reshape(-1,3)
        check(a,ids.ravel(),p['count'])
        for k in ('region','layer'):
            if np.ptp(a[k][ids],axis=1).any():
                raise ValueError('discrete attribute crosses a face: '+k)
    return a


class Network(Graph):
    def add(self,a,b): return self.scalar('ADD',a,b)
    def sub(self,a,b): return self.scalar('SUBTRACT',a,b)
    def mul(self,a,b): return self.scalar('MULTIPLY',a,b)
    def vec(self,op,a,b=(0,0,0)):
        k = 'Scale' if op=='SCALE' else 1
        return self.node('VectorMath',op,{'operation':op},{0:a,k:b})[0]

    def mix(self,w,a,b):
        return self.node('MixRGB','Blend', inputs={0:w,1:a,2:b})[0]

    def ramp(self,x,lo,hi):
        return self.node('MapRange','Soft gate',{'interpolation_type':'SMOOTHSTEP','clamp':True},
                         {'Value':x,'From Min':lo,'From Max':hi})[0]

    def lookup(self,x,table,label):
        if not 1 <= len(table) <= 32:
            raise ValueError('ramp supports 1..32 groups')
        fac = self.mul(x,1/len(table))
        out = self.node('ValToRGB',label,Fac=fac)[0]
        ramp = out.node.color_ramp
        ramp.interpolation='CONSTANT'
        ramp.elements.remove(ramp.elements[1])
        for j,color in enumerate(table):
            e = ramp.elements.new((j-.5)/len(table)) if j else ramp.elements[0]
            e.color=(*color,1)
        return out


def dye(g,p,c,a,base):
    """Linear RGB gains, melanin variation and endpoint colors in flow coordinates."""
    regions = [None]*p['count']
    for name,ids in p['regions'].items():
        for i in ids:
            if regions[i] is not None:
                raise ValueError('ambiguous region')
            regions[i]=p['gain'][name]
    correction = g.lookup(a['region'],regions,'Regional balance')
    layer = g.lookup(a['layer'],[(v,v,v) for v in p['layer_gain']],'Layer depth')
    layer = g.mix(c['Layer'],(1,1,1,1),layer)
    offset = g.scalar('SINE',g.mul(g.add(a['region'],1),12.79))
    gain = g.add(1,g.mul(offset,c['Clump']))
    gradient = g.mix(a['root_tip'],p['root'],p['tip'])
    color = g.node('Gamma','Dye contrast',Color=base,Gamma=c['Gamma'])[0]
    for factor in [correction,gradient,layer]:
        color = g.vec('MULTIPLY',color,factor)
    return g.mix(c['Dye'],base,g.vec('SCALE',color,gain))


def channels(g,mask,layout):
    rgb = g.node('SeparateColor','Packed data',Color=mask[0])
    src = dict(R=rgb[0],G=rgb[1],B=rgb[2],A=mask['Alpha'])
    return [src[layout[k]] for k in ('shift','primary','secondary','contrast')]


def build(mat,p,role,maps,uv_name,values):
    import bpy
    tree = bpy.data.node_groups.new('H06 '+role['name'],'ShaderNodeTree')
    for key,v in values.items():
        s = tree.interface.new_socket(name=key,in_out='INPUT',socket_type='NodeSocketFloat')
        _,s.min_value,s.max_value = REG['controls'][key]
        s.default_value=v
    tree.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    g = Network(tree)
    src = tree.nodes.new('NodeGroupInput')
    src.location=(-340,0)
    c = src.outputs
    a = {k:g.node('Attribute',k,{'attribute_name':'H05_'+k})['Vector' if t=='FLOAT_VECTOR' else 'Fac']
         for k,t in FIELDS.items()}
    uv = g.node('UVMap','Atlas',{'uv_map':uv_name})[0]
    def sample(k):
        return g.node('TexImage',k,{'image':maps[k]},Vector=uv)
    base = sample('BaseMap')
    shift,primary,secondary,contrast = channels(g,sample('SpecularMask'),role['layout'])
    color = dye(g,p,c,a,base[0])
    rgb = g.node('SeparateColor','DirectX',Color=sample('NormalMap')[0])
    green = g.sub(1,rgb[1]) if role['flip_green'] else rgb[1]
    normal = g.node('CombineColor','Tangent Y',Red=rgb[0],Green=green,Blue=rgb[2])[0]
    n = g.node('NormalMap','Original relief',{'uv_map':uv_name},Color=normal,Strength=c['Relief'])[0]
    geo = g.node('NewGeometry','Surface')
    across = g.node('Tangent','UV U',{'direction_type':'UV_MAP','uv_map':uv_name})[0]
    v = g.vec('CROSS_PRODUCT',geo['Normal'],across)
    flow = g.node('VectorTransform','Clump to world',{'vector_type':'VECTOR','convert_from':'OBJECT',
                  'convert_to':'WORLD'},Vector=a['strand_direction'])[0]
    side = g.vec('CROSS_PRODUCT',flow,n)
    along = g.vec('CROSS_PRODUCT',n,side)
    length = g.node('VectorMath','Projected length',{'operation':'LENGTH'},{0:along})['Value']
    tangent = g.vec('NORMALIZE',g.mix(g.scalar('GREATER_THAN',length,.08),v,along))
    rough = g.add(c['Roughness'],g.mul(.115,g.sub(1,primary)))
    if values['Fiber']:
        from details import fibers
        color,n,rough = fibers(g,c,a,uv,color,n,rough,p)
    # Shift the two live lobes instead of adding a prelit UV stripe.
    rot = g.mul(.057,g.sub(shift,.5))
    gloss = g.mul(c['Primary'],g.add(.29,g.mul(.71,primary)))
    fill = g.mul(c['Fill'],g.add(.86,g.mul(.23,contrast)))
    diffuse = g.node('BsdfPrincipled','Key and tinted bounce',inputs={
        'Base Color':color,'Roughness':rough,'IOR':1.46,'Specular IOR Level':gloss,
        'Anisotropic':.72,'Anisotropic Rotation':rot,'Tangent':tangent,'Normal':n,
        'Specular Tint':p['highlight'],'Emission Color':g.vec('MULTIPLY',color,p['shadow'][:3]),
        'Emission Strength':fill})[0]
    wide = g.node('BsdfAnisotropic','Secondary reflection',Color=p['highlight'],
                  Roughness=g.add(rough,.105),Anisotropy=.53,Rotation=g.add(.042,rot),
                  Tangent=tangent,Normal=n)[0]
    budget = g.mul(c['Secondary'],g.add(.2,g.mul(.8,secondary)))
    surf = g.node('MixShader','Energy split',inputs={0:budget,1:diffuse,2:wide})[0]
    clear = g.node('BsdfTransparent','Cutout')[0]
    if role.get('fringe') and (values['Window'] or values['Ink']):
        from details import visibility
        surf = visibility(g,c,a,geo,p['brow'],surf,clear)
    final = g.node('MixShader','Preserve alpha',inputs={0:base['Alpha'],1:clear,2:surf})[0]
    dst = tree.nodes.new('NodeGroupOutput')
    dst.location=(final.node.location.x+300,0)
    tree.links.new(final,dst.inputs[0])
    top = Network(mat.node_tree)
    output = top.node('Group','Hybrid / '+role['name'],{'node_tree':tree},values)[0]
    top.node('OutputMaterial','Cycles',Surface=output)


def apply(obj,p,variant='A',overrides=None):
    """Only replace object-linked slots after all networks have compiled."""
    pending = []
    if variant!='A':
        validate(obj,p)
    for index,role in p['slots'].items():
        slot = obj.material_slots[int(index)]
        if slot.link!='OBJECT':
            raise ValueError('object material link required')
        original = slot.material.get(SOURCE,slot.material)
        mat = original
        if variant!='A':
            maps = {n.label:n.image for n in original.node_tree.nodes if n.type=='TEX_IMAGE'}
            for k in ('NormalMap','SpecularMask','BaseMap'):
                if maps[k].colorspace_settings.name!=('sRGB' if k=='BaseMap' else 'Non-Color'):
                    raise ValueError(k)
            mat = original.copy()
            mat.name='H06.'+variant+'.'+role['name']
            mat[SOURCE]=original
            build(mat,p,role,maps,obj.data.uv_layers.active.name,controls(variant,overrides))
        pending.append((slot,mat))
    for slot,mat in pending:
        slot.material=mat
