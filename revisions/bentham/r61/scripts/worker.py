"""Run in Blender 4.3.2. One process per profile, atomic receipts via media.py."""
import bpy as b
from pathlib import Path
import json,sys,time,subprocess
root=Path(b.data.filepath).parent
job=json.loads(Path(sys.argv[-1]).read_text())
folder=Path(job['folder'])
cfg=json.loads((root/'PRODUCTION_CONFIG.json').read_text())
s=b.context.scene
c=s.cycles
def check(ok,msg):
    if not ok:raise RuntimeError(msg)

def device():
    prefs=b.context.preferences.addons['cycles'].preferences
    errors=[]
    for backend in job['devices']:
        try:
            prefs.compute_device_type=backend
            prefs.refresh_devices()
            devices=[d for d in prefs.devices if d.type==backend and 'RTX' in d.name.upper()]
            if len(devices)!=1:raise ValueError('Expose exactly one RTX GPU')
            for d in prefs.devices:d.use=(d.id==devices[0].id and d.type==backend)
            if not devices[0].use:raise ValueError('device inactive')
            c.device='GPU'
            return backend,devices[0].name
        except (TypeError,ValueError,RuntimeError) as exc:errors.append(str(exc))
    raise RuntimeError('No RTX backend. '+str(errors))

def log(**kw):
    with (folder/'events.jsonl').open('a') as f:
        f.write(json.dumps(dict(time=time.time(),**kw))+'\n')
    print('R61',kw,flush=True)

check(b.app.version==(4,3,2) and s.render.engine=='CYCLES','Blender/Cycles')
check((s['E2'],s['D41'],s['D4'],s['Graphics'],s['Vertical Bounce'])==('V3','G30','G','MG-B',3),'lock')
check((s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,cfg['frames'],cfg['fps'],1),'timing')
check(s.render.film_transparent and s.render.use_compositing and s.use_nodes and not s.render.use_sequencer,'passes')
check(s['Bounce']==4 and s['Vertical Bounce']==3,'G30 driver base')
check(len(b.data.images)==27 and len(s.objects['Bentham_mesh'].data.materials)==15,'materials')
for p in b.utils.blend_paths():
    path=(root/p[2:]).resolve()
    check(p.startswith('//') and path.is_relative_to(root) and path.is_file(),p)
check(all(getattr(c,k)==v for k,v in cfg['paths'].items()),'bounce')
check((s.render.resolution_x,s.render.resolution_y)==(cfg['width'],cfg['height']),'resolution')
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='16'
s.render.use_file_extension=True
s.render.use_persistent_data=True
p=json.loads((root/'presets/profiles.json').read_text())[job['profile']]
c.samples=p['samples']
c.adaptive_min_samples=p['minimum']
c.adaptive_threshold=p['threshold']
c.use_adaptive_sampling=True
if job['cpu']:
    backend,name='CPU','limited smoke'
    c.device='CPU'
    c.use_denoising=False
    c.use_adaptive_sampling=False
    c.samples=2
    s.render.resolution_percentage=20
    check(job['ids'] in ([],[351]),'CPU limited to F351')
else:
    backend,name=device()
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.denoising_use_gpu=False
    s.view_layers[0].cycles.use_denoising=True
log(event='ready',backend=backend,name=name,samples=c.samples,init_s=time.time()-job['start'])
for i in job['ids']:
    plate=folder/'plate.tmp.png'
    dest=folder/f'{i:04}.png'
    log(event='start',frame=i)
    t=time.monotonic()
    s.frame_set(i)
    s.render.filepath=str(plate)
    check('FINISHED' in b.ops.render.render(write_still=True),'Cycles F%d'%i)
    t1=time.monotonic()
    subprocess.run([job['python'],root/'scripts/media.py',plate,dest,str(i),*map(str,job['size']),job['key']],check=True)
    log(event='frame',frame=i,cycles_s=t1-t,compose_s=time.monotonic()-t1,total_s=time.monotonic()-t)
log(event='finished')
