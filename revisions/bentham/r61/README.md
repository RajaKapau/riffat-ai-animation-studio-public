# Bentham Final V3 · Vast.ai

Paket privat, default produksi V3 High. Jalankan pada **satu RTX** terlihat dengan Linux x86-64 Ubuntu 22.04/24.04, Python 3.10–3.12, driver NVIDIA ≥535 yang kompatibel dengan image, CUDA dan OptiX. Mulai dengan VRAM 16 GB nominal atau lebih, RAM 32 GB, 4 vCPU, 30 GB disk kosong persisten. Pilih image tepercaya dengan dukungan NVIDIA Container Toolkit termasuk libnvoptix. Gunakan SSH privat, tanpa port aplikasi. Pastikan izin pemrosesan pada host pihak ketiga. Tidak perlu Git, token, API atau integrasi Vast.ai.

## Transfer

Gunakan ZIP utuh **atau** seluruh pecahan dan manifest di folder yang sama. Jika memakai pecahan, jalankan di direktori khusus tanpa pecahan lama.

```bash
grep -E '\.zip\.[0-9]{3}$' SHA256SUMS.txt | sha256sum -c -
cat Bentham-Final-V3-VastAI.zip.[0-9][0-9][0-9] > Bentham-Final-V3-VastAI.zip
grep -E '\.zip$' SHA256SUMS.txt | sha256sum -c -
```

Setelah ada izin dan instance, gunakan host dan port SSH pada panel Vast. Contoh dari mesin transfer tepercaya atau terminal Cloud yang memiliki akses. Ganti HOST dan PORT. Pastikan /workspace berada pada volume yang akan disimpan.

```bash
scp -P PORT Bentham-Final-V3-VastAI.zip SHA256SUMS.txt root@HOST:/workspace/
ssh -p PORT root@HOST
cd /workspace
grep -E '\.zip$' SHA256SUMS.txt | sha256sum -c -
python3 -m zipfile -e Bentham-Final-V3-VastAI.zip .
cd Bentham-Final-V3
bash run setup
```

 Setup memverifikasi manifest, memasang dependensi sistem lewat apt jika root, membuat .venv, memakai Blender 4.3.2 yang sudah ada atau mengunduh distribusi resmi dengan SHA-256 dari download.blender.org. Dibutuhkan internet saat instalasi. Jika unduhan diblokir, sediakan Blender Linux resmi terverifikasi di PATH atau .tools/blender-4.3.2-linux-x64/blender. Hindari build tanpa Cycles RTX dan OIDN. Driver milik host. Setup tidak mengganti driver. Ulangi preflight dengan `bash run preflight`. Uji CPU terpisah memakai `bash run setup --cpu` lalu `bash run smoke` jika belum ada GPU. Smoke hanya F351, 216 × 384, dua sampel tanpa denoise.

## Benchmark opsional hanya dengan persetujuan terpisah

Benchmark berhenti setelah F016, F110, F334, F351, F490 dan F503 per profil. Periksa render/benchmark/{standard,high}/ untuk PNG, report.json dan log. Bandingkan mata, rambut, tenun, rotasi, bayangan dan rim V3 pada zoom 100%. Masing-masing hasil memuat waktu inisialisasi, Cycles termasuk compositor Blender, komposit MG-B eksternal, penggunaan dan puncak VRAM teramati. Polling nvidia-smi sekitar 0,5 detik dapat melewatkan lonjakan dan menghitung proses lain. Estimasi memisahkan pemanasan pertama dari rerata frame berikutnya. Biaya tidak mencakup instalasi, idle, encoding, storage dan transfer. Denoise OIDN memakai CPU, Cycles memakai RTX. Tidak ada opsi fallback render produksi ke CPU.

Default OptiX berhenti jika tidak tersedia. Opsi eksperimental `--device auto` mengizinkan CUDA saat deteksi OptiX gagal. Gunakan backend yang sama saat resume. Jangan mencampur backend dalam satu sequence. Opsi profil tersedia untuk semua perintah. Default high 128 sampel, standard 64, ultra 256. File presets/profiles.json memuat batas dan ambang adaptif. Periksa VRAM dan kualitas aktual sebelum memutuskan.

## Setelah keputusan produksi terpisah

```bash
bash run render --profile high
# Jika terputus, gunakan volume, paket, profil dan perangkat yang sama
bash run resume --profile high
bash run verify --profile high
bash run encode --profile high --hq
bash run verify --profile high
```

Satu runner pada satu waktu. Render dan resume memvalidasi checksum, profil, dimensi dan decoding, lalu hanya mengerjakan PNG yang hilang atau rusak. Jangan menjalankan dua proses pada direktori yang sama. Lihat progres dengan `tail -f render/sequence/high/events.jsonl` dan blender.log. Kesalahan menghentikan proses. Perbaiki penyebab lalu resume. Setelah mengulang frame, ulangi encode. Jangan memindahkan PNG tanpa berkas .sha256 pendamping. Jika instance diganti, pulihkan seluruh render/sequence/high dan paket yang sama dari salinan privat. Disk sementara dapat hilang saat instance dihancurkan.

Hasil akhir di render/sequence/high/. Encode biasa menghasilkan Final.mp4 (CRF 17), --hq menghasilkan Final-HQ.mp4 (CRF 14). Keduanya H.264, yuv420p, AAC, faststart. Frame PNG sumber dipertahankan. Verify mengecek 575 PNG dan MP4 yang sudah ada. Unduh dan cocokkan hash sebelum melepas volume. Jalankan pada terminal transfer.

```bash
scp -P PORT root@HOST:/workspace/Bentham-Final-V3/render/sequence/high/Final-HQ.mp4 .
scp -P PORT root@HOST:/workspace/Bentham-Final-V3/render/sequence/high/Final-HQ.mp4.sha256 .
sha256sum -c Final-HQ.mp4.sha256
```

Lihat ASSET_CREDITS.md, QC_REPORT.md dan DEPENDENCIES.json. Jangan publikasikan paket atau aset.

## OPT-01–08 ditutup

Paket baru menyertakan scripts/performance.py. Gunakan paket baru di direktori terpisah. Jangan menimpa arsip atau checkpoint lama. Default dan fallback High memakai thread scene asli, persistent aktif dan proses komposit per frame. Opsi eksperimental `--reuse-media` dan `--threads 0` mengaktifkan reuse dan penyesuaian kuota CPU secara terpisah. Gunakan `--threads N` untuk batas Blender yang lebih kecil, `--no-persistent` jika memori terbatas, atau `--single-use-media` untuk proses komposit per frame. Thread library lain dapat berbeda. Pilih backend yang sama saat resume karena backend.json mengunci sequence sejak frame pertama. Jika GPU tidak tersedia, batasi pekerjaan ke smoke CPU.

Proyeksi memakai durasi terukur. Tambahkan init_s dan frame pertama sekali, kemudian warm_mean_s × sisa frame. Resume memproyeksikan hanya frame yang diproses kali ini. Untuk satu frame gunakan waktu frame itu sendiri. Gunakan report.json dan events.jsonl untuk memeriksa evaluation_s, render_plate_s, compose_s serta blender_log_s (timestamp relatif, kecuali durasi save_duration). blender_peak_KiB adalah RSS puncak proses Blender. Arsipkan laporan tiap batch produksi sebelum resume. Jangan menambah frame ukur.
