# HAIR-02 · Rekonstruksi rambut dari beberapa sudut

[HAIR-01](HAIR01.md) · [Builder](../revisions/hair02/sculpt.py) · [Blender](../revisions/hair02/blender02.py) · [Pengukuran](../revisions/hair02/measure.py) · [Hasil](../validation/hair02.json)

Gunakan untuk evaluasi statis, dengan PMX asli sebagai fallback. Status artistik menunggu owner. Tidak ada perubahan produksi, dinamika atau default. Referensi, label komponen, panduan spasial, gambar, scene dan cache tetap privat.

## Prosedur untuk karakter lain

1. Periksa lisensi, provenance, hash dan izin pemrosesan untuk model serta referensi. Muat salinan scene netral dengan startup pabrik dan autoexec mati. Simpan indeks, skala, transform, UV per sudut, normal, pemetaan material pada objek maupun data, grup bobot dan hierarki. Pisahkan aksesori dari rambut. Tandai komponen asli di ruang rest. Untuk mengatasi seam UV, kelompokkan komponen pada salinan koordinat yang dibulatkan lalu petakan hasil ke indeks asli. Tinjau manual karena titik berhimpit dapat mewakili dua benda berbeda.
2. Simpan hash, hak, nama sudut dan urutan gambar. Buat mask independen berbasis area pilihan, warna dan pengecualian wajah serta aksesori. Gunakan landmark wajah, mahkota dan bahu untuk perkiraan awal kamera. Selaraskan tepi proyeksi nonrambut ke tepi gambar dengan penalti pergeseran dari estimasi awal. Kunci hasil untuk semua kandidat. Tandai sisi tertutup, highlight pucat, warna emas dan gambar terpotong sebagai sumber ketidakpastian.
3. Ikuti garis rambut, alur menuju ikatan, profil depan dan samping, lalu bentuk penampang di beberapa ketinggian. Susun titik kontrol manual dari akar ke ujung, tambahkan lapisan dan arah lengkung yang tidak seragam. Catat bagian terlihat serta hasil inferensi secara terpisah. Iterasi pada tampilan yang berbeda. Jumlah serat menyesuaikan keterbacaan bentuk.
4. A mempertahankan permukaan asli. B mengganti komponen terpilih. C memakai hasil builder penuh. Gunakan objek nonrambut, pose, pencahayaan dan kamera identik. Periksa khusus area klip, garis poni di mata, kepangan, ujung yang saling menutup serta profil samping.
5. Verifikasi hashing setelah buka ulang, normal, degenerasi, UV, kontinuitas guide, kontak akar, cakupan radial, jarak serat dan irisan mesh pada pose yang diuji. Catat waktu proses serta RSS. Tunggu evaluasi owner sebelum tahap baru.

## Kontrak data

Dokumen pendamping menyediakan field berikut. Objek di dalam `blueprint` tetap [v1](../revisions/hair01/blueprint.schema.json) dan harus divalidasi tersendiri dengan JSON Schema sebelum pemrosesan.

| Field | Isi dan satuan |
|---|---|
| blueprint | Koordinat kepala lokal dengan +X kanan, −Y depan dan +Z atas. Kalikan titik dengan unit_m lalu tambahkan origin_m. Panjang adalah jumlah panjang segmen kontrol. |
| radii | Tiga jari-jari ellipsoid dalam unit lokal. Arah primary_direction pada scalp menuju ikatan. Hairline terurut dari −π hingga π. Pilih target di dalam batas agar interpolasi bola tidak melipat permukaan. |
| braids | Daftar opsional. Tiap entri memuat id, parent, center, axis, up, sepasang radii, turns bulat positif, span, lift, width, depth dan phase opsional dalam radian. Setiap cincin membentuk tiga kurva angka delapan berfase dengan sambungan tertutup. Nama jalur berakhir 0, 1 dan 2. |
| fit | Dictionary berindeks ID lock. Isi group, parent, axis lebar awal dan diameters berupa deret [t, pengali lebar, pengali tebal] positif dari t=0 sampai t=1. Gunakan axis yang tidak sejajar tangen. |
| partial | Daftar ID yang dibangun pada B. Simpan padanan induk yang dipertahankan, indeks komponen dan material dalam manifest privat. |
| constraints | Urutan referensi, parameter kamera, poligon evaluasi dan penanda review. Konversikan pose model ke pivot yang sama sebelum proyeksi. |

`sculpt.construct` memproses cap, cincin dan lock berdasarkan urutan induk. Anak memakai titik lokal absolut. Menggeser induk memerlukan penyesuaian titik anak. Nama parent menandai struktur dan sasaran kontak. Tidak ada simulasi. Arah penampang mengikuti parallel transport dan twist. Taper v1 memperkecil dua diameter setelah ambang, disertai batas lokal pada tikungan. Versi ini menggunakan penampang oval. Gunakan guide berbeda untuk belahan dan helai samping.

`sculpt.selected` mengembalikan bagian baru sesuai mode. Pemanggil menyisihkan wajah rambut lama yang diganti pada salinan kerja. `blender02.write` menggunakan koleksi kosong, armature rest bertransformasi identitas, callback material serta UV opsional. Pasang atribut shader yang diperlukan dari callback. Aktifkan serat hanya setelah pemeriksaan. Contoh minimum ada di [smoke.py](../revisions/hair02/smoke.py). Writer generik ini terpisah dari adaptor indeks privat untuk PMX aktual.

## Groom dan pengukuran

Pakai [adapter HAIR-01](../revisions/hair01/interchange.py) dengan AnyHair terkunci, OBJ lock, scalp ber-UV dan collider eksplisit dalam meter. Gunakan `sculpt.groom` untuk memilah follower eksternal dan `distribution` untuk interval sudut terstratifikasi dengan mask regional. Periksa jalur dengan `measure.clear_path` dan BVH terdekat nonrambut. Keluarkan jalur yang tidak pasti. Periksa ulang radius aktual setelah impor. Batas jarak ke permukaan tidak membuktikan bahwa titik berada di luar volume tertutup.

`measure.project` menerima titik relatif pivot, kamera [azimut derajat, elevasi derajat, x pivot, y pivot, piksel per unit, fokus piksel] dan pusat optik dalam piksel. Buang titik tidak terpakai di belakang kamera. Setelah rasterisasi dengan uji kedalaman, `measure.compare` memanggil fungsi mask setiap kandidat dengan kamera yang sama. Field mask dan visible adalah array 2D sejajar. View inferred dilewati. Union kosong menghasilkan None. IoU mengukur kecocokan proyeksi dalam wilayah yang dapat dinilai. Ketepatan geometri di balik mahkota tidak dapat ditentukan dari skor itu.

## Verifikasi

```sh
python tests/check.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python revisions/hair02/smoke.py
```

Gunakan checkout bersih dengan dependensi audit yang telah tersedia. Smoke memeriksa API dan parenting. Hanya pemulihan privat yang dapat memeriksa kembali hasil karakter. [Catatan pemulihan](RECOVERY.md#hair-02) memisahkan keduanya.

## Hasil karakter aktual

Evaluasi menggunakan salinan netral Gratia dan 17 screenshot yang diberikan owner. Runtime scene tetap bpy 5.2.6. Tidak ada instalasi extension atau migrasi produksi. Penomoran mengikuti urutan nama berkas ZIP. Lihat [angka agregat](../validation/hair02.json). Berkas tersebut tidak memuat koordinat, aset sumber atau gambar.

| Rata-rata IoU siluet rambut | A asli | B parsial | C hibrida |
|---|---:|---:|---:|
| 14 pandangan pertama | 76,76% | 76,67% | 73,62% |
| Lima sudut yang memperlihatkan panjang penuh | 75,45% | 75,64% | 68,52% |
| Semua sudut termasuk tiga kamera tinggi | 72,25% | 72,21% | 70,21% |

Rekomendasi A mempertimbangkan bentuk persilangan kepangan, ruang antarujung dan keterbacaan kedua mata. Selisih A dan B terlalu kecil untuk menyatakan kemenangan berdasarkan IoU. Kepangan baru B terlihat lebih bergelombang. Massa C lebih padat dan poni menutup mata lebih banyak. Pencahayaan viewer berbeda, mask bisa menangkap aksesori emas dan sisi yang tertutup tidak terukur. Semua gambar juga dipakai untuk fitting. Angka ini tidak mengukur generalisasi ke karakter lain.

Cakupan 3.360 ray per kandidat terpenuhi. Sejumlah segitiga asli memiliki UV datar dan normal berlawanan. Permukaan baru lolos pemeriksaan arah lokal setelah target alur kulit kepala diperbaiki. Hasil akhir memuat 18 serat eksplisit di B serta 650 di C, termasuk 290 follower AnyHair. Semua segmen serat akhir lolos pengujian radius terhadap permukaan nonrambut. Irisan antarpermukaan mesh masih ada. Jumlah pasangan segitiga bergantung pada tessellation dan mencakup kontak yang disengaja. Belum ada jaminan bebas clipping, kesiapan gerak atau persetujuan artistik.
