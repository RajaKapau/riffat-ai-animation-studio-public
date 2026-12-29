#!/usr/bin/env bash
# Requires the previous r51c scripts alongside this directory in the repository.
set -euo pipefail
source_package=$1
d=$(cd "$(dirname "$0")" && pwd)
c="$d/../r51c"
for t in A B C D;do
  src=stage-Soft$t
  plan=$(printf "F%03d\n" {75..110}|paste -sd,)
  if [[ $t == D ]];then src=Candidate;plan=$plan,$(printf "F%03d\n" {8..28} {211..240}|paste -sd,);fi
  if [[ $t == A ]];then src="$source_package";fi
  blender -b --factory-startup --disable-autoexec "$src/Scene.blend" -t 4 --python-exit-code 1 -P "$c/render.py" -- production "$t" "252:4:$plan"
  bash "$c/soften.sh" production/"$t"/*.png
done
bash "$d/preview.sh"
