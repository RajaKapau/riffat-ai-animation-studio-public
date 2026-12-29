# Regenerasi privat R6.1

Acuan tetap R5.4E.2. Gunakan Blender 4.3.2, Python 3.11+ untuk pembuatan paket, dependensi grafis E.1 Mesa llvmpipe, NumPy, ModernGL dan OpenCV dengan WebP lossless. Runner tujuan hanya memerlukan dependensi README.md. Kunci hasil dengan SHA-256 baru setiap kali regenerasi. Metadata Blender dapat membuat hash berganti.

Direktori D berisi hasil ekstraksi D2-Scene.zip REC-05 beserta Release-native.npz. W memuat cache G30.npy dan audit-G30.npz hasil E.1. Y/extracted berasal dari E2-Delta.zip terverifikasi. Data pembanding diperlukan untuk membangun dan memvalidasi, bukan untuk menjalankan paket. Hash sumber ada dalam STATUS.json. Gunakan direktori kerja baru dan simpan artefak di luar Git.

```bash
set -e
R="$PWD"
A="$R/revisions/bentham/r61"
S="$R/output/storage"
D="$S/recovery/run/d2"
W="$S/R5.4E.1"
Y="$S/R5.4E.2"
Z="$(mktemp -d "$S/r61-build.XXXXXX")"
H="$Z/Bentham-Final-V3"
mkdir "$H"
python3 "$A/background.py" "$H" "$Y/extracted"
check_blender() {
  env -u PYTHONPATH blender -b --factory-startup --disable-autoexec "$1" -t 4 --python-exit-code 1 -P "$A/$2.py" -- "$H" "$D" "$W" "$Y"
}
check_blender "$D/Scene.blend" build
check_blender "$H/Scene.blend" audit
cmp "$Z/native.json" "$A/evidence/native.json"
python3 "$A/pack.py" "$H"
N="$Z/clean/Bentham-Final-V3"
check_blender "$N/Scene.blend" audit
cmp "$Z/clean/native.json" "$Z/native.json"
(cd "$N" && bash run setup --cpu && bash run smoke)
python3 "$A/test_final.py"
```

Fungsi merge di scripts/media.py mengikuti plate.py E.2. Pertahankan skala desain dan urutan warna. Audit perubahan terhadap baseline sebelum menerima perbedaan numerik.
