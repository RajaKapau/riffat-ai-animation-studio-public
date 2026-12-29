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

Owner menerima engineering DEV-02.1 setelah menilai A7–D10. Fleksibilitas numerik meningkat, tetapi efek visual yang diharapkan belum tercapai. Level 9 dan 10 hanya kandidat untuk karakter baru. Belum ada level terpilih. Seluruh level 1–10 tetap opt-in. Selama Production 002, prioritaskan evaluasi arah deformasi saat momentum berubah dan distribusi elastisitas dari penggerak lokal ke permukaan sekitar. Periksa respons antarsumbu, jeda pemulihan, penambat dan kontak kostum sebelum mempertimbangkan kenaikan amplitudo.

## Production 002 · shader statis

Baca knowledge/GRATIA.md. Verifikasi hak, sumber game, UV dan kanal tekstur sebelum memetakan slot. Gunakan revisions/dual/profiles.json secara eksplisit pada dua salinan pose yang sama. Bandingkan fingerprint, tekstur dan pencahayaan. Jalankan DEV-01 sebagai diagnosis. Pisahkan hasil sampel, karakter, GPU dan validasi temporal. Jangan gunakan Workbench sebagai bukti Eevee. Pertahankan Bentham, tunda elastisitas hingga motion final dan tunggu persetujuan artistik sebelum memilih engine.

Untuk kelanjutan Gratia baca knowledge/NEWYEAR67.md. Gunakan NewYear67 karya ⑨依くん dengan proyeksi vertikal dan jam sumber 0–239 pada 30 fps. Paket Aileen_71 sudah diarsipkan. Pertahankan atlas wajah terverifikasi dan slot FX tersembunyi. Tunggu persetujuan artistik shader sebelum retarget, uji deformasi atau produksi animasi. Tidak ada redistribusi aset. Jangan mengasumsikan hak komersial.
