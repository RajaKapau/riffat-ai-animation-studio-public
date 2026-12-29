# DEV-01 · Integritas pantulan

Owner melaporkan pola persegi pada kain ungu V3 dan ingin mempertahankan kilap. Aset produksi tidak tersedia. Satu mekanisme yang bisa menghasilkan pola serupa berhasil diisolasi pada fixture sintetis. Owner menyetujui dan menutup DEV-01. Penyebab pada V3 dan validasi GPU belum diverifikasi langsung.

## Cara menggunakan pada karakter baru

Dari Blender 4.3.2, tambahkan direktori `revisions/universal` dari checkout tepercaya ke sys.path. Gunakan mode Object, mesh lokal dan salinan preset `capabilities.json` untuk setiap karakter. Petakan slot material dan face pada topologi sumber yang sama. Indeks contoh berikut hanya ilustrasi. Jika topologi berubah, ulangi pemetaan.

```python
from surface_integrity import inspect_mesh, repair_copy

rules = {"0": {"faces": [], "jump_deg": 3, "bend_deg": 22, "weight_jump": 0.35}}
scan = inspect_mesh(obj.data, rules)
print(scan["jump_faces"])  # tinjau dulu dengan overlay normal
# Isi approved_faces dari seleksi yang seharusnya mulus menurut desain.
rules["0"]["faces"] = approved_faces
candidate, audit = repair_copy(obj, {"enabled": True, "materials": rules})
if candidate is not None:
    bpy.context.collection.objects.link(candidate)
print(audit["eligible"], audit["blocked"])
```

API hanya mengaktifkan interpolasi normal pada face datar yang disetujui, memiliki lonjakan normal sudut dan lolos pengaman. Default mati. Tanpa kandidat, pertahankan sumber. Pisahkan visibilitas A dan B agar tidak terjadi z-fighting. Mesh kandidat independen, material tetap merujuk ke datablock asli. Jangan mengedit shader bersama. Dengan DEV-02, terapkan koreksi sebelum bake pada duplikat dan sembunyikan semua versi lain saat QC. Periksa ulang mesh hasil evaluasi via `inspect_mesh(obj.evaluated_get(depsgraph).data, rules)` saat pose netral, perubahan arah dan deformasi maksimum. Hapus daftar seleksi untuk diagnosis jika modifier mengubah urutan face. Simpan hanya kandidat yang lolos QC pose, UV, kontur, pantulan dan tinjauan artistik.

## Diagnosis ketika koreksi tidak aman

| Sinyal | Langkah isolasi pada salinan |
|---|---|
| `jump_faces` | Periksa normal sudut pada kedua ujung sisi bersama, flat/smooth dan interpolasi vertex. Pisahkan perubahan arah permukaan nyata dari lompatan normal pada koordinat sama. Tinjau juga area sekitar karena interpolasi bisa memengaruhi face tetangga. |
| `custom_normals`, `authored_edge` | Pertahankan normal impor, sharp edge dan seam. Bandingkan normal asli dengan rekalkulasi di salinan terpisah. Mesh dengan custom normals dilindungi seluruhnya. |
| `crease`, `topology`, `winding`, `boundary_or_nonmanifold` | Tinjau dihedral, duplikasi vertex, lipatan, orientasi dan triangulasi quad tak sebidang. Uji diagonal alternatif secara lokal di salinan. Hindari mengganti bentuk sumber. |
| `weight_jump` | Selisih bobot satu grup pada sisi melebihi batas. Semua grup ikut diperiksa. Bandingkan rest dan pose ekstrem untuk mengisolasi rig, shape key dan modifier. Lihat juga r54d/surface_qc.py untuk preseden strain dan beda temporal. |
| `uv_split_or_mirror`, `material_boundary` | Periksa UV aktif, tanda orientasi UV dan basis tangent. Uji normal map netral pada salinan dengan konfigurasi kanal Y yang sesuai r51/shader.py. Periksa UV lain secara manual. |
| Polaritas pantulan berubah tanpa lonjakan normal | Audit r54e2/materials.py cabang costume. Isolasi normal map, MRA, roughness, specular, anisotropi dan coat satu per satu pada salinan diagnostik. Bandingkan resolusi asli, interpolasi dan mip tekstur. Jangan mengurangi kilap saat menerapkan perbaikan. |
| Pola berubah mengikuti seed atau filter | Kunci kamera dan pencahayaan. Bandingkan denoise mati dan aktif serta jumlah sampel pada crop yang sama bila pengujian diizinkan. |

## Bukti dan reproduksi

Jalankan dari root dengan venv tes aktif, Blender 4.3.2 pada PATH, folder keluaran baru, tanpa Python -O. Setiap pemanggilan menjalankan Blender factory startup dan autoexec mati. Jika motion.npz sudah ada, gunakan hasil itu.

```bash
python revisions/universal/surface_fixture.py output/storage/dev01/rest
python revisions/universal/motion_fixture.py output/storage/dev02
python revisions/universal/surface_fixture.py output/storage/dev01/final --elastic output/storage/dev02/motion.npz
```

Setiap folder surface memuat `comparison.png`, gambar referensi per pose dan `metrics.json`. [Hasil](../validation/dev01.json) menggunakan Cycles CPU 384 × 384, 12 sampel, seed tetap, denoise mati. Tiga versi memakai kamera ortografik, empat area light, UV, tekstur sintetis 256² dan material ungu identik dengan roughness 0,21 dan metallic 0,48. Kontrol memiliki interpolasi mulus asli. Versi A menyuntikkan face datar di depan, B hanya memperbaiki face tersebut. Tidak ada normal map, skinning atau map specular yang diperlukan untuk mereproduksi kasus ini.

| Fixture dan pose | Lonjakan maksimum A → B | Galat highlight A → B |
|---|---|---|
| 48 quad, netral | 12,55° → 0,04° | 0,0921 → 0 |
| 48 quad, lentur | 18,87° → 0,03° | 0,1140 → 0 |
| 240 segitiga DEV-02 B, netral | 8,12° → 0,04° | 0,0670 → 0 |
| DEV-02, puncak | 15,89° → 0,04° | 0,0606 → 0 |
| DEV-02, lima frame sesudah puncak | 17,82° → 0,04° | 0,0660 → 0 |

Galat adalah rerata selisih absolut intensitas RGB tampilan terhadap kontrol, skala 0–1 pada piksel kontrol di atas 0,58 dalam radius 92 piksel dari pusat. Ini proksi highlight yang mencakup warna dasar. Sudut antara normal face bertetangga mengukur kelengkungan diskret dan tetap identik. Koordinat evaluasi, UV, material dan alpha tidak berubah. Kelima perbaikan identik per piksel RGBA16 dengan kontrol terkait di host ini. Perbandingan hanya mencakup pose yang diuji. Tidak ada klaim kontinuitas temporal seluruh klip.
