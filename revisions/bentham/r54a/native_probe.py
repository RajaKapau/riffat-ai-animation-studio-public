"""Blender 4.3.2 in memory. Synthetic cards, no production scene, no GPU."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector


def probe():
    assert not bpy.data.filepath, "Run in a clean factory session"
    scene = bpy.data.scenes.new("Lab")
    bpy.context.window.scene = scene
    scene.camera = bpy.data.objects.new("Probe", bpy.data.cameras.new("Probe"))
    scene.collection.objects.link(scene.camera)
    r = scene.render
    r.engine = 'CYCLES'
    scene.cycles.device = r.compositor_device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Standard'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 90, 160, 100
    r.image_settings.file_format = 'PNG'
    r.fps = 30
    seq = scene.sequence_editor_create().sequences
    result = dict(blender=bpy.app.version_string, compositor=r.compositor_device,
                  size=[90, 160], fps=r.fps, wipe={})

    def color(name, channel, rgb):
        strip = seq.new_effect(name, 'COLOR', channel, 1, frame_end=13)
        strip.color = rgb
        return strip

    a = color("red", 1, (1, 0, 0))
    b = color("blue", 2, (0, 0, 1))
    wipe = seq.new_effect("bridge", 'WIPE', 3, 1, frame_end=13, seq1=a, seq2=b)
    wipe.blur_width = 0
    wipe.direction = 'IN'

    def card(f):
        scene.frame_set(f)
        bpy.ops.render.render(write_still=True, scene=scene.name)
        image = bpy.data.images.load(r.filepath, check_existing=False)
        rgb = np.array(image.pixels[:]).reshape(160, 90, 4)[:, :, :3]
        bpy.data.images.remove(image)
        assert (rgb.max(axis=2) > .3).mean() > .99
        return rgb

    with TemporaryDirectory() as tmp:
        r.filepath = str(Path(tmp) / 'card.png')
        for name in ['SINGLE', 'DOUBLE', 'IRIS']:
            wipe.transition_type = name
            values = []
            for f in [1, 4, 7, 10, 12]:
                im = card(f)
                mask = im[:, :, 2] > im[:, :, 0]
                values.append(round(float(mask.mean()), 4))
                if f == 7:
                    mid = dict(center_column=[int(i) for i in mask[[8, 45, 80, 114, 151],45]],
                               center_row=[int(i) for i in mask[80,[5, 25, 45, 65, 85]]])
            result['wipe'][name] = dict(blue_at_1_4_7_10_12=values, **mid)
            assert values[0] < .05 and values[-1] > .8 and all(np.diff(values) > 0)
        # The strip can remain partly visible at its exclusive end. Cover explicitly.
        r.use_sequencer = False
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        box = tree.nodes.new("CompositorNodeBoxMask")
        box.mask_width = .62
        box.mask_height = .48
        box.rotation = .24
        box.x = .35
        box.y = .5
        mix = tree.nodes.new("CompositorNodeMixRGB")
        mix.inputs[1].default_value = (1, 0, 0, 1)
        mix.inputs[2].default_value = (0, 0, 1, 1)
        tree.links.new(box.outputs[0], mix.inputs[0])
        tree.links.new(mix.outputs[0], tree.nodes.new("CompositorNodeComposite").inputs[0])
        positions = []
        for x in [.35, .65, .35]:
            box.x = x
            im = card(7)
            yx = np.argwhere(im[:, :, 2] > im[:, :, 0])
            positions.append(round(float(yx[:, 1].mean()), 2))
        assert positions[0] == positions[-1] and positions[1] > positions[0] + 20
        result['box_centroid_x_pixels'] = positions

    charm, target = [bpy.data.objects.new(k, None) for k in ['charm', 'goal']]
    for obj in (charm, target):
        scene.collection.objects.link(obj)
    aim = charm.constraints.new('DAMPED_TRACK')
    aim.target = target
    aim.track_axis = 'TRACK_Y'
    result['alignment'] = []
    for pos in [(0, 1, 0), (1, 0, 0), (1, 1, -1)]:
        target.location = pos
        bpy.context.view_layer.update()
        axis = charm.matrix_world.to_3x3() @ Vector((0,1,0))
        alignment = axis.dot(Vector(pos).normalized())
        assert alignment > .99999
        result['alignment'].append(round(alignment, 5))
    return result


if __name__ == '__main__':
    evidence = Path(sys.argv[sys.argv.index('--') + 1])
    evidence.write_text(json.dumps(probe(), indent=2) + '\n')
