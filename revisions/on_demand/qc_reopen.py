"""Independent checks on a digest-restored package. No render or file edits."""
import bpy
import json
from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
native=runpy.run_path(str(here.parent/'scene_runner/native_t03/audit.py'))
qc=runpy.run_path(str(here/'qc_stage.py'))
adapter=runpy.run_path(str(here/'salsa.py'))
need=qc['need']
folder=Path.cwd()
need(not bpy.context.preferences.filepaths.use_scripts_auto_execute,'autoexec')
native['handlers']()
bpy.ops.wm.open_mainfile(filepath=str(folder/'Scene.blend'),load_ui=False,use_scripts=False)
native['handlers']()
s=bpy.context.scene
info=json.loads((folder/'metrics.json').read_bytes())
template=info['template']
job=json.loads((folder/'job.json').read_bytes())
need(job['action']==info['action'] and job['action'] in (qc['qc']['ACTION'],qc['qc']['NORMALIZED']),
     'declared action')
need(adapter['audit'](s,True,template,job['action'])==info['textures'],'texture identity')
need(qc['channel_digest'](s,job['action'])==info['motion_sha256'],'motion identity')
sound,=bpy.data.sounds
need(sound.packed_file.data==(folder/'music.wav').read_bytes(),'WAV identity')
need(qc['stage_check'](s,template)==info['cue_check'],'timing')
print('RESTORED',template,len(info['textures']),'textures',info['motion_sha256'])


def reject(obj,attr,value,reason):
    old=getattr(obj,attr)
    try:
        setattr(obj,attr,value)
        qc['stage_check'](s,template)
    except ValueError as e:
        need(str(e)==reason,'wrong error')
        print('REJECT',reason)
    else:
        raise RuntimeError(reason)
    finally:
        setattr(obj,attr,old)


if template=='T03':
    reject(s.node_tree.nodes[2],'mute',True,'graphics nodes')
    reject(s.timeline_markers[0],'frame',1,'cue markers')
    reject(s.objects['Pulse'],'hide_render',True,'stage objects')
else:
    reject(s.objects['Senja'],'hide_render',True,'stage objects')
need(qc['stage_check'](s,template)==info['cue_check'],'restored stage')
