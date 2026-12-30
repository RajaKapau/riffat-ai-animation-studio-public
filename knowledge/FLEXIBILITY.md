# DEV-02.1 · Fleksibilitas elastis

**NOT ACHIEVED — DEFERRED TO PRODUCTION 002**

Owner menerima engineering DEV-02.1 setelah menilai A7–D10. Fleksibilitas numerik meningkat, tetapi efek visual yang diharapkan belum tercapai. Produksi Bentham selesai. DEV-01 tetap ditutup dan baseline V3 tetap utuh. Level 9 dan 10 hanya kandidat untuk karakter baru. Belum ada level terpilih. Seluruh level 1–10 tetap opt-in.

## Ekstensi opsional P2.R4

Untuk respons torso 1–20 gunakan [distributed_v2_extended](R4.md) dan [tabel multiplikator](../revisions/r4/levels.json) pada salinan. Pertahankan pembaca dan pengaturan lama untuk skala DEV-02.1 di bawah ini. Level 20 melewati batas regangan lokal gabungan pada Gratia. Jangan menganggapnya aman secara universal.

## Memilih level pada salinan karakter

Ikuti [alur persiapan DEV-02](ADAPTIVE.md). Gunakan salinan [preset](../revisions/universal/capabilities.json) per mesh. Fitur mati secara default. Jika diaktifkan tanpa mengubah preset, Level 3 mereproduksi kandidat B lama. Huruf B pada preview baru berarti Level 8.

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

Nilai maksimum dari delapan pola. Pulih berarti seluruh vertex kembali dalam 0,1% R sampai akhir sampel. Jeda rem dihitung sampai puncak setelah berhenti mendadak. Pada gerak gabungan, proporsi vertex yang bergeser lebih dari 0,1% R mencapai 67,6 / 71,0 / 74,3 / 77,4 persen. Jumlah sampel titik yang menyentuh batas perpindahan adalah 1 / 2 / 5 / 8. Level 10 paling berisiko terlihat terpotong atau bertabrakan. Perbandingan sintetis ini tidak menentukan pilihan artistik.

Tidak ada pembalikan segitiga atau lipatan radial terdeteksi pada sampel bola. Uji kontak tambahan memaksa bidang y ≥ −1,01 R, tanpa penetrasi terukur. Blender 4.3.2 CPU menghasilkan koordinat identik pada dua bake 45 frame untuk tiap level tinggi dengan grup penambat. Transformasi asli dan vertex terkunci tetap sama. Solver memerlukan satu shell tertutup yang terhubung. Bidang lokal serta pemeriksaan radial bola tidak menjamin bebas self-intersection, kontak objek bergerak atau clipping antar-subframe pada rig nyata.

## Reproduksi uji sintetis

Dari root dengan venv tes aktif dan folder tujuan baru, jalankan tanpa Python -O.

```bash
python tests/check.py
OPENBLAS_NUM_THREADS=1 python revisions/universal/flexibility_qc.py hasil-baru.json
OPENBLAS_NUM_THREADS=1 blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P revisions/universal/check_flexibility.py -- "$PWD/.venv/bin/python"
```

## Preview pada permukaan berlapis

Jalur [layered_delta](../revisions/universal/layered.py) khusus preview offline setelah skinning. Jalur ini terpisah dari bake Basis pada mesh tertutup. Tentukan pada salinan karakter satu carrier kaku, daerah berlapis dengan topologi tetap, satu cincin batas terkunci dan satu proksi segitiga tertutup berorientasi konsisten per penggerak. Semua indeks mengacu pada daerah lokal. Gunakan matriks rotasi dari lokal ke dunia tanpa skala. Untuk posisi dunia berbentuk (frame, vertex, 3) dan pusat lokal relatif terhadap origin carrier, jalankan dengan direktori revisions/universal di PYTHONPATH.

```python
from elastic3d import simulate
from layered import layered_delta

config = dict(elastic_flexibility=level, reference_radius=radius)
local = (world - position[:, None, :]) @ rotation
offsets = simulate(position, rotation, 1/fps, centers, config)
delta = layered_delta(local, faces, proxies, 1 - anchors, centers, offsets, config)
preview = world + delta @ rotation.transpose(0, 2, 1)
```

Terapkan delta sekali. Pertahankan animasi sumber bila pengecekan gagal. Pengaruh pada lapisan berdekatan mengikuti medan ruang yang sama. Koreksi volume proksi dihitung bersama untuk tiap pose. Jika batas perpindahan atau regangan terlampaui, kurangi pengaruh di sekitar frame terkait secara bertahap. Audit kontak terpisah tetap perlu. Jalur ini menolak bidang kontak. Jangan menganggap toleransi proksi sebagai jaminan volume anatomi atau bebas penetrasi.

## Bentham Final V3 · hasil CPU

[Verifikasi paket](RECOVERY.md) mencakup ukuran, SHA-256 gabungan 15 bagian, CRC dan SHA-256 isi sesuai manifes. Scene sumber tidak disimpan ulang. Blender 4.3.2 memuat salinan dengan autoexec mati. Hanya pada salinan evaluasi, nonaktifkan lapisan sekunder D4 F dan D4 G untuk memisahkan gerak primer. Pertahankan koreografi, ukuran 7, bentuk 1, Bounce 4 dan konfigurasi G30. Gunakan F001–030 untuk inersia awal. MP4 privat menampilkan F031–150 pada 30 fps, kamera pelacak dan lampu yang sama, tekstur sumber dengan shader preview CPU sederhana dan tanpa audio. Empat video 720×864 dan satu komparasi 1440×1728 lolos pemeriksaan dekode dan pencocokan kuadran per frame.

Kalibrasi khusus Bentham memakai transformasi torso atas relatif terhadap bind. Dalam koordinat bind (meter), titik acuan (0, −0,0467, 1,3016), dua pusat (±0,058, −0,145, 1,347), R = 0,069. Ambil semua segitiga yang menyentuh grup chest dan chestup kiri serta kanan, termasuk ujung grup. Pada rerata pose lokal F001–150, bentuk selubung cembung D2 per sisi dari 2.201 vertex berbobot. Untuk jarak d ke vertex batas terdekat dan posisi bind rata-rata y, gunakan kebebasan smoothstep(d/0,048) × smoothstep((−y−0,080)/0,062). Kalibrasi ulang semua besaran ini pada karakter lain.

[Pengukuran](../validation/dev021-bentham.json) membandingkan perubahan lokal terhadap gerak primer per frame pada 2.400 vertex termasuk batas, 3.694 segitiga dan 6.053 sisi. RMS mengukur panjang perpindahan sepanjang segmen. Langkah mengukur perubahan delta terbesar antarframe. Ketiga sumbu merespons, tanpa pembalikan segitiga terdeteksi. Drift maksimum dua proksi di bawah 0,00003%. Dua bake terpisah pada salinan daerah setelah skinning menghasilkan koordinat identik untuk seluruh 120 frame per kandidat. Belum ada bake rig produksi penuh.

| Kandidat | RMS (mm) | Puncak (mm) | Frame puncak | Langkah (mm) | Regangan maks. | Pulih (frame) |
|---|---:|---:|---:|---:|---:|---:|
| A7 | 2,57 | 16,35 | 65 | 12,02 | 28,80% | 16 |
| B8 | 3,29 | 18,48 | 80 | 14,62 | 32,88% | 24 |
| C9 | 4,09 | 21,68 | 81 | 16,81 | 36,05% | 29 |
| D10 | 4,93 | 22,73 | 81 | 19,25 | 41,00% | 33 |

Rerata jumlah vertex yang bergeser lebih dari 1 mm per frame naik dari 1.025 menjadi 1.150, 1.265 dan 1.394. Koreografi terus bergerak. Untuk mengukur pemulihan, tahan pose F150 selama 90 langkah simulasi terpisah tanpa render. Catat langkah pertama saat semua perpindahan berada dalam 0,069 mm hingga akhir uji.

**Kontak perlu ditinjau.** Audit [segitiga](../revisions/bentham/r54c1/contact.cpp) terhadap mesh karakter menghitung pasangan yang berpotongan per frame dengan sedikitnya satu segitiga di area uji. Pasangan yang berbagi vertex atau koplanar dikecualikan. Di dalam area pakaian ada 43.020 hit kumulatif pada acuan primer dan 43.204 / 43.328 / 43.430 / 43.564 pada A–D. Indikator kedalaman maksimum naik dari 3,350 mm ke 3,536–3,565 mm. Hit dapat berulang dan tidak semuanya terlihat. Kontak antar-subframe belum diperiksa. Tidak ada klaim bebas clipping.

## Transisi ke Production 002

RMS permukaan meningkat dari 2,57 mm pada A7 menjadi 4,93 mm pada D10. Besarnya perpindahan tidak menjamin pola gerak yang diinginkan owner. D10 sudah mendekati batas regangan 41%. Penyebab selisih visual belum teridentifikasi.

Selama Production 002, prioritaskan evaluasi arah deformasi saat momentum berubah dan distribusi elastisitas dari penggerak lokal ke permukaan sekitar. Periksa respons antarsumbu, jeda pemulihan, penambat dan kontak kostum sebelum mempertimbangkan kenaikan amplitudo. Gunakan gerak produksi karakter baru untuk menilai hasil visual bersama owner. Pertahankan fitur nonaktif secara default dan Level 3 sebagai nilai awal jika diaktifkan. Tidak ada pekerjaan lanjutan pada Bentham.
