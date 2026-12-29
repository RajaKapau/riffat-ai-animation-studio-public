import bpy,sys,hashlib,json
from pathlib import Path
s=bpy.context.scene
pack=sys.argv[-1]=='pack'
assert s.use_nodes and s.frame_end==120 and not bpy.data.libraries and not bpy.data.texts
strip,=list(s.sequence_editor.sequences_all)
if pack:
    s.sequence_editor.sequences.remove(strip)
    for old in list(bpy.data.sounds):
        if old.users==0: bpy.data.sounds.remove(old)
    strip=s.sequence_editor.sequences.new_sound('Pulse','//pulse.wav',1,1)
    strip.sound.filepath='//pulse.wav'
    bpy.ops.file.pack_all()
    assert strip.sound.packed_file
    s.render.filepath="//frames/"
    bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Kirana-A05-T03-Project.blend'),compress=True)
else:
    sha=lambda b:hashlib.sha256(b).hexdigest()
    snd=strip.sound
    paths=bpy.utils.blend_paths(absolute=False,packed=False)
    assert set(paths)<={'//pulse.wav'}, paths
    assert snd.packed_file and sha(snd.packed_file.data)==sha(Path('pulse.wav').read_bytes())
    assert bpy.ops.sound.mixdown(filepath=str(Path.cwd()/'packed-reopen.wav'),container='WAV',codec='PCM',accuracy=1024)=={'FINISHED'}
    print('PORTABLE',json.dumps(dict(relative_paths=paths,embedded_audio_bytes=snd.packed_file.size,hash=sha(snd.packed_file.data),frame_end=s.frame_end,compositor_nodes=len(s.node_tree.nodes))))
