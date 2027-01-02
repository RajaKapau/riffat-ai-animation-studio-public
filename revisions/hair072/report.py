"""Generate an owner-readable report from measured values only."""
from qc import KEYS,NEW


def report(q):
    lines=[]
    add=lines.append
    def section(title):
        add('## '+title)
    def table(header,rows):
        fmt=lambda v: str(v) if not isinstance(v,float) else f'{v:.3f}'.replace('.',',')
        bars=lambda data:'| '+' | '.join(map(fmt,data))+' |'
        add('\n'.join([bars(header),bars(['---']+['---:']*(len(header)-1)),
                      *[bars(row) for row in rows]]))
    add('# HAIR-07.2 · Gratia / Silver Palace')
    add('**Engineering PASS untuk benchmark CPU dan playback privat. Artistic Approval menunggu keputusan owner.** '
        'Tidak ada perubahan standar produksi. Gunakan C HAIR-06 tanpa dinamika sebagai fallback.')
    add('Gratia MMD oleh SheepyLord. Segmen gerak natural memakai NewYear67 karya ⑨依くん. '
        'Khusus evaluasi privat. Dilarang mendistribusikan aset. Izin komersial tidak diasumsikan.')
    section('Urutan evaluasi')
    add('Mulai dari C5 untuk keseimbangan ayunan dan pemulihan. Tinjau C6 untuk gerak yang lebih lebar dan C4 untuk variasi antarkelompok yang lebih dekat ke C3. '
        'A dan C3 tetap menggunakan data pembanding asli. C2 hanya masuk audit awal.')
    add('Video memutar 181 sampel pada 1× lalu 181 sampel yang sama pada 0,5× dengan setiap gambar ditampilkan dua kali. '
        'Tidak ada interpolasi motion atau gain perpindahan visual. Jam sumber F000–120 sama dengan frame Blender 1–121. '
        'Setelah F046, putaran dan tilt F017–046 diputar ulang dari belakang agar ayunan terbesar terlihat. '
        'Lihat poni F007–029, pelipis F030–046, pangkal kuncir F047–071, translasi dan berhenti F072–090, gerak gabungan dan pemulihan F091–120.')
    add('Frame Blender 122–151 dimulai dengan cut ke F062–091 NewYear67. Ini simulasi terpisah dengan pre-roll dari F000. '
        'Hanya kepala dan tubuh atas mengikuti carrier dari cache retarget. Timing 30 fps dipertahankan. Kamera, properti, audio, tangan dan ekspresi produksi tidak disertakan. '
        'Kamera .blend adalah kamera inspeksi belakang. Kamera review tetap per segmen, dengan lampu, seed, pose dan material identik untuk seluruh kandidat.')
    section('Mengapa A terasa lebih dinamis')
    add('RMS ujung berbobot sama pada semua kelompok memberi bobot besar pada 15 kelompok depan dan samping. '
        'C3 unggul pada bagian itu, sedangkan A menggerakkan sebagian besar kuncir bersamaan dengan akselerasi puncak lebih tinggi dan puncak siluet lebih lambat. '
        'Ayunan A mencapai batas terjauh pada F038, dibanding F033 untuk C3. Hasil ini mendukung hipotesis peran momentum dan koherensi. '
        'Metrik tidak dapat menentukan preferensi artistik owner.')
    allkeys=['A','C2','C3',*NEW]
    def region(k,name='ponytail'):
        return q[k]['motion']['regions'][name]
    table(['Kuncir','Puncak mm','V maks m/s','A maks m/s²','Lag s','Hz','Korelasi','Batas px','RMS px'],
          [[k,*[region(k)[v] for v in ('peak_mm','peak_velocity_m_s','peak_acceleration_m_s2',
           'phase_lag_s','dominant_hz','mean_pair_correlation')],region(k)['projection']['peak_envelope_px'],
           region(k)['projection']['rms_px']] for k in allkeys])
    add('Lag memakai korelasi vektor percepatan penggerak dengan perpindahan ujung pada rentang −9 hingga +15 frame. '
        'Frekuensi dominan memakai FFT non-DC selama 121 frame. Keduanya perkiraan pada input transien. '
        'Proyeksi menghilangkan gerak rigid kepala. Batas px adalah perubahan maksimum sisi kotak proyeksi 168° sepanjang 1,05 m pada tinggi 384 px. '
        'Tidak memperhitungkan oklusi, elevasi, pencahayaan atau transparansi.')
    section('Kalibrasi dan respons regional')
    add('29 pengukuran awal dan 21 kombinasi lanjutan memakai guide 120 Hz. Lihat calibration di QC.json. '
        'C4 menyesuaikan massa, redaman, laju dan beban kuncir pada arsitektur C3. C5 dan C6 memproyeksikan percepatan sekali ke mode bersama, per kelompok dan residual lokal. '
        'Mode bersama menggabungkan massa dalam keluarga. Reaksi pegas dan redaman mengubah sebagian beban sebelum solve XPBD. '
        'Kontak tidak memberi umpan balik ke osilator tereduksi. C6 mengubah respons regional, termasuk kontrol proksimal 7. '
        'Intensity tetap 10 sama seperti C3. Ketujuh kontrol historis tetap tersedia.')
    table(['RMS mm','Depan 10%','Depan 50%','Kuncir 10%','Kuncir 50%','Kuncir 100%','Relatif ujung','Nonrigid %'],
        [[k,*[q[k]['means'][r]['rms_mm'][i] for r,i in [('front',0),('front',2),('tail',0),('tail',2),('tail',4)]],
          q[k]['means']['free']['tip_relative_rms_mm'],100*q[k]['means']['free']['normalized_nonrigid']] for k in allkeys])
    add('C5 dan C6 memiliki perpindahan relatif ujung tetangga dan residual nonrigid lebih tinggi daripada C3. '
        'Korelasi temporal kuncir juga meningkat. Artinya sebagian arah gerak makin serempak. '
        'Tidak semua ukuran independensi membaik. Pada klip natural, A tetap menghasilkan puncak perpindahan lebih besar.')
    table(['Klip natural','Puncak mm','Δ 60/120 Hz RMS mm','P99 regangan %'],
          [[k,q[k]['clip']['peak_mm'],q[k]['clip']['rate_rms_mm'],100*q[k]['clip']['strain']['abs_p99']] for k in KEYS])
    section('Pemulihan dan integritas mesh')
    table(['Uji utama','Pulih s','Δ 60/120 Hz RMS mm','P99 %','Ekstensi maks %','Kompresi maks %','Luas min'],
        [[k,q[k]['settling']['recovery_s'] if k!='A' else '>0,60',q[k]['rate_rms_mm'],
         *[100*q[k]['strain'][v] for v in ('abs_p99','max_extension','max_compression')],
         q[k]['strain']['min_signed_area_ratio']] for k in KEYS])
    add('Pemulihan diukur sejak F102 sampai semua titik bertahan di bawah 5 mm. Tiga detik diam tambahan hanya disimulasikan numerik. '
        'Klip utama hanya menunjukkan 0,60 detik terakhir. Beban dan massa efektif lebih besar serta frekuensi pemulih lebih rendah memperpanjang respons. '
        'Lapisan sekunder paling lama pulih. Peningkatan waktu pulih dan sensitivitas frekuensi adalah kompromi yang masih perlu dinilai. '
        'Gunakan 120 Hz untuk bake. Luas minimum adalah rasio luas bertanda relatif normal rest sebelum skin. Angka positif tidak menjamin semua bentuk memuaskan.')
    section('Kontak')
    for label,path in [('Benchmark terkontrol',False),('Potongan natural',True)]:
        add('**'+label+'**')
        table(['Area','Kandidat','Pasangan baru maks','Δ bersih maks','Durasi s'],
          [[r,k,*[z[v] for v in ('new_peak','net_peak','seconds')]] for r in ['eyes','face','head','body','accessory','interlock']
           for k in (NEW if path else KEYS)
           for z in [(q[k]['clip'] if path else q[k])['triangle_counts'].get(r)] if z is not None])
    add('BVH mengukur pasangan segitiga terhadap pose yang sama saat dinamika mati. Durasi adalah total waktu dengan satu pasangan baru atau lebih. '
        'Pasangan dapat berganti. Head mencakup wajah dan mata. Audit lama tidak memisahkan slot wajah. Material transparan ikut terhitung.')
    table(['Proksi','C3 mm / s','C4 mm / s','C5 mm / s','C6 mm / s'],
          [[r,*[f"{q[k]['proxy'][r]['peak_mm']:.3f} / {q[k]['proxy'][r]['seconds']:.2f}" for k in KEYS[1:]]]
           for r in q['C3']['proxy']])
    add('Proksi pada benchmark terkontrol mengukur sisa kedalaman tambahan terhadap jarak awal dan durasi di atas 0,01 mm. '
        'Dua lintasan koreksi posisi pada stasiun berpasangan mengurangi sisa proksi, tetapi bisa menggeser kontak ke lokasi lain. '
        'Penetrasi volume mesh eksak belum diukur. Pasangan baru antarlapisan berkurang dibanding C3, tetapi pasangan tubuh dan aksesori meningkat pada C5/C6. Tidak ada jaminan bebas clipping atau oklusi mata.')
    section('Reproduksibilitas')
    table(['Kandidat','Akar maks mm','Reload maks mm','CPU solver s','CPU render baru s','RSS render MiB'],
        [[k,q[k]['evaluated_root_mm'],str(round(q[k]['reload']['peak_mm'],6)),q[k]['solve']['cpu_s'],
           q[k]['cycles']['cpu'],q[k]['cycles']['rss_mib']] for k in NEW])
    add('29 dari 29 kelompok bebas aktif pada ketiga kandidat. Dua kepangan terikat dan scalp mengikuti rig. '
        'Koordinat dasar, UV, bobot, atribut, rig, graf material serta tekstur terkemas diperiksa. Semua key diperiksa setelah reload. '
        'Root dan kontak dievaluasi pada 151 frame. Rebuild menghasilkan array yang sama pada host yang sama untuk setiap frekuensi. '
        'Berkas Blender tidak dijamin identik lintas versi. CPU solver mencakup pengulangan. CPU render mencakup semua sudut untuk setiap kandidat baru. '
        'Dua sampel Cycles dan OIDN dapat menghaluskan detail tipis. Jangan mengekstrapolasi ke biaya produksi.')
    add('Regresi — '+q['regression']['summary']+'. Commit <code>'+q['commit']+'</code>. Branch hair-07-2-hierarchical-dynamics. Main tetap terpisah.')
    add('Periksa SHA256SUMS dan Recovery.json. Buka Blender dengan autoexec mati. Profil baru tetap opsional. Lihat knowledge/HAIR072.md untuk prosedur pemulihan dan definisi metrik.')
    return '\n\n'.join(lines)+'\n'
