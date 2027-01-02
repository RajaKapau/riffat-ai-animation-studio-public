"""Render matched CPU plates in a new workspace. Source frame 0 = Blender frame 1."""
from pathlib import Path
import sys,json,time,resource

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hair07'))
from scene import bpy,camera,opening,bake


def view(f):
    if f<30:
        return 0,0,(0,-.01,1.704),.415
    if f<47:
        return 68,2,(.035,.02,1.702),.465
    if f<72:
        return 137,3,(.0,.135,1.636),.685
    return 168,3,(0,.203,1.451),1.05


def plates(root,key):
    s,_,_,_=opening(root,key)
    r=s.render
    r.engine='CYCLES'
    r.threads_mode='FIXED'
    r.threads=4
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    r.use_persistent_data=True
    r.resolution_x=320
    r.resolution_y=384
    r.resolution_percentage=100
    c=s.cycles
    c.device='CPU'
    c.samples=2
    c.seed=71
    c.use_adaptive_sampling=False
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_use_gpu=False
    c.denoising_prefilter='FAST'
    folder=root/key
    folder.mkdir(exist_ok=True)
    for f in range(121):
        dst=folder/f'{f:03}.png'
        if dst.exists() and dst.with_suffix('.json').exists():
            continue
        start,cpu=time.monotonic(),time.process_time()
        s.frame_set(f+1)
        camera(s.camera,*view(f))
        r.filepath=str(dst)
        bpy.ops.render.render(write_still=True)
        stats=dict(wall=time.monotonic()-start,cpu=time.process_time()-cpu,
                   rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        dst.with_suffix('.json').write_text(json.dumps(stats))


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    key=sys.argv[2]
    if 'bake' in sys.argv[3:]:
        if key not in ('C1','C2','C3'):
            raise ValueError('immutable source')
        bake(root,key)
    if 'render' in sys.argv[3:]:
        plates(root,key)
