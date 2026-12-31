"""Headless CPU smoke test of the optional AnyHair control-polygon bridge."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from adapter import build,surface,load_groom,curves
from fixtures import blueprint
from studio import bust
from validate01 import digest,collection

folder = Path(sys.argv[-1])
external = Path(sys.argv[-2])
bp = blueprint('medium')
head,mat = bust(bp)
audit = '--raw-audit' in sys.argv
if audit:
    # Diagnostic copy of native output before the binding gate.
    raw_groom = load_groom(external)
    paths = [p for p,_,g in raw_groom if not g]
    raw_curves = curves('Raw',paths,mat,.0001)
    for line,r in zip(raw_curves.data.splines,[r for _,r,g in raw_groom if not g]):
        line.points.foreach_set('radius',np.asarray(r/.0001,dtype='f'))
    collection('Audit').objects.link(raw_curves)
else:
    _,paths = build(head,None,bp,'C','anyhair','groom',mat,collection=collection('Groom'),
                    external=external)
scalp,project = surface(head,bp)
scale = bp['head']['unit_m']
roots = np.array([scalp.find_nearest(p[0]/scale)[3] for p in paths])*scale*1000
raw = np.vstack(paths)/scale
inside = sum(np.linalg.norm(p)+1e-5 < np.linalg.norm(project(p)[0]) for p in raw)
before = np.vstack([p for p,_,g in load_groom(external) if not g])/scale
moved = np.linalg.norm(raw-before,axis=1)*scale*1000
if inside and not audit:
    raise ValueError('residual centerline penetration')
expected = digest()
dst = folder/'groom.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dst))
bpy.ops.wm.open_mainfile(filepath=str(dst),load_ui=False,use_scripts=False)
if digest()!=expected:
    raise ValueError('AnyHair reload mismatch')
camera = bpy.context.scene.camera
camera.location = (0,-1,0)
camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
scene = bpy.context.scene
scene.render.resolution_percentage = 50
scene.cycles.samples = 3
bpy.ops.render.render()
bpy.data.images['Render Result'].save_render(str(folder/'smoke.png'))
report = dict(corrected_cvs=int((moved>1e-6).sum()),max_correction_mm=float(moved.max()),
              blender=bpy.app.version_string,alembic=bpy.app.build_options.alembic,
              reload_equal=True, cycles_cpu='200x200',strands=len(paths),inside_cvs=int(inside),
              tested_cvs=len(raw),max_root_mm=float(roots.max()),median_root_mm=float(np.median(roots)))
(folder/'smoke.json').write_text(json.dumps(report,indent=2))
