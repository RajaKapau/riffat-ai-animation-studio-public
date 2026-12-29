# Production 002 · P2.1 · Gratia

**P2.1 · Evaluasi statis.** Persetujuan owner belum diberikan. Lihat [audit Tahun Baru 2027](NEWYEAR67.md) untuk perencanaan berikutnya. Bentham V3 tetap ditutup. DEV-02.1 Level 9–10 menunggu persetujuan shader.

## Audit sumber Gratia

Empat bagian digabung berurutan. Panjang 101.215.108 byte dan SHA-256 97ec3e5a29ae6e717c35bd92ef163342e6c6d8eda87d2336fb7e7a31446cca4a cocok sebelum ekstraksi. Arsip memuat 168 entri termasuk direktori. PMX menyebut SheepyLord / Happy Elements K.K dan “Fair Use / MIT License”. Pernyataan ini tidak menetapkan izin komersial atau redistribusi untuk seluruh aset game. Simpan arsip dan scene privat. Jalur SilverPalace/Content/ArtRes/CharRes/Hero/Gratia pada metadata material mengonfirmasi identitas. Preview paket bukan referensi in-game terkalibrasi.

| Pemeriksaan | Hasil |
|---|---|
| PMX 2.0 | 166.981 vertex, 242.705 segitiga, 20 slot, 15 dependensi tekstur PMX. Tidak ditemukan segitiga degenerat. Keselarasan winding dengan normal sekitar 99,56% |
| Bobot | 82.527 BDEF1, 29.120 BDEF2, 55.334 BDEF4. Galat maksimum jumlah bobot 1,2 × 10⁻⁷. Tidak ada bobot positif tanpa tulang |
| Rig | 787 bone, hierarki terurai tanpa siklus, empat rantai IK kaki dan jari kaki. 87 morph termasuk grup wajah |
| Physics | 356 rigid body dan 515 joint. Rantai rambut, pakaian, aksesori dan collider belum disimulasikan |
| DEV-01 | 0 face datar dan 0 face dengan lonjakan normal di atas ambang. Ada 85.875 edge batas atau nonmanifold serta 214 pemisahan atau pencerminan UV terdeteksi. Normal kustom dipertahankan tanpa repair |
| Atlas wajah | Satu UV di PMX. UV kedua diambil dari UEMODEL wajah Combat. Posisi dan UV0 pada 4.405 titik cocok tepat setelah konversi sumbu dan skala. [Pemeriksa transfer](../revisions/dual/atlas.py) menolak urutan yang tidak terverifikasi |

Berkas check.txt bawaan mencantumkan 527 bone, 150 rigid body dan 119 joint. Gunakan angka pembacaan langsung Gratia.pmx di atas. Parser mencapai batas akhir berkas dengan tepat. Nama tulang helper panjang perlu diperiksa terhadap batas byte VMD.

## Pemetaan evaluasi

Dua proses terpisah memuat geometri PMX statis dalam pose netral tanpa rig aktif. Gunakan sumbu (x,z,y) × 0,08, balik winding dan V, serta pertahankan normal vertex. Pakai JSON Combat dengan nama Inggris slot. Gunakan BaseMap sRGB, NormalMap, Lighting Blend Mask, SDF, DynAO, mask rambut dan MRA sesuai masing-masing material. Peran menurut urutan slot dari nol adalah face, pupil, irisring, cornea, lashshadow, fabric, skin, fabric, silk, fabric, silk, fabric, metal, fabric, silk, hidden, metal, metal, hair, hair. Slot 15 Equip01_C memang bertanda nonaktif dengan alpha nol. Kedua scene mempertahankannya transparan. Jangan mengaktifkan FX ini sebagai kain biasa. Sebagian referensi tambahan seperti Detail NormalMap, jitter, garis rambut, drips, distortion dan kilau kristal tidak ditemukan. Beberapa mask tersedia hanya dipakai oleh jalur native.

Cincin iris memakai penjumlahan cahaya, bayangan bulu mata meneruskan warna dan kornea Cycles memiliki lapisan refleksi tipis agar pupil tidak tertutup. Pemetaan ini tidak menjamin semua efek wizard aktif. Lampu matahari memakai arah (0,44, −0,82, 0,47) ternormalisasi dengan energi 2,6. Kedua scene menggunakan world (0,21, 0,24, 0,31), kamera ortografik, Standard, PNG RGBA, delapan sampel, empat thread dan tiga kamera. PNG individu transparan. Lembar pembanding memakai latar netral yang sama. Saat membuka scene pilih Shot 01 atau 02 dengan 900 × 1200, Shot 03 dengan 900 × 1440, semuanya pada 75%. Tidak ada gambar ulang animasi atau pengubahan pose.

## Gacha Setup 3.9.6

Gunakan [rilis resmi](https://github.com/PaoloESAN/gacha-setup/releases/tag/v3.9.6) untuk reproduksi. Arsip rilis Gacha_Setup-v3.9.6.zip memiliki 31.187.915 byte. SHA-256 cocok dengan digest penerbit di [adapter](../revisions/dual/sp_native.py). ZIP sumber tag mengacu pada 43f27e8dcc1a6d779b721fda5e0d85c3ee801ed6. CRC kedua arsip lulus. Isi seluruh modul Python sp_shader dan Silver Palace Shader.blend cocok byte demi byte antara tag dan rilis. Kesamaan dengan unggahan owner belum diverifikasi.

Audit statis dilakukan sebelum pemuatan modul. Jalur ini memuat hanya paket sp_shader dari rilis terkunci dan library SP di direktori sementara. Registrasi wizard, instalasi otomatis dependensi, updater serta impor model tidak dijalankan. Matbuild membaca gambar dan memuat matcap dari library. Driver properti sederhana tetap digunakan dengan autoexec mati. Ini pemeriksaan komponen yang dipakai, tanpa sertifikasi keamanan seluruh add-on. Lihat [atribusi](../THIRD_PARTY_NOTICES.md).

- Manifest add-on menetapkan Blender 4.1 minimum. README menyarankan 5.2 dan menyebut BetterFBX untuk FBX sebelum 4.5. Impor PMX memerlukan MMD Tools terpisah. Uji hanya pada bpy 5.2.6 LTS dengan Python 3.13. Blender 4.3.2 historis tetap terpisah. Blender 5.0, Goo Engine dan Vulkan belum diuji.
- Silver Palace Shader.blend memuat 17 grup, 10 material, satu gambar T_Matcap_26.png dan nol blok Text. Jalur modern membangun 47 grup dengan 1.238 node pada kontrol uji. Library menyediakan matcap logam dan template untuk jalur lama. Menautkan template lama saja tidak mereproduksi wizard terbaru.
- Parser SP membaca daftar Properties gaya FModel serta objek JSON material, lalu mencocokkan nama aset dengan indeks tekstur. Workflow mencari nama MI_, metadata asli dan BaseMap. PMX dengan diffuse saja tidak otomatis menyediakan parameter tersebut. Efek transparan Equip01_C yang memakai ColorTex2 dan MergeTex2 tanpa BaseMap membutuhkan jalur veil lama. Adapter menolaknya hingga dipetakan terpisah.
- SP Light Probe mengubah diffuse menjadi informasi bayangan melalui Shader to RGB di Eevee. Cahaya kontrol dapat mengikuti SP_LightDir. SP Atmosphere memakai palet waktu, cuaca dan mode menu. Goo 4.4 memiliki penyesuaian bayangan khusus. Goo tidak diperlukan untuk uji Eevee ini.
- Integrasi penuh juga bisa menambahkan atribut rambut, blending leher, bayangan dagu, blush, light linking dan outline inverted hull. Jalur uji memanggil pembuat material native dan kontrolnya secara langsung. Efek tambahan dan outline belum dipasang. Periksa bayangan hull sebelum menilai artefak kotak, lalu jalankan [DEV-01](SURFACE.md) tanpa mengurangi kilap.

## Kontrak material statis

Pilih [profil eksplisit](../revisions/dual/profiles.json). A menggunakan eevee/game_specific/native. B menggunakan cycles/game_specific/enhanced. [pairing.apply](../revisions/dual/pairing.py) menerima scene, profil, daftar tuple (objek, nomor slot, peran, nama MI, data), identitas karakter dan lokasi arsip resmi untuk A. Buat proses baru dari sumber privat yang sama per kandidat. Tetapkan data.textures ke path absolut terverifikasi, data.colors ke RGBA dan data.scalars ke parameter material. Jangan meneruskan path dari JSON tanpa validasi terhadap direktori sumber berizin. Profil ini khusus SP dan tidak mengaktifkan engine secara default.

Gunakan UV0, SP_LightDir, SP_HeadFwd dan SP_HeadRight yang konsisten pada pose statis. Verifikasi UV1 terhadap atlas wajah sebelum memasang SDF. BaseMap sRGB wajib. NormalMap DirectX dan mask memakai Non-Color. Pastikan alpha diffuse memang menunjukkan opacity. B menggunakan [Graph Riffat](../revisions/bentham/r51/shader.py) tanpa memuat preset Bentham, menggabungkan emisi bergaya dengan pantulan BSDF, cahaya tidak langsung dan rim berbasis sudut pandang. B tidak membawa Shader to RGB ke Cycles. Komponen emisi mengikuti vektor cahaya dan tidak menghitung oklusi langsung dari penghalang.

| Peran | A · Gacha native | B · adaptasi Cycles |
|---|---|---|
| skin | Body Skin, Skin Mask, tone dan Fresnel | Gradasi hangat, AO, respons BSDF |
| face | SP Face, SDF dua kanal, DynAO dan specular bila tersedia | Ambang sudut cahaya di ruang kepala, pembalikan UV, transisi halus. Tanpa SDF hanya respons normal |
| hair | Kajiya, SpecularMask, PromotionMask, jitter, fringe | Dua pita anisotropik bergeser, mask R dan tangent UV. Detail fringe belum direplikasi |
| pupil | Iris, caustic dan parallax | Offset UV pada bidang tangent, caustic dan emisi opsional |
| cornea | Refleksi matcap dan catchlight aditif | Lapisan transparan, refleksi fisik, matcap ruang kamera dan emisi |
| fabric, silk | Master, MRA, detail dan Silk Strength 1 | Sheen, arah tangent dan anisotropi sutra |
| metal | Studio dan matcap | Metallic, roughness, AO dan pantulan fisik |

B belum mereplikasi atmosfer, outline, FX veil atau seluruh parameter game. Periksa metallic dan roughness eksplisit saat MRA tidak tersedia. Mask sintetis terbatas dan tekstur datar tidak membuktikan akurasi kanal model.

## Uji headless yang dapat diulang

Gunakan environment terpisah Python 3.13 dengan bpy 5.2.6 dan Pillow 13.0.0. Jalankan dari root ke folder baru. Siapkan variabel GACHA_ZIP yang menunjuk arsip rilis privat. Setiap proses memulai factory scene kosong dan menonaktifkan autoexec.

```bash
export LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless LP_NUM_THREADS=4
python revisions/dual/probe.py A output/storage/probe-A --archive "$GACHA_ZIP"
python revisions/dual/probe.py B output/storage/probe-B
```

[Hasil terukur](../validation/p21-probe.json) memakai delapan bola material, lapisan bawah kornea, satu kamera ortografik, matahari, world dan tampilan Standard, 384 × 192 piksel, empat sampel dan empat thread render. Waktu mencakup panggilan render dan penulisan PNG setelah cache terisi. RSS puncak mencakup seluruh proses. Tidak ada GPU sewaan atau estimasi biaya.

| Hasil | A | B |
|---|---:|---:|
| Render CPU (detik) | 6,755 | 0,576 |
| RSS puncak (KiB) | 1.867.132 | 392.392 |
| Sampel menghasilkan piksel | 8/8 | 8/8 |
| DEV-01 pada bola pertama, face dengan lonjakan normal | 0 | 0 |

EGL melaporkan EGL_BAD_MATCH selama inisialisasi. BLENDER_EEVEE tetap menyelesaikan render dan menghasilkan respons material yang terlihat. Tidak ada Workbench. Cycles CPU memperlihatkan noise pada empat sampel tanpa denoising. Tidak ada dasar untuk mengekstrapolasi waktu GPU, stabilitas temporal atau keunggulan artistik.

Kontrol sebelum dan sesudah pergantian engine serta antarsampel cocok. [Fingerprint](../revisions/dual/controls.py) meliputi koordinat mesh hasil evaluasi, urutan loop, UV, indeks material, pose, transformasi objek, kamera dan parameter cahaya dasar. Tekstur kedua uji juga cocok byte demi byte. Fingerprint tidak mencakup seluruh node world, modifier khusus render atau semua frame animasi. Periksa secara terpisah pada scene produksi.

## Hasil Gratia · P2.1

[Pengukuran](../validation/p21-gratia.json) dilakukan pada Blender 5.2.6 LTS, CPU Cloud dengan Eevee software EGL serta Cycles CPU dengan denoising. Proses A, B dan pemeriksaan lain sempat berjalan bersamaan. Waktu mencakup render dan penulisan PNG, dengan cache serta beban berbeda. Angka tidak dapat digunakan sebagai prediksi biaya atau performa GPU. RSS puncak proses A 3,21 GiB dan B 1,58 GiB. Peringatan EGL saat inisialisasi tidak menghentikan Eevee. Seluruh PNG berhasil didekode. Kedua scene privat dibuka ulang dengan seluruh gambar file terkemas dan fingerprint kontrol cocok per kamera.

| Gambar | A (detik) | B (detik) | IoU siluet |
|---|---:|---:|---:|
| Wajah 675 × 900 | 142,662 | 83,650 | 99,91% |
| Kostum 675 × 900 | 115,475 | 74,741 | 99,85% |
| Tubuh penuh 675 × 1080 | 47,889 | 64,699 | 99,70% |

IoU membandingkan irisan dan gabungan mask alpha di atas 127/255. Perbedaan tepi transparan masih mungkin. Mahkota, jari dan kaki masuk bingkai penuh. Tidak terlihat pola pantulan kotak dominan pada still. Kilap dipertahankan. Uji ini belum memvalidasi flicker, kontak saat bergerak, atau kecocokan dengan tangkapan layar game.

A memberi mata keemasan lebih cerah, warna kulit hangat dan batas cahaya lebih tegas. Noise terlihat pada beberapa bayangan poni, leher dan mahkota. B memberi pemisahan perak, biru dan emas yang jelas, rambut dan leher lebih halus serta pantulan logam lebih tajam. Bayangan hidung berbentuk oval lebih mencolok pada B. Rekomendasi awal B untuk tinjauan produksi dengan perhatian khusus pada bayangan hidung. A tetap kandidat bila owner mengutamakan warna dan ekspresi mata native. Belum ada penetapan engine. Lanjutkan sesuai [audit NewYear67](NEWYEAR67.md) setelah persetujuan owner.
