"""Render only stills. Reuse the frozen landmark calibration and HAIR CPU setup."""
import sys
import time
import resource
from pathlib import Path
import bpy
from mathutils import Vector
from recover import read, write
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from scene04 import load, orient, render


def prepare(root,k):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cfg=read(root/'mapping.json')
    scene,obj=load(root/(k+'.blend'),cfg)
    cfg['views_render']=[]
    render(scene,cfg,root,k,'still')
    scene.cycles.denoising_prefilter='ACCURATE'
    scene.render.image_settings.color_depth='8'
    return scene,obj


def neutral(s):
    sun=next(o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.data.energy=1.85
    sun.data.color=(1,1,1)
    sun.data.angle=.32
    bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.44,.44,.44,1)
    bg.inputs['Strength'].default_value=1


def frame(s,root,view,crop,w,h,spp):
    cfg=read(root/'mapping.json')
    cam=s.camera
    if view<0:
        cam.data.type='ORTHO'
        cam.data.sensor_fit='VERTICAL'
        cam.data.ortho_scale=crop[3]
        cam.data.shift_x=cam.data.shift_y=0
        cam.location=Vector(crop[:3])+orient(cam,0,0)*6
    else:
        a,e,x,y,scale,f=read(root/'fit.json')[view]['camera']
        px,py=cfg['views'][view]['principal']
        cx,cy,width=crop
        orient(cam,a,e)
        cam.data.type='PERSP'
        cam.data.sensor_fit='HORIZONTAL'
        cam.data.sensor_width=36
        cam.data.lens=36*f/width
        cam.data.shift_x=(cx-px)/width
        cam.data.shift_y=(py-cy)/width
        offset=Vector((px-x,y-py,f))*cfg['unit']/scale
        cam.location=Vector(cfg['pivot'])+cam.rotation_euler.to_matrix()@offset
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.cycles.samples=spp


def shoot(s,path):
    s.render.filepath=str(path.with_suffix('.png'))
    start,cpu=time.monotonic(),time.process_time()
    bpy.ops.render.render(write_still=True)
    write(path.with_suffix('.json'),dict(wall=time.monotonic()-start,cpu=time.process_time()-cpu,
          rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,spp=s.cycles.samples))


def run(root,k):
    s,obj=prepare(root,k)
    for name,shot in sorted(read(root/'shots.json').items(),key=lambda item:item[0]=='neutral'):
        path=root/k/name
        if path.with_suffix('.json').exists() and path.with_suffix('.png').exists():
            continue
        if name=='neutral':
            neutral(s)
        frame(s,root,*shot)
        shoot(s,path)


if __name__=='__main__':
    for k in sys.argv[2:]:
        run(Path(sys.argv[1]).resolve(),k)
