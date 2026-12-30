# Production 002 · Tahun Baru 2027

**Tindak lanjut.** Retarget dan preview selesai. Lihat [P2.2–P2.4](NY67-PREVIEW.md) untuk hasil, batas dan keputusan berikutnya. Catatan di bawah berasal dari P2.1.

Audit statis sumber NewYear67-MMD-v01 karya **⑨依くん**. Pemeriksaan CRC delapan entri ZIP lulus. README melarang redistribusi. Tidak ada izin komersial eksplisit. Simpan seluruh paket, salinan hasil ekstraksi dan Readback.mp4 secara privat. Gunakan kredit kreator dan periksa hak penggunaan hasil sebelum publikasi. Tidak ada musik di paket. Tidak ada retarget, perubahan timing atau render animasi pada tahap ini.

Paket Aileen_71 (Cordelia) sudah digantikan dan tidak terhubung dengan produksi ini. Catatan arsipnya mencakup 49/55 kecocokan nama bone, 13/17 morph, kredit Motion/Camera: Aileen_71, pembatasan nonkomersial, larangan 18+ dan larangan memakai video motion sebagai masukan generasi video AI. Jangan membawa kamera atau WAV lama ke proyek baru.

## Hasil pemeriksaan

Gunakan satu jam pada 30 fps. F000–239 inklusif menghasilkan 240 frame atau 8 detik. Jika aplikasi memakai awal frame 1, pindahkan seluruh kanal bersama dengan offset tampilan +1 dan pertahankan nomor sumber di laporan. Seluruh kanal karakter dan properti diperiksa untuk nilai hingga, urutan frame, rentang serta panjang quaternion. Jumlah key yang berbeda antarkanal tidak mengubah durasi.

| Sumber | Hasil | Tindakan setelah persetujuan |
|---|---|---|
| Character.vmd | 3.498 key bone, 45 kanal, 44 nama cocok | Tiga segmen torso harus dipetakan menurut hierarki |
| Ekspresi | 3.017 key, 16 kanal, 11 nama cocok | Tinjau lima ekspresi tanpa pasangan dan kombinasi bobot |
| Numbers.vmd | 720 key bone, 3.120 key morph, seluruh 3 + 13 kanal cocok | Evaluasi morph vertex dan material termasuk visibilitas |
| Numbers.pmx | 53.584 vertex, 93.456 segitiga, 6 material, 5 bone termasuk root | Pertahankan Custard.png di folder yang sama. Year202 tetap relatif ke root |
| Camera.vmd dan Extra/Camera_9x16.vmd | Masing-masing dua key identik pada 0 dan 239, FOV 30°, flag perspektif mati | Gunakan varian vertikal untuk keluaran 9:16. Jarak bertanda −33,29536, dibanding −17,80893 untuk persegi. Pertahankan target dan pitch sumber |
| Extra/Readback.mp4 | 768 × 768, 240 frame, 30 fps, tanpa audio | Acuan interaksi persegi. Tidak membuktikan framing vertikal |

### Retarget karakter

- Usulan pemetaan torso berdasarkan urutan induk adalah 上半身 → 上半身, 上半身1 → 上半身2, 上半身2 → 上半身3. Jangan mengirim dua rotasi ke tulang yang sama. Validasi sumbu lokal, panjang torso, leher, kepala serta rotasi mata gabungan 両目.
- グルーブ tersedia di bawah センター. Pertahankan 108 key translasi F000–107 dan pose identitas terakhir. Hindari penerapan ganda pada root. Tidak ada track IK kaki. Kendala kaki Gratia perlu diperiksa jika posisi root disesuaikan.
- Kedua sisi memiliki kecocokan nama pada lengan, siku, puntiran pergelangan, pergelangan dan 30 kanal jari. Total 3.498 key konsisten dengan 14 kanal × 240, 108 Groove dan 30 pose jari awal. Periksa arah telapak dan sumbu puntir pada rig Gratia. Pose jari statis tidak menjamin genggaman sesuai.
- Kanal mulut あ, お, う, 口横広げ dan ワ tersedia. Uji 口横狭め terhadap 口横缩げ. Untuk 口角上げ右 dan 口角上げ左 ukur arah sudut bibir kiri dan kanan pada kandidat にやり２ beserta variannya. Hindari substitusi simetris otomatis. Jangan menumpuk ketiga vokal hingga menembus wajah.
- Kanal じと目, 上右, 下左, まばたき, びっくり dan 笑い cocok. にこり dapat ditinjau terhadap grup alis にこり2. 下眼上 memerlukan kontrol kelopak bawah khusus atau campuran terukur. Periksa kedipan saat gigitan dan jangan menyamakan pergerakan kelopak dengan perubahan ukuran pupil.

### Interaksi dan titik pemeriksaan

Readback ditinjau sepanjang klip dan lebih rapat di sekitar gigitan serta lompatan. Tangan kanan karakter memegang 6 di kiri gambar dan tangan kiri membawa 7 di kanan. Objek harus mempertahankan orientasi tulisan. Angka 202 tetap terbaca ketika 7 berpindah.

| Frame sumber | Peristiwa | Pemeriksaan |
|---|---|---|
| 0–140 | Puding bergoyang, meregang dan memantul | Telapak mendukung alas, jari tidak masuk ke puding |
| 141–150 | Mendekat ke mulut. あ dan お memuncak di 150 | Periksa bibir, mahkota, hidung dan jarak tangan |
| 151–155 | Lima morph Bite aktif bergantian satu frame. Taste mulai 155 | Jaga urutan gigitan dan kaitkan karamel ke sudut bibir |
| 156–183 | Gone dan Hide6 aktif, う memuncak 160, ekspresi kaget di 163 | Jangan sisakan bayangan angka yang hilang. Periksa posisi tetesan |
| 184–201 | 7 melompat ke kiri, langkah translasi terbesar 190→191 | Lepaskan dukungan tangan, cek jalur, overlap serta posisi akhir |
| 202–239 | Angka lengkap 2027, tetesan masih bergerak hingga sekitar 209 | Cek tulisan utuh, jarak aman bingkai dan akhir tepat di 239 |

**Risiko posisi tinggi.** Dalam unit PMX, pusat berbobot perpindahan morph あ pada bentuk netral Gratia sekitar Y=20,31. Pivot karamel sumber sekitar Y=14,58 saat gigitan. Selisih sekitar 5,7 memberi tanda ketidakcocokan ruang. Ini proksi dua titik berbeda, bukan offset koreksi atau jarak penetrasi terukur. Pusat kamera sekitar Y=13,64 dengan tinggi tampak nominal 17,84 unit pada kamera vertikal dalam konvensi MMD standar. Puncak mahkota Gratia mencapai Y=27,09 sebelum pose. Penempatan mentah berisiko memotong mahkota. Pastikan importir menghormati proyeksi ortografik dan evaluasi seluruh batas melalui matriks kamera sesungguhnya.

## Rencana universal setelah persetujuan shader

1. Pisahkan sumber karakter, properti, kamera dan jam. Setiap objek memiliki transformasi bind, satuan, peta tulang, morph, jalur tekstur dan hak penggunaan sendiri. Simpan sumber tanpa perubahan.
2. Definisikan pasangan titik kontak dalam koordinat lokal untuk telapak kanan–alas 6, bibir–titik gigitan, bibir–tetesan dan telapak kiri–7. Kalibrasi skala ruang dan transformasi induk menggunakan beberapa pose acuan. Pertahankan bentuk asli karakter.
3. Evaluasi pose dasar dan animasi properti pada frame sumber yang sama. Gunakan posisi properti sebagai target tangan selama kontak. Sesuaikan siku dan twist dengan koreksi lokal terbatas. Pertahankan gerak puding dari morph asli. Hindari kendala dua arah dan simulasi ganda.
4. Bedakan fase dukungan, gigitan, pelepasan dan gerak bebas. Verifikasi jarak, penetrasi, kecepatan relatif, kontinuitas saat lepas serta batas 9:16. Lakukan review pada frame kunci sebelum animasi penuh.
5. Setelah persetujuan shader, evaluasi DEV-02.1 Level 9–10 secara opsional pada karakter. Pertahankan referensi tanpa deformasi tambahan serta periksa perubahan kontak dan kostum. Belum ada level default baru.
