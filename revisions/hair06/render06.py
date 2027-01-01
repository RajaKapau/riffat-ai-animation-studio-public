"""Cycles CPU review with invariant camera settings and a moving key light."""
import sys
import time
import math
import resource
import json
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from scene04 import load,orient,render


def produce(root,key,tasks):
    cfg=json.loads((root/'mapping.json').read_text())
    plan=json.loads((root/'plan.json').read_text())
    s,obj=load(root/(key+'.blend'),cfg)
    folder=root/key
    folder.mkdir(exist_ok=True)
    for task in tasks:
        if task in ('ref','macro','probe'):
            cfg['views_render']=plan[task]
            cfg['spp']={'ref':9,'macro':10,'probe':8}[task]
            render(s,cfg,root,key,'still')
    cfg['views_render']=[]
    render(s,cfg,root,key,'still')
    cam=s.camera
    cam.data.type='ORTHO'
    cam.data.sensor_fit='VERTICAL'
    cam.data.shift_x=cam.data.shift_y=0
    def shot(name,a,e,center,span,w,h,spp):
        cam.location=Vector(center)+orient(cam,a,e)*5
        cam.data.ortho_scale=span
        s.render.resolution_x=w
        s.render.resolution_y=h
        s.cycles.samples=spp
        s.render.filepath=str(folder/(name+'.png'))
        start,cpu=time.monotonic(),time.process_time()
        bpy.ops.render.render(write_still=True)
        stats=dict(name=name,wall=time.monotonic()-start,cpu=time.process_time()-cpu,
                   rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,spp=spp)
        (folder/(name+'.stats')).write_text(json.dumps(stats))
    if 'detail' in tasks:
        for row in plan['detail']:
            shot(*row)
    if 'sweep' in tasks:
        p=plan['sweep']
        sun=s.objects[p['sun']]
        for i in range(p['n']):
            t=i/(p['n']-1)
            sun.rotation_euler.z=math.radians(-65+130*t)
            shot('move%02d'%i,17-34*t,1.5,p['center'],p['span'],p['w'],p['h'],p['spp'])


if __name__=='__main__':
    produce(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
