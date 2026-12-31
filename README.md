# Riffat AI Animation Studio

Pipeline animasi vertikal berbasis Blender untuk persiapan karakter, gerakan dan kamera, simulasi sekunder, material, grafis, pengujian dan produksi berurutan. Baseline pertama [Bentham Final V3](knowledge/PRODUCTION.md) telah dirender dan disetujui pemilik. [STATUS.json](STATUS.json) menyimpan keputusan aktif. Seluruh pengembangan aktif menggunakan [repositori publik](https://github.com/RajaKapau/riffat-ai-animation-studio-public) di branch utama main. Lihat [batas rekonstruksi](knowledge/RECOVERY.md).

## Production 002 · Gratia NewYear67

Owner menyetujui [Midnight Royal Celebration](knowledge/R5.md) dan berhasil menjalankan [runner](revisions/r5/VAST.md) di Vast.ai dengan RTX 5060 Ti 16 GB dan OptiX. Final.mp4 telah diverifikasi dan diunduh. P2.R5 selesai.

## PHY-06/07

[Dual-Scale](knowledge/PHY06.md) tersedia sebagai opsi eksperimental di [tahap persiapan](knowledge/PRODUCTION_RUNNER.md). Legacy Elastic tetap fallback. Pengujian baru terbatas pada rig sintetis. Validasi karakter dan keputusan artistik aktual masih tertunda. [Reproduksi CPU](knowledge/RECOVERY.md#phy-0607).

## SYS-06

Mulai dari [ulasan produksi](knowledge/PRODUCTION.md), [arsitektur Blender/Cycles](knowledge/ARCHITECTURE.md), [parameter](knowledge/registries/artist.json) dan [Open-Source First](THIRD_PARTY_NOTICES.md). [Backlog](ROADMAP.md) menunggu audit ChatGPT.

## Mulai tanpa aset

Gunakan Linux x86-64, Python 3.12, Git dan FFmpeg dengan libx264, AAC dan ffprobe. Jalankan dari root. Pastikan direktori kerja tepercaya.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python tests/check.py
```

Pengujian memisahkan impor tiap revisi, memakai data ukur yang disertakan dan membuat fixture encoding kecil. Tujuh tes historis membutuhkan data eksperimen eksternal. Untuk uji arsip lokal opsional, pasang rclone lalu jalankan `bash infra/test.sh`. Tes itu memakai direktori sementara.

## Mulai dengan aset

1. Baca [manifest](ASSETS.json) dan [pemulihan](knowledge/RECOVERY.md). Pemilik aset dapat memasok paket yang cocok secara lokal. Tanpa paket, tes perangkat lunak tetap dapat dijalankan.
2. Baca [arsitektur](knowledge/ARCHITECTURE.md) untuk memilih bagian yang akan digunakan kembali. Pertahankan struktur direktori karena impor lintas revisi dan validasi hash masih memakainya.
3. Gunakan [petunjuk runner](revisions/bentham/r61/README.md) untuk paket lengkap. Persetujuan visual tidak memberikan izin transfer, biaya atau publikasi.

## Navigasi

- [Panduan agen](AGENTS.md) dan [prosedur teknis](SKILL.md)
- [Indeks pengetahuan](knowledge/INDEX.md) dan [perubahan](CHANGELOG.md)
- [Rencana kerja](ROADMAP.md), [lisensi](LICENSE) dan [dependensi](THIRD_PARTY_NOTICES.md)

Kode asli proyek menggunakan GPL-3.0-only. Hak atas model, musik, gerakan, tekstur dan video tetap terpisah.

## OPT-01–08 ditutup

Engineering PASS. CPU Validation PASS. GPU Validation DEFERRED / NOT TESTED. Production Performance Improvement UNVERIFIED.

Default dan fallback Bentham Final V3 memakai Blender 4.3.2, OptiX High 128 sampel maksimum, persistent data aktif, thread scene dan komposit per frame. Optimasi eksperimental memerlukan pilihan eksplisit. Untuk proyek baru, sesuaikan rig dan aset berizin. Gunakan [pengukuran ringan](knowledge/PERFORMANCE.md) dari frame produksi tanpa benchmark tambahan berbayar kecuali disetujui.

## Modul eksperimental untuk proyek baru

[DEV-01](knowledge/SURFACE.md) memeriksa diskontinuitas normal dan membatasi koreksi ke face yang dipilih. [DEV-02](knowledge/ADAPTIVE.md) membuat koreksi elastis lokal dari gerak utama. Keduanya dapat digunakan terpisah atau bersama pada salinan scene. [Preset](revisions/universal/capabilities.json) menonaktifkan keduanya. Pengujian sintetis CPU lulus. DEV-01 disetujui owner dan ditutup. [Skala DEV-02.1](knowledge/FLEXIBILITY.md) menyediakan level 1–10. Level 3 mempertahankan perilaku B sebelumnya. Owner menerima engineering DEV-02.1 setelah menilai A7–D10. Fleksibilitas numerik meningkat, tetapi efek visual yang diharapkan belum tercapai. [Pengukuran F031–150](validation/dev021-bentham.json) mencatat persilangan kostum pada acuan dan kandidat. Validasi GPU ditunda. Level 9 dan 10 hanya kandidat untuk karakter baru. Belum ada level terpilih. Seluruh level 1–10 tetap opt-in.
