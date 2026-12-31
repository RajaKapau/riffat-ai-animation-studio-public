# PHY-06/07 · Integrasi eksperimental dan batas validasi

[Data pengukuran](../validation/phy06.json) · [Production Runner](PRODUCTION_RUNNER.md) · [Reproduksi](RECOVERY.md#phy-0607) · [Kontrol PHY-05](PHY05.md)

**Engineering PASS untuk rig sintetis.** Owner memberi persetujuan artistik sementara pada mekanisme PHY-04 B dan kontrol PHY-05 di geometri sintetis. Video baru belum mendapat keputusan owner. Validasi dan persetujuan artistik karakter aktual **PENDING**. Integrasi reusable selesai. Penutupan penuh PHY menunggu karakter dan review. Tidak ada aktivasi otomatis.

## Kelayakan aset

Inventaris privat memuat aset historis Bentham dan Gratia, motion dan properti, serta rig blok sintetis. Tidak tersedia bukti subjek dewasa dan izin penggunaan yang memenuhi prasyarat untuk karakter baru, maupun humanoid netral berlisensi dengan topologi realistis. Paket historis tetap tertutup. Tidak ada pemrosesan karakter. Rig yang dibuat sendiri dari kode geometri PHY-05 hanya menguji mekanisme. Tidak ada aset eksternal yang didistribusikan.

Untuk melanjutkan, sediakan satu rig karakter dewasa terverifikasi atau manekin humanoid netral berproporsi dewasa dengan topologi realistis, bukti asal, lisensi untuk adaptasi, simulasi dan preview privat, ketentuan kredit, batas distribusi dan SHA-256. Untuk tubuh manusia patuhi syarat dewasa NatuPy. Jangan menebak usia dari penampilan. Perlu mesh rest, armature dan bobot, pakaian terpisah, skala, sumbu, penambat dan animasi terikat. Siapkan salinan lokal sesuai [kontrak runner](PRODUCTION_RUNNER.md). Jika permukaan tidak dapat dipisah sesuai kontrak, hentikan bake sampai ada pemetaan yang valid. Bukti teknis dan keputusan visual diperlukan sebelum promosi.

## Kendali perbandingan

Satu input Blender 4.3.2 untuk A dan B, SHA-256 sama. Bandingkan semua array hasil ekstraksi persis. Unit 0,1 m, dua region tertutup 98 dan 386 simpul, dua bone aktif dengan bobot campuran di semua 484 simpul dan 106 simpul panel. Bentuk dan kerapatan berbeda. Rig, skala, lintasan, proyeksi, waktu, material dan pencahayaan sama. Beban CPU mencakup satu klip sintetis 11 detik. Gerak lateral, vertikal, putaran dengan penghentian mendadak pada 2,90 detik, pendekatan analitis ayunan langkah hingga 5,50 detik, lalu diam. Belum ada motion capture karakter.

- A memakai Legacy elastic20, Level 15 dari konfigurasi benchmark PHY-02, Shape 5, rasio 1, Bounce mati. Solver ini menyerahkan kontak ke pemanggil. Penetrasi bidang mentah 3,018 mm dicatat sebelum proyeksi bidang dan pemulihan volume di adapter. Video menggunakan hasil terkoreksi. Semua gate lain tetap diperiksa pada data mentah.
- B memakai PHY04_B_APPROVED dengan GMI 8, IMI 8, IMA 5. Target General 1×, rasio internal 2× dan sigma efektif 19 mm tanpa saturasi. Persistence internal 3 tetap. Rasio puncak terukur di pusat proxy pertama 1,995. Tidak ada kalibrasi atau varian baru. Level 11–20 memerlukan persetujuan ekstrem terpisah. 10/10/10 tidak aman dalam uji PHY-05 pada 120 Hz. Profil yang gagal tidak diturunkan otomatis.

## Pengukuran

| Metrik | A Legacy | B Dual-Scale |
|---|---:|---:|
| Puncak pusat proxy 1 General, mm | 7,949 | 2,525 |
| Puncak residual internal di pusat yang sama, mm | tidak tersedia | 5,038 |
| Luas ekuivalen internal proxy 1, mm² | tidak tersedia | 1656,85 |
| Puncak gabungan semua simpul proxy, mm | 10,604 | 5,210 |
| Strain maksimum dan P99 proxy gabungan, % | 16,90 / 6,63 | 13,72 / 4,05 |
| Strain maksimum dua region setelah transfer, % | 16,89 | 13,45 |
| Strain maksimum dan P99 panel, % | 25,97 / 11,09 | 13,44 / 8,24 |
| Perubahan maksimum per sampel proxy 120 Hz, mm | 0,702 | 0,904 |
| Beda kedua maksimum per sampel, mm | 0,214 | 0,413 |
| Perubahan lokal maksimum per frame bake, mm | 2,991 | 3,575 |
| Sisa maksimum 0,25 detik terakhir, mm | <0,000001 | 0,00411 |
| Pemulihan General setelah langkah, detik | 0,608 | 0,092 |
| Pemulihan Internal setelah langkah, detik | tidak tersedia | 1,658 |
| Koreksi titik-sampel panel | 943 | 16 |
| CPU solver dan transfer, detik | 2,19 + 0,76 | 5,75 + 0,74 |

Puncak komponen dapat terjadi pada waktu dan simpul berbeda. Penjumlahan puncak tidak mewakili deformasi gabungan. Luas ekuivalen mengikuti kuadrat puncak relatif berbobot luas rest PHY-05. Puncak rerata residual B dari pusat ke cincin 1–30 dan 30–50 mm berturut-turut 5,038, 2,870 dan 0,701 mm. Onset 10% terjadi pada sampel 62, 64 dan 67. Respons lokal B bertahan ketika General sudah kecil. A mencapai perpindahan lebih besar pada langkah. Penilaian artistik karakter belum dapat disimpulkan.

Pemulihan dihitung sejak 5,50 detik hingga tetap di bawah 5% puncak pusat masing-masing dengan konfirmasi ≥0,25 detik. Kolom di atas memakai puncak selama dua detik langkah terakhir (stride_settle_s). Dengan puncak seluruh klip (settle_s), B General sudah di bawah ambang saat berhenti dan residual mencapai ambang dalam 0,083 detik. Persistence 3 adalah parameter internal, bukan jaminan rasio waktu untuk setiap klip. CPU proses mengecualikan Blender, render, I/O dan QC terpisah. Tidak ada estimasi biaya atau hasil GPU.

Seluruh 1.320 sampel proxy per backend dan 330 frame target lulus plafon strain edge absolut 41%. Galat volume proxy dan region <0,000001%, relatif ke volume proxy atau volume setelah skinning tanpa gerak sekunder. Nol inversi kipas tetrahedral dan pembalikan proyeksi panel. Nol drift pin solver. Drift maksimum terukur Blender <0,000026 mm, galat terhadap payload <0,000035 mm. Selisih reload nol. Nol perpotongan BVH region–panel di frame bake, gap aksial ≥0,79997 mm (target 0,8 mm dengan toleransi 0,001 mm). Tidak mencakup kain bebas, kontak kontinu, self-collision, collider karakter atau kostum aktual. Cycles CPU berhasil merender satu frame uji tiap kandidat setelah reload.

Video CPU memakai koordinat dunia hasil evaluasi Blender di region kedua, panel terdaftar, kamera ortografis depan dan diagonal, raster OpenCV 30 FPS, normal lalu replay ⅓×. Grafik menampilkan norma perpindahan pusat lokal setelah transfer, dengan sumbu bersama. Replay mengulang frame asli tanpa interpolasi atau penguatan. Uji Cycles terpisah dari video.

## Regresi pada ekspor bersih

341 tes terdeteksi, 334 lulus, 7 dilewati karena data privat historis untuk fabric, edit dan direction. Tidak ada suite gagal. Seluruh delapan tes PHY-06 lulus dengan bridge native hasil build baru, termasuk pemulihan metrik acuan PHY-04. Jalur prepare.py tanpa override level menghasilkan evaluated.npy identik byte demi byte dengan kandidat B. Uji regresi jalur satu bone PHY-05 sebanyak 180 frame tetap bebas perpotongan dan menghasilkan selisih reload nol. FFmpeg berhasil mendekode 444 frame H.264 1600 × 1000, durasi 14,8 detik.
