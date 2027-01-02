# OPT-01–08 ditutup atas persetujuan pemilik

Engineering PASS. CPU Validation PASS. GPU Validation DEFERRED / NOT TESTED. Production Performance Improvement UNVERIFIED.

OPT-06 dan validasi GPU khusus OPT-07 dilewati. Brief Production 002 sudah diterima. Pertahankan V3 High sebagai fallback dan gunakan [metrik produksi](knowledge/PERFORMANCE.md) dari frame yang diperlukan.

## DEV-01 dan DEV-02 selesai pada tahap engineering

Validasi CPU sintetis lulus. Kedua fitur opsional. Berikutnya tunggu brief produksi baru untuk pemetaan karakter, tinjauan visual dan keputusan artistik. Pengujian GPU OPT tetap ditunda. Penyuntingan PMX berbasis referensi, VMD khusus, video ke motion, collision rok lanjutan, rambut per helai dan grafis lanjutan menunggu kebutuhan proyek.

## DEV-02.1

**NOT ACHIEVED — DEFERRED TO PRODUCTION 002**

Owner menerima engineering DEV-02.1 dan menutup Bentham. Sasaran visual elastisitas pada Bentham belum tercapai. Semua level tetap opt-in. Elastic 9 pada Gratia P2.4 digantikan Elastic 10 pada P2.R1.

## SYS-06 · Konsolidasi selesai

Bentham Final V3 dan Gratia P2.R5 telah disetujui dan dirender. Lihat [ulasan](knowledge/PRODUCTION.md). Tidak ada P2.5. Pengembangan berhenti sampai ChatGPT menyerahkan audit dan urutan eksekusi. Status shortlist berlaku juga untuk penggunaan baru atas teknologi yang pernah dipakai di lingkup lain.

## Development backlog

PHY didahulukan. HAIR dan SHD berprioritas tinggi. AST menunggu audit hak.

### PHY — Next-generation Elastic Dynamics

Prioritas tertinggi.

[PHY-02](knowledge/PHY02.md) selesai di branch eksperimen. NatuPy menjadi sumber respons B dan C. PositionBasedDynamics hanya untuk proyeksi C. Symplect3D hanya referensi. SOFA ditunda. Tidak ada adopsi produksi. Owner menerima engineering PHY-02. Target artistik belum tercapai. [PHY-03](knowledge/PHY03.md) menguji propagasi, kontak dan bake Blender pada proxy netral. Owner menerima C sebagai dasar General Motion eksperimental. [PHY-04](knowledge/PHY04.md) mempertahankan dasar itu dan menguji Internal Motion pada blok sintetis. Owner menyetujui B pada geometri sintetis. [PHY-05](knowledge/PHY05.md) menyediakan kontrol GMI/IMI/IMA dan adapter opt-in pada salinan rig terkalibrasi. [PHY-06/07](knowledge/PHY06.md) menyelesaikan integrasi eksperimental dan regresi pada rig sintetis berbobot. Persetujuan sementara hanya untuk mekanisme dan kontrol sintetis. Tunggu aset berizin, validasi karakter, collision kostum dan persetujuan artistik aktual untuk menutup PHY sepenuhnya. Legacy tetap fallback. HAIR dan SHD belum dimulai.

Target: motion-driven volumetric deformation, layered elasticity, inertia, damping, volume preservation dan clothing interaction.

### HAIR — Reference-Based Hair Reconstruction

[HAIR-01](knowledge/HAIR01.md) selesai di branch hair-01 untuk fixture orisinal. Tiga mode native dan jembatan AnyHair CLI sudah diuji.

Owner memilih A pada [HAIR-02](knowledge/HAIR02.md). B dan C membuktikan jalur rekonstruksi secara teknis, tetapi ditolak secara artistik.

Owner menerima arah material B [HAIR-03](knowledge/HAIR03.md). [HAIR-04](knowledge/HAIR04.md) menguji koreksi lokal pada dua helai sisi wajah. B menjadi acuan sementara tanpa persetujuan artistik.

[HAIR-07.2](knowledge/HAIR072.md) menunggu evaluasi visual A/C3/C4/C5/C6. Bandingkan pembalikan arah kuncir, gerak rambut sekitar wajah, kontak, dan waktu pulih. Owner tertarik pada C2/C3 [HAIR-07.1](knowledge/HAIR071.md) dan belum menyetujui kandidat. A, B dan C [HAIR-07](knowledge/HAIR07.md) belum disetujui. Periksa keringanan gerak pangkal dan tengah, pemulihan, kontak armor, wajah dan perbedaan antarlapisan. Pertahankan geometri sementara B [HAIR-05](knowledge/HAIR05.md), material C [HAIR-06](knowledge/HAIR06.md) dengan transparansi selektif, PMX asli dan preset produksi. Tahan merge serta SHD.

Target:

- Rekonstruksi rambut dari foto multi-angle.
- Scalp dan hairline reconstruction.
- Guide curves dan hair clumps.
- Stylized hair geometry.
- Automatic rigging.
- Strand-group dynamics.
- Reference matching dan visual QC.

Kandidat riset awal:

- https://github.com/baitouwuya/any-hair
- https://github.com/ysk424/tokoya
- https://github.com/ysk424/xpbd-hair
- https://github.com/eth-ait/NeuralHaircut

Pilihan HAIR-01 tercatat di [registri](knowledge/registries/dependencies.json). NeuralHaircut di luar cakupan.

### SHD — Hybrid NPR–PBR Shader System

Prioritas tinggi.

Target:

- Anime face dan hair identity.
- Game-specific facial shading.
- Stylized eye rendering.
- Realistic body skin.
- Physically based fabric, velvet, satin, fur dan metal.
- Controlled anime lighting dan shadows.
- Cycles compatibility.

Kandidat riset awal:

- https://github.com/PaoloESAN/gacha-setup
- https://github.com/tukic77/ZZZ-ice-Shader
- https://github.com/congyuxiaoyoudao/Endfield_Character_Rendering
- https://github.com/chris0214/Arknights-Endfield-MME-Shader

Status: PENDING CHATGPT DEEP AUDIT.

### AST — Asset Intelligence

Target: mengurangi ketergantungan terhadap model PMX hasil konversi komunitas.

Kandidat referensi:

- https://github.com/m4urlclo0/ZZZ-Assets
- https://github.com/bmjoy/ZZZStudio
- https://github.com/microruri/Endfield-Studio

Hak penggunaan aset harus diperiksa secara terpisah dari lisensi kode.

### MOT — Motion Reconstruction

Target: kemampuan menghasilkan atau memperbaiki motion berdasarkan video referensi.

Status: BACKLOG.

### ASE — Attention & Surprise Engine

Target:

- Chibi Pop-up.
- Megaphone Reaction.
- Headpat & Hearts.
- Screen Peek.
- Unexpected visual events.
- Beat-aware event placement.
- CPU-based compositing tanpa render ulang Blender.

Status: DEFERRED — WAITING FOR COMFYUI CHARACTER ASSETS.

Kandidat teknologi awal: layered PNG/SVG, Remotion, Inochi2D, Synfig dan FFmpeg.

Seluruh kandidat dalam backlog adalah shortlist awal, bukan dependency yang sudah disetujui.
