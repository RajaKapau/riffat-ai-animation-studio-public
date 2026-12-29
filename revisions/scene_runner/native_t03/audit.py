"""Blender 4.3.2 worker for the pinned private snapshot only."""
import hashlib
import json
import math
from pathlib import Path
import wave

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

BASE = Path.cwd()
PROJECT = BASE/'Kirana-A05-T03-Project.blend'
AUDIO = BASE/'pulse.wav'
HANDLERS = {
    '_extension_repos_files_clear': ('bl_pkg', 'extenion_repos_files_clear'),
    '_extension_repos_sync': ('bl_pkg', 'extenion_repos_sync'),
    '_extension_repos_update_post': ('bl_pkg', 'monkeypatch_extenions_repos_update_post'),
    '_extension_repos_update_pre': ('bl_pkg', 'monkeypatch_extensions_repos_update_pre'),
    'load_post': ('pose_library.gui', '_on_blendfile_load_post'),
    'load_pre': ('pose_library.gui', '_on_blendfile_load_pre'),
    'translation_update_post': ('bl_ui', 'translation_update'),
    'version_update': ('cycles.version_update', 'do_versions'),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def handlers():
    h = bpy.app.handlers
    for key in dir(h):
        values = getattr(h,key)
        if isinstance(values,list) and values:
            need([(f.__module__,f.__name__) for f in values] == [HANDLERS.get(key)], 'handlers')


def load():
    need(bpy.app.version == (4,3,2) and bpy.app.background and
         not bpy.context.preferences.filepaths.use_scripts_auto_execute, 'runtime')
    handlers()
    for p,digest in [(PROJECT,'58ca3df7a012e13474ebeb7ae25127b659e5a3e1fc0b2bbe04c1b94d4e590586'),
                     (AUDIO,'0c80d2cacf62f31ab77239882abc6ae9566c60374cf8baae2c92b13bbb15430d')]:
        need(not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest() == digest,'staged bytes')
    bpy.ops.wm.open_mainfile(filepath=str(PROJECT),load_ui=False,use_scripts=False)
    return bpy.context.scene


def check(s):
    handlers()
    d, r = bpy.data, s.render
    need(len(d.scenes)==1 and len(s.view_layers)==1 and not any((
        d.texts,d.libraries,d.images,d.cache_files,d.movieclips,d.volumes,d.pointclouds,
        d.node_groups,s.rigidbody_world)) and bpy.utils.blend_paths(packed=True) == ['//pulse.wav']*2
        and bpy.utils.blend_paths() == ['//pulse.wav'], 'dependencies')
    for block in d.user_map():
        a = getattr(block,'animation_data',None)
        need(not a or not (a.drivers or a.nla_tracks), 'drivers or NLA')
    need((s.frame_start,s.frame_end,s.frame_step,r.fps,r.fps_base,r.frame_map_old,
          r.frame_map_new,r.resolution_x,r.resolution_y,r.resolution_percentage,
          r.pixel_aspect_x,r.pixel_aspect_y,r.engine,s.cycles.device,s.cycles.samples,
          r.image_settings.file_format,r.filepath) ==
         (1,120,1,30,1,100,100,216,384,100,1,1,'CYCLES','CPU',6,'PNG','//frames/')
         and not (r.use_border or r.use_motion_blur or r.use_sequencer or r.use_multiview)
         and r.use_compositing and s.use_nodes, 'configuration')
    chain = ['R_LAYERS','HUE_SAT','GLARE','COMPOSITE']
    tree = s.node_tree
    need([n.type for n in tree.nodes] == chain and all(not n.mute for n in tree.nodes)
         and [(l.from_node.type,l.to_node.type,l.from_socket.name,l.to_socket.name)
              for l in tree.links] == [(a,b,'Image','Image') for a,b in zip(chain,chain[1:])]
         and tree.nodes[2].glare_type=='FOG_GLOW' and tree.nodes[2].size==6
         and abs(tree.nodes[2].threshold-1.4)<1e-5 and abs(tree.nodes[2].mix+.86)<1e-5
         and abs(tree.nodes[1].inputs['Saturation'].default_value-1.09)<1e-5,'compositor')
    need(s.sequence_editor and len(s.sequence_editor.sequences_all)==len(d.sounds)==1,'VSE')
    strip = s.sequence_editor.sequences_all[0]
    need(strip.type=='SOUND' and strip.sound==d.sounds[0] and strip.name=='Pulse'
         and (strip.frame_start,strip.frame_final_start,strip.frame_final_end,strip.channel,
              strip.volume,strip.pan,strip.mute)==(1,1,121,1,1,0,False)
         and strip.sound.filepath=='//pulse.wav' and strip.sound.packed_file
         and strip.sound.packed_file.data == AUDIO.read_bytes(), 'audio')
    need(s.camera and s.camera.name=='Portrait' and s.camera.data.type=='ORTHO'
         and all(not m.camera for m in s.timeline_markers), 'camera')
    skin, rig = s.objects['Kirana.Skin'], s.objects['T01.Kirana']
    expected = dict(Blush=4,Mint=4,Cylinder=256,Sweep=4,Pulse=8)
    expected.update({'Pulse.%03d'%i:8 for i in range(1,10)})
    expected.update({'Sweep.001':4,'Kirana.Skin':3500})
    need(len(d.objects)==len(s.objects)==20 and
         {o.name:len(o.data.vertices) for o in d.objects if o.type=='MESH'}==expected and
         {o.name:o.type for o in d.objects if o.type!='MESH'}==
         {'Contact':'EMPTY','Sun':'LIGHT','Portrait':'CAMERA','T01.Kirana':'ARMATURE'},'inventory')
    for o in d.objects:
        need(not (o.constraints or o.particle_systems or o.rigid_body or o.soft_body)
             and o.instance_type=='NONE' and len(o.modifiers)==int(o==skin),'modifiers')
    mod = skin.modifiers[0]
    need(mod.type=='ARMATURE' and mod.object==rig and mod.show_render and mod.show_viewport
         and mod.use_vertex_groups and not mod.vertex_group and not skin.hide_render
         and skin.visible_get() and skin.visible_camera and len(skin.data.polygons)==3000
         and len(rig.data.bones)==31 and not any(b.constraints for b in rig.pose.bones)
         and rig.animation_data.action.name=='T01.KiranaAction'
         and len(rig.animation_data.action.fcurves)==127, 'rig')
    for v in skin.data.vertices:
        need(abs(sum(g.weight for g in v.groups)-1)<.001 and all(
            0<=g.weight<=1 and rig.data.bones[skin.vertex_groups[g.group].name].use_deform
            for g in v.groups), 'weights')


def geometry(s):
    margins, ground = [], []
    for f in range(1,121):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        cam = s.camera.evaluated_get(dg)
        obj = s.objects['Kirana.Skin'].evaluated_get(dg)
        need(len(obj.data.vertices)==3500,'topology')
        margin = 1
        low = math.inf
        for v in obj.data.vertices:
            p = obj.matrix_world @ v.co
            x,y,z = world_to_camera_view(s,cam,p)
            need(all(map(math.isfinite,(*p,x,y,z))) and cam.data.clip_start<z<cam.data.clip_end
                 and .05<=x<=.95 and .05<=y<=.95 and p.z>=-1e-5,'framing or ground')
            margin = min(margin,x,y,1-x,1-y)
            low = min(low,p.z)
        margins.append(margin)
        ground.append(low)
    return dict(vertices=3500,frames=120,min_margin=min(margins),
                worst_frame=margins.index(min(margins))+1,min_ground=min(ground))


def main():
    s = load()
    check(s)
    metrics = geometry(s)
    s.frame_set(1)
    check(s)
    mix = BASE/'raw.wav'
    need(bpy.ops.sound.mixdown(filepath=str(mix),container='WAV',codec='PCM',format='S16',
                               accuracy=1024)=={'FINISHED'},'mixdown')
    with wave.open(str(mix)) as w:
        print('MIX',w.getparams(),flush=True)
        need(w.getparams()[:4]==(2,2,48000,192512),'mix format')
        pcm = w.readframes(192000)
        need(w.readframes(512)==bytes(2048),'nonzero mix padding')
        samples = np.frombuffer(pcm,'<i2').reshape(-1,2).astype(float)
    with wave.open(str(BASE/'mix.wav'),'wb') as clean:
        clean.setparams((2,2,48000,192000,'NONE','not compressed'))
        clean.writeframes(pcm)
    with wave.open(str(AUDIO)) as w:
        source = np.frombuffer(w.readframes(192000),'<i2')
    corr = min(float(np.corrcoef(source,ch)[0,1]) for ch in samples.T)
    peak = float(np.abs(samples).max())
    need(.999<corr<=1 and 1000<peak<32768,'mix identity')
    metrics.update(silent_padding_removed=512,correlation=corr,peak=peak,samples=192000,rate=48000,channels=2,
                   blender=bpy.app.version_string,device=s.cycles.device,fps=s.render.fps)
    for frame in (4,63,120):
        s.frame_set(frame)
        handlers()
        s.render.filepath=str(BASE/f'{frame}.png')
        need(bpy.ops.render.render(write_still=True)=={'FINISHED'},'render')
    (BASE/'metrics.json').write_text(json.dumps(metrics,indent=2))
    print('PASS',metrics)


if __name__=='__main__':
    main()
