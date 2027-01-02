"""Pack a verified review outside Git. No scene loads, shader edits or renders."""
import sys
import shutil
import zipfile
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from diagnose import KEYS,STRESS,VIEWS,read,write,sha
from restore import verify,HERE
from boards import FILES


def table(title,rows):
    def number(x):
        return f'{x:.2f}'.replace('.',',')
    return '\n'.join(['| '+title+' | A | B | C |','|---|---:|---:|---:|']+
                     ['| '+k+' | '+' | '.join(number(v[i]) for i in KEYS)+' |' for k,v in rows])


def summary(q,reg):
    vs=q['views']
    integrity=q['integrity']
    base=integrity['base']
    assert len(vs)==8 and len({str(v) for v in integrity['graphs'].values()})==3
    assert len(base['images'])==36 and not reg['failures']
    def series(fn):
        return {k:round(fn(k),4) for k in KEYS}
    return dict(scope='Static Cycles CPU, SHD-02 C baseline, object-level material overrides',
                engineering='PASS static preservation / reload / independent rebuild / fallback',
                artistic='PENDING OWNER REVIEW',runtime=integrity['blender'],tests=reg,
                unchanged=dict(counts=base['counts'],uv_layers=len(base['uv']),shape_keys=len(base['shape']),
                               packed=len(base['images']),actions=base['animation'][0]),
                source_views=q['reference_count'],comparisons=VIEWS,lights=STRESS,
                plates=len(vs)*3,reused=len(q['baseline_reused']),probes=len(q['isolation']),
                metric='CIE76 of display median Lab, equal weight per eligible head region then per angle',
                mean=series(lambda k:q['mean'][k]),
                per_view={v:series(lambda k:vs[v]['mean'][k]) for v in VIEWS},
                portrait={r:series(lambda k:row[k]['de76']) for r,row in vs['face']['regions'].items()},
                nose_dx95=series(lambda k:vs['face']['edges'][k]['p95']),
                alpha_crossings_max=series(lambda k:max(v['alpha_crossings'][k] for v in vs.values())),
                eye_holes=series(lambda k:sum(z[k]['alpha_holes'] for z in vs['eyes']['eye_zones'].values())),
                face_near_clip={v:series(lambda k:vs[v]['regions']['Face'][k]['clipped_pct'])
                                for v in ['face',*STRESS]},
                isolated={n:[round(a['change'],3),round(a['boundary']['p95'],3)]
                          for n,a in q['isolation'].items()},
                isolated_units=['mean absolute RGB delta from control in lower face','95th percentile horizontal luma step at nose'],
                limitations=['one private static SP profile','reference light unknown','approximate eroded material IDs',
                             'no animation or temporal stability test','sun direction must be synchronized with SP_LightDir'])


def report(q,result,commit,notes):
    vs=q['views']
    parts=['# Gratia · SHD-03 dan SHD-04',
           'Evaluasi privat • Silver Palace • MMD oleh SheepyLord. Jangan sebarkan berkas atau aset. '
           'Engineering lulus untuk scene statis. Owner menentukan penerimaan artistik.',
           'A identik dengan SHD-02 C. B memakai transisi wajah lembut, iris berlapis dan pantulan searah serat. '
           'C menambah bobot fisik, kedalaman pupil dan kilau. SHD-02 A dan B tetap tersedia sebagai cadangan.',
           '## Catatan visual',notes,'## Warna terhadap screenshot',
           table('Sudut · ΔE76',[(v,result['per_view'][v]) for v in VIEWS]+[('Rerata',result['mean'])]),
           table('Depan · ΔE76',result['portrait'].items()),
           'Jarak CIE76 median Lab tampilan per wilayah, bobot sama per wilayah terukur lalu per sudut. '
           'Gunakan hanya untuk perbandingan antarkandidat pada lembar ini. Cakupan kepala dan ukuran crop berbeda dari SHD-02. '
           'Tujuh belas screenshot diverifikasi. Empat proyeksi dipakai, dengan mask terdalam yang terlihat setelah erosi dan ambang 96 piksel. '
           'Material transparan, cahaya game, pengolahan warna dan ketidakpastian landmark membatasi kesimpulan.',
           '## Hidung dan pipi',
           '| Uji pada A | Perubahan RGB absolut rata-rata | P95 tepi |\n|---|---:|---:|\n'+
           '\n'.join(f'| {k} | {a:.3f} | {b:.2f} |' for k,(a,b) in result['isolated'].items()),
           'P95 menghitung besar perubahan luma horizontal antarpiksel pada area hidung dalam skala 8-bit. '
           'Uji kecil 232 × 144, enam sampel, satu faktor per render. Pengujian no_self menghilangkan bayangan dari slot wajah, '
           'no_cast menonaktifkan semua bayangan mesh. forward_normal mengganti normal cabang fisik saja. '
           'Batas keras tetap ada pada ketiganya. Pengaturan terminator juga tidak menghilangkannya. '
           'Tes unlit mempertahankan tanda hidung dan rona yang sudah ada di albedo. Asal pencahayaan baked tidak dapat ditentukan. '
           'Uji rotate mengubah matahari serta arah SP. Gabungan orientasi dan ambang SDF menjelaskan sebagian besar bentuk tepi.',
           table('Potret resolusi penuh', [('P95 tepi hidung',result['nose_dx95'])]),
           'Crop potret berbeda skala dengan uji isolasi. Bandingkan nilai dalam masing-masing tabel.',
           '## Cahaya, transparansi dan mata']
    def values(fn):
        return {k:fn(k) for k in KEYS}
    for field,label in [('Face','Wajah'),('Eyes','Mata'),('Fringe','Poni')]:
        rows=[]
        for v in ['face',*STRESS]:
            region=vs[v]['regions'].get(field)
            if region:
                rows.append((v+' · median L*',values(lambda k:region[k]['lightness'][1])))
                rows.append((v+' · kanal ≥254 (%)',values(lambda k:region[k]['clipped_pct'])))
        parts.append(table(label,rows))
    zones=vs['eyes']['eye_zones']
    parts.append(table('Makro dan siluet',[
        ('Rentang L* P95−P05 · '+z,values(lambda k:r[k]['lightness'][2]-r[k]['lightness'][0])) for z,r in zones.items()]+
        [('Piksel alpha <245 di area mata',result['eye_holes']),('Maks. perubahan siluet per frame (px)',result['alpha_crossings_max'])]))
    parts+=['Perubahan siluet dihitung terhadap A pada ambang alpha 127. Ambang pada mata memakai bagian dalam mask mata. '
            'Keduanya tidak mendeteksi seluruh artefak transparansi di atas kulit opak. Periksa juga poni dan alis secara visual.',
            '## Integritas dan pemulihan',
            'Blender 5.2.6 LTS, Cycles CPU, 8–16 sampel, denoiser CPU, Standard sRGB, exposure 0. '
            '24 tampilan termasuk potret depan A yang digunakan kembali. 8 uji isolasi terpisah. '
            'QC.json mencatat CPU, waktu dan RSS puncak proses pada setiap tahap. Pengukuran ini tidak mewakili performa produksi.',
            'Geometri, UV, normal, bobot, rig, pose, shape keys, 36 gambar terkemas dan material lain cocok dengan A. '
            'B dan C lolos buka ulang, pemulihan A serta pembuatan ulang graf di host ini. Sumber tanpa action aktif. '
            'Perubahan arah lampu membutuhkan sinkronisasi SP_LightDir. Uji ini tidak mengukur stabilitas animasi.',
            q['regression']['summary']+'. Suite hair07, hair071 dan hair072 dikecualikan untuk menjaga penutupan dinamika.',
            'Verifikasi SHA256SUMS sebelum membuka file dengan autoexec mati. Profil karakter ada di Profile.zip. '
            'Pemulihan dari sumber dijelaskan di knowledge/SHD04.md. Commit '+commit+'.']
    return '\n\n'.join(parts)+'\n'


def package(root,src,parent,out,commit):
    if out.resolve().is_relative_to(HERE.parents[1]):
        raise ValueError('private output must stay outside the repository')
    verify(src,parent)
    spec=read(HERE/'recovery-manifest.json')
    q=read(root/'measurements.json')
    reg=read(root/'regression.json')
    result=summary(q,reg)
    assert result==read(HERE.parents[1]/'validation/shd04.json')
    q.update(commit=commit,regression=reg)
    write(out/'QC.json',q)
    (out/'Report.md').write_text(report(q,result,commit,(root/'notes.md').read_text().strip()))
    for k in KEYS:
        path=k+'.blend'
        shutil.copyfile(root/path,out/path)
        assert sha(root/path)==sha(out/path)
    for name in FILES:
        with Image.open(out/name) as im:
            assert im.width>1600
            im.verify()
    with zipfile.ZipFile(out/'Profile.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in ('head.json','mapping.json','fit.json'):
            z.write(root/name,'private/'+name)
        for name in ('presets.json','recovery-manifest.json'):
            z.write(HERE/name,'shd04/'+name)
        z.write(HERE.parents[1]/'knowledge/SHD04.md','knowledge/SHD04.md')
    with zipfile.ZipFile(out/'Profile.zip') as z:
        assert z.testzip() is None
    names=spec['exports']
    info=dict(spec,commit=commit,files={f:dict(sha256=sha(out/f),bytes=(out/f).stat().st_size) for f in names},
              plates={str(f.relative_to(root)):sha(f) for folder in [*KEYS,'probes'] for f in sorted((root/folder).glob('*.png'))},
              code={f.name:sha(f) for f in HERE.iterdir() if f.is_file()})
    write(out/'Recovery.json',info)
    (out/'SHA256SUMS').write_text(''.join(f'{sha(out/f)}  {f}\n' for f in names+['Recovery.json']))
    subprocess.run(['sha256sum','-c','SHA256SUMS'],cwd=out,check=True)


if __name__=='__main__':
    package(*map(Path,sys.argv[1:5]),sys.argv[5])
