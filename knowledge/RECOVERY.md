# Pasokan aset dan pemulihan

Git menyimpan kode, pengujian dan parameter. Semua konten produksi tetap di luar indeks. Pastikan izin pemrosesan dan validasi asal sebelum mengekstrak. Manifest terluar ada di STATUS.json. Nama, lokasi dan kegunaan ada di ASSETS.json.

## Standar pengiriman semua produksi

Sebelum persetujuan akhir, siapkan paket privat mandiri dengan Scene.blend siap render, animasi dan physics yang sudah di-bake bila perlu, konfigurasi, dependensi lengkap atau instalasi otomatis versi terkunci sesuai izin, runner Vast.ai satu perintah, pemilihan GPU dan kunci backend, resume dengan deteksi frame rusak, encoding serta verifikasi hasil akhir. Sertakan SHA-256, manifes pemulihan, kredit dan batas penggunaan. Verifikasi isi paket, rentang, FPS, resolusi dan kebijakan audio. Setelah approval, owner dapat langsung merender tanpa tahap pengembangan lagi.

### Gratia NewYear67 Final

Gunakan [manifes asli](../revisions/r5/recovery-manifest.json) dan [keputusan terbaru](../STATUS.json). Pertahankan ZIP utuh. Jika hanya ada bagian, cocokkan urutan .001 dan seterusnya tanpa celah serta hash masing-masing dengan daftar pengiriman. Gabungkan biner berurutan ke ZIP baru di direktori privat kosong. Sebelum ekstraksi pastikan ukuran 558663203 byte dan SHA-256 berikut.

`2ee61fc03110772db0da03198317948735f95a42731bcdc3277fcf55d9e3f65e`

Cocokkan anggota dan hash dengan manifes. Untuk produksi yang diotorisasi, dari induk hasil ekstraksi gunakan `bash Gratia-NewYear67-Final/run` sesuai [panduan](../revisions/r5/VAST.md). Pertahankan frames, receipt, backend dan manifes saat resume. Isolasi ketidakcocokan. Verifikasi Final.mp4 tanpa audio, 240 frame dan checksum sebelum menghapus salinan kerja. Git tidak dapat memulihkan aset privat.

## Paket mandiri Bentham Final V3

Gunakan salinan resmi milik pemilik. Di checkout bersih, taruh ZIP utuh di output/storage/inbox/. Perintah berikut menolak input yang tidak sesuai dan target yang sudah ada. Ekstraksi dilakukan hanya setelah verifikasi.

```bash
python3 - <<'PY'
import hashlib,json,zipfile
from pathlib import Path
name='Bentham-Final-V3-VastAI.zip'
meta=json.loads(Path('STATUS.json').read_text())['assets'][name]
p=Path('output/storage/inbox')/name
with p.open('rb') as f:
    if p.stat().st_size!=meta['bytes'] or hashlib.file_digest(f,'sha256').hexdigest()!=meta['sha256']:
        raise SystemExit('Archive mismatch')
target=Path('output/storage/R6.1')
target.mkdir()
with zipfile.ZipFile(p) as z:
    if z.testzip(): raise SystemExit('CRC')
    z.extractall(target)
PY
cd output/storage/R6.1/Bentham-Final-V3
sha256sum --quiet -c SHA256SUMS.txt
```

Setelah meninjau runner gunakan README.md paket. Jalankan setup hanya pada mesin yang sesuai dan diizinkan. Runner benchmark berhenti setelah frame sampel. Jangan mencampur PNG dari profil atau paket lain. Metadata checkpoint publik berbeda dari label historis dalam paket sehingga manifest paket lama harus tetap utuh.

## Regenerasi

D2-Scene.zip dan E2-Delta.zip adalah input berbeda dari paket siap pakai. Ikuti REBUILD.md setelah memasok keduanya beserta cache pembanding. Jika hanya memiliki R53 dan sumber, lihat tools/rec04.py untuk pemeriksaan nama dan SHA-256. Contoh dari root setelah menempatkan motion yang cocok di luar checkout:

```bash
python3 tools/rec04.py motion /path/to/动作.vmd
```

R53, R4, Bars dan model menggunakan jenis r53, r4, bars dan model. tools/rec05/run.sh adalah alur historis yang juga menghasilkan gambar dan memerlukan profil lama, Blender, Mesa, FFmpeg, compiler dan ruang cache. Jangan menjalankannya sebagai tes instalasi. Reproduksi persis dari model mentah saja belum diverifikasi. Jika kekurangan atlas atau metadata, gunakan aset berizin yang sesuai dan periksa kembali hasil mapping. Jangan menonaktifkan validasi hash.

Jalankan python3 tools/storage.py --dry-run dari root. Verifikasi remote akan memblokir pembersihan sampai repositori target tersedia dan HEAD sesuai. Simpan sumber unik dan paket privat di penyimpanan terpisah. Hash tidak memberikan izin penggunaan.

Untuk utilitas raster historis D.1 gunakan WORK_C1 untuk cache C.1 dan R54C_SOURCE untuk scene sumber beserta tekstur. Semua URL pada skrip pengambilan dependensi perlu ditinjau sebelum eksekusi. Simpan addons, outputs, konfigurasi remote dan log di luar Git. Jangan mengeksekusi skrip dari ZIP input. Satu pengecualian untuk build historis adalah modul E.2 dari paket proyek tervalidasi. Sebelum menjalankan build.py, verifikasi hash E2-Delta.zip dengan STATUS.json, ekstrak ulang ke direktori kosong, cocokkan SHA256SUMS.txt dan tinjau isi Python. Jangan gunakan direktori ekstraksi yang dapat ditulis pihak lain.

## Batas SYS-05

Sebanyak 19 berkas r4original dari arsip pemulihan dikecualikan karena izin redistribusi belum jelas. Rekonstruksi R4 dari PMX dan VMD mentah memerlukan implementasi impor yang berizin. Pemeriksaan hash input tidak memberikan hak redistribusi. Runner R6.1 dan jalur D2 dengan delta E2 tidak mengimpor modul tersebut. Jangan menambahkan isi arsip itu ke Git.

## P2.R2 · Gratia

Gunakan [manifes](../revisions/r2/recovery-manifest.json) untuk memeriksa SHA-256 arsip privat sebelum ekstraksi di lokasi baru. Periksa nama, ukuran dan hash entri terhadap recovery-private.json. Pertahankan Gratia-R2.blend dan seluruh white/ bersama. Buka tanpa autoexec di Blender 5.2.6 LTS dan pilih satu dari tiga scene. Untuk merekonstruksi dari PMX, sumber berizin dan pemetaan privat tetap diperlukan. Lihat [prosedur](R2.md) sebelum mengubah pose atau parameter.

## PHY-05 · Pemulihan eksperimen

Ikuti prasyarat dan commit eksternal [PHY-02](PHY02.md#reproduksi-terisolasi) serta [kontrak PHY-05](PHY05.md). Gunakan Blender 4.3.2 dan lingkungan CPU yang sama. Semua jalur work dan cache harus privat, di luar Git. Jika cache PHY-04 tidak tersedia buat ulang hanya dua input gabungan. Hash berbeda harus ditelusuri terhadap versi dan platform, jangan melewati pemeriksaan.

```bash
set -eu
test "$(git -C "$NAT" rev-parse HEAD)" = 1a670c3200bfa291daf37f8d082a164c81fd90ea
test -z "$(git -C "$NAT" status --porcelain)"
work=$(mktemp -d)
export PBD_SRC PHY_LIB="$work/phy.so" PYTHONPATH="$NAT/src" OPENBLAS_NUM_THREADS=1
bash revisions/phy02/build.sh
prior=${PRIOR:-"$work/p4"}
mkdir -p "$prior"
for hz in 60 120; do
  if ! test -f "$prior/combined-$hz.npz" || ! test -f "$prior/residual-combined-$hz.npy"; then
    PYTHONPATH="revisions/phy04:$PYTHONPATH" python - "$prior" "$hz" <<'PY'
from pathlib import Path
import sys, numpy as np, fixture, internal
root,h=Path(sys.argv[1]),int(sys.argv[2])
if not (root/f'combined-{h}.npz').exists():
    fixture.reference((root,'combined',h))
g=np.load(root/f'combined-{h}.npz')['general']
u,_=internal.dual(fixture.p3.prev.Fixture(),g,h)
np.save(root/f'residual-combined-{h}.npy',u)
PY
  fi
done
p=revisions/phy05
python "$p/anchor.py" "$prior" "$work"
python "$p/sweep05.py" "$prior" "$work"
python "$p/pipeline.py" "$work/final" --levels 8 8 5
python "$p/evidence.py" "$work" "$work/PHY-05.json"
python "$p/movie05.py" "$work" "$work/PHY-05.mp4"
ffmpeg -v error -xerror -i "$work/PHY-05.mp4" -f null -
python tests/check.py
```

Untuk salinan yang memenuhi kontrak, gunakan pipeline.py dengan direktori baru dan --input /path/to/copy.blend. Urutan --levels adalah GMI IMI IMA. OFF dipilih per kontrol. --allow-extreme memberi akses uji 11–20 tanpa menonaktifkan gate. Pertahankan input, profil dan hasil validasi proyek di penyimpanan privat. Jangan mengganti solver saat verifikasi gagal.

## PHY-06/07

Mulai dari checkout bersih di Linux x86-64 dan Python 3.12.14. Ikuti [pin PHY-02](PHY02.md#reproduksi-terisolasi) serta [registri dependensi](registries/dependencies.json). Gunakan venv requirements-test.txt dengan NumPy 2.2.6, SciPy 1.18.1, Pillow 13.0.0 dan OpenCV headless 4.12.0.88, Blender 4.3.2, FFmpeg/libx264, DejaVu Sans regular dan bold serta g++ 14.2. Gunakan checkout privat tepercaya sesuai provenance registry. NAT dan PBD_SRC menunjuk root sumber masing-masing. Build memeriksa pin PositionBasedDynamics serta kebersihan checkout.

```bash
set -eu
test "$(git -C "$NAT" rev-parse HEAD)" = 1a670c3200bfa291daf37f8d082a164c81fd90ea
test -z "$(git -C "$NAT" status --porcelain)"
work=$(mktemp -d)
export PBD_SRC PHY_LIB="$work/phy.so" PYTHONPATH="$NAT/src" OPENBLAS_NUM_THREADS=1
bash revisions/phy02/build.sh
python tests/check.py
python revisions/phy06/runner06.py "$work/ab"
python revisions/phy06/review06.py "$work/ab" "$work/PHY-06-07.mp4"
ffmpeg -v error -xerror -i "$work/PHY-06-07.mp4" -f null -
digest=$(sha256sum "$work/ab/input.blend" | cut -d' ' -f1)
python revisions/universal/prepare.py --elastic-backend dual-scale \
    --subject synthetic_fixture --input "$work/ab/input.blend" \
    --verified-sha256 "$digest" "$work/check"
cmp "$work/ab/B/evaluated.npy" "$work/check/evaluated.npy"
```

Tes test_approved_reference menghitung ulang impuls gabungan PHY-04 pada 120 Hz dan membandingkan puncak serta strain terhadap bukti tersimpan. Pastikan suite PHY-06 tidak skip. Periksa comparison.json, A dan B masing-masing memiliki verified.json, dan video 444 frame. Hash file Blender dan waktu CPU dapat berubah antar-run. Bandingkan koordinat, input A dan B dalam run yang sama dan metrik geometri. Simpan artefak terpisah dari Git. Ikuti [Production Runner](PRODUCTION_RUNNER.md) untuk fallback dan review.

## HAIR-01

Gunakan checkout hair-01, venv requirements-test.txt, Python 3.12.14, NumPy 2.2.6, OpenCV headless 4.12.0.88, Pillow 13.0, jsonschema 4, font DejaVu Sans dan Blender 4.3.2 Linux x86-64. [Kontrak](HAIR01.md) menjelaskan cara menyiapkan sumber. Gunakan direktori baru dan proses terisolasi. Tidak perlu aset produksi.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
work=$(mktemp -d)
p="$PWD/revisions/hair01"
mkdir "$work/q"
python "$p/fixtures.py" "$work/blueprints"
run_hair_blender() {
    blender -b -t 3 --factory-startup --disable-autoexec --python-exit-code 1 --python "$p/$1.py" -- "${@:2}"
}
run_hair_blender validate01 "$work/q" build
run_hair_blender validate01 "$work/q" reload
run_hair_blender inspect01 "$work/q"
python "$p/report01.py" "$work/q"
run_hair_blender compare "$work/final"
python "$p/sheet.py" "$work/final" "$work/HAIR-01.png"
python tests/check.py
```

Mode C ditampilkan pada file fixture.blend. Isolasi satu collection jika membandingkan Source, A, B atau C. Periksa q/native.json dan digest khusus rambut. Kunci native tiap gaya pada validation/hair01.json memuat angka referensi. Waktu dan RSS bergantung pada mesin. Tes PHY opsional membutuhkan lingkungan PHY-06/07 agar ikut berjalan.

### Jembatan AnyHair opsional

Tetapkan ANYHAIR ke jalur absolut checkout tepercaya [repo AnyHair](https://github.com/baitouwuya/any-hair) pada v1.4.3 sesuai [registry](registries/dependencies.json). Periksa hash LICENSE dan kebersihan sumber sebelum build dengan g++ 14.2. Jangan memasang extension di Blender produksi. Tokoya dan XPBD-Hair tidak diperlukan saat runtime. Mulai dari variabel dan hasil tahap native di atas. Jalankan audit tanpa scalp sebelum membuat berkas scalp dan head. Data audit mentah tidak boleh masuk produksi.

```bash
export ANYHAIR
test "$(git -C "$ANYHAIR" rev-parse HEAD)" = 5b5aa91734ba721471f22a47e1fc0a5d9053ea27
test -z "$(git -C "$ANYHAIR" status --porcelain)"
test "$(sha256sum "$ANYHAIR/LICENSE" | cut -d' ' -f1)" = 7eb261278f5efb6a246fbfaf30883185674cb5325e5ce7a2565e73ebcde47169
(cd "$ANYHAIR" && python build.py --native-only && python -m anyhair doctor --json)
src="$work/q/medium"
python "$p/interchange.py" "$work/ex" "$src/locks.obj"
run_hair_blender smoke --raw-audit "$work/ex/1.npz" "$work/ex"
python "$p/binding.py" "$src"
python "$p/interchange.py" "$work/bound" "$src/locks.obj"
run_hair_blender smoke --raw-audit "$work/bound/1.npz" "$work/bound"
mkdir "$work/fitted"
run_hair_blender smoke "$work/bound/1.npz" "$work/fitted"
python "$p/audit01.py" "$work" "$work/HAIR-01-QC.json"
```

Jangan jalankan loader XGen sebagai bagian dari pemeriksaan. Hentikan pemakaian kandidat bila root, kontak, identitas mesh, versi atau reload gagal. Kembali ke builder native atau sumber PMX lama yang tidak diubah. Pertahankan sumber privat dan semua metadata hak.

## HAIR-05

Cocokkan [manifest](../revisions/hair05/recovery-manifest.json), Recovery.json privat, SHA256SUMS, izin dan checkpoint induk. Pulihkan HAIR-04 B sebagai A serta input [rekonstruksi](HAIR05.md). Gunakan direktori keluaran kosong dan proses Blender terpisah dengan autoexec mati. Bandingkan hash geometri hasil buka ulang, cakupan, kontak, proyeksi serta pose. Biarkan sumber asli dan seluruh pratinjau di penyimpanan privat.

## HAIR-04

Pulihkan [manifest](../revisions/hair04/recovery-manifest.json), Recovery.json dan SHA256SUMS privat. Cocokkan kedua checkpoint asal dan identitas HAIR-03 B sebelum membuka A. Petakan 17 PNG dalam urutan nama terurut, mask, landmark dan ID clump. Ikuti [alur satu perintah](HAIR04.md) di lokasi baru. Cocokkan hash posisi, UV, bobot, graf dan pose. Jangan menimpa PMX, menggunakan fixture sebagai pengganti, atau memublikasikan keluaran privat.

## HAIR-03

Periksa [manifest](../revisions/hair03/recovery-manifest.json), checksum privat dan hak akses. Pulihkan A asli dari HAIR-02 beserta kamera, mask dan input. Gunakan direktori baru, runtime terkunci, autoexec mati, tanpa add-on eksternal. Verifikasi slot dan map sebelum menerapkan [profil](HAIR03.md). Cocokkan digest mesh dan graf sesudah simpan, buka ulang dan pembangunan ulang. Hentikan bila sumber hilang atau hash berubah. Simpan branch HAIR-02 dan seluruh sumber unik.

## HAIR-02

Gunakan branch hair-02-gratia berbasis 0b87d693effe1d79b004d1d840943b3d5972554d. Periksa manifest privat, hash dan hak terlebih dahulu. Buka hanya salinan A, B atau C dengan autoexec mati pada runtime Cycles asal. Gunakan salinan P2.1 netral untuk pembangunan ulang dan pertahankan final produksi. Nama material dapat tertaut ke objek. Pulihkan dua UV, atribut shader, bentuk rest, bobot dan label komponen sebelum mengganti permukaan. Pulihkan dokumen fit, kamera, mask dan parameter AnyHair yang sesuai dengan checkpoint. Bandingkan digest geometri dan kontrol nonrambut setelah buka ulang. Git memuat [kode](HAIR02.md) dan bukti agregat saja. Jangan mengganti input privat dengan hasil fixture.

## HAIR-06

Verifikasi [manifest](../revisions/hair06/recovery-manifest.json), Recovery.json dan SHA256SUMS privat. Salin B HAIR-05 byte demi byte sebagai A. Pulihkan 17 gambar dan mask asli dari HAIR-05, lalu konfigurasi dan atribut dari Profile.zip privat. Periksa hak penggunaan. Jalankan [prosedur](HAIR06.md) di ruang baru. Bandingkan hash graf dan data mesh pada QC.json. Metadata Blender, waktu render dan denoising bisa berbeda. Pertahankan A saat validasi gagal. Jangan publikasikan input atau hasil visual.

## HAIR-07

Verifikasi [manifest](../revisions/hair07/recovery-manifest.json), Recovery.json dan SHA256SUMS privat. Untuk playback buka satu salinan A, B atau C dengan autoexec mati. Untuk rebuild gunakan folder baru dan salin C HAIR-06 sebagai Base.blend. Periksa hash, hak dan versi sebelum memakai Profile.zip serta input A terpisah. Ikuti [langkah CPU](HAIR07.md) dan periksa ulang hash buffer, kontak, graf, atribut dan rig. Bila ada perbedaan pertahankan C HAIR-06 tanpa simulasi. Jangan memulihkan aset privat dari Git atau mengganti data hilang dengan fixture.

## HAIR-07.1

Gunakan [manifest](../revisions/hair071/recovery-manifest.json), Recovery.json dan SHA256SUMS privat. Periksa checksum sebelum membuka salinan bake C1, C2 atau C3 dengan autoexec mati. Untuk rebuild simpan input induk terpisah dan ikuti [langkah CPU](HAIR071.md) di direktori baru. Gunakan C HAIR-06 sebagai Base, serta A dan C HAIR-07 sebagai pembanding. Jangan menimpa ketiganya. Periksa setiap frame, kedua frekuensi, hash buffer dan kontak terhadap pose yang sama. Tahan integrasi sampai review owner.

## HAIR-07.2

Periksa [manifest](../revisions/hair072/recovery-manifest.json), Recovery.json dan SHA256SUMS privat. Jalankan [pemulihan](HAIR072.md) hanya dengan checkpoint HAIR-07 dan HAIR-07.1 yang cocok. Berkas C4–C6 memuat dua klip terpisah. Buka dengan autoexec mati. Pertahankan checkpoint lama dan jangan publikasikan aset atau menimpa file sumber.

## SHD-01/02

Gunakan [manifest](../revisions/shd02/recovery-manifest.json) dan [prosedur](SHD02.md) dengan induk privat HAIR-06 C. Verifikasi SHA256SUMS dan Recovery.json sebelum membuka salinan dengan autoexec mati.

## SHD-03/04

Gunakan [manifest](../revisions/shd04/recovery-manifest.json) dan [urutan pemulihan](SHD04.md). Verifikasi SHD-02 C serta kamera dan referensi privat. Pertahankan SHD-02 A/B. Berkas .blend untuk review telah memuat tekstur.
