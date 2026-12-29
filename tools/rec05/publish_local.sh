# Private files only. Keep the complete archive inside the protected inventory.
source ./env
out=$R/output/REC05
test -s d2/qc/locks.json
test -s d2/qc/videos.json
test -s d2/qc/reopen.json
ln "$out/D2-Scene.zip" "$W/d2/D2-Scene.zip"
ln "$W/d2/review/"0[12]-*.mp4 "$out/"
cd "$out"
(cd D2-Parts && sha256sum D2-Scene.zip.0* >PARTS.sha256 && sha256sum -c PARTS.sha256)
sha256sum D2-Scene.zip 0[12]-*.mp4 >FILES.sha256
sha256sum -c FILES.sha256
