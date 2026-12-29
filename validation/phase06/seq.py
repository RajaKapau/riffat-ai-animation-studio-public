import bpy,os,json
c=json.load(open('config.json'))
s=bpy.context.scene;r=s.render
s.frame_end=120;r.fps=30;r.resolution_x=360;r.resolution_y=640;r.resolution_percentage=100
s.view_settings.view_transform='Standard'
q=s.sequence_editor_create().sequences
m=q.new_movie('Kirana',os.path.abspath('T01-Dance.mp4'),1,1)
m.transform.scale_x=m.transform.scale_y=c['scale']
g=q.new_image('Pop',os.path.abspath('fx/000.png'),2,1)
for i in range(1,120):g.elements.append('%03d.png'%i)
g.frame_final_duration=120;g.blend_type='ALPHA_OVER'
q.new_sound('Pulse',os.path.abspath('pulse.wav'),3,1)
for i,b in enumerate(c['beats']):s.timeline_markers.new('Hit %d'%(i+1),frame=b+1)
r.image_settings.file_format='PNG';r.filepath=os.path.abspath('frames/')+'/'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Pop.blend'))
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Pop.blend'))
