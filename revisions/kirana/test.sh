set -eu
for file in p/Dance.blend Kirana05.blend;do
 blender -b --factory-startup --disable-autoexec "$file" -t 2 --python-exit-code 1 -P revisions/kirana/audit.py
done
