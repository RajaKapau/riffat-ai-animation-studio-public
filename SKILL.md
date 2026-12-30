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

Owner menerima engineering DEV-02.1. Efek visual pada Bentham belum mencapai target. Semua level tetap opt-in. Pada Production 002, Elastic 9 dipakai di P2.4 dan Elastic 10 dipilih untuk P2.R1 sampai P2.R3.

## Body Size · relative_v1

Gunakan [tabel resmi](revisions/universal/relative_v1.json) hanya saat versi relative_v1 dipilih. Rumus target_volume_ratio = 0,5 + 0,1 × level. Persentase mengukur volume lokal terhadap PMX asli. Jangan memakainya sebagai pengali panjang atau skala tubuh global. Kontur asli memakai Body Shape 5. Preset historis Bentham tetap menggunakan definisinya sendiri.

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Volume lokal | 60% | 70% | 80% | 90% | 100% | 110% | 120% | 130% | 140% | 150% |

## Production 002 · Gratia NewYear67

Baca [P2.R3](knowledge/R3.md), [audit UV dan material](knowledge/GRATIA.md) dan [hak NewYear67](knowledge/NEWYEAR67.md). Gunakan [registri](revisions/r3/registry.json) dan [artist_controls/v4](revisions/r3/gratia.json) hanya pada Gratia. Pertahankan Size 9 relative_v1, Shape 6 upper_fullness_v1 dan Elastic 10 distributed_v2. Gunakan titik tengah koefisien 5–7 sebelum proyeksi volume per sisi. Kalibrasi Shape 6 belum mendapat persetujuan numerik. Pasang ulang collider. Gunakan Cloth 8, Accessory 8, Hair 7 per kelompok, telinga pasif R1 +2 dan paha R1 +1. Terapkan penahan lokal hanya pada lapisan mantel di sambungan pelat.

Buka [scene privat terverifikasi](revisions/r3/recovery-manifest.json) dengan autoexec mati. Periksa 240 JPG limestone/ dan kedua aksi pada shape keys. Pilihan A/B kini mengendalikan Bounce 4/OFF. Keduanya memakai satu tampilan turunan R2 C, kamera knees-up, grafis Dynamic Festive dan timing NewYear67 karya ⑨依くん. Pertahankan F000–239 pada 30 fps tanpa audio. Evaluasi residual sesudah fit rigid per sisi, jeda lapisan dan regangan F020–055. Tinjau kain dan pelat F042, poni, rumbai, manset serta kontak gigitan. Pertahankan pose F210. Sesudahnya ikuti putaran kepala dengan basis SDF dan karamel. Nilai senyum kucing, mata terpejam dan kemiringan 10° pada F228–239. Berhenti pada Artistic Approval. Jangan lanjutkan iterasi Eevee atau mulai P2.5 secara otomatis.

Untuk karakter lain pilih versi kontrol secara eksplisit. Pisahkan skala historis dari relative_v1. Tentukan carrier, batas area, lapisan, pin dan proksi volume dalam ruang rig baru. Validasi satuan dan masker PMX. Uji jangkauan tangan, dukungan properti, titik gigitan, visibilitas dan batas kamera sepanjang gerak. Periksa geometri sesudah membuka ulang scene. Bedakan uji proxy, pemeriksaan permukaan, observasi preview ringan dan render Eevee. Simpan media serta aset di penyimpanan privat. Dilarang mendistribusikan ulang NewYear67. Izin komersial tidak terkonfirmasi. Berhenti sebelum P2.5 hingga ada Artistic Approval preview.

Sebelum mengatur intensitas, ukur simpangan mesh dalam ruang induk sepanjang klip. Pisahkan area bebas, penambat, struktur dan bagian tertutup. Audit kontribusi rig, pakaian, collider, jeda dan pemulihan. Perubahan ukuran memerlukan evaluasi ulang proksi volume, lapisan, tumbukan dan hasil bake. Validasi gerak bersama dan kesetaraan geometri ketiga scene setelah berkas dibuka ulang. Laporkan persilangan segitiga, kandidat terlihat dari kamera dan artefak yang terkonfirmasi secara terpisah. Sampel Eevee terbatas tidak membuktikan kestabilan seluruh klip.
