# Bentham Final V3 · produksi pertama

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
