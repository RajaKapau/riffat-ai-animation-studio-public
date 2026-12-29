"""Switch the camera transform AND optics together. Can be run from Blender's Text Editor."""
import bpy
import sys

def select(s,label):
    if label not in list("ABCDE"):raise ValueError(label)
    camera=s.camera
    data=camera.data
    original=label=="A"
    camera.animation_data_create().action=bpy.data.actions["BARS • AmethystAction" if original else "R54 Motion "+label]
    data.animation_data_create().action=None if original else bpy.data.actions["R54 Lens "+label]
    data.dof.use_dof=not original
    if original:
        data.lens=56
        data.dof.focus_distance=s["A focus"]
        data.dof.aperture_fstop=s["A aperture"]
    s['Camera edit']=label
    for marker in list(s.timeline_markers):
        if marker.name.startswith("R54 "):s.timeline_markers.remove(marker)
    for row in s['Edit '+label].split('|'):
        frame,name=row.split('/',1)
        s.timeline_markers.new('R54 '+label+' '+name,frame=int(frame))
    s.frame_set(s.frame_current)
    bpy.context.view_layer.update()

if __name__=='__main__':
    label="E"  # For the Text Editor change this to A, B, C, D or E
    if bpy.app.background and '--' in sys.argv:label=sys.argv[sys.argv.index('--')+1]
    select(bpy.context.scene,label)
    print("Camera",label)
