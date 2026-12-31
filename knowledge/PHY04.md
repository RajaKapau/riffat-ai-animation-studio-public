# PHY-04 · Dua skala respons elastis

Owner menerima C dari [PHY-03](PHY03.md) sebagai dasar eksperimen General Motion. [Implementasi](../revisions/phy04) · [Tiga kontrol](../revisions/phy04/controls.json) · [Bukti numerik](../validation/phy04.json). Engineering lulus untuk fixture ini. Review visual owner masih diperlukan. Tidak ada perubahan profil produksi, Elastic Flexibility 1–20, Body Size, Shape atau Bounce.

## Pilihan arsitektur

Pada impuls gabungan 60 Hz, uji penggantian parameter jaringan PHY-03 terlebih dahulu memakai rasio massa depan 6, rasio compliance 9, ζ 0,35 dan coupling 0,45 N/m. Puncak pusat depan berubah dari 4,83 menjadi 3,62 mm, perbedaan wilayah tengah mencapai 1,04 mm dan centroid berubah 0,71 mm. Satu uji ini tidak meniadakan semua kemungkinan tuning. Mengganti satu-satunya medan General tidak menjamin acuan identik atau menghasilkan residual independen yang bisa diukur. Karena itu gunakan kopling satu arah terhadap keadaan General.

A = G dari PHY-03 C, dengan NatuPy 400 mL none, softness 1,5, damping 1, compact mapping dan XPBD asli. B = G + U. G dihitung sekali untuk tiap impuls dan frekuensi, dipakai bersama sebagai array read-only. SHA-256 per pasangan dihitung atas byte float64 C-order. Kedua sisi blok dievaluasi, blok pertama ditampilkan. G dan U adalah delta lokal relatif carrier. Transformasi rigid dunia diterapkan sekali ketika menggambar.

U dipicu oleh selisih G pusat depan dan rerata G pada cincin kedalaman 0,5, tanpa akselerasi carrier kedua. Untuk tiap blok bangun Laplacian L pada edge segitiga dengan bobot (0,02 m / panjang edge)². Kekakuan per massa K = 90 L + diag(265 + 900(1−d)²) dalam s⁻² dengan d kedalaman. Proyeksikan ke subruang pin tetap dan jumlah simpangan nol per sumbu. Mode eigen adalah solusi jaringan spasial terhubung. Tidak ada fase manual, penundaan per wilayah atau osilator animasi terpisah.

Persamaan setiap mode adalah q″ + 2αq′ + λq = f, dengan λ eigenvalue kekakuan dan f proyeksi gaya relatif spasial. Integrasi memakai konvolusi eksak untuk input linier sepotong, kondisi awal diam. Kontak terhadap lantai lokal diproyeksikan dengan redistribusi vertikal ke simpul bebas. Koreksi volume Newton PHY-02 memakai arah horizontal bererata nol per blok sehingga tidak mengubah kontak vertikal. Kedua koreksi ini berlaku pada keluaran, tanpa umpan balik ke G. Model membran efektif ini belum merupakan simulasi material volumetrik atau kontak dua arah.

## Tiga kontrol sementara

| Kontrol | Setelan | Hubungan dengan solver |
|---|---|---|
| Internal Intensity | 2× | Gain per blok = target × puncak norma G pusat / puncak norma U mentah pusat, konstan untuk seluruh klip sebelum proyeksi akhir. Jika tidak ada respons maka gain nol. |
| Internal Persistence | 3× | α = 1,83 / persistence + 0,003(λ−λ minimum) dalam s⁻¹. Laju dasar 0,61 s⁻¹. Mode spasial lebih tinggi teredam lebih cepat. Faktor ini tidak menjamin rasio waktu yang persis sama. |
| Internal Spread | Medium | Beban Gaussian pada jarak rest dari pusat depan, σ 19 mm, dikalikan masker mobilitas PHY-03. Kekakuan jaringan menyebarkan respons. |

Batas input prototipe adalah intensitas 0–2, persistensi 1–3 dan hanya Medium. Evaluasi artistik hanya memakai setelan di tabel. Tidak ada pemetaan ke skala historis. Normalisasi mengakses seluruh klip sehingga hasil belum kausal untuk playback live. Mengubah panjang atau puncak klip dapat mengubah gain. Hentikan bila pemeriksaan geometri gagal, jangan melemahkan gate demi angka target.

## Pengukuran berpasangan

Klip 6 detik, impuls carrier halus sin⁴ pada 0,30–0,70 s kemudian diam. Lateral dan vertikal memakai stroke 8 mm. Gabungan memadukan translasi tiga sumbu dengan rotasi sesuai [fixture](../revisions/phy04/fixture.py). Sumber PHY-03 tidak diubah. Input baru ini memerlukan solve baru untuk G. Semua metrik dihitung sebelum subsampling video.

Intensitas terukur adalah max ‖B−A‖ / max ‖A‖ di pusat depan blok yang sama setelah proyeksi. Puncak boleh berbeda waktu. Ini bukan rasio total B terhadap A. Waktu reda dihitung dari akhir impuls hingga sampel setelah pelampauan terakhir 5% puncak masing-masing, dengan minimal 0,25 s tersisa. Persistensi terukur = waktu reda U / waktu reda G. Resolusi waktu 16,67 atau 8,33 ms. Rata-rata aritmetika 12 pengamatan (dua blok × tiga impuls × dua laju) adalah 1,994× dan 2,91×. Kedua blok dan kedua laju tidak independen.

| Impuls | Hz | Puncak G / U (mm) | Intensitas | Reda G / U (s) | Persistensi | Strain A / B (%) |
|---|---:|---:|---:|---:|---:|---:|
| Lateral | 60 | 3,62 / 7,20 | 1,993 | 1,65 / 4,47 | 2,71 | 13,46 / 20,19 |
| Lateral | 120 | 3,97 / 7,92 | 1,994 | 1,67 / 4,47 | 2,68 | 16,19 / 22,04 |
| Vertikal | 60 | 2,97 / 5,91 | 1,992 | 1,05 / 3,47 | 3,30 | 5,80 / 15,51 |
| Vertikal | 120 | 3,26 / 6,50 | 1,995 | 1,07 / 3,48 | 3,26 | 6,67 / 16,95 |
| Gabungan | 60 | 4,83 / 9,63 | 1,995 | 1,52 / 4,33 | 2,86 | 19,05 / 27,19 |
| Gabungan | 120 | 5,45 / 10,87 | 1,995 | 1,65 / 4,33 | 2,62 | 23,54 / 31,17 |

Tabel memakai pusat blok pertama dan strain maksimum kedua blok. Setelah G reda, U masih mencapai 2,14–5,65 mm dan bertahan tambahan 2,41–2,82 detik. Selisih maksimum lintas laju pada jam 30 FPS mencapai 1,44 mm untuk A, 1,65 mm untuk U, 1,60 mm untuk B. Laju solver tetap berpengaruh.

Pada gabungan 120 Hz, puncak rerata norma U di pusat dan cincin hingga radius 30, 50, 60, 70 dan 100 mm adalah 10,87 / 6,16 / 1,53 / 1,37 / 0,57 / 0,40 mm. Ambang 10% dari puncak tiap wilayah tercapai pada sampel 66 / 67 / 71 / 70 / 68 / 66. Dua wilayah pertama di sekitar pusat tertinggal sekitar 8 dan 42 ms. Pelemahan spasial terlihat pada data, tetapi onset tidak monoton hingga batas. Koreksi keseimbangan global dapat langsung memengaruhi daerah luar. Satu sampel beda belum membuktikan jeda yang terlihat pada video.

A dan B memiliki nol inversi tetrahedron terhadap pusat tetap, nol drift pin, nol penetrasi bidang dan galat volume maksimum <0,000001%. Perubahan centroid simpul akibat U <10⁻¹² mm. Strain edge maksimum naik dari 23,54% ke 31,17%, P99 terburuk dari 3,86% ke 10,02%. Plafon historis 41% hanya gate regresi. Pengukuran diskret tidak mencakup self-contact, collision kontinu atau anatomi dan pakaian produksi.

## Video dan pemulihan

MP4 CPU 1760 × 1120, 30 FPS, 36 s. Lateral mulai 0 s, vertikal 12 s dan gabungan 24 s. Enam detik asli diikuti replay 0,5× waktu sumber 0,4–3,4 s. Kedua panel memakai kamera tetap dan skala sama, sampel 120 Hz setiap 4 atau 2 langkah. Tidak ada amplifikasi. Biru menandai G, emas menunjukkan pusat hasil akhir dan cincin material B, garis penghubung adalah U terproyeksi. Lingkaran 10/21/33 mm bergerak menurut bobot barycentric di grid. Garis putus-putus menandai siluet rest. Grafik menunjukkan norma delta lokal pusat dalam mm pada jam sumber.

Gunakan environment CPU dan [pin PHY-02](PHY02.md#reproduksi-terisolasi) yang sama dengan PHY-03. Diperlukan checkout eksternal NAT dan PBD_SRC, NumPy, SciPy, OpenCV, FFmpeg libx264 dan g++ sesuai petunjuk tersebut. Hanya bridge XPBD lama yang dikompilasi. Semua output tetap di luar Git.

```bash
set -eu
test "$(git -C "$NAT" rev-parse HEAD)" = 1a670c3200bfa291daf37f8d082a164c81fd90ea
test -z "$(git -C "$NAT" status --porcelain)"
work=$(mktemp -d)
export PBD_SRC PHY_LIB="$work/phy.so" PYTHONPATH="$NAT/src" OPENBLAS_NUM_THREADS=1
bash revisions/phy02/build.sh
p=revisions/phy04
python "$p/fixture.py" "$work"
python "$p/benchmark.py" "$work"
python "$p/preview.py" "$work" "$work/PHY-04.mp4"
ffmpeg -v error -xerror -i "$work/PHY-04.mp4" -f null -
python tests/check.py
```

Jika cache G utuh dan sesuai checkpoint, mulai dari benchmark.py. Jika residual juga tersedia dan tervalidasi, mulai dari preview.py. Jangan mencampur cache antarversi.
