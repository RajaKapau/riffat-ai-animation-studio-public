"""Private worker. Use run.py for preflight and admission."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import wave

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
native = runpy.run_path(str(HERE.parent/'scene_runner/native_t03/audit.py'))
need = native['need']
root = Path.cwd()
cfg = json.loads((root/'job.json').read_bytes())
template = cfg['template']


def channels(s):
    return {f'{obj.name}:{c.data_path}:{c.array_index}':c
            for obj in (s.objects['T01.Kirana'],s.objects['Contact'])
            for c in obj.animation_data.action.fcurves}


def motion(s):
    curves = channels(s)
    if cfg['action']=='motion.json':
        rows = json.loads((root/'motion.json').read_bytes())
        need(rows.keys()==curves.keys(),'retarget contract')
        for name,curve in curves.items():
            for i,(point,value) in enumerate(zip(curve.keyframe_points,rows[name],strict=True),1):
                point.co=(i,value)
                point.interpolation='LINEAR'
            curve.update()
    need(len(curves)==130,'channel count')
    values = np.array([[k.co.y for k in c.keyframe_points] for c in curves.values()])
    need(values.shape==(130,120) and np.isfinite(values).all() and np.ptp(values,axis=1).max()>.01,
         'baked action')
    for b in s.objects['T01.Kirana'].pose.bones:
        prefix = 'T01.Kirana:'+b.path_from_id('rotation_quaternion')+':'
        q = np.array([[k.co.y for k in curves[prefix+str(i)].keyframe_points] for i in range(4)])
        need(np.max(abs(np.linalg.norm(q,axis=0)-1))<.001,'quaternion')
    s.frame_set(1)


def build():
    s = native['load']()
    native['check'](s)
    motion(s)
    runpy.run_path(str(HERE/'templates.py'))['apply'](s,template)
    seq = s.sequence_editor.sequences
    seq.remove(seq[0])
    for old in list(bpy.data.sounds):
        bpy.data.sounds.remove(old,do_unlink=True)
    strip=seq.new_sound('Music','//music.wav',1,1)
    strip.sound.filepath='//music.wav'
    strip.sound.pack()
    s.render.filepath='//frames/'
    s.frame_set(1)
    need(bpy.ops.wm.save_as_mainfile(filepath=str(root.parent/'package/Scene.blend'),
         relative_remap=False,compress=True)=={'FINISHED'},'save')


def sound(s):
    strip, = s.sequence_editor.sequences_all
    snd, = bpy.data.sounds
    music = root/'music.wav'
    need(strip.type=='SOUND' and strip.sound==snd and snd.filepath=='//music.wav'
         and snd.packed_file and snd.packed_file.data==music.read_bytes()
         and (strip.frame_final_start,strip.frame_final_end,strip.channel,strip.volume,
              strip.pan,strip.mute)==(1,121,1,1,0,False),'packed music')
    raw=root.parent/'raw.wav'
    need(bpy.ops.sound.mixdown(filepath=str(raw),container='WAV',codec='PCM',
                               format='S16',accuracy=1024)=={'FINISHED'},'mix')
    with wave.open(str(raw)) as w:
        need(w.getparams()[:4]==(2,2,48000,192512),'mix format')
        pcm=w.readframes(192000)
        need(w.readframes(512)==bytes(2048),'mix padding')
    samples=np.frombuffer(pcm,'<i2').reshape(-1,2).astype(float)
    with wave.open(str(music)) as w:
        src=np.frombuffer(w.readframes(192000),'<i2')
    corr=min(float(np.corrcoef(src,ch)[0,1]) for ch in samples.T)
    peak=float(np.abs(samples).max())
    need(.999<corr<=1 and 1000<peak<32768,'music correlation')
    with wave.open(str(root/'mix.wav'),'wb') as w:
        w.setparams((2,2,48000,192000,'NONE','not compressed'))
        w.writeframes(pcm)
    return dict(correlation=corr,peak=peak,samples=192000,channels=2,rate=48000)


def verify():
    need(bpy.app.version==(4,3,2) and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
         'runtime')
    native['handlers']()
    bpy.ops.wm.open_mainfile(filepath=str(root/'Scene.blend'),load_ui=False,use_scripts=False)
    native['handlers']()
    d,s=bpy.data,bpy.context.scene
    r=s.render
    need(len(d.scenes)==1 and not any((d.texts,d.images,d.libraries,d.volumes,d.cache_files,
         d.movieclips,d.pointclouds,d.node_groups,s.rigidbody_world))
         and bpy.utils.blend_paths()==['//music.wav']
         and set(bpy.utils.blend_paths(packed=True))<={'//music.wav'},'dependencies')
    need((r.engine,s.cycles.device,s.cycles.samples,r.resolution_x,r.resolution_y,
          r.resolution_percentage,r.fps,r.fps_base,s.frame_start,s.frame_end,s.frame_step,
          r.use_sequencer,r.filepath)==('CYCLES','CPU',6,216,384,100,30,1,1,120,1,False,'//frames/')
         and s.camera.name=='Portrait' and s.camera.data.type=='ORTHO','configuration')
    need(s.use_nodes==r.use_compositing==(template=='T03') and
         len(s.objects)=={'T01':8,'T02':9,'T03':20}[template],'stage')
    if template=='T03':
        need([n.type for n in s.node_tree.nodes]==['R_LAYERS','HUE_SAT','GLARE','COMPOSITE']
             and len(s.node_tree.links)==3 and len(s.camera.children)==12,'pulse')
    skin=s.objects['Kirana.Skin']
    rig=s.objects['T01.Kirana']
    need(len(rig.data.bones)==31 and len(channels(s))==130 and
         rig.animation_data.action.name=='T01.KiranaAction' and not d.shape_keys
         and len(skin.data.vertices)==3500 and len(skin.data.polygons)==3000
         and skin.visible_get() and skin.visible_camera and not skin.hide_render,'rig')
    mod,=skin.modifiers
    need(mod.type=='ARMATURE' and mod.object==rig and mod.show_render and mod.show_viewport
         and mod.use_vertex_groups and not mod.vertex_group,'deform')
    for v in skin.data.vertices:
        need(abs(sum(g.weight for g in v.groups)-1)<.001 and all(
            0<=g.weight<=1 and rig.data.bones[skin.vertex_groups[g.group].name].use_deform
            for g in v.groups),'weights')
    for block in d.user_map():
        a=getattr(block,'animation_data',None)
        need(not a or not (a.drivers or a.nla_tracks),'drivers or NLA')
    for o in d.objects:
        need(len(o.modifiers)==int(o==skin) and o.type in {'MESH','ARMATURE','EMPTY','CAMERA','LIGHT'}
             and not (o.rigid_body or o.particle_systems or o.soft_body or o.constraints)
             and o.instance_type=='NONE','physics or constraints')
        if o.type=='MESH':
            need(o.data.materials and all(p.material_index<len(o.data.materials)
                 for p in o.data.polygons),'material slots')
            for m in o.data.materials:
                need(m and m.use_nodes and any(n.type=='OUTPUT_MATERIAL' and n.is_active_output
                     and n.inputs['Surface'].is_linked for n in m.node_tree.nodes)
                     and all(n.type not in {'SCRIPT','GROUP','TEX_IMAGE'} for n in m.node_tree.nodes),
                     'shader')
    need([m.name for m in skin.data.materials]==['peach','ink','mint','rose','snow','blue'],
         'palette')
    poses=[]
    for frame in (1,31,61,91,120):
        s.frame_set(frame)
        obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
        poses.append(np.array([v.co[:] for v in obj.data.vertices]))
    delta=float(np.linalg.norm(np.array(poses)-poses[0],axis=2).max())
    need(.01<delta<4,'motion')
    info=native['geometry'](s)
    s.frame_set(1)
    frames=list(range(3,120,10))
    info.update(blender=bpy.app.version_string,template=template,preview_frames=frames,
        fps=30,preview_fps=3,device='CPU',physics='absent',expressions='absent: no shape keys',
        materials=[m.name for m in skin.data.materials],bones=31,action=cfg['action'],
        displacement=delta,paths=bpy.utils.blend_paths(),packed_audio=True,audio=sound(s))
    preview(s,info,frames)


def preview(s,info,frames):
    r=s.render
    for i,f in enumerate(frames):
        s.frame_set(f)
        native['handlers']()
        r.filepath=str(root.parent/f'sample-{i:02}.png')
        need(bpy.ops.render.render(write_still=True)=={'FINISHED'},'render')
    (root/'metrics.json').write_text(json.dumps(info,indent=2))
    print('PASS',info)


def pixiv(stage):
    adapter=runpy.run_path(str(HERE/'salsa.py'))
    qc=runpy.run_path(str(HERE/'qc.py'))
    improved=cfg['scene']==qc['ARCHIVE']
    if improved:
        extension=runpy.run_path(str(HERE/'qc_stage.py'))
    valid_template=template in ('T02','T03') if improved else template=='T01'
    need(stage in ('build','verify') and valid_template and bpy.app.version==(4,3,2)
         and not bpy.context.preferences.filepaths.use_scripts_auto_execute,'Pixiv runtime')
    native['handlers']()
    build_mode=stage=='build'
    src='Salsa-QC.blend' if improved else 'Salsa.blend'
    path=root/(src if build_mode else 'Scene.blend')
    if build_mode:
        need(hashlib.sha256(path.read_bytes()).hexdigest()==(qc['BLEND'] if improved else adapter['SCENE']),'Salsa source')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    native['handlers']()
    s=bpy.context.scene
    textures=adapter['audit'](s,not build_mode,template if improved and not build_mode else None,
                              cfg['action'] if improved and not build_mode else None)
    record=root.parent/'textures.json'
    if build_mode:
        record.write_text(json.dumps(textures))
        s.frame_set(1)
        r=s.render
        r.resolution_x,r.resolution_y,r.resolution_percentage=216,384,100
        r.use_sequencer=r.use_compositing=False
        r.image_settings.file_format='PNG'
        r.filepath='//frames/'
        if improved:
            action=root/cfg['motion']
            extension['motion'](s,json.loads(action.read_bytes()),cfg['action'])
            need(extension['channel_digest'](s,cfg['action'])==qc['sha'](action.read_bytes()),'action digest')
            if template=='T02':
                extension['senja'](s)
            else:
                extension['graphics'](s,qc['cues'](root/'music.wav')['frames'])
            s.frame_set(1)
        strip=s.sequence_editor.sequences.new_sound('Music','//music.wav',1,1)
        strip.sound.filepath='//music.wav'
        strip.sound.pack()
        need(bpy.ops.wm.save_as_mainfile(filepath=str(root.parent/'package/Scene.blend'),
             relative_remap=False,compress=True)=={'FINISHED'},'Salsa save')
        return
    need(textures==json.loads(record.read_bytes()),'texture bytes')
    if improved:
        info=extension['measure'](s,adapter,template,cfg['action'])
        need(info['motion_sha256']==qc['sha']((root.parent/'base'/cfg['motion']).read_bytes()),
             'reopened channels')
    else:
        info=adapter['measure'](s)
    s.frame_set(1)
    frames=list(range(3,120,10))
    info.update(template=template,blender=bpy.app.version_string,device='CPU',fps=30,
                action=cfg['action'],character=cfg['character'],textures=textures,
                preview_frames=frames,preview_fps=3,paths=bpy.utils.blend_paths(),
                packed_audio=True,audio=sound(s))
    preview(s,info,frames)


if __name__=='__main__':
    if cfg['character']=='Riffat.Pixiv':
        pixiv(sys.argv[-1])
    else:
        {'build':build,'verify':verify}[sys.argv[-1]]()
