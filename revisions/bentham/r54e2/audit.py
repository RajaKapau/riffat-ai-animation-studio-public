from pathlib import Path
import bpy as b,sys,json
y=Path(sys.argv[-1])
s=b.context.scene
def value(i):
    return i.links[0].from_node.name+'.'+i.links[0].from_socket.name if i.is_linked else (list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) if hasattr(i,'default_value') else None
def nodes(t):
    return [dict(name=n.name,label=n.label,kind=n.bl_idname,group=n.node_tree.name if n.type=='GROUP' else None,
        image=n.image.name if n.type=='TEX_IMAGE' and n.image else None,inputs={i.name:value(i) for i in n.inputs if i.enabled}) for n in t.nodes]
mats=s.objects['Bentham_mesh'].data.materials
data=dict(materials={m.name:nodes(m.node_tree) for m in mats},groups={g.name:nodes(g) for g in b.data.node_groups if g.type=='SHADER'},
          lighting={x.name:[x.data.type,x.data.energy,list(x.data.color),list(x.location)] for x in s.objects if x.type=='LIGHT' and not x.hide_render},
          images={i.name:[i.filepath,list(i.size),i.colorspace_settings.name] for i in b.data.images if i.source=='FILE'},
          view=[s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma],world=nodes(s.world.node_tree),denoise=b.app.build_options.cycles)
(y/'audit.json').write_text(json.dumps(data,indent=1))
