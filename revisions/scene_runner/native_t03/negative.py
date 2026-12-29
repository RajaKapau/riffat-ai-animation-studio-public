"""In-memory mutations only. Run inside Blender in the verified output folder."""
from pathlib import Path
import runpy
import bpy

audit = runpy.run_path(str(Path(__file__).with_name('audit.py')))
s = audit['load']()
check = audit['check']
check(s)


def reject(reason, fn=check):
    try:
        fn(s)
    except ValueError as exc:
        if str(exc) != reason:
            raise
        print('REJECT',reason)
    else:
        raise RuntimeError('accepted '+reason)


def change(obj, attr, value, reason, fn=check):
    old = getattr(obj,attr)
    setattr(obj,attr,value)
    try:
        reject(reason,fn)
    finally:
        setattr(obj,attr,old)


change(s.render,'fps',24,'configuration')
change(s.render,'use_sequencer',True,'configuration')
change(s.render,'filepath','/tmp/unknown','configuration')
change(s,'camera',None,'camera')
change(s.camera.data,'clip_end',.01,'framing or ground',audit['geometry'])
change(s.node_tree.nodes[2],'mute',True,'compositor')
change(s.sequence_editor.sequences_all[0],'volume',.5,'audio')
change(bpy.data.sounds[0],'filepath','//other.wav','dependencies')
change(s.objects['Kirana.Skin'].modifiers[0],'show_render',False,'rig')
h = bpy.app.handlers.frame_change_post
h.append(check)
try:
    reject('handlers')
finally:
    h.remove(check)
check(s)
print('PASS restored')
