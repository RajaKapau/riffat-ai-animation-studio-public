# HAIR-07 · Gerak rambut regional

**Status** · Engineering lulus untuk benchmark CPU dan playback hasil bake. Tinjauan artistik masih terbuka. Geometri B HAIR-05 sementara dan material C HAIR-06 disetujui sebagai basis eksperimen. Transparansi selektif diterima. Pertahankan warna dan detail saat ini sampai SHD. Pertahankan PMX asli, PHY dan preset produksi.

## Kontrak

Gunakan [kode](../revisions/hair07) di folder privat baru. Masukkan posisi XYZ dalam meter, Z atas, transformasi kepala H dan tubuh D absolut berukuran F×4×4, detik dan ID clump yang konsisten. Benchmark menggunakan frame sumber 0–120. H dan D berasal dari gerak interpolasi PCHIP, termasuk pembalikan, gerak naik turun, putaran tubuh, berhenti dan pemulihan. Frame Blender = frame sumber + 1. Untuk input lain pasok transformasi rigid pada kedua laju dan periksa kesetaraan pada waktu bake. Kamera review dipilih per rentang frame oleh scene.py. File bake menyimpan satu kamera belakang.

1. Panggil engine.build(x, labels, u, profile, groom) pada verteks rambut berurutan. Gunakan satu label per titik dan u terukur dari akar 0 ke ujung 1. Petakan setiap label tepat sekali ke kategori registry melalui regions. Gunakan satuan dan kerangka sama untuk points, offsets dan guides HAIR-01. Bila tak ada groom, gunakan centroids berbobot saja. Tolak koordinat degenerat. Dari 78 guide cache, 12 kelompok menerima prior kelengkungan 0,18 bila jarak rerata di bawah 32 mm. Kedua ujung tetap. Tidak ada penggantian mesh.
2. Sesuaikan pivot, capsules berformat [nama, head atau body, awal, akhir, radius] dan face_guard per karakter. Sumbu XY lokal dan kemiringan menentukan setengah ruang aman di wajah. Kalibrasi ulang pada proporsi baru. Lapisan terkunci memakai drive nol. Nyalakan override per kategori melalui overrides. Solver dan transfer mendukung jumlah clump berbeda. Importir VMD, pemetaan PMX, slot BVH dan kamera contoh memerlukan adaptasi.
3. A memakai Bullet dan mode kartu lama dengan pemetaan ulang kelompok, dikurangi offset setelah settle. B dan C memakai sembilan titik per guide dengan beban dari percepatan titik rest dunia termasuk rotasi, serta perubahan gravitasi relatif orientasi awal. Bentuk rest sudah mencakup sag. Sistem lokal memakai redaman, massa terdistribusi, keterikatan, turunan kedua dan tujuh iterasi proyeksi termasuk XPBD distance native. C menambah pegas puntir aksial, transfer rotasi penampang dan ikatan lunak ke lapisan sejenis atau induk kuncir. Kekuatan input B dan C sama.
4. Panggil simulate lalu transfer pada sampel bake, kemudian face_guard di ruang kepala. Pada rig dengan rotasi skin tambahan, terapkan pre_skin PHY-06 setelah guard sebelum menulis key. Jangan membalik skin dua kali. Pada contoh ini kepala mengikuti H dan tubuh mengikuti D melalui kompensasi tulang. Hanya shape key aditif H07 aktif sesuai intervalnya. Akar 5% B/C terkunci dan pengaruh bertambah mulus sampai 20%. Tidak ada pemanggilan solver jaringan lunak atau perubahan shader.
5. Gerakkan kapsul bersama carrier. Periksa ujung, tengah segmen dan lintasan relatif linier antarsampel. Proyeksi kontak antarguide membandingkan posisi longitudinal yang setara. Gunakan kedalaman tambahan terhadap jarak bind. Ini pendekatan diskret dan dapat melewatkan perlintasan. Audit BVH segitiga setiap frame membedakan pasangan bawaan, baru terhadap rest dan baru terhadap pose tanpa delta. Jumlah pasangan dan kedalaman kapsul mengukur hal berbeda. Mask mata termasuk dalam kepala. Hindari menjumlahkannya dua kali.

## Kontrol uji

[Registry](../revisions/hair07/registry.json) menerima bilangan bulat 1–10. Tanpa input setiap nilai 5. Preset privat B/C menggunakan intensity 7 dan sisanya 5. controls menerima selected_level dan reference dari compliant_cards_v1 sebagai intensitas awal. Gunakan jalur A untuk respons lama. Profil lama tetap utuh. Periksa [bukti](../validation/hair07.json) dan QC privat untuk seluruh kurva satu faktor pada C 60 Hz.

| Kontrol | Mekanisme | Respons guide Level 1 → 10 |
|---|---|---|
| Intensity | beban sebelum integrasi | puncak ujung 41,71 → 123,12 mm |
| Flexibility | frekuensi dan kelenturan | puncak 79,69 → 119,93 mm |
| Inertia | massa dan respons alami | puncak 77,04 → 126,56 mm |
| Persistence | redaman | RMS pemulihan 8,20 → 22,73 mm |
| Independence | variasi menurut panjang dan kekakuan ikatan | dispersi 0,148 → 0,247 |
| Internal | tekuk dan torsi C | puntir maksimum 0 → 7,59° |

Efek dapat berinteraksi. Dispersi adalah rerata 1 dikurangi cosine similarity lintasan per pasangan. Residual nonrigid memakai rigid fit independen per clump per frame pada kuncir dan lapisan sekunder. Rasio residual terhadap RMS gerak naik dari 11,81% B ke 18,05% C. Dispersi ujung mesh turun dari 0,241 B ke 0,209 C akibat gerak yang lebih serupa. Kontak dan regangan ekstrem masih perlu ditinjau. Pengujian satu model dan fixture sintetis belum membuktikan generalisasi.

## Reproduksi

Setel W ke direktori kerja privat baru, P ke input legacy tervalidasi, MODEL ke PMX yang sesuai, PBD_SRC ke checkout terkunci dan BPY ke interpreter Blender terisolasi. Pakai jalur absolut. Periksa [manifest](../revisions/hair07/recovery-manifest.json) dan hash privat, lalu salin C induk menjadi Base.blend dan ekstrak Profile.zip di W. Gunakan runtime terdaftar serta autoexec mati. Jangan memakai ulang folder berisi render lain karena render melewati output lengkap.

```bash
set -eu
S="$PWD/revisions/hair07"
export OPENBLAS_NUM_THREADS=1 HAIR_LIB="$W/rod.so" PBD_SRC
bash "$S/build.sh"
(cd "$S" && python -m unittest test_hair07)
python "$S/drive.py" "$W"
python "$S/legacy.py" "$W" "$P" "$P/run/physics_bullet.so" "$MODEL"
python "$S/solve.py" "$W" B C
python "$S/calibration.py" "$W"
python "$S/dance.py" "$W" "$P" "$P/run/physics_bullet.so" "$MODEL" "$VMD" 'Motion/Camera: Aileen_71'
for k in A B C
do
  "$BPY" "$S/scene.py" "$W" "$k" bake check render
done
"$BPY" "$S/tangents.py" "$W"
"$BPY" "$S/surface.py" "$W"
python "$S/measure.py" "$W"
python "$S/review.py" "$W"
```

VMD hanya untuk pemeriksaan numerik privat nonkomersial jika diizinkan. Skrip pengukuran benchmark lengkap memerlukan dance.json. Gunakan salinan hasil audit yang hash-nya terverifikasi untuk gerak dan konfigurasi yang identik bila tidak mengulang tes ini. Tidak ada penggunaan video sebagai masukan AI atau distribusi aset. Uji sintetis hanya memerlukan build eksternal dan Python analisis. Bandingkan array numerik pada host sama. Metadata Blender, waktu, dan hash berkas hasil encoding ulang dapat berbeda.
