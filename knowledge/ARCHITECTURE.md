# Arsitektur dan batas penggunaan ulang

Jalur untuk satu klip adalah sumber berizin → impor dan pemetaan rig → animasi dasar → koreksi gerak → kamera dan material → scene native → PNG Cycles → komposit → encoding dan QC. Setiap tahap memakai direktori keluaran tersendiri. Banyak skrip historis membaca argumen saat diimpor. Jalankan secara terisolasi. Nama modul lokal yang sama dapat memiliki antarmuka berbeda.

| Lokasi di revisions/ | Tanggung jawab |
|---|---|
| on_demand, scene_runner | Job, validasi hak, pemetaan motion, worker Blender, paket scene dan pengujian impor. Gunakan input serta manifest sendiri. |
| kirana, t02, t03, trend_intake | Prototipe pose, kamera, musik dan perbandingan data sintetis. |
| bentham/r5 | Inspeksi baseline R4 eksternal. Rekonstruksi impor R4 memerlukan kode terpisah. Script lama dapat menulis di direktori skrip. Jalankan salinan terisolasi. |
| bentham/r51 hingga r51c | Bahan native, kontrol ukuran, graf Pearlescent dan profil pencahayaan. Gunakan tekstur berizin. Kanal MRA adalah interpretasi per karakter. |
| bentham/r52, r53, r54, r54a | Kontak, transfer gerak, deformasi terkontrol, cue dan evaluasi framing. |
| bentham/r54b, r54b1, r54b2 | Dinamika sekunder, panduan rambut E dan kain D. Validasi skala, radius dan kontak per rig. |
| bentham/r54c hingga r54d2 | Koreksi collision, kamera CU/NC, edit, H1 dan deformasi permukaan. |
| bentham/r54d3, r54d4 | retime.py, pemetaan lokal B, SLERP, elastisitas F dan respons G. Periksa kontinuitas antarsegmen. |
| bentham/r54e1, r54e2 | apply_bounce.py, graphics.py, stage.frag, materials.py dan profiles.json. Peta UV, warna proksi dan score bergantung pada klip. |
| universal | [DEV-01](SURFACE.md) dan [DEV-02](ADAPTIVE.md) pada tahap persiapan. prepare.py menghubungkan Blender dan solver NumPy/SciPy dalam venv. Hasil berupa salinan mesh dengan koreksi normal lokal atau shape key native. Tidak ada impor otomatis dari runner produksi. |
| bentham/r61 | build.py dan audit.py untuk scene, background.py untuk grafis, pack.py untuk distribusi privat. scripts/run.py mengatur worker.py dan media.py. Sesuaikan pemeriksaan kapasitas dan identitas untuk proyek baru. |

Lihat juga phase09 untuk kontrak job, validation untuk tahapan validasi terdahulu, tools untuk storage, intake dan rekonstruksi. Infra menyimpan utilitas arsip opsional. Gate serta inventory historis mengharapkan manifest, STATUS.json dan bukti eksternal format lama dalam direktori khusus. Jangan gunakan status aktif untuk operasi arsip lama. Jangan jalankan transfer otomatis.

Direktori evidence berisi data numerik terpilih untuk pengujian dan regenerasi. Kolom tabel lama dapat diringkas. Tidak ada animasi skeletal sumber atau scene di dalamnya. Jangan menganggap contoh satu karakter dapat diterapkan tanpa pemetaan ulang.
