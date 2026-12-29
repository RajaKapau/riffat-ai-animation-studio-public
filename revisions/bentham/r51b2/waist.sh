#!/usr/bin/env bash
set -euo pipefail
export XDG_CACHE_HOME=$(mktemp -d)
frames=(67 69 72 453)
row=()
for i in {14..17}; do
 for k in 5 6 7;do
   row+=(-label "Level $k   /   F${frames[$((i-14))]}" "waist/$i-$k.png")
 done
done
magick montage -font /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf -pointsize 17 -background '#151522' -fill '#f2efff' "${row[@]}" -tile 3x4 -geometry '360x640+3+8' -quality 93 review/QC-Pinggang.jpg
