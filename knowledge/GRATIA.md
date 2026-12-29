# Production 002 · P2.1 · Gratia

**Status parsial.** Integrasi dua engine pada sampel sintetis lulus. Audit karakter dan evaluasi visual terhenti di transfer arsip. Belum ada pilihan engine atau persetujuan artistik. Bentham V3 tetap ditutup. DEV-02.1 tetap opt-in, level 9 dan 10 hanya kandidat setelah motion final tersedia.

## Sumber dan batas audit

Arsip Gratia MMD oleh SheepyLord dan ZIP sumber unggahan melampaui batas transfer per file 32 MiB di sesi ini. Belum ada byte PMX yang dapat diverifikasi. Gunakan potongan mentah berurutan, misalnya masing-masing 28 MiB, atau tautan sah. Jangan menjalankan skrip dalam arsip. Setelah penggabungan periksa ukuran, hash, integritas 7z, daftar path dan ketentuan pembuat sebelum ekstraksi privat ke output/storage.

Identitas game perlu dikonfirmasi dari informasi model, kredit dan tekstur. Petunjuk spesifik dari utils/sp_material_utils.py mengaitkan Gratia Equip01_C dengan Silver Palace. Jika identitas berbeda, hentikan penggunaan adapter SP dan pilih profil sesuai sumber. Belum tersedia referensi game untuk penilaian kemiripan.

| Audit model | Bukti yang masih diperlukan |
|---|---|
| Hak dan identitas | Readme, atribusi, izin edit, penggunaan dan distribusi |
| Geometri | Versi PMX, topologi, material per face, UV utama dan tambahan, normal kustom, winding serta seam |
| Rig dan ekspresi | Hierarki tulang, nama lokal, bobot, IK, morph, ekspresi dan bentuk netral |
| Physics | Rigid body, joint, grup tabrakan rambut, pakaian dan aksesori |
| Tekstur | Resolusi path, alpha, ruang warna, normal dan orientasi kanal, MRA, SDF, specular serta mask per slot |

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

## Langkah setelah model tersedia

Gunakan sumber pose netral tanpa perubahan bentuk, rig, motion, deformasi, physics atau komposit. Pisahkan persiapan karakter, kamera, pemetaan material dan eksekusi render. Verifikasi close-up, medium dan full body pada resolusi rendah dahulu, lalu enam still hingga 1080 × 1920 dan tiga pasangan A/B berlabel. Bandingkan muka, mata, rambut, kain, logam, batas material, kontur, transisi bayangan, konsistensi warna dan highlight. Catat penyesuaian lighting terpisah. Bila scene nyata gagal di Eevee, siapkan paket validasi privat minimal sesuai izin aset. Tunda pemilihan engine hingga persetujuan artistik. Evaluasi temporal dan elastisitas menunggu motion final.
