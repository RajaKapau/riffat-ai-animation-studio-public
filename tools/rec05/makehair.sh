source ./env
d=$W/code/r54b1
bl "$W/base/out/Scene.blend" "$d/build_scene.py" "$W/hair/out" "$W/hair/plans" E
bl "$W/hair/out/Scene.blend" "$d/capture.py" "$W/hair" E
