# Gratia NewYear67 · Midnight Royal Celebration

Paket privat untuk owner. Gunakan setelah persetujuan artistik. Tidak ada audio. Durasi 8 detik, frame 0–239, 30 fps, 1080 × 1920. Jangan sebarkan paket, scene, model atau data gerak.

## Produksi

Gunakan Linux x86_64, misalnya Ubuntu 22.04/24.04 dengan satu NVIDIA RTX terlihat, driver NVIDIA mutakhir, akses internet untuk instalasi perangkat lunak, serta akses root dalam container bila paket sistem belum tersedia. Sediakan ruang kosong sekitar 12 GiB setelah ekstraksi. Untuk satu GPU, VRAM 16 GiB atau lebih adalah rekomendasi awal yang belum diuji. Seluruh aset sudah ada di dalam scene.

Ekstrak ZIP. Dari direktori yang memuat folder hasil ekstraksi, jalankan sekali.

```bash
bash Gratia-NewYear67-Final/run
```

Unduh **Gratia-NewYear67-Final/Final.mp4** dan **Final.mp4.sha256** setelah muncul pesan Verified. MP4 H.264 BT.709 yuv420p tanpa musik, siap untuk penambahan audio secara terpisah. Perintah tidak mengelola instance, tidak memesan GPU dan tidak menghentikan penagihan penyedia. Owner mengendalikan instance serta biayanya.

## Pemulihan

- Ulangi perintah yang sama di folder yang sama setelah gangguan. Pertahankan frames/ bersama backend.json, setiap PNG dan berkas .sha256. Frame yang lolos pemeriksaan akan dipakai kembali. Berkas sementara atau rusak dibuat ulang. Jangan gabungkan folder dari mesin atau paket lain.
- Runner memverifikasi SHA256SUMS.txt dan memakai kunci dari seluruh manifes. Perubahan paket atau backend ditolak untuk urutan yang sudah dimulai. Pulihkan berkas asli atau ekstrak ZIP di folder baru jika harus berganti backend. Jangan menonaktifkan pemeriksaan.
- Renderer mencoba OptiX, kemudian CUDA bila deteksi atau smoke awal gagal. Runner tidak beralih ke CPU untuk produksi. Jika runtime GPU berhenti paksa, periksa driver, akses GPU dan log sebelum melanjutkan. Statistik waktu serta sampel memori sesudah frame tersimpan di frames/events.jsonl.
- Satu smoke 108 × 192 di F150 terpisah dari rangkaian PNG. Tidak ada benchmark terpisah. Untuk memeriksa MP4 dari folder paket gunakan `bash run --verify`. Mode `--check` hanya membuka dan memeriksa scene. Mode `--smoke-cpu` hanya merender smoke kecil dan tidak menulis ke frames/.
- Gunakan Blender 5.2.6 LTS. Runner menyiapkan roda biner resmi bpy untuk CPython 3.13 dengan uv, FFmpeg dan pustaka sistem. Jika Python 3.13 belum tersedia, uv mengunduh runtime. Scene tidak memerlukan repositori, font, plugin, plate eksternal atau proses bake. Saat dibuka manual, matikan autoexec. Kamera produksi sudah aktif.

## Profil dan batas

Profil High R6.1 memakai 128 sampel maksimum, minimum 12, ambang 0,018 dan OpenImageDenoise. Jalur cahaya disesuaikan untuk lapisan transparan rambut dan logam. Lihat Render-Profiles.json serta Artist-Controls.json. Validasi GPU dan biaya aktual belum tersedia. Periksa hasil akhir sebelum mengunggah ke layanan lain.

Gratia MMD · SheepyLord / Happy Elements K.K. NewYear67 · motion, camera dan props oleh ⑨依くん. Gacha Setup 3.9.6. Cinzel Bold · The Cinzel Project Authors, SIL OFL 1.1, lihat assets/Cinzel-OFL.txt. Izin komersial aset belum terkonfirmasi. Periksa hak publikasi hasil secara terpisah.
