"""Private delivery only. Refuse publication from inside the source tree."""
import subprocess,zipfile,shutil,sys
from pathlib import Path
from PIL import Image
from qc import read,write,KEYS,NEW
from restore import sha
from report import report

HERE=Path(__file__).resolve().parent
SPEC=read(HERE/'recovery-manifest.json')


def check_video(path):
    stream=read_stream(path)
    if (stream['codec_name'],stream['width'],stream['height'],stream['avg_frame_rate'],
        int(stream['nb_frames']))!=('h264',2400,864,'30/1',543):
        raise ValueError('unexpected stream')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    return {k:stream[k] for k in ('codec_name','width','height','avg_frame_rate','nb_frames','duration')}


def read_stream(path):
    import json
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                  '-show_streams','-of','json',str(path)]))['streams'][0]


def record(path):
    return dict(sha256=sha(path),bytes=path.stat().st_size)


def package(root,out,parent,commit):
    if out.is_relative_to(HERE.parents[1]):
        raise ValueError('keep the delivery private')
    out.mkdir(exist_ok=True,parents=True)
    q=read(root/'engineering.json')
    q['regression']=read(root/'regression.json')
    q['commit']=commit
    for k in KEYS:
        stats=[]
        for folder,a,b,w in [('wide',17,47,448),('natural',121,151,320),('',0,121,320)]:
            for frame in range(a,b):
                plate=root/folder/k/f'{frame:03}.png'
                with Image.open(plate) as image:
                    assert image.size==(w,384)
                    image.verify()
                if k in NEW or folder:
                    stats.append(read(plate.with_suffix('.json')))
        q[k]['cycles']=dict(new_plates=len(stats),cpu=sum(r['cpu'] for r in stats),
            wall=sum(r['wall'] for r in stats),rss_mib=max(r['rss_mib'] for r in stats))
    for k in NEW:
        assert all(q[k]['gates'].values())
        shutil.copy2(root/'play'/f'{k}.blend',out/f'{k}.blend')
    for name in SPEC['review'][:4]:
        if name.endswith('.png'):
            with Image.open(root/name) as image:
                assert image.size==(1800,1140)
                image.verify()
        shutil.copy2(root/name,out/name)
    q['stream']=check_video(out/'01-Review.mp4')
    assert q['regression']['failures']==0
    q['engineering']='PASS / CPU benchmark and verified review bake only'
    write(out/'QC.json',q)
    (out/'Engineering-Report.md').write_text(report(q))
    with zipfile.ZipFile(out/'Profile.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in SPEC["profile"]:
            z.write(root/name,'private/'+name)
        for name in ('profiles.json','sweep-seed.json','recovery-manifest.json'):
            z.write(HERE/name,'revisions/hair072/'+name)
        z.write(HERE.parents[1]/'knowledge/HAIR072.md','knowledge/HAIR072.md')
    with zipfile.ZipFile(out/'Profile.zip') as z:
        assert z.testzip() is None
    assets=read(parent/'Recovery.json')
    manifest=dict(stage=SPEC['stage'],branch=SPEC['branch'],commit=commit,
        parent=record(parent/'Recovery.json'),private='Owner review only. No redistribution.',
        instructions='See knowledge/HAIR072.md. Verify SHA256SUMS. Open with autoexec off.',
        source_commit=assets['commit'],timeline=SPEC['timeline'],
        files={f:record(out/f) for f in SPEC['review'][:-2]},
        implementation={f.name:record(f) for f in HERE.iterdir() if f.is_file()},
        artifacts={str(f.relative_to(root)):record(f) for f in sorted(root.rglob('*'))
                   if f.is_file() and f.suffix in ('.npy','.npz','.png','.so','.blend','.json')
                   and (len(f.relative_to(root).parts)==1 or f.relative_to(root).parts[0] in (*KEYS,'play','wide','natural'))})
    write(out/'Recovery.json',manifest)
    (out/'SHA256SUMS').write_text(''.join(f'{sha(out/f)}  {f}\n' for f in SPEC['review'][:-1]))
    subprocess.run(['sha256sum','-c','SHA256SUMS'],cwd=out,check=True)


if __name__=='__main__':
    package(*[Path(f).resolve() for f in sys.argv[1:4]],sys.argv[4])
