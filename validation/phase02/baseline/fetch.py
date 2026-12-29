import json,hashlib,subprocess,pathlib
for f in pathlib.Path('deps').glob('*.json'):
 for a in json.load(open(f))['assets']:
  if 'Addon_for_Blender-4' in a['name']:continue
  p=f.parent/a['name']
  print(a['browser_download_url'],a['digest'],flush=True)
  if subprocess.call(['curl','-fsSL','--max-time','40',a['browser_download_url'],'-o',str(p)])==0:
   assert 'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()==a['digest']
   print('verified')
  else: raise RuntimeError("Asset unavailable")
