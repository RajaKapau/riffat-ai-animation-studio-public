# Arsitektur dan batas penggunaan ulang

Jalur untuk satu klip adalah sumber berizin → impor dan pemetaan rig → animasi dasar → koreksi gerak → kamera dan material → scene native → PNG Cycles → komposit → encoding dan QC. Setiap tahap memakai direktori keluaran tersendiri. Banyak skrip historis membaca argumen saat diimpor. Jalankan secara terisolasi. Nama modul lokal yang sama dapat memiliki antarmuka berbeda.

| Lokasi di revisions/ | Tanggung jawab |
|---|---|
| on_demand, scene_runner | Job, validasi hak, pemetaan motion, worker Blender, paket scene dan pengujian impor. Gunakan input serta manifest sendiri. |
| kirana, t02, t03, trend_intake | Prototipe pose, kamera, musik dan perbandingan data sintetis. |
| bentham/r5 | Inspeksi baseline R4 eksternal. Rekonstruksi impor R4 memerlukan kode terpisah. Script lama dapat menulis di direktori skrip. Jalankan salinan terisolasi. |
| bentham/r51 hingga r51c | Bahan native, kontrol ukuran, graf Pearlescent dan profil pencahayaan. Gunakan tekstur berizin. Kanal MRA adalah interpretasi per karakter. |
| bentham/r52, r53, r54, r54a | Kontak, transfer gerak, deformasi terkontrol, cue dan evaluasi framing. |
| bentham/r54b, r54b1, r54b2 | Dinamika sekunder, panduan rambut E dan kain D. Validasi skala, radius dan kontak per rig. |
| bentham/r54c hingga r54d2 | Koreksi collision, kamera CU/NC, edit, H1 dan deformasi permukaan. |
| bentham/r54d3, r54d4 | retime.py, pemetaan lokal B, SLERP, elastisitas F dan respons G. Periksa kontinuitas antarsegmen. |
| bentham/r54e1, r54e2 | apply_bounce.py, graphics.py, stage.frag, materials.py dan profiles.json. Peta UV, warna proksi dan score bergantung pada klip. |
| universal | [DEV-01](SURFACE.md) dan [DEV-02](ADAPTIVE.md) pada tahap persiapan. prepare.py menghubungkan Blender dan solver NumPy/SciPy dalam venv. Hasil berupa salinan mesh dengan koreksi normal lokal atau shape key native. Tidak ada impor otomatis dari runner produksi. |
| bentham/r61 | build.py dan audit.py untuk scene, background.py untuk grafis, pack.py untuk distribusi privat. scripts/run.py mengatur worker.py dan media.py. Sesuaikan pemeriksaan kapasitas dan identitas untuk proyek baru. |

Lihat juga phase09 untuk kontrak job, validation untuk tahapan validasi terdahulu, tools untuk storage, intake dan rekonstruksi. Infra menyimpan utilitas arsip opsional. Gate serta inventory historis mengharapkan manifest, STATUS.json dan bukti eksternal format lama dalam direktori khusus. Jangan gunakan status aktif untuk operasi arsip lama. Jangan jalankan transfer otomatis.

Direktori evidence berisi data numerik terpilih untuk pengujian dan regenerasi. Kolom tabel lama dapat diringkas. Tidak ada animasi skeletal sumber atau scene di dalamnya. Jangan menganggap contoh satu karakter dapat diterapkan tanpa pemetaan ulang.

## SYS-06 · Peta modul dan kontrak target v1

Ini batas tanggung jawab untuk integrasi berikutnya. Lokasi relatif terhadap revisions/ kecuali ditandai lain. Skrip lama tetap memakai format aslinya. Blender memegang perakitan scene, rigging, bake animasi dan render Cycles. Tidak ada perpindahan engine.

| Modul | Bukti yang ada | Masukan → keluaran dan batas |
|---|---|---|
| Asset Intelligence | on_demand, dual/atlas.py | Sumber privat, hak dan hash → inventaris rig, UV, material dan kekurangan. Tahan aset tanpa izin. |
| Character Builder | scene_runner, universal/prepare.py, ny67/native.py | Inventaris dan profil → rig Blender, mesh netral, peta bobot dan permukaan. Ukur volume lokal ulang per rig. |
| Hair Reconstruction | r4/locks.py | Dinamika kelompok lama dipertahankan. HAIR-01 membangun geometri dari blueprint. Pemetaan multi-sudut HAIR-02–05 tersedia. Ikuti keputusan HAIR-08. |
| Motion Engine | ny67/animation.py, contact.py, r1/expression.py, bentham/r54d3 | Motion, morph dan kamera → track karakter dan objek pada satu jam, retarget, transisi, kontak tangan dan mulut. |
| Physics Engine | universal, ny67/pmx_physics.py, r1, r2, r4 | Pose dan collider → deformasi torso, paha, rambut, telinga, kain dan aksesori. Bake sesudah pemeriksaan kontak. |
| Hybrid Shader System | dual/sp_native.py, sp_cycles.py, r4/cycles_sp.py | Slot dan kanal → Eevee Native atau Cycles Enhanced. SHD-01/02 menambahkan profil linear dan regional statis di revisions/shd02. SHD-03/04 menambahkan adapter kepala untuk graf regional SP dan H06 di revisions/shd04. Validasi lintas game belum tersedia. |
| Artistic Director | r2–r5, bentham/r54c–r54e2 | Profil → framing, transisi, pencahayaan, lingkungan, cue dan grafis 3D. Owner memutuskan hasil visual. |
| Blender/Cycles Render Backend | r5/assemble5.py, r5/scripts, bentham/r61 | Scene siap pakai dan profil → PNG berurutan dengan backend terkunci. |
| Post-production Engine | bentham/r61/background.py, r5/scripts/sequence.py | Plate dan grafis MG-B atau RGB komposit R5 → MP4 sesuai aturan audio masing-masing. |
| Production Runner | bentham/r61, r5/run | Paket → preflight Vast.ai, pilihan GPU, resume, encoding, verifikasi dan checksum. |
| Quality Control | universal/surface_integrity.py, ny67/surface_qc.py, r1/sight.cpp | Mesh, kamera dan frame → laporan normal, persilangan, visibilitas dan integritas media. Pisahkan kontak numerik dari cacat terlihat. |
| Knowledge and Recovery | ../tools/storage.py, ../knowledge | Manifes, hash dan sumber unik → checkpoint terverifikasi serta langkah pemulihan privat. |

### Interface eksternal yang direncanakan

Setiap permintaan membawa versi kontrak dan adapter, ID job, ID objek stabil, hash sumber dan profil, izin, transformasi ke ruang Blender, sumbu, satuan panjang, FPS rasional serta awal dan akhir inklusif. Gunakan jalur privat relatif terhadap root job. Balasan menyertakan ID yang sama, versi, daftar hasil dengan hash, ruang koordinat, metrik QC dan status PASS atau BLOCKED beserta sebab. Tolak versi asing, hak tidak jelas, waktu bergeser, hash berubah atau nilai non-finite. Tulis di staging terpisah. Jika gagal, pertahankan bake dan profil terakhir yang disetujui tanpa mengganti teknologi otomatis.

| Extension point | Input wajib | Output dan syarat penerimaan |
|---|---|---|
| Solver eksternal | Topologi dan urutan vertex, rest pose, matriks bone per frame, pin, masker lapisan, collider dan track prop | Delta lokal per vertex atau transformasi bone teridentifikasi. Cocokkan indeks, jam dan satuan. Periksa strain, volume, winding, penetrasi dan settling sebelum bake serta sesudah reopen. |
| Hair generator | Foto berizin, kamera terkalibrasi, scalp, hairline, rig kepala dan skala | Guides, clumps, geometri, UV, akar, kelompok dan bobot. Cocokkan siluet multi-angle, kelengkungan, pin dan jarak wajah sebelum dinamika. |
| Material adapter | Slot semantik, UV, normal, tangen, peta kanal dan ruang warna, profil game, engine dan versi Blender | Graf node per slot, daftar tekstur dan atribut yang hilang. Uji seam, alpha, normal, identitas wajah, mata dan rambut pada cahaya terkunci. |

[Registri parameter](registries/artist.json) menentukan versi dan sumber nilai. Resolusi dimulai dari preset eksplisit, lalu registry.json beserta extends relatif terhadap file induk. Gunakan pembaca lama untuk data lama. Tolak siklus, versi hilang dan konflik. Nilai snapshot di STATUS.json hanya untuk pelaporan. Metadata persetujuan terbaru mengikuti keputusan owner di STATUS.json. Ikuti [Open-Source First](../THIRD_PARTY_NOTICES.md) sebelum membuat adapter.

## PHY-05 · Adapter Dual-Scale opsional

[Registri](registries/artist.json) → profil eksplisit dan gate ekstrem → matriks dunia bone dalam SI → General PHY-03 C → GMI dan proyeksi kontak/volume → medan relatif PHY-04 dengan lebar IMA dan normalisasi IMI → pemeriksaan proxy → transfer barycentric ke region bertopologi terverifikasi → koreksi volume dan panel → bake shape key sebelum Armature → evaluasi BVH serta reopen. Blender mengelola rig dan rendering Cycles. Host CPU menjalankan solver eksternal tanpa menyalin dependensi ke scene. Kontrak file, batas dan jalur pemulihan ada di [PHY-05](PHY05.md) dan [Recovery](RECOVERY.md). Hasil gagal tidak boleh dikirim. Legacy Elastic tetap terpisah.

## PHY-06/07 · Persiapan rig berbobot

[Production Runner](PRODUCTION_RUNNER.md) memilih backend di revisions/universal/prepare.py sebelum pengemasan. Pemanggilan historis tetap terpisah. [Adapter](../revisions/phy06/runner06.py) membuka salinan terverifikasi melalui Blender terisolasi. Pose Carrier 120 Hz menggerakkan solver yang dipilih. Legacy memakai proyeksi kontak eksternal saat perlu. Dual-Scale memakai mekanisme PHY-04 dan pemetaan PHY-05 tanpa perubahan. Keduanya melewati gate geometri yang sama.

Pada 30 FPS, [skin06](../revisions/phy06/skin06.py) membangun transformasi linear per simpul dari bobot ternormalisasi dan matriks tiap bone relatif terhadap Carrier rest dan pose. Posisi rest dikonversi ke meter. Masker region dan pin dipilih artis. Konektivitas, skala per sumbu dan ray barycentric menentukan transfer serta pusat depan di mesh target. Volume dipulihkan relatif terhadap pose hasil skinning. Invers bagian linear menerjemahkan delta ke ruang shape key sebelum Armature. Tolak matriks runtuh atau terbalik. Panel mengikuti posisi terdaftar dengan koreksi normal dan pengecekan orientasi. Cocokkan posisi hasil evaluasi, pin, clearance dan persilangan BVH sebelum serta sesudah reload dalam proses baru. Hanya hasil dengan verified.json yang boleh masuk tahap review. [Bukti dan keterbatasan](PHY06.md) berlaku pada rig sintetis.

## HAIR-01 · Geometri statis

Masukan head-local dan metadata hak → [blueprint v1](../revisions/hair01/blueprint.schema.json) → pemilihan region semantik → sweep mesh dan guide → opsi serat native atau proses CLI AnyHair eksternal → validasi koordinat, kontak dan UV → objek Blender 4.3.2 pada collection terpisah. Sumber tidak diganti. Batas handoff untuk rig mendatang meliputi target, segitiga hit saat bind, titik lokal, arah awal guide, ID lock, region, layer dan urutan akar ke ujung. Hit dihitung ulang setiap kali topologi berubah. Lihat [hasil dan batas](HAIR01.md). Tanpa perubahan pada worker render atau solver PHY.
