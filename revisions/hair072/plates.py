"""Locked CPU camera cuts, with a second view of the first reversal."""
from pathlib import Path
import sys,time,json,resource
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair071'))
from preview import view,bpy,camera,opening,bake


def render(root,key):
    scene,*_=opening(root/'play',key)
    r,c=scene.render,scene.cycles
    r.engine='CYCLES'
    r.threads_mode='FIXED'
    r.threads=4
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    r.use_persistent_data=True
    r.resolution_x,r.resolution_y,r.resolution_percentage=320,384,100
    c.device='CPU'
    c.samples=2
    c.seed=71
    c.use_adaptive_sampling=False
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_use_gpu=False
    c.denoising_prefilter='FAST'
    for group,frames in [('wide',range(17,47)),('natural',range(121,151)),('main',range(121))]:
        if group=='main' and key in ('A','C3'):
            continue
        folder=(root if group=='main' else root/group)/key
        folder.mkdir(exist_ok=True,parents=True)
        r.resolution_x=448 if group=='wide' else 320
        for f in frames:
            dst=folder/f'{f:03}.png'
            if dst.exists() and dst.with_suffix('.json').exists():
                continue
            start,cpu=time.monotonic(),time.process_time()
            scene.frame_set(f+1)
            pose={'main':view(f),'wide':(168,3,(0,.203,1.451),1.05),
                  'natural':(18,1,(0,0,1.695),.425)}[group]
            camera(scene.camera,*pose)
            r.filepath=str(dst)
            bpy.ops.render.render(write_still=True)
            dst.with_suffix('.json').write_text(json.dumps(dict(wall=time.monotonic()-start,
                cpu=time.process_time()-cpu,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)))


if __name__=='__main__':
    root=Path(sys.argv[1])
    for key in sys.argv[2:]:
        if not (root/'play'/(key+'.blend')).exists():
            bake(root/'play',key,markers=[(122,'NewYear67 • separate clip')])
        render(root,key)
