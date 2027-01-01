"""Generate two synthetic strips entirely in memory, exercise bpy and fallback."""
import json
import bpy
from builder import HERE,FIELDS,apply
from verify import graph


def smoke():
    profile=json.loads((HERE/'fixture.json').read_text())
    me=bpy.data.meshes.new('Two triangles')
    me.from_pydata([(i,j,-j) for i in (0,2) for j in (0,1,2)],[],[(0,1,2),(3,4,5)])
    for k in (0,3):
        me.vertices[k+2].co.x+=1
    me.update()
    uv=me.uv_layers.new()
    for i,row in enumerate(uv.data):
        row.uv=[(0,0),(0,1),(1,1)][i%3]
    obj=bpy.data.objects.new('Synthetic',me)
    bpy.context.scene.collection.objects.link(obj)
    for name,t in FIELDS.items():
        field=me.attributes.new('H05_'+name,t,'POINT')
        for i,item in enumerate(field.data):
            if t=='FLOAT_VECTOR':
                item.vector=(0,0,-1)
            elif t=='INT':
                item.value=i//3
            else:
                item.value=(i%3)*.5
    source=bpy.data.materials.new('Sample')
    source.use_nodes=True
    for label in ('BaseMap','SpecularMask','NormalMap'):
        n=source.node_tree.nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.new(label,4,4)
        n.image.colorspace_settings.name='sRGB' if label=='BaseMap' else 'Non-Color'
        n.label=label
    for i in range(2):
        me.materials.append(source)
        obj.material_slots[i].link='OBJECT'
        obj.material_slots[i].material=source
        me.polygons[i].material_index=i
    def signatures():
        return [graph(s.material) for s in obj.material_slots]
    base=signatures()
    apply(obj,profile,'B')
    b=signatures()
    apply(obj,profile,'C')
    assert signatures()!=b!=base
    apply(obj,profile,'B')
    assert signatures()==b
    apply(obj,profile)
    assert signatures()==base
    print('Synthetic bpy PASS')


if __name__=='__main__':
    smoke()
