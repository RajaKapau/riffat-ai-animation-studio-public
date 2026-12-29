"""Run with blender -b Dance.blend --python-exit-code 1 -P revisions/t02/shot_b.py"""
from pathlib import Path
import hashlib, time, json
import bpy as b
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view

D = Path(__file__).resolve().parent
source = D.parents[1] / "validation/phase08/previs.py"
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == "fc2a34d2abaaa70f4b93bdc2c0f2a9021aedbea742295dec5afed65bae39386c"
# Reuse the exact setup and its Dance.blend hash check, omitting the A/B/C loop.
exec(compile(raw.split(b"log=[]")[0], str(source), "exec"))
s.frame_set(1)
s.render.resolution_x, s.render.resolution_y = 540, 960
s.render.resolution_percentage = 100
s.render.threads_mode = 'FIXED'
s.cycles.samples = 48
s.cycles.use_adaptive_sampling = False
axis = V((-.24, -1, .09)).normalized()
q = (-axis).to_track_quat('-Z', 'Y')
cam.rotation_euler = q.to_euler()
cam.data.ortho_scale = 2.06
cam.data.dof.use_dof = False
assert cam.data.type == 'ORTHO'
def vertices():
    e = o.evaluated_get(b.context.evaluated_depsgraph_get())
    return [e.matrix_world @ v.co for v in e.data.vertices]
local = [q.inverted() @ v for v in vertices()]
center = V([(min(a)+max(a))/2 for a in zip(*local)])
# Move camera back so even bottom orthographic rays originate above Mint.
cam.location = q @ center + axis * 6
b.context.view_layer.update()
floor = s.objects['Mint']
corners = [cam.matrix_world @ v for v in cam.data.view_frame(scene=s)]
assert min(v.z for v in corners) > floor.location.z
def margins():
    points = [q.inverted() @ (v-cam.location) for v in vertices()]
    return [min(.5-abs(v[i])/w for v in points) for i,w in enumerate((2.06*9/16,2.06))]
values = margins()
assert min(values) > .045
s.render.filepath = str(D/'B-revised.png')
start = time.monotonic()
b.ops.render.render(write_still=True)
seconds = time.monotonic()-start
report = dict(seconds=seconds, margins=values, camera=list(cam.location),
              bottom_clearance=min(v.z for v in corners)-floor.location.z,
              blender=b.app.version_string, samples=s.cycles.samples, frames={})
for frame in range(s.frame_start, s.frame_end+1):
    s.frame_set(frame)
    report['frames'][frame] = margins()
(D/'metrics.json').write_text(json.dumps(report,indent=2))
