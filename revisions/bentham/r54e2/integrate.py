"""Blender entry point. Always apply locked motion once to a clean REC-05 scene."""
import sys,json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from apply_bounce import apply,s,b,np,mesh_at,actor
from materials import style

def install(tag):
    if tag not in ('Base','V1','V2','V3'):raise ValueError('Unknown look')
    manifest=here/'SHA256SUMS.txt'
    for line in manifest.read_text().splitlines():
        sha,p=line.split('  ',1)
        if hashlib.sha256((here/p).read_bytes()).hexdigest()!=sha:raise ValueError(p)
    apply(here,'G30')
    if tag!='Base':style(tag)
    assert s['Vertical Bounce']==3 and s['D4']=='G'
    assert (s.render.resolution_x,s.render.resolution_y)==(1080,1920)
    assert s.render.fps==30 and s.frame_end==575
    s['E2 review']=tag
    s['Graphics']='MG-B • external composite'
    s.render.film_transparent=True
    s.objects['D2 • Open'].visible_camera=False
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.color_depth='16'
    s.render.use_sequencer=False
    s.frame_set(1)
    b.context.view_layer.update()

if __name__=='__main__':install(sys.argv[sys.argv.index('--')+1])
