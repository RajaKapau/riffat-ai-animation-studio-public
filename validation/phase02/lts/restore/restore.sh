#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="${BLENDER_DIR:?absolute Blender directory required}:$PATH"
test "$(blender --version | head -1)" = "Blender $(cat version)"
python graphics.py >graphics.log 2>&1 || echo 'graphics probe failed' >>graphics.log
bash run.sh >run.log 2>&1
python check.py frames/*.png >pixels
python - <<'PY'
import json, pathlib
v=json.load(open('probe.json'))['streams'][0]
assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'],v['nb_read_frames'])==('h264',360,640,'24/1','12')
assert len(list(pathlib.Path('frames').glob('s*.png')))==12
assert len({line.split()[-1] for line in open('pixels') if line.startswith('frames/s')})==12
PY
python audit.py >audit.log
blender --version >runtime.log
