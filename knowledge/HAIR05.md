# HAIR-05 · Rekonstruksi geometri bertingkat

**Keputusan setelah review** — Owner memilih B untuk [HAIR-06](HAIR06.md). Kesesuaian geometri dengan acuan masih tertunda. Catatan berikut merekam evaluasi sebelum keputusan.

[Implementasi](../revisions/hair05) · [Bukti](../validation/hair05.json) · [Pemulihan](../revisions/hair05/recovery-manifest.json)

Owner belum menyetujui geometri HAIR-04. Pertahankan PMX asli sebagai fallback. A adalah salinan B HAIR-04. Semua perbandingan material memakai graf B HAIR-03. Override clay dan pencahayaan lingkungan netral 0,72 hanya hidup selama render clay. Tidak ada perubahan produksi, shader, PHY atau Hair Dynamics.

## Menyiapkan karakter

1. Verifikasi hak, checksum dan urutan gambar. Pakai mapping dan hasil ekstraksi [HAIR-04](HAIR04.md) dari mesh segitiga yang sama, transform identitas, rest pose, UV0 dan rig dengan tulang kepala. Siapkan A.blend yang memuat hasil B HAIR-04 aktif, positions.npz dengan B dan labels, serta mesh.npz dari basis. Salin mapping.json, fit.json, gambar asli, mask rambut dan mask area valid dalam satu direktori privat datar. Mask mengeluarkan UI dan bagian yang tidak terklasifikasi. Isolasi mahkota, mata, wajah dan aksesori lewat slot. Verifikasi manual terutama tepi terang dan helai tipis.
2. Susun blueprint.json sesuai [schema](../revisions/hair01/blueprint.schema.json) dalam field blueprint, dengan [ekstensi HAIR-02](HAIR02.md). Arah X kanan, minus Y depan, Z atas. Konversi ke meter memakai head.origin_m dan unit_m. Ukur hairline dari beberapa arah dan gambar panduan di ruang kepala. Pisahkan tampilan langsung, tumpang tindih yang terlihat dan estimasi bagian tersembunyi. Kunci kamera dengan landmark nonrambut. Pisahkan fit_views dan review_views. Koreksi titik manual sebelum mengulang kalibrasi.
3. Petakan setiap ID ke fit berisi parent, group, axis, diameters, ridge, camber dan wisps. Urutkan induk lebih dahulu. Tentukan radii, braids, daftar ID partial, partial_parent_alias untuk induk lama, remove berupa indeks kelompok sumber dan enhance berupa kontrol HAIR-04 per ID. Rinci arah strip UV dalam atlas per nomor slot berupa [u,v,du,dv] dan slots per group. Sediakan head_extra untuk slot wajah tambahan dan brow_box untuk wilayah calon mask. Periksa [registri](registries/artist.json) untuk satuan. Gunakan groom_locks dan groom_bounds untuk membatasi transfer NPZ privat. Jangan memakai data pemetaan karakter lama untuk topologi lain.
4. design.json memuat reference_shots sesuai views_render, serta daftar clay dan detail dengan baris [nama, azimut, elevasi, titik pusat dalam meter, rentang vertikal, lebar piksel, tinggi piksel, sampel]. Gunakan ID front, left, right, profileR, back, eyes, detail untuk lembar review. ID kamera ortografis harus unik. Gunakan filesystem peka huruf besar. Referensi dari owner tetap privat.

## Menjalankan

Gunakan runtime yang tercatat di [registri](registries/dependencies.json). Jalankan dari root dengan interpreter analisis dan executable Python bpy terpisah. Gunakan lokasi keluaran baru di penyimpanan privat.

```sh
python revisions/hair05/run.py "$SOURCE" "$OUT" --bpy "$BPY_PYTHON" --anyhair "$ANYHAIR" --review C
```

Hilangkan --review untuk QC tanpa render, atau pilih D sesuai hasil QC. Gunakan --recalibrate hanya jika acuan berubah. Tanpa --anyhair, alur tetap membuat geometri dan serat native, tanpa guide dan follower NPZ. Untuk mereproduksi Gratia gunakan checkout AnyHair 1.4.3 yang bersih dan terverifikasi. Adapter HAIR-01 memakai CPU satu thread, seed 71, preset LIGHT, skala meter Z-up. Konsep pemetaan scalp Tokoya diterapkan mandiri. File Blender yang disimpan tidak memerlukan add-on ini.

- B mempertahankan semua kelompok dan memberi shape key relatif pada mesh sumber. Kontrol HAIR-04 mengunci pangkal dan mengurangi kekuatan per kelompok bila segitiga berbalik atau regangan tepi mencapai 18%. Nilai ini pagar internal eksperimen. Gunakan analysis.json untuk inspeksi penampang. Sampel menyimpan fraksi, lebar, tebal dalam meter dan sudut sumbu dominan modulo π. Pada kelompok bercabang nilai tersebut hanya pendekatan.
- C menggunakan hasil B, menyembunyikan kelompok tertentu dengan Mask dan memasang pengganti. D menyembunyikan semua rambut sumber. Keduanya mempertahankan salinan mesh di scene. Untuk reset buka A. Ubah panduan di blueprint dan bangun ulang. Kurva Blender tersembunyi menyimpan garis tengah untuk diperiksa dan tidak menggerakkan mesh secara langsung.
- Permukaan kepala mengikuti hairline ke titik ikat. Kuncir primer dan lapisan sekunder memakai spline, kerangka yang dibawa sepanjang kurva, rotasi penampang, ketebalan independen, taper dan batas kelengkungan. Kepang memakai cincin periodik. Serat tersier mengikuti sisi penampang atau hasil NPZ yang lolos batas ruang, jarak dan kontinuitas. Binding geometri baru kaku ke kepala. Tiada simulasi sekunder.

## Membaca QC

Bandingkan summary.json, hasil per view, kontak dan grafik sambungan. IoU memakai z-buffer dengan piksel yang dipercaya. Galat kontur memakai rata-rata jarak dua arah dalam piksel. Angka mata regional menghitung proyeksi slot mata frontal tanpa lapisan kornea transparan. Ukuran per view memperlakukan semua permukaan sebagai opak kecuali slot yang dikecualikan. Nilai mata ini tidak bisa dibandingkan langsung satu sama lain. Gunakan crop frontal tetap dalam regional.json untuk keputusan lokal.

Volume diperkirakan dari penampang sapuan, rentang spasial dan proporsi area 200.000 sampel permukaan per empat zona tinggi relatif terhadap pivot, dengan batas −4, −1 dan 0 unit kepala. Sel okupansi tidak mengukur volume padat. Penampang besar dapat saling tumpang tindih. Periksa kontak segitiga dan fraksi luas segitiga yang terkena kontak, karena kepadatan tessellation berbeda. Graf sambungan memeriksa jalur kontak ke rambut sumber atau cap. Ia tidak menjamin titik ikat yang benar. Lakukan inspeksi manual dekat aksesori dan ujung. Uji pose mengukur selisih terhadap transform kaku kepala. Rambut PMX memiliki bobot campuran. Satu pose tidak memvalidasi animasi.

## Hasil dan batas

A memberi kecocokan rata-rata tertinggi. B mengubah 25 dari 32 kelompok dan sedikit menaikkan IoU frontal lokal. C lebih dekat daripada D pada area mata dan sudut cadangan. C mempertahankan kepang dan massa utama, tetapi membuka celah poni dan menumpuk beberapa ujung. D memberi UV bersih dan respons kaku konsisten. Ekor D terlalu jauh dari punggung pada profil dan dua lapisan luar terlalu terpisah. Lihat turntable A/C. Tidak ada dasar untuk mengganti baseline. Enam sudut cadangan pernah tersedia di tahap sebelumnya. Hasil satu karakter dan fixture sintetis belum membuktikan otomasi universal.

## Persiapan HAIR-06

Evaluasi warna dasar, kontras, shading wajah, pantulan anisotropik dan mikroserat setelah keputusan owner. Verifikasi arah UV0 terhadap H05_strand_direction, H05_root_tip, H05_region dan H05_layer. Pada sumber lama layer mengikuti ID kelompok. H05_brow_overlap dan H05_transparency_mask hanya prior spasial kasar. Perlu batas alis per tampilan dan uji oklusi sebelum menerapkan transparansi selektif. Tidak ada shader baru di tahap ini.
