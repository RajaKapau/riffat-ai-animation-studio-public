# HAIR-03 · Material rambut berbasis referensi

Owner memilih A asli pada HAIR-02. Rekonstruksi B/C saat itu ditolak. Huruf B/C dalam **HAIR-03** adalah dua eksperimen baru pada mesh A. Tidak ada perubahan default produksi. Owner kemudian menerima arah shading B untuk baseline [HAIR-04](HAIR04.md).

## Pemakaian pada salinan privat

Gunakan runtime Blender bersih dengan autoexec mati. Tambahkan direktori `revisions/hair03` ke jalur modul tepercaya. Kunci mesh, pose, lampu, eksposur dan transformasi warna. Periksa lisensi model dan tekstur secara terpisah. Jangan menjalankan skrip dari aset.

```python
from material03 import apply
from qc03 import snapshot

# slots maps verified object slot indices to ascending local Z (tip, root).
# bindings maps the same indices to role -> bpy.types.Image, or None for labeled graphs.
before = snapshot(obj)
apply(obj, slots, "B", uv=atlas, bindings=bindings, flip_green=directx)
assert snapshot(obj) == before
apply(obj, slots, "C", uv=atlas, bindings=bindings, flip_green=directx)
assert snapshot(obj) == before
apply(obj, slots)  # restore original material pointers
```

- **Analysis** · `analysis03.flow_stats` memeriksa turunan bidang UV per segitiga dengan bobot luas. Gunakan koordinat dan UV terpisah di seam, searah per sudut. Bandingkan sumbu V terhadap arah clump dan periksa atlas. Area melengkung memerlukan pemeriksaan visual. Panggil `revisions/universal/surface_integrity.py` dalam mode inspeksi. Jangan menghaluskan custom normals secara otomatis.
- **Material** · `material03` memerlukan slot OBJECT dengan graf sumber, tekstur berlabel atau bindings eksplisit. Gunakan BaseMap sRGB beserta alpha, NormalMap tangent Non-Color dan SpecularMask Non-Color kanal R. Jika sumbu V tidak mengikuti rambut, kalibrasi ulang atlas atau kembali ke A. Jangan menerapkan preset ini secara buta. Ketinggian lokal per slot menjadi pendekatan akar–ujung untuk pose statis. Batas ini tidak memodelkan panjang lintasan kepangan atau rambut mengarah ke atas.
- **Surface** · C memakai B dengan normal lebih kuat, variasi roughness dan bump 1D melintang U dengan drift lambat sepanjang V. Jarak bump mengikuti unit objek. Kalibrasi ulang skala per model. Tanpa serat tambahan, AO buatan atau Shader to RGB. Pantulan kedua dicampur dengan bobot terbatas. Lift dari warna dasar membantu bayangan dan bersifat stilisasi.
- **Local geometry** · `local03.probe` mengembalikan salinan koordinat untuk mengukur dampak koreksi terlokalisasi. Gunakan bobot nol di anchor, batas jarak, serta perbandingan proyeksi dan kontak. Tidak ada jalur penerapan otomatis.
- **Reconstruction** · [HAIR-01](HAIR01.md), AnyHair dan [HAIR-02](HAIR02.md) tetap independen. **Dynamics** tetap tertunda. Profil di [profiles.json](../revisions/hair03/profiles.json) adalah eksperimen internal.

Jalankan `python -m unittest test_hair03` dari direktori modul dan `python smoke.py` dalam proses Python terpisah dengan bpy 5.2.6. Smoke mengosongkan scene prosesnya. `qc03` memeriksa mesh, indeks, bobot dan rig serta graf datar material baru. Digest graf tidak menggantikan pemeriksaan image pack, lampu, kontrol scene dan kelompok node eksternal. Abaikan kesamaan biner file blend sebagai indikator determinisme.

## Hasil statis

17 gambar privat diperiksa dari manifest HAIR-02. Kalibrasi perspektif berdasarkan bentuk kepala dan aksesori memberi deviasi sekitar 1–3 piksel pada landmark depan. Di ROI poni kiri dan kanan layar, median luminans tampilan acuan 187/118. Memindahkan lampu A mengubahnya dari 161/174 menjadi 175/129. Mengganti Standard dengan AgX pada lampu yang sama memberikan 161/127. Bayangan kulit di bawah mata dan hidung turut mengubah persepsi kedalaman poni.

V lebih sejajar sumbu tinggi daripada U pada 93,4% luas valid depan dan 87,3% belakang. Tekstur dan arah highlight mendukung orientasi V. Uji rotasi 0 dan 0,25 putaran pada B awal menunjukkan pita yang lebih jelas pada 0,25. Mask R mengatur sebaran dan kontribusi lobe kedua. Normal G dibalik. Pemetaan kanal lain tidak dianggap pasti. Silver Palace dalam Gacha Setup 3.9.6 dipakai untuk referensi dua lobe dan mask, tanpa memuat add-on atau menyalin graf. Lihat [registri](registries/dependencies.json) dan [atribusi](../THIRD_PARTY_NOTICES.md).

Pada B akhir, pemisahan poni meningkat dan kedua mata tetap terbaca. Median 174/108 lebih mendekati selisih acuan dibanding A atau C (168/107). Sebagian area gelap lebih rata dari acuan. Pita terang berubah seiring arah lampu. Detail C halus dan belum memberi keuntungan jelas untuk memilihnya. Uji koordinat 0,3 mm pada satu lapisan menghasilkan deviasi maksimum 0,31 px dari depan dan 0,35 px diagonal. Tidak cukup bukti untuk mengubah mesh. Rekomendasi B untuk tinjauan owner, dengan A sebagai fallback.

[Data QC](../validation/hair03.json) mengacu pada pose statis. Angka IoU berasal dari mask HAIR-02 yang diwarisi melalui identitas mesh. Ketidakpastian kamera, bagian yang tertutup, mask warna dan tepi alpha membatasi maknanya. Screenshot tidak menentukan geometri tersembunyi, ketebalan fisik, fungsi BRDF, respons kamera atau pengaturan cahaya asli. Lihat [pemulihan](RECOVERY.md#hair-03).
