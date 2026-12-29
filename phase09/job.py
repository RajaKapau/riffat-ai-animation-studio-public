"""T03 internal job. Run with python3 -IB."""
import hashlib, json, os, runpy, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parent/'validation/phase06'
gate = runpy.run_path(str(HERE/'preflight.py'))
need = gate['require']
MOV = 'T01-Dance.mp4'
CLIP = 'T03-Pop.mp4'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def job(root, approval, name):
    need(root.is_absolute() and root.resolve(strict=True) == root, 'canonical root required')
    out = root / gate['identifier'](name)
    need(not os.path.lexists(out), 'output exists')
    manifest = root/'review.json'
    need(not manifest.is_symlink() and manifest.is_file() and manifest.stat().st_size <= 262144, 'review')
    raw = manifest.read_bytes()
    need(sha(raw) == approval, 'review digest')
    doc = json.loads(raw.decode(), object_pairs_hook=gate['unique'])
    records = gate['resolve'](doc)
    files = {a['path']: a for a in records}
    need(len(records) == len(doc['assets']) <= 64, 'unreachable or excessive inputs')
    need({MOV,'bounds.json','config.json'} <= files.keys(), 'missing input')
    for path, a in files.items():
        need(type(a['byte_size']) is int and 0 < a['byte_size'] <= 67108864, 'size')
        gate['verify'](root, a)
        need(a.get('internal_allowed') is True, 'local HOLD '+path)
    report = gate['check'](manifest, 'local')
    need(report['status']=='PASS' and manifest.read_bytes()==raw, 'local preflight')
    data = {}
    for path in (MOV,'bounds.json','config.json'):
        data[path] = (root/path).read_bytes()
        need(sha(data[path]) == files[path]['sha256'], 'changed '+path)
    need(data['config.json'] == (P/'config.json').read_bytes(), 'template')
    rows = json.loads(data['bounds.json'])
    need(isinstance(rows,list) and len(rows)==120, 'bounds length')
    for i,row in enumerate(rows,1):
        need(isinstance(row,list) and len(row)>=3 and row[0]==i and
             all(type(x) in (int,float) and 0 <= x < .49 for x in row[1:3]), 'bounds')
    out.mkdir(mode=0o700)
    for path, content in dict(data, **{'review.json':raw}).items():
        (out/path).write_bytes(content)
    render(out, report, approval)


def render(out, report, approval):
    env = dict(PATH='/usr/bin:/bin', HOME=str(out), TMPDIR=str(out), OPENBLAS_NUM_THREADS='1')
    def run(*args):
        with (out/'job.log').open('ab') as log:
            return subprocess.check_output(args,cwd=out,env=env,stderr=log,timeout=180).decode()
    py = [sys.executable,'-IB']
    versions = [sys.version,run(*py,'-c','import numpy,PIL; print(numpy.__version__,PIL.__version__)')]
    for tool in ['blender','ffmpeg','ffprobe']:
        versions.append(run(tool,'--version' if tool=='blender' else '-version').splitlines()[0])
    def probe(path):
        return json.loads(run('ffprobe','-v','error','-protocol_whitelist','file','-f','mov',
            '-count_frames','-show_streams','-of','json',path))['streams']
    def video(v):
        need((v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'])
             == ('h264',360,640,'30/1','120') and float(v['duration'])==4, 'video')
    streams = probe(MOV)
    need(len(streams)==1, 'silent plate required')
    video(streams[0])
    run(*py,P/'assets.py')
    blender = ['blender','-b','--factory-startup','--disable-autoexec','-t','2']
    run(*blender,'--python-exit-code','1','-P',P/'seq.py')
    run(*blender,'Pop.blend','-o','//frames/','-a')
    run('ffmpeg','-v','error','-n','-xerror','-framerate','30','-i','frames/%04d.png',
        '-i','pulse.wav','-c:v','libx264','-threads','2','-crf','15','-pix_fmt','yuv420p',
        '-c:a','aac','-b:a','128k','-movflags','+faststart',CLIP)
    run(*py,P/'qa.py')
    v,a = probe(CLIP)
    video(v)
    need(a['codec_name']=='aac' and a['sample_rate']=='48000' and abs(float(a['duration'])-4)<.03, 'audio')
    scripts = [HERE/'preflight.py',HERE/'job.py',P/'assets.py',P/'seq.py',P/'qa.py']
    receipt = dict(review_sha256=approval,local=report,versions=versions,
        code={p.name:sha(p.read_bytes()) for p in scripts},
        outputs={f:sha((out/f).read_bytes()) for f in [CLIP,'qa.json','probe.json','Sheet.jpg']})
    (out/'verified.tmp').write_text(json.dumps(receipt,indent=2))
    (out/'verified.tmp').rename(out/'verified.json')
    print(receipt['outputs'][CLIP],out/CLIP)


if __name__ == '__main__':
    try:
        root, approval, name = sys.argv[1:]
        job(Path(root),approval,name)
    except Exception as error:
        print('STOP',error,file=sys.stderr)
        sys.exit(2)
