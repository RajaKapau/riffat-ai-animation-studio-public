# DEV-02 · Dinamika elastis dan integrasi DEV-01

Kedua fitur di [revisions/universal](../revisions/universal) bersifat eksperimental dan nonaktif secara default. Bentham Final V3 tetap disetujui dengan konfigurasi lamanya. Hasil di sini hanya untuk fixture sintetis. DEV-01 telah disetujui dan ditutup. Kandidat B dalam laporan ini menjadi Level 3 pada [DEV-02.1](FLEXIBILITY.md). Validasi visual Bentham, GPU dan persetujuan artistik fleksibilitas masih tertunda.

## Pilihan teknik

- D2 (`soft.py`) memberikan acuan pegas implisit, volume bertanda dan transformasi delta. D3 (`elastic.py`) menyediakan mode lokal F, koreksi volume dan batas strain. D4 (`dynamics.py`) memisahkan percepatan translasi dan rotasi. Kalibrasi G30 di E1 menggunakan sinyal Lift serta indeks aset. Pertahankan pemetaan lama hanya pada aset asal.
- DEV-02 menghitung kecepatan diskret posisi dan lengan pengungkit terotasi. Beda kecepatan pada titik lokal mencakup percepatan sudut dan sentripetal. Beban disaring offline dan diproyeksikan ke tiga sumbu lokal. Filter simetris dapat memulai respons kecil sebelum impuls. Pisahkan cut kamera yang disertai lompatan pose dan sediakan frame diam untuk pemulihan.
- Tiap titik memiliki pegas implisit tiga sumbu dengan massa, kekakuan, redaman, kopling sumbu dan batas perpindahan. Pengaruh beberapa titik bertumpuk melalui bobot berhingga `max(0,1−(d/r)²)^falloff` dengan jumlah dibatasi satu. Tidak ada lintasan penggerak yang diprogram. Penggerak tidak terhubung pegas antartitik.
- Solver memakai kembali volume D2 dan mengoreksi volume sepanjang normal area dalam daerah pengaruh. Penskalaan delta per frame membatasi perpindahan, regangan sisi, pembalikan normal terhadap referensi dan penetrasi bidang lokal. Satu kontak dapat mengurangi respons seluruh shell. Metode ini menghindari simulasi PBD penuh. Tidak ada deteksi self-intersection, benda bergerak, atau jaminan antar-subframe. Jalankan pemeriksaan kontak pose akhir yang sesuai rig. Kernel historis D3 `collisions.py` terikat wilayah, kamera dan indeks tertentu.
- Blender menerima shape key relatif pada salinan, mengikuti pendekatan aditif D3. Satu key per sampel dengan bobot linear, nol di luar rentang. Biaya memori sebanding jumlah vertex × frame. Untuk klip panjang batasi ke mesh lokal dan ukur penggunaan memori. Tidak ada solver Python saat render.

## Menerapkan pada karakter baru

1. Pertahankan scene asli dan jalur fallback lama. Siapkan salinan kerja dengan primary animation tanpa menumpuk respons sekunder lama pada daerah yang sama. Jangan mengubah pose, ukuran, timing atau shader. Tentukan titik kontrol dan radius pada pose bind. Gunakan satu shell tertutup, konsisten, terhubung tanpa vertex lepas. Jangan memaksa solver pada pakaian terbuka.
2. Gunakan objek carrier rigid atau tulang dengan skala satu dan koordinat bind yang cocok dengan origin, unit serta orientasi Basis mesh. Pastikan objek yang dipakai sebagai carrier mengikuti gerak utama. Tangani konversi rig di adapter proyek. Jangan memakai indeks rig historis untuk karakter lain.
3. Salin [capabilities.json](../revisions/universal/capabilities.json) per karakter. Mulai dengan audit [DEV-01](SURFACE.md) dan pilih face yang aman. Kedua sakelar independen. Untuk DEV-02 gunakan B sebagai titik awal uji pada salinan, lalu sesuaikan skala dan batas dari pengukuran karakter. Jangan mengubah preset global.
4. Contoh Blender 4.3.2 di direktori root dengan venv tepercaya dan objek aktif. `centers_local` dan `R` harus diisi dari pemetaan karakter. R adalah jari-jari daerah uji, bukan ukuran tubuh. Contoh ini memakai carrier objek.

```python
import bpy, json, sys
from pathlib import Path
root = Path.cwd()
module = root / 'revisions/universal'
sys.path.insert(0, str(module))
from prepare import prepare

cfg = json.loads((module/'capabilities.json').read_text())
obj = bpy.context.active_object
scene = bpy.context.scene
cfg['elastic'].update(enabled=True, centers=centers_local)
cfg['elastic']['parameters'].update(elastic_flexibility=3, reference_radius=R)
# Untuk DEV-01 tambahkan slot dan face yang sudah diperiksa.
# cfg['surface'].update(enabled=True, materials=rules)
candidate, audit = prepare(obj, cfg, carrier=obj,
    frames=range(scene.frame_start, scene.frame_end + 1),
    python=str(root/'.venv/bin/python'))
```

Untuk satu tulang, gunakan `carrier=armature, bone=nama_tulang`. Untuk DEV-01 saja gunakan `prepare(obj, cfg)`. Kandidat terhubung ke koleksi aktif, sumber tetap ada. Isolasi satu versi saat meninjau. Bila tidak ada kandidat, solver gagal atau QC menolak hasil, teruskan scene sumber dan sistem sebelumnya. Jangan menggabungkan kedua versi dalam satu render. Simpan scene kandidat di direktori baru. Verifikasi UV, normal, highlight, kontur, kontak, volume dan pose setelah modifier. Batas numerik solver berlaku sebelum skinning dan modifier, terhadap Basis. Gunakan shape key relatif tanpa trek NLA tambahan. Simpan hanya hasil yang telah ditinjau. Pakai pengukuran ringan OPT dari frame produksi yang diperlukan. Ganti validasi identitas paket per proyek sesuai arsitektur. Runner privat R6.1 tetap mengunci V3.

### Parameter

[elastic.json](../revisions/universal/elastic.json) memuat nilai unit fixture untuk A. Level 3 (B lama) menimpa `translation` menjadi 0,28 dan `rotation` menjadi 0,23 melalui flexibility.json. Keduanya merupakan pengali inersia. `mass` positif, `stiffness` dan `damping` masing-masing tiga koefisien positif dalam unit massa/detik² dan massa/detik. `coupling` di antara −0,5 dan 1. `substeps` baku 8. `radius` dan `max_displacement` mengikuti unit koordinat lokal. `falloff` minimal 2. `max_strain` dan `volume_tolerance` adalah fraksi. Setiap entri `planes` berisi [nx, ny, nz, d] dengan normal satuan dan syarat n·x ≥ d. Seluruh mesh awal harus berada di sisi aman.

## Hasil pemilihan

[Data per pola](../validation/dev02.json) memakai bola 1.106 vertex, 2.208 segitiga, radius R, dua titik, 150 frame pada 30 fps per kasus. Pola meliputi diam, vertikal, lateral, rem mendadak, rotasi, balik arah, tidak beraturan dan gabungan. F memakai fungsi asli fields, excite, constrain dan parameter F pada skala 0,1 m per R, tanpa sinyal lokal dari rig atau lapisan tambahan G30. Ini pembanding solver F terisolasi. Ketiga versi menerima transformasi carrier yang sama. Angka biaya adalah satu pengukuran lokal Python termasuk persiapan solver tanpa encoding.

| Metrik terburuk delapan kasus | F | A | B |
|---|---:|---:|---:|
| Perpindahan (% R) | 3,96 | 14,00 | 11,57 |
| Langkah antarframe (% R) | 1,38 | 8,66 | 4,27 |
| Regangan sisi (%) | 7,44 | 16,99 | 12,02 |
| Galat volume (%) | 0,0386 | 0,0504 | <0,001 |
| Frame hingga stabil dalam 0,1% R | 7 | 22 | 15 |
| Segitiga terbalik | 0 | 0 | 0 |
| Total waktu solver (detik) | 4,02 | 2,45 | 2,25 |

Pilih B untuk evaluasi berikutnya. Pada rotasi murni, F terisolasi tidak bergerak, sedangkan B mencapai 6,06% R. B merespons ketiga sumbu dan mencapai puncak dua frame setelah pengereman. B tidak menyentuh batas penggerak, A mencapainya 106 kali (pasangan titik dan frame). F tetap lebih tenang dan pulih lebih cepat. Pada kombinasi, 52,9% vertex B melampaui 0,1% R setidaknya sekali. Idle nol. Hasil simulasi dan mesh identik pada pengulangan kasus gabungan. Uji bidang terpisah membatasi koordinat z ke 1,05 dan menolak posisi awal yang bertabrakan.

## Integrasi dan reproduksi

[Kontrol Cycles](SURFACE.md) memakai pose diam, puncak dan lima frame berikutnya pada B. Ketiga hasil setelah perbaikan sama persis dengan kontrol mulus yang menggunakan koordinat deformasi yang sama. Ini membuktikan detail perubahan bentuk terjaga pada sampel tersebut. Uji Blender 16 frame membandingkan DEV-02 dengan dan tanpa DEV-01, juga menguji DEV-01 sendiri dan kedua fitur mati. Transformasi utama, Basis dan aksi shape key lama tetap utuh. Preview menggunakan grid dan warna perpindahan aktual, dengan jejak penggerak sebelum pembatasan geometri. Video tanpa audio menampilkan ruang lokal agar pergeseran carrier tidak menutupi respons.

Dari root gunakan venv tes aktif, Python biasa, Blender 4.3.2, FFmpeg libx264, Mesa EGL software dan font DejaVu Sans Linux. Pilih tujuan keluaran baru. Gunakan kembali motion.npz dari langkah DEV-01 jika sudah ada.

```bash
python tests/check.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P revisions/universal/check_bake.py -- "$PWD/.venv/bin/python"
OPENBLAS_NUM_THREADS=1 python revisions/universal/motion_fixture.py output/storage/dev02
python revisions/universal/review.py output/storage/dev02
python revisions/universal/surface_fixture.py output/storage/dev01/final --elastic output/storage/dev02/motion.npz
```

Periksa comparison.mp4 dan distribution.png dalam folder dev02 serta comparison.png dalam dev01/final. Jalankan `python tools/storage.py --dry-run` pada checkout bersih yang sudah tersinkron. Tidak diperlukan aset produksi untuk pengujian ini.
