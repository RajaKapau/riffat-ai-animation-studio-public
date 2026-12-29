# DEV-02.1 · Fleksibilitas elastis

**Status visual Bentham BLOCKED.** Paket resmi `Bentham-Final-V3-VastAI.zip` tidak tersedia saat pengukuran. Tidak ada preview karakter, penilaian clipping kostum atau persetujuan artistik untuk skala ini. DEV-01 telah disetujui pemilik dan ditutup. Baseline produksi V3 tetap utuh.

## Memilih level pada salinan karakter

Ikuti [alur persiapan DEV-02](ADAPTIVE.md). Gunakan salinan [preset](../revisions/universal/capabilities.json) per mesh. Fitur mati secara default. Jika diaktifkan tanpa mengubah preset, Level 3 mereproduksi kandidat B lama. Huruf B pada rencana preview baru berarti Level 8.

```python
elastic = cfg['elastic']
elastic.update(enabled=True, centers=centers_local)
elastic['parameters'] = {'elastic_flexibility': level, 'reference_radius': R}
# Opsional bila ada grup penambat pada mesh
elastic['anchor_group'] = group_name
```

Gunakan bilangan bulat 1–10. R positif adalah panjang acuan lokal dalam unit koordinat mesh, bukan perintah mengubah ukuran mesh. R baku satu. Gunakan origin dan sumbu bind yang sama untuk titik, mesh dan carrier. Tentukan carrier atau tulang lewat argumen prepare. Gunakan gerak primer tanpa menambahkan respons lama dua kali. Tidak ada penulisan kanal ukuran, bentuk, Bounce, pose atau waktu. Tiap level harus dimulai dari sumber yang sama.

Grup penambat opsional memakai bobot vertex dari 0 (bebas) sampai 1 (terkunci). Vertex tanpa bobot bebas. Gunakan transisi bertahap. Dengan bobot w dan hambatan h, pengaruh dikalikan (1−w)/(1+(h−1)w). Penambat penuh tetap diam dan penambat parsial lebih lentur pada level tinggi. Gunakan null jika tanpa grup. Tolak kontrol tanpa daerah pengaruh. Periksa ulang hasil setelah skinning.

[Mapping](../revisions/universal/flexibility.json) mengubah penguatan percepatan translasi dan perubahan rotasi, kekakuan serta redaman tiga sumbu, radius pengaruh, hambatan penambat, batas perpindahan dan regangan. Pengali spring dan damper bekerja pada vektor anisotropik [dasar](../revisions/universal/elastic.json). Kekakuan lebih rendah meningkatkan kelenturan dan memperpanjang pemulihan. Dukungan lokal memakai 1,35 × R × support. Travel adalah batas perpindahan dalam satuan R. Mulai Level 4, cakupan tumpang tindih digabung secara halus dengan 1−∏(1−bobot). Koreksi volume mengikuti distribusi baru dan tetap menghormati penambat, dengan toleransi fraksional 0,001. Tanpa gaya, tidak ada orbit atau sumber osilasi.

Konfigurasi lama tanpa elastic_flexibility tetap memakai jalur mentah DEV-02. Nilai eksplisit seperti radius, max_displacement, max_strain dan penguatan yang dimasukkan bersama level menimpa hasil mapping. Untuk perbandingan adil gunakan hanya level dan reference_radius serta pengaman yang memang diperlukan. Parameter lama yang menetapkan batas absolut sama pada setiap level dapat menutupi perbedaan.

## Bukti numerik CPU

[Data](../validation/dev021.json) memakai bola sintetis beradius R, 1.106 vertex, 2.208 segitiga dan dua penggerak pada 30 fps. RMS adalah akar rerata kuadrat panjang perpindahan seluruh vertex selama 90 frame aktif gerak gabungan. Ini ukuran gerak permukaan, bukan batas konfigurasi. Fase pemulihan memakai 60 frame berikutnya.

| Level | Karakter respons | RMS (% R) |
|---:|---|---:|
| 1 | Hampir kaku | 0,057 |
| 2 | Rendah | 0,676 |
| 3 | B lama | 2,222 |
| 4 | Sedang rendah | 2,861 |
| 5 | Menengah | 4,079 |
| 6 | Sedang tinggi | 5,502 |
| 7 | Tinggi | 7,157 |
| 8 | Sangat tinggi | 9,785 |
| 9 | Ekstrem | 13,245 |
| 10 | Maksimum uji | 17,064 |

Level 3 sama persis dengan kontrol dan koordinat kandidat B yang tersimpan untuk 150 frame gabungan. Uji regresi juga membandingkan parameter B lama secara langsung. Seluruh kenaikan RMS bertetangga melewati ambang beda 5% pada kasus gabungan. Level 7–10 diuji pula pada kondisi diam, vertikal, lateral, pengereman, rotasi, pembalikan dan gerak tak beraturan. RMS tiap pola aktif meningkat. Idle tetap nol.

| Kandidat | Level | Puncak (% R) | Langkah antarframe (% R) | Regangan (%) | Drift volume (%) | Pulih (frame) | Jeda rem (frame) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 7 | 32,26 | 11,80 | 19,99 | 0,00098 | 28 | 3 |
| B | 8 | 38,21 | 15,12 | 23,85 | 0,00098 | 31 | 3 |
| C | 9 | 46,11 | 19,42 | 30,51 | 0,00100 | 43 | 4 |
| D | 10 | 55,48 | 23,96 | 37,60 | 0,00147 | 50 | 4 |

Nilai maksimum dari delapan pola. Pulih berarti seluruh vertex kembali dalam 0,1% R sampai akhir sampel. Jeda rem dihitung sampai puncak setelah berhenti mendadak. Pada gerak gabungan, proporsi vertex yang bergeser lebih dari 0,1% R mencapai 67,6 / 71,0 / 74,3 / 77,4 persen. Jumlah sampel titik yang menyentuh batas perpindahan adalah 1 / 2 / 5 / 8. Level 10 paling berisiko terlihat terpotong atau bertabrakan. Mulai tinjauan visual dari Level 8 untuk respons sekitar 4,4 kali RMS Level 3 dengan pemulihan sekitar satu detik. Ini rekomendasi uji, tanpa perubahan default.

Tidak ada pembalikan segitiga atau lipatan radial terdeteksi pada sampel bola. Uji kontak tambahan memaksa bidang y ≥ −1,01 R, tanpa penetrasi terukur. Blender 4.3.2 CPU menghasilkan koordinat identik pada dua bake 45 frame untuk tiap level tinggi dengan grup penambat. Transformasi asli dan vertex terkunci tetap sama. Solver memerlukan satu shell tertutup yang terhubung. Bidang lokal serta pemeriksaan radial bola tidak menjamin bebas self-intersection, kontak objek bergerak atau clipping antar-subframe pada rig nyata.

## Reproduksi dan validasi berikutnya

Dari root dengan venv tes aktif dan folder tujuan baru, jalankan tanpa Python -O.

```bash
python tests/check.py
OPENBLAS_NUM_THREADS=1 python revisions/universal/flexibility_qc.py hasil-baru.json
OPENBLAS_NUM_THREADS=1 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P revisions/universal/check_flexibility.py -- "$PWD/.venv/bin/python"
```

Setelah [verifikasi paket](RECOVERY.md), gunakan salinan scene untuk menentukan area, carrier, penambat dan kompatibilitas topologi. Periksa pemisahan G30 dan respons sebelumnya sebelum bake. Pilih satu segmen 90–150 frame dengan perubahan arah, rotasi, gerak lateral dan percepatan. Beri konteks gerak sebelum segmen agar inersia awal sesuai. Gunakan kamera, lampu dan koreografi yang sama untuk empat MP4 A–D pada 30 fps serta komparasi 2×2. Tinjau kontak dan stabilitas sebelum meminta keputusan artistik. Jangan mengubah V3 atau mengaktifkan level tinggi secara default.
