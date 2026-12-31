# PHY-03 · Deformasi terdistribusi dan integrasi Blender

Branch eksperimen dari PHY-02 b443f9fa412bbfc4f794a90a70b3c1cfe28c2f3e. [Hasil lengkap](../validation/phy03.json) · [Konfigurasi](../revisions/phy03/settings.json) · [Kode](../revisions/phy03) · [Metode dan fixture PHY-02](PHY02.md) · [Pin](registries/dependencies.json).

**Keputusan** — C layak ditinjau secara visual. Engineering lulus pada dua blok netral 400 mL, dua frekuensi dan satu demonstrasi rig. Persetujuan artistik belum diberikan. Backend produksi, Body Size, Body Shape dan arti Elastic 1–20 tetap. Jangan otomatis mengonversi level ke parameter eksperimen. Hasil ini tidak mengukur karakter, pakaian produksi atau keamanan anatomi.

## Urutan seleksi

1. A memakai langsung hasil dan bake C dari PHY-02. Pemilik menerima engineering PHY-02, sasaran artistik belum tercapai. Untuk kalibrasi, pertahankan interpolasi Gaussian, XPBD, bidang dan koreksi volume A pada gerak gabungan 60 Hz. Sumber NatuPy di src/natupy/model.py membagi stiffness dengan softness, menskalakan arah strap dengan 1/√softness dan mengalikan damping dengan faktor damping. Hanya setelan upstream standar yang dibandingkan upstream dengan FEM. Gunakan dua model independen per sisi, kondisi none dan arm nol.
2. Uji 3 × 4 kombinasi (sel 1/1 memakai arsip). Semua bebas inversi, penetrasi bidang dan pergeseran pin. Tidak ada lag relatif satu sampel yang terdeteksi lewat korelasi tengah–depan. Softness 2 tidak mencapai pemulihan 0,1 mm di akhir klip pada damping mana pun. Damping 0,25 juga gagal pulih pada semua softness. Pilih **1,5 / 1** untuk peningkatan RMS lokal dengan sisa akhir 0,041 mm. Alternatif 1,5 / 0,75 pulih terlalu dekat akhir rekaman (1,483 dari 1,5 detik yang tersedia). Kalibrasi sendiri memperbesar respons tanpa propagasi yang jelas.

| Softness / damping | Puncak mm | RMS lokal mm | Pulih s | Strain maks % |
|---|---:|---:|---:|---:|
| 1 / 1 | 4,716 | 0,282 | 0,183 | 4,64 |
| 1,5 / 1 | 8,536 | 0,508 | 1,183 | 7,44 |
| 1,5 / 0,75 | 8,646 | 0,522 | 1,483 | 7,50 |
| 2 / 0,25 | 14,496 | 1,010 | belum | 13,50 |

3. Gunakan ulang respons terpilih. Bandingkan bobot ternormalisasi 19 titik per sisi pada 60 Hz. Compact memakai Wendland C2 dengan radius 85 mm. Depth mengubah metrik jarak menjadi anisotropik dan memperkecil pengaruh di dekat penambat secara kontinu. Semua tetap menggunakan masker pin. Kontras adalah RMS selisih delta antartetangga dibagi RMS delta pada area mobilitas >0,9 sebelum proyeksi. Strain dan fase diukur sesudah proyeksi.

| Mapping | Kontras gabungan | Strain gabungan % | Fase loop ms |
|---|---:|---:|---:|
| Gaussian 23 mm | 0,2001 | 7,44 | 0,529 |
| Compact | 0,2035 | 7,50 | 0,537 |
| Depth + attachment | 0,1828 | 9,11 | 0,618 |

Compact memberi sedikit peningkatan variasi spasial. Bukti tidak mendukung Gaussian sebagai penyebab utama hilangnya beda fase. B menggunakan compact dan proyeksi A. C menggunakan target compact yang sama dengan B.

## Dinamika C dan pemisahan kontribusi

[Coupled](../revisions/phy03/model.py) menerima satu medan target g(t) dari NatuPy. Pada mesh rest gunakan simpangan u, massa M, redaman D, stiffness target K dan Laplacian konektivitas L. Integrasikan M u″ + D u′ + K(u−g) + kₛ L u = 0 secara backward Euler. Kontrol penambat nol dieliminasi dari sistem. Tidak ada gaya percepatan kedua, jalur lingkaran atau offset waktu per wilayah.

Kedalaman d ternormalisasi dari belakang ke depan. Massa nodal efektif 0,003(1+3d) kg dan compliance 0,06(1+5d⁴) m/N merupakan parameter numerik, bukan estimasi massa jaringan. K adalah invers compliance. D = 2ζ√(MK), ζ = 0,65. Coupling geser 0,65 N/m. Variasi impedansi dan kopling menyebarkan respons. Penyaringan awal dengan gradien kuadrat, rasio massa 2 dan ζ 0,52 memberi fase 18,62 ms pada 60 Hz. Uji gradien pangkat empat dan ζ 0,65 menghasilkan 35,83 ms pada rasio 3 dan 43,95 ms pada rasio 4. Pilih rasio 4 untuk pemisahan waktu dengan strain gabungan 9,25% pada 60 Hz. Perubahan pertama melibatkan beberapa faktor sekaligus.

Setiap langkah memakai bridge native PHY-02 dan PositionBasedDynamics XPBD distance, empat sapuan, compliance edge 0,4 m/N dan invers massa efektif dari diagonal sistem implisit. Pertahankan batas bidang, lalu koreksi volume Newton horizontal per blok. Hitung kecepatan berikutnya dari posisi terkoreksi. Proyeksi ikut memengaruhi langkah selanjutnya. Ini model permukaan terkopel dengan volume global per blok, bukan FEM volumetrik penuh.

Ablasi faktorial C pada gerak gabungan 120 Hz. Pertahankan jaringan, target, pin dan bidang. Hanya nyalakan atau matikan XPBD edge serta koreksi volume.

| XPBD | Volume | Strain maks % | Galat volume maks % | RMS lokal mm |
|---|---|---:|---:|---:|
| mati | mati | 16,42 | 3,442 | 0,456 |
| aktif | mati | 12,30 | 3,433 | 0,448 |
| mati | aktif | 14,94 | <0,000001 | 0,465 |
| aktif | aktif | 10,26 | <0,000001 | 0,454 |

Dengan volume aktif, XPBD menurunkan strain sekitar 4,68 poin persentase. XPBD jarak sendiri tidak mempertahankan volume. Fase terutama muncul dari respons jaringan, bukan dari penambahan XPBD saja.

## Benchmark dan ketidakpastian

Delapan klip tiga detik yang sama dengan PHY-02 per frekuensi, termasuk rotasi berhenti mendadak dan loop 2 Hz. Semua kolom kecuali fase adalah maksimum antarkasus. RMS lokal mengurangi translasi rata-rata blok pertama. Strain adalah perubahan relatif absolut panjang edge. Volume dinilai per blok. Inversi diperiksa pada kipas tetrahedron terhadap pusat tetap di setiap langkah. Hasil seluruh 48 baris memenuhi nol inversi, nol pergeseran pin, nol penetrasi bidang dan strain di bawah plafon regresi historis 41%. Galat volume maksimum ≤0,000001%. Tidak ada jaminan di antara sampel atau terhadap self-intersection.

| Backend | Hz | Puncak mm | RMS lokal mm | Strain maks / P99 % | Fase loop ms |
|---|---:|---:|---:|---:|---:|
| A | 60 | 4,72 | 0,359 | 4,64 / 1,77 | −0,09 |
| A | 120 | 5,14 | 0,377 | 6,05 / 2,11 | −0,16 |
| B | 60 | 8,57 | 0,577 | 7,50 / 3,13 | 0,54 |
| B | 120 | 9,31 | 0,606 | 9,80 / 3,73 | 0,56 |
| C | 60 | 7,36 | 0,521 | 9,25 / 3,31 | 43,95 |
| C | 120 | 7,89 | 0,552 | 10,26 / 3,51 | 44,76 |

- Fase dari komponen Fourier fundamental Y pada bake 30 FPS. Positif berarti depan tertinggal dari tengah. Langkah simulasi 16,67/8,33 ms. Nilai A dan B berada di bawah resolusi tersebut. Untuk C, rentang 43,95–44,76 ms mengukur sensitivitas laju, bukan interval kepercayaan statistik. Korelasi pada jam solver memberikan 33,33/41,67 ms pada loop. Enam siklus identik bukan enam observasi independen. Puncak diskret depan C jatuh dua frame setelah tengah pada kedua bake, dibanding nol untuk A/B. Kuantisasi beda dua puncak dapat mencapai ±1 frame (33,33 ms). Bentuk gelombang dan harmonik juga memengaruhi puncak. Jangan menyamakan selisih indeks puncak dengan fase fundamental.
- Selisih maksimum bake 60 vs 120 Hz untuk A/B/C sebesar 0,456/0,821/0,633 mm. Ketidakcocokan siklus pada fase yang sama <0,000001 mm. Pada 120 Hz gerak gabungan, waktu pulih A/B/C sampai bertahan ≤0,1 mm adalah 0,183/1,308/0,992 s. Setelah berhenti berputar 1,558/1,775/1,450 s. C menambah lag terhadap input gabungan menjadi 100 ms dan strain meningkat dibanding A. Periksa penerimaan visual secara terpisah.

## Blender dan preview

[Host](../revisions/phy03/adapter.py) dan [Blender](../revisions/phy03/rig.py) saling bertukar array privat. Basis kanan/atas/belakang (x,y,z) ke Blender (x,−z,y) dalam meter. Ekstrak matriks dunia bone Carrier pada 120 Hz, verifikasi transformasi rigid, ubah ke quaternion, jalankan C dari sampel tersebut, bake pada 30 FPS sebagai shape key lokal linear sebelum modifier Armature. Jangan memasukkan motion sekunder dua kali. Ulangi pemetaan dan pemeriksaan topologi untuk rig lain.

Blender 4.3.2 memeriksa 90 frame gabungan sesudah bake dan kembali dalam proses bersih. Dua panel luar memakai simpul yang mengikuti gerak tangensial, relaksasi normal dengan tetangga, tepi terikat dan proyeksi unilateral. Terjadi 9 koreksi titik-sampel. Celah minimum sepanjang sumbu depan 0,79999 mm. Nol persilangan segitiga antarobjek menurut BVH. Galat pin maksimum 0,0000143 mm, galat geometri maksimum 0,0000306 mm, beda evaluasi sebelum dan sesudah buka ulang 0 mm. Ini uji panel terdaftar pada permukaan, belum mencakup pakaian lepas, gesekan atau collision kontinu.

Video CPU 22 detik menampilkan satu blok yang diperbesar dalam kamera carrier depan dan diagonal. Gerak gabungan pada 0–11 s dan loop pada 11–22 s. Setiap segmen berisi 3 s gerak asli, 4 s replay seperempat kecepatan dan 4 s replay diagnostik yang mengalikan delta dengan 3. Grafik selalu 1×. Marker emas dan biru muda menunjukkan sampel tengah dan depan, lingkaran menunjukkan rest. Grafik mengikuti rata-rata wilayah. Video dan Blend tetap di luar Git.

## Pemulihan

Gunakan [lingkungan dan pin PHY-02](PHY02.md#reproduksi-terisolasi), Blender 4.3.2 dan direktori baru. Tidak perlu instalasi global. NAT dan PBD_SRC menunjuk checkout bersih pada commit yang terkunci. PRIOR menunjuk cache bake PHY-02. Jika cache tidak ada, pulihkan hanya C untuk kombinasi loop 60/120 dan combined 120 melalui bench.py. Data numerik A tetap dari Git. Jangan menyimpan hasil ke direktori produksi.

```bash
set -eu
test "$(git -C "$NAT" rev-parse HEAD)" = 1a670c3200bfa291daf37f8d082a164c81fd90ea
test -z "$(git -C "$NAT" status --porcelain)"
work=$(mktemp -d)
export PBD_SRC PHY_LIB="$work/phy.so" PYTHONPATH="$NAT/src" OPENBLAS_NUM_THREADS=1
export BLENDER_USER_CONFIG="$work/config"
bash revisions/phy02/build.sh
prior=${PRIOR:-"$work/previous"}
mkdir -p "$prior"
for item in loop-60 loop-120 combined-120; do
  test -f "$prior/C-$item.npy" || python revisions/phy02/bench.py "$prior" C "${item%-*}" "${item#*-}"
done
p=revisions/phy03
python "$p/calibrate.py" "$work/screen.json"
python "$p/screen_map.py" "$work"
python "$p/probe.py" "$work"
python "$p/run.py" "$work"
python "$p/adapter.py" "$work/rig"
python "$p/report.py" "$work" "$prior" "$work/phy03.json"
python "$p/movie.py" "$work" "$prior" "$work/PHY-03.mp4"
python tests/check.py
```
