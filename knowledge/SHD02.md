# SHD-01/02 · Fondasi material dan warna

[HAIR-08](HAIR08.md) menutup dinamika. [A/B/C](../revisions/shd02/presets.json) berikut khusus evaluasi material statis. Lihat [bukti agregat](../validation/shd02.json) dan laporan privat. Owner menerima fondasi warna C untuk [SHD-03/04](SHD04.md). A dan B tetap tersedia. Persetujuan artistik final masih terbuka.

## Matriks audit SHD-01

| Komponen | Ketersediaan saat masuk | Bukti dan keputusan |
|---|---|---|
| Bentham Silver Palace | Implemented | [Profil](../revisions/bentham/r51c/profiles/silver-palace.json), [graf](../revisions/bentham/r51/shader.py) dan [V3](../revisions/bentham/r61/PRODUCTION_CONFIG.json). Pearlescent, UV, SDF, iris, dua lobus rambut, satin dan MRA. Pertahankan profil lama. |
| P2.1 Gratia Cycles Enhanced | Implemented | [SP Cycles](../revisions/dual/sp_cycles.py) menggabungkan emisi dan Principled dengan UV0, UV1 wajah, SDF, arah kepala, caustic, matcap kornea, alpha dan rim. A mewarisi graf aktif, termasuk batas emisi pada bayangan. |
| Gacha Setup dan Eevee | Incompatible pada jalur khusus viewport | [SP Native](../revisions/dual/sp_native.py) tetap terpisah. Shader to RGB tidak tersedia pada Cycles. Jangan mengambil seluruh library sebagai shader produksi. |
| Gratia P2.R4/R5 | Partially implemented untuk pemakaian ulang | [R4](../revisions/r4/cycles_sp.py) menyediakan penggerak wajah, AO kontak, SSS, kedalaman iris, metal, sheen dan coat. Bergantung pada pose, arah dan profil produksi. Jangan menumpuk lapisan tersebut di A. |
| Rambut | Implemented, requires artistic improvement | [HAIR-03](HAIR03.md) untuk arah pantulan, relief dan dua lobus. [HAIR-06 C](HAIR06.md) untuk dye, lapisan, serat, alis selektif dan alpha. Pertahankan arah, Window, Ink, alpha dan tekstur. Perbedaan poni, pantulan dan keterbacaan wajah tetap dinilai visual. |
| Surface Integrity | Implemented | [DEV-01](SURFACE.md) menjaga batas material dan normal. Hanya verifikasi struktur dan normal di sini. Jangan memperbaiki geometri saat kalibrasi warna. |
| Interpretasi tekstur | Implemented khusus SP | BaseMap, matcap dan emissive adalah warna sRGB. SDF, mask cahaya, caustic, MRA dan normal adalah data Non-Color. DirectX G sudah dibalik di graf. Jangan membalik dua kali. Kontrak atlas karakter lain memerlukan audit. |
| Manajemen warna dan cahaya | Partially implemented | Standard sRGB, exposure 0, gamma 1, tanpa WB. Pengaturan game dan kontribusi baked tidak teridentifikasi. Tambahkan uji faktor tunggal dan fill netral. |
| Koreksi regional lintas wilayah | Missing saat masuk | [Adapter linear](../revisions/shd02/shader.py) dan [kalibrasi](../revisions/shd02/fit.py) memakai salinan material, koefisien terbatas dan profil eksternal. |
| Leather, identifikasi material otomatis, kecocokan lintas game | Missing pada validasi produksi | Leather tersedia sebagai peran PBR pada adapter dan fixture. Tidak ada slot kulit samak yang terkonfirmasi di scene ini. Belum ada klaim otomatis lintas karakter. |

## Provenance dan kompatibilitas

Verifikasi pin, SHA dan lisensi pada [experimental_shd02](registries/dependencies.json) dan [notices](../THIRD_PARTY_NOTICES.md). Tidak ada instalasi atau migrasi. Blender bpy 5.2.6 LTS dengan Cycles CPU sama dengan HAIR-06. Tidak ada operasi Shader to RGB pada graf aktif yang diverifikasi.

* **ADAPT** — Gacha Setup v3.9.6. SHA arsip rilis cocok dengan digest GitHub. Dalam factory startup dengan autoexec mati, data grup SP (17), AKE (72), ZZZ v7 (36), Kythera V2 (10) dan V2.1 (6) terbaca. V2 memuat dua Shader to RGB dalam grup yang diperiksa. Hasil baca grup tidak memastikan addon berfungsi penuh. Terapkan konvensi SP melalui jalur MRA, SDF, sutra dan roughness lokal. Pemisahan wajah dan permukaan AKE serta lapisan mata ZZZ sebatas rujukan konsep. Hak setiap binary belum dipastikan.
* **REFERENCE** — Endfield Character Rendering. Lisensi, shader alis, pencahayaan dan dua file Lit cocok dengan objek Git pada pin. Referensi Unity URP untuk pemisahan mata dan alis yang sudah tersedia pada H06. Arknights Endfield NPR dari blurfeng memisahkan wajah NPR dan pakaian PBR di Unreal 5.8. Keduanya tidak bisa dimuat langsung di Cycles.
* **BENCHMARK** — HoyoToon-Blender mendokumentasikan preset per game, alat pemasangan, rig dan efek. Pada pin hanya README dan LICENSE yang terlihat. Dokumentasi menargetkan Goo Engine dan wizard Blender 4.1. Bandingkan fungsi profil dan pemisahan material saja. Tidak ada benchmark render head-to-head, konversi atau integrasi HTSL.

## Arsitektur dan pemetaan

[Schema](../revisions/shd02/schema.json) menyediakan tiga keluarga, ditambah passthrough. Anime NPR memanfaatkan SDF dan lapisan mata. Hybrid mempertahankan anisotropi rambut, kulit dan sutra. Realistic PBR mengatur albedo dan batas gloss material fisik sambil mempertahankan porsi emisi SP. Keluarga ini tidak mengubah material menjadi PBR murni. Jangan memindahkan pengaturan warna Gratia ke karakter lain.

* A adalah berkas HAIR-06 C asli, geometri HAIR-05 B. B mengalikan RGB linear sesudah decode tekstur, sebelum tint dan respons cahaya. Beberapa slot mengubah tint bayangan, lebar transisi SDF dan bobot BSDF. Ruang warna data yang benar tidak diubah. Standard tetap dipakai agar perbedaan material dapat diisolasi.
* C mewarisi B. Gunakan kuantil tiap kanal 18/50/82 pada irisan mask opak yang dierosi. Tolak nilai sangat gelap, ≥250 dan kurang dari 96 sampel. Dua sudut diperlukan untuk gain hasil fit. Median log rasio menyusut dengan ketidaksepakatan. Koefisien rendah, tengah dan tinggi dibaurkan memakai smoothstep berdasarkan 65% luminansi albedo linear dan 35% sinyal arah graf bila ada. Rambut memakai input Key konstan 0,5 dan tetap memakai respons arah HAIR-06. Nilai minimum sisi terang kulit merupakan pilihan manual profil privat. Batas roughness berlaku pada koneksi aktif metal, aksesori dan kain yang dipilih. Tidak ada nilai RGB layar yang diproyeksikan ke mesh.
* Gunakan shader.apply(obj, profile, mode) pada mesh dengan slot Cycles terpetakan. Setiap aturan berisi role dan gain RGB linear. Opsi low, mid, high, tint, width dan weight memerlukan graf yang sesuai dengan SP. Untuk material rambut pilih grup H06 dengan BaseMap tunggal. Override bertaut objek, salinan graf rambut lokal. Mode A mengembalikan material asli termasuk link DATA. Slot tanpa aturan tetap utuh. Gagal tertutup bila warna salah atau graf tidak cocok. Simpan profil per karakter secara privat. Jangan memuat skrip dari aset.
* Adapter pengukuran privat menggunakan mapping, kamera, shots dan regions karakter. Untuk karakter lain, ganti label, peran, ID dan cakupan atlas. Pemeriksaan integrity dan tata letak review ini khusus fixture Gratia statis. 20 slot mencakup wajah 0, mata 1–4, special 5, kulit 6, body 7–11, equip 12–14, passthrough 15, hat 16–17, rambut 18–19. Slot 15 tetap transparan. Mask diagnosis memisahkan sepuluh wilayah yang cukup terbaca, tanpa menafsirkan setiap piksel transparan sebagai material opak.

## Pemulihan privat

Gunakan [manifest](../revisions/shd02/recovery-manifest.json). Buka A.blend, B.blend atau C.blend dengan autoexec mati setelah memverifikasi SHA256SUMS. Ketiganya memuat tekstur. Gunakan W baru, H direktori HAIR-06 privat yang sudah diverifikasi, P direktori private dari Profile.zip, V di luar checkout dan BPY interpreter bpy yang sama. Jalankan dari root dengan venv analisis. Jangan menjalankan ulang bila hanya memeriksa hasil.

```bash
set -eu
S="$PWD/revisions/shd02"
export OPENBLAS_NUM_THREADS=1
python "$S/recover.py" "$H" "$W"
cp "$P/profile.json" "$P/shots.json" "$W/"
python "$S/regions.py" "$W"
"$BPY" "$S/build.py" "$W" B
"$BPY" "$S/plates.py" "$W" A B
python "$S/fit.py" "$W"
"$BPY" "$S/build.py" "$W" C
"$BPY" "$S/integrity.py" "$W" B C
"$BPY" "$S/plates.py" "$W" C
"$BPY" "$S/isolate.py" "$W"
python "$S/quality.py" "$W"
python "$S/review.py" "$W" "$V"
```

Untuk pemulihan persis tanpa fit ulang, pakai regional.json privat. Untuk perubahan profil, gunakan W baru agar cache lama tidak terpakai. Verifikasi ulang setiap graf, pose, koordinat hasil evaluasi, dua UV, normal, bobot, atribut, tekstur dan shape keys. Hasil identik di sini berarti fingerprint data dan graf pada host yang sama. Tidak ada action aktif pada sumber sehingga stabilitas animasi tidak dapat dinilai. Pengujian terpisah smoke.py memakai kubus sintetis.

## Membaca hasil

Baca ΔE76 sebagai jarak median Lab sRGB tampilan antara area proyeksi dan screenshot, tanpa koreksi pencahayaan layar. Statistik memakai rata-rata antarwilayah yang lolos lalu antarsudut. Sudut kanan dan belakang tidak menentukan gain C. Data referensi tetap memiliki ketidakpastian perspektif, pose, warna, kompresi dan mask. Uji netral mengubah lebar dan daya lampu putih serta fill, mempertahankan arah dan respons atribut SP. Uji warm_light hanya mewarnai lampu fisik. Emisi bergaya tidak sepenuhnya mengikuti perubahan lampu. Uji albedo memisahkan variasi yang tersimpan di tekstur, tetapi mengabaikan transparansi dan tidak dapat memisahkan pigmen dari pencahayaan baked secara unik. Angka QC mendukung pemeriksaan visual. Jangan menerbitkan aset atau menetapkan default SHD sebelum persetujuan owner.
