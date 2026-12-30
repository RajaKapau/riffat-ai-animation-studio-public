"""Build from an authorized local R4 scene, static Cinzel Bold and PMX tracks."""
from pathlib import Path
import bpy
from royal import theatre, palace, clock
from celebration import effects, digits
from look import finish


def assemble(s,fontpath,tracks,output,profile):
    assert (s['Size'],s['Shape'],s['Elastic'],s['Bounce'])==(1.5,6,15,'OFF')
    s.frame_set(239)
    finish(s)
    kit = theatre(s)
    palace(kit)
    font = bpy.data.fonts.load(str(fontpath))
    clock(kit,font)
    # Retain every source key, including the original digit meshes as motion carriers.
    hidden = bpy.data.materials.new('Source digits | motion only')
    hidden.use_nodes = True
    tree = hidden.node_tree
    tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],
                   tree.nodes['Material Output'].inputs[0])
    for i in range(3):
        s.objects['Numbers'].material_slots[i].material = hidden
    digits(kit,font,tracks)
    effects(kit,tracks)
    s.name = 'Midnight Royal Celebration'
    s['release'] = 'Gratia P2.R5'
    s['Graphics'] = 'Royal Celebration 3D'
    s['typography'] = 'Cinzel Bold 700 | outlines'
    for t in list(bpy.data.texts):
        bpy.data.texts.remove(t)
    for obj in list(s.objects):
        if obj.type=='CAMERA' and obj!=s.camera:
            bpy.data.objects.remove(obj,do_unlink=True)
    r = s.render
    r.filepath = '//frames/'
    r.threads_mode = 'AUTO'
    r.use_persistent_data = True
    r.use_sequencer = False
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    for k,v in profile['cycles'].items():
        setattr(s.cycles,k,v)
    s.frame_set(239)
    bpy.data.orphans_purge(do_recursive=True)
    for img in bpy.data.images:
        if img.source=='FILE':
            assert img.packed_file
            img.filepath = '//packed/'+Path(img.filepath).name
    assert not [i for i in bpy.data.images if i.source=='SEQUENCE']
    print('SAVE',len(s.objects),len(bpy.data.images),bpy.utils.blend_paths(absolute=False,packed=False),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True,relative_remap=False)
