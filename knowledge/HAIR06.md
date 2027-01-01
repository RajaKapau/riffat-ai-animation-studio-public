# HAIR-06 · Warna dan material hibrida

Owner memilih B HAIR-05 sebagai dasar pengujian. Kesetaraan bentuk dengan referensi masih tertunda. Semua kandidat memakai mesh tersebut beserta shape keys, UV, rig, bobot dan pose yang sama. A mempertahankan material HAIR-03 B. B mengubah warna dan respons cahaya. C menambahkan detail serat dan visibilitas alis. Semua perlakuan bersifat opt-in. A adalah fallback material dan PMX asli tetap menjadi fallback produksi.

## Rekonstruksi warna

Gunakan direktori privat baru dan [manifest](../revisions/hair06/recovery-manifest.json). Pemeriksaan 17 screenshot memanfaatkan kamera yang dikunci dari landmark nonrambut, segitiga terdepan dan irisan mask valid yang dierosi. Pisahkan poni, crown, pelipis, pembingkai wajah, lapisan samping, kepangan, kuncir dan ujung kuncir. Sampel kecil atau area yang tidak terlihat boleh kosong. Pergeseran kamera dan tumpang tindih bisa memindahkan klasifikasi antarzona.

Pada lima crop yang memiliki pasangan render, bandingkan median warna dan persentil terang/gelap. Fungsi suggest di calibrate.py menghasilkan saran awal dari rasio midtone lintas sudut. Abaikan clipping, sampel gelap dan populasi kecil. Gunakan median log, penyusutan ke netral dan batas gain. Cahaya, exposure serta transformasi warna sumber tidak bisa dipisahkan secara unik. Gain final dipilih manual setelah melihat distribusi A, memperhitungkan gamma dan fill baru. Arah koreksi poni dan pembingkai wajah berlawanan. Hindari menggelapkan seluruh kuncir mengikuti sisi yang membelakangi lampu.

## Adaptasi graf

Audit [Gacha Setup 3.9.6](../THIRD_PARTY_NOTICES.md#hair-06) mencakup pembungkus SP - Hair dan koneksi grup SP - Hair Shader. Graf library mengalirkan gamma 1,22 ke jalur terang dan bayangan berwarna. Normal hasil konversi, vektor cahaya dan lighting factor mengatur campuran. Kanal G menggeser pita UV dan R memberi bobot kilau. Dua respons Kajiya, ambient dan rim menuju emission. Builder Python sp_shader/hair.py menggunakan kontrak berbeda dengan R untuk pergeseran, G/B untuk dua respons dan A untuk dasar. Jangan menyamakan versi graf. Pada atlas depan gunakan susunan Python, pada belakang G/B kosong sehingga gunakan R untuk primer dan A untuk modulasi lainnya.

Implementasi independen memakai koreksi gamma lebih ringan, gain RGB per zona, variasi per ID dan lapisan, gradasi akar–ujung serta fill bertinta untuk warna bayangan. Relief memakai pembalikan G normal DirectX. Arah clump diproyeksikan ke bidang singgung, dengan cadangan dari UV saat proyeksi terlalu pendek. Mask menggeser rotasi dan mengatur respons dua BSDF yang dicampur dengan anggaran energi terbatas. Cycles menangani cahaya langsung dan oklusi. Tidak memasukkan jalur lampu viewport, Shader to RGB, pita kilau tetap, atau output emission penuh.

Fringe.py memberi konteks pembatasan area mata. EndfieldBrow menggunakan pass tambahan, bias posisi dan bobot sudut pandang. Adaptasi Cycles memakai perpotongan sinar kamera dengan kurva alis simetris dalam ruang objek, tanpa pemindahan titik. Empat iterasi kedalaman memperkirakan posisi. Batas arah, jarak, lebar, ujung dan dua prior HAIR-05 membatasi efek di depan alis. Window membuka sebagian rambut, Ink menambahkan pigmen pada permukaan. Jalur bayangan tetap memakai alpha tekstur. Kurva dikalibrasi untuk kepala diam dan ekspresi ini. Matikan Window dan Ink atau kalibrasi ulang untuk rig bergerak dan alis asimetris.

Detail C memakai dua frekuensi noise satu dimensi pada U, drift lambat menurut V, arah clump dan koordinat akar. Jarak kamera meredam komponen halus. Detail mengubah bump, roughness dan warna secara bersamaan. Orientasi atlas lain membutuhkan pemetaan ulang. Jarak hanya pendekatan ukuran piksel, terutama pada kamera ortografik.

## Kontrak karakter

Gunakan [contoh sintetis](../revisions/hair06/fixture.json). Sediakan mesh segitiga skala meter dengan transformasi identitas, UV aktif melintang pada U, material HAIR-03 B tertaut ke objek serta node gambar berlabel BaseMap sRGB, NormalMap dan SpecularMask Non-Color. Untuk setiap titik rambut sediakan H05_strand_direction berupa vektor satuan ruang objek, H05_root_tip, H05_brow_overlap dan H05_transparency_mask dalam 0–1, serta H05_region dan H05_layer berupa integer 0 sampai count−1 yang konstan per segitiga. Maksimum 32 ID per ramp. Pada Gratia layer identik dengan region sehingga layer_gain adalah interpretasi artistik manual. Root_tip mengikuti sumbu kelompok, kurang presisi di ujung melengkung.

Di profile.json, gain dan layer_gain adalah pengali linear. Brow memakai kepala menghadap −Y, Z ke atas, kurva polinomial y dan z dengan koefisien pangkat menurun untuk u = (|x| − start) / span. Sesuaikan dengan geometri asli. Width dan depth dalam meter. Pertahankan data profil dan foto karakter di luar Git. Daftar kontrol memuat nilai awal, minimum dan maksimum. B hanya membangun jaringan dasar. Gunakan C untuk mengaktifkan sakelar detail dan alis secara interaktif. Bangun ulang dari A setelah mengubah profil. Panggil builder.apply(obj,profile) untuk kembali ke material asli atau buka A langsung.

## Proses privat

Gunakan interpreter proyek untuk analisis dan interpreter bpy untuk adegan. WORK adalah direktori privat baru berisi salinan input sesuai manifest, S adalah path absolut revisions/hair06. Jalankan dari root repositori. Pengulangan penuh hanya diperlukan saat pemulihan. Jangan menimpa checkpoint.

```sh
python "$S/regions.py" "$WORK"
"$BPY" "$S/render06.py" "$WORK" A probe macro ref detail sweep
python "$S/calibrate.py" "$WORK"
"$BPY" "$S/run.py" "$WORK" B
"$BPY" "$S/run.py" "$WORK" C
"$BPY" "$S/verify.py" "$WORK"
"$BPY" "$S/render06.py" "$WORK" B probe macro ref detail
"$BPY" "$S/render06.py" "$WORK" C probe macro ref detail sweep
"$BPY" "$S/ablation.py" "$WORK"
python "$S/metrics.py" "$WORK"
python "$S/review.py" "$WORK"
```

Bandingkan A dengan koreksi warna saja, kemudian dengan B. Bandingkan B dengan masing-masing efek terpisah dan C. Amati area di luar alis, permukaan terang, lapisan dan stabilitas pada putaran pendek. QC privat melaporkan jarak median CIELAB, arah ridge layar, perkiraan lebar, perubahan luma pada batas dan residu setelah optical flow. Semua indikator dipengaruhi tekstur, denoiser, cahaya dan registrasi. Perubahan residu mencakup gerakan kilau yang diinginkan. Simpan hasil review dan hash secara privat. Tidak ada persetujuan artistik otomatis atau uji dinamika.
