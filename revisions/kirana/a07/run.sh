set -eu
src=$PWD/revisions/kirana/a07
run_blender(){
 blender -b --factory-startup --disable-autoexec "$1" -t 2 --python-exit-code 1 -P "$src/$2.py"
}
run_blender base/Kirana06.blend pose
mkdir -p candidate/tmp
cd candidate
run_blender ../Kirana07.blend scan >scan.log
blender -b --factory-startup -t 2 --python-exit-code 1 -P "$src/depth.py" >depth.log
