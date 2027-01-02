# SHD-03 dan SHD-04 · Kepala anime

Owner menerima [SHD-02](SHD02.md) sebagai fondasi warna. A di sini adalah salinan identik SHD-02 C. Pertahankan SHD-02 A dan B sebagai cadangan. B dan C adalah opsi untuk review, dengan geometri HAIR-05 B dan material dasar HAIR-06 C. Hasil artistik menunggu owner. SHD-05 hingga 08 belum dimulai.

## Kontrak input

[Adapter](../revisions/shd04/head.py) menargetkan graf regional Silver Palace dan H06 yang sudah dipetakan. Muat satu mesh dalam ruang dunia identitas. Periksa hak karakter, input terkemas, arah wajah, UV0, UV1, arah cahaya dan slot lebih dahulu. Lakukan pemetaan manual per karakter. Berkas head.json privat menyediakan indeks terpisah untuk face, iris, cornea, limbus, lash, fringe dan length. Isi atlas dengan empat bilangan per elips berupa pusat U/V dan radius U/V pada rentang 0–1. Nose, cheek, lips, lid dan sclera menggunakan UV1 simetris. Iris dan pupil memakai UV0 lokal dengan parallax. Gunakan iris_tint dan hair_sheen linear RGBA. Kamera, arah uji dan area ukur untuk fixture juga berada di berkas ini.

Tetapkan sdf_verified hanya sesudah memeriksa rentang kanal, orientasi kiri kanan dan proyeksi pada wajah. Saat data tidak cocok, pertahankan A. Pemeriksaan struktur menolak sejumlah kesalahan susunan node umum. Perubahan nama, label atau topologi memerlukan penyesuaian adapter. Hasil ini belum membuktikan otomatisasi lintas karakter.

## Shading dan diagnosis

- **SHD-03.** Keluaran grayscale dari kanal hijau dan merah SDF terkemas Non-Color masing-masing memiliki 253 dan 252 nilai berbeda pada atlas sumber. UV1 dan pembalikan berdasarkan basis kepala tersedia. Uji arah mengonfirmasi respons. Rentang kanal saja tidak menjamin validitas spasial. [Isolasi](../revisions/shd04/isolation.py) membandingkan kontrol dengan bayangan slot wajah dimatikan, semua bayangan mesh dimatikan, penggantian normal fisik, perubahan terminator, albedo tanpa pencahayaan, lebar bidang dan rotasi cahaya. Tanda kecil hidung ada pada albedo. Bentuk keras sampai ke pipi terutama mengikuti ambang angular SDF. Tidak mungkin memisahkan pigmen dari seluruh efek baked secara unik.
- Gunakan transisi smoothstep pada selisih SDF, arah kepala dan kontribusi normal yang dibaurkan ke depan. Pertahankan respons lateral hidung, rona pipi, bibir dan lipatan kelopak melalui atlas. Tambahkan hamburan kecil pada porsi fisik saja. Normal mesh dan kontras global tetap. Jarak hamburan mengikuti skala meter fixture.
- **SHD-04 mata.** Pertahankan arah pandang dan bentuk. Iris memakai offset tangent-space yang sudah ada, kedalaman pupil, penggelapan tepi dan bagian atas, serta warna pantulan bawah. Porsi peta kilau tetap diperkecil. Vektor tengah antara arah mata dan cahaya diproyeksikan pada basis kornea untuk kilau terarah. Campuran shader dibatasi. Ini pendekatan artistik pada permukaan asli. Kilau arah tidak melakukan ray tracing terhadap softbox nyata. Sklera menerima rona rongga mata dan lapisan lash asli.
- **Rambut.** H06 mempertahankan dua lobus anisotropik, relief dan tekstur mask. Bentuk Kajiya–Kay menggunakan pangkat sinus sudut tangent dan vektor tengah, dua pergeseran, mask atlas serta faktor menghadap cahaya. Baurkan kilau ke pigmentasi dengan anggaran terbatas. Pertahankan gradien panjang, lapisan dan jendela alis terikat atribut. Nilai Window dan Ink khusus untuk kontrol visibilitas lokal. Tidak ada perubahan gerak.
- **Cahaya.** Salinan statis memakai SP_LightDir. Untuk sumber matahari tunggal pada salinan kerja, panggil studio.key_light(scene, obj, xyz) dengan arah dunia menuju cahaya. Fungsi menyelaraskan matahari dan atribut dalam memori. Memutar lampu sendiri di viewport tidak memperbarui atribut. Uji arah tidak disimpan ke kandidat. Animasi basis kepala dan stabilitas temporal belum diuji.

[Pendaftaran parameter](registries/artist.json) merujuk ke [preset](../revisions/shd04/presets.json). sdf_width adalah setengah rentang transisi angular ternormalisasi, sdf_weight membatasi kontribusi bidang dan normal_wrap membaurkan normal. physical, scatter, nose dan cheek mengatur bobot spesifik. parallax dalam satuan UV, catch untuk pantulan, caustic untuk kontribusi bawah dan iris_depth untuk atenuasi atas. primary, secondary, rough, fiber, window dan ink meneruskan semantik H06. key_bounce mengembalikan sebagian terang cabang warna wajah C mengikuti arah cahaya. sheen dan gradient membatasi kilau dan variasi akar. Semua nilai untuk review ini. head.apply(obj, profile, mode) bekerja pada salinan graf dan menyimpan referensi slot asli. Mode A memulihkan tautan serta material SHD-02 C.

## Sumber dan lisensi

Gunakan entri experimental_shd04 yang mewarisi pin dan hak komponen experimental_shd02 pada [registri](registries/dependencies.json) dan [catatan lisensi](../THIRD_PARTY_NOTICES.md). Silver Palace dari Gacha Setup 3.9.6 memberi konsep dan kontrak kanal. Dua referensi Endfield memberi pemisahan respons per wilayah. HoyoToon hanya daftar kemampuan untuk pembanding. Tidak ada pemindahan kode, library atau runtime pihak ketiga baru. Seluruh graf aktif menggunakan node Cycles. Aset dan pengukuran per piksel tetap privat.

## Pemulihan

Periksa SHA256SUMS sebelum membuka salinan dengan autoexec mati. Gunakan [manifest](../revisions/shd04/recovery-manifest.json). Simpan H sebagai workspace SHD-02 privat, D sebagai direktori delivery SHD-02, P sebagai direktori private hasil ekstraksi Profile.zip terbaru, W direktori baru, V direktori privat di luar Git. BPY menunjuk Python bpy 5.2.6 LTS dan python memakai venv analisis SHD-02. Untuk melihat hasil gunakan file terkemas langsung.

```bash
set -eu
S="$PWD/revisions/shd04"
export OPENBLAS_NUM_THREADS=1
python "$S/restore.py" "$H" "$D" "$P/head.json" "$W"
"$BPY" "$S/isolation.py" "$W"
"$BPY" "$S/build.py" "$W" B C check
for mode in A B C
do
  "$BPY" "$S/studio.py" "$W" "$mode" face left right eyes length front side rear
done
python "$S/diagnose.py" "$W" "$H"
python "$S/boards.py" "$W" "$H" "$V"
```

Gunakan direktori baru bila profil berubah. Cache lokal melewati pasangan PNG dan JSON yang tersedia. Pemeriksaan sumber menautkan SHA-256 potret depan A ke SHD-02 C. Bandingkan [bukti agregat](../validation/shd04.json) dengan laporan privat. Hash graf, atribut dan scene diperiksa setelah buka ulang, pemulihan dan pembuatan ulang mandiri pada host yang sama. Gunakan kesetaraan data untuk rebuild dan SHA-256 untuk integritas salinan file.

ΔE76 merangkum median Lab pada mask material proyeksi yang dierosi. Beri bobot sama untuk wilayah kepala dengan sedikitnya 96 piksel per sudut, lalu untuk empat sudut. Mask terdepan mengabaikan sebagian campuran transparansi. Nilai berubah menurut proyeksi, pencahayaan dan cakupan. Periksa makro mata, tepi hidung dan alis secara visual di samping pengukuran. Laporan privat memisahkan uji cahaya dari kecocokan screenshot.
