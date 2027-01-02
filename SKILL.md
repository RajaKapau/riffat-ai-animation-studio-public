---
name: riffat-animation-studio
description: Menjalankan dan memeriksa pipeline Blender Riffat dengan aset eksternal berizin.
---

## Open-Source First · SYS-06

Search → Audit → Select → Adapt → Integrate → Validate → Reuse.

ChatGPT mencari repositori, SKILL.md, pustaka, plugin, paper dan algoritma, mengaudit awal kode, lisensi serta hak penggunaan, memilih teknologi dan algoritma, merancang integrasi dan menetapkan urutan eksekusi. Codex menerima seleksi, memeriksa dokumentasi teknis dan kompatibilitas aktual, mengimplementasikan integrasi, menjalankan pengujian engineering, benchmark dan regresi, memproses Blender, mengemas dan melakukan QC teknis. Codex tidak mencari secara luas atau memilih pengganti sendiri. Jika gagal, simpan versi, lingkungan, reproduksi, bukti dan dampak, lalu laporkan ke ChatGPT. Tunggu seleksi dan persetujuan baru sebelum mengganti dependency.

Klasifikasikan ADOPT, ADAPT, EXTRACT, REFERENCE, BENCHMARK atau REJECT. Catat provenance, pin versi/commit, lisensi, atribusi, alasan, kompatibilitas, cakupan regresi dan fallback sebelum integrasi. Audit hak aset secara terpisah.

Gunakan [kebijakan](THIRD_PARTY_NOTICES.md), [dependensi](knowledge/registries/dependencies.json) dan [registri parameter](knowledge/registries/artist.json) sebelum mengubah profil. Resolusi melalui schema dan path preset terkunci. Jangan mewariskan angka Gratia atau mengonversi G30 secara otomatis. Blender menangani perakitan, rig dan bake. Cycles menjadi fondasi render. Pertahankan adapter Eevee untuk kompatibilitas. Ikuti [kontrak](knowledge/ARCHITECTURE.md) dan [standar pengiriman](knowledge/RECOVERY.md) sebelum approval akhir. Pisahkan PASS engineering, keputusan artistik, bukti produksi dan keterbatasan. Modul backlog menunggu audit dan execution order ChatGPT.

# Prosedur

1. Kenali target dari STATUS.json, ASSETS.json dan knowledge/INDEX.md. Gunakan Python biasa untuk orkestrasi dan Python Blender untuk modul bpy.
2. Untuk karakter baru, petakan rig, tangen, UV, material dan skala. Pisahkan parameter karakter, motion, kamera dan profil. Periksa rights dan hash sebelum impor. Jangan memindahkan bobot atau indeks vertex Bentham ke karakter lain.
3. Validasi bentuk netral, kontak, perubahan arah, kontur dan retarget. Ukur grid musik terpisah dari onset. Pertahankan titik awal rotasi. Jalankan uji geometri dari hasil ekstraksi, periksa pose, kamera, strain dan kontak. Pisahkan persetujuan visual dari hasil numerik.
4. Khusus Bentham V3 ikuti knowledge/RECOVERY.md. Basis driver 4 dengan koreksi G30 menghasilkan Bounce 3 efektif. Gunakan graf Pearlescent, plate RGBA dan komposit MG-B. Verifikasi PNG, audio dan frame sebelum encoding. Blender manual menghasilkan karakter transparan saja.
5. Jalankan python tests/check.py dan catat jumlah skip. Pakai tools/storage.py --dry-run untuk inventaris. Jangan melemahkan pengaman remote atau menganggap hasil lama sebagai pengukuran baru.

## Pengembangan publik

Gunakan hanya [RajaKapau/riffat-ai-animation-studio-public](https://github.com/RajaKapau/riffat-ai-animation-studio-public) dengan basis main. Simpan kode reusable, skill, preset, tes, dokumentasi dan pengetahuan di sini. Repositori terdahulu adalah arsip baca-saja. Pisahkan aset eksternal dan rahasia. Utamakan efisiensi render dan utilisasi GPU dengan biaya lebih rendah tanpa mengurangi kualitas visual V3.

## Efisiensi produksi

Baca knowledge/PERFORMANCE.md sebelum optimasi. Gunakan inventory dan timing per tahap, ukur frame dingin terpisah, verifikasi cache sebelum resume dan pertahankan kunci visual. OPT-01–08 ditutup. Gunakan default dan fallback V3 High OptiX. Terapkan pengukuran ringan pada frame produksi yang diperlukan dan simpan laporan sebelum resume. Opsi eksperimental harus dipilih eksplisit. Benchmark berbayar tambahan memerlukan izin terpisah. Pilih konfigurasi berdasarkan biaya, waktu dan kesetaraan visual.

## Persiapan permukaan dan respons lokal

Untuk proyek baru baca knowledge/SURFACE.md dan knowledge/ADAPTIVE.md. Audit seam, normal, UV dan bobot pada pose netral serta ekstrem. Pertahankan kilap. Petakan face per material sebelum mengaktifkan DEV-01. DEV-01 disetujui dan ditutup. Untuk DEV-02.1 ikuti knowledge/FLEXIBILITY.md. Gunakan elastic_flexibility 1–10 pada elastic.parameters di salinan capabilities.json. Level 3 identik dengan B lama. Kalibrasi reference_radius, titik dan penambat lokal, lalu periksa volume, strain dan kontak setelah skinning. Untuk permukaan berlapis gunakan layered_delta hanya pada salinan hasil skinning dengan topologi tetap dan proksi volume tertutup. Audit persilangan terhadap gerak primer. Bentham selesai. Jangan lanjutkan eksperimen Bentham. Lihat validation/dev021-bentham.json untuk batas kontak dan pemulihan. Pertahankan default hingga ada persetujuan artistik eksplisit. Jangan menumpuk gerak sekunder lama dan baru. Simpan sumber sebagai fallback. Pertahankan kedua fitur mati sampai dipilih secara eksplisit. Catat validasi sintetis, hasil karakter nyata dan persetujuan artistik secara terpisah.

Owner menerima engineering DEV-02.1. Efek visual pada Bentham belum mencapai target. Semua level tetap opt-in. Pada Production 002, Elastic 9 dipakai di P2.4 dan Elastic 10 dipilih untuk P2.R1 sampai P2.R3. Mulai R4 gunakan [ekstensi opsional 1–20](revisions/r4/elastic20.json) melalui elastic20.solve pada torso yang telah dikalibrasi. Level 1–10 tetap memanggil distributed_v2. Level 11–20 mengubah kekakuan per sumbu, redaman, dukungan, jeda dan geser. Baca [koefisien](revisions/r4/levels.json) bersama preset driver asli. Jangan memasukkan angka di atas 10 langsung ke pembaca lama. Ukur regangan gabungan, penambat, volume, pemulihan, kontak dan inversi pada setiap motion. Level 20 melampaui batas 41% pada Gratia.

## Dual-Scale · PHY-05 hingga PHY-07

Ikuti [Production Runner](knowledge/PRODUCTION_RUNNER.md) untuk memilih backend eksperimental di tahap persiapan, sebelum bake dan pengemasan. Legacy tetap fallback. Lihat [bukti sintetis](knowledge/PHY06.md). Rig berbobot linear, panel terdaftar dan Cycles CPU telah diuji pada fixture. Karakter, kostum aktual dan persetujuan artistik karakter masih tertunda. Hentikan validasi karakter bila aset dan hak tidak memenuhi syarat. Verifikasi SHA-256 input dan kandidat, status verified.json serta QC scene lengkap. Jangan mengirim hasil parsial.

Aktifkan hanya atas pilihan eksplisit. Pakai [registri dual_scale/v1](knowledge/registries/artist.json) sebagai sumber GMI (General Motion Intensity), IMI (Internal Motion Intensity) dan IMA (Internal Motion Area). Ketiganya menggantikan kontrol utama hanya di backend ini. Primary 1–10, ekstrem 11–20 memerlukan opt-in tersendiri. OFF terpisah dari Level 1. Jangan mengekspos persistence. Preset PHY04_B_APPROVED = 8/8/5, disetujui pada geometri sintetis. Jangan ubah Elastic 1–20, Body Size, Body Shape atau Bounce. Jangan menumpuk dua backend.

Ikuti [kalibrasi dan batas](knowledge/PHY05.md) serta [pemulihan](knowledge/RECOVERY.md). Verifikasi izin, status dewasa, volume, kelompok rig dan panel pada salinan terisolasi. Tolak input tanpa kalibrasi. Laporkan nilai diminta, hasil efektif, saturasi dan kegagalan. Uji frekuensi tujuan, strain, volume, inversi, penambat, kontak dan kesetaraan sesudah reload. Kombinasi 10/10/10 pernah gagal pada 120 Hz. Jangan promosikan ke produksi tanpa validasi karakter dan review.

## Body Size · relative_v1

Gunakan [tabel resmi](revisions/universal/relative_v1.json) hanya saat versi relative_v1 dipilih. Rumus target_volume_ratio = 0,5 + 0,1 × level. Persentase mengukur volume lokal terhadap PMX asli. Jangan memakainya sebagai pengali panjang atau skala tubuh global. Kontur asli memakai Body Shape 5. Preset historis Bentham tetap menggunakan definisinya sendiri.

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Volume lokal | 60% | 70% | 80% | 90% | 100% | 110% | 120% | 130% | 140% | 150% |

## Production 002 · Gratia NewYear67

Owner menyetujui hasil akhir Midnight Royal Celebration dan melaporkan render Vast.ai berhasil. Ikuti [R5](knowledge/R5.md), [profil terkunci](revisions/r5/gratia.json), [registri](revisions/r5/registry.json) dan [manifes](revisions/r5/recovery-manifest.json). Pertahankan Body Size 10 (150% volume lokal), Shape 6, Elastic 15/20, Bounce OFF, Hair 7, Cloth dan Accessory 8, telinga R1 +2 dan paha R1 +1. Kunci rig, geometri, ekspresi, gerak, kamera dan timing F000–239. Pertahankan Cycles, Cinzel Bold sebagai mesh, puding asli, jam astronomi dan grafis 3D. Evaluasi kontak F141–156, jejak F184–201, perayaan F202–239, senyum penutup serta sorotan pada F239. Gunakan MP4 raster CPU untuk gerak dan still Cycles untuk material.

Gunakan ZIP R5 privat secara langsung sesudah persetujuan visual akhir. Periksa SHA-256 dan ekstrak. Lihat [prosedur Vast.ai](revisions/r5/VAST.md). Scene.blend sudah menyimpan material, aksi, tekstur dan panggung. Tidak ada tahap P2.5 terpisah. Produksi memakai Blender 5.2.6, High, satu GPU, OptiX lalu CUDA sebelum ada frame produksi, PNG 0000–0239, MP4 H.264 tanpa audio. Pertahankan frames/ beserta kunci backend dan berkas verifikasi untuk resume. Jangan memulai sewa, billing, render produksi atau publikasi secara otomatis.

Untuk karakter lain pilih versi kontrol secara eksplisit. Pisahkan skala historis dari relative_v1. Tentukan carrier, batas area, lapisan, pin dan proksi volume dalam ruang rig baru. Validasi satuan dan masker PMX. Uji jangkauan tangan, dukungan properti, titik gigitan, visibilitas dan batas kamera sepanjang gerak. Periksa geometri sesudah membuka ulang scene. Bedakan uji proxy, pemeriksaan permukaan, observasi preview ringan dan render engine terpilih. Simpan media serta aset di penyimpanan privat. Dilarang mendistribusikan ulang NewYear67. Izin komersial tidak terkonfirmasi.

Sebelum mengatur intensitas, ukur simpangan mesh dalam ruang induk sepanjang klip. Pisahkan area bebas, penambat, struktur dan bagian tertutup. Audit kontribusi rig, pakaian, collider, jeda dan pemulihan. Perubahan ukuran memerlukan evaluasi ulang proksi volume, lapisan, tumbukan dan hasil bake. Validasi gerak bersama dan kesetaraan geometri setiap scene setelah berkas dibuka ulang. Laporkan persilangan segitiga, kandidat terlihat dari kamera dan artefak yang terkonfirmasi secara terpisah. Sampel still terbatas tidak membuktikan kestabilan seluruh klip.

## HAIR-07.2 · Kalibrasi karakter gerak

Owner menilai C2 dan C3 menjanjikan dan gerak A lebih menonjol. Belum ada persetujuan. Gunakan [prosedur hierarkis](knowledge/HAIR072.md) hanya atas permintaan. Pulihkan A dan C3, bandingkan proyeksi tanpa gerak kepala, kecepatan, lag, ayunan bersama, gerak relatif, regangan serta pemulihan per wilayah. Pisahkan beban melalui proyeksi massa sebelum XPBD. Pertahankan tujuh kontrol lama. Verifikasi 29 kelompok, kontak pada pose yang sama dan bake terpisah 30 fps. Tahan merge dan promosi preset sampai keputusan owner.

## HAIR-07.1 · Kelenturan pangkal dan respons regional

Tidak satu pun kandidat HAIR-07 mendapat persetujuan visual. Owner melihat B dan C hampir diam serta A masih kaku. Gunakan [alur eksperimen](knowledge/HAIR071.md) dan full_length_v1 hanya bila dipilih. Pertahankan profil historis, B HAIR-05 dan C HAIR-06. Periksa kelompok terkunci, tengkuk dan helai bebas, lokasi u = 0, redaman, beban, kontrol Proximal Flexibility serta pengaruh koreksi regangan. Bandingkan RMS pada 10/25/50/75/100% dan kontak aktual per frame. Tinjau video dengan pembesaran seragam. Tunggu keputusan owner sebelum integrasi.

## HAIR-07 · Dinamika rambut eksperimental

Gunakan [prosedur dinamika](knowledge/HAIR07.md). Owner memilih geometri sementara HAIR-05 B dan material HAIR-06 C termasuk transparansi selektif. Tunda warna, shading dan detail ke SHD. Verifikasi Base, rig, UV, profil, guide dan hak aset. Pisahkan gerak carrier dari delta rambut. Bandingkan legacy, XPBD regional dan distribusi berkopel dengan input identik pada 60/120 Hz. Bake satu kali dari 120 Hz ke 30 fps. Periksa akar, tekuk, kontak guide dan segitiga terhadap pose sama, mata, transfer, reload dan determinisme. Pertahankan C HAIR-06 tanpa dinamika bila gagal. Enam kontrol bersifat opt-in. Tunggu keputusan visual sebelum integrasi.

## HAIR-06 · Warna, pantulan dan visibilitas alis

Gunakan [prosedur material](knowledge/HAIR06.md) dan manifest privat. Cocokkan B HAIR-05 pilihan owner sebagai A. Pertahankan seluruh geometri. Verifikasi enam atribut, arah atlas, alis dan kanal mask per slot sebelum menyesuaikan profil. Kunci kamera, cahaya, pose dan manajemen warna. Pisahkan koreksi warna, shader B, dua teknik alis dan detail C. Periksa fallback, mesh, rig, graf setelah reload dan perubahan antarframe. Gunakan A bila tidak yakin. Pisahkan persetujuan visual dari QC. Jangan mengaktifkan preset global atau menggabungkan branch saat review tertunda.

## HAIR-05 · Rekonstruksi geometri opt-in

Pulihkan [input privat](knowledge/HAIR05.md) sesuai manifest. HAIR-04 B hanya baseline sementara A. Bekukan kamera dari landmark nonrambut, mask dan material HAIR-03 B. Petakan kelompok dan titik ikat, pisahkan observasi dari perkiraan, lalu jalankan revisions/hair05/run.py di folder baru. B memakai koreksi berjangkar, C mengganti kelompok terpilih dan D membangun semua lapisan. Periksa dahulu kontak, UV, pose, proyeksi dan siluet pada sudut cadangan. Bandingkan clay, detail serta turntable A/C. Pertahankan PMX asli sebagai fallback. Owner memilih B untuk HAIR-06. Kesetaraan geometri masih tertunda.

## HAIR-04 · Geometri lokal opt-in

Owner menerima arah shading B HAIR-03. Untuk [koreksi geometri](knowledge/HAIR04.md) gunakan salinan scene itu sebagai A. Verifikasi manifest dan 17 acuan privat Gratia. Untuk karakter lain petakan ulang sesuai topologi, rig, kamera dan hak aset. Jalankan revisions/hair04/run.py pada direktori baru. Kunci kamera dari landmark nonrambut, tinjau ID dan korespondensi lintas sudut, sisihkan sudut validasi. Pertahankan area ambigu. Periksa mata, drift, kontak, pose, reload, reset dan checksum. B HAIR-04 direkomendasikan untuk tinjauan saja. PMX asli tetap fallback. Pisahkan geometri dari shader, rekonstruksi dan dinamika. Hentikan sebelum merge dan tunggu keputusan visual.

## HAIR-03 · Material rambut opt-in

Owner memilih A asli pada HAIR-02 dan menolak B/C rekonstruksi. Untuk [peningkatan material](knowledge/HAIR03.md), mulai dari salinan privat A. Periksa lisensi, hash, landmark, arah UV, normal dan mask. Uji kamera dan cahaya sebelum memutuskan perubahan bentuk. Kunci kontrol untuk A asli, B material, C material dengan detail permukaan. Gunakan Cycles CPU dan slot rambut terverifikasi. C tidak mengubah geometri pada Gratia. Periksa digest mesh, rig dan graf setelah reload dan rebuild. Pulihkan material asli bila ada regresi. Angka eksperimen tetap internal. Tunggu penilaian artistik sebelum merge atau perubahan default. Dinamika dan SHD global tetap tertunda.

## HAIR-02 · Rekonstruksi multi-sudut

Gunakan [panduan evaluasi](knowledge/HAIR02.md) hanya pada salinan privat berizin. Pisahkan kepala, rambut dan aksesori serta simpan indeks sumber dan rig. Validasi field blueprint terhadap v1, periksa arah kulit kepala, jalur kepangan, hubungan induk, diameter dan kurva ujung. Kunci pose, kamera dan cahaya lintas A asli, B parsial, C hibrida penuh. Ukur mask terlihat pada referensi aktual. Laporkan bagian hasil inferensi, kontak mesh, radius serat dan digest reload. Kembalikan ke PMX bila hasil belum disetujui. Keputusan di atas berlaku untuk Gratia. Rekonstruksi tetap terpisah.

## HAIR-01 · Geometri rambut opt-in

Gunakan [kontrak HAIR-01](knowledge/HAIR01.md) dan [pemulihan](knowledge/RECOVERY.md#hair-01) pada salinan karakter berizin. Validasi schema dan ruang kepala sebelum memilih A untuk poligon lama, B untuk region pilihan atau C untuk blueprint lengkap. Pisahkan pilihan mode dari mesh, groom dan hybrid. Verifikasi parting, arah, hairline, mask, pin dan jarak kepala. Jalankan AnyHair hanya pada host terisolasi memakai versi terkunci dan scalp UV eksplisit. Periksa kontak sesudah impor serta reload. Pertahankan PMX dan dinamika lama sebagai fallback. Hasil fixture hanya berlaku pada HAIR-01. Lihat HAIR-02 untuk validasi pada karakter.
