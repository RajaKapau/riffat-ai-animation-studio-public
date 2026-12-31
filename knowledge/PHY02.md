# PHY-02 · Benchmark deformasi lokal

Eksperimen CPU terisolasi dari main 907121397773bbaa15c270925431a260b99fa1a9. [Data 48 kasus](../validation/phy02.json), [konfigurasi](../revisions/phy02/config.json), [kode](../revisions/phy02), [pin dan atribusi](registries/dependencies.json), [lisensi](../THIRD_PARTY_NOTICES.md). Tidak ada aset produksi. Persetujuan artistik masih tertunda.

## Keputusan

A tetap fallback produksi sesuai profil historis masing-masing. Kasus beban gabungan sintetis gagal terhadap plafon regresi A di kedua frekuensi. Ini tidak membatalkan approval hasil produksi lama. B paling konsisten antarfrekuensi tetapi tidak menyelesaikan kontak dan perubahan volume. Uji awal B 60 Hz menunjukkan penetrasi 0,293 mm dan galat volume 2,097% sehingga C diperlukan. C lulus pemeriksaan geometri proxy dan layak jadi kandidat eksperimen lanjutan. Perbaikan C berasal dari keseluruhan tahap proyeksi. Kontribusi XPBD sendiri belum diisolasi.

PHY-03 layak dipertimbangkan setelah review, terutama untuk mengukur propagasi nyata antarlapisan, pengaruh pemetaan 19 titik, sensitivitas waktu proyeksi serta kontak dengan pakaian. Belum ada kalibrasi karakter, persetujuan visual, atau keputusan mengganti backend. Jangan menambahkan gaya kedua atau menganggap amplitudo lebih besar sebagai keberhasilan.

## Hasil

Nilai terburuk per kolom dari delapan kasus. P99 dihitung per kasus sebelum mengambil maksimum. CPU adalah jumlah waktu proses solve delapan kasus termasuk inisialisasi, pemetaan dan pemanasan loop, tanpa kompilasi, QC atau video. RSS adalah puncak proses Linux sampai akhir solve termasuk interpreter, pustaka dan input. Satu pengukuran per kasus dengan empat worker. Ini bukan estimasi biaya produksi.

| Backend | Hz | Puncak mm | Strain maks / P99 % | Galat volume % | Penetrasi mm | CPU s | RSS MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 60 | 29,83 | 43,26 / 18,44 | <0,000001 | 10,211 | 4,83 | 125,5 |
| A | 120 | 34,81 | 51,93 / 21,31 | <0,000001 | 12,715 | 9,66 | 189,5 |
| B | 60 | 5,04 | 7,18 / 2,15 | 2,097 | 0,293 | 8,86 | 69,7 |
| B | 120 | 5,05 | 7,24 / 2,15 | 2,105 | 0,295 | 19,08 | 78,9 |
| C | 60 | 4,72 | 4,64 / 1,77 | <0,000001 | 0 | 14,20 | 108,9 |
| C | 120 | 5,14 | 6,05 / 2,11 | <0,000001 | 0 | 27,37 | 156,1 |

Semua kasus memiliki nol inversi dan nol drift penambat dalam toleransi numerik. Kedua blok diam pada rest. Batas 41% adalah plafon regresi historis, tanpa implikasi keamanan anatomis. Ukuran strain di sini adalah perubahan panjang absolut relatif tiap edge segitiga. Distribusi dan topologi berbeda dari kostum produksi. Inversi dihitung dari determinan tetrahedron segitiga permukaan terhadap pusat tetap masing-masing blok pada setiap sampel. Uji ini tidak menyingkirkan self-intersection atau kejadian di antara sampel.

| Respons 120 Hz | A | B | C |
|---|---:|---:|---:|
| RMS lokal maks / translasi rata-rata RMS maks, mm | 2,699 / 2,649 | 0,387 / 0,391 | 0,377 / 0,385 |
| Gabungan, puncak absolut X/Y/Z mm | 32,66/14,84/18,62 | 3,94/2,24/2,89 | 4,53/2,12/2,12 |
| Gabungan, lag ms | 216,67 | 8,33 | 8,33 |
| Gabungan, pulih s | 1,442 | 0,192 | 0,183 |
| Berhenti berputar, pulih s | 1,275 | 1,467 | 1,558 |
| Langkah maksimum mm | 2,678 | 0,634 | 0,621 |
| Selisih maksimum 60 vs 120 Hz pada bake 30 FPS, mm | 8,194 | 0,076 | 0,456 |
| Loop 2 Hz, fase tengah ke depan dalam ms | +13,159 | −0,260 | −0,155 |

RMS lokal mengurangi translasi rata-rata blok pertama per sampel. Lag memakai puncak korelasi silang ±250 ms antara percepatan terbalik di pusat blok pertama dan respons permukaan depan pada sumbu dominan. Null bila sinyal tidak cukup. Lag tengah ke depan memakai korelasi serupa. Fase loop memakai koefisien Fourier kompleks 2 Hz dari bake Y pada bagian tengah dan depan. Positif berarti depan tertinggal. Angka submilidetik B/C di bawah satu langkah simulasi dan tidak membuktikan jeda yang terlihat. Selisih posisi untuk fase identik pada dua siklus berturut-turut di bawah 0,000001 mm. Data juga memuat langkah dan beda kecepatan pada sambungan. Waktu pulih dihitung setelah input selesai sampai seluruh titik bertahan dalam 0,1 mm hingga akhir rekaman. Null untuk rest, loop atau belum pulih. Batas ini khusus fixture.

## Kontrak dan batas pemetaan

1. Dua blok membulat tertutup masing-masing 400 mL dengan total 196 vertex. Rest, vertikal, lateral, kedalaman, rotasi berhenti mendadak, kombinasi, periodik dan loop masing-masing 3 detik. Grid, jam, pose dan kamera identik. Input analitik dalam meter, sumbu kanan/atas/belakang. Quaternion xyzw dinormalisasi menjadi matriks sehingga tanda ganda setara. Tolak loncatan >5 cm atau >0,5 rad per sampel dan mulai segmen baru dengan state bersih. Data capture berisik tetap perlu disaring sebelum diferensiasi. Loop mengulang tiga siklus awal dan satu sesudahnya untuk menjaga turunan dan state.
2. Backend.solve mengembalikan delta lokal meter per vertex per langkah. A memanggil elastic20.solve asli Level 15, rasio 1, Shape 5, Bounce OFF. Lag warisan berbasis jumlah frame, sehingga durasi fisik berubah menurut Hz. A menghitung percepatan titik dan tidak menambahkan gravitasi statis. B mengubah basis dengan diag(−1,1,−1). drive_from_poses memakai spline posisi dan beda rotasi relatif untuk gaya spesifik gravitasi dikurangi percepatan (m/s²), kecepatan (rad/s) dan percepatan sudut (rad/s²). Gravitasi dunia Y −9,80665. Model baru tiap sisi dan klip, sampel pertama menginisialisasi input. Gerak lengan nol.
3. B memakai NatuPy 0.1.0, Python ≥3.9 stdlib, reduced model eksperimental untuk dewasa. 19 delta per sisi dipetakan dari rest melalui Gaussian ternormalisasi 23 mm dan masker mobilitas kedalaman. Tanpa simulasi collision bawaan. Fixture netral menguji transfer dan tidak memodelkan anatomi bebas. Volume eksplisit per sisi harus 100, 200, 300, 400, 534.21, 635.07, 743.54, 859.93 atau 984.55 mL. Kondisi none, bra, sports, bikini. Softness 1–2, damping 0,25–1. Hanya 400/none/1/1 diuji. Usulan kontrol terpisah memakai besaran tersebut setelah kalibrasi. Jangan mengonversi Body Size atau Elastic 1–20, membulatkan volume atau mengaktifkan otomatis.
4. C hanya memproyeksikan prediksi B. Fungsi native XPBD::solve_DistanceConstraint pada edge dengan empat sapuan bergantian, massa invers relatif sesuai mobilitas, stiffness nominal 8000 N/m dan lambda baru setiap timestep. Kontak unilateral bidang lokal 1 mm di bawah dasar. Koreksi Newton horizontal menjaga volume tanpa memindahkan pin atau mengubah tinggi kontak. Seluruhnya offline tanpa feedback gaya atau simulasi pakaian. Tidak ada solver tambahan dari Symplect3D. Rust 1.85+ dan fitur model opsional 400_bra hanya dikaji sebagai referensi. SOFA ditunda.
5. Bake NPY delta lokal pada 30 FPS melalui sampling setiap 2 atau 4 langkah. Belum berupa shape key Blender. Preview CPU 24 detik memakai bake 120 Hz, dua kamera ortografis terkunci pada carrier, tanpa pembesaran delta. Garis emas menunjukkan bidang kontak. Warna edge mewakili strain dan grafik X/Y/Z menunjukkan perpindahan rata-rata patch depan blok pertama. SHA-256 MP4 lokal `4ef0c6c2e4efa8279f44af2eb0960ceb3168dd3806ad4e05e04ef195b2c64aa2`. Media disimpan di luar Git.

## Reproduksi terisolasi

Gunakan checkout bersih dari dua sumber di registry pada commit persis di bawah, tanpa instalasi global. Jalankan dari root dengan environment CPU SYS-06 (Python 3.12.14, NumPy 2.2.6, SciPy 1.18.1, OpenCV headless 4.12.0.88, FFmpeg 7.1.5 libx264 dan g++ 14.2). Variabel NAT dan PBD_SRC menunjuk direktori checkout eksternal. Jangan muat library dari sumber tidak tepercaya.

```bash
set -eu
test "$(git -C "$NAT" rev-parse HEAD)" = 1a670c3200bfa291daf37f8d082a164c81fd90ea
test -z "$(git -C "$NAT" status --porcelain)"
work=$(mktemp -d)
export PBD_SRC PHY_LIB="$work/phy.so" PYTHONPATH="$NAT/src" OPENBLAS_NUM_THREADS=1
# build.sh memverifikasi f8bf0670f95d94cd3231fedc3777c193dc369e02
bash revisions/phy02/build.sh
python revisions/phy02/bench.py "$work/cache"
python revisions/phy02/phase.py "$work/cache" > "$work/phy02.json"
python revisions/phy02/preview.py "$work/cache" "$work/PHY-02.mp4"
python tests/check.py
```

Uji backend opsional dilewati bila sumber atau bridge tidak tersedia. Periksa jumlah skip. Hasil yang disimpan adalah satu run. CPU dan RSS akan bervariasi.
