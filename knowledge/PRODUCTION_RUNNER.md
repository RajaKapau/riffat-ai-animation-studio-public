# Production Runner · Persiapan elastisitas

Gunakan [panduan pemulihan](RECOVERY.md#phy-0607) untuk lingkungan dan [bukti](PHY06.md) untuk batas. Jalur lama [V3](../revisions/bentham/r61/README.md) dan [R5](../revisions/r5/VAST.md) tetap utuh. Gunakan preset Legacy yang disetujui sebagai fallback. Pilihan backend ada di tahap persiapan privat sebelum pengemasan. Worker render menerima bake Blender tanpa solver native. Tidak ada migrasi scene atau perubahan profil otomatis.

## Siapkan salinan rig

1. Periksa sumber, izin, usia bila relevan, dan SHA-256 sebelum proses apa pun. Gunakan salinan bersih terisolasi tanpa simulasi sekunder lain, sumber tertaut atau skrip. Simpan catatan review privat. Tag scene subject harus sesuai review (verified_adult atau synthetic_fixture untuk geometri uji). Tag dan checksum tidak membuktikan hak atau usia. Jangan menggunakan tag sintetis untuk karakter. Gunakan properti scene `volume_ml` bernilai 400 untuk proxy yang dikalibrasi.
2. Gunakan Blender 4.3.2, 30 FPS metrik, satu klip kontinu, objek Rig dengan bone Carrier rigid. Sumbu bone rest x kanan, y depan, z atas. Pastikan transformasi mesh relatif terhadap armature tetap. Offset solver dikonversi ke SI. Pasang Region dan Panel sebagai mesh single-user terpisah tanpa shape key, masing-masing dengan satu modifier Armature ke Rig, bobot linear ternormalisasi. Matikan Preserve Volume, envelopes, multi-modifier, masking dan B-Bone bersegmen.
3. Artis memisahkan dua permukaan tertutup tanpa sambungan silang, normal keluar, star-shaped terhadap pusat bounding box per sisi. Assign kelompok biner DM.0 dan DM.1 berurutan sepanjang X dan DM.pins pada penambat. Gunakan bobot penuh untuk keanggotaan ini. Periksa ulang cakupan dan pusat depan bebas. Hindari duplikasi permukaan saat memasang bake ke rig lengkap. Model arbitrer, PMX mentah atau torso terbuka memerlukan persiapan tersendiri.
4. Panel depan terpisah mengikuti korespondensi satu-satu posisi lateral dan vertikal rest terhadap simpul depan, toleransi 1 µm dan jarak aksial awal ≥0,8 mm. Pastikan panel berada di depan dan tidak terlipat. Interaksi terbatas pada panel terdaftar. Uji kembali pakaian dan collider yang sebenarnya pada karakter sebelum pengiriman.

## Pilih backend secara eksplisit

Tetapkan SOURCE ke salinan .blend, REVIEWED_SHA256 ke hash hasil review independen, SUBJECT ke kategori yang diverifikasi dan JOB ke direktori baru privat. Jalankan dari root.

```bash
python revisions/universal/prepare.py --elastic-backend dual-scale \
    --input "$SOURCE" --verified-sha256 "$REVIEWED_SHA256" \
    --subject "$SUBJECT" --levels 8 8 5 "$JOB"
```

Tanpa --levels pada jalur dual-scale, gunakan PHY04_B_APPROVED. Urutan tiga kontrol GMI, IMI, IMA mengikuti [registri](registries/artist.json). OFF terpisah, 11–20 perlu --allow-extreme. Persistence tetap internal. Untuk perbandingan pada kontrak rig yang sama gunakan --elastic-backend legacy tanpa --levels atau --allow-extreme, direktori baru dan sumber yang sama. Jalur pembanding tersebut khusus elastic20 Level 15. Untuk pemulihan preset produksi gunakan jalur asli masing-masing.

Periksa exit code, verified.json berstatus PASS, subject, hash input dan kecocokan candidate_sha256 dengan candidate.blend. Periksa kontrol efektif, saturasi, metrik, kontak serta hasil reopen. Berkas parsial, kegagalan gate atau dependensi hilang menghentikan pengiriman. Jangan meneruskan candidate.blend hanya karena tersedia. Simpan log, kembali ke sumber Legacy yang disetujui. Lakukan review karakter dan kostum sebelum integrasi final, lalu QC ulang scene gabungan. Hak distribusi dan keputusan artistik tetap terpisah. Dilarang mengirim fixture sebagai produksi.
