"""Create local-only synthetic review inputs in a new directory."""
import hashlib, json, subprocess, sys
from pathlib import Path

root = Path(sys.argv[1])
root.mkdir(mode=0o700)
plate = root / 'T01-Dance.mp4'
bounds = root / 'bounds.json'
config = root / 'config.json'
config.write_bytes((Path(__file__).resolve().parents[1]/'validation/phase06/config.json').read_bytes())
subprocess.run(['ffmpeg','-v','error','-n','-f','lavfi','-i',
    'color=0x25164d:s=360x640:r=30:d=4,drawbox=x=80:y=180:w=200:h=280:c=0x6538ba:t=fill',
    '-vf',r'geq=lum=if(lt(hypot(X-180-55*sin(N*PI/30)\,Y-320-90*cos(N*PI/30))\,36)\,220\,lum(X\,Y)):cb=cb(X\,Y):cr=cr(X\,Y)',
    '-c:v','libx264','-threads','1',str(plate.resolve())], check=True)
bounds.write_text(json.dumps([[i, .2, .2] for i in range(1,121)]))
assets = []
for f, key, deps in [(plate,'plate',['bounds']), (bounds,'bounds',[]), (config,'config',[])]:
    data = f.read_bytes()
    assets.append(dict(asset_id=key, kind=f.suffix[1:], role='T03 synthetic demo '+key,
        source_url='urn:riffat:phase09:demo:'+key, author='Riffat' if key=='config' else 'Codex',
        rights_holder='Riffat project', license_url='T03.md#demo', license_checked_at='2026-12-19',
        verification_status='verified', attribution='Riffat T03 internal demo', format=f.suffix[1:],
        byte_size=len(data), sha256=hashlib.sha256(data).hexdigest(), path=f.name,
        internal_allowed=True, private_repository_allowed=False, third_party_render_allowed=False,
        restrictions='Internal test only', depends_on=deps))
(root/'review.json').write_text(json.dumps(dict(scene=['plate','config'], assets=assets),indent=2))
