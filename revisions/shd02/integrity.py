"""Read all three packed files. No frame change, simulation, or write-back."""
import sys
from pathlib import Path
from hashlib import sha256
import bpy
import numpy as np
from plates import load
from shader import apply,audit
from recover import read,write
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair06'))
from verify import graph
from qc03 import snapshot,digest


def frozen(obj,s):
    def coords(items,key,dim=3):
        buf=np.empty(len(items)*dim,'f')
        items.foreach_get(key,buf)
        assert np.isfinite(buf).all()
        return sha256(buf).hexdigest()
    m=obj.data
    data=snapshot(obj)
    data['shape']={v.name:[v.value,coords(v.data,'co')] for v in m.shape_keys.key_blocks}
    data['attributes']={v.name:coords(v.data,'vector',3) if v.data_type=='FLOAT_VECTOR' else
                        coords(v.data,'value',1) for v in m.attributes if v.name.startswith(('SP_','H05_'))}
    data['evaluated']=coords(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices,'co')
    data['counts']=[len(m.vertices),len(m.polygons)]
    data['pose']=digest([[b.name,*[list(r) for r in b.matrix]] for b in obj.find_armature().pose.bones])
    data['animation']=[len(bpy.data.actions),sum(bool(x.animation_data) for x in
         [*bpy.data.objects,*bpy.data.materials,*bpy.data.shape_keys]),s.frame_start,s.frame_end,s.frame_current]
    assert data['animation'][:2]==[0,0], 'requires animated validation'
    data['images']={i.name:[i.colorspace_settings.name,sha256(i.packed_file.data).hexdigest()] for i in bpy.data.images}
    assert not bpy.utils.blend_paths(absolute=True,packed=False) and not bpy.data.libraries
    data['lights']=[(o.name,list(o.data.color),o.data.energy,list(o.rotation_euler)) for o in s.objects if o.type=='LIGHT']
    v=s.view_settings
    data['view']=[s.display_settings.display_device,v.view_transform,v.look,v.exposure,v.gamma,v.use_white_balance]
    return data


def signature(obj):
    return [[s.link,graph(s.material)] for s in obj.material_slots]


def check(root,keys):
    cfg=read(root/'mapping.json')
    def opening(k):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return load(root/(k+'.blend'),cfg)
    s,obj=opening('A')
    base=frozen(obj,s)
    initial=signature(obj)
    audit_slots=[dict(index=i,name=x.material.name,textures=audit(x.material)) for i,x in enumerate(obj.material_slots)]
    out=dict(base=base,slots=audit_slots,bpy=bpy.app.version_string,graphs={'A':initial})
    for k in keys:
        p=read(root/('regional.json' if k=='C' else 'profile.json'))
        s,obj=opening(k)
        state=frozen(obj,s)
        assert base==state,[name for name in base if base[name]!=state[name]]
        disk=signature(obj)
        assert disk!=initial
        assert [audit(x.material) for x in obj.material_slots]==[a['textures'] for a in audit_slots]
        apply(obj,p,'A')
        assert signature(obj)==initial
        s,obj=opening('A')
        apply(obj,p,k)
        assert signature(obj)==disk,k
        out['graphs'][k]=disk
        print(k,'PASS packed, reload, restore, independent rebuild',flush=True)
    write(root/'integrity.json',out)


if __name__=='__main__':
    check(Path(sys.argv[1]).resolve(),sys.argv[2:])
