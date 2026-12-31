# HAIR-01 · Fondasi geometri rambut

[Schema](../revisions/hair01/blueprint.schema.json) · [Kode](../revisions/hair01) · [Hasil](../validation/hair01.json) · [Pemulihan](RECOVERY.md#hair-01) · [Dependensi](registries/dependencies.json)

Engineering PASS terbatas pada tiga fixture orisinal dan jembatan Linux yang diuji. Belum ada persetujuan artistik, pengujian karakter aktual, ekstraksi visual otomatis, binding ke rig produksi atau dinamika baru. Branch hair-01 menunggu review. Default PMX dan dinamika historis tetap utuh.

## Kontrak hair_blueprint/v1

Verifikasi izin, sumber, SHA-256 dan hak atas setiap referensi sebelum menyiapkan salinan privat. Validasi JSON dengan Draft 2020-12 dan panggil geometry.validate. Dilarang memasukkan referensi privat ke Git. Generator fixtures.blueprint menghasilkan short dengan poni asimetris, medium berlapis dengan arah berbeda dan long dengan bagian depan dan belakang terpisah. fixtures.head menghasilkan mesh rest orisinal. Acuan setiap gaya diregenerasi dari blueprint yang sama pada 54 segmen dan 16 titik penampang. File NPZ memuat vertices dan triangles.

| Field | Makna |
|---|---|
| head | Transformasi titik lokal ternormalisasi p ke meter mengikuti origin_m + unit_m × p. +X kanan, −Y depan, +Z atas. Radius vertikal fixture 0,115 m. |
| scalp | attachment menamai target. hairline adalah tabel terurut pasangan azimut dan sudut polar dalam radian. Azimut dari depan menuju kanan, polar dari puncak. parting adalah garis belahan. primary_direction menyimpan arah umum. mask adalah empat bobot 0–1 untuk distribusi serat mengikuti regions. |
| regions, replacement_mask | Urutan front, side, crown, rear tetap. Pilihan penggantian berupa subset nama. Cap masuk crown. |
| locks | ID unik, region, urutan layer, peran primary atau secondary, status bangs, root, guide akar ke ujung, azimuth, panjang polyline terukur, lebar dan tebal penuh, taper awal penyempitan, curvature untuk campuran spline, twist radian dan profile oval atau lens. Hitung ulang panjang setelah mengedit titik. |
| layering, symmetry, asymmetry, volume_envelope | Urutan lapisan serta catatan artistik. Envelope menyimpan batas rancangan lateral, kedalaman dan tinggi di atas pusat. Belahan, arah, envelope dan asimetri dinyatakan lewat guide yang telah disusun. Metadata ini tidak otomatis mengubah bentuk. |
| overlap_angle_rad | Kebijakan QC pasangan. Perpotongan dalam selisih azimut melingkar ≤0,92 rad termasuk lapisan yang diizinkan di fixture. Tinjau tetap secara visual. |
| controls | Tiga pengaturan kerapatan segments, section, fibers_per_lock dan seed deterministik. Tidak mengubah ukuran kepala. |
| references | Metadata opsional berupa SHA-256, view dan rights_record. Tidak ada pembaca foto atau unduhan otomatis. |

## Pemakaian di Blender

Tambahkan revisions/hair01 ke sys.path di proses terisolasi. Panggil adapter.build dengan head, existing, bp, mode, backend, representation, material serta collection keluaran baru. Gunakan meter, koordinat lokal yang sama, transformasi objek lama yang sudah diterapkan dan kepala tertutup yang dapat diproyeksikan dari origin. Jangan sertakan rambut, mata atau aksesori di permukaan proyeksi. Gunakan fixture yang dihasilkan sebagai contoh kontrak.

- A memerlukan mesh poligon per lock dengan UV aktif dan properti lock, region, layer, guide serta anchor. Dua properti terakhir disimpan sebagai string JSON. Edge split memakai indeks bersama dan interpolasi UV per sudut lalu relaksasi ringan. Ini meningkatkan kerapatan dan menghaluskan mesh. Tidak menebak label dari PMX mentah.
- B memerlukan input seperti A. Pertahankan koordinat lokal dan UV region di luar mask, ganti seluruh lock area terpilih. Uji memilih front dan side. Salinan memakai material yang diberikan. Shader, shape key dan bobot bone sumber tidak ditransfer otomatis.
- C membangun ulang seluruh gaya. Guide spline diproyeksikan ke kepala pada akar, kemudian frame penampang mengikuti arah kurva lewat parallel transport. Penampang terbatas di tikungan, ujung mengecil dan ditutup. UV pada sisi berjalan dari akar ke ujung dengan seam melingkar. Cap kontinu melindungi bagian dalam hairline. Objek terikat ke Head secara statis. Simpan titik dan segitiga hasil ray sebagai metadata lokal. Jangan menggunakan nomor segitiga untuk kepala lain.

Representation mesh memberi permukaan poligon dan guide Blender yang disembunyikan dari render. Groom memberi kurva saja. Hybrid menggabungkan keduanya. Nama API huruf kecil. Backend native mendukung mesh A/B/C, serta groom dan hybrid C yang masih mempunyai korespondensi ring. Mask regional mengatur jumlah follower, interval sudut terstratifikasi memberi jarak akar dan jitter seed tetap mengatur arah serta panjang akhir. Ini adaptasi konsep Tokoya dari _mask_plant dan _initial_groom. Periksa ulang akar dan penetrasi sebelum menerima hasil. Tidak ada jaminan jarak minimum universal. Backend anyhair membutuhkan external berisi NPZ dari sumber yang sesuai untuk groom atau hybrid. Pengujian eksternal memakai groom C medium.

## Hasil kuantitatif

IoU siluet rata-rata empat arah pada grid ortografis 512² membandingkan mesh saja terhadap acuan lebih rapat. Tidak ada gambar karakter dalam pengukuran. CPU adalah waktu proses build termasuk objek Blender, di luar QC, render dan I/O terpisah.

| Fixture | A IoU / CPU s | B IoU / CPU s | C IoU / CPU s | Volume lock C mL | Pasangan beririsan C |
|---|---:|---:|---:|---:|---:|
| Pendek | 97,84% / 1,02 | 98,15% / 1,29 | 98,89% / 1,60 | 2237 | 115 |
| Medium | 98,24% / 1,27 | 98,47% / 0,38 | 98,92% / 1,10 | 2605 | 105 |
| Panjang | 98,23% / 0,79 | 98,50% / 0,50 | 98,94% / 0,95 | 3169 | 95 |

- Sembilan hasil mempunyai 67 mesh termasuk cap dan 66 guide. A/B/C masing-masing 48.768, 31.272 dan 54.168 segitiga. C juga mempunyai 384 serat. Peak RSS seluruh proses Blender mencapai 291,20 MiB. Volume menjumlahkan lock tertutup per region dan menghitung irisan lebih dari sekali. Volume union aktual belum diukur.
- Nol UV nonfinite, di luar rentang atau luas nol. Nol segitiga degenerat, kesalahan orientasi tepi dan volume bertanda terbalik. Tes sweep juga membandingkan normal dinding dengan arah keluar penampang. Tidak ada perpotongan segitiga dengan kepala. Semua irisan antar-lock memenuhi kebijakan sudut. Ini belum membuktikan ketiadaan seluruh self-intersection.
- Galat akar maksimum guide <0,000018 mm, serat native <0,000030 mm. Sudut langkah maksimum 42,55° untuk A/B dan 23,40° untuk C. Tidak ada segmen nol. Setiap fixture lolos 2.304 ray cakupan cap per mode hingga 97% batas polar. C lolos pemeriksaan 10.948 titik serat non-akar per fixture. Penetrasi kontinu radius dan celah antarlapis di luar cap belum diukur.
- Geometri head dan indeksnya tetap identik. Digest mesh, UV serta titik kurva sama sebelum dan sesudah reload. Build awal dan pengulangan dari ekspor bersih memberi hash rambut yang sama termasuk radius kurva. Urutan loop dan UV sphere dekoratif bawaan Blender dapat berbeda antar-build. Bandingkan audit.hair_sha256, bukan hash biner scene antar-build.

### Cakupan regional

Hitung ray radial yang mengenai salah satu lock tanpa cap, terpisah dari uji celah cap. Crown mencakup sudut polar <0,46 rad. Sisanya dibagi dengan batas azimut absolut 0,81 dan 1,64 rad. Sampel mengikuti grid sudut, tanpa pembobotan luas. Nilai berikut untuk mode C.

| Gaya | Front | Side | Crown | Rear |
|---|---:|---:|---:|---:|
| Pendek | 99,2% | 98,8% | 80,3% | 98,9% |
| Medium | 99,7% | 98,4% | 77,4% | 99,8% |
| Panjang | 99,7% | 97,9% | 72,4% | 98,6% |

Bagian puncak paling bergantung pada cap. Pertahankan cap saat memasang rambut dan periksa belahan dari atas sebelum pemakaian karakter.

## AnyHair 1.4.3

Build C++20 GCC 14.2 Linux x86-64 berhasil. Rilis resmi hanya memuat CLI macOS dan Windows. README menyebut Blender 5.3+, manifest pin menetapkan minimum 5.0. Keduanya di atas Blender 4.3.2. Extension tidak dipasang. CLI dan API dari source yang sama berjalan tanpa Blender. Doctor melaporkan ABI groom 101. Tidak ada pengujian hair cards.

Input OBJ berisi 66 lock tertutup, 26.136 simpul dan 52.008 segitiga, tanpa UV rambut. Gunakan scalp UV dan collider head eksplisit. LIGHT meminta 1.200 strand, 20 titik, seed 71 dan satu thread. Hasil aktual 80 guide dan 1.199 strand, total 27.981 titik. Dua proses API menghasilkan koordinat, radius, offset, penanda guide dan grup lock identik. CLI menyelesaikan solve dan ekspor dalam 12,79 detik wall time. API mandiri membutuhkan 9,20 detik CPU dan 83,55 MiB peak RSS termasuk pembacaan dan penyimpanan NPZ. Tidak ada jaminan byte identik untuk arsip lintas platform.

Ekspor UE Alembic, XGen beserta scalp OBJ serta scalp OBJ mandiri berhasil ditulis. Konsumsi di Maya dan Unreal belum diuji. Blender yang tersedia tanpa Alembic. Adapter NPZ memakai control polygon, radius dan pemisahan guide dari solver langsung, tanpa menjalankan loader Maya. Material netral, tanpa GN children. Hasil groom bisa dibuka ulang dan dirender Cycles CPU pada 200 × 200.

Tanpa scalp eksplisit, maksimum jarak akar 9,382 mm dan 912 dari 20.221 titik berada di dalam kepala. Konfigurasi ini gagal. Dengan scalp dan collider, galat akar maksimum <0,000016 mm, tersisa 2 dari 26.696 titik. Adapter menolak jarak akar radial >0,1 mm dan memproyeksikan titik interior keluar dengan margin 0,2 mm. Koreksi maksimum 0,958 mm. Nol titik strand di dalam setelah koreksi pada toleransi radial 0,00001 unit kepala. Analisis posisi ini tidak menguji seluruh segmen atau radius.

## Lembar visual

Kolom memakai empat arah pandang. Baris A, B dan C di lembar visual adalah representasi, terpisah dari mode rekonstruksi. Baris A memakai 26 lock dasar. B mempertahankan gaya yang sama dan membangun tiga lapisan. C menambahkan 384 serat native di atas B. B mempertahankan bentuk dan pemisahan lock dengan jelas. C memberi detail tipis pada kontur. Gunakan B sebagai pembanding visual dan nilai tambahan detail C sesuai jarak kamera. Belum ada keputusan owner. Tidak ada render animasi.
