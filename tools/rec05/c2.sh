source ./env
w=$W/c1
d=$B/r54c2
bl "$W/c/Scene.blend" "$d/capture_pose.py" "$w" before
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$d/panel.py" -- "$w" before >panel.log & pid=$!
source ./rasterenv
python3 "$d/full_audit.py" "$w" before focused
wait "$pid"
python3 "$d/fit.py" "$w" 2.0
python3 "$d/clearance.py" "$w" 10
python3 "$d/full_audit.py" "$w" trial focused
cp "$w/qc/pairs-trial.npz" "$w/qc/iteration1.npz"
python3 "$d/clearance.py" "$w" 10
unset PYTHONPATH
bl "$W/c/Scene.blend" "$d/assemble.py" "$w"
