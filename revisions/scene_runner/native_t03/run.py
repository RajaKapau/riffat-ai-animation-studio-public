"""Single pinned Kirana A05 T03 profile. No general scene mode."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import wave
import zipfile

HERE = Path(__file__).resolve().parent
ZIP = 'c3991b265f1fbfd457227c92e27bbafffeb1a2beb1c952db8b4e5f2cb2b5249c'
SUMS = '9c40a617e45d87962a2c69346679e615d3163ac7fe0ed478d101560fdc0e4436'
REVIEW = 'e81a141aadf6803f05ff292ab8992e72b5b2b19d99c863ac4f54374982a8f61f'
BLEND = 'Kirana-A05-T03-Project.blend'
SOURCE = '2aded8fdc766cdada931b8b89a91bcba2010ea7d13a936294ab0a38621282d6b'
gate = runpy.run_path(str(HERE.parents[2]/'phase09/preflight.py'))
need = gate['require']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate(data, raw, out):
    need(sha(data) == ZIP, 'archive digest')
    need(sha(raw) == REVIEW, 'review digest')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        index = z.read('SHA256SUMS')
        need(sha(index) == SUMS, 'manifest')
        rows = [line.split('  ') for line in index.decode().splitlines()]
        need(len(rows) == 14 and len(z.namelist()) == 15 and
             {name for _,name in rows} | {'SHA256SUMS'} == set(z.namelist()), 'inventory')
        for digest, name in rows:
            need(sha(z.read(name)) == digest, 'member '+name)
        out.mkdir(mode=0o700)
        (out/'review.json').write_bytes(raw)
        for item in json.loads(raw)['assets']:
            name = item['path']
            (out/name).write_bytes(z.read(name))
    report = gate['check'](out/'review.json','local')
    need(report['status'] == 'PASS' and len(report['assets']) == 6 and
         all(len(report['blocked_by'][k]) == 6 for k in ('repo','farm')), 'rights')
    source = json.loads((out/'input.json').read_bytes())
    need(source['source'] == SOURCE and sha((out/'pulse.wav').read_bytes()) == source['audio'],
         'dependency')
    with wave.open(str(out/'pulse.wav')) as w:
        need(w.getparams()[:4] == (1,2,48000,192000), 'PCM')
    return report


def main(archive, output):
    p, out = Path(archive), Path(output)
    need(p.resolve(strict=True) == p and p.is_file() and p.stat().st_nlink == 1
         and p.stat().st_size == 2453473, 'archive path or size')
    need(out.parent.resolve(strict=True) == out.parent and out.name not in ('','..'), 'output')
    report = validate(p.read_bytes(), (HERE/'review.json').read_bytes(), out)
    print('PASS archive + 14 members + local', report, flush=True)
    with (out/'blender.log').open('xb') as log:
        subprocess.run(['/usr/bin/blender','-b','--factory-startup','--disable-autoexec',
                        '-t','2','--python-exit-code','2','-P',HERE/'audit.py'],
                       cwd=out, env=dict(HOME=str(out),TMPDIR=str(out),PATH='/usr/bin:/bin'),
                       stdout=log,stderr=subprocess.STDOUT,timeout=180,check=True)
    info = json.loads((out/'metrics.json').read_bytes())
    files = [out/f'{f}.png' for f in (4,63,120)] + [out/'mix.wav',out/'metrics.json']
    result = dict(profile='Kirana-A05-T03',archive=ZIP,manifest=SUMS,review=REVIEW,
                  local=report,metrics=info,outputs={p.name:sha(p.read_bytes()) for p in files})
    (out/'verified.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except Exception as e:
        print('STOP',e,file=sys.stderr)
        sys.exit(2)
