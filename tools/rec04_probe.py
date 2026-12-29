"""Run inside factory Blender with autoexec disabled on the verified R53 scene."""
import hashlib
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from timeline import sample_frames

root = here.parent
scene = bpy.context.scene
path = Path(bpy.data.filepath).resolve()
catalog = json.loads((root / "knowledge/registries/catalog/physics53.json").read_text())
expected, = [r[3] for r in catalog if r[1] == "physics53/extract-Scene/Scene.blend"]
if not __debug__:
    raise RuntimeError("assertions required")
assert bpy.app.version == (4, 3, 2)
assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
assert (scene.frame_start, scene.frame_end, scene.render.fps / scene.render.fps_base) == (1, 575, 30)
assert scene.objects["Bentham_arm"].animation_data.action.name == "R5.3 • D"
mesh = scene.objects["Bentham_mesh"]
assert len(mesh.data.vertices) == 79313 and scene.camera
assert not bpy.data.libraries
for item in bpy.utils.blend_paths():
    file = Path(bpy.path.abspath(item)).resolve()
    assert item.startswith("//") and file.is_relative_to(path.parent) and file.is_file()
coords = np.empty(len(mesh.data.vertices) * 3, dtype="f")
frames = sample_frames(1, 575, 24)
start = time.perf_counter()
for f in frames:
    scene.frame_set(f)
    ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ev.data.vertices.foreach_get("co", coords)
    assert np.isfinite(coords).all()
    assert all(fc.driver.is_valid for fc in mesh.data.shape_keys.animation_data.drivers)
seconds = time.perf_counter() - start
print(json.dumps(dict(frames=frames, elapsed=seconds, estimate_mesh_only=575 * seconds / 24)))
