"""Opt-in corrections on populated SP Cycles object slots, always from the original."""
from pathlib import Path
import sys
from recover import read

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hair03'))
from material03 import Graph

SCHEMA=read(HERE/'schema.json')
PRESETS=read(HERE/'presets.json')
ORIGINAL='shd02_original'


def family(role):
    return next(k for k,v in SCHEMA['families'].items() if role in v)


def validate(profile,mode):
    if mode not in PRESETS or mode not in ('A','B','C') or profile['version']!=SCHEMA['version']:
        raise ValueError('version or candidate')
    lo,hi=SCHEMA['gain_range']
    for slot,rule in profile['slots'].items():
        if str(int(slot))!=slot or int(slot)<0 or not any(rule['role'] in v for v in SCHEMA['families'].values()):
            raise ValueError('slot or role')
        for k in ('gain','tint','low','mid','high'):
            if k in rule and (len(rule[k])!=3 or not all(lo<=v<=hi for v in rule[k])):
                raise ValueError(k)
        if not 0<=rule.get('weight',0)<=1 or not 0<rule.get('width',.01)<1:
            raise ValueError('SP mix or field width')


def build_group(regional):
    """Scene-linear gains. The illumination gate uses the original directional mask."""
    import bpy
    t=bpy.data.node_groups.new('SHD • Regional' if regional else 'SHD • Linear','ShaderNodeTree')
    for name in ['Color','Gain']+(['Shade','Mid','Light','Key'] if regional else []):
        is_key=name=='Key'
        s=t.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocketFloat' if is_key else 'NodeSocketColor')
        s.default_value=.5 if is_key else (1,1,1,1)
    t.interface.new_socket(name='Color',in_out='OUTPUT',socket_type='NodeSocketColor')
    g=Graph(t)
    src=t.nodes.new('NodeGroupInput')
    src.location=(-360,0)
    inputs=src.outputs
    def mul(a,b):
        return g.node('VectorMath','Linear response',{'operation':'MULTIPLY'},{0:a,1:b})[0]
    color=mul(inputs['Color'],inputs['Gain'])
    if regional:
        luma=g.node('VectorMath','Rec.709 luminance',{'operation':'DOT_PRODUCT'},
                    {0:color,1:(.2126,.7152,.0722)})['Value']
        value=g.scalar('ADD',g.scalar('MULTIPLY',luma,.65),g.scalar('MULTIPLY',inputs['Key'],.35))
        def gate(lo,hi,a,b):
            w=g.node('MapRange','Shoulder',{'clamp':True,'interpolation_type':'SMOOTHSTEP'},
                     {'Value':value,'From Min':lo,'From Max':hi})[0]
            return g.node('MixRGB','Crossfade',inputs={0:w,1:a,2:b})[0]
        a,b,c,d=PRESETS['bands']
        gain=gate(c,d,gate(a,b,inputs['Shade'],inputs['Mid']),inputs['Light'])
        color=mul(color,gain)
    dst=t.nodes.new('NodeGroupOutput')
    dst.location=(color.node.location.x+270,0)
    t.links.new(color,dst.inputs[0])
    return t


def maps(tree):
    for n in tree.nodes:
        if n.type=='TEX_IMAGE':
            yield n
        elif n.type=='GROUP':
            yield from maps(n.node_tree)


def audit(mat):
    out=[]
    for n in maps(mat.node_tree):
        expected=SCHEMA['spaces'].get(n.label)
        if not n.image or not expected or n.image.colorspace_settings.name!=expected:
            raise ValueError('review image role and space '+n.label)
        out.append([n.label,n.image.name,expected])
    return out


def edit(mat,rule,group,regional):
    role=rule['role']
    t=mat.node_tree
    if role=='hair':
        # Never edit the shared H06 tree. Only intercept the albedo branch.
        node=next(n for n in t.nodes if n.type=='GROUP')
        node.node_tree=node.node_tree.copy()
        t=node.node_tree
    base,=[n for n in t.nodes if n.type=='TEX_IMAGE' and n.label=='BaseMap']
    color=base.outputs['Color']
    dest=[link.to_socket for link in color.links]
    if not dest:
        raise ValueError('no albedo branch')
    if 'tint' in rule:
        tint,=[n for n in t.nodes if n.type=='MIX_RGB' and n.blend_type=='MIX' and not n.inputs[1].is_linked]
        tint.inputs[1].default_value=(*rule['tint'],1)
    if 'width' in rule:
        field,=[n for n in t.nodes if n.type=='MAP_RANGE' and abs(n.inputs[1].default_value+.018)<.0001]
        field.inputs[1].default_value=-rule['width']
        field.inputs[2].default_value=rule['width']
    if 'weight' in rule:
        mix,=[n for n in t.nodes if n.type=='MIX_SHADER' and not n.inputs[0].is_linked]
        mix.inputs[0].default_value=rule['weight']
    node=t.nodes.new('ShaderNodeGroup')
    node.node_tree=group
    node.label=family(role)+' / '+role
    node.location=(base.location.x+270,base.location.y-190)
    t.links.new(color,node.inputs['Color'])
    node.inputs['Gain'].default_value=(*rule['gain'],1)
    if regional:
        for key,port in zip(('low','mid','high'),('Shade','Mid','Light')):
            node.inputs[port].default_value=(*rule.get(key,[1]*3),1)
        fields=[n for n in t.nodes if n.type=='MAP_RANGE']
        if role!='hair' and fields:
            t.links.new(fields[-1 if role in ('face','iris') else 0].outputs[0],node.inputs['Key'])
        if role in ('metal','accessory','fabric','leather','silk'):
            bs,=[n for n in t.nodes if n.type=='BSDF_PRINCIPLED']
            socket=bs.inputs['Roughness']
            if socket.is_linked:
                clamp=t.nodes.new('ShaderNodeClamp')
                clamp.label='Gloss limits'
                clamp.location=(bs.location.x-255,bs.location.y-320)
                clamp.inputs[1].default_value=.19 if role=='metal' else .26
                clamp.inputs[2].default_value=.94
                t.links.new(socket.links[0].from_socket,clamp.inputs[0])
                t.links.new(clamp.outputs[0],socket)
    for socket in dest:
        t.links.new(node.outputs[0],socket)


def apply(obj,profile,mode):
    validate(profile,mode)
    slots=obj.material_slots
    if any(int(i)>=len(slots) for i in profile['slots']):
        raise ValueError('missing slot')
    pending=[]
    group=None
    for i,slot in enumerate(slots):
        rule=profile['slots'].get(str(i),{})
        mat=slot.material
        if not mat or (not rule and ORIGINAL not in mat):
            continue
        src=mat.get(ORIGINAL,mat)
        data_link=slot.link=='DATA' or mat.get('shd02_data',False)
        dst=src
        if PRESETS[mode]['linear'] and 'gain' in rule and rule['role']!='passthrough':
            audit(src)
            regional=PRESETS[mode]['regional']
            group=group or build_group(regional)
            dst=src.copy()
            dst[ORIGINAL]=src
            dst["shd02_data"]=data_link
            dst.name='SHD.'+mode+'.'+src.name
            edit(dst,rule,group,regional)
        if dst!=mat:
            pending.append((slot,dst,data_link and dst==src))
    for slot,dst,restore in pending:
        if restore:
            slot.material=None
            slot.link='DATA'
        else:
            slot.link='OBJECT'
            slot.material=dst
