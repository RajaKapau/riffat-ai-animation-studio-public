#!/bin/bash
set -eu
cd "$(dirname "$0")"
for mode in build reverse random; do
 case "$mode" in build|frozen) file=../../Salsa-QC.blend;; *) file=Salsa-Local.blend;; esac
 blender --factory-startup -b -Y "$file" -t 4 --python-exit-code 1 -P local.py -- "$mode" >"$mode.log" 2>&1
done
