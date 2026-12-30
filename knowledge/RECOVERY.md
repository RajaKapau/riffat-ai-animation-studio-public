# Pasokan aset dan pemulihan

Git menyimpan kode, pengujian dan parameter. Semua konten produksi tetap di luar indeks. Pastikan izin pemrosesan dan validasi asal sebelum mengekstrak. Manifest terluar ada di STATUS.json. Nama, lokasi dan kegunaan ada di ASSETS.json.

## Paket mandiri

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
