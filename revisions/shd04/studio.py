"""Re-use the calibrated camera, transparent film and CPU settings of SHD-02."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shd02'))
from plates import prepare,frame,shoot,read,write,Vector
import bpy


def key_light(scene,obj,xyz):
    sun,=[o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN']
    direction=Vector(xyz).normalized()
    sun.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    # Historical SP materials read a direction attribute. Update the preview in memory only.
    attr=obj.data.attributes['SP_LightDir']
    attr.data.foreach_set('vector',list(direction)*len(attr.data))
    obj.data.update()
    bpy.context.view_layer.update()
    assert sun.matrix_world.to_3x3().col[2].dot(direction)>.9999


def plates(root,variant,subset):
    s,o=prepare(root,variant)
    shots=read(root/'head.json')['shots']
    for name,shot in shots.items():
        if name not in subset:
            continue
        path=root/variant/name
        if path.with_suffix('.json').exists() and path.with_suffix('.png').exists():
            continue
        if shot.get('sun'):
            key_light(s,o,shot['sun'])
        frame(s,root,*shot['camera'])
        shoot(s,path)


if __name__=='__main__':
    plates(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
