source ./env
w=$W/d2
d=$B/r54d2
out=$R/output/REC05
mkdir "$out"
python3 "$d/pack.py" "$w" "$out" scene
bl "$w/extracted/Scene.blend" "$d/reopen.py" "$w"
python3 "$d/split_scene.py" "$out/D2-Scene.zip"
(cd "$out" && sha256sum D2-Scene.zip D2-Parts/*.0* >SHA256SUMS.txt && sha256sum -c SHA256SUMS.txt)
bl "$w/extracted/Scene.blend" "$W/locks.py" locks
