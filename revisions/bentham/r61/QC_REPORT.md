# R6.1 · V3 Cinematic Luxury

**Persiapan CPU selesai. Uji GPU diperlukan.** Pemilik memilih V3 pada checkpoint E.2 R5.4E.2. G30 dan MG-B terkunci. Tidak ada perubahan artistik.

## Bukti scene hasil simpan

Blender 4.3.2 dengan factory startup dan autoexec mati. native.json dalam evidence mencatat 575 evaluasi, 79.313 simpul per frame, selisih maksimum G30 5,96 × 10⁻⁸ m dan kamera identik. Warna proksi MG-B cocok hingga 2,98 × 10⁻⁸. Semua 27 tekstur dan WAV cocok dengan hash proyek. Seluruh jalur media relatif. Tidak ada library tertaut, cache eksternal atau gambar maupun suara terpaket tersembunyi.

- 15 material Bentham, 88 Action termasuk arsip, 32.078 kurva dengan keyframe berhingga dan 289 shape key. Ada 11 jalur properti lama mmd_tools untuk display, kamera MMD nonaktif dan sakelar IK. Jalur ini tidak tersedia saat add-on mati, sebagaimana di E.2. Aksi pose, rig, shape key dan kamera produksi berjalan native tanpa add-on. Selisih G30 dan CU2 diperiksa setiap frame.
- G Natural, F Responsive, putaran B satu beat, Hair E dan Fabric D tertanam di aksi dan shape key. Tidak ada cloth atau rigid body aktif yang memerlukan kalkulasi berurutan. Driver tetap bekerja dengan basis Bounce 4 dan koreksi vertikal G30 ke **3 efektif**. Mengubah basis menjadi 3 akan menerapkan koreksi ganda dan mengubah lateral. Jangan ubah slider. Size 7, Shape 1.
- Putaran mulai F061, F194, F327 dan F446 pada 114,994 BPM. F338 masih dalam putaran. WAV stereo 48 kHz dari frame 1, 919.488 sampel per kanal. Selisih 512 sampel dari durasi gambar dibiarkan pada ujung. Tanpa retiming, normalisasi atau offset.
- ViewLayer Combined RGBA → Glare → Studio grade → Composite. Denoise internal OIDN memakai albedo dan normal pada build resmi. VSE mati untuk gambar. PNG transparan 16 bit dikomposit dengan MG-B lossless 540 × 960, bayangan dan interpolasi sesuai E.2, menjadi PNG RGB 8 bit 1080 × 1920. Grafis dibekukan per frame dengan uji kesamaan piksel. Render manual Blender hanya menghasilkan karakter.
- Teknologi L02, AgX High Contrast +0,18 EV, profil V3 dan proksi warna tetap. MG-B tidak menambah pantulan objek literal. Periksa kilau satin, kontras iris F490, noise rambut dan tepi alfa pada benchmark.

## Risiko residual

Geometri sama dengan audit G30. Potensi clipping lengan 28 frame pada F204–212, F319, F321–328, F454 dan F458–466. Strain terhadap G4 pada F351 puncak 28,61%, persentil ke-99 15,38% pada area terukur. Rusuk puncak setara 2,19 piksel di target. Sampel E.2 tidak memperlihatkan robekan serius. Tidak ada perbaikan fisika. Pastikan hasil GPU pada F351 dan rotasi terbaca baik sebelum render.

## Kualifikasi

High memakai ambang R5.1C 0,018. Standard 0,026 memberi biaya lebih rendah, Ultra 0,012 memperketat area rambut dan highlight. Nilai awal belum dikalibrasi pada GPU. Semua profil mempertahankan batas lintasan cahaya adegan. Perbandingan GPU wajib dilakukan terpisah. Jangan menganggap VRAM cukup. Tidak ada hasil benchmark GPU atau render penuh dalam paket.
