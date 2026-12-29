# Prioritas

1. Kurangi biaya render tanpa menurunkan kualitas visual Bentham Final V3.
2. Profilkan utilisasi GPU yang rendah. Ukur durasi pemuatan scene, evaluasi CPU, kernel, denoise, baca/tulis PNG, komposit dan encoding pada frame sebanding. Uji dugaan hambatan CPU sebelum optimasi.
3. Pertahankan regresi dan pisahkan preset karakter baru dari algoritme umum. Perubahan visual memerlukan keputusan pemilik.

## OPT-01–05

Audit sumber, instrumentasi, reuse kompositor dan regresi CPU tersedia. Langkah berikutnya adalah [satu validasi GPU terbatas](knowledge/PERFORMANCE.md) setelah izin. Identifikasi tahap dominan sebelum mengubah bake, sampling atau denoise.
