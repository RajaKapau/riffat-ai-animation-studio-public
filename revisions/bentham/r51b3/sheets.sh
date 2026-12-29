#!/usr/bin/env bash
# Controlled contact sheets on matching native frames, no pose or image warping.
set -euo pipefail
export XDG_CACHE_HOME=$(mktemp -d)
mkdir -p review/{Revisi,Riwayat,Individual}
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
names=(Depan Sudut45 Profil Tubuh F015 F095 DetailProfil Detail45 F061 F325 Medium F210 F351 SudutAtas)
titles=(Depan "45°" Profil "Seluruh tubuh" F015 F095 "Detail profil" "Detail 45°" F061 F325 Medium F210 F351 "Dari atas")
heights=(750 750 750 870 1067 1067 690 690 1067 1067 900 1067 1067 750)
board=(magick montage -font "$font" -fill '#eeeafa' -background '#151522' -pointsize 21)
labels=("5   /   D" "6   /   B.1" "6   /   B.2" "6   /   B.3" "7   /   B.1" "7   /   B.2" "7   /   B.3")
files=(5 6a 6b 6c 7a 7b 7c)
for i in {0..13}; do
  row=()
  clean=()
  sources=(old/$i-5.png old/$i-6.png mid/$i-6.png stills/$i-6.png old/$i-7.png mid/$i-7.png stills/$i-7.png)
  for j in {0..6};do
    src=${sources[$j]}
    label="${labels[$j]}     •     ${titles[$i]}"
    row+=(-label "$label" "$src")
    if ((j%3==0));then clean+=(-label "$label" "$src");fi
    magick "$src" -sampling-factor 4:4:4 -quality 94 "review/Individual/${files[$j]}-${names[$i]}.jpg"
  done
  "${board[@]}" "${clean[@]}" -geometry "600x${heights[$i]}+5+11" -tile 3x1 -quality 94 "review/Revisi/${names[$i]}.jpg"
  "${board[@]}" -pointsize 18 "${row[@]}" -geometry "454x$((heights[i]*454/600))+4+10" -tile 7x1 -quality 93 "review/Riwayat/${names[$i]}.jpg"
done
for mode in Revisi Riwayat; do
  magick review/$mode/{Depan,Detail45,DetailProfil}.jpg -background '#151522' -append -quality 95 review/$mode.jpg
done
