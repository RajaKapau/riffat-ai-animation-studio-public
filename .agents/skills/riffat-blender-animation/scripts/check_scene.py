"""Sample evaluated character meshes after relocation. See README for limits."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

scene = bpy.context.scene
args = sys.argv[sys.argv.index("--") + 1:]
if not args or not scene.camera or not bpy.data.filepath:
    raise ValueError("Open a saved scene with camera and specify character mesh names")
root = Path(bpy.data.filepath).parent.resolve()
for path in bpy.utils.blend_paths(packed=False, absolute=False):
    target = Path(bpy.path.abspath(path)).resolve()
    if not path.startswith("//") or not target.is_relative_to(root) or not target.exists():
        raise ValueError(f"Check dependency or packed alias manually: {path}")

meshes = [scene.objects[name] for name in args]
render = scene.render
frames = sorted(set(np.linspace(scene.frame_start, scene.frame_end, 7).round().astype(int).tolist()))
first = {}
rows = []
start = scene.frame_current
try:
    for frame in frames + frames[:1]:
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        cam = scene.camera.evaluated_get(graph)
        if cam.data.type not in {"ORTHO", "PERSP"}:
            raise ValueError("Custom camera projection requires manual QC")
        projection = cam.calc_matrix_camera(
            graph, x=render.resolution_x, y=render.resolution_y,
            scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y)
        view = np.array(projection @ cam.matrix_world.normalized().inverted())
        for source in meshes:
            obj = source.evaluated_get(graph)
            if obj.type != "MESH" or obj.hide_render or not obj.data.vertices:
                raise ValueError(f"Expected renderable mesh: {obj.name}")
            local = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
            obj.data.vertices.foreach_get("co", local.ravel())
            matrix = np.array(obj.matrix_world)
            world = local @ matrix[:3, :3].T + matrix[:3, 3]
            clip = world @ view[:, :3].T + view[:, 3]
            if not np.isfinite(clip).all():
                raise ValueError("Invalid geometry or camera")
            base, pos = first.setdefault(obj.name, (local, world))
            if local.shape != base.shape:
                raise ValueError("Topology changed, use tracked landmarks instead")
            visible = (clip[:, 3] > 0) & (abs(clip[:, :3]) <= clip[:, 3:]).all(axis=1)
            rows.append(dict(frame=frame, mesh=obj.name, vertices=len(local),
                             in_frustum=float(visible.mean()), low_z=float(world[:, 2].min()),
                             local_delta=float(np.linalg.norm(local-base, axis=1).max()),
                             world_delta=float(np.linalg.norm(world-pos, axis=1).max())))
finally:
    scene.frame_set(start)
print("SCENE_SAMPLE", json.dumps(dict(blender=bpy.app.version_string,
      fps=render.fps/render.fps_base, engine=render.engine, rows=rows), allow_nan=False))
if not any(row["world_delta"] > 1e-6 for row in rows):
    raise ValueError("No sampled movement. Check subject and sampling interval")
