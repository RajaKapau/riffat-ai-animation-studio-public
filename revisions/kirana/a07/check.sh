set -eu
for f in base/Kirana06.blend Kirana07.blend;do
 blender -b --factory-startup --disable-autoexec "$f" -t 2 --python-exit-code 1 -P revisions/kirana/a07/check.py
done
blender -b --factory-startup --disable-autoexec Kirana07.blend -t 2 --python-exit-code 1 --python-expr 'import bpy as b;s=b.context.scene;s.cycles.device="CPU";s.cycles.samples=2;s.render.resolution_percentage=50' -o "$PWD/preview/####" -f 15,16,17 > preview.log
