---
name: riffat-animation-studio
description: Menjalankan dan memeriksa pipeline Blender Riffat dengan aset eksternal berizin.
---

# Prosedur

1. Kenali target dari STATUS.json, ASSETS.json dan knowledge/INDEX.md. Gunakan Python biasa untuk orkestrasi dan Python Blender untuk modul bpy.
2. Untuk karakter baru, petakan rig, tangen, UV, material dan skala. Pisahkan parameter karakter, motion, kamera dan profil. Periksa rights dan hash sebelum impor. Jangan memindahkan bobot atau indeks vertex Bentham ke karakter lain.
3. Validasi bentuk netral, kontak, perubahan arah, kontur dan retarget. Ukur grid musik terpisah dari onset. Pertahankan titik awal rotasi. Jalankan uji geometri dari hasil ekstraksi, periksa pose, kamera, strain dan kontak. Pisahkan persetujuan visual dari hasil numerik.
4. Untuk produksi yang sama ikuti knowledge/RECOVERY.md. Basis driver 4 dengan koreksi G30 menghasilkan Bounce 3 efektif. Gunakan graf Pearlescent, plate RGBA dan komposit MG-B. Verifikasi PNG, audio dan frame sebelum encoding. Blender manual menghasilkan karakter transparan saja.
5. Jalankan python tests/check.py dan catat jumlah skip. Pakai tools/storage.py --dry-run untuk inventaris. Jangan melemahkan pengaman remote atau menganggap hasil lama sebagai pengukuran baru.

## Pengembangan publik

Gunakan hanya [RajaKapau/riffat-ai-animation-studio-public](https://github.com/RajaKapau/riffat-ai-animation-studio-public) dengan basis main. Simpan kode reusable, skill, preset, tes, dokumentasi dan pengetahuan di sini. Repositori terdahulu adalah arsip baca-saja. Pisahkan aset eksternal dan rahasia. Utamakan efisiensi render dan utilisasi GPU dengan biaya lebih rendah tanpa mengurangi kualitas visual V3.

## Efisiensi produksi

Baca knowledge/PERFORMANCE.md sebelum optimasi. Gunakan inventory dan timing per tahap, ukur frame dingin terpisah, verifikasi cache sebelum resume dan pertahankan kunci visual. OPT-01–08 ditutup. Gunakan default dan fallback V3 High OptiX. Terapkan pengukuran ringan pada frame produksi yang diperlukan dan simpan laporan sebelum resume. Opsi eksperimental harus dipilih eksplisit. Benchmark berbayar tambahan memerlukan izin terpisah. Pilih konfigurasi berdasarkan biaya, waktu dan kesetaraan visual.

## Persiapan permukaan dan respons lokal

Untuk proyek baru baca knowledge/SURFACE.md dan knowledge/ADAPTIVE.md. Audit seam, normal, UV dan bobot pada pose netral serta ekstrem. Pertahankan kilap. Petakan face per material sebelum mengaktifkan DEV-01. DEV-01 disetujui dan ditutup. Untuk DEV-02.1 ikuti knowledge/FLEXIBILITY.md. Gunakan elastic_flexibility 1–10 pada elastic.parameters di salinan capabilities.json. Level 3 identik dengan B lama. Kalibrasi reference_radius, titik dan penambat lokal, lalu periksa volume, strain dan kontak setelah skinning. Untuk permukaan berlapis gunakan layered_delta hanya pada salinan hasil skinning dengan topologi tetap dan proksi volume tertutup. Audit persilangan terhadap gerak primer. Bentham selesai. Jangan lanjutkan eksperimen Bentham. Lihat validation/dev021-bentham.json untuk batas kontak dan pemulihan. Pertahankan default hingga ada persetujuan artistik eksplisit. Jangan menumpuk gerak sekunder lama dan baru. Simpan sumber sebagai fallback. Pertahankan kedua fitur mati sampai dipilih secara eksplisit. Catat validasi sintetis, hasil karakter nyata dan persetujuan artistik secara terpisah.

Owner menerima engineering DEV-02.1. Efek visual pada Bentham belum mencapai target. Semua level tetap opt-in. Pada Production 002, Elastic 9 dipakai di P2.4 dan Elastic 10 dipilih untuk P2.R1 dan P2.R2.

## Body Size · relative_v1

Gunakan [tabel resmi](revisions/universal/relative_v1.json) hanya saat versi relative_v1 dipilih. Rumus target_volume_ratio = 0,5 + 0,1 × level. Persentase mengukur volume lokal terhadap PMX asli. Jangan memakainya sebagai pengali panjang atau skala tubuh global. Kontur asli memakai Body Shape 5. Preset historis Bentham tetap menggunakan definisinya sendiri.

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Volume lokal | 60% | 70% | 80% | 90% | 100% | 110% | 120% | 130% | 140% | 150% |

## Production 002 · Gratia NewYear67

Baca knowledge/GRATIA.md untuk UV1 dan pemetaan material, knowledge/NEWYEAR67.md untuk hak dan sumber, lalu [knowledge/R2.md](knowledge/R2.md) untuk revisi aktif. Pilih [registri](revisions/r2/registry.json) sesuai versi. Gunakan [artist_controls/v3](revisions/r2/gratia.json) hanya untuk Gratia. Pertahankan Size 9 relative_v1, Shape 7 upper_fullness_v1, Bounce 4 dan Elastic 10 distributed_v2. Besaran Shape 7 masih kalibrasi engineering. Hitung volume dua sisi setelah pengaturan kontur, pasang ulang collider lalu periksa lapisan pakaian. Pertahankan rambut 7 dan ekspresi R1, kain serta aksesori 8. Telinga pasif dan paha naik satu langkah dari R1. Pertahankan ukuran statis paha dan skala kamera.

Pisahkan translasi dan rotasi terbaik dari residual per sisi dan per frame. Gunakan kontrol V vertikal, E elastis dan A gabungan untuk diagnosis tanpa menambah preview. A/B/C pada scene R2 adalah tampilan Native, Cinematic dan Enhanced pada satu gerakan. Identifikasi node pencahayaan aktif, lalu isolasi perubahan lampu dari perubahan material. Gunakan [manifes pemulihan dan hash](revisions/r2/recovery-manifest.json) untuk pemulihan. Owner menyetujui Eevee A dari Gacha Setup 3.9.6 pada P2.1. Tampilan R2 belum dipilih. Motion, kamera dan properti hanya dari NewYear67 karya ⑨依くん. Pertahankan F000–239 pada 30 fps tanpa audio. Buka scene privat dengan autoexec mati. Pastikan 240 PNG white/ tersedia dan 13 kanal properti terhubung. Jangan menambah simulasi kedua pada scene yang sudah memiliki keyframe hasil simulasi.

Untuk karakter lain pilih versi kontrol secara eksplisit. Pisahkan skala historis dari relative_v1. Tentukan carrier, batas area, lapisan, pin dan proksi volume dalam ruang rig baru. Validasi satuan dan masker PMX. Uji jangkauan tangan, dukungan properti, titik gigitan, visibilitas dan batas kamera sepanjang gerak. Periksa geometri sesudah membuka ulang scene. Bedakan uji proxy, pemeriksaan permukaan, observasi preview ringan dan render Eevee. Simpan media serta aset di penyimpanan privat. Dilarang mendistribusikan ulang NewYear67. Izin komersial tidak terkonfirmasi. Berhenti sebelum P2.5 hingga ada Artistic Approval preview.

Sebelum mengatur intensitas, ukur simpangan mesh dalam ruang induk sepanjang klip. Pisahkan area bebas, penambat, struktur dan bagian tertutup. Audit kontribusi rig, pakaian, collider, jeda dan pemulihan. Perubahan ukuran memerlukan evaluasi ulang proksi volume, lapisan, tumbukan dan hasil bake. Validasi gerak bersama dan kesetaraan geometri ketiga scene setelah berkas dibuka ulang. Laporkan persilangan segitiga, kandidat terlihat dari kamera dan artefak yang terkonfirmasi secara terpisah. Sampel Eevee terbatas tidak membuktikan kestabilan seluruh klip.
