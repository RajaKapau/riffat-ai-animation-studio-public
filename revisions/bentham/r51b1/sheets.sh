#!/usr/bin/env bash
# Run inside a private workspace containing plates/, with REF-01 as the first argument.
set -euo pipefail
export XDG_CACHE_HOME=$(mktemp -d)
mkdir -p review/individual
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
names=(Depan Sudut-45 Profil Seluruh-tubuh F015 F095 Detail-profil Detail-45 F061 F325 Medium F210 F351)
heights=(750 750 750 870 1067 1067 690 690 1067 1067 900 1067 1067)
titles=("Depan" "Sudut 45°" Profil "Seluruh tubuh" "F015" "F095" "Detail profil" "Detail 45°" "F061" "F325" Medium "F210" "F351")
board=(magick montage -font "$font" -fill '#eeeafa' -background '#151522' -pointsize 21)
refs=(180255 180015 180158)
pairs=()
summary=()
for i in {0..12};do
  row=()
  if ((i<3));then
    pairs+=(-label "REF-01    /    ${refs[$i]}" "$1/Screenshot 2026-12-24 ${refs[$i]}.png")
  fi
  for k in 5 6 7;do
    f=plates/$i-$k.png
    role=Kandidat
    if ((k==5));then role="D";fi
    row+=(-label "Level $k     /     $role     •     ${titles[$i]}" "$f")
    if ((i<3));then pairs+=(-label "Level $k    /    ${titles[$i]}" "$f");fi
    magick "$f" -sampling-factor 4:4:4 -quality 97 "review/individual/Level-$k-${names[$i]}.jpg"
  done
  "${board[@]}" "${row[@]}" -geometry "600x${heights[$i]}+4+12" -tile 3x1 -quality 95 "review/$i-${names[$i]}.jpg"
done
for i in 6 7 0; do
  for k in 5 6 7;do
    summary+=(-label "Level $k     /     ${titles[$i]}" plates/$i-$k.png)
  done
done
"${board[@]}" "${summary[@]}" -geometry 500x625+5+10 -tile 3x3 -quality 96 review/Perbandingan.jpg
"${board[@]}" "${pairs[@]}" -geometry 515x630+4+9 -tile 4x3 -quality 95 review/REF-01.jpg
