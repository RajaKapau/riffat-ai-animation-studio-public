# HAIR-07.1 · Kelenturan sepanjang helai

Owner belum memilih A, B atau C dari HAIR-07. C dipakai untuk dasar eksperimen teknis. Pertahankan geometri sementara B HAIR-05, material C HAIR-06 termasuk transparansi selektif dan semua aset produksi. Tinjau [bukti numerik](../validation/hair071.json) bersama video. Fallback tetap C HAIR-06 tanpa simulasi.

## Diagnosis

Pada benchmark HAIR-07, 981 titik pada kelompok aktif berada di u ≤ 0,05 dan dikunci saat transfer. Pengaruh baru penuh di u = 0,20. Beban guide memakai u pangkat 1,28 dan torsi memakai faktor u pangkat 1,6 tambahan. Pada poni tengah titik pertama setelah akar menerima beban 0,051 dibanding 0,725 di ujung. Pegas lokal dan redaman juga lebih kuat di dekat pangkal. Batas kecepatan tidak terlampaui pada run C. Menghilangkan kapsul mengubah gerak guide hingga 4,30 mm RMS per kelompok. Koreksi wajah mengubah mesh hingga 2,40 mm RMS. Hasil ini mengukur efek gabungan interaksi antarkendala. Data tidak mengisolasi setiap koefisien secara kausal.

Kelompok nape ikut profil scalp pada C sehingga tidak menerima respons sekunder. Dua kepangan membungkus pangkal kuncir dan berbobot kepala. Pertahankan sebagai ikatan. Scalp mengikuti skin. Kelompok samping pendek memakai pemetaan side, temple dan frame. Pisahkan ujung bebas lain sebelum memakai profil ini pada model baru. Pulau UV tidak otomatis merupakan helai terpisah.

## Solusi opt-in

[full.py](../revisions/hair071/full.py) memanggil solver CPU yang sama melalui hook opsional. Tanpa hook, jalur HAIR-07 memakai hukum lama. Tidak ada konversi preset otomatis. Gunakan [profil baru](../revisions/hair071/presets.json) hanya dengan versi full_length_v1.

- Tentukan label, peran, titik ikat dan u ∈ [0,1] untuk tiap helai. Periksa u = 0 secara visual. Ini proksi pemetaan dan tidak menjamin semua akar anatomi teridentifikasi. Untuk Gratia, baca ID nape dari analysis.json dan beri profil wisp dengan parameter tengkuk. Pertahankan label mesh, indeks, bobot, material, UV dan rig.
- Interpolasikan 13 stasiun dari pemetaan asli. Gunakan prior kelengkungan HAIR-01 bila kurva AnyHair cocok. Ambil beban linear, sentripetal dan tangensial dari lintasan dunia serta perubahan gravitasi di ruang kepala. Pertahankan massa terdistribusi, kontak bergerak dan XPBD distance dari HAIR-07. Atur respons melalui peran, panjang, lebar, kelengkungan, arah dan lokasi. Penampang mengikuti arah dan puntiran dengan transisi rotasi berdasarkan lebar. Kunci translasi u = 0 saja pada kelompok bebas.
- Lakukan koreksi unilateral wajah saat transfer. Batasi perubahan metrik setiap segitiga lewat tiga iterasi proyeksi polar dan solusi kuadrat terkecil sparse, dengan kesetiaan ke perpindahan awal. Rentang singular 1 ± 0,055 adalah target lokal lunak. Verteks berimpit dalam satu kelompok berbagi koreksi numerik. Mesh tetap utuh. Periksa regangan aktual sesudah proyeksi dan jangan menganggap kontak sudah hilang.
- Gunakan H dan D serta satu jalur bake HAIR-07. Pada bagian berpengaruh leher, periksa hasil skin yang benar-benar dievaluasi saat reload. Cakupan primer mengukur delta key di ruang kepala sebelum skin. Audit BVH memakai geometri hasil evaluasi. Ukur juga galat titik ikat terhadap pose sama tanpa gerak sekunder.

## Kontrol dan preset

Enam parameter lama tetap memakai rentang 1–10 di HAIR-07. Independence sudah mengatur perbedaan respons dan kopling. Inertia, Flexibility serta Persistence mengatur gerak lanjutan. Kebutuhan terpisah yang tersisa adalah pengaruh pangkal pada frekuensi dan redaman tanpa mengubah input global.

**Proximal Flexibility** eksperimental 1–10. Pada level L, faktor laju lokal adalah 2 pangkat ((6 − L) / 6 × exp(−(u / 0,33)²)). Faktor ini memengaruhi kekakuan efektif, redaman dan lentur. Akar tetap terikat. Peningkatan level melunakkan pangkal. Nilai 6 netral terhadap profil baru. Setel proximal_by_role untuk penggantian regional. Pada C1 60 Hz pengujian satu faktor 1 → 10 memberi rerata RMS tiga stasiun bebas pertama 3,33 → 5,40 mm dan ujung 22,36 → 21,87 mm. Ada interaksi melalui rantai. Lihat calibration.json dalam QC untuk semua level.

| Preset | Intensity | Flexibility | Inertia | Persistence | Independence | Internal | Proximal |
|---|---:|---:|---:|---:|---:|---:|---:|
| C1 | 7 | 5 | 5 | 5 | 5 | 5 | 6 |
| C2 | 10 | 7 | 8 | 8 | 5 | 5 | 6 |
| C3 | 10 | 7 | 8 | 8 | 10 | 10 | 6 |

C1 mempertahankan enam level C. Respons fisik berubah karena distribusi dan transfer baru. C2 mengubah empat pengendali sekaligus. C3 hanya mengubah dua pengendali terakhir dari enam kontrol lama dibanding C2. Angka ini belum menjadi standar produksi.

## Pengukuran dan batas

Untuk setiap ID, ambil RMS panjang vektor relatif kepala dalam jendela ±0,03 pada u = 0,10, 0,25, 0,50, 0,75 dan 1,00. Interpolasi observasi kuadrat dari dua sisi bila jendela kosong. Laporkan rerata antar-ID berbobot sama, perubahan sudut empat segmen pusat penampang terhadap rest, torsi guide, residual rigid fit dan selisih lintasan ujung terhadap kelompok bebas dengan akar terdekat. Untuk recovery hitung waktu sejak F102 sampai seluruh titik kelompok bertahan di bawah 5 mm. Nilai null berarti durasi pengamatan awal habis. settling menambahkan tiga detik numerik dengan kepala dan tubuh diam untuk C1–C3 serta memverifikasi prefiks solver persis. Timeline video dan bake tidak berubah. Beda laju memakai RMS posisi 60 vs 120 Hz pada frame bake.

Laporkan P99 regangan absolut, maksimum ekstensi dan kompresi, proyeksi luas bertanda, serta hitungan segitiga baru pada pose yang sama. Overlap BVH mencakup permukaan transparan. Kedalaman dihitung terpisah pada proksi guide, termasuk sampel tengah dan stasiun setara antarhelai. Durasi proksi memakai sisa tambahan > 0,01 mm setelah solve. Durasi mesh memakai frame dengan minimal satu pasangan segitiga baru. Keduanya menghitung sampel dibagi laju. Kontak per bidang dapat berganti pasangan selama interval. Sweeping linier dan sampel proksi tidak menjamin bebas tembus.

## Pemulihan CPU

Verifikasi [manifest](../revisions/hair071/recovery-manifest.json) dan SHA privat. Gunakan direktori W baru, salin masukan dari HAIR-07, ganti nama salinan QC.json induk menjadi parent.json, lalu ekstrak profil privat. Gunakan jalur absolut untuk W, BPY (Python Blender), dan PBD_SRC. Setel environment Python analisis seperti HAIR-07. Jangan menjalankan skrip dari arsip luar. Lewati render bila hanya memeriksa bake tersimpan.

```bash
set -eu
S="$PWD/revisions/hair071"
export OPENBLAS_NUM_THREADS=1 HAIR_LIB="$W/rod.so" PBD_SRC
bash "$S/../hair07/build.sh"
(cd "$S" && python -m unittest test_full)
python "$S/audit.py" "$W"
python "$S/full.py" "$W" C1 C2 C3
python "$S/calibrate.py" "$W"
python "$S/settle.py" "$W"
for k in C1 C2 C3
do
  "$BPY" "$S/preview.py" "$W" "$k" bake
  "$BPY" "$S/contacts.py" "$W" "$k"
done
"$BPY" "$S/contacts.py" "$W" inspect
for k in A C C1 C2 C3
do
  "$BPY" "$S/preview.py" "$W" "$k" render
done
python "$S/metrics.py" "$W" A C C1 C2 C3 combine
python "$S/review071.py" "$W" charts video
```

Perubahan profil memerlukan folder baru. Render yang sudah memiliki gambar dan catatan waktu akan dilewati saat resume.
