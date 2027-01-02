"""Build private review bundle after comparison, reload and regression checks."""
import sys
import shutil
import subprocess
import zipfile
from pathlib import Path
from PIL import Image
from recover import read,write,sha
from review import FILES
from quality import VIEWS,KEYS

HERE=Path(__file__).resolve().parent


def report(q):
    rows=['# Gratia · SHD-01/02 · Evaluasi privat',
          '**Engineering lulus pada scene statis. Penilaian artistik menunggu owner.** '
          'Mulai dengan C untuk wajah, mata, rumbai dan kain. Gunakan A untuk membandingkan logam, B untuk batas terang. '
          'Warna kulit lengan, pantulan logam, bentuk bayangan hidung, kehalusan serat dan detail tenun masih perlu penilaian visual.',
          'Gratia / Silver Palace. MMD oleh SheepyLord. Jangan mendistribusikan aset. Hak komersial tidak diasumsikan.',
          '## Perbandingan',
          'A identik dengan file HAIR-06 C. B mengatur respons linear, tint, transisi SDF wajah serta bobot emisi dan BSDF. '
          'C menambah koreksi berdasarkan wilayah dan batas roughness. Lihat perbandingan depan, diagonal dan belakang. '
          'Tidak ada shader layar, penyesuaian warna setelah render, perubahan bentuk, dinamika atau pose baru.']
    def table(title,entries):
        def row(values):
            return '| '+' | '.join(values)+' |'
        body=[row([title,*KEYS]),row(['---','---:','---:','---:'])]
        for name,record in entries:
            body.append(row([name,*[f'{record[k]:.2f}'.replace('.',',') for k in KEYS]]))
        rows.append('\n'.join(body))
    views=q['views']
    table('ΔE76 regional',[(v,views[v]['mean_dE76']) for v in VIEWS]+
          [('Rerata empat sudut',q['mean']),('Kanan dan belakang',q['other_angles'])])
    table('Depan · ΔE76',[(r,{k:m[k]['dE76'] for k in KEYS}) for r,m in views['front']['regions'].items()])
    rows.append('ΔE76 mengukur jarak median Lab dari piksel keluaran sRGB pada mask material yang dierosi. '
                'Setiap wilayah yang lolos ambang 96 piksel berbobot sama dalam satu sudut, lalu setiap sudut berbobot sama. '
                'ID berasal dari segitiga terdepan. Alpha, oklusi, area kecil dan galat kamera 1,5–6 piksel memengaruhi statistik. '
                'Semua 17 screenshot dipetakan. Hanya depan dan diagonal kiri dipakai untuk menghitung koefisien C. '
                'Dua sudut lain menguji transfer, tanpa klaim validasi buta. Tidak ada referensi seluruh badan hingga kaki. '
                'Cahaya dan transformasi sumber tidak diketahui. Selisih ini tidak mengukur warna fisik intrinsik.')
    rows.append('## Rentang terang, pemisahan dan detail')
    table('Piksel dengan kanal ≥254 (%)',[(n,{k:t['frame'][k]['clipped_pct'] for k in KEYS}) for n,t in views.items()])
    table('Depan',[(label,{k:fn(views['front']['frame'][k]) for k in KEYS}) for label,fn in [
          ('Bayangan P05 L*',lambda v:v['lightness'][0]),('L* < 5 (%)',lambda v:v['black_pct']),
          ('Detail lokal L*',lambda v:v['detail'])]])
    table('Pemisahan depan · ΔE76',views['front']['pairs'].items())
    table('Perubahan ke cahaya netral · ΔE76',
          [(r,{k:m[k]['lighting_shift'] for k in KEYS}) for r,m in views['neutral']['regions'].items()])
    rows.append('Nilai mendekati putih per kanal adalah peringatan keluaran 8-bit. Detail lokal memakai rata-rata absolut '
                'selisih L* terhadap blur Gaussian σ 1,35 piksel. Noise dan denoiser juga bisa memengaruhinya. '
                'Logam dan mahkota paling sensitif terhadap cahaya pengisi. Perbedaan kulit dan sutra masih lebih lemah dari referensi. '
                'Periksa titik terang pada diagonal kanan. Median yang lebih dekat tidak menjamin variasi bayangan yang akurat.')
    rows.append('## Isolasi pada A')
    rows.append('Rata-rata perubahan ΔE76 terhadap Standard dalam piksel opak pada crop 288 × 252. '
                'Setiap pengujian menggunakan pengaturan awal. Pengujian albedo mengabaikan transparansi dan lapisan, '
                'sehingga mencakup perubahan visibilitas. Detail terang dan gelap pada tekstur belum membuktikan sumber pencahayaan baked.')
    rows.append('\n'.join(f"- {n} — {a['mean_change']:.3f}" for n,a in q['probes'].items()))
    rows.append('## Integritas dan pemulihan')
    rows.append('Blender 5.2.6 LTS, Cycles CPU, 9–16 sampel per still utama. Keluaran Standard sRGB, exposure 0, gamma 1. '
                'Periksa QC.json untuk daftar seluruh slot, 36 gambar terkemas, sumber, rig, UV, shape keys dan hash graf. '
                'Pemulihan ke A dan rebuild independen B/C cocok. Scene tidak memiliki action. Validasi animasi aktif tidak dilakukan. '
                'Buka dengan autoexec mati. Periksa SHA256SUMS sebelum membuka file. Profil dan peta karakter tetap privat.')
    rows.append('Regresi — '+q['regression']['summary']+'. Tiga suite dinamika HAIR-07 hingga 07.2 dikecualikan sesuai batas penutupan.')
    rows.append('Commit <code>'+q['commit']+'</code>. Branch shd-01-02-color-foundation. Tidak digabung ke main.')
    return '\n\n'.join(rows)+'\n'


def package(root,out,commit):
    if out.is_relative_to(HERE.parents[1]):
        raise ValueError('private directory outside checkout required')
    q=read(root/'measurements.json')
    q.update(commit=commit,regression=read(root/'regression.json'))
    assert q['regression']['failures']==0 and len(q['coverage'])==17
    assert len(q['integrity']['slots'])==20 and len(q['integrity']['base']['images'])==36
    assert len({str(graph) for graph in q['integrity']['graphs'].values()})==3
    assert sha(root/'A.blend')==read(root/'sources.json')['C.blend']['sha256']
    for name in FILES:
        with Image.open(out/name) as im:
            assert im.width>=2400
            im.verify()
    blends=[k+'.blend' for k in KEYS]
    for f in blends:
        shutil.copyfile(root/f,out/f)
        assert sha(root/f)==sha(out/f)
    write(out/'QC.json',q)
    (out/'Report.md').write_text(report(q))
    with zipfile.ZipFile(out/'Profile.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in ('profile.json','regional.json','shots.json','fit.json','fit-residual.json','sources.json'):
            z.write(root/f,'private/'+f)
        for f in ('presets.json','schema.json','recovery-manifest.json'):
            z.write(HERE/f,'shd02/'+f)
        z.write(HERE.parents[1]/'knowledge/SHD02.md','knowledge/SHD02.md')
    with zipfile.ZipFile(out/'Profile.zip') as z:
        assert z.testzip() is None
    outputs=FILES+blends+['QC.json','Report.md','Profile.zip']
    info=read(HERE/'recovery-manifest.json')
    info.update(commit=commit,review='Private only. No asset redistribution.',
                files={n:dict(sha256=sha(out/n),bytes=(out/n).stat().st_size) for n in outputs},
                inputs=read(root/'sources.json'),
                implementation={p.name:sha(p) for p in HERE.iterdir() if p.is_file()},
                plates={str(p.relative_to(root)):sha(p) for k in [*KEYS,'probe'] for p in sorted((root/k).glob('*.png'))})
    write(out/'Recovery.json',info)
    (out/'SHA256SUMS').write_text(''.join(f'{sha(out/n)}  {n}\n' for n in outputs+['Recovery.json']))
    subprocess.run(['sha256sum','-c','SHA256SUMS'],cwd=out,check=True)


if __name__=='__main__':
    package(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
