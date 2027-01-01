"""Matched CPU studio views. Clay overrides are temporary and never saved."""
import json
import math
from pathlib import Path
import sys
import time
import resource
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from scene04 import load, orient, render

def studio(root,key,mode):
    cfg=json.loads((root/'mapping.json').read_text())
    doc=json.loads((root/'design.json').read_text())
    s,_=load(root/(key+'.blend'),cfg)
    folder=root/key
    folder.mkdir(exist_ok=True)
    if mode=='turn':
        render(s,cfg,root,key,'turn')
        return
    cfg['views_render']=[r for r in cfg['views_render'] if r[0] in doc['reference_shots']
                         and not (folder/(r[0]+'.stats')).exists()]
    if mode!='clay':
        render(s,cfg,root,key,'still')
    cam=s.camera
    r=s.render
    r.engine='CYCLES'
    s.cycles.device='CPU'
    r.threads_mode='FIXED'
    r.threads=4
    s.cycles.seed=53
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=False
    s.cycles.denoising_prefilter='FAST'
    r.use_persistent_data=True
    r.resolution_percentage=100
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    cam.data.type='ORTHO'
    cam.data.sensor_fit='VERTICAL'
    cam.data.shift_x=cam.data.shift_y=0
    for group in ('detail','clay'):
        if mode not in (group,'all'):
            continue
        if group=='clay':
            # Soft ambient fill reveals the shadow-side silhouettes in clay only.
            world=bpy.data.worlds.new('Neutral studio')
            world.use_nodes=True
            sky=world.node_tree.nodes.get('Background')
            sky.inputs['Color'].default_value=(1.,1.,1.,1.)
            sky.inputs['Strength'].default_value=.72
            s.world=world
            mat=bpy.data.materials.new('Neutral geometry')
            mat.use_nodes=True
            shader=mat.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Base Color'].default_value=(.48,.48,.48,1)
            shader.inputs['Roughness'].default_value=.67
            s.view_layers[0].material_override=mat
        for name,a,e,center,span,w,h,spp in doc[group]:
            cam.location=Vector(center)+orient(cam,a,e)*5
            cam.data.ortho_scale=span
            r.resolution_x=w
            r.resolution_y=h
            s.cycles.samples=spp
            r.filepath=str(folder/(name+'.png'))
            start,cpu=time.monotonic(),time.process_time()
            bpy.ops.render.render(write_still=True)
            stats=dict(name=name,wall=time.monotonic()-start,cpu=time.process_time()-cpu,
                       rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,spp=spp)
            (folder/(name+'.stats')).write_text(json.dumps(stats))

if __name__=='__main__':
    studio(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3])
