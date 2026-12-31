# PHY-05 · Parameter artis dan adapter Blender

[Registri dual_scale/v1](registries/artist.json) · [Kode](../revisions/phy05) · [Data](../validation/phy05.json) · [Pemulihan](RECOVERY.md#phy-05--pemulihan-eksperimen)

Owner menyetujui Candidate B [PHY-04](PHY04.md) pada geometri sintetis. Acuan branch 34f636245b761445df8efe9599a88ded7993c031. Gunakan hanya jika Dual-Scale dipilih secara eksplisit. Tidak ada migrasi preset atau aktivasi otomatis. Backend historis tetap tersedia. Jangan menumpuk hasil dua solver.

## Kontrak artis

Pilih tepat GMI, IMI, IMA. Input berupa bilangan bulat 1–10 atau OFF. Level 1 sangat lemah/kecil, 3 lemah/kecil, 5 sedang, 7 kuat/besar, 10 sangat kuat/besar. Level 11–20 melanjutkan kurva yang sama dan memerlukan opt-in ekstrem. Parameter selain ketiganya merupakan detail internal. Tidak ada perubahan terhadap Elastic Flexibility, Body Size, Body Shape atau Vertical Bounce.

- **GMI** mengalikan delta General C sebelum proyeksi kontak dan volume dengan L/8. Pada gain 1 gunakan array asli tanpa proyeksi ulang. OFF mematikan kedua respons.
- **IMI** menetapkan rasio puncak pusat depan residual terhadap puncak General di titik sama sebesar L/4. Normalisasi tetap per blok per klip, sebelum koreksi akhir. OFF menonaktifkan residual saja.
- **IMA** memberi sigma Gaussian 19 × (19/12)^((L−5)/4) mm pada proxy 400 mL. OFF menonaktifkan residual. Bobot tidak melampaui penambat. Sigma efektif terbatas radius rest maksimum simpul depan mobile (depth >0,8) yang tersedia pada kedua sisi, diambil nilai lebih kecil. Pada fixture ini 51,704 mm tercapai mulai L14. Saturasi hanya berlaku untuk lebar. Area efektif dan radius sigma berbeda besaran. Proporsi dan pin mesh tujuan ikut membatasi transfer.
- Preset **PHY04_B_APPROVED = 8/8/5**. Jalur ini memanggil internal.dual asli. General identik, residual cocok dengan cache 60 dan 120 Hz sampai toleransi absolut 10⁻¹³ m. Target persistence internal tetap 3, dengan redaman dasar 1,83/3. Level lain menggunakan fungsi membrane dan constrain yang sama, dengan lebar dan target rasio eksplisit. Kopling berasal dari gerak relatif pusat dan cincin tengah. Tidak ada gaya inersia kedua. Nol input dan translasi seragam medan tidak membangkitkan osilasi internal bebas.

## Dasar kalibrasi

Pada impuls gabungan 120 Hz, uji penempatan acuan General 1× dan Internal 2× pada L6–9 dengan satu kontrol berubah. Pilih jangkar terendah yang mempertahankan L10 di bawah plafon 41%. L7 memberi 44,68% dan 42,01%, L8 memberi 39,04% dan 37,49%. Untuk IMA, sigma 11 mm mencapai 42,63%, 12 mm mencapai 40,02%. Ambil 12 mm sebagai batas kecil dan 19 mm sebagai Medium L5, lalu pertahankan progresi geometrik. Tabel berisi target sebelum proyeksi dan saturasi. Rumus dan angka mesin ada di registri.

| Level | GMI × | IMI × | IMA mm |
|---:|---:|---:|---:|
| 1 | 0,125 | 0,25 | 12,000 |
| 2 | 0,250 | 0,50 | 13,461 |
| 3 | 0,375 | 0,75 | 15,100 |
| 4 | 0,500 | 1,00 | 16,938 |
| 5 | 0,625 | 1,25 | 19,000 |
| 6 | 0,750 | 1,50 | 21,313 |
| 7 | 0,875 | 1,75 | 23,908 |
| 8 | 1,000 | 2,00 | 26,818 |
| 9 | 1,125 | 2,25 | 30,083 |
| 10 | 1,250 | 2,50 | 33,746 |
| 11 | 1,375 | 2,75 | 37,854 |
| 12 | 1,500 | 3,00 | 42,462 |
| 13 | 1,625 | 3,25 | 47,632 |
| 14 | 1,750 | 3,50 | 53,431 |
| 15 | 1,875 | 3,75 | 59,936 |
| 16 | 2,000 | 4,00 | 67,232 |
| 17 | 2,125 | 4,25 | 75,417 |
| 18 | 2,250 | 4,50 | 84,599 |
| 19 | 2,375 | 4,75 | 94,898 |
| 20 | 2,500 | 5,00 | 106,451 |

## Bukti dan kegagalan yang terdeteksi

23 profil × 2 frekuensi simulasi, enam detik per profil. Medan General dari PHY-04 diverifikasi dengan SHA-256 sebelum dipakai ulang. Uji satu variabel menahan dua kontrol lain di preset. Uji tambahan 10/10/10 serta 20/20/20 menilai interaksi. Geometri diuji di setiap sampel native, selisih frekuensi pada sampel berpasangan 30 FPS. Tidak ada interpolasi klaim keamanan bagi kombinasi yang tidak diuji.

| Level | Puncak General (ubah GMI), mm | Rasio residual (ubah IMI) | Area (ubah IMA), mm² |
|---|---:|---:|---:|
| 1 | 0,680 | 0,249 | 1297 |
| 3 | 2,041 | 0,748 | 1502 |
| 5 | 3,403 | 1,247 | 1680 |
| 7 | 4,767 | 1,746 | 1823 |
| 10 | 6,815 | 2,494 | 1926 |

Pengukuran blok pertama pada 120 Hz. Area ekuivalen = jumlah luas rest per vertex dikalikan kuadrat puncak residualnya relatif terhadap puncak terbesar di blok. Setiap vertex menerima sepertiga luas segitiga terkait. Area dihitung atas seluruh klip. Kuning pada grid video menandai simpul di atas 25% puncak, bukan batas perhitungan area. Semua perbandingan satu kontrol monoton pada titik yang diuji di kedua laju, termasuk plateau IMA. IMI dan IMA menghasilkan beda General nol pada bake. Saat IMA 1→10, puncak residual berubah 10,889→10,868 mm akibat distribusi spasial dan proyeksi. Persistence ikut berubah 4,03→4,47 s karena komposisi mode. GMI mengubah amplitudo absolut residual secara proporsional karena IMI adalah rasio.

Di acuan 120 Hz, pusat depan General/Internal 5,449/10,871 mm, waktu reda 1,65/4,325 s. Puncak rerata regional U berkurang dari 10,87 ke 6,16 lalu 1,53 mm hingga radius 30 lalu 50 mm. Onset 10% masing-masing pada sampel 66, 67, 71. Wilayah lebih luar tidak selalu mengikuti urutan jarak. Selisih puncak antarfrekuensi medan gabungan acuan 1,604 mm.

- **35 PASS** pada geometri proxy. Puncak strain edge terburuk 40,02%, P99 terburuk 14,07%, galat volume ≤0,000001%, nol inversi kipas tetrahedron, drift pin dan penetrasi bidang. Nilai 41% adalah batas regresi historis.
- **11 ditolak**. GMI 15/20 dan IMI 15/20 masing-masing gagal pada dua laju saat kontrol lain di acuan. IMA 15/20 mencapai saturasi dan lulus hanya untuk konfigurasi tersebut. 10/10/10 lolos 60 Hz tetapi mencapai 41,67% di 120 Hz. 20/20/20 menghasilkan strain 149,75% dan 166,43% dengan 118 dan 367 inversi tetrahedron-sampel. Hasil gagal disimpan tanpa mengurangi intensitas. Jangan bake atau kirim hasil yang ditolak. Validasi pada laju tujuan wajib.
- Waktu CPU pascaproses 23 profil sekitar 13,33 s pada 60 Hz dan 34,93 s pada 120 Hz di luar cache G, pengukuran dan I/O. Ini jumlah waktu CPU proses, bukan waktu render.

## Adapter dan batas karakter

[pipeline.py](../revisions/phy05/pipeline.py) mengorkestrasi proses [Blender](../revisions/phy05/blender05.py) terpisah dengan factory startup dan autoexec mati. Gunakan salinan rig privat yang disiapkan, bukan paket produksi. Modul ini tidak mengimpor PMX mentah atau menyimpulkan kategori tubuh dari ukuran artistik. Belum ada rig karakter aktual yang memenuhi prasyarat. NatuPy mensyaratkan tubuh dewasa. Jangan menganggap model sumber Gratia memenuhi syarat tanpa verifikasi. Tidak ada pengujian karakter aktual atau akses paket produksi.

1. Gunakan scene 30 FPS berskala metrik dengan Rig (Armature), bone Carrier, mesh Region dan Panel. Arah bone rest mengikuti acuan Blender x kanan, y depan, z atas. Pastikan transformasi dunia bone rigid. Tag scene subject harus synthetic_fixture untuk fixture netral atau verified_adult untuk subjek yang telah diverifikasi, volume_ml harus 400 secara eksplisit. Angka ini menetapkan proxy, bukan klaim volume mesh asli. Jangan mengubah tag untuk melewati penolakan.
2. Isolasi dua permukaan tertutup yang terhubung masing-masing, normal keluar dan star-shaped dari pusat bounding box. Kelompok DM.0 dan DM.1 membagi Region kiri/kanan dalam urutan X bertambah. DM.pins menandai penambat per sisi. Verifikasi manual kelompok dan batas. Kedua mesh harus single-user tanpa shape key lama dan dengan satu modifier Armature, bobot Carrier penuh tanpa campuran bone lain. Gunakan duplikat region terpisah untuk karakter kompleks.
3. Konversi posisi rest ke koordinat bone dalam meter. Gunakan rentang tiap sumbu untuk normalisasi dan pusat depan terdekat dari permukaan lokal. Petakan ray rest ke segitiga proxy menggunakan bobot barycentric. Periksa konektivitas dan winding, kunci pin, koreksi volume masing-masing region dan periksa strain. Pemetaan ini mendukung jumlah dan urutan vertex berbeda selama kontrak region terpenuhi. Batas absolut area pada karakter baru perlu dikalibrasi ulang.
4. Gunakan panel depan dengan titik yang berkorespondensi lateral/vertikal ke permukaan, margin awal ≥0,8 mm. Tepi ditentukan dari konektivitas. Panel bergerak tangensial bersama permukaan, merelaksasi simpangan normal dan diproyeksikan pada clearance minimum. Batas ini bukan simulasi kain bebas. Periksa juga persilangan segitiga BVH pada frame bake. Tidak mencakup collision kontinu.
5. Sampel subframe Carrier 120 Hz, bake shape key lokal linear sebelum Armature pada 30 FPS. Bandingkan mesh evaluasi dengan payload lalu ulangi dalam proses baru. Output belum boleh dipakai bila tahap reload gagal.

Blender 4.3.2, skala scene 0,1 m per unit, mesh 98 dan 386 vertex dengan proporsi berbeda. Solver memerlukan 4,89 s CPU dan transfer 0,24 s. Puncak strain kedua region 29,89% dan 22,98%. Panel 30,06%, 60 koreksi titik-sampel. Seluruh 180 frame bebas perpotongan BVH, gap minimum 0,79999 mm, galat pin <0,000018 mm, selisih buka ulang nol. Cycles CPU berhasil merender frame sintetis 33, 480 × 270, 12 sampel. Uji ini memverifikasi kompatibilitas dasar, belum memvalidasi produksi penuh.
