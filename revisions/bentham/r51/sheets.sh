#!/usr/bin/env bash
# From a render workspace holding plates/, hires/ and reel/.
set -euo pipefail
export XDG_CACHE_HOME=$(mktemp -d)
mkdir -p review
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
dims=(15 1 198 95 330 121)
names=(Portrait "Three-quarter" Profile Medium Rear Full)
tags=("A    /    R4 Original" "B    /    Silver Palace" "C    /    Hybrid")
for lab in studio dusk; do
 for part in 0 1; do
  set --
  for ((i=3*part; i<3*part+3; i++));do
   k=0
   for t in A B C;do
    txt=$(printf '%s    •    %s     /     F%03d' "${tags[$k]}" "${names[$i]}" "${dims[$i]}")
    set -- "$@" -label "$txt" plates/${lab}_${i}_$t.png
    k=$((k+1))
   done
  done
  magick montage -font "$font" -pointsize 17 -fill '#eadfff' -background '#181624' "$@" -tile 3x3 -geometry 510x638+4+9 -quality 94 review/${lab}-$((part+1)).jpg
 done
done
for frame in 0015 0095;do
 magick montage -font "$font" -fill '#ede5ff' -pointsize 23 -background '#171621' -label "A   /   R4 Original     •     F$frame" reel/base-$frame.png -label "B   /   R5.1 Native     •     F$frame" reel/B-$frame.png -geometry +5+14 -tile 2x1 -quality 95 review/AB-$frame.jpg
done
