"""On-demand local Kirana runner. Use python3 -IB and an independently approved job digest."""
import hashlib
import json
import os
import re
from pathlib import Path
import runpy
import subprocess
import sys
import wave
import zipfile

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/'scene_runner/native_t03'
native = runpy.run_path(str(NATIVE/'run.py'))
gate = native['gate']
need, sha = gate['require'], native['sha']
salsa = runpy.run_path(str(HERE/'salsa.py'))
qc = runpy.run_path(str(HERE/'qc.py'))
BASE = 'Kirana-A05-T03-QA.zip'


def digest(p):
    return sha(p.read_bytes())


def read(p, approval):
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink == 1
         and p.stat().st_size <= 262144, 'unsafe control')
    data = p.read_bytes()
    need(sha(data) == approval,'approval '+p.name)
    return json.loads(data.decode(),object_pairs_hook=gate['unique'])


def prepare(job, approval, out):
    need(job.resolve(strict=True)==job and out.parent.resolve(strict=True)==out.parent
         and out.name not in ('','..') and not os.path.lexists(out),'canonical fresh paths')
    root = job.parent
    cfg = read(job,approval)
    pix = cfg.get('character')=='Riffat.Pixiv'
    improved = pix and cfg.get('scene')==qc['ARCHIVE']
    scene = qc['ARCHIVE'] if improved else ('Pixiv-Salsa-D.zip' if pix else BASE)
    extra={'motion','secondary'} if improved else set()
    free=improved and cfg.get('action')==qc['NORMALIZED']
    if free:
        extra.update({'fps','frames'})
        need(type(cfg.get('fps'))==int and cfg['fps']==30 and type(cfg.get('frames'))==int
             and cfg['frames']==120 and re.fullmatch(r'[a-zA-Z0-9_-]{1,60}\.json',cfg.get('motion',''))
             and re.fullmatch(r'[a-zA-Z0-9_-]{1,60}\.wav',cfg.get('music',''))
             and cfg['motion'] not in ('manifest.json','review.json','job.json','cmu.json',
                                        'meta.json','contact.json'),'normalized format')
    need(set(cfg)==extra|{'character','scene','action','music','template','review_sha256'}
         and cfg['scene']==scene and (
            (improved and (free or cfg['action']==qc['ACTION']) and cfg['template'] in ('T02','T03')
             and (free or cfg['motion']=='pixiv-motion.json') and cfg['secondary']=='disabled')
            or (pix and not improved and cfg['action']=='CMU.61_01.Salsa.120' and cfg['template']=='T01')
            or (cfg['character']=='Kirana-A05' and cfg['action'] in ('T01.KiranaAction','motion.json')))
         and (free or cfg['music']=='music.wav') and cfg['template'] in ('T01','T02','T03'),'contract')
    review = root/'review.json'
    doc = read(review,cfg['review_sha256'])
    items = gate['resolve'](doc)
    index = {i['path']:i for i in items}
    roles = {scene:'scene',cfg['music']:'audio'}
    if improved:
        roles[cfg['motion']]='motion'
    if cfg['action']=='motion.json':
        roles['motion.json']='motion'
    need(len(doc['assets'])==len(items)<=32 and all(
        name in index and index[name]['kind']==kind for name,kind in roles.items())
        and all(type(a['byte_size']) is int and 0<a['byte_size']<=(11383071 if pix else 8388608) for a in items),
        'dependencies')
    report = gate['check'](review,'local')
    need(report['status']=='PASS' and digest(review)==cfg['review_sha256']
         and digest(job)==approval,'local review')
    data = {name:(root/name).read_bytes() for name in roles}
    need(all(sha(v)==index[k]['sha256'] for k,v in data.items()),'input changed')
    out.mkdir(mode=0o700)
    base = out/'base'
    if improved:
        base_report=qc['stage'](data[scene],base,gate)
        rows=json.loads(data[cfg['motion']],object_pairs_hook=gate['unique'])
        need(type(rows)==dict and len(rows)==131 and all(type(v)==list and len(v)==120
             and all(type(x) in (int,float) and -10<=x<=10 for x in v) for v in rows.values()),
             'Pixiv channels')
        if free:
            data[cfg['motion']]=qc['normalized'](rows)
    elif pix:
        base_report = salsa['stage'](data[scene],base,gate,sha)
    else:
        base_report = native['validate'](data[BASE],(NATIVE/'review.json').read_bytes(),base)
    for name in roles.keys()-{scene}:
        (base/('music.wav' if name==cfg['music'] else name)).write_bytes(data[name])
    with wave.open(str(base/'music.wav')) as w:
        need(w.getparams()[:4]==(1,2,48000,192000) and w.getcomptype()=='NONE'
             and len(w.readframes(192000))==384000,'PCM')
    if cfg['action']=='motion.json':
        rows = json.loads(data['motion.json'],object_pairs_hook=gate['unique'])
        need(type(rows)==dict and len(rows)==130 and all(type(v)==list and len(v)==120 and
             all(type(x) in (int,float) and -10<=x<=10 for x in v) for v in rows.values()),
             'motion channels')
    if improved and cfg['template']=='T03':
        qc['cues'](base/'music.wav')
    (base/'job.json').write_text(json.dumps(cfg))
    return cfg,dict(job=approval,local=report,base=base_report,
                    dependencies={k:v['sha256'] for k,v in index.items()})


def execute(job,approval,out):
    cfg,receipt = prepare(job,approval,out)
    base, pack = out/'base',out/'package'
    pack.mkdir(mode=0o700)
    docs = salsa['DOCS'] if cfg['character']=='Riffat.Pixiv' else ('B-A05-report.md','config.json')
    for name in ('music.wav','job.json')+docs:
        (pack/name).write_bytes((base/name).read_bytes())
    (pack/'review.json').write_bytes((job.parent/'review.json').read_bytes())
    need(digest(pack/'review.json')==cfg['review_sha256'],'changed review')
    (pack/'base-review.json').write_bytes((base/'review.json').read_bytes())
    def call(*args,cwd=pack):
        with (out/'process.log').open('ab') as log:
            return subprocess.check_output(args,cwd=cwd,stderr=log,timeout=240,
                env=dict(PATH='/usr/bin:/bin',HOME=str(out),TMPDIR=str(out)))
    def blender(stage,cwd):
        result = call('/usr/bin/blender','-b','--factory-startup','--disable-autoexec',
                      '-t','2','--python-exit-code','2','-P',HERE/'worker.py','--',stage,cwd=cwd)
        (out/(stage+'.log')).write_bytes(result)
    blender('build',base)
    scene_hash = digest(pack/'Scene.blend')
    blender('verify',pack)
    need(digest(pack/'Scene.blend')==scene_hash and
         digest(pack/'music.wav')==receipt['dependencies'][cfg['music']],'changed package')
    call('ffmpeg','-nostdin','-v','error','-framerate','3','-start_number','0',
         '-i','../sample-%02d.png','-i','mix.wav','-c:v','libx264','-pix_fmt','yuv420p',
         '-c:a','aac','-b:a','160k','-movflags','+faststart','preview.mp4')
    probe = json.loads(call('ffprobe','-v','error','-count_frames','-show_streams',
                            '-of','json','preview.mp4'))
    v,a = probe['streams']
    need((v['codec_name'],v['width'],v['height'],v['nb_read_frames'],v['avg_frame_rate'],
          a['codec_name'],a['sample_rate'],a['channels'])==
         ('h264',216,384,'12','3/1','aac','48000',2) and
         all(abs(float(i['duration'])-4)<.001 for i in (v,a)), 'preview streams')
    call('ffmpeg','-v','error','-xerror','-i','preview.mp4','-f','null','-')
    if cfg['scene']==qc['ARCHIVE'] and cfg['template']=='T03':
        pcm=call('ffmpeg','-v','error','-i','preview.mp4','-map','0:a:0','-ac','1',
                 '-ar','48000','-f','s16le','-')
        decoded=qc['beats'](pcm[:384000])
        original=qc['cues'](pack/'music.wav')
        need(decoded['frames']==original['frames'] and all(abs(x-y)<=240 for x,y in zip(
            decoded['samples'],original['samples'],strict=True)),'encoded beat sync')
        receipt['decoded_cues']=decoded
    (out/'probe.json').write_text(json.dumps(probe,indent=2))
    if cfg['action']==qc['NORMALIZED']:
        metrics=json.loads((pack/'metrics.json').read_bytes())
        (pack/'contact.json').write_text(json.dumps(metrics['contact'],indent=2))
        source_doc=(pack/'README.md').read_text()
        (pack/'README.md').write_text(
            '# Normalized motion • internal QA only\n\n'
            'See job.json and review.json for the selected take and music. '
            'The packed audio alias is music.wav. Contact measurements are in contact.json. '
            'Visual quality and contact remain on HOLD. manifest.json, base-review.json '
            'and the following notes describe only the source rig and original take.\n\n'
            +source_doc)
    receipt.update(template=cfg['template'],metrics=json.loads((pack/'metrics.json').read_bytes()),
                   destination='local only',files={p.name:digest(p) for p in pack.iterdir()})
    (pack/'inventory.json').write_text(json.dumps(receipt,indent=2))
    zpath = out/'delivery.zip'
    with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(pack.iterdir()):
            z.write(p,p.name)
    with zipfile.ZipFile(zpath) as z:
        need(z.testzip() is None and set(z.namelist())==set(receipt['files'])|{'inventory.json'}
             and all(sha(z.read(k))==v for k,v in receipt['files'].items()),'package')
    receipt['zip_sha256']=digest(zpath)
    (out/'verified.json').write_text(json.dumps(receipt,indent=2))
    print('PASS',cfg['template'],receipt['zip_sha256'],receipt['metrics'])


if __name__=='__main__':
    try:
        execute(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])) if len(sys.argv)==4 else sys.exit(2)
    except Exception as exc:
        print('STOP',exc,getattr(exc,'output',b'')[-400:],file=sys.stderr)
        sys.exit(2)
