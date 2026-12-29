source ./env
(time bl "$S/Scene.blend" "$R/tools/rec04_probe.py") >probe.log 2>&1
(time bl "$S/Scene.blend" "$B/r53/verify.py" "$W/verify.json") >verify.log 2>&1
python3 - <<'PY'
import json,os
a=json.load(open('verify.json'));b=json.load(open(os.environ['B']+'/r53/evidence/verify.json'))
for k in ['static','active','files']:assert a[k]==b[k]
for k,v in a['actions'].items():assert v['curves']==b['actions'][k]['curves']
PY
(time bl "$S/Scene.blend" "$B/r53/capture.py" source D && bl "$S/Scene.blend" "$B/r54/stage.py" && python3 "$B/r54/cues.py" D/rig.npz stage.npz "$S/waw 2.wav" >cues.json) >capture.log 2>&1
