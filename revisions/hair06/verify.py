"""Blender integration regression for a private review set. No scene writes."""
import sys
import json
import hashlib
from pathlib import Path

import bpy
import numpy as np
from render06 import load
from builder import apply,validate
from qc03 import graph_hash,digest,snapshot


def graph(mat):
    def inner(tree):
        rows=[]
        for n in tree.nodes:
            assert n.type!='SHADERTORGB'
            row=[n.name,n.bl_idname,n.label]
            for k in ('operation','uv_map','direction_type','noise_dimensions','interpolation_type',
                      'vector_type','convert_from','convert_to','attribute_name','blend_type'):
                row.append(getattr(n,k,None))
            if n.type=='TEX_IMAGE':
                row.extend([n.image.name,n.image.colorspace_settings.name])
            if n.type=='VALTORGB':
                row.append([(e.position,list(e.color)) for e in n.color_ramp.elements])
            if n.type=='GROUP':
                row.append(inner(n.node_tree))
            for s in n.inputs:
                v=getattr(s,'default_value',None)
                row.append((s.identifier,list(v) if hasattr(v,'__iter__') else v))
            rows.append(row)
        edges=[(e.from_node.name,e.from_socket.identifier,e.to_node.name,e.to_socket.identifier)
               for e in tree.links]
        return digest([sorted(rows),sorted(edges)])
    return inner(mat.node_tree)


def frozen(obj,p):
    result=snapshot(obj)
    sha=lambda a:hashlib.sha256(a).hexdigest()
    result['flow']={k:sha(v) for k,v in validate(obj,p).items()}
    shape={}
    for key in obj.data.shape_keys.key_blocks:
        data=np.empty(3*len(key.data),'f')
        key.data.foreach_get('co',data)
        shape[key.name]=[key.value,sha(data)]
    result['keys']=shape
    result['other']=[graph_hash(s.material) if s.material else None
                     for j,s in enumerate(obj.material_slots) if str(j) not in p['slots']]
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ev=evaluated.data
    data=np.empty(len(ev.vertices)*3,'f')
    ev.vertices.foreach_get('co',data)
    result['evaluated']=sha(data)
    result['count']=[len(ev.vertices),len(ev.polygons)]
    return result


def run(root):
    cfg=json.loads((root/'mapping.json').read_text())
    p=json.loads((root/'profile.json').read_text())
    def signature(obj):
        return [graph(obj.material_slots[int(i)].material) for i in p['slots']]

    s,obj=load(root/'A.blend',cfg)
    base=frozen(obj,p)
    hashes={'A':signature(obj)}
    for key in 'BC':
        s,obj=load(root/(key+'.blend'),cfg)
        actual=frozen(obj,p)
        assert actual==base,[k for k in base if actual[k]!=base[k]]
        hashes[key]=signature(obj)
        apply(obj,p)
        assert signature(obj)==hashes['A']
        apply(obj,p,key)
        assert signature(obj)==hashes[key],key
        print('PASS',key,flush=True)
    assert hashes['A']!=hashes['B']!=hashes['C']
    evidence=dict(base=base,graphs=hashes,blender=bpy.app.version_string,
                  checks=['reload','object and evaluated coordinates','keys','rig','weights',
                          'attributes','normals','uv','nonhair','fallback','rebuild'])
    (root/'invariants.json').write_text(json.dumps(evidence,indent=2))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
