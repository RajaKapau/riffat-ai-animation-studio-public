"""Salsa-QC admission and isolated export of the supported baked CMU channels."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import wave
import zipfile

HERE=Path(__file__).resolve().parent
ARCHIVE='Pixiv-Salsa-QC.zip'
ZIP='01aa9157991759d5104e3ec4e95b5dff0162dbbbeb1ea6163a64df6c709def1d'
BLEND='2f6c24505564659ed90bf066294516bc52fa5bdbd21cd5da11559fd4ff605dc7'
INDEX='978119d706bc98e1b896c16835fde19a797f1151173538651eda84bda62452fb'
DOCS=('manifest.json','meta.json','cmu.json','VRM-license.html','README.md','contact.json')
RIGHTS='f34f830a50e8f1aa7309f49ee9083a50d1ebb5f395b4b11372394691f1ff32e6'
ACTION='CMU.61_01.Salsa.120'


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def stage(data,base,gate):
    need(sha(data)==ZIP,'QC archive')
    rights=(HERE/'qc-rights.json').read_bytes()
    need(sha(rights)==RIGHTS,'QC rights')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        idx=z.read('SHA256SUMS')
        need(sha(idx)==INDEX and len(z.namelist())==24,'QC index')
        rows=[line.split('  ') for line in idx.decode().splitlines()]
        need(len(rows)==23 and all(sha(z.read(n))==h for h,n in rows),'QC member')
        base.mkdir(mode=0o700)
        for n in DOCS+('Salsa-QC.blend',):
            (base/n).write_bytes(z.read('metrics.json' if n=='contact.json' else n))
    (base/'review.json').write_bytes(rights)
    report=gate['check'](base/'review.json','local')
    need(report['status']=='PASS' and len(report['assets'])==7 and
         all(len(report['blocked_by'][k])==7 for k in ('repo','farm')),'QC permissions')
    return report


def beats(pcm):
    import array
    samples=array.array('h',pcm)
    need(len(samples)==192000 and sys.byteorder=='little','mono samples')
    hits=[]
    for i,v in enumerate(samples):
        if abs(v)>1311 and (not hits or i-hits[-1]>21600):
            hits.append(i)
    frames=[1+round(i/1600) for i in hits]
    need(len(hits)==8 and frames[0]>=3 and frames[-1]<=111
         and all(14<=b-a<=16 for a,b in zip(frames,frames[1:])),'eight pulse cues')
    return dict(samples=hits,frames=frames,
                error_ms=[round((i-(f-1)*1600)/48,4) for i,f in zip(hits,frames)])


def cues(path):
    with wave.open(str(path)) as w:
        need(w.getparams()[:4]==(1,2,48000,192000),'music format')
        return beats(w.readframes(192000))


def curves(s,action=ACTION):
    a=s.objects['Riffat.Pixiv'].animation_data.action
    out={f'{c.data_path}:{c.array_index}':c for c in a.fcurves}
    need(a.name==action and len(out)==len(a.fcurves)==131 and all(
        len(c.keyframe_points)==120 and not c.modifiers and all(
        k.co.x==i for i,k in enumerate(c.keyframe_points,1)) for c in out.values()),'baked keys')
    return out


def export():
    import bpy
    audit=runpy.run_path(str(HERE.parent/'scene_runner/native_t03/audit.py'))
    need(bpy.app.version==(4,3,2) and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
         'runtime')
    audit['handlers']()
    p=Path.cwd()/'Salsa-QC.blend'
    need(sha(p.read_bytes())==BLEND,'QC bytes')
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    audit['handlers']()
    s=bpy.context.scene
    runpy.run_path(str(HERE/'salsa.py'))['audit'](s,False)
    rows={name:[k.co.y for k in c.keyframe_points] for name,c in curves(s).items()}
    with Path('pixiv-motion.json').open('x') as file:
        json.dump(rows,file,separators=(',',':'),sort_keys=True,allow_nan=False)
    print('PASS exported',len(rows),'channels',sha(Path('pixiv-motion.json').read_bytes()))


if __name__=='__main__':
    if sys.argv[-1]=='--blender-export':
        export()
    else:
        archive,out=map(Path,sys.argv[1:])
        need(archive.resolve(strict=True)==archive and archive.stat().st_size==3999834,'QC path')
        gate=runpy.run_path(str(HERE.parents[1]/'phase09/preflight.py'))
        print(stage(archive.read_bytes(),out,gate),flush=True)
        subprocess.run(['/usr/bin/blender','-b','--factory-startup','--disable-autoexec',
            '--python-exit-code','2','-P',HERE/'qc.py','--','--blender-export'],cwd=out,
            env=dict(PATH='/usr/bin:/bin',HOME=str(out),TMPDIR=str(out)),check=True,timeout=90)

NORMALIZED='Pixiv.Normalized.120'
SCHEMA='8ce23133f2f9fb5148dc7fe027aa995b1b7320703661f4b5d135149e6e2afbb3'


def normalized(rows):
    """Only this rig's 32 WXYZ tracks and one hips XYZ track, quantized as Blender floats."""
    import math
    import struct
    need(type(rows)==dict and sha(json.dumps(sorted(rows),separators=(',',':')).encode())==SCHEMA,
         'normalized schema')
    result={}
    for key,track in rows.items():
        bound=2 if '.location:' in key else 1.0001
        need(type(track)==list and len(track)==120 and all(
            type(v) in (float,int) and -bound<=v<=bound and math.isfinite(v) for v in track),
            'normalized bounds')
        result[key]=list(struct.unpack('<120f',struct.pack('<120f',*track)))
    for key in result:
        if not key.endswith('.rotation_quaternion:0'):
            continue
        previous=None
        for q in zip(*(result[key[:-1]+str(i)] for i in range(4)),strict=True):
            need(abs(sum(x*x for x in q)-1)<1e-4,'unit rotation')
            need(previous is None or sum(x*y for x,y in zip(q,previous))>0,'quaternion continuity')
            previous=q
    return json.dumps(result,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
