# Body Size · relative_v1

Gunakan [tabel resmi](../revisions/universal/relative_v1.json) hanya saat versi relative_v1 dipilih. Rumus target_volume_ratio = 0,5 + 0,1 × level. Persentase mengukur volume lokal terhadap PMX asli. Jangan memakainya sebagai pengali panjang atau skala tubuh global. Kontur asli memakai Body Shape 5. Preset historis Bentham tetap menggunakan definisinya sendiri.

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Volume lokal | 60% | 70% | 80% | 90% | 100% | 110% | 120% | 130% | 140% | 150% |

Kalibrasikan proksi tertutup, bobot, penambat, lapisan dan collider pada setiap model. Untuk titik awal isotropik lokal, gunakan akar pangkat tiga dari rasio. Ukur ulang volume dengan konektivitas tetap setelah penambatan dan deformasi. Level 9 memberi 1,40× volume dengan faktor linear awal sekitar 1,11869. Pertahankan ukuran statis wilayah tubuh yang tidak dipilih.

Uji seluruh rasio pada proksi sintetis di revisions/ny67/test_elastic.py. Uji ini memeriksa pemetaan dan koreksi volume. Validasi visual setiap karakter tetap terpisah.
