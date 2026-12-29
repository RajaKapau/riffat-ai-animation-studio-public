source ./env
w=$W/c1
d=$B/r54c2
cp -l c1/B.npz c1/src/
bl "$w/src/C2.blend" "$d/capture_pose.py" "$w" after
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$d/panel.py" -- "$w" after
source ./rasterenv
python3 "$d/verify_pose.py" "$w"
