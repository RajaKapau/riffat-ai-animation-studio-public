# HAIR-07.2 · Kalibrasi gerak hierarkis

Owner tertarik pada gerak C2/C3 tetapi menilai A lebih ekspresif. Belum ada persetujuan visual. Gunakan [bukti terukur](../validation/hair072.json) dan video privat. Pertahankan B HAIR-05, C HAIR-06 termasuk transparansi selektif, UV, bobot, geometri dasar, material, rig, dan PMX asli. Tidak ada standar artistik baru.

## Diagnosis pada input terkontrol

Bandingkan koordinat kunci lokal sebelum skin selama 121 frame pada 30 fps. Untuk 10 kelompok ponytail, perpindahan ujung RMS berbobot sama per kelompok justru lebih besar pada A (100,09 mm) daripada C3 (91,78 mm). Untuk 15 kelompok sekitar wajah, C3 mencapai 23,49 mm dan A 16,04 mm. Rata-rata seluruh kelompok menutupi perbedaan itu. Pada proyeksi belakang tetap, perubahan maksimum batas luar kuncir A mencapai 99,73 px, C2 79,60 px dan C3 65,06 px. Perpindahan titik tengah gerak bersama, korelasi, lag dan waktu pembalikan juga berbeda. Lihat ulang bagian belakang F017–046. Dalam adegan lateral F072–090 keunggulan batas luar A tidak konsisten. Sudut pandang dan timing ikut memengaruhi kesan gerakan. Penilaian visual tetap milik owner.

## Solver opsional

[Profil](../revisions/hair072/profiles.json) memakai enam kontrol HAIR-07 serta Proximal Flexibility dari HAIR-07.1. Intensity semua kandidat tetap 10 seperti C3. C6 memakai proximal 7. C4 dan C5 memakai 6. Panggil profile dengan levels untuk mengganti level secara eksplisit. Jangan salin parameter internal ke preset produksi.

1. **C4.** Pertahankan sistem stasiun C3. Koreksi massa efektif, laju pegas, redaman, transfer beban dan kopling menurut wilayah. Parameter mass mengubah massa titik bebas kuncir. rear_rate mengubah frekuensi pemulih. rear_load dan front_load mengatur transfer percepatan karakter. Poni tidak menerima penambahan front_load. bend, torque dan tie memengaruhi respons lentur, puntir dan ikatan. Semua nilai tersebut adalah rasio internal.
2. **C5/C6.** Pisahkan keluarga depan, kuncir dan helai pendek. Untuk setiap helai dengan massa stasiun m dan fungsi bentuk φ = panjang × u, proyeksikan beban inersia ke Σ(mφa)/Σ(mφ²). Proyeksi bersama memakai semua stasiun dalam satu keluarga. Selisih proyeksi individu dan bersama menghasilkan mode kelompok. Sisa setelah proyeksi individu masuk ke respons lokal. Ketiga komponen ortogonal dalam metrik massa dan menjumlah kembali ke beban asli. Posisi ikat tidak berkontribusi pada massa modal.
3. Integrasikan respons pegas dan redaman implisit pada mode bersama dan kelompok. Ganti sebagian respons frekuensi rendah melalui selisih reaksi pegas dan redaman terhadap pendekatan laju asli. swing_hz dan group_hz dalam Hz, swing_zeta adalah rasio redaman dan common adalah fraksi campuran [0,1]. Panjang, massa, orientasi, kurvatur dan kopling membedakan respons. Mode lokal, torsi dan kontak tetap diselesaikan di rantai XPBD. Ini pendekatan modal satu arah. Kontak tidak memberi umpan balik ke osilator tereduksi. Dekomposisi beban tidak menjamin konservasi energi pada kontak.
4. Setelah solve, dua lintasan koreksi lokal jarak antarstasiun berbobot massa invers membatasi sisa kontak. Proyeksi metrik mesh memakai enam lintasan dengan target lunak 3,8%. Kunci hanya titik u = 0. Periksa strain aktual dan pasangan segitiga setelah skin. Pertahankan basis dan topologi. Kunci rambut yang disimpan saling eksklusif dengan solver langsung.

## Metode dan batas

Gunakan [character.py](../revisions/hair072/character.py) untuk statistik per ID dan per wilayah. RMS stasiun berbobot sama per kelompok memakai jendela ±3 poin persentase dengan interpolasi saat kosong. RMS wilayah seluruh mesh berbobot verteks. Kecepatan dan percepatan puncak memakai beda hingga pada 30 fps. Sudut mengukur perubahan arah dari akar ke centroid stasiun. Onset dihitung dari F007 sampai ada verteks yang bergeser ≥1 mm. Lag adalah puncak korelasi vektor beban ujung dan perpindahan rerata ujung pada rentang −9 hingga +15 frame. Ini perkiraan untuk input transien. Dominan frekuensi FFT memakai bin non-DC selama 121 sampel. Overshoot adalah pertambahan amplop setelah F085 sampai F090. Gerak lanjutan dihitung sejak F102. Tambahkan tiga detik numerik diam pada kandidat baru untuk mengukur waktu hingga semua titik tetap di bawah 5 mm. Untuk A catat batas bawah bila klip habis.

Koherensi arah adalah panjang vektor rerata dibagi rerata panjang vektor. Di tiap kelompok gunakan seluruh titik dan di wilayah gunakan ujung setiap kelompok. Korelasi temporal memakai lintasan ujung yang dipusatkan dan dinormalisasi. Abaikan lintasan nol dengan mask valid. Nilai nol dalam matriks untuk ID diam bukan bukti independensi. Ukur pula selisih gerak ujung tetangga dan residual setelah rigid fit. Bandingkan hasil dari kedua jenis ukuran.

Proyeksi ortografis lokal pada tinggi 384 px memakai tampak depan 0° dengan bidang vertikal 0,415 m dan belakang 168° dengan bidang 1,05 m. Nilai envelope adalah perubahan terbesar dari empat sisi kotak batas proyeksi seluruh verteks, tanpa oklusi, transparansi, gerak kepala atau elevasi kamera. Tidak sama dengan luas mask piksel terlihat. Uji kontak BVH membandingkan pose yang sama dengan simulasi mati. Tumpang tindih material transparan ikut dihitung. Kontak wajah memakai slot 0 dan mata 1–4. Head mencakup keduanya. Kedalaman proksi dihitung terhadap jarak awal di stasiun dan titik tengah untuk kapsul, atau di stasiun sepadan antarhelai. Penetrasi volume eksak belum diukur. Periksa temporal sampling, perubahan strain, kontak dan settling pada setiap karakter. Satu karakter belum membuktikan generalisasi.

## Rebuild privat

Gunakan jalur absolut. H dan O adalah checkpoint HAIR-07 dan HAIR-07.1 lengkap. G adalah direktori privat Gratia dengan rig.json, geo.npz, model/Gratia_MMD/Gratia.pmx, run/physics_bullet.so yang tepercaya serta run/pose.npz dari NewYear67. Gunakan hanya sumber yang hak dan SHA-nya terverifikasi. Jangan sertakan input tersebut dalam Git. Lihat [runtime](registries/dependencies.json#experimental_hair072). BPY adalah Python Blender 5.2.6. W harus direktori baru. Pemulihan biasa hanya membutuhkan SHA256SUMS dan salinan .blend yang sesuai, autoexec mati.

```bash
set -eu
S="$PWD/revisions/hair072"
export OPENBLAS_NUM_THREADS=1
python "$S/restore.py" "$W" "$O" "$H"
python "$S/character.py" "$W" A C2 C3
python "$S/carrier.py" "$G" "$W"
python "$S/sweep.py" "$W"
python "$S/run.py" "$W" C4 C5 C6
python "$S/character.py" "$W" C4 C5 C6
python "$S/qc.py" "$W" motion "$O"
"$BPY" "$S/verify.py" "$W" C4 C5 C6 inspect
python "$S/qc.py" "$W" validate
"$BPY" "$S/plates.py" "$W" A C3 C4 C5 C6
python "$S/review.py" "$W" charts video
```

Rujuk [manifest](../revisions/hair072/recovery-manifest.json). Kamera di video disetel saat render. Kamera playback Blender memperlihatkan rambut dari belakang. Frame Blender 1–121 adalah tes terkontrol. Potongan terpisah 122–151 menggunakan gerak kepala dan torso NewYear67 karya ⑨依くん pada F062–091, 30 fps dengan pre-roll. Jangan menginterpolasi antarpotongan atau menganggap perpindahan pada sambungan sebagai hentakan solver. Tidak ada VMD, audio, karakter tambahan atau properti yang didistribusikan. Jangan publikasikan aset. Tidak ada asumsi izin komersial. Fallback tetap HAIR-06 C tanpa dinamika.
