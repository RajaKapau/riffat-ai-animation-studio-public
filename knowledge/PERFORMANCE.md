# OPT-01–05 · Efisiensi produksi

## Bukti dan batas

Pemilik melaporkan V3 High, 575 frame, 3,213 jam (20,12 detik/frame), USD 0,398, puncak 2163 MiB pada RTX 3080 20 GB OptiX. CPU tinggi dan GPU kadang mencapai 94–99%. Tanpa log instance, durasi tiap tahap dan penyebab utilisasi rendah belum diketahui. Lihat [kunci produksi](PRODUCTION.md).

Audit sumber R6.1 menemukan satu proses Blender per profil, frame berurutan, persistent data aktif, sampling adaptif High 128/minimum 12/0,018 dan OIDN CPU. Setiap frame menunggu proses Python baru untuk membaca plate, mengimpor NumPy/OpenCV, menggabungkan MG-B dan menguji receipt. Encode memvalidasi semua PNG dua kali sebelum FFmpeg. Runner baru memakai satu proses komposit sinkron per batch, menunggu validasi sebelum memakai ulang plate, dan menghilangkan pemindaian awal yang duplikat. Pemeriksaan sebelum encode, decode akhir, SHA dan resume tetap berlaku.

## Pengukuran CPU lokal

Jalankan dari root dengan venv aktif dan Blender 4.3.2. Gunakan direktori keluaran baru untuk menyimpan pengukuran.

- `python tools/opt_benchmark.py` membandingkan persistent off lalu on pada dua thread, 96², 2 sampel, tanpa denoise. [Data per frame](../validation/opt-cpu.json) mencakup waktu frame_set dan render sampai PNG, serta RSS puncak tiap proses. Enam pasangan identik untuk piksel 16 bit, geometri evaluasi viewport, pose dan fingerprint material. Kubus bevel dua frame 0,703 → 0,484 dtk render, RSS 243,6 → 231,9 MiB. Grid dengan rig, shape key, cloth, subdivisi, hair dynamics dan tekstur empat frame 0,904 → 1,008 dtk, RSS 270,2 → 279,4 MiB. Satu putaran termasuk pemanasan. Pertahankan opsi off jika memori atau waktu memburuk.
- `OPENBLAS_NUM_THREADS=1 python revisions/bentham/r61/test_performance.py` mengukur empat komposit 1080 × 1920 dengan plate RGBA16 acak tetap dan latar berbeda, termasuk startup dan pemeriksaan. Proses terpisah 3,620 dtk, proses bersama 2,630 dtk, empat SHA PNG sama. Urutan tetap dan cache OS dapat memengaruhi hasil. Tidak ada proyeksi penghematan produksi dari angka ini.
- Smoke melalui controller dan worker dengan kubus sintetis sementara pada F351, dua thread, 216 × 384 berjalan sampai receipt. Dalam satu log Blender, sampling mulai 0,01 dtk, Finished 0,27 dtk, Saving 0,70 dtk. I/O layak diukur ulang pada storage target. GPU dan VRAM tidak tersedia di mesin ini.

## Membaca profil dan memilih tindakan

Gunakan scripts/performance.py dari paket r61 untuk kebijakan perangkat, thread, inventory, log dan proses media. Kunci karakter, timing, hak dan jumlah material tetap di adapter worker V3. Untuk proyek lain gunakan validasi sendiri dan proses media yang menerima satu array argumen JSON per baris dan menjawab satu objek metrik setelah verifikasi.

| Tahap | Bukti yang dicari dan tindakan |
|---|---|
| Preparation | build.py memuat scene native dengan koreksi vertikal G30 yang sudah dibake. Background MG-B sudah dibekukan. Jangan menghitungnya lagi. Catat hash input, versi Blender, fps dan rentang cache untuk setiap bake baru. |
| CPU dan depsgraph | evaluation_s mengukur frame_set. Evaluasi ulang saat render termasuk render_plate_s. Inventory menghitung mesh dasar unik, armature, modifier aktif render, kurva dan shape key. Jika mahal, profilkan deformasi di salinan. Bandingkan koordinat, indeks, pose dan kontak sepanjang transisi sebelum mempertimbangkan bake. Hindari decimation atau penyederhanaan kurva otomatis. |
| Hair dan fabric | Inventory point cache bersifat indikatif. Periksa validitas, rentang dan dependensi simulasi. Untuk simulasi live, jalankan berurutan dari awal atau bake tervalidasi sebelum lompat frame atau resume. Jangan menganggap status baked menjamin cache cocok. |
| Sinkronisasi | Bandingkan frame dingin dan hangat untuk update mesh, BVH, shader, kernel dan device. Jumlah gambar, node dan lampu hanya indikator. Ukur biaya loading tekstur dan transfer CPU–GPU dengan profiler bila jeda besar. Jangan mengecilkan tekstur, mengganti shader atau mengurangi cahaya berdasarkan hitungan. |
| Render | render_plate_s mencakup Cycles, OIDN CPU, compositor Blender dan tulis PNG. blender_log_s merekam waktu kemunculan pertama label dari log Blender, kecuali save_duration yang merupakan durasi. Label bisa absen, dibulatkan atau tumpang tindih. Jangan menjumlahkannya sebagai waktu kernel atau transfer. |
| Media | compose_s mencakup komunikasi, baca background, read_merge_s dan png_receipt_s. Dua nilai terakhir mengukur baca/merge plate dan penulisan/validasi. Encode mencetak durasi total termasuk validasi. Pertahankan RGBA16, shadow, grade, FFmpeg dan QC audio. |

Belum ada bukti bahwa bake baru, perubahan denoiser atau pengurangan kompleksitas scene lebih efisien pada kualitas sama. Pertahankan sumber dan cache asli. Bandingkan biaya persiapan ditambah seluruh penggunaan ulang sebelum menerima perubahan.

## Satu sesi GPU setelah izin

1. Gunakan satu RTX yang sudah disetujui, tarif aktual dan batas pengeluaran yang disetujui. Siapkan paket berizin dengan pack.py terbaru, verifikasi hash, jalankan preflight. Jangan gunakan manifest lama dengan skrip baru. Hentikan bila perangkat, kapasitas atau integritas gagal.
2. Dalam dua direktori paket terpisah pada host yang sama jalankan `bash run benchmark --profile high --device optix --rate "$RATE"` dengan tambahan `--single-use-media` untuk kontrol dan tanpa tambahan untuk kandidat. Pertahankan thread sama. Enam frame F016/110/334/351/490/503 per varian, total 12. Pada rerata historis sekitar empat menit render ditambah overhead. Jangan jalankan compare lintas kualitas. Bila OptiX gagal, hentikan dan gunakan CUDA untuk kedua varian hanya bila anggaran cukup.
3. Catat backend aktif, versi driver, durasi dingin, rerata hangat, waktu dinding, RSS, VRAM, error dan biaya. Periksa log untuk fallback CPU. Cocokkan PNG, tinjau setiap selisih pada 100% termasuk mata, rambut, kain, rotasi, rim, bayangan dan MG-B terhadap V3. Hentikan promosi saat ada selisih tak terjelaskan, gagal resume, tekanan memori atau regresi. Bila noise waktu lebih besar dari selisih, laporkan inkonklusif. Jangan klaim peningkatan universal dari satu host.
