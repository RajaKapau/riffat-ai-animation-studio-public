#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
blender -b -Y ../Salsa.blend -t 4 --python-exit-code 1 -P collect.py -- base >base.log
blender -b -Y ../Salsa.blend -t 4 --python-exit-code 1 -P solve.py >solve.log
blender -b -Y Salsa-QC.blend -t 4 --python-exit-code 1 -P collect.py -- revised >revised.log
python compare.py | tee stats.log
python pickup.py | tee pickup.log
blender -b -Y Salsa-QC.blend -t 4 --python-exit-code 1 -P checks.py >checks.log
