#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
blender -b -t 4 --python-exit-code 1 -P build.py >build.log 2>&1
blender -b Salsa.blend -t 4 --python-exit-code 1 -P audit.py >audit.log 2>&1
blender -b Salsa.blend -t 4 --python-exit-code 1 -P verify.py >qa.log 2>&1
python sheet.py
python summary.py > summary.log
