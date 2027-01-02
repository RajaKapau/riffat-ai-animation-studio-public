# Hak dan dependensi

## Open-Source First · SYS-06

Search → Audit → Select → Adapt → Integrate → Validate → Reuse.

ChatGPT mencari repositori, SKILL.md, pustaka, plugin, paper dan algoritma, mengaudit awal kode, lisensi serta hak penggunaan, memilih teknologi dan algoritma, merancang integrasi dan menetapkan urutan eksekusi. Codex menerima seleksi, memeriksa dokumentasi teknis dan kompatibilitas aktual, mengimplementasikan integrasi, menjalankan pengujian engineering, benchmark dan regresi, memproses Blender, mengemas dan melakukan QC teknis. Codex tidak mencari secara luas atau memilih pengganti sendiri. Jika gagal, simpan versi, lingkungan, reproduksi, bukti dan dampak, lalu laporkan ke ChatGPT. Tunggu seleksi dan persetujuan baru sebelum mengganti dependency.

Klasifikasikan ADOPT, ADAPT, EXTRACT, REFERENCE, BENCHMARK atau REJECT. Catat provenance, pin versi/commit, lisensi, atribusi, alasan, kompatibilitas, cakupan regresi dan fallback sebelum integrasi. Audit hak aset secara terpisah.

| Kelas | Batas penggunaan |
|---|---|
| ADOPT | Pakai distribusi terpilih pada versi terkunci. |
| ADAPT | Pertahankan sumber, lisensi dan catatan perubahan adapter. |
| EXTRACT | Ambil hanya bagian yang diizinkan dengan pemberitahuan dan kewajiban turunannya. |
| REFERENCE | Pelajari konsep tanpa menyalin artefak. |
| BENCHMARK | Bandingkan secara terisolasi dalam batas izin. |
| REJECT | Catat alasan penolakan dan cegah pemakaian. |

[Registri](knowledge/registries/dependencies.json) memisahkan pin per lingkungan. Pertahankan seluruh pemberitahuan paket asli. Tahan distribusi bila pin, hak atau bukti kompatibilitas belum lengkap. [Shortlist](ROADMAP.md) belum mendapat izin integrasi.

Kode asli proyek yang dapat didistribusikan dilisensikan di bawah GPL-3.0-only sesuai LICENSE. Pemegang hak adalah kontributor masing-masing. Pastikan hak atas setiap kontribusi baru sebelum penggabungan. Pertahankan atribusi dan sumber yang sesuai saat redistribusi. Ketentuan ini tidak mencakup aset atau pustaka eksternal.

## Runtime dan alat

Tidak ada installer biner, driver, wheel, add-on, shader pihak ketiga atau model dalam pohon ini. Periksa versi dan isi distribusi yang sebenarnya sebelum membundel perangkat lunak lain.

| Komponen | Ketentuan dan batas |
|---|---|
| Blender 4.3.2 dan validasi lama 4.5 LTS, bpy, bmesh, mathutils | Blender GPL-2.0-or-later dengan komponen tersendiri. Skrip integrasi diusulkan GPL-3.0-only. Cycles dan OpenImageDenoise upstream Apache-2.0. |
| MMD Tools 4.5.14, VRM Add-on 4.10.5 | Manifest yang ditinjau menyebut GPL-3.0-or-later untuk MMD Tools dan MIT serta GPL-3.0-or-later untuk VRM. Instal terpisah, baca ketentuan tiap komponen. |
| Python, NumPy, SciPy | PSF-2.0, BSD-3-Clause, BSD-3-Clause. Distribusi wheel dapat menambahkan BLAS dan runtime lain. |
| OpenCV headless, Pillow, Matplotlib, jsonschema | OpenCV Apache-2.0, wrapper opencv-python MIT, Pillow 13 MIT-CMU, Matplotlib lisensi berbasis PSF, jsonschema MIT. Codec wheel terpisah. |
| ModernGL, glcontext, Mesa EGL, LLVM | ModernGL dan glcontext MIT. Mesa terutama MIT dengan komponen lain, LLVM Apache-2.0 WITH LLVM-exception. |
| Binding oidn 0.2.1 | Apache-2.0 menurut metadata paket.  Opsional untuk denoise historis E.2. Verifikasi hak wrapper dan library terkemas sesuai build sebelum bundling. R6.1 memakai denoiser Blender. |
| FFmpeg dan ffprobe, libx264, AAC | FFmpeg LGPL-2.1-or-later atau GPL sesuai build. libx264 GPL atau lisensi komersial. Gunakan build yang sah. Hak paten codec menurut yurisdiksi terpisah. |
| NVIDIA RTX, CUDA, OptiX, nvidia-smi | Proprietary, syarat NVIDIA pada host. Tidak ada SDK atau driver yang disalin. |
| Bash, Git, GNU coreutils, grep, sed, awk, GCC, OpenMP, C++ runtime | Alat sistem eksternal. Bash/coreutils GNU GPLv3+, Git GPLv2, GCC GPLv3+ dan pengecualian runtime yang berlaku. Implementasi awk bervariasi. |
| rclone, curl, xz, unzip, ImageMagick dan DejaVu | MIT, curl license, XZ lintas komponen, Info-ZIP, ImageMagick License dan ketentuan font DejaVu/Bitstream. Semua dipasang terpisah. |
| apt, pip dan pustaka host | apt GPL, pip MIT. X11 dan GL bergantung distribusi. Audit ulang bila membuat image atau paket dependensi. |

## Referensi dan konten

- Bentham MMD oleh SheepyLord / Happy Elements K.K. Bars Motion + Camera Edit oleh AlizeeMMD. Izin distribusi PMX, animasi VMD, properti, tekstur, musik dan video tidak diberikan oleh proyek ini. Periksa hak pencipta koreografi, komposisi dan rekaman secara terpisah.
- Pixiv VRM dan CMU motion tunduk pada ketentuan aset masing-masing. VSCO 2 Community Edition ditandai CC0 di sumber, periksa sampel yang dipakai. Fox melibatkan CC0 dan CC BY 4.0, lihat kredit pada revisions/scene_runner/fox_test.py. Tidak disertakan. Data trend sintetis hanya merujuk sumber.
- Referensi shader lama meliputi PaoloESAN/gacha-setup, Endfield Toon Addon dan endfieldtools (GPLv3), Endfield Character Rendering dan NiloCat (MIT), silverpalace-blender (CC BY 4.0), Filament (Apache-2.0) serta studi shader game. Tidak ada library shader atau cuplikan media eksternal yang dilisensikan ulang. Eksperimen C lama memerlukan library eksternal. Baseline memakai graf Pearlescent proyek.
- Arsip pemulihan R4 tidak memberikan izin redistribusi kode yang jelas. Direktori r4original dikecualikan. Sampler check_scene.py tetap berasal dari skill proyek yang tercatat terpisah sebelum pemulihan. Referensi visual dan antarmuka dependensi tidak mengalihkan hak atas implementasi pihak ketiga. Nama produk digunakan untuk identifikasi. Tidak ada klaim afiliasi.

Pustaka Python transitif mengikuti pemberitahuan distribusinya masing-masing. Termasuk attrs, referencing, rpds-py, jsonschema-specifications, fonttools, packaging, pyparsing, kiwisolver, contourpy, cycler, python-dateutil, tzdata dan typing-extensions. Daftar versi lingkungan uji serta metadata lisensi ditinjau terpisah dari lisensi kode proyek. Jangan menyertakan virtual environment atau dependensi terkompilasi ke Git.

Pada lingkungan uji, attrs, fonttools, jsonschema beserta specifications, pyparsing, referencing dan rpds-py berlisensi MIT. Contourpy, cycler, kiwisolver dan python-dateutil memakai keluarga BSD. Packaging Apache-2.0 atau BSD-2-Clause, tzdata Apache-2.0, typing-extensions PSF-2.0. Ketentuan wheel tertentu dapat berbeda.

## P2.1 · referensi shader

[Gacha Setup v3.9.6](https://github.com/PaoloESAN/gacha-setup/tree/v3.9.6) oleh Mken, OctavoPE, Enthralpy dan Zutomi beserta kontributor, turunan Setup Wizard oleh michael-gh1. Lihat [lisensi](https://github.com/PaoloESAN/gacha-setup/blob/v3.9.6/LICENSE) dan [kredit proyek](https://github.com/PaoloESAN/gacha-setup/blob/v3.9.6/README.md). LICENSE memuat GPLv3 dan bl_info menyebut GPL-3.0-or-later. Penggunaan pada cabang GPLv3 kompatibel dengan kode Riffat GPL-3.0-only. Adapter A memanggil modul eksternal tanpa mengubah sumber. B mengimplementasikan kembali konsep SDF ruang kepala, parallax, highlight rambut dan respons per material pada graf Riffat. Tidak ada kode vendor, matcap, library Blender atau dependensi add-on yang dibundel di Git. Hak atas isi library, scene hasil integrasi, aset game, paket dependensi dan PMX harus diperiksa terpisah sebelum redistribusi. Belum ada izin publikasi model Gratia yang terverifikasi.

## PHY-02 · experimental external checkouts

Exact upstream commits and roles are in [experimental_phy02](knowledge/registries/dependencies.json). No vendor source, coefficient data or shared library is distributed here. Keep upstream copyright, permission and warranty notices with any copies.

- NatuPy 0.1.0, MIT, © 2026 るー (@ru__ru__ru__ru). LICENSE and THIRD_PARTY_NOTICES.md cover the model and Gait Motion contributors' MIT validation data respectively. Only synthetic input is used here. Respect the adult-only model restriction.
- PositionBasedDynamics 2.2.2, MIT, © 2015-present PositionBasedDynamics contributors. Retain LICENSE. The local bridge uses bundled Eigen 3.4.0 headers under EIGEN_MPL2_ONLY. Keep Eigen contributors' header notices and extern/eigen/COPYING.README, COPYING.MPL2 and applicable permissive notices. No distribution of compiled code. GLFW (zlib), happly and ImGui (MIT), pybind (BSD-3-Clause) are outside this build.
- Symplect3D 0.5.0, MIT, © 2026 tuzumi minami. Reference only. THIRD_PARTY_NOTICES.md, LICENSES/Arm-MIT.txt, LICENSES/NatuPy-MIT.txt, LICENSES/dependencies.txt and the coefficient sidecar cover its separate Rust graph and optional model. No code or coefficients imported.

## HAIR-01

Lihat [pin dan hash lisensi](knowledge/registries/dependencies.json) pada experimental_hair01. Tidak ada library biner, sumber eksternal, model atau extension yang dibundel.

- [AnyHair](https://github.com/baitouwuya/any-hair/blob/5b5aa91734ba721471f22a47e1fc0a5d9053ea27/LICENSE), Copyright 2026 baitouwuya, Apache-2.0. Adapter independen memakai CLI serta API dari checkout asli. Tidak ditemukan berkas NOTICE terpisah pada pin tersebut. Pertahankan lisensi dan pemberitahuan sumber jika mendistribusikan komponen. oneTBB opsional Windows tidak dipakai.
- [Tokoya](https://github.com/ysk424/tokoya/blob/359bc6f035783481a8255e114f48386ff32a5a8f/LICENSE) dan [XPBD-Hair](https://github.com/ysk424/xpbd-hair/blob/456a573dfb67063e1983c3a3a592f552f3a93a38/LICENSE), Copyright (c) 2026 Yoshihiko Tsukamoto, MIT. Konsep Tokoya ditulis ulang secara independen. XPBD-Hair hanya referensi. [Pemberitahuan upstream](https://github.com/ysk424/xpbd-hair/blob/456a573dfb67063e1983c3a3a592f552f3a93a38/THIRD_PARTY_NOTICES.md) membedakan pybind11 (BSD), CUDA dan OptiX (ketentuan NVIDIA). Modul native tersebut tidak digunakan.
- PositionBasedDynamics tetap pada pin PHY. Tidak ditautkan ke builder rambut. Font DejaVu Sans sistem hanya dipakai untuk teks lembar perbandingan.

## HAIR-06

Kredit Gacha Setup v3.9.6 mengikuti catatan di atas. Graf Silver Palace dan modul [sp_shader](https://github.com/PaoloESAN/gacha-setup/tree/43f27e8dcc1a6d779b721fda5e0d85c3ee801ed6/setup_wizard/sp_shader) dipelajari dan konsep warna, mask, konversi normal dan dua kilau diimplementasikan ulang secara independen. Lisensi repositori GPLv3. Tidak ada lisensi redistribusi terpisah yang terverifikasi untuk library biner. [Endfield Character Rendering](https://github.com/congyuxiaoyoudao/Endfield_Character_Rendering/tree/2634c570011f0dd2c9199dc0e719136c69ca933e), Copyright (c) 2025 TheOnlyProblem, MIT, digunakan sebagai referensi konsep pembobotan sudut alis dan material hibrida. Tidak ada kode vendor, Unity, library shader, model, tekstur atau screenshot dalam distribusi HAIR-06. Gratia / Silver Palace, MMD SheepyLord, khusus tinjauan privat.

## HAIR-07

See [pinned components and roles](knowledge/registries/dependencies.json) under experimental_hair07. The local C++ bridge links PositionBasedDynamics 2.2.2 externally with its MPL-2.0 Eigen subset. Retain the MIT notice and license from that checkout with any build. Legacy comparisons use the existing Bullet 3.24 bridge (zlib). AnyHair 1.4.3 (Apache-2.0) provides cached guide data through the HAIR-01 interchange. No upstream binaries or data are distributed here.

XPBD Hair (MIT, © 2026 Yoshihiko Tsukamoto) informed constraint ordering and relative sweep. Symplect3D (MIT, © 2026 tuzumi minami) informed torsional response and obstacle clearance. Neither source code nor runtime is included. The dense dance check is private, numerical and noncommercial. Motion/Camera: Aileen_71. No motion, media or character assets are licensed for redistribution by this repository.

## HAIR-08 and SHD-01/02

[Registry with pins and per-library fingerprints](knowledge/registries/dependencies.json) · [scope and compatibility](knowledge/SHD02.md). The historical HAIR-07 A path remains subject to its Bullet license. No physics binary is included.

Gacha Setup v3.9.6 by Mken, OctavoPE, Enthralpy, Zutomi and contributors is the adaptation reference. The package's GPL terms do not establish redistribution rights to every bundled asset. Silver Palace, AKE / Endfield PBRToon (Xiyang) and the ZZZ libraries (including Kytherity and contributors credited in the ZZZ README) were inspected privately. Channel conventions, surface separation and eye layers inform the native implementation. No external node group, setup script or library is bundled.

Endfield Character Rendering (MIT, © 2025 TheOnlyProblem) and blurfeng's Unreal Endfield NPR project (GPL-3.0) are conceptual references. HoyoToon-Blender (HTSL-1.1) is a documented capability benchmark only. No third-party shader implementation, conversion, wizard, executable or character asset from these sources is distributed. Gratia / Silver Palace MMD by SheepyLord and owner screenshots are restricted to private review. No commercial permission is inferred.
