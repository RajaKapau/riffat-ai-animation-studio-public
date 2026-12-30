"""Single-device R6.1 path for packed Blender 5.2.6 scenes. No provider calls."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from performance import pin_backend, select_gpu
from sequence import accept, encode, missing, png, require, sha, verify_video

ROOT = Path(__file__).resolve().parents[1]


def check_scene(b,cfg):
    b.ops.wm.read_factory_settings(use_empty=True)
    b.context.preferences.filepaths.use_scripts_auto_execute = False
    b.ops.wm.open_mainfile(filepath=str(ROOT/'Scene.blend'),use_scripts=False,load_ui=False)
    s = b.context.scene
    r = s.render
    require(b.app.version==(5,2,6) and s['release']=='Gratia P2.R5','Wrong release')
    require((r.engine,s.frame_start,s.frame_end,r.fps,r.fps_base)==('CYCLES',0,239,30,1),'Timeline')
    require((r.resolution_x,r.resolution_y,r.resolution_percentage)==(1080,1920,100),'Resolution')
    require((s['Size'],s['Shape'],s['Elastic'],s['Bounce'])==(1.5,6,15,'OFF'),'Character lock')
    require(s.camera.name=='NY67 | 9x16' and s.compositing_node_group and not r.use_sequencer,'Camera or compositor')
    require(s.objects['Gratia'].data.shape_keys.animation_data.action.name.startswith('R4'),'Bake')
    for name in ['Numbers','Cinzel Bold | 7 | ivory','Cinzel Bold | 202 | ivory',
                 'Royal | proscenium','Clock | North star','Orrery | orbit 1']:
        require(name in s.objects,'Missing '+name)
    require(not b.utils.blend_paths(absolute=False,packed=False),'External path')
    require(all(i.source!='SEQUENCE' and (i.source!='FILE' or i.packed_file) for i in b.data.images),'Unpacked image')
    for k,v in cfg['cycles'].items():
        require(abs(getattr(s.cycles,k)-v)<1.e-5 if isinstance(v,float) else getattr(s.cycles,k)==v,k)
    r.use_persistent_data = cfg['persistent']
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.use_file_extension = True
    s.cycles.denoising_use_gpu = False
    s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    s.view_layers[0].cycles.use_denoising = True
    print('Packed scene OK',b.app.version_string,len(b.data.images),'images',len(s.objects),'objects')
    return s


def render(b,s,f,dest):
    s.frame_set(f)
    s.render.filepath = str(dest)
    if dest.exists():
        dest.unlink()
    require('FINISHED' in b.ops.render.render(write_still=True),'Cycles failed')
    require(dest.is_file(),'No output')


def smoke(b,s):
    path = ROOT/'smoke.png'
    c,r = s.cycles,s.render
    old = r.resolution_percentage,c.samples,c.adaptive_min_samples
    try:
        r.resolution_percentage,c.samples,c.adaptive_min_samples = 10,2,1
        render(b,s,150,path)
        require(png(path,(108,192)),'Smoke frame failed')
    finally:
        r.resolution_percentage,c.samples,c.adaptive_min_samples = old


def choose(b,s,backends):
    prefs = b.context.preferences.addons['cycles'].preferences
    for backend in backends:
        try:
            engine,name = select_gpu(prefs,s.cycles,[backend])
            print(engine,name,'testing F150')
            smoke(b,s)
            return engine,prefs
        except (RuntimeError,ValueError) as exc:
            print(backend,'unavailable or smoke failed:',exc)
    raise RuntimeError('No working GPU for this sequence. Check NVIDIA driver and GPU visibility.')


def telemetry():
    try:
        return subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu',
                                        '--format=csv,noheader,nounits'],text=True,timeout=3).strip()
    except (OSError,subprocess.SubprocessError):
        return None


def main(mode):
    cfg = json.loads((ROOT/'Render-Profiles.json').read_text())
    key = sha(ROOT/'SHA256SUMS.txt')
    size = cfg['width'],cfg['height']
    n,fps = cfg['frames'],cfg['fps']
    require((size,n,fps,cfg['first'],cfg['audio'])==((1080,1920),240,30,0,None),'Wrong preset')
    require(shutil.which('ffprobe') and shutil.which('ffmpeg'),'Missing FFmpeg')
    enc = subprocess.check_output(['ffmpeg','-hide_banner','-encoders'],stderr=subprocess.STDOUT,text=True)
    require('libx264' in enc,'FFmpeg lacks libx264')
    if mode=='--verify':
        out = ROOT/'Final.mp4'
        require(out.with_suffix('.mp4.sha256').read_text().split()==[sha(out),out.name],'Video checksum')
        verify_video(out,size,n,fps)
        print('Final.mp4 OK')
        return
    import bpy as b
    s = check_scene(b,cfg)
    if mode=='--check':
        return
    if mode=='--smoke-cpu':
        s.cycles.device = 'CPU'
        smoke(b,s)
        print('CPU smoke only OK')
        return
    require(mode=='render','Unknown mode')
    folder = ROOT/'frames'
    folder.mkdir(exist_ok=True)
    pin = folder/'backend.json'
    backends = cfg['backends']
    if pin.exists():
        saved = json.loads(pin.read_text())
        require(saved['key']==key and saved['backend'] in backends,'Different sequence or backend')
        backends = [saved['backend']]
    else:
        require(not any(folder.glob('*.sha256')),'Missing backend record')
    todo = missing(folder,key,size,n)
    print('Frames pending',len(todo),'of',n)
    require(shutil.disk_usage(ROOT).free>2**30+len(todo)*8*2**20,'Insufficient free space')
    if todo:
        engine,prefs = choose(b,s,backends)
        pin_backend(folder,key,engine)
        for f in todo:
            require(s.cycles.device=='GPU' and prefs.has_active_device(),'GPU lost')
            start = time.monotonic()
            temp = folder/'plate.part.png'
            render(b,s,f,temp)
            accept(temp,folder/f'{f:04}.png',size,key)
            event = dict(frame=f,seconds=round(time.monotonic()-start,3),backend=engine,
                         post_frame_MiB_util_pct=telemetry())
            with (folder/'events.jsonl').open('a') as fh:
                fh.write(json.dumps(event)+'\n')
            print(event)
    out = encode(folder,key,size,n,fps,cfg['encode'])
    print('Verified',out,sha(out))


if __name__=='__main__':
    main(sys.argv[1])
