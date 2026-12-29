#!/bin/bash
set -eu
mkdir assets
failed=0
while read -r name hash url; do
 echo "$url"
 curl -q --proto '=https' --max-redirs 4 --max-time 45 -fsSL -D - -w 'final HTTP %{http_code} bytes %{size_download}\n' "$url" -o assets/$name.zip | grep -E '^(HTTP/|final HTTP)' 
 if ! echo "$hash  assets/$name.zip"|sha256sum -c -; then failed=1; fi
done <<PINS
mmd_tools ed3b78184ae9862be0df04e2e147803d011ad067edd8c31029c92fb719e19a6f https://github.com/MMD-Blender/blender_mmd_tools/releases/download/v4.5.14/mmd_tools-v4.5.14-bl4.2.zip
vrm 5f0dd6a277f33961cc453ca401d36ae99272f6bcd06994e8c375d2b922b44bf1 https://github.com/saturday06/VRM-Addon-for-Blender/releases/download/v4.10.5/VRM_Addon_for_Blender-Extension-4_10_5.zip
PINS
test "$failed" = 0
python - <<'PY'
import zipfile,tomllib,pathlib
for name,version in [('mmd_tools','4.5.14'),('vrm','4.10.5')]:
 z=zipfile.ZipFile('assets/'+name+'.zip')
 assert not z.testzip() and len(set(z.namelist()))==len(z.namelist())
 assert all(not p.startswith('/') and '..' not in p.split('/') for p in z.namelist())
 p,=[p for p in z.namelist() if p.endswith('blender_manifest.toml')]
 raw=z.read(p)
 m=tomllib.loads(raw.decode())
 assert (m['id'],m['version'],m['type'])==(name,version,'add-on')
 v=lambda s:tuple(map(int,s.split('.')))
 assert v(m['blender_version_min'])<=(4,5,17)<v(m.get('blender_version_max','100.0.0'))
 pathlib.Path(name+'.toml').write_bytes(raw)
 print(name,version,'manifest OK')
PY
