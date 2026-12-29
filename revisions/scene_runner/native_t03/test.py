"""Use a known-good A05 archive. No renders."""
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
runner = runpy.run_path(str(here/'run.py'))
data = Path(sys.argv[1]).read_bytes()
review = (here/'review.json').read_bytes()
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    bad = root/'bad.zip'
    bad.write_bytes(data[:-1]+bytes([data[-1]^1]))
    out = root/'out'
    result = subprocess.run([sys.executable,'-IB',here/'run.py',bad,out],capture_output=True)
    assert result.returncode==2 and b'archive digest' in result.stderr and not out.exists()
    print('REJECT modified archive',result.stderr.decode().strip())
    changed = review.replace(b'"internal_allowed": true',b'"internal_allowed": false')
    try:
        runner['validate'](data,changed,out)
    except ValueError as exc:
        assert str(exc)=='review digest' and not out.exists()
        print('REJECT changed authorization',exc)
    else:
        raise RuntimeError('review accepted')
    runner['validate'](data,review,out)
    gate = runner['gate']
    doc = json.loads(review)
    doc['assets'][-1]['internal_allowed'] = False
    (out/'review.json').write_text(json.dumps(doc))
    report = gate['check'](out/'review.json','local')
    assert report['status']=='HOLD' and report['blocked_by']['local']==['credit']
    print('HOLD transitive credit',report)
    (out/'review.json').write_bytes(review)
    (out/'pulse.wav').write_bytes(b'wrong audio')
    try:
        gate['check'](out/'review.json','local')
    except ValueError as exc:
        assert 'hash mismatch' in str(exc)
        print('REJECT altered sidecar',exc)
    else:
        raise RuntimeError('sidecar accepted')
    # Exercise the unmodified 24 fps worker only through its pack stage.
    (root/'wave.json').write_text('[[1,10],[4,74],[7,26],[10,68],[12,20]]')
    def blender(*args):
        return subprocess.run(['blender','-b','--factory-startup','--disable-autoexec',
                               '--python-exit-code','2',*args],cwd=root,capture_output=True)
    assert blender('-P',here.parent/'fixture.py').returncode==0
    (root/'source.blend').write_bytes((root/'good.blend').read_bytes())
    assert blender('-P',here.parent/'worker.py','--','pack').returncode==0
    print('PASS original 24 fps Wave pack')
    assert blender('--python-expr',
                   "import bpy,os; bpy.ops.wm.open_mainfile(filepath=os.path.abspath('good.blend'),load_ui=False,use_scripts=False); bpy.context.scene.render.fps=30; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('source.blend'))").returncode==0
    result = blender('-P',here.parent/'worker.py','--','pack')
    print(result.returncode,result.stderr,result.stdout)
    assert result.returncode==2 and b"ValueError: frame range" in result.stderr+result.stdout
    print('REJECT original worker 30 fps Wave',result.returncode)
