set -eu
src=revisions/kirana/a06
run_blender(){
 blender -b --factory-startup --disable-autoexec "$1" -t 2 --python-exit-code 1 -P "$src/$2.py"
}
run_blender ../Kirana05.blend clean
for file in ../p/Dance.blend ../Kirana05.blend Kirana06.blend;do
 run_blender "$file" measure
done
