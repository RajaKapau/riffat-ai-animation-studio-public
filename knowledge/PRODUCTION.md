# Ulasan produksi · SYS-06

Laporan owner menjadi sumber keputusan artistik dan hasil produksi berikut. Engineering PASS berlaku pada cakupan regresi dan pemeriksaan terdokumentasi. Persetujuan artistik berlaku per hasil akhir. Keberhasilan runner di host produksi tidak membuktikan kualitas semua permukaan atau performa pada perangkat lain.

Untuk proyek baru lihat [Production Runner](PRODUCTION_RUNNER.md) dan [batas validasi PHY-06/07](PHY06.md). Preset historis tetap berlaku.

## Production 001 — Bentham · APPROVED

- Produksi pertama berhasil diselesaikan menggunakan Cycles dan Vast.ai.
- Owner cukup puas terhadap hasil produksi pertama.
- Kualitas karakter, rambut, shading, physics dan motion masih dapat ditingkatkan.
- Data Instagram menunjukkan retention turun signifikan pada detik-detik awal.
- Sekitar 88,2% views berasal dari Reels tab dan Explore.
- Retention akhir diperkirakan sekitar 3–5% berdasarkan grafik, bukan angka completion resmi.
- Penyebab rendahnya retention belum terbukti secara kausal.
- Kualitas visual saja belum cukup untuk mempertahankan perhatian penonton.

## Production 002 — Gratia NewYear67

- Final Artistic Approval: APPROVED.
- P2.R5 Development Complete.
- Migrasi Eevee ke Cycles Enhanced berhasil.
- Owner menerima kualitas karakter dan komposisi final.
- Rendering Vast.ai berhasil menggunakan RTX 5060 Ti 16 GB, OptiX.
- 240 frame, 1080 × 1920, 30 FPS, 8 detik.
- Waktu rendering sekitar 76 menit.
- Frame terakhir sekitar 18,8 detik per frame.
- Final.mp4 berhasil diverifikasi dan diunduh.
- Tidak diperlukan tahap P2.5 terpisah.
- One-command runner terbukti berhasil pada produksi aktual.
- Performa publikasi Gratia belum tersedia.

## Owner feedback lintas produksi

1. Hair Geometry masih jauh dari kualitas yang diinginkan.
2. Model gratis tidak boleh menjadi batas kualitas produksi.
3. Sistem harus mampu merekonstruksi rambut berdasarkan foto referensi multi-angle.
4. Elastic Dynamics masih jauh dari ekspektasi visual meskipun engineering validation berhasil.
5. Peningkatan level Elastic saja bukan solusi yang cukup.
6. Target Elastic adalah deformasi internal multi-axis yang muncul secara alami akibat gerakan karakter, bukan lintasan melingkar atau oscillation yang dipaksakan.
7. Target shading baru adalah Hybrid NPR–PBR: wajah dan rambut mempertahankan identitas anime, sedangkan kulit tubuh, pakaian dan aksesori dapat memiliki material lebih realistis.
8. Motion template membatasi storytelling.
9. Dibutuhkan unexpected visual events dan chibi animation sebagai tambahan nilai hiburan.
10. Pengembangan harus reusable untuk berbagai karakter dan game, bukan hardcoded untuk Bentham atau Gratia.

Waktu frame terakhir hanya satu observasi. Belum ada pembandingan biaya atau percepatan terkontrol. Untuk menguji hipotesis retention diperlukan data publikasi yang sebanding. Prioritas riset tercatat di [roadmap](../ROADMAP.md).

## Bentham Final V3 · produksi pertama

Pemilik melaporkan 575 frame berhasil dirender di Vast.ai dengan Blender 4.3.2, RTX 3080 20 GB, OptiX dan High 128 sampel maksimum. Encoding berhasil. Pemilik cukup puas dan menyetujui hasil ini sebagai baseline produksi pertama.

| Parameter | Laporan pemilik |
|---|---|
| Estimasi waktu | 3,213 jam |
| Estimasi biaya | USD 0,398 |
| Puncak VRAM | 2163 MiB |
| Keluaran | 1080 × 1920, 30 fps, 575 frame |

Estimasi ini belum dicocokkan dengan tagihan atau log instance. Angka VRAM berasal dari satu pekerjaan. Utilisasi GPU rendah. Kemungkinan hambatan CPU perlu diuji dengan pengukuran tahap demi tahap. Jangan menyimpulkan perangkat yang lebih cepat otomatis memberi biaya lebih rendah.

## Kunci untuk reproduksi

- V3 Cinematic Luxury dengan Pearlescent, L02 V3, AgX High Contrast dan Porcelain Lavender. V2 pernah direkomendasikan saat tinjauan. Keputusan pemilik adalah V3.
- G30, G Natural, F Responsive, Size 7, Shape 1, Hair E, Fabric D. Basis driver 4 dengan koreksi vertikal menghasilkan Bounce 3. Mengubah basis juga mengubah respons lateral.
- CU2/NC, H1 Clearance, Rotation B satu beat. Awal F061, F194, F327 dan F446. Tempo 114,994 BPM. Pertahankan music clock dan titik awal, jangan meratakan waktu seluruh klip.
- MG-B Dynamic Premium. Plate grafis 540 × 960 dibekukan lossless. Warna lingkungan berupa proksi. PNG RGBA 16 bit melewati komposit eksternal kemudian RGB 8 bit untuk encoding.
- Risiko residual lengan pada 28 frame dan strain F351 diwarisi. Periksa F204–212, F319–328 dan F454–466 saat memvalidasi perubahan. Tinjau perubahan terhadap hasil yang disetujui sebelum mengubah fisika.

README dan QC di direktori r61 merekam tahap praproduksi. STATUS.json dan catatan ini memuat keputusan sesudah produksi.

Lihat [audit OPT-01–08](PERFORMANCE.md) untuk bukti CPU sintetis dan pengukuran produksi. Validasi GPU optimasi ditunda. Baseline artistik tetap V3. Paket lama tidak memuat runner baru.
