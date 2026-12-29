#!/bin/bash
set -eu
cd "$(dirname "$0")"
for mode in build frozen reverse random; do
 case "$mode" in build|frozen) file=../../Salsa-QC.blend;; *) file=Salsa-Masked.blend;; esac
 blender --factory-startup -b -Y "$file" -t 4 --python-exit-code 1 -P mask.py -- "$mode" >"$mode.log" 2>&1
done
